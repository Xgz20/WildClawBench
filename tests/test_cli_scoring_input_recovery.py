"""Evidence recovery never dispatches candidates, judges, or changes old material."""
from pathlib import Path
import json
import shutil
from unittest.mock import patch

import pytest

from src.agents.codex.runner import CodexAgent, OPENCLAW_TRANSCRIPT_PATH, CODEX_SESSIONS_DIR
from src.cli_scoring import freeze_input, score, input_inventory, workspace_inventory, scoring_transcript
from src.cli_case_session import _trace_events
from src.cli_scoring_inputs import read_scoring_transcript, recover_codex_input
from src.e2e.common import atomic_json, file_sha256


def dsh_history(tmp_path):
    from src.agents.deepseek_harness.transcript import write_conversion

    native = tmp_path / 'dsh_sessions' / 'main' / 'session.v4.jsonl'
    native.parent.mkdir(parents=True)
    records = [
        {'type': 'session', 'id': 'main', 'version': 4, 'createdAt': 10},
        {'type': 'user/message', 'data': {'role': 'user', 'content': 'check totals'}},
        {'type': 'turn/start', 'data': {'turn': 1}},
        {'type': 'tool/call', 'data': {'name': 'read', 'callId': 'lookup'}},
        {'type': 'tool/result', 'data': {'message': {
            'role': 'tool', 'source': {'kind': 'tool', 'callId': 'lookup'}, 'toolCallId': 'lookup',
            'content': [{'type': 'text', 'text': 'read failed\u2028retry'}], 'isError': True}}},
        {'type': 'step/start', 'data': {'turn': 1, 'step': 2}},
        {'type': 'assistant/message', 'data': {'turn': 1, 'step': 2, 'message': {
            'role': 'assistant', 'content': [{'type': 'reasoning', 'text': 'notes'}, {'type': 'text', 'text': 'done'}]}}},
        {'type': 'step/end', 'data': {'turn': 1, 'step': 2}},
        {'type': 'turn/end', 'data': {'turn': 1, 'reason': {'kind': 'completed'}}},
    ]
    native.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in records))
    source = tmp_path / 'scoring-input'
    source.mkdir()
    atomic_json(tmp_path / 'execution_status.json', {'harness': 'deepseek-harness', 'status': 'finished', 'exit_code': 0})
    atomic_json(source / 'task.json', {'judge_evidence': {'required': [{'role': 'evaluator_extracted_candidate_final'}]}})
    converted = write_conversion(tmp_path / 'dsh_sessions', tmp_path)
    assert converted.messages[-1]['message']['end_turn'] is True
    assert converted.messages[-2]['message']['content'][0]['content'] == 'read failed\u2028retry'
    legacy = [dict(type='message', message=row['message'].copy()) for row in converted.messages]
    legacy[-2]['message']['content'] = [{'type': 'tool_result', 'tool_use_id': 'lookup', 'content': '', 'status': 'error'}]
    del legacy[-1]['message']['end_turn'], legacy[-1]['message']['channel']
    (source / 'transcript.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in legacy))
    return native, records, source


def test_dsh_native_replay_is_bound_to_frozen_input_and_preserves_error_and_terminal(tmp_path):
    native, _, source = dsh_history(tmp_path)
    frozen = source / 'transcript.jsonl'
    before = file_sha256(frozen)
    replay = scoring_transcript(source, tmp_path, read_scoring_transcript(frozen))
    assert replay != frozen and file_sha256(frozen) == before
    rows = read_scoring_transcript(replay)
    fresh = tmp_path / 'fresh-input'
    fresh.mkdir()
    shutil.copyfile(source / 'task.json', fresh / 'task.json')
    shutil.copyfile(replay, fresh / 'transcript.jsonl')
    assert scoring_transcript(fresh, tmp_path, rows) == fresh / 'transcript.jsonl'
    events = _trace_events(rows, {}, 'replayed.jsonl')
    assert [event['type'] for event in events].count('tool_call') == 1
    results = [e['tool'] for e in events if e['type'] == 'tool_result']
    assert results == [{'call_id': 'lookup', 'name': 'read', 'status': 'error', 'result': 'read failed\u2028retry'}]
    assert events[-1]['content'] == 'done' and events[-1]['final'] is True
    assert [e['type'] for e in events if e['message'].get('channel') == 'final'] == ['assistant_message']
    receipt = json.loads((tmp_path / 'rule-transcript-replay.json').read_text())
    assert receipt['native_sha256'] == {'main/session.v4.jsonl': file_sha256(native)}
    assert receipt['restored_tool_results'] == 1 and receipt['completed_turn'] == 1
    assert receipt['frozen_transcript_sha256'] == before and receipt['derived_transcript_sha256'] == file_sha256(replay)
    assert scoring_transcript(source, tmp_path, read_scoring_transcript(frozen)) == replay
    native.write_text(native.read_text().replace('read failed', 'replaced result'))
    with pytest.raises(ValueError, match='REPLAY_DRIFT'):
        scoring_transcript(source, tmp_path, read_scoring_transcript(frozen))
    assert file_sha256(replay) == receipt['derived_transcript_sha256']


@pytest.mark.parametrize('fault', ['turn', 'step', 'truncated', 'child', 'call', 'text', 'missing', 'mixed_ids'])
def test_dsh_replay_rejects_mismatched_or_unfinished_native_evidence(tmp_path, fault):
    native, events, source = dsh_history(tmp_path)
    frozen = source / 'transcript.jsonl'
    rows = read_scoring_transcript(frozen)
    if fault == 'turn':
        events[-1]['data']['turn'] += 1
    elif fault == 'step':
        events[-2]['data']['step'] += 1
    elif fault == 'truncated':
        events[-1]['data']['reason']['kind'] = 'max-tokens'
    elif fault == 'child':
        events[0]['parentSession'] = 'parent'
    elif fault == 'call':
        events[4]['data']['message']['toolCallId'] = 'unrelated'
    elif fault == 'text':
        events[-3]['data']['message']['content'][-1]['text'] = 'different answer'
    elif fault == 'mixed_ids':
        rows[0]['sessionId'] = 'main'
    if fault == 'missing':
        native.unlink()
    else:
        native.write_text(''.join(json.dumps(e) + '\n' for e in events))
    with pytest.raises(ValueError, match='CLI_DSH|conflicting native|no supported session'):
        scoring_transcript(source, tmp_path, rows)
    assert not (tmp_path / 'rule-transcript.jsonl').exists()


def native_events(prompt='task prompt', model='candidate'):
    return [
        {'type': 'session_meta', 'payload': {'id': 'session-one', 'cwd': '/tmp_workspace'}},
        {'type': 'turn_context', 'payload': {'model': model, 'cwd': '/tmp_workspace'}},
        {'type': 'response_item', 'payload': {'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': prompt}]}},
        {'type': 'response_item', 'payload': {'type': 'function_call', 'call_id': 'call-one', 'name': 'exec_command', 'arguments': '{"cmd":"cat input.txt"}'}},
        {'type': 'response_item', 'payload': {'type': 'function_call_output', 'call_id': 'call-one', 'output': 'source text'}},
        {'type': 'response_item', 'payload': {'type': 'message', 'role': 'assistant', 'content': [{'type': 'output_text', 'text': 'The delivered final answer.'}]}},
    ]


@pytest.mark.parametrize('fault', [None, 'abort', 'receipt', 'foreign', 'tool', 'drift', 'draft', 'extra', 'no-native'])
def test_codex_public_final_requires_native_turn_and_exact_projection(tmp_path, fault):
    source = tmp_path / 'scoring-input'
    output = tmp_path / 'score'
    source.mkdir()
    output.mkdir()
    atomic_json(source / 'task.json', {
        'judge_evidence': {'required': [{'role': 'evaluator_extracted_candidate_final'}]}})
    atomic_json(tmp_path / 'execution_status.json', {'harness': 'codex', 'status': 'finished', 'exit_code': 0})
    events = native_events()
    events[1]['payload']['turn_id'] = 'turn'
    events.insert(1, {'type': 'event_msg', 'payload': {'type': 'task_started', 'turn_id': 'turn'}})
    events[-1]['payload']['status'] = 'completed'
    events[-1]['payload']['content'][0]['annotations'] = []
    if fault == 'draft':
        events[-1]['payload']['phase'] = 'commentary'
    if fault == 'tool':
        events.append(events[4])
    events.append({'type': 'event_msg', 'payload': {'type': 'token_count'}})
    events.append({'type': 'event_msg', 'payload': {
        'type': 'turn_aborted' if fault == 'abort' else 'task_complete',
        'turn_id': 'other' if fault == 'foreign' else 'turn',
        'last_agent_message': 'wrong' if fault == 'receipt' else 'The delivered final answer.'}})
    if fault == 'extra':
        events.append(events[-1])
    native = tmp_path / 'chat.jsonl'
    native.write_text(''.join(json.dumps(e) + '\n' for e in events))
    frozen = source / 'transcript.jsonl'
    object.__new__(CodexAgent)._translate_codex_to_openclaw(native, frozen)
    if fault == 'drift':
        frozen.write_text(frozen.read_text().replace('task prompt', 'unrelated task'))
    if fault == 'no-native':
        native.unlink()
    before = file_sha256(frozen)
    rows = read_scoring_transcript(frozen)
    if fault:
        with pytest.raises(ValueError, match='CLI_CODEX_FINAL_UNVERIFIED'):
            scoring_transcript(source, output, rows)
        assert not list(output.iterdir())
    else:
        path = scoring_transcript(source, output, rows)
        derived = read_scoring_transcript(path)
        assert derived[:-1] == rows[:-1]
        assert derived[-1]['message'] == {**rows[-1]['message'], 'channel': 'final', 'end_turn': True}
        assert _trace_events(derived, {}, 'replayed.jsonl')[-1]['final'] is True
        receipt = json.loads((output / 'rule-transcript-replay.json').read_text())
        assert receipt['native_sha256'] == file_sha256(native)
        assert receipt['frozen_transcript_sha256'] == before
        assert receipt['derived_transcript_sha256'] == file_sha256(path)
    assert before == file_sha256(frozen)


def legacy(root):
    output = root / 'original'; source = output / 'scoring-input'
    (source / 'workspace/empty').mkdir(parents=True)
    (source / 'workspace/input.txt').write_text('original input')
    (source / 'workspace/link').symlink_to('input.txt')
    native = source / 'transcript.jsonl/date/session.jsonl'; native.parent.mkdir(parents=True)
    native.write_text(''.join(json.dumps(e) + '\n' for e in native_events()))
    shutil.copy2(native, output / 'chat.jsonl')
    object.__new__(CodexAgent)._translate_codex_to_openclaw(native, output / 'chat_openclaw.jsonl')
    atomic_json(output / 'execution_status.json', {'task_id': 'original-native-id', 'harness': 'codex', 'model': 'openrouter/candidate', 'status': 'finished'})
    atomic_json(source / 'extra-metadata.json', {'original': True})
    atomic_json(source / 'task.json', {'task_id': 'case', 'prompt': 'task prompt', 'automated_checks': 'original rules', 'grading_weights': {'automated': .4, 'llm_judge': .6}})
    atomic_json(source / 'manifest.json', {'schema': 'wildclawbench.cli-scoring-input/v1', 'image': 'original-image', 'files': input_inventory(source)})
    item = dict(result_id=1, source_output=str(output), expected_manifest_sha256=file_sha256(source / 'manifest.json'),
                task_id='case', execution_task_id='original-native-id', execution_version=2, model='candidate', harness='codex')
    return source, item


def test_codex_grading_path_is_normalized_file_while_native_collection_keeps_directory():
    agent = object.__new__(CodexAgent)
    assert agent.transcript_container_path == CODEX_SESSIONS_DIR
    assert agent.prepare_grading_transcript('native-id') == OPENCLAW_TRANSCRIPT_PATH


@pytest.mark.parametrize('contents', ['', '[]', 'invalid json', '{"message":', '{"role":"user","content":"hello"}\nbroken', '{"usage":1}'])
def test_invalid_transcript_is_an_evidence_error_not_an_empty_candidate(tmp_path, contents):
    path = tmp_path / 'transcript.jsonl'; path.write_text(contents)
    with pytest.raises(ValueError, match='CLI_SCORING_TRANSCRIPT'):
        read_scoring_transcript(path)


def test_directory_and_symlink_transcripts_are_rejected(tmp_path):
    path = tmp_path / 'transcript.jsonl'; path.mkdir()
    with pytest.raises(ValueError, match='NOT_FILE'): read_scoring_transcript(path)
    target = tmp_path / 'real.jsonl'; target.write_text('{"role":"user","content":"task"}')
    link = tmp_path / 'link'; link.symlink_to(target)
    with pytest.raises(ValueError, match='NOT_FILE'): read_scoring_transcript(link)


def test_user_only_trace_is_not_silently_upgraded_to_an_assistant_answer(tmp_path):
    path = tmp_path / 'transcript.jsonl'; path.write_text('{"role":"user","content":"task"}')
    assert read_scoring_transcript(path) == [{'role': 'user', 'content': 'task'}]


def test_legacy_directory_fails_before_any_grader_or_model_is_started(tmp_path):
    source, item = legacy(tmp_path)
    with patch('src.cli_scoring.docker') as docker, patch('src.utils.grading.run_grading') as grade:
        with pytest.raises(ValueError, match='NOT_FILE'): score(source, tmp_path / 'scores', {'transport': 'api'})
    docker.assert_not_called(); grade.assert_not_called()


def test_recovery_is_bound_versioned_idempotent_and_preserves_workspace_and_old_manifest(tmp_path):
    source, item = legacy(tmp_path)
    before = input_inventory(source); manifest = (source / 'manifest.json').read_bytes()
    with patch('src.cli_scoring.docker') as docker:
        result = recover_codex_input(item, tmp_path / 'recoveries')
        repeated = recover_codex_input(item, tmp_path / 'recoveries')
    docker.assert_not_called(); assert result == repeated
    prepared = Path(result['source_output']) / 'scoring-input'
    assert prepared != source and prepared.joinpath('transcript.jsonl').is_file()
    assert input_inventory(source) == before and (source / 'manifest.json').read_bytes() == manifest
    assert workspace_inventory(source / 'workspace') == workspace_inventory(prepared / 'workspace')
    assert (prepared / 'workspace/link').is_symlink() and (prepared / 'workspace/empty').is_dir()
    assert (prepared / 'task.json').read_bytes() == (source / 'task.json').read_bytes()
    assert (prepared / 'extra-metadata.json').read_bytes() == (source / 'extra-metadata.json').read_bytes()
    normalized = read_scoring_transcript(prepared / 'transcript.jsonl')
    assert normalized[-1]['message']['content'][0]['text'] == 'The delivered final answer.'
    assert any(b.get('type') == 'tool_use' for r in normalized for b in r['message']['content'])
    saved = json.loads((prepared / 'manifest.json').read_text())
    assert saved['image'] == 'original-image' and saved['recovery']['execution_version'] == 2
    assert saved['recovery']['source_manifest_sha256'] == item['expected_manifest_sha256']
    assert len(list((tmp_path / 'recoveries').iterdir())) == 1


@pytest.mark.parametrize('change,error', [('manifest','INPUT_DRIFT'),('task','EXECUTION_MISMATCH'),
    ('version','EXECUTION_MISMATCH'),('archive','NATIVE_BINDING_AMBIGUOUS'),('model','MODEL_MISMATCH'),
    ('prompt','PROMPT_MISMATCH'),('normalized','NORMALIZATION_MISMATCH'),('duplicate','NATIVE_BINDING_AMBIGUOUS')])
def test_recovery_rejects_unproven_bindings_without_overwriting_source(tmp_path, change, error):
    source,item = legacy(tmp_path)
    if change == 'manifest': item['expected_manifest_sha256'] = '0' * 64
    if change == 'task': item['task_id'] = 'other'
    if change == 'version': item['execution_version'] = 0
    if change == 'archive': (source.parent / 'chat.jsonl').write_text('other run')
    if change in {'model','prompt'}:
        events = native_events(model='other' if change == 'model' else 'candidate', prompt='other' if change == 'prompt' else 'task prompt')
        native = next((source / 'transcript.jsonl').rglob('*.jsonl')); native.write_text(''.join(json.dumps(e)+'\n' for e in events))
        shutil.copy2(native, source.parent / 'chat.jsonl')
    if change == 'duplicate': shutil.copy2(next((source / 'transcript.jsonl').rglob('*.jsonl')), source / 'transcript.jsonl/duplicate.jsonl')
    if change == 'normalized': (source.parent / 'chat_openclaw.jsonl').write_text('{"role":"assistant","content":"other"}')
    if change in {'model','prompt','duplicate'}:
        manifest = json.loads((source / 'manifest.json').read_text()); manifest['files'] = [r for r in input_inventory(source) if r['path'] != 'manifest.json']
        atomic_json(source / 'manifest.json', manifest); item['expected_manifest_sha256'] = file_sha256(source / 'manifest.json')
    before=input_inventory(source)
    with pytest.raises(ValueError, match=error):recover_codex_input(item,tmp_path / 'recoveries')
    assert input_inventory(source) == before
    assert not (tmp_path / 'recoveries').exists()


def test_cached_recovery_drift_is_rejected_without_touching_old_input(tmp_path):
    source,item=legacy(tmp_path);before=input_inventory(source)
    result=recover_codex_input(item,tmp_path / 'recoveries')
    prepared=Path(result['source_output'])/'scoring-input';(prepared/'workspace/input.txt').write_text('mutated')
    with pytest.raises(ValueError,match='OUTPUT_DRIFT'):recover_codex_input(item,tmp_path / 'recoveries')
    assert input_inventory(source)==before


def test_freeze_rejects_a_copied_directory_without_publishing_manifest(tmp_path):
    def docker(*args, **kwargs):
        target=Path(args[2]);target.mkdir()
        if args[1].endswith('/sessions'): (target/'native.jsonl').write_text('{}')
    with patch('src.cli_scoring.docker',side_effect=docker):
        with pytest.raises(ValueError,match='NOT_FILE'):
            freeze_input('candidate',tmp_path,{'task_id':'case'},'/root/.codex/sessions')
    assert not (tmp_path/'scoring-input/manifest.json').exists()


def test_container_transcript_copy_failure_stops_before_grading(tmp_path):
    source,item=legacy(tmp_path)
    recovered=recover_codex_input(item,tmp_path/'recovered')
    prepared=Path(recovered['source_output'])/'scoring-input'
    calls=[]
    def docker(*args,**kwargs):
        calls.append(args)
        if args[0]=='exec' and 'CLI_SCORING_TRANSCRIPT_COPY_DRIFT' in str(args):
            raise RuntimeError('CLI_SCORING_TRANSCRIPT_COPY_DRIFT')
    with patch('src.cli_scoring.docker',side_effect=docker),patch('src.utils.grading.run_grading') as grade:
        with pytest.raises(RuntimeError,match='COPY_DRIFT'):
            score(prepared,tmp_path/'scores',{'transport':'api'})
        grade.assert_not_called()
    assert calls[-1][0]=='rm'


def test_cached_workspace_cannot_be_resealed_under_an_old_recovery_receipt(tmp_path):
    source,item=legacy(tmp_path)
    result=recover_codex_input(item,tmp_path/'recoveries')
    prepared=Path(result['source_output'])/'scoring-input'
    (prepared/'workspace/input.txt').write_text('different candidate')
    manifest=json.loads((prepared/'manifest.json').read_text())
    manifest['files']=[row for row in input_inventory(prepared) if row['path']!='manifest.json']
    atomic_json(prepared/'manifest.json',manifest)
    with pytest.raises(ValueError,match='OUTPUT_DRIFT'):
        recover_codex_input(item,tmp_path/'recoveries')
