"""Bind the actual execution prompt to frozen CLI scoring evidence."""
import hashlib
import json
from pathlib import Path

from .utils.transcript_loader import _event_role
from .wildclawbench_workspace import PROFILE as WORKSPACE_PATH_PROFILE, render_execution_prompt

PROFILE = 'wildclawbench.execution-prompt-evidence/v1'
PUBLIC_AGENTS_HEADER = '工作区公开指令（AGENTS.md）：\n\n'
PUBLIC_AGENTS_FOOTER = '\n\n'
PUBLIC_AGENTS_LIMIT = 512 * 1024
WF50_CLAUDECODE_PROFILE = 'wf50-claudecode-workflow-medium/v1'
WF50_CLAUDECODE_PREFIX = '请使用动态工作流模式完成以下任务。工作流规模采用medium。\n\n'


def cli_public_context_hash(record):
    for entry in record['materials']['execution']['entries']:
        if entry['path'] == 'AGENTS.md':
            if entry['kind'] != 'file':
                raise ValueError('CLI_PUBLIC_CONTEXT_NOT_REGULAR_FILE')
            return entry['sha256']
    return None


def cli_execution_instructions(task):
    expected = task.get('cli_public_context_sha256')
    if expected is None:
        return ''
    root = Path(task['workspace_path']) / 'exec'
    path = root / 'AGENTS.md'
    if root.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError('CLI_PUBLIC_CONTEXT_NOT_REGULAR_FILE')
    with path.open('rb') as handle:
        raw = handle.read(PUBLIC_AGENTS_LIMIT + 1)
    if len(raw) > PUBLIC_AGENTS_LIMIT or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('CLI_PUBLIC_CONTEXT_SOURCE_DRIFT')
    return PUBLIC_AGENTS_HEADER + raw.decode('utf-8') + PUBLIC_AGENTS_FOOTER


def is_wf50_task(task):
    if not str(task.get('task_id', '')).startswith('wf50_'):
        return False
    if selection := task.get('dataset_selection'):
        return selection.get('series_id') == 'wf50'
    return Path(task.get('file_path') or '').parts[-5:-2] == ('tasks', 'workflow', 'wf50')


def render_cli_execution_prompt(task, *, workspace, thinking=None, claudecode=False):
    prompt, adaptation = render_execution_prompt(task['prompt'], 'linux', workspace=workspace)
    instructions = cli_execution_instructions(task)
    workflow = claudecode and is_wf50_task(task)
    effective = (WF50_CLAUDECODE_PREFIX if workflow else '') + instructions + prompt
    metadata = {
        'profile': WORKSPACE_PATH_PROFILE, 'platform': 'linux', 'workspace': workspace, 'mapping': {},
        'adaptation': adaptation, 'tested_reasoning_effort_requested': thinking,
        'execution_instructions_sha256': hashlib.sha256(instructions.encode('utf-8')).hexdigest(),
        'base_prompt_sha256': adaptation['base_prompt_sha256'],
        'effective_prompt_sha256': hashlib.sha256(effective.encode('utf-8')).hexdigest(),
    }
    if workflow:
        metadata['workflow_prompt_profile'] = WF50_CLAUDECODE_PROFILE
    return effective, metadata


def _texts(event):
    for value in (event, event.get('message'), event.get('payload')):
        if not isinstance(value, dict):
            continue
        content = value.get('content')
        if isinstance(content, str):
            yield content
        elif isinstance(content, list):
            yield ''.join(block.get('text', '') for block in content
                          if isinstance(block, dict) and isinstance(block.get('text'), str))


def verify_prompt_bytes(payload, metadata, task, rows):
    sha = lambda data: hashlib.sha256(data).hexdigest()
    if (metadata.get('base_prompt_sha256') != sha(task['prompt'].encode('utf-8'))
            or metadata.get('effective_prompt_sha256') != sha(payload)):
        raise ValueError('CLI_SCORING_EXECUTION_PROMPT_DRIFT')
    prompt = payload.decode('utf-8')
    task_with_context = prompt
    workflow = metadata.get('workflow_prompt_profile')
    if workflow is not None:
        if (workflow != WF50_CLAUDECODE_PROFILE or not is_wf50_task(task)
                or not prompt.startswith(WF50_CLAUDECODE_PREFIX) or not metadata.get('adaptation')):
            raise ValueError('CLI_SCORING_WORKFLOW_PROMPT_PREFIX_INVALID')
        task_with_context = prompt.removeprefix(WF50_CLAUDECODE_PREFIX)
    adaptation = metadata.get('adaptation') or {}
    instructions = ''
    if adaptation:
        from .wildclawbench_workspace import PROMPT_PROFILE
        offset = adaptation.get('body_char_offset')
        if (adaptation.get('profile') != PROMPT_PROFILE or type(offset) is not int or not 0 <= offset <= 4096
                or adaptation.get('body_rewritten') is not False or not task_with_context.endswith(task['prompt'])
                or adaptation.get('base_prompt_sha256') != metadata['base_prompt_sha256']):
            raise ValueError('CLI_SCORING_PROMPT_ADAPTATION_INVALID')
        length = offset + len(task['prompt'])
        context_and_task = task_with_context[-length:] if length else ''
        instructions = task_with_context[:-length] if length else task_with_context
        if (sha(context_and_task.encode()) != adaptation.get('effective_prompt_sha256')
                or sha(context_and_task[:offset].encode()) != adaptation.get('context_sha256')
                or sha(instructions.encode()) != metadata.get('execution_instructions_sha256')):
            raise ValueError('CLI_SCORING_PROMPT_ADAPTATION_INVALID')
    if expected_context := task.get('cli_public_context_sha256'):
        if (not instructions.startswith(PUBLIC_AGENTS_HEADER) or not instructions.endswith(PUBLIC_AGENTS_FOOTER)
                or sha(instructions[len(PUBLIC_AGENTS_HEADER):-len(PUBLIC_AGENTS_FOOTER)].encode()) != expected_context):
            raise ValueError('CLI_SCORING_PUBLIC_CONTEXT_DRIFT')
    if not any(prompt in text for row in rows if _event_role(row) == 'user' for text in _texts(row)):
        raise ValueError('CLI_SCORING_EXECUTION_PROMPT_UNBOUND')
    return {'profile': PROFILE, 'base_prompt_sha256': metadata['base_prompt_sha256'],
            'effective_prompt_sha256': metadata['effective_prompt_sha256'],
            'tested_reasoning_effort_requested':metadata.get('tested_reasoning_effort_requested'),
            'actual_user_prompt_verified': True, 'adaptation': metadata.get('adaptation'),
            **({'workflow_prompt_profile': workflow} if workflow is not None else {})}


def freeze_prompt(output, source, task, rows):
    output, source = Path(output), Path(source)
    prompt, meta = output/'effective-prompt.md', output/'prompt.json'
    if not prompt.exists() and not meta.exists():
        return None  # A historical source is unknown, never retroactively filled.
    if any(p.is_symlink() or not p.is_file() for p in (prompt, meta)):
        raise ValueError('CLI_SCORING_EXECUTION_PROMPT_MISSING')
    payload, metadata = prompt.read_bytes(), json.loads(meta.read_bytes())
    proof = verify_prompt_bytes(payload, metadata, task, rows)
    (source/'execution-prompt.md').write_bytes(payload)
    (source/'execution-prompt.json').write_bytes(meta.read_bytes())
    return proof


def verify_frozen_prompt(source, task, rows):
    source = Path(source)
    prompt, meta = source/'execution-prompt.md', source/'execution-prompt.json'
    if not prompt.exists() and not meta.exists():
        return None
    if any(p.is_symlink() or not p.is_file() for p in (prompt, meta)):
        raise ValueError('CLI_SCORING_EXECUTION_PROMPT_MISSING')
    return verify_prompt_bytes(prompt.read_bytes(), json.loads(meta.read_bytes()), task, rows)
