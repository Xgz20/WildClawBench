"""Bind the actual execution prompt to frozen CLI scoring evidence."""
import hashlib
import json
from pathlib import Path

from .utils.transcript_loader import _event_role

PROFILE = 'wildclawbench.execution-prompt-evidence/v1'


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
    adaptation = metadata.get('adaptation') or {}
    if adaptation:
        from .wildclawbench_workspace import PROMPT_PROFILE
        offset = adaptation.get('body_char_offset')
        if (adaptation.get('profile') != PROMPT_PROFILE or type(offset) is not int or not 0 <= offset <= 4096
                or adaptation.get('body_rewritten') is not False or not prompt.endswith(task['prompt'])
                or adaptation.get('base_prompt_sha256') != metadata['base_prompt_sha256']):
            raise ValueError('CLI_SCORING_PROMPT_ADAPTATION_INVALID')
        length = offset + len(task['prompt'])
        context_and_task = prompt[-length:] if length else ''
        instructions = prompt[:-length] if length else prompt
        if (sha(context_and_task.encode()) != adaptation.get('effective_prompt_sha256')
                or sha(context_and_task[:offset].encode()) != adaptation.get('context_sha256')
                or sha(instructions.encode()) != metadata.get('execution_instructions_sha256')):
            raise ValueError('CLI_SCORING_PROMPT_ADAPTATION_INVALID')
    if not any(prompt in text for row in rows if _event_role(row) == 'user' for text in _texts(row)):
        raise ValueError('CLI_SCORING_EXECUTION_PROMPT_UNBOUND')
    return {'profile': PROFILE, 'base_prompt_sha256': metadata['base_prompt_sha256'],
            'effective_prompt_sha256': metadata['effective_prompt_sha256'],
            'tested_reasoning_effort_requested':metadata.get('tested_reasoning_effort_requested'),
            'actual_user_prompt_verified': True, 'adaptation': metadata.get('adaptation')}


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
