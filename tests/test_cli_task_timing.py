import hashlib
import json
from pathlib import Path
import sqlite3

import pytest

from src.utils.task_timing import read_task_timing


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(row) + '\n' for row in rows))


def codex(root, duration=57000):
    write(root / 'chat.jsonl', [
        {'type': 'event_msg', 'timestamp': '2026-11-27T14:57:54Z', 'payload': {'type': 'task_started', 'turn_id': 't'}},
        {'type': 'event_msg', 'timestamp': '2026-11-27T14:58:51Z', 'payload': {'type': 'task_complete', 'turn_id': 't', 'duration_ms': duration}},
    ])


def test_codex_uses_bound_native_duration_and_preserves_zero(tmp_path):
    codex(tmp_path)
    result = read_task_timing(tmp_path, 'codex')
    assert result['seconds'] == 57 and result['turn_id'] == 't'
    assert result['sources'][0]['sha256'] == hashlib.sha256((tmp_path / 'chat.jsonl').read_bytes()).hexdigest()
    codex(tmp_path, 0)
    assert read_task_timing(tmp_path, 'codex')['seconds'] == 0


@pytest.mark.parametrize('duration', [None, -1, True, float('inf'), '57000'])
def test_codex_missing_native_duration_never_falls_back_to_timestamps_or_runner(tmp_path, duration):
    codex(tmp_path, duration)
    (tmp_path / 'usage.json').write_text('{"elapsed_time":58.68}')
    assert read_task_timing(tmp_path, 'codex')['status'] == 'unavailable'


def test_codex_refuses_incomplete_or_interleaved_native_turns(tmp_path):
    codex(tmp_path)
    with (tmp_path / 'chat.jsonl').open('a') as stream:
        stream.write(json.dumps({'type': 'event_msg', 'payload': {'type': 'task_started', 'turn_id': 'other'}}) + '\n')
    assert read_task_timing(tmp_path, 'codex')['status'] == 'unavailable'
    (tmp_path / 'chat.jsonl').unlink()
    (tmp_path / 'chat.jsonl').symlink_to(tmp_path.parent / 'outside.jsonl')
    assert read_task_timing(tmp_path, 'codex')['status'] == 'unavailable'


def test_claude_uses_native_result_duration_not_api_time(tmp_path):
    write(tmp_path / 'agent.log', [
        {'type': 'system', 'subtype': 'init', 'session_id': 'main'},
        {'type': 'result', 'session_id': 'main', 'uuid': 'result', 'duration_ms': 49898, 'duration_api_ms': 20000},
    ])
    result = read_task_timing(tmp_path, 'claudecode')
    assert result['seconds'] == 49.898
    assert result['method'] == 'claudecode.result.duration_ms'


def test_claude_does_not_mix_two_sessions(tmp_path):
    write(tmp_path / 'agent.log', [
        {'type': 'system', 'subtype': 'init', 'session_id': 'main'},
        {'type': 'result', 'session_id': 'child', 'duration_ms': 1000},
    ])
    assert read_task_timing(tmp_path, 'claudecode')['status'] == 'unavailable'


def test_opencode_includes_first_response_latency_and_does_not_touch_wal(tmp_path):
    path = tmp_path / 'opencode_data/opencode.db';path.parent.mkdir()
    writer = sqlite3.connect(path)
    try:
        writer.execute('PRAGMA journal_mode=WAL')
        writer.execute('CREATE TABLE session(id TEXT,parent_id TEXT)')
        writer.execute('CREATE TABLE message(id TEXT,session_id TEXT,time_created INTEGER,data TEXT)')
        writer.execute("INSERT INTO session VALUES ('main',NULL)")
        for identifier, value in [('user', {'role': 'user', 'time': {'created': 1000}}),
            ('step1', {'role': 'assistant', 'parentID': 'user', 'finish': 'tool-calls', 'time': {'completed': 5000}}),
            ('final', {'role': 'assistant', 'parentID': 'user', 'finish': 'stop', 'time': {'completed': 56701}})]:
            writer.execute('INSERT INTO message VALUES (?,?,?,?)', (identifier, 'main', {'user': 1, 'step1': 2, 'final': 3}[identifier], json.dumps(value)))
        writer.commit()
        before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in path.parent.iterdir()}
        assert read_task_timing(tmp_path, 'opencode')['seconds'] == 55.701
        assert {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in path.parent.iterdir()} == before
    finally:
        writer.close()


def test_dsh_pairs_main_turn_and_ignores_child_session(tmp_path):
    for session, depth, start, end in [('main', 0, 1000, 28286), ('child', 1, 1000, 9000)]:
        write(tmp_path / 'dsh_sessions' / session / 'session.v4.jsonl', [
            {'type': 'session', 'id': session, 'version': 4, 'delegationDepth': depth},
            {'type': 'turn/start', 'time': start, 'data': {'turn': {'id': 'turn', 'state': 'running'}}},
            {'type': 'turn/end', 'time': end, 'data': {'turn': {'id': 'turn', 'state': 'completed'}}},
        ])
    result = read_task_timing(tmp_path, 'deepseek-harness')
    assert result['seconds'] == 27.286 and result['session_id'] == 'main'


def test_missing_and_malformed_traces_remain_unavailable(tmp_path):
    assert read_task_timing(tmp_path, 'codex')['seconds'] is None
    codex(tmp_path)
    with (tmp_path / 'chat.jsonl').open('a') as stream:stream.write('{broken\n')
    assert read_task_timing(tmp_path, 'codex')['status'] == 'unavailable'
    assert read_task_timing(tmp_path, 'unsupported')['status'] == 'unavailable'
