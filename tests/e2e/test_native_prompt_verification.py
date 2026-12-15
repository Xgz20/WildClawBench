"""The effective task is checked from the native event, independently of the guest."""
import hashlib
import json
from unittest.mock import Mock

import pytest

from src.e2e.backend import AStudioSandboxDriver, NATIVE_ROOT, _verify_astudio_turn
from src.e2e.common import E2EError
from src.e2e.prompt_transport import PromptVerificationError, verify_astudio_prompt
from tests.e2e.test_backend import rollout_bytes, title_rollout_rows
from tests.e2e.test_scheduler import native_fixture


PROMPT = '@sites-skills\n参考：github.com/example/project，保留 chmod /tmp'
LINKED = PROMPT.replace('github.com', 'https://github.com')


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def test_transforms_preserve_exact_bytes_and_plugin_instructions():
    assert verify_astudio_prompt(PROMPT, PROMPT)['status'] == 'exact'
    decoded = LINKED.replace('\n', '\r\n')
    for separators in ('', '\n'):
        raw = '<pasted_text>' + separators + json.dumps([{'text': decoded}]) + separators + '</pasted_text>'
        proof = verify_astudio_prompt(raw, PROMPT)
        assert proof['status'] == 'equivalent'
        assert proof['transforms'] == ['pasted_text', 'line_endings', 'github_https']
        assert proof['effective_prompt_sha256'] == sha(PROMPT)
        assert proof['native_message_sha256'] == sha(raw)
        assert proof['decoded_text_sha256'] == sha(decoded)


@pytest.mark.parametrize('expected,actual', [
    (PROMPT, LINKED.replace('chmod /tmp', 'chmod Tmp')),
    (PROMPT, LINKED.split('\n', 1)[1]), (PROMPT, PROMPT[:-1]), (PROMPT, PROMPT + ' extra'),
    ('chmod /tmp', 'chmod  /tmp'), ('hello', ' hello'),
    ('hello', '<pasted_text>[{"text":"other","text":"hello"}]</pasted_text>'),
    ('hello', '<pasted_text>[{"text":"hello","extra":1}]</pasted_text>'),
    ('hello', '<pasted_text>[{"text":"hello"},{"text":"more"}]</pasted_text>'),
    *((v, v.replace('github.com', 'https://github.com')) for v in (
        'sub.github.com/org/proj', '/github.com/org/proj', 'github.com/org/proj/file',
        'github.com/org/proj?x', 'http://github.com/org/proj', 'github.com/org/proj#ref',
    )),
])
def test_reject_content_drift(expected, actual):
    with pytest.raises(PromptVerificationError, match='^NATIVE_PROMPT_MISMATCH$') as exc:
        verify_astudio_prompt(actual, expected)
    assert exc.value.verification['status'] == 'mismatch'
    assert exc.value.verification['native_message_sha256'] == sha(actual)


@pytest.mark.parametrize('actual', [None, '', '   ', 'hello\ufffc', '<pasted_text>[{"text":""}]</pasted_text>'])
def test_missing_or_unresolved_text_is_unverified(actual):
    with pytest.raises(PromptVerificationError, match='^NATIVE_PROMPT_UNVERIFIED$') as exc:
        verify_astudio_prompt(actual, PROMPT)
    assert exc.value.verification['status'] == 'unverified'


@pytest.mark.parametrize('mode', ['linked', 'changed', 'missing', 'foreign-turn'])
def test_downloaded_rollout_and_background_title_are_independently_verified(tmp_path, mode):
    driver = object.__new__(AStudioSandboxDriver)
    driver.staging = tmp_path
    driver.unit = {'model': 'spark-x2.6', 'reasoning_effort': 'high'}
    driver.client = Mock()
    rows = [json.loads(line) for line in native_fixture(LINKED, 'session', 'turn').splitlines()]
    if mode == 'changed':
        rows[2]['payload']['message'] = LINKED.replace('chmod /tmp', 'chmod Tmp')
    elif mode == 'missing':
        rows.pop(2)
    elif mode == 'foreign-turn':
        rows[2]['payload']['turn_id'] = 'other'
    files = {NATIVE_ROOT + r'\rollout-task.jsonl': rollout_bytes(rows),
             NATIVE_ROOT + r'\rollout-title.jsonl': rollout_bytes(title_rollout_rows())}
    driver._inventory_native = Mock(return_value={
        path: {'Length': len(data), 'Sha256': hashlib.sha256(data).hexdigest()} for path, data in files.items()
    })
    driver.client.windows_download.side_effect = lambda sid, path: files[path]

    def bind():
        return driver._bound_native('sid', {}, {'status': 'completed'}, {}, PROMPT, 'before-cleanup')

    if mode == 'foreign-turn':
        with pytest.raises(E2EError, match='NATIVE_SINGLE_TASK_BINDING_AMBIGUOUS'):
            bind()
        return
    if mode == 'linked':
        _, binding = bind()
        assert binding['session']['turn_id'] == 'turn'
        assert len(binding['background_title_rollouts']) == 1
    else:
        with pytest.raises(PromptVerificationError):
            bind()
    receipt = (tmp_path / 'metadata/prompt-verification.json').read_text()
    assert 'chmod' not in receipt
    proof = json.loads(receipt)
    assert proof['file'] == 'rollout-task.jsonl'
    assert proof['status'] == {'linked': 'equivalent', 'changed': 'mismatch', 'missing': 'unverified'}[mode]
    assert (tmp_path / 'native/before-cleanup/rollout-task.jsonl').read_bytes() == next(iter(files.values()))


@pytest.mark.parametrize('wrapped', [True, False])
def test_controller_turn_must_agree_with_independent_replay(tmp_path, wrapped):
    path = tmp_path / 'diagnostics.json'
    expected = {'turn_id': 'turn', 'session_id': 'session'}
    _verify_astudio_turn(path, expected)
    path.write_text(json.dumps({'native_trajectory': {'turn_id': 'legacy'}}))
    _verify_astudio_turn(path, expected)
    native = {'binding': 'native-turn-v1', **expected}
    receipt = {'native_trajectory': native}
    if wrapped:
        receipt = {'code': 0, 'data': receipt}
    path.write_text(json.dumps(receipt))
    _verify_astudio_turn(path, expected)
    for field in expected:
        with pytest.raises(E2EError, match='CONTROLLER_TURN_MISMATCH'):
            _verify_astudio_turn(path, {**expected, field: 'other'})
