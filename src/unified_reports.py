"""Verified, offline General/Web reports for CLI and desktop executions.

This is an explicit source adapter, not a synthetic General E2E submission.
The canonical report Skill supplies score statistics and existing renderers.
"""
from collections import defaultdict
from datetime import datetime, timezone
import copy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import uuid

from .e2e.common import E2EError, digest, file_sha256, read_json, atomic_json
from .e2e import general_reports as general
from .e2e.round_reports import aggregate_case
from .e2e import execution_resources
from .e2e.store import controller_lock
from .utils.task_parser import parse_task_md
from .utils.eval_provenance import _path_tree_sha256
from .e2e.artifacts import inventory
from . import report_layouts, report_observations, report_web, report_retries
from . import comparison_validity, report_versions, scoring_revision, workflow_report

SPEC = 'wildclawbench.unified-report-spec/v1'
SNAPSHOT = 'wildclawbench.unified-report-snapshot/v1'
REPORT = 'wildclawbench.unified-report/v2'
PREFLIGHT = 'wildclawbench.unified-report-preflight/v1'
CONTRACT_FIELDS = ('task_id', 'prompt', 'automated_checks', 'llm_judge_rubric',
                   'rubric_criteria', 'grading_type', 'grading_weights', 'judge_evidence', 'env', 'skills', 'warmup')


def describe():
    core, script = general.report_module()
    return {'schema': SPEC, 'snapshot_schema': SNAPSHOT, 'report_schema': REPORT,
            'retry_policy': report_retries.POLICY, 'retry_policy_sha256': file_sha256(Path(report_retries.__file__)),
            'preflight_schema':PREFLIGHT,
            'adapter_sha256': file_sha256(Path(__file__)), 'report_skill_sha256': file_sha256(script),
            'report_versions_sha256': file_sha256(Path(report_versions.__file__)),
            'scoring_revision_sha256': file_sha256(Path(scoring_revision.__file__)),
            'renderer_sha256': file_sha256(Path(general.__file__)),
            'execution_resources_sha256':file_sha256(Path(execution_resources.__file__)),
            'round_aggregation_sha256': file_sha256(Path(__file__).parent / 'e2e/round_reports.py'),
            'task_parser_sha256': file_sha256(Path(__file__).parent / 'utils/task_parser.py'),
            'presentation_schema':report_layouts.SCHEMA,
            'presentation_sha256':file_sha256(Path(report_layouts.__file__)),
            'observation_adapter_sha256':file_sha256(Path(report_observations.__file__)),
            'web_adapter_sha256':file_sha256(Path(report_web.__file__)),
            'workflow_adapter_sha256': file_sha256(Path(workflow_report.__file__)),
            'workflow_stream_sha256': file_sha256(Path(__file__).parent / 'agents/claudecode/workflow.py'),
            'comparison_schema':comparison_validity.SCHEMA,
            'comparison_adapter_sha256':file_sha256(Path(comparison_validity.__file__)),
            'web_reference_sha256':file_sha256(Path(report_web.reader().__file__)),
            'native_timing_sha256':file_sha256(Path(__file__).parent/'utils/task_timing.py'),
            'canonical_views_sha256':file_sha256(Path(core.report_views.__file__)),
            'canonical_scripts_sha256':digest({path.name:file_sha256(path) for path in sorted(script.parent.glob('*.py'))}),
            'reference_sha256':digest(core.report_views.load_references())}


def checked(ref, roots):
    path = Path(ref['path'])
    resolved = path.resolve()
    if not path.is_absolute() or '..' in path.parts or path.is_symlink() or not any(resolved.is_relative_to(Path(root).resolve()) for root in roots):
        raise ValueError('REPORT_SOURCE_PATH_INVALID')
    for root in roots:
        root = Path(root).absolute()
        if path.is_relative_to(root):
            current = root
            for part in path.relative_to(root).parts:
                current /= part
                if current.is_symlink():
                    raise ValueError('REPORT_SOURCE_SYMLINK')
            break
    else:
        raise ValueError('REPORT_SOURCE_PATH_INVALID')
    if not path.is_file() or file_sha256(path) != ref['sha256']:
        raise ValueError('REPORT_SOURCE_DRIFT')
    return path


def content(ref, roots):
    raw = checked(ref, roots).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ref['sha256']:
        raise ValueError('REPORT_SOURCE_DRIFT')
    return raw.decode('utf-8-sig')


def document(ref, roots):
    value = json.loads(content(ref, roots))
    if not isinstance(value, dict):
        raise ValueError('REPORT_SOURCE_OBJECT_REQUIRED')
    return value


def contract(task):
    value = {key: task.get(key) for key in CONTRACT_FIELDS}
    # The parser returns all keys; old frozen JSON may omit empty defaults.
    for key in ('automated_checks', 'llm_judge_rubric', 'grading_type', 'env', 'skills', 'warmup'):
        value[key] = value[key] or ''
    for key in ('rubric_criteria',):
        value[key] = value[key] or []
    for key in ('grading_weights', 'judge_evidence'):
        value[key] = value[key] or {}
    if not value['task_id'] or not isinstance(value['prompt'], str) or not value['prompt'].strip():
        raise ValueError('REPORT_FROZEN_TASK_MISSING')
    return value


def observation(value=None, basis='not collected'):
    known = type(value) in (int, float) and math.isfinite(value) and value >= 0
    return {'value': value if known else None, 'known_subtotal': value if known else None,
            'complete': known, 'status': 'complete' if known else 'unavailable',
            'coverage': {'known': 1 if known else 0, 'total': 1, 'unit': 'task_run'}, 'basis': basis}


def materials(source, item, task):
    original_task = item['task_file']['sha256']
    if item.get('web_materials'):
        spec=item['web_materials'];root=Path(spec['path'])
        if not spec.get('entries') or root.is_symlink() or not any(root.resolve().is_relative_to(Path(base).resolve()) for base in source['roots']):
            raise ValueError('REPORT_MATERIAL_IDENTITY_MISSING')
        expected={entry['path']:entry for entry in spec['entries']}
        actual={entry['path']:entry for entry in inventory(root) if entry['path']!='task-definition.json'}
        if set(expected)!=set(actual):raise ValueError('REPORT_MATERIAL_DRIFT')
        for name,entry in expected.items():
            if entry['kind']!=actual[name]['kind']:raise ValueError('REPORT_MATERIAL_DRIFT')
            if entry['kind']=='file':checked({'path':str(root/name),'sha256':entry['sha256']},source['roots'])
        return {'workspace_exec_sha256':_path_tree_sha256(root/'execution/workspace'),
                'ground_truth_sha256':_path_tree_sha256(root/'private-scoring')},original_task
    if source['kind'] == 'cli':
        value = document(item['provenance_file'], source['roots'])
        if value.get('provenance_status') != 'complete' or value.get('task_id') != item['task_id']:
            raise ValueError('REPORT_MATERIAL_IDENTITY_MISSING')
        cached = task.get('_contract_provenance')
        if cached and cached != value:
            raise ValueError('REPORT_CLI_PROVENANCE_MISMATCH')
        original_task = value.get('task_sha256')
        result = {key: value.get(key) for key in ('workspace_exec_sha256', 'ground_truth_sha256')}
    else:
        result = {}
        for key, spec in item.get('materials', {}).items():
            root = Path(spec['path'])
            if root.is_symlink() or not any(root.resolve().is_relative_to(Path(base).resolve()) for base in source['roots']):
                raise ValueError('REPORT_SOURCE_PATH_INVALID')
            expected = spec['entries']
            # Frozen task inputs can intentionally contain relative links (for
            # example bounded cleanup). Inventory link bytes without following
            # them, and admit only links declared in the original input seal.
            actual = inventory(root, allow_symlinks=any(entry['kind'] == 'symlink' for entry in expected))
            observed = {entry['path']: entry for entry in actual}
            if {(entry['path'].rstrip('/'), entry['kind']) for entry in actual} != {(entry['path'].rstrip('/'), entry['kind']) for entry in expected}:
                raise ValueError('REPORT_MATERIAL_DRIFT')
            for entry in expected:
                if entry['kind'] == 'file':
                    checked({'path': str(root / entry['path']), 'sha256': entry['sha256']}, source['roots'])
                elif entry['kind'] == 'symlink':
                    # Older input manifests bind link bytes by size/SHA only.
                    fields = ('size', 'sha256') + (('target',) if 'target' in entry else ())
                    if any(observed[entry['path']].get(field) != entry.get(field) for field in fields):
                        raise ValueError('REPORT_MATERIAL_DRIFT')
            result[key] = _path_tree_sha256(root)
    if set(result) != {'workspace_exec_sha256', 'ground_truth_sha256'} or any(
            not isinstance(value, str) or len(value) != 64 for value in [*result.values(), original_task]):
        raise ValueError('REPORT_MATERIAL_IDENTITY_MISSING')
    return result, original_task


def _conditions(source,item,receipt,files):
    roots=source['roots'];lineage=item.get('lineage') or {}
    profile=dict(receipt.get('config') or lineage.get('scoring_profile') or source.get('scorer') or {})
    if not profile.get('reader_revision'):profile['reader_revision']=lineage.get('score_reader_revision')
    if receipt.get('scoring',{}).get('rule_image_id'):profile['rule_image_id']=receipt['scoring']['rule_image_id']
    runtime=lineage.get('execution_runtime') or {}
    result={'client_version':runtime.get('harness_version',source.get('harness',{}).get('version')),'client_version_status':'recorded',
            'declared_client_version':lineage.get('declared_client_version'),
            'prompt_adaptation':lineage.get('prompt_adaptation'),'actual_prompt_bound':False}
    if item.get('execution_record'):
        record=document(item['execution_record'],roots)
        result['client_version']=record.get('harness',{}).get('version')
        if item.get('collector_identity_file'):
            diagnostics=document(item['collector_identity_file'],roots)
            result['collector_client_version']=diagnostics.get('product_version')
            check = diagnostics.get('client_identity_check')
            if isinstance(check, dict):
                result['client_identity_check'] = check
                result['client_version_conflict'] = check.get('status') == 'conflicting_records'
            files.append(item['collector_identity_file'])
        result['candidate_sha256']=record.get('candidate',{}).get('frozen_sha256')
        evidence_refs=[item['execution_record'],*[r for r in item.get('execution_files',[])
            if Path(r['path']).name.endswith(('.jsonl','trace-index.json','final-response.md'))]]
        for ref in evidence_refs:checked(ref,roots)
        if len(evidence_refs)>1:result['evidence_sha256']=digest(sorted(r['sha256'] for r in evidence_refs))
        if item.get('client_identity_files'):
            refs=item['client_identity_files']
            proofs = []
            for ref in refs:
                try:
                    proof = json.loads(content(ref, roots))
                except (json.JSONDecodeError, UnicodeDecodeError):
                    proof = None
                proofs.append(proof if isinstance(proof, dict) else {})
            files.extend(refs)
            keys=('executable_path','product_version','executable_sha256')
            if len(proofs) == 2 and all(p.get('profile') == 'wildclawbench.observed-windows-client/v1' for p in proofs):
                before, after = proofs
                if any(before.get(k) and after.get(k) and before[k] != after[k] for k in keys):
                    result['client_version_conflict'] = True
                elif all(before.get(k) and before[k] == after.get(k) for k in keys) and not result.get('client_version_conflict'):
                    result['client_version_conflict'] = any(v and v != after['product_version'] for v in
                        (result['client_version'], result.get('collector_client_version')))
                    result['client_version_observation_scope'] = 'installed_binary_and_process_path'
                    result.update(client_version=after['product_version'], client_version_status='observed'
                                  if after.get('running_path_verified') else 'recorded')
        if item.get('prompt_adaptation_file'):
            result['prompt_adaptation']=document(item['prompt_adaptation_file'],roots)
            files.append(item['prompt_adaptation_file'])
        if item.get('effective_prompt_file') and item.get('prompt_binding_file'):
            prompt=item['effective_prompt_file'];checked(prompt,roots)
            proof=document(item['prompt_binding_file'],roots)
            if (prompt['sha256']!=record.get('prompt',{}).get('sha256')
                    or proof.get('native_binding',{}).get('prompt_sha256')!=prompt['sha256']
                    or proof.get('identity',{}).get('attempt_id')!=record.get('identity',{}).get('attempt_id')):
                raise ValueError('REPORT_EXECUTION_PROMPT_UNBOUND')
            files.extend([prompt,item['prompt_binding_file']]);result['actual_prompt_bound']=True
    if item.get('input_manifest'):
        path=checked(item['input_manifest'],roots);manifest=document(item['input_manifest'],roots)
        if manifest.get('schema')=='wildclawbench.cli-scoring-input/v1':
            from .cli_scoring import input_inventory
            try:
                observed=[r for r in input_inventory(path.parent) if r['path']!='manifest.json']
            except (ValueError,OSError,E2EError) as error:
                raise ValueError('REPORT_CLI_SCORING_PAYLOAD_DRIFT') from error
            if observed!=manifest.get('files'):raise ValueError('REPORT_CLI_SCORING_PAYLOAD_DRIFT')
            workspace=[r for r in manifest['files'] if r['path'].startswith('workspace/')]
            result['candidate_sha256']=digest(workspace)
            result['evidence_sha256']=digest(manifest['files'])
            result['scoring_input_status']='verified'
            transcript=path.parent/'transcript.jsonl'
            if transcript.is_dir():result['normalized_transcript_status']='legacy_directory'
            else:
                from .cli_scoring_inputs import read_scoring_transcript
                try:
                    read_scoring_transcript(transcript)
                    result['normalized_transcript_status']='readable'
                except ValueError:result['normalized_transcript_status']='invalid'
        elif manifest.get('schema') is None and not manifest.get('execution_prompt'):
            # Early report adapters accepted task-only manifests. Keep their
            # original source checks, but never certify a candidate from them.
            result['scoring_input_status']='legacy_metadata_only'
        else:raise ValueError('REPORT_CLI_SCORING_INPUT_SCHEMA_UNSUPPORTED')
        if not profile.get('rule_image_id'):profile['rule_image_id']=manifest.get('image')
        if manifest.get('execution_prompt'):
            from .cli_scoring_inputs import read_scoring_transcript
            from .execution_evidence import verify_frozen_prompt
            proof=verify_frozen_prompt(path.parent,document(item['task_file'],roots),read_scoring_transcript(path.parent/'transcript.jsonl'))
            if proof!=manifest['execution_prompt']:raise ValueError('REPORT_EXECUTION_PROMPT_UNBOUND')
            result['actual_prompt_bound']=True;result['prompt_adaptation']=proof.get('adaptation')
            result['tested_reasoning_effort_requested']=proof.get('tested_reasoning_effort_requested')
            if proof.get('workflow_prompt_profile'):
                result['workflow_prompt_profile'] = proof['workflow_prompt_profile']
    result['scoring_runtime']=comparison_validity.runtime_identity(profile)
    return result


def _apply_scoring_revision(row, source, score_ref, standard):
    """Use the actual verified judge input, never the job's requested version."""
    roots = source['roots']
    folder = checked(score_ref, roots).parent
    attempt_path = folder / 'attempt-manifest.json'
    if attempt_path.is_symlink():
        raise ValueError('REPORT_SOURCE_SYMLINK')
    if not attempt_path.is_file():
        return
    manifest_ref = {'path': str(attempt_path), 'sha256': file_sha256(attempt_path)}
    manifest = document(manifest_ref, roots)
    revision = manifest.get('source', {}).get('scoring_revision')
    if revision is None:
        return
    ident = standard['identity']
    execution = standard['execution']
    audit_path = folder / 'score-audit.json'
    if audit_path.is_symlink() or not audit_path.is_file():
        raise ValueError('REPORT_SCORING_REVISION_INVALID')
    audit_ref = {'path': str(audit_path), 'sha256': file_sha256(audit_path)}
    audit = document(audit_ref, roots)
    expected = {'task_id': row['task_id'], 'unit_id': ident['unit_id'], 'batch_id': ident['batch_id'],
                'scoring_attempt_id': ident['attempt_id'], 'execution_attempt_id': execution['attempt_id']}
    if source['kind'] == 'cli':
        bound_attempt = ident['batch_id'] + '-' + execution['attempt_id']
    else:
        bound_attempt = execution['attempt_id']
    hashes = revision['scoring_digests']
    sealed = manifest.get('digests', {})
    if (standard.get('dataset') != revision['execution_dataset']
            or manifest.get('dataset') != standard['dataset'] or manifest.get('identity') != expected
            or row['execution_attempt_id'] != bound_attempt
            or ident['unit_id'] != row['lineage'].get('unit_id', ident['unit_id'])
            or not execution.get('record_sha256') or execution['record_sha256'] != sealed.get('execution_record_sha256')
            or audit.get('identity') != expected or audit.get('status') != 'completed'
            or audit.get('score_sha256') != score_ref['sha256']
            or audit.get('source', {}).get('attempt_manifest_sha256') != manifest_ref['sha256']
            or sealed.get('task_sha256') != hashes['task_sha256']
            or sealed.get('contract_sha256') != hashes['scoring_contract_sha256']
            or sealed.get('private_scoring_tree_sha256') != hashes['private_scoring_sha256']):
        raise ValueError('REPORT_SCORING_REVISION_INVALID')
    row['lineage']['files'].extend([manifest_ref, audit_ref])
    _record_revision(row, source, folder / 'private', revision, manifest['private_scoring'])


def _record_revision(row, source, private, revision, private_meta):
    roots = source['roots']
    refs = []
    hashes = revision['scoring_digests']
    original = revision['execution_digests']
    old = row['task_definition']
    if (revision.get('task_id') != row['task_id']
            or revision['execution_dataset']['id'] != source['dataset'].get('release')
            or not revision['scoring_dataset'].get('id') or not revision['scoring_dataset'].get('digest')
            or original['task_sha256'] != old['source_task_sha256']
            or any(original[k] != hashes[k] for k in ('prompt_sha256', 'workspace_exec_sha256', 'execution_contract_sha256'))):
        raise ValueError('REPORT_SCORING_REVISION_INVALID')
    for name, key in [('task.md', 'task_sha256'), ('contract.json', 'scoring_contract_sha256')]:
        refs.append({'path': str(private / name), 'sha256': hashes[key]})
        checked(refs[-1], roots)
    entries = private_meta['entries']
    if digest({'algorithm': 'wildclawbench.dataset-tree-sha256/v1', 'entries': entries}) != hashes['private_scoring_sha256']:
        raise ValueError('REPORT_SCORING_REVISION_INVALID')
    for entry in private_meta.get('workspace_entries', entries):
        if entry.get('type', entry.get('kind')) == 'file':
            file = private / 'gt' / entry['path']
            if not file.resolve().is_relative_to((private / 'gt').resolve()):
                raise ValueError('REPORT_SOURCE_PATH_INVALID')
            refs.append({'path': str(file), 'sha256': entry['sha256']})
            checked(refs[-1], roots)
    target_materials = {**old['materials'], 'ground_truth_sha256': scoring_revision.path_digest(entries)}
    if not private_meta.get('storage') and _path_tree_sha256(private / 'gt') != target_materials['ground_truth_sha256']:
        raise ValueError('REPORT_SCORING_REVISION_INVALID')
    definition = contract(parse_task_md(private / 'task.md', raw=content(refs[0], roots)))
    if definition['task_id'] != row['task_id'] or definition['prompt'] != old['prompt']:
        raise ValueError('REPORT_SCORING_REVISION_INVALID')
    row['lineage'].update(scoring_revision=revision, execution_contract_materials=old['materials'],
                          execution_contract_sha256=old['contract_sha256'], execution_task_sha256=old['source_task_sha256'])
    row['lineage']['files'].extend(refs)
    old.update(field_digests=report_versions.field_digests(definition),
               source_task_sha256=hashes['task_sha256'], contract_sha256=digest(definition),
               materials=target_materials, rubric=definition['llm_judge_rubric'], automated_checks=definition['automated_checks'])
    row['lineage'].update(contract_sha256=old['contract_sha256'], materials=target_materials)


def _workflow_observations(row, item, roots, core):
    """Resolve only the selected attempt, before aggregating generic and Workflow tables."""
    evidence = item.get('workflow_evidence') or {}
    resource = row['resource']
    workflow = {}
    if evidence.get('claude_receipt') or evidence.get('claude_stream'):
        native = document(evidence['claude_receipt'], roots) if evidence.get('claude_receipt') else {}
        if stream := evidence.get('claude_stream'):
            from .agents.claudecode.workflow import native_receipt
            try:
                with checked(stream, roots).open(encoding='utf-8-sig', newline='\n') as lines:
                    replayed = native_receipt(lines)
            except UnicodeError:
                replayed = None
            if replayed:
                if native.get('session_id') and native['session_id'] != replayed['session_id']:
                    raise ValueError('REPORT_WORKFLOW_SESSION_MISMATCH')
                # Older collectors retained agent counts but dropped run outcomes.
                native = {**native, **replayed}
        workflow = workflow_report.claude_observation(native)
        duration = native.get('workflow_process_duration_seconds')
        if not resource['agent_duration_seconds']['complete'] and type(duration) in (int, float) and math.isfinite(duration) and duration >= 0:
            resource['agent_duration_seconds'] = observation(duration, '原执行 ClaudeCode 进程启动至退出')
    elif evidence.get('astudio_trajectories'):
        try:
            trajectories = []
            for trace_ref in evidence['astudio_trajectories']:
                with checked(trace_ref, roots).open(encoding='utf-8-sig', newline='\n') as lines:
                    trajectories.append([json.loads(line) for line in lines if line.strip()])
            if all(isinstance(event, dict) for log in trajectories for event in log):
                workflow = workflow_report.astudio_observation(
                    evidence.get('main_thread_id'), trajectories, complete=evidence.get('complete') is True)
        except (UnicodeError, json.JSONDecodeError):
            workflow = {}
    row['workflow'] = workflow or {'trigger_status': 'unverified'}
    # A main-only token counter is not an all-session total, even when it
    # comes from a successful terminal event. Keep the subtotal separate.
    tokens = workflow.get('tokens')
    for field in ('input_tokens', 'output_tokens', 'total_tokens'):
        if tokens:
            resource[field] = observation(tokens[field], 'Workflow 主会话及全部子会话去重汇总')
        else:
            partial = resource[field].get('known_subtotal')
            resource[field] = core.metric_observation(None, field)
            if partial is not None:
                resource[field].update(status='partial', known_subtotal=partial, basis='仅核实部分执行用量')
    row['resource_collection_status'] = execution_resources.status(resource)


def _row(source, item, core):
    from . import confirmed_candidate_failure

    roots = source['roots']
    if 'scoring_revision' in (item.get('lineage') or {}):
        raise ValueError('REPORT_SCORING_REVISION_INVALID')
    state = item['score_status']
    receipt = document(item['score_file'], roots) if state == 'valid' else {}
    confirmed = receipt.get('schema') == confirmed_candidate_failure.SCHEMA
    task_ref = item.get('task_file')
    if task_ref:
        task_path = checked(task_ref, roots)
        task = document(task_ref, roots) if item['task_format'] == 'cli-json' else parse_task_md(task_path, raw=content(task_ref, roots))
    elif confirmed and source['kind'] == 'cli':
        task = {}
    else:
        raise ValueError('REPORT_FROZEN_TASK_MISSING')
    is_web=str(task.get('metric_profile','')).startswith(('web-','artifactsbench')) or 'web-site-gen' in task.get('tags',[])
    scene=source.get('scene','general')
    if task_ref and (scene=='web')!=is_web:raise ValueError('REPORT_SCENARIO_MISMATCH')
    definition = contract(task) if task_ref else {}
    if task_ref and definition['task_id'] != item['task_id']:
        raise ValueError('REPORT_TASK_IDENTITY_MISMATCH')
    definition_available = bool(task_ref and (not confirmed or source['kind'] == 'e2e' or item.get('input_manifest')))
    material_hashes, original_task = materials(source, item, task) if definition_available else ({}, None)
    files = ([task_ref] if task_ref else []) + item.get('files', [])
    if item.get('provenance_file'):
        files.append(item['provenance_file'])
    for ref in files:
        checked(ref, roots)
    score, judge, native_web = None, None, False
    standard_ref, standard = None, None
    checkpoint_values = {'values':{},'sources':[]}
    web_metrics={}
    frozen_web_profile = task.get('metric_profile')
    if scene == 'web' and frozen_web_profile == report_web.WEB_3D:
        web_metrics['profile'] = frozen_web_profile
    if state == 'valid':
        native_web=scene=='web' and receipt.get('schema_version')=='wildclawbench.web-e2e-task-score/v1'
        if confirmed:
            if item['execution_status'] not in {'failed', 'timeout'}:
                raise ValueError('REPORT_CANDIDATE_FAILURE_EXECUTION_NOT_CLOSED')
            score = confirmed_candidate_failure.verify(receipt, task_id=item['task_id'],
                attempt_id=item['execution_attempt_id'], version=item.get('execution_version', 1))
            if 'retry_attempts' in item:
                matching = [a for a in item['retry_attempts'] if a['attempt_id'] == item['execution_attempt_id']]
                if (len(matching) != 1 or matching[0].get('confirmation') != receipt
                        or matching[0].get('receipt_sha256') != item['score_file']['sha256']):
                    raise ValueError('REPORT_RETRY_HISTORY_INVALID')
            elif source['kind'] == 'e2e':
                bound = document(item['score_set_file'], roots)
                if not any(entry.get('execution_key') == item['execution_key']
                           and entry.get('execution_attempt_id') == item['execution_attempt_id']
                           and (entry.get('candidate_failure') or {}).get('sha256') == item['score_file']['sha256']
                           for entry in bound.get('executions', [])):
                    raise ValueError('REPORT_E2E_SCORE_IDENTITY_MISMATCH')
            judge = {'protocol': confirmed_candidate_failure.METHOD}
            if scene == 'web':
                web_metrics.update(profile=frozen_web_profile, score=0, raw_score=0)
        elif native_web:
            if source['kind']!='e2e':raise ValueError('REPORT_WEB_PROFILE_MISSING')
            if receipt.get('identity',{}).get('task_id')!=item['task_id']:raise ValueError('REPORT_TASK_IDENTITY_MISMATCH')
            if source['kind']=='e2e':
                bound=document(item['score_set_file'],roots)
                matches=[entry for entry in bound.get('executions',[]) if entry['execution_key']==item['execution_key']]
                if len(matches)!=1 or matches[0].get('execution_attempt_id')!=item['execution_attempt_id'] or matches[0].get('score_sha256')!=item['score_file']['sha256']:
                    raise ValueError('REPORT_E2E_SCORE_IDENTITY_MISMATCH')
            web_metrics=report_web.measurement(receipt,source['kind']);score=web_metrics['score']
            if report_web.WEB_3D in (frozen_web_profile, web_metrics['profile']) and web_metrics['profile'] != frozen_web_profile:
                raise ValueError('REPORT_WEB_FROZEN_PROFILE_MISMATCH')
            provenance=receipt.get('provenance') or {}
            native_workspace=report_web.source_workspace_sha(item['web_materials']['entries'])
            for key,expected in [('task_sha256',original_task),('workspace_exec_sha256',native_workspace)]:
                if provenance.get(key) is not None and provenance[key]!=expected:raise ValueError('REPORT_WEB_PROVENANCE_MISMATCH')
            if item['total_score'] not in {web_metrics['raw_score'],score}:raise ValueError('REPORT_SCORE_VALUE_MISMATCH')
            judge={'protocol':web_metrics['profile'],'harness':source['scorer'].get('harness'),'model':source['scorer'].get('model')}
        elif source['kind'] == 'cli':
            if receipt.get('schema') == 'wildclawbench.cli-score/v1' and not item.get('input_manifest'):
                raise ValueError('REPORT_CLI_SCORING_INPUT_MISSING')
            if item.get('input_manifest'):
                manifest = document(item['input_manifest'], roots)
                if receipt.get('source_manifest_sha256') != digest(manifest):
                    raise ValueError('REPORT_CLI_SCORING_INPUT_MISMATCH')
                matches = [entry for entry in manifest.get('files', []) if entry.get('path') == 'task.json']
                if len(matches) != 1 or matches[0].get('sha256') != item['task_file']['sha256']:
                    raise ValueError('REPORT_CLI_FROZEN_TASK_MISMATCH')
            scores = receipt.get('scores') if receipt.get('schema') == 'wildclawbench.cli-score/v1' else receipt
            grading = scores.get('_grading') or {}
            verified=None
            if grading.get('protocol')=='managed-case-score/v1':
                from src.managed_cases.scoring import verify_score
                path=checked(item['score_file'],roots).parent
                if not item.get('input_manifest'):raise ValueError('REPORT_MANAGED_INPUT_MISSING')
                verified=verify_score(checked(item['input_manifest'],roots).parent,path)
                if verified['total_score']!=scores['overall_score']:raise ValueError('REPORT_MANAGED_SCORE_INVALID')
            if scores.get('error') or scores.get('llm_error') or grading.get('status') in {'failed', 'evaluator_failed'}:
                raise ValueError('REPORT_CLI_SCORE_INVALID')
            if str(grading.get('llm_notes', '')).lstrip().startswith('judge failed:'):
                raise ValueError('REPORT_CLI_SCORE_INVALID')
            score = scores.get('overall_score')
            checkpoint_values['values']={key:value for key,value in scores.items()
                if type(value) in (int,float) and math.isfinite(value)}
            for criterion in task.get('rubric_criteria',[]):
                key=criterion['key']
                if key in checkpoint_values['values']:
                    checkpoint_values['values'].setdefault('llm_judge.'+key,checkpoint_values['values'][key])
            judge = {'protocol':grading.get('protocol'),'template_revision_id':(verified or {}).get('template_revision_id'),'template_sha256':grading.get('template_sha256'),'context_sha256':grading.get('context_sha256'), 'receipt_schema': receipt.get('schema', 'legacy-cli-score'),
                     **{key: receipt.get('config', {}).get(key) for key in ('harness', 'model', 'reasoning_effort')}}
            if grading.get('protocol') == 'general-e2e-per-case/v1':
                folder = checked(item['score_file'], roots).parent
                runtime = receipt['scoring']
                path = core.resolve_file(folder, runtime['verified_score'], 'case session score')
                standard_ref = {'path': str(path), 'sha256': runtime['verified_score_sha256']}
                standard = document(standard_ref, roots)
                if (standard['identity']['task_id'] != item['task_id'] or standard['result'].get('valid') is not True
                        or standard['result'].get('total_score') != score):
                    raise ValueError('REPORT_CLI_CASE_SESSION_SCORE_DRIFT')
                files.append(standard_ref)
                checkpoint_values = core.report_views.checkpoints(standard, path, core.resolve_file, core.sha256_file)
                for ref in checkpoint_values['sources']:
                    extra = core.resolve_file(path.parent, ref['path'], 'checkpoint source')
                    reference = {'path': str(extra), 'sha256': ref['sha256']}
                    checked(reference, roots)
                    files.append(reference)
            if scene=='web':web_metrics=report_web.measurement(receipt,source['kind'])
        else:
            standard_ref, standard = item['score_file'], receipt
            if (receipt.get('identity', {}).get('task_id') != item['task_id']
                    or receipt.get('execution', {}).get('attempt_id') != item['execution_attempt_id']
                    or receipt.get('result', {}).get('valid') is not True
                    or receipt.get('evaluation', {}).get('status') != 'completed'):
                raise ValueError('REPORT_E2E_SCORE_IDENTITY_MISMATCH')
            score = receipt['result'].get('total_score')
            judge = receipt.get('judge')
            checkpoint_values=core.report_views.checkpoints(receipt,checked(item['score_file'],roots),core.resolve_file,file_sha256)
            for ref in checkpoint_values.get('sources',[]):
                extra=core.resolve_file(Path(item['score_file']['path']).parent,ref['path'],'checkpoint source')
                reference={'path':str(extra),'sha256':ref['sha256']};checked(reference,roots);files.append(reference)
            if receipt.get('schema')=='wildclawbench.managed-e2e-score/v1':
                from src.managed_cases.scoring import verify_score
                path=checked(item['score_file'],roots).parent
                verified=verify_score(path/'input',path/'grading')
                if verified['total_score']!=score:raise ValueError('REPORT_MANAGED_SCORE_INVALID')
            if item.get('scoring_attempt_id') and receipt['identity'].get('attempt_id') != item['scoring_attempt_id']:
                raise ValueError('REPORT_E2E_SCORE_IDENTITY_MISMATCH')
            original_dataset = source['dataset'].get('original')
            if original_dataset and receipt.get('dataset') != original_dataset:
                raise ValueError('REPORT_DATASET_VERSION_MISMATCH')
        if type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 1 or (not native_web and score != item['total_score']):
            raise ValueError('REPORT_SCORE_VALUE_MISMATCH')
        files.append(item['score_file'])
        if not confirmed and scene in {'general', 'workflow'} and (definition['grading_type'] == 'automated' or receipt.get('scoring', {}).get('method') == 'rules'):
            judge = {'protocol': 'not-required', 'model': None, 'reasoning_effort': None}
    elif state not in {'unscored', 'evaluation_error'} or item.get('total_score') is not None:
        raise ValueError('REPORT_SCORE_STATE_INVALID')
    meta = item.get('metadata') or {}
    resource = {field: core.metric_observation(None, field) for field, _, _ in core.RESOURCE_FIELDS}
    # Only explicit original execution fields are used, never judge usage or a
    # native duration inferred from the orchestration duration.
    for field, value in (item.get('resources') or {}).items():
        if field in resource:
            resource[field] = observation(value, item.get('resource_basis',{}).get(field,source['kind'] + ' frozen execution receipt'))
            if resource[field]['complete'] and item.get('resource_status',{}).get(field) in {'observed','inferred'}:
                resource[field]['status']=item['resource_status'][field]
            if resource[field]['complete'] and item.get('resource_status', {}).get(field) == 'partial':
                resource[field].update(value=None, complete=False, status='partial',
                                       coverage={'known': 0, 'total': 1, 'unit': 'task_run'})
    if source['kind']=='e2e' and scene=='web' and state=='valid' and native_web:
        collection=receipt.get('usage',{}).get('collection',{})
        for field,group,_ in core.RESOURCE_FIELDS:
            value=receipt.get({'requests':'usage','timing':'execution'}.get(group,group),{}).get(field)
            status=collection.get('metrics',{}).get(field,{}).get('status','legacy')
            if status in {'observed','inferred','legacy'}:
                resource[field]=observation(value,'原执行 Web 回执：'+status)
                if resource[field]['complete']:resource[field]['status']=status
            elif status=='partial':
                resource[field]=observation(None,'原执行 Web 回执：部分统计')
                known=collection.get('known_subtotals',{}).get(field,value)
                if type(known) in (int,float) and math.isfinite(known) and known>=0:resource[field].update(known_subtotal=known,status='partial')
        tools={'status':'unavailable','total':resource['call_count']['value'],'by_tool':{}}
    else:tools=report_observations.enrich(source,item,core,resource,files,checked,observation)
    if frozen_web_profile == report_web.WEB_3D:
        # Native timing is independent of judge completion and of flow timing.
        if source['kind'] == 'e2e':
            resource['agent_duration_seconds'] = core.metric_observation(None, 'agent_duration_seconds')
        if not item.get('native_execution') and (native_ref := item.get('native_web_resource_metrics')):
            native = document(native_ref, roots)
            origin = native.get('identity') or {}
            if origin.get('attempt_id') != item['execution_attempt_id'] or origin.get('task_id') != item['task_id']:
                raise ValueError('REPORT_EXECUTION_RESOURCE_IDENTITY')
            for field in ('agent_duration_seconds','total_tokens','request_count','call_count'):
                resource[field] = core.metric_observation(native, field)
        criteria = task.get('criteria') or definition.get('rubric_criteria') or web_metrics.get('criteria', [])
        web_metrics['applicable_secondary'] = sorted({c['secondary'] for c in criteria if c.get('secondary')})
    if source['kind'] == 'e2e' and (native := item.get('native_execution')):
        identity = native['identity']
        if (identity['task_id'] != item['task_id'] or identity['attempt_id'] != item['execution_attempt_id']
                or identity['unit_id'] != source['selection']['unit_id']):
            raise ValueError('REPORT_EXECUTION_RESOURCE_IDENTITY')
        root = checked(native['seal'], roots).parent
        for ref in native['files'].values():
            if not checked(ref, roots).is_relative_to(root):
                raise ValueError('REPORT_SOURCE_PATH_INVALID')
        tools = execution_resources.project(core, root, identity, resource, tools)
    row = {'run_id': source['id'] + '::r' + str(item['run_index']) + '::' + item['task_id'],
        'unit_id': source['id'], 'task_id': item['task_id'], 'task_name': meta.get('name') or item['task_id'],
        'scene':scene,'web_metrics':web_metrics,
        'execution_cost_usd':receipt.get('usage',{}).get('cost_usd') if scene=='web' and state=='valid' else item.get('resources',{}).get('cost_usd'),
        'execution_format_accuracy':receipt.get('tools',{}).get('format_accuracy') if scene=='web' and state=='valid' else None,
        'category': meta.get('category') or task.get('category') or 'unknown',
        'difficulty':receipt.get('identity',{}).get('difficulty',meta.get('difficulty')) if scene=='web' and state=='valid' and native_web else meta.get('difficulty'),
        'modality': meta.get('modality') or task.get('modality'),
        'execution_mode': 'automatic', 'harness': source['harness'], 'model': source['model'],
        'human_assistance': {'mode': 'automatic'}, 'execution_attempt_id': item['execution_attempt_id'],
        'execution_phase': item.get('execution_phase'), 'execution_status':
            receipt.get('execution',{}).get('status',item['execution_status']) if scene=='web' and state=='valid' and native_web else item['execution_status'],
        'execution_error': item.get('execution_error'), 'execution_started_at': None, 'execution_finished_at': None,
        'timing_clock_comparable': False, 'evidence_completeness': item.get('evidence_completeness', 'partial'),
        'score_status': state, 'scoring_attempt_id': item.get('scoring_attempt_id'), 'judge': judge,
        'components': receipt.get('components') if state=='valid' else None,
        'evaluation': {'status': 'completed', 'candidate_failure': receipt} if confirmed else receipt.get('evaluation') if state=='valid' else None,
        'total_score': score, 'invalid_reason': item.get('error'),
        'resource_collection_status': execution_resources.status(resource),
        'resource': resource, 'checkpoints': checkpoint_values,
        'tool_calls': tools,
        'task_definition': {'task_id': item['task_id'], 'status': 'complete' if definition_available else 'unavailable',
            'field_digests': report_versions.field_digests(definition),
            'prompt': definition.get('prompt'), 'task_sha256': (task_ref or {}).get('sha256'), 'source_task_sha256': original_task,
            'contract_sha256': digest(definition), 'materials': material_hashes,
            'rubric': definition.get('llm_judge_rubric'), 'automated_checks': definition.get('automated_checks')},
        'run_index': item['run_index'], 'execution_version': item.get('execution_version', 1),
        'score_version': item.get('score_version'),
        'conditions':_conditions(source,item,receipt,files),
        'lineage': {**item.get('lineage', {}), 'source_kind': source['kind'], 'source_id': source['id'],
            'source_batch_id': source['id'].split('-s')[0], 'source_unit_id': source['id'],
            'score_operation_id': source['id'], 'contract_sha256': digest(definition), 'materials': material_hashes, 'files': files}}
    if (source.get('dataset') or {}).get('id') == workflow_report.DATASET:
        if native_ref := item.get('workflow_resource_metrics'):
            native = document(native_ref, roots)
            identity = native.get('identity') or {}
            if identity.get('task_id') != item['task_id'] or identity.get('attempt_id') != item['execution_attempt_id']:
                raise ValueError('REPORT_EXECUTION_RESOURCE_IDENTITY')
            resource['agent_duration_seconds'] = core.metric_observation(native, 'agent_duration_seconds')
        _workflow_observations(row, item, roots, core)
    if 'retry_attempts' in item:
        if 'candidate_retry_limit' in item:
            row['candidate_retry_limit'] = item['candidate_retry_limit']
        row['retry_attempts'] = item['retry_attempts']
        report_retries.validate(row)
    if standard_ref and scene == 'general':
        _apply_scoring_revision(row, source, standard_ref, standard)
    elif scene == 'general' and source['kind'] == 'cli' and state == 'valid' and not confirmed:
        revision = (receipt.get('scoring') or {}).get('scoring_revision')
        if revision:
            from eval_general_e2e.datasets import bundle
            private = checked(item['score_file'], roots).parent / 'selected-scoring'
            if private.is_symlink() or (private / 'gt').is_symlink():
                raise ValueError('REPORT_SOURCE_SYMLINK')
            tree, _ = bundle._tree_materials(private / 'gt', 'gt')
            _record_revision(row, source, private, revision, tree)
    return row


def evaluation_goal(source):
    value = source.get('evaluation_goal', '')
    if not isinstance(value, str) or len(value) > 500 or any(ord(c) < 32 and c not in '\r\n\t' for c in value):
        raise ValueError('REPORT_GOAL_INVALID')
    goal = ' '.join(value.split())
    return {'evaluation_goal': goal} if goal else {}


def prepare(spec):
    if spec.get('schema') != SPEC or not spec.get('units'):
        raise ValueError('REPORT_REQUEST_INVALID')
    core, _ = general.report_module()
    units, seen = [], set()
    scenes=set()
    for source in spec['units']:
        if source['id'] in seen or source['kind'] not in {'cli', 'e2e'}:
            raise ValueError('REPORT_SOURCE_DUPLICATE')
        seen.add(source['id'])
        identity = {'id': source['dataset'].get('id'), 'release': source['dataset'].get('release')}
        if not identity['id']:
            raise ValueError('REPORT_DATASET_IDENTITY_MISSING')
        rows, keys = [], set()
        for item in source['rows']:
            key = (item['task_id'], item['run_index'])
            if key in keys or type(item['run_index']) is not int or item['run_index'] < 1:
                raise ValueError('REPORT_ROUND_DUPLICATE_OR_INVALID')
            keys.add(key)
            row = _row(source, item, core)
            scenes.add(row['scene'])
            if len(scenes)>1:raise ValueError('REPORT_SCENARIO_MISMATCH')
            rows.append(row)
        units.append({'id': source['id'], 'kind': source['kind'], 'label': source['label'],
            'unit_display': source.get('unit_display', {}),
            'dataset': source['dataset'], 'harness': source['harness'], 'model': source['model'],
            'scorer': source['scorer'], 'selection': source['selection'], 'rows': rows})
    dataset, versions, expected_tasks = report_versions.summarize(units)
    result = {'schema': SNAPSHOT, 'name': spec['name'], **evaluation_goal(spec), 'dataset': dataset, 'units': units,'scene':next(iter(scenes)),
              'task_ids': expected_tasks, 'version_comparison': versions, 'reader': describe(), 'aggregation': 'case-valid-rounds/v1'}
    if not any(row['score_status'] == 'valid' for unit in units for row in unit['rows']):
        raise ValueError('REPORT_NO_VALID_SCORES')
    if scenes=={'web'}:
        profiles={row.get('web_metrics',{}).get('profile') for unit in units for row in unit['rows'] if row.get('web_metrics',{}).get('profile')}
        if len(profiles)!=1 or not profiles.issubset(report_web.PROFILES):raise ValueError('REPORT_WEB_PROFILE_UNSUPPORTED')
    result['comparison']=comparison_validity.assess(result['units'])
    result['snapshot_sha256'] = digest(result)
    return result


def validate_snapshot(snapshot):
    value = copy.deepcopy(snapshot)
    checksum = value.pop('snapshot_sha256', None)
    if value.get('schema') != SNAPSHOT or checksum != digest(value):
        raise ValueError('REPORT_SNAPSHOT_DRIFT')
    if value.get('aggregation') != 'case-valid-rounds/v1':
        raise ValueError('REPORT_AGGREGATION_INVALID')
    if not value.get('units') or len({unit['id'] for unit in value['units']}) != len(value['units']):
        raise ValueError('REPORT_SOURCE_DUPLICATE')
    current = value['dataset'].get('identity_mode') == report_versions.MODE
    if current:
        dataset, versions, tasks = report_versions.summarize(value['units'])
        if (dataset != value['dataset'] or versions != value.get('version_comparison')
                or tasks != value['task_ids']):
            raise ValueError('REPORT_DATASET_VERSION_MISMATCH')
    elif value['dataset'].get('identity_mode') != 'selected-frozen-contracts-and-materials/v1':
        raise ValueError('REPORT_DATASET_VERSION_MISMATCH')
    definitions = {}
    for unit in value['units']:
        if not current and set(value['task_ids']) != {row['task_id'] for row in unit['rows']}:
            raise ValueError('REPORT_TASK_SCOPE_MISMATCH')
        seen = set()
        for row in unit['rows']:
            if 'retry_attempts' in row:
                report_retries.validate(row)
            key = row['task_id'], row['run_index']
            if key in seen or type(row['run_index']) is not int or row['run_index'] < 1 or row['unit_id'] != unit['id']:
                raise ValueError('REPORT_ROUND_DUPLICATE_OR_INVALID')
            seen.add(key)
            definition = row['task_definition']
            fingerprint = digest({'definition': definition['source_task_sha256'],
                'contract': definition['contract_sha256'], 'materials': definition['materials']})
            if definition['status'] == 'complete':
                if not current and row['task_id'] in definitions and definitions[row['task_id']] != fingerprint:
                    raise ValueError('REPORT_TASK_RUBRIC_OR_MATERIAL_MISMATCH')
                definitions[row['task_id']] = fingerprint
            else:
                from . import confirmed_candidate_failure
                receipt = (row.get('evaluation') or {}).get('candidate_failure') or {}
                if row['score_status'] != 'valid' or row['total_score'] != confirmed_candidate_failure.verify(
                        receipt, task_id=row['task_id'], attempt_id=row['execution_attempt_id'], version=row['execution_version']):
                    raise ValueError('REPORT_FROZEN_TASK_MISSING')
            if row['score_status'] == 'valid':
                number = row['total_score']
                if type(number) not in (int, float) or not math.isfinite(number) or not 0 <= number <= 1:
                    raise ValueError('REPORT_SCORE_VALUE_MISMATCH')
            elif row['score_status'] not in {'unscored', 'evaluation_error'} or row['total_score'] is not None:
                raise ValueError('REPORT_SCORE_STATE_INVALID')
    if not current and value['dataset']['digest'] != digest(definitions):
        raise ValueError('REPORT_DATASET_VERSION_MISMATCH')
    if value.get('comparison') is not None and value['comparison']!=comparison_validity.assess(value['units']):
        raise ValueError('REPORT_COMPARISON_CONDITIONS_DRIFT')
    return value


def _table(headers, rows, formats=None, notes=None):
    return {'headers': headers, 'rows': rows, 'formats': formats or {}, 'notes': notes or []}


def build(snapshot):
    frozen = validate_snapshot(snapshot)
    core, _ = general.report_module()
    units, tasks, rounds, overview, categories, difficulties, details, resources, lineage, configurations = [], [], [], [], [], [], [], [], [], []
    prepared = []
    for source in frozen['units']:
        by_task = defaultdict(list)
        for row in source['rows']:
            by_task[row['task_id']].append(row)
        cases = [aggregate_case(sorted(values, key=lambda row: row['run_index']), source['id']) for values in by_task.values()]
        stats = core.score_summary(cases)
        prepared.append((source, cases, stats))
    prepared.sort(key=lambda item: (item[2]['mean_score'] is None, -(item[2]['mean_score'] or 0), item[0]['id']))
    for source, cases, stats in prepared:
        model = source['model']
        model_label = model.get('requested_id') or model.get('display_name') or '未知模型'
        label = source['label']
        protocols = sorted({(row.get('judge') or {}).get('protocol') or '未记录' for row in source['rows'] if row['score_status'] == 'valid'})
        actual_templates=sorted({str((row.get('judge') or {}).get('template_revision_id')) for row in source['rows'] if (row.get('judge') or {}).get('template_revision_id') is not None})
        actual_template_hashes=sorted({(row.get('judge') or {}).get('template_sha256') for row in source['rows'] if (row.get('judge') or {}).get('template_sha256')})
        configurations.append([label, source['kind'], '大模型 API' if source['scorer'].get('transport') == 'api' else source['scorer'].get('harness'), source['scorer'].get('model'),
            source['scorer'].get('reasoning_effort'),source['scorer'].get('transport'),' / '.join(protocols),
            (source['scorer'].get('judge_template') or {}).get('template_revision_id') or ' / '.join(actual_templates) or '用例/场景冻结模板',
            ' / '.join(actual_template_hashes) or (source['scorer'].get('judge_template') or {}).get('template_sha256'),source['dataset'].get('release'), comparison_validity.session_label(source['scorer']), source['id']])
        units.append({'unit_id': source['id'], 'label': label, 'kind': source['kind'], 'harness': source['harness'],
            'unit_display': source.get('unit_display', {}),
            'model': model, 'scorer': source['scorer'], 'source': source['selection'], 'score': stats,
            'execution_mode':'automatic','resources':core.resource_summary(cases),'judge_groups':core.judge_groups(cases)})
        tasks.extend(cases);rounds.extend(source['rows'])
        overview.append([label, stats['mean_score'] * 100 if stats['mean_score'] is not None else None,
            len(cases), stats['valid_score_count'], stats['evaluation_error_count'], stats['unscored_count'],
            len(source['rows']), model_label, model.get('reasoning_effort'), source['harness']['id'], source['kind']])
        for target, field in ((categories, 'category'), (difficulties, 'difficulty')):
            for group in core.grouped_score(cases, field):
                target.append([label, group['mean_score'] * 100 if group['mean_score'] is not None else None,
                    group[field], group['frozen_task_run_count'], group['valid_score_count']])
        for row in source['rows']:
            details.append([label, row['task_id'], row['run_index'], row['execution_status'], row['score_status'],
                row['total_score'] * 100 if row['total_score'] is not None else None,
                row['execution_version'], row['score_version'], row['execution_attempt_id'], row['scoring_attempt_id'], row['invalid_reason']])
            for ref in row['lineage']['files']:
                lineage.append([source['id'], row['task_id'], row['run_index'], ref['path'], ref['sha256']])
        for field, entry in core.resource_summary(source['rows']).items():
            resources.append([label, entry['label'], entry['total'], entry['known_subtotal'], entry['status'],
                              entry['coverage']['known'], entry['coverage']['total'],entry['status_counts'].get('inferred',0),core.report_views.request_scope(source)])
    views = {
        '总览': _table(['比较对象', '总平均分 / 100', '用例数', '有效用例', '评分异常用例', '未评分用例', '原执行轮次', '模型', '被测推理强度', 'Harness', '执行方式'], overview, {'1': '0.00'},
            ['每题先对有效轮次求均分，再对有效用例等权平均。有效零分保留；异常、未评分不补零。',
             '比较对象的模型、Harness 和裁判均独立保留；来源覆盖不同，不作单因果归因。',
             '同一原执行可被不同评分组复用；各组资源只作对照，不跨评分组相加。']),
        '分类对比': _table(['比较对象', '均分 / 100', '分类', '涉及用例', '有效用例'], categories, {'1': '0.00'}),
        '难度对比': _table(['比较对象', '均分 / 100', '难度', '涉及用例', '有效用例'], difficulties, {'1': '0.00'}),
        '分轮明细': _table(['比较对象', '用例ID', '轮次', '执行状态', '评分状态', '本轮总分 / 100', '执行版本', '评分版本', '执行尝试', '评分尝试', '异常说明'], details, {'5': '0.00'}),
        '资源覆盖': _table(['比较对象', '指标', '完整总量', '已知小计', '状态', '完整轮次', '涉及轮次', '推算轮次', '资源统计范围'], resources,
            notes=['只使用原执行回执中的显式字段，缺失资源与细分能力不推测、不补零。']),
        '来源索引': _table(['来源ID', '用例ID', '轮次', '原产物路径', 'SHA-256'], lineage),
        '评分配置': _table(['比较对象', '执行方式', '评分Harness', '配置评分模型', '推理强度', '评分通道', '实际裁判协议','评分模板版本','模板摘要','数据集发行','裁判会话组织方式','来源ID'], configurations,
            notes=['此表保留评分配置，不表示纯规则任务也调用了模型；逐轮实际裁判身份保留于 JSON。']),
    }
    modes = {unit['scorer'].get('judge_session_mode') for unit in units}
    if {'per_case', 'per_request'} <= modes:
        views['评分配置']['notes'].append('本次比较包含不同的裁判会话组织方式，分数差异可能受评分流程影响。')
    matrix = []
    by_case = {(row['unit_id'], row['task_id']): row for row in tasks}
    for task_id in frozen['task_ids']:
        values = [by_case.get((unit['unit_id'], task_id), {}).get('total_score') for unit in units]
        known = [score for score in values if score is not None]
        matrix.append([task_id, *[score * 100 if score is not None else None for score in values],
                       (max(known) - min(known)) * 100 if len(known) > 1 else None])
    views['用例对比'] = _table(['用例ID', *[unit['label'] for unit in units], '最大分差'], matrix,
        {str(index): '0.00' for index in range(1, len(units)+2)}, ['无效或缺席成绩保持空值；只有至少两个有效成绩时计算分差。'])
    # Preserve the familiar order while rendering every artifact from one data source.
    order = ['总览', '分类对比', '难度对比', '用例对比', '分轮明细', '评分配置', '资源覆盖', '来源索引']
    data = {'schema_version': REPORT, 'title': frozen['name'], **evaluation_goal(frozen), 'generated_at': datetime.now(timezone.utc).isoformat(),
        'dataset': frozen['dataset'],'scene':frozen.get('scene','general'), 'scope': {'unique_task_count': len(frozen['task_ids']), 'task_ids': frozen['task_ids'],
            'task_run_count': len(rounds), 'unit_count': len(units), 'case_result_count': len(tasks),
            'unique_execution_count': len({(row['lineage']['source_kind'], row['execution_attempt_id'], row['task_id']) for row in rounds})},
        'units': units, 'tasks': tasks, 'rounds': rounds, 'overall': {'score': {key: value for key, value in core.score_summary(tasks).items()
            if key not in {'mean_score', 'score_sum', 'score_denominator'}}},
        'presentation': {'sheet_order': order, 'tables': views},
        'lineage': {'snapshot_sha256': snapshot['snapshot_sha256'], 'reader': frozen['reader']},
        'semantics': {'aggregation': 'case-valid-rounds/v1', 'cross_units': '比较对象分别计算成绩，不跨模型/Harness/裁判协议混算全局平均分。',
            'dataset_identity': '所选冻结题面、Rubric 及执行/私有评分素材的内容指纹；原数据集发行身份分别保留在来源快照。'}}
    data['version_comparison'] = frozen.get('version_comparison')
    data['comparison']=comparison_validity.assess(frozen['units'])
    data['comparison']['rank_sensitivity']=comparison_validity.rank_sensitivity(frozen['units'])
    labels={unit['unit_id']:unit['label'] for unit in units}
    condition_view=_table(['比较对象','条件项目','记录值','核验与限制'],
        comparison_validity.condition_rows(data['comparison'],labels),
        notes=[w['message'] for w in data['comparison']['warnings']]+[data['comparison']['ranking_semantics']])
    unique_resource_rows,resource_conflicts=comparison_validity.execution_resource_rows(rounds)
    data['overall'].update(resources=core.resource_summary(unique_resource_rows),judge_groups=core.judge_groups(tasks))
    data['semantics']['global_resources']='按原执行去重复用的评分组；冲突指标保持未知，各单元原资源记录保留。'
    data['comparison']['resource_conflicts']=resource_conflicts
    retry_views = all('retry_attempts' in row for row in rounds)
    if frozen.get('scene')=='web':
        data['presentation']=report_web.build(data)
        for unit in units:
            unit['source_label']=unit['label'];unit['label']=data['presentation']['unit_labels'][unit['unit_id']]
        condition_view['rows']=comparison_validity.condition_rows(data['comparison'],data['presentation']['unit_labels'])
        condition_view['additional_views'] = [dict(
            _table(['来源ID', '模型@Harness', '配置模型', 'Harness 身份', '裁判分组', '模型回读覆盖'],
                   data['presentation']['unit_metadata']), title='单元身份与裁判协议')]
        condition_view['additional_views'].extend(report_versions.tables(data['version_comparison'], data['presentation']['unit_labels']))
        condition_view['render_blocks']=report_layouts.blocks(condition_view)
        data['presentation']['tables']['比较条件']=condition_view
        data['presentation']['sheet_order'].append('比较条件')
        if retry_views:
            report_retries.add_overview(data, '站点评测指标')
        return data
    presentation=report_layouts.general(data,core)
    display=presentation['unit_labels']
    views['用例对比']['headers'][1:len(units)+1]=[display[unit['unit_id']] for unit in units]
    for row,original in zip(views['分轮明细']['rows'],rounds):row[0]=display[original['unit_id']]
    for row in views['评分配置']['rows']:row[0]=display[row[-1]]
    for index,unit in enumerate(units):
        for row in views['资源覆盖']['rows'][index*len(core.RESOURCE_FIELDS):(index+1)*len(core.RESOURCE_FIELDS)]:row[0]=display[unit['unit_id']]
        unit['source_label']=unit['label'];unit['label']=display[unit['unit_id']]
    views['比较条件']=condition_view
    condition_view['rows']=comparison_validity.condition_rows(data['comparison'],display)
    condition_view['additional_views'] = [dict(
        _table(['来源ID', '模型@Harness', '配置模型', 'Harness 身份', '裁判分组', '模型回读覆盖'],
               presentation['unit_metadata']), title='单元身份与裁判协议')]
    condition_view['additional_views'].extend(report_versions.tables(data['version_comparison'], display))
    for name in ('用例对比','分轮明细','评分配置','资源覆盖','来源索引','比较条件'):
        presentation['tables'][name]=views[name]
        presentation['tables'][name]['render_blocks']=report_layouts.blocks(views[name])
        presentation['sheet_order'].append(name)
    data['presentation']=presentation
    if retry_views:
        report_retries.add_overview(data, '总览')
    if frozen['dataset']['id'] == workflow_report.DATASET:
        workflow_report.add_tables(data)
    return data


def preflight(snapshot):
    """Exercise the same statistics and renderers without publishing a report."""
    data=build(snapshot)
    report_layouts.markdown(data)
    report_layouts.html(data)
    with tempfile.TemporaryDirectory(prefix='wcb-report-preflight-') as temporary:
        general.xlsx(data,Path(temporary)/'report.xlsx')
    return {'schema':PREFLIGHT,'snapshot_sha256':snapshot['snapshot_sha256'],
            'unit_labels': data['presentation']['unit_labels'],
            'presentation_schema':data['presentation'].get('schema_version'),
            'sheet_order':data['presentation']['sheet_order']}


def generate(snapshot, output):
    output = Path(output)
    with controller_lock(output.parent / ('.' + output.name + '-control')):
        return _generate(snapshot, output)


def _generate(snapshot, output):
    validate_snapshot(snapshot)
    checksum = snapshot['snapshot_sha256']
    if (output / 'report-manifest.json').is_file():
        receipt = read_json(output / 'report-manifest.json')
        if receipt['snapshot_sha256'] != checksum:
            raise ValueError('REPORT_REQUEST_DRIFT')
        for artifact in receipt['artifacts'].values():
            if file_sha256(output / artifact['path']) != artifact['sha256']:
                raise ValueError('REPORT_ARTIFACT_DRIFT')
        return receipt
    if output.exists() and any(output.iterdir()):
        raise ValueError('REPORT_DESTINATION_NOT_EMPTY')
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = output.with_name('.' + output.name + '.building-' + uuid.uuid4().hex)
    staging.mkdir()
    data = build(snapshot)
    atomic_json(staging / 'report.json', data)
    atomic_json(staging / 'source-snapshot.json', snapshot)
    (staging / 'report.md').write_text(report_layouts.markdown(data), encoding='utf-8')
    (staging / 'report.html').write_text(report_layouts.html(data), encoding='utf-8')
    general.xlsx(data, staging / 'report.xlsx')
    artifacts = {kind: {'path': name, 'sha256': file_sha256(staging / name), 'bytes': (staging / name).stat().st_size}
        for kind, name in [('json', 'report.json'), ('md', 'report.md'), ('html', 'report.html'), ('xlsx', 'report.xlsx'), ('snapshot', 'source-snapshot.json')]}
    receipt = {'schema': 'wildclawbench.unified-report-receipt/v1', 'snapshot_sha256': checksum,
               'scope': data['scope'], 'artifacts': artifacts}
    atomic_json(staging / 'report-manifest.json', receipt)
    if output.exists():
        output.rmdir()
    staging.rename(output)
    return receipt
