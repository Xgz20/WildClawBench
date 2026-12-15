"""Versioned recovery of legacy Codex CLI scoring evidence, without judging."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile

from .e2e.common import atomic_json, digest, file_sha256, read_json
from .utils.transcript_loader import parse_transcript_text, _event_role

SCHEMA = 'wildclawbench.cli-scoring-input-recovery/v1'


def read_scoring_transcript(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError('CLI_SCORING_TRANSCRIPT_NOT_FILE: 评分轨迹必须是普通文件，请恢复历史评分材料')
    try:
        raw = path.read_text(encoding='utf-8-sig')
        decoder = json.JSONDecoder()
        cursor = 0
        while cursor < len(raw):
            if raw[cursor].isspace():
                cursor += 1
                continue
            _, cursor = decoder.raw_decode(raw, cursor)
        rows = parse_transcript_text(raw)
    except (OSError, UnicodeError, ValueError) as error:
        raise ValueError('CLI_SCORING_TRANSCRIPT_INVALID: 评分轨迹不可读或格式不完整') from error
    if not rows or not all(isinstance(row, dict) for row in rows) or not any(
        _event_role(row) in {'user', 'assistant'} for row in rows
    ):
        raise ValueError('CLI_SCORING_TRANSCRIPT_EMPTY: 评分轨迹没有可读取的会话证据')
    return rows


def _regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('CLI_SCORING_RECOVERY_SOURCE_INVALID: ' + path.name)
    return path


def _model(value):
    return str(value or '').removeprefix('openrouter/').removeprefix('openai/').removeprefix('anthropic/')


def _payload_inventory(rows):
    return [row for row in rows if row['path'] != 'manifest.json'
            and row['path'].split('/')[0] != 'transcript.jsonl']


def recover_codex_input(item, recovery_root):
    """Derive a new material version, keeping source bytes and bindings intact."""
    from .cli_scoring import input_inventory, copy_workspace, workspace_inventory
    from .agents.codex.runner import CodexAgent

    source = Path(item['source_output']) / 'scoring-input'
    if source.is_symlink() or not source.is_dir():
        raise ValueError('CLI_SCORING_RECOVERY_SOURCE_INVALID')
    original_sha = file_sha256(_regular(source / 'manifest.json'))
    if original_sha != item['expected_manifest_sha256']:
        raise ValueError('CLI_SCORING_INPUT_DRIFT')
    manifest = read_json(source / 'manifest.json')
    observed = [row for row in input_inventory(source) if row['path'] != 'manifest.json']
    if observed != manifest.get('files'):
        raise ValueError('CLI_SCORING_INPUT_DRIFT')
    native_root = source / 'transcript.jsonl'
    if native_root.is_symlink() or not native_root.is_dir() or item.get('harness') != 'codex':
        raise ValueError('CLI_SCORING_RECOVERY_UNSUPPORTED')
    task = read_json(_regular(source / 'task.json'))
    execution = read_json(_regular(source.parent / 'execution_status.json'))
    if (task.get('task_id') != item['task_id'] or not item.get('execution_task_id')
            or execution.get('task_id') != item['execution_task_id'] or execution.get('harness') != 'codex'
            or _model(execution.get('model')) != _model(item['model'])
            or type(item.get('execution_version')) is not int or item['execution_version'] < 1):
        raise ValueError('CLI_SCORING_RECOVERY_EXECUTION_MISMATCH')
    archive = _regular(source.parent / 'chat.jsonl')
    archive_sha = file_sha256(archive)
    candidates = [path for path in sorted(native_root.rglob('*.jsonl'))
                  if not path.is_symlink() and path.is_file() and file_sha256(path) == archive_sha]
    if len(candidates) != 1:
        raise ValueError('CLI_SCORING_RECOVERY_NATIVE_BINDING_AMBIGUOUS')
    native = candidates[0]
    try:
        events = [json.loads(line) for line in native.read_text(encoding='utf-8').splitlines() if line.strip()]
    except (OSError, UnicodeError, ValueError) as error:
        raise ValueError('CLI_SCORING_RECOVERY_NATIVE_INVALID') from error
    if not events or not all(isinstance(event, dict) and isinstance(event.get('payload', {}), dict) for event in events):
        raise ValueError('CLI_SCORING_RECOVERY_NATIVE_INVALID')
    models = {str(event.get('payload', {}).get('model')) for event in events
              if event.get('type') == 'turn_context' and event.get('payload', {}).get('model')}
    if not models or any(_model(model) != _model(item['model']) for model in models):
        raise ValueError('CLI_SCORING_RECOVERY_MODEL_MISMATCH')
    with tempfile.TemporaryDirectory() as temporary:
        normalized = Path(temporary) / 'transcript.jsonl'
        converter = object.__new__(CodexAgent)
        if not converter._translate_codex_to_openclaw(native, normalized):
            raise ValueError('CLI_SCORING_RECOVERY_TRANSCRIPT_EMPTY')
        rows = read_scoring_transcript(normalized)
        prompt = str(task.get('prompt') or '')
        user_text = '\n'.join(block.get('text', '') for row in rows if _event_role(row) == 'user'
                             for block in row.get('message', {}).get('content', []) if block.get('type') == 'text')
        if not prompt or prompt not in user_text:
            raise ValueError('CLI_SCORING_RECOVERY_PROMPT_MISMATCH')
        archived_normalized = source.parent / 'chat_openclaw.jsonl'
        if archived_normalized.exists() and file_sha256(_regular(archived_normalized)) != file_sha256(normalized):
            raise ValueError('CLI_SCORING_RECOVERY_NORMALIZATION_MISMATCH')
        receipt = {'schema': SCHEMA, 'source_manifest_sha256': original_sha,
                   'source_native_path': native.relative_to(source).as_posix(),
                   'source_native_sha256': archive_sha, 'transcript_sha256': file_sha256(normalized),
                   'execution_status_sha256': file_sha256(source.parent / 'execution_status.json'),
                   'task_id': item['task_id'], 'execution_task_id': item['execution_task_id'],
                   'execution_version': item['execution_version'], 'model': item['model'], 'harness': 'codex'}
        identity = digest(receipt)
        parent = Path(recovery_root) / identity
        destination = parent / 'scoring-input'
        if parent.exists():
            if parent.is_symlink() or destination.is_symlink():
                raise ValueError('CLI_SCORING_RECOVERY_PATH_INVALID')
            saved = read_json(_regular(destination / 'manifest.json'))
            if (file_sha256(_regular(parent / 'execution_status.json')) != receipt['execution_status_sha256']
                    or saved.get('recovery') != receipt or saved.get('image') != manifest.get('image')
                    or [r for r in input_inventory(destination) if r['path'] != 'manifest.json'] != saved.get('files')
                    or file_sha256(destination / 'transcript.jsonl') != receipt['transcript_sha256']
                    or file_sha256(destination / 'task.json') != file_sha256(source / 'task.json')
                    or workspace_inventory(destination / 'workspace') != workspace_inventory(source / 'workspace')
                    or _payload_inventory(input_inventory(destination)) != _payload_inventory(observed)):
                raise ValueError('CLI_SCORING_RECOVERY_OUTPUT_DRIFT')
            read_scoring_transcript(destination / 'transcript.jsonl')
        else:
            parent.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='.preparing-', dir=parent.parent) as staging:
                prepared = Path(staging) / 'scoring-input'; prepared.mkdir()
                copy_workspace(source / 'workspace', prepared / 'workspace')
                for path in source.iterdir():
                    if path.name in {'workspace', 'manifest.json', 'transcript.jsonl'}:
                        continue
                    if path.is_dir() and not path.is_symlink():
                        shutil.copytree(path, prepared / path.name, symlinks=True)
                    else:
                        shutil.copy2(path, prepared / path.name, follow_symlinks=False)
                shutil.copy2(normalized, prepared / 'transcript.jsonl')
                if _payload_inventory(input_inventory(prepared)) != _payload_inventory(observed):
                    raise ValueError('CLI_SCORING_RECOVERY_PAYLOAD_DRIFT')
                if workspace_inventory(prepared / 'workspace') != workspace_inventory(source / 'workspace'):
                    raise ValueError('CLI_SCORING_RECOVERY_WORKSPACE_DRIFT')
                atomic_json(prepared / 'manifest.json', {**manifest, 'recovery': receipt,
                    'files': input_inventory(prepared)})
                # Atomic publication; interrupted preparation leaves no usable
                # partial version. A retry validates an already published copy.
                shutil.copyfile(source.parent / 'execution_status.json', Path(staging) / 'execution_status.json')
                if file_sha256(Path(staging) / 'execution_status.json') != receipt['execution_status_sha256']:
                    raise ValueError('CLI_SCORING_RECOVERY_EXECUTION_MISMATCH')
                Path(staging).rename(parent)
    if (file_sha256(source / 'manifest.json') != original_sha
            or [r for r in input_inventory(source) if r['path'] != 'manifest.json'] != manifest['files']):
        raise ValueError('CLI_SCORING_INPUT_DRIFT')
    return {'source_output': str(parent.resolve()), 'manifest_sha256': file_sha256(destination / 'manifest.json'),
            'recovery': receipt}
