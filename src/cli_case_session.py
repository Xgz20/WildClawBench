"""Adapt a frozen general CLI execution to the General E2E single-case scoring workers."""
from __future__ import annotations

import hashlib
from itertools import groupby
import json
import os
from pathlib import Path
import shutil
import tempfile
import zipfile

from eval_general_e2e.datasets import bundle
from eval_general_e2e.datasets.layout import relocated_task
from src.case_catalog import current_cases, dataset_entry, releases
from src.scoring_revision import upgrade_private_package
from src.cli_scoring_inputs import read_scoring_transcript
from src.e2e import desktop_scoring, headless
from src.e2e.agentcube import AgentCubeConfig
from src.e2e.artifacts import extract_zip, inventory
from src.e2e.common import atomic_json, digest, file_sha256, identifier, load_script, read_json
from src.e2e.handoff import _general_inventory
from src.utils.scoring_deadline import limit_scoring_timeout, mark_scoring_stage
from src.utils.task_parser import parse_task_md

REPO = Path(__file__).resolve().parents[1]
DATASETS = {'general-work', 'general-regression', 'general-challenge'}
SKILLS = ('score-general-e2e', 'orchestrate-general-e2e')


def _scoring_package(source, task, config, context, identity):
    dataset_id = config.get('cli_dataset')
    if dataset_id not in DATASETS:
        raise ValueError('CLI_CASE_SESSION_DATASET_UNSUPPORTED')
    if config.get('scoring_target') and config['scoring_target'].get('library') != dataset_id:
        raise ValueError('SCORING_RELEASE_LIBRARY_MISMATCH')
    entry = dataset_entry(REPO, dataset_id)
    selection = task.get('dataset_selection') or {}
    release_id = config.get('cli_dataset_release') or selection.get('release_id')
    if selection and release_id != selection.get('release_id'):
        raise ValueError('CLI_CASE_SESSION_DATASET_RELEASE_DRIFT')
    if release_id:
        lock = next((v['manifest'] for v in releases(REPO, entry, include_archived_documents=True)
                     if v['id'] == release_id), None)
        if lock is None or (selection and selection.get('dataset_digest') != lock['dataset_digest']):
            raise ValueError('CLI_CASE_SESSION_DATASET_RELEASE_DRIFT')
        row = next((t for t in lock['tasks'] if t['task_id'] == task['task_id']), None)
        if row is None:
            raise ValueError('CLI_CASE_SESSION_TASK_OUTSIDE_RELEASE')
        hashes = row['digests']
        dataset = {'id': lock['dataset_id'], 'digest': lock['dataset_digest']}
    else:
        # New working-library packages carry the exact document, independent of later edits or retirement.
        if (source / 'task.md').is_file():
            expected = file_sha256(source / 'task.md')
        else:
            row = next((t for t in current_cases(REPO, dataset_id, entry) if t['task_id'] == task['task_id']), None)
            provenance = source.parent / 'provenance.json'
            if row is None or not provenance.is_file() or provenance.is_symlink():
                raise ValueError('CLI_CASE_SESSION_FROZEN_TASK_MISSING')
            expected = read_json(provenance)['task_sha256']
        hashes = {'task_sha256': expected}
        dataset = {'id': dataset_id, 'digest': expected}
    task_id = identity['task_id']
    markdown = source / 'task.md'
    if not markdown.exists():
        markdown = (relocated_task(REPO, Path(row['source']['task_path'])) if release_id else REPO / row['task_path'])
    raw = markdown.read_bytes() if markdown.is_file() and not markdown.is_symlink() else b''
    if release_id and hashlib.sha256(raw).hexdigest() != hashes['task_sha256'] and not (source / 'task.md').exists():
        # CI publishes the canonical pre-migration sources even in readers without Git history.
        asset = REPO / '.wildclawbench-assets/datasets' / (release_id + '.zip')
        if asset.is_file():
            with zipfile.ZipFile(asset) as archive:
                raw = archive.read(release_id + '/' + row['bundle']['task_path'])
        else:
            from .e2e.dataset_assets import frozen_dataset
            _, published = frozen_dataset(REPO, release_id, allow_archived_document=True)
            raw = next(m.data for m in published if m.path == row['bundle']['task_path'])
    if hashlib.sha256(raw).hexdigest() != hashes['task_sha256']:
        raise ValueError('CLI_CASE_SESSION_TASK_SOURCE_DRIFT')
    metadata, sections, raw = bundle._parse_task_source(markdown, raw=raw)
    parsed = parse_task_md(markdown, repo_root=REPO, raw=raw.decode('utf-8'))
    for key in ('task_id', 'prompt', 'grading_type', 'grading_weights', 'automated_checks', 'llm_judge_rubric', 'judge_evidence'):
        if task.get(key) != parsed.get(key):
            raise ValueError('CLI_CASE_SESSION_TASK_CONTRACT_DRIFT: ' + key)

    prefix = 'score/tasks/' + task_id + '/private-scoring'
    gt = source / 'workspace/gt'
    if gt.is_symlink():
        raise ValueError('CLI_CASE_SESSION_GT_INVALID')
    with tempfile.TemporaryDirectory() as empty:
        tree, members = bundle._tree_materials(gt if gt.exists() else Path(empty), prefix + '/gt')
    if release_id and tree['sha256'] != hashes['private_scoring_sha256']:
        raise ValueError('CLI_CASE_SESSION_GT_DRIFT')
    _, contract = bundle._task_contracts(task_id, metadata, sections, {'sha256': hashes.get('workspace_exec_sha256')}, tree)
    contract_bytes = bundle._json_bytes(contract)
    if ((release_id and hashlib.sha256(contract_bytes).hexdigest() != hashes['scoring_contract_sha256'])
            or (not release_id and dataset_id == 'general-work')):
        bundle._adapt_imported_contract(contract)
        contract_bytes = bundle._json_bytes(contract)
    contract_sha = hashlib.sha256(contract_bytes).hexdigest()
    if release_id and contract_sha != hashes['scoring_contract_sha256']:
        raise ValueError('CLI_CASE_SESSION_SCORING_CONTRACT_DRIFT')
    scope = {'batch_id': identity['batch_id'], 'unit_id': identity['unit_id'], 'task_ids': [task_id], 'dataset': dataset}
    package = {**scope, 'schema_id': 'urn:wildclawbench:schema:general-e2e:package-manifest:v1',
               'manifest_kind': 'scoring', 'tasks': [{
                   'task_id': task_id, 'grading_type': contract['grading_type'], 'grading_weights': contract['grading_weights'],
                   'task': {'path': prefix + '/task.md', 'sha256': hashes['task_sha256']},
                   'contract': {'path': prefix + '/contract.json', 'sha256': contract_sha},
                   'private_scoring': {'path': prefix + '/gt', 'entries': tree['entries'], 'tree_sha256': tree['sha256']}}]}
    members += [bundle.BundleMember(prefix + '/contract.json', contract_bytes), bundle.BundleMember(prefix + '/task.md', raw),
                bundle.BundleMember('.general-e2e/scoring-package-manifest.json', bundle._json_bytes(package))]
    archive_root = scope['batch_id'] + '__' + scope['unit_id']
    with zipfile.ZipFile(context / 'scoring.zip', 'w') as archive:
        for member in members:
            archive.writestr(bundle._zip_info(member, archive_root + '/' + member.path), member.data)
    revision = upgrade_private_package(context / 'scoring.zip', dataset, task_id, config.get('scoring_target'))
    if revision:
        scope['scoring_revision'] = revision
    return scope


def _message_parts(content):
    """A public message can contain several text blocks and interleaved tool actions."""
    def is_text(block):
        return isinstance(block, str) or isinstance(block, dict) and block.get('type') in {'text', 'input_text', 'output_text'}

    for textual, group in groupby(content if isinstance(content, list) else [content], key=is_text):
        original = list(group)
        if textual:
            yield {'type': 'text', 'text': '\n'.join(b if isinstance(b, str) else b['text'] for b in original)}, original
        else:
            yield from ((block, [block]) for block in original)


def _trace_events(rows, identity, raw_name):
    """Expose stable evidence references while retaining the CLI message blocks used by rule scripts."""
    events = []
    tool_names = {}
    for index, row in enumerate(rows):
        message = row.get('message') or row.get('payload') or row
        if not isinstance(message, dict):
            message = row
        role = str(message.get('role', '')).lower()
        content = message.get('content', [])
        parts = list(_message_parts(content)) or [(None, [])]
        standalone_call = role == 'tool' and all(
            isinstance(block, dict) and block.get('type') in {'tool_use', 'toolCall'} for block, _ in parts)
        if role in {'tool', 'toolresult'} and not standalone_call:
            parts = [({'type': 'tool_result', 'tool_use_id': message.get('toolCallId') or message.get('tool_call_id'),
                       'name': message.get('toolName'), 'content': content, 'is_error': message.get('isError')}, content)]
        for part, (block, original) in enumerate(parts):
            kind = block.get('type') if isinstance(block, dict) else None
            event = {'schema_id': 'urn:wildclawbench:schema:general-e2e:transcript-event:v1', 'schema_version': 1,
                     'identity': identity, 'sequence': len(events), 'event_id': f'cli-{index + 1}-{part + 1}',
                     'occurred_at': row.get('timestamp') if isinstance(row.get('timestamp'), str) else None,
                     'source': {'adapter': 'frozen-cli-scoring-input/v1', 'raw_ref': f'{raw_name}#event={index + 1}', 'redacted': False},
                     'role': role if role in {'user', 'assistant', 'system'} else None,
                     'message': {**message, 'content': original if isinstance(content, list) else content}}
            # A single assistant message can split into a reasoning event and a public answer.
            if role == 'assistant' and part < len(parts) - 1:
                event['message'].pop('end_turn', None)
                if event['message'].get('channel') == 'final':
                    event['message'].pop('channel')
            if kind in {'toolCall', 'tool_use', 'tool_result'}:
                result = kind == 'tool_result'
                call = block.get('tool_use_id' if result else 'id')
                name = block.get('name') or tool_names.get(call)
                tool = {}
                if call:
                    tool['call_id'] = call
                    if name:
                        tool_names[call] = name
                if name:
                    tool['name'] = name
                if result:
                    status = {'completed': 'success', 'error': 'error'}.get(block.get('status'), 'unknown')
                    tool.update(result=block.get('content'), status='error' if block.get('is_error') else status)
                else:
                    tool['arguments'] = block.get('input', block.get('arguments'))
                event.update(type='tool_result' if result else 'tool_call', tool=tool)
            elif kind == 'text':
                event.update(type=role + '_message' if role in {'assistant', 'user'} else 'status', content=block['text'])
                if role == 'assistant' and part == len(parts) - 1 and (message.get('end_turn') is True or message.get('channel') == 'final'
                        or message.get('stopReason') in {'end_turn', 'stop'} or row.get('final') is True):
                    event['final'] = True
            else:
                event['type'] = 'status'
            events.append(event)
    if not any(e['type'] in {'assistant_message', 'tool_call'} for e in events):
        raise ValueError('CLI_CASE_SESSION_AGENT_EVIDENCE_MISSING')
    return events


def build_context(source, task, manifest, transcript, config, work, identity):
    """Publish complete, checksum-bound inputs atomically before either worker starts."""
    path = work / 'context'
    if path.exists():
        handoff = read_json(path / 'handoff.json')
        if (handoff['source_manifest_sha256'] != digest(manifest) or handoff.get('identity') != identity
                or handoff.get('unit_sha256') != digest(inventory(path / 'unit', allow_symlinks=True))
                or handoff.get('package_sha256') != file_sha256(path / 'scoring.zip')):
            raise ValueError('CLI_CASE_SESSION_HANDOFF_DRIFT')
        return handoff
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as temporary:
        stage = Path(temporary) / 'context'
        stage.mkdir()
        scope = _scoring_package(source, task, config, stage, identity)
        skills = stage / 'installed'
        builder = load_script(REPO / 'tools/e2e-build/build_skill_packages.py', 'cli_case_session_skill_builder')
        packages = Path(temporary) / 'packages'
        built = builder.build_skill_packages(REPO, packages, skill_names=SKILLS)
        for skill in built['skills']:
            extract_zip(packages / skill['archive'], skills / skill['name'], strip_root=True)
        unit = stage / 'unit'
        workspace = source / 'workspace'
        candidate = unit / 'candidate/workspace'
        shutil.copytree(workspace, candidate, symlinks=True,
                        ignore=lambda folder, names: {'gt'} if Path(folder) == workspace else set())
        expected_candidate = [{**row, 'path': row['path'][len('workspace/'):]} for row in manifest['files']
                              if row['path'].startswith('workspace/') and row['path'] != 'workspace/gt'
                              and not row['path'].startswith('workspace/gt/')]
        if inventory(candidate, allow_symlinks=True) != expected_candidate:
            raise ValueError('CLI_CASE_SESSION_CANDIDATE_COPY_DRIFT')
        candidate_inventory = _general_inventory(skills / SKILLS[0], candidate)
        atomic_json(candidate.parent / 'candidate-artifact.json', {
            'schema_version': 'wildclawbench.general-e2e-candidate-artifact/v1',
            'hash_algorithm': 'wildclawbench.workspace-tree-sha256/v1', 'identity': identity,
            'expected_sha256': candidate_inventory['sha256'], 'entries': candidate_inventory['entries']})
        atomic_json(unit / 'manifest.json', scope)
        trace = unit / 'trace'
        trace.mkdir()
        # Preserve original CLI transcript bytes and the exact scoring projection separately.
        shutil.copyfile(source / 'transcript.jsonl', trace / 'original.jsonl')
        raw_names = ['original.jsonl']
        if transcript != source / 'transcript.jsonl':
            shutil.copyfile(transcript, trace / 'replayed.jsonl')
            raw_names.append('replayed.jsonl')
        events = _trace_events(read_scoring_transcript(transcript), identity, raw_names[-1])
        with (trace / 'transcript.jsonl').open('w', encoding='utf-8') as stream:
            for event in events:
                stream.write(json.dumps(event, ensure_ascii=False) + '\n')
        bindings = []
        if transcript != source / 'transcript.jsonl':
            receipt = transcript.with_name('rule-transcript-replay.json')
            if receipt.is_symlink():
                raise ValueError('CLI_CASE_SESSION_TRANSCRIPT_REPLAY_DRIFT')
            if receipt.is_file():
                replay = read_json(receipt)
                if (replay.get('frozen_transcript_sha256') != file_sha256(trace / 'original.jsonl')
                        or replay.get('derived_transcript_sha256') != file_sha256(trace / 'replayed.jsonl')):
                    raise ValueError('CLI_CASE_SESSION_TRANSCRIPT_REPLAY_DRIFT')
                shutil.copyfile(receipt, trace / receipt.name)
                bindings.append(receipt.name)
        for name in ('execution-prompt.md', 'execution-prompt.json'):
            if (source / name).is_file():
                shutil.copyfile(source / name, trace / name)
                bindings.append(name)
        def ref(name):
            return {'path': name, 'sha256': file_sha256(trace / name), 'size': (trace / name).stat().st_size}
        atomic_json(trace / 'trace-index.json', {'identity': identity, 'transcript': ref('transcript.jsonl'),
                    'raw_trace': [ref(name) for name in raw_names], 'binding_evidence': [ref(name) for name in bindings],
                    'adapter': {'id': 'frozen-cli-scoring-input/v1'}})
        status_path = source / 'execution_status.json'
        if not status_path.exists():
            status_path = source.parent / 'execution_status.json'
        if status_path.is_symlink():
            raise ValueError('CLI_CASE_SESSION_EXECUTION_RECEIPT_INVALID')
        if manifest.get('recovery') and file_sha256(status_path) != manifest['recovery'].get('execution_status_sha256'):
            raise ValueError('CLI_CASE_SESSION_RECOVERY_STATUS_DRIFT')
        status = read_json(status_path)
        shutil.copyfile(status_path, trace / 'execution-status.json')
        index = read_json(trace / 'trace-index.json')
        index['binding_evidence'].append(ref('execution-status.json'))
        atomic_json(trace / 'trace-index.json', index)
        recovered = status.get('harness') == 'claudecode' and status.get('status') == 'timed_out' and transcript != source / 'transcript.jsonl'
        if not recovered and (status.get('status') not in {'finished', 'completed', 'success'}
                              or status.get('timed_out') or status.get('exit_code') not in (None, 0)):
            raise ValueError('CLI_CASE_SESSION_EXECUTION_NOT_COMPLETED')
        record = {'identity': identity, 'dataset': scope['dataset'], 'phase': 'COMPLETED',
                  'harness': {'id': status['harness'], 'version': status.get('harness_version')},
                  'model': {'requested_id': status.get('model')},
                  'execution': {'business_status': 'completed'},
                  'candidate': {'path': 'candidate/workspace', 'frozen_sha256': candidate_inventory['sha256'], 'drift_status': 'stable'},
                  'evidence': {'completeness': 'partial', 'missing': ['resource_metrics_complete_coverage'],
                               'transcript_path': 'trace/transcript.jsonl', 'trace_index_path': 'trace/trace-index.json'}}
        atomic_json(unit / 'execution-record.json', record)
        handoff = {'scene': 'general', 'unit_root': 'unit', 'execution_record': 'unit/execution-record.json',
                   **({'scoring_revision': scope['scoring_revision']} if 'scoring_revision' in scope else {}),
                   'scoring_package': 'scoring.zip', 'installed_skills': str(path / 'installed'),
                   'identity': identity, 'unit_sha256': digest(inventory(unit, allow_symlinks=True)),
                   'package_sha256': file_sha256(stage / 'scoring.zip'), 'source_manifest_sha256': digest(manifest)}
        atomic_json(stage / 'handoff.json', handoff)
        stage.rename(path)
    return handoff


def score_case(source, output, task, manifest, transcript, config, agentcube_config):
    from .e2e.general_reports import report_module
    if config['transport'] not in {'agentcube-desktop', 'docker-cli'} or task.get('managed_scoring') or config.get('judge_instructions'):
        raise ValueError('CLI_CASE_SESSION_UNSUPPORTED')
    fingerprint = digest(manifest)
    task_id = identifier(task['task_id'], 'task')
    binding = read_json(output / 'cli-execution-binding.json')
    fields = ('run_id', 'result_id', 'run_index', 'execution_version')
    if (any(type(binding.get(key)) is not int or binding[key] < 1 for key in fields)
            or binding.get('task_id') != task_id or binding.get('source_manifest_sha256') != file_sha256(source / 'manifest.json')):
        raise ValueError('CLI_CASE_SESSION_EXECUTION_BINDING_INVALID')
    identity = {'batch_id': f"cli-{binding['run_id']}", 'unit_id': 'candidate', 'task_id': task_id,
                'attempt_id': f"result-{binding['result_id']}-v{binding['execution_version']}"}
    identifier_hash = digest([str(output.resolve()), fingerprint, config])
    job_id = 'case-' + identifier_hash[:32]
    root = output / 'jobs' / job_id
    work = root / 'work'
    if (output / 'cancel.json').exists():
        raise ValueError('SCORING_CANCELLED')
    handoff = build_context(source, task, manifest, transcript, config, work, identity)
    item = {'task_id': task_id, 'key': task_id, 'unit_id': identity['unit_id'], 'run_index': binding['run_index'],
            'attempt_id': identity['attempt_id'], 'phase': 'COMPLETED', 'scene': 'general'}
    if (output / 'cancel.json').exists():
        raise ValueError('SCORING_CANCELLED')
    mark_scoring_stage('case_judge')
    seconds = int(limit_scoring_timeout(config['timeout_seconds']))
    if config['transport'] == 'docker-cli':
        profile = headless.normalize_config({key: val for key, val in config.items() if key in headless.CONFIG_KEYS})
        outcome = headless.score_one(source, item, {'tasks': [item], 'source': fingerprint}, profile,
                                    root, job_id, os.environ.get('E2E_SCORER_API_KEY', ''), prepared_context=handoff)
    else:
        profile = desktop_scoring._config(config)
        profile['timeout_seconds'] = max(1, seconds)
        if profile.get('chatgpt_scoring_auth') == 'subscription':
            desktop_scoring._verify_subscription_profile(profile)
        account = AgentCubeConfig.load(agentcube_config, template=profile['template'])
        outcome = desktop_scoring._job(source, item, profile, account, root, job_id, output / 'cancel.json')
    score_path = Path(outcome['score_path']) if outcome.get('score_path') else None
    if outcome.get('container_released') is not True or outcome.get('status') != 'valid':
        raise ValueError(outcome.get('error') or 'CLI_CASE_SESSION_GRADING_INCOMPLETE')
    if (outcome.get('verification') or {}).get('status') != 'PASS' or not score_path:
        raise ValueError('CLI_CASE_SESSION_VERIFICATION_MISSING')
    if not score_path.resolve().is_relative_to(work.resolve()) or score_path.is_symlink():
        raise ValueError('CLI_CASE_SESSION_RESULT_PATH_INVALID')
    score = read_json(score_path)
    if handoff.get('scoring_revision') and outcome.get('scoring_release') != handoff['scoring_revision']['scoring_dataset']['id']:
        raise ValueError('CLI_CASE_SESSION_SCORING_REVISION_DRIFT')
    if (file_sha256(score_path) != outcome.get('score_sha256')
            or score['identity'].get('unit_id') != identity['unit_id']
            or score['identity'].get('attempt_id') != outcome.get('scoring_attempt_id')
            or score['identity']['task_id'] != task_id or score['execution']['attempt_id'] != identity['attempt_id']
            or score['identity']['batch_id'] != identity['batch_id'] or score['result']['valid'] is not True):
        raise ValueError('CLI_CASE_SESSION_SCORE_IDENTITY_MISMATCH')
    core, _ = report_module()
    checkpoints = core.report_views.checkpoints(score, score_path, core.resolve_file, core.sha256_file)
    scores = {**checkpoints['values'], '_grading': {'protocol': 'general-e2e-per-case/v1', 'status': 'completed',
              'valid': True, 'checkpoints': score['evaluation']['criteria']}}
    receipt = {'schema': 'wildclawbench.cli-score/v1', 'scores': scores, 'config': config,
               'source_manifest_sha256': fingerprint, 'scoring': {'method': 'agent' if outcome.get('agent_used') else 'rules',
               **({'scoring_revision': handoff['scoring_revision']} if 'scoring_revision' in handoff else {}),
               'transport': config['transport'], 'harness': config['harness'], 'judge_session_mode': 'per_case',
               'judge_call_count': int(bool(outcome.get('agent_used'))),
               'verified_score': score_path.relative_to(output).as_posix(), 'verified_score_sha256': file_sha256(score_path)}}
    mark_scoring_stage('publish')
    atomic_json(output / 'score.json', scores)
    atomic_json(output / 'result.json', receipt)
    return scores
