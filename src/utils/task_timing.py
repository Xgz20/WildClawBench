"""Read native CLI task timing without changing execution artifacts.

Runner elapsed_time includes preparation and is deliberately never a fallback.
OpenCode databases are copied before opening, including WAL, so SQLite cannot
change an original shared-memory file while observing historical evidence.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import shutil
import sqlite3
import tempfile

SCHEMA = 'wildclawbench.cli-task-timing/v1'
MAX_BYTES = 64 * 1024 * 1024


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return value if value >= 0 and math.isfinite(value) else None
    except OverflowError:
        return None


def unavailable(reason):
    return {'schema': SCHEMA, 'status': 'unavailable', 'seconds': None, 'reason': reason}


def _bytes(root, path):
    if path.is_symlink() or not path.resolve().is_relative_to(root) or path.stat().st_size > MAX_BYTES:
        raise ValueError('native_source_invalid')
    return path.read_bytes()


def _rows(root, path, *, noise=False):
    raw = _bytes(root, path)
    # Some Claude logs are a JSON array; CLI streams are JSONL with optional
    # non-JSON startup diagnostics. Never inspect strings inside tool results.
    try:
        doc = json.loads(raw)
        values = doc if isinstance(doc, list) else doc.get('messages', [doc])
        return [row for row in values if isinstance(row, dict)] if isinstance(values, list) else []
    except (ValueError, AttributeError):
        rows = []
        for line in raw.splitlines():
            if not line.strip(): continue
            try:
                row = json.loads(line)
                if isinstance(row, dict): rows.append(row)
            except ValueError:
                if not noise or line.lstrip().startswith(b'{'): raise
                continue
        return rows


def _observed(root, seconds, method, paths, **identity):
    if number(seconds) is None:
        return unavailable('native_duration_invalid')
    return {'schema': SCHEMA, 'status': 'observed', 'seconds': round(seconds, 3),
            'method': method, 'sources': [{'path': str(path.relative_to(root)),
                'sha256': hashlib.sha256(_bytes(root, path)).hexdigest()} for path in paths], **identity}


def _codex(root, path):
    rows = _rows(root, path)
    starts, ends = {}, {}
    for row in rows:
        payload = row.get('payload') or {}
        if row.get('type') != 'event_msg' or not isinstance(payload, dict): continue
        kind, turn = payload.get('type'), payload.get('turn_id')
        if kind == 'task_started' and turn:
            starts.setdefault(turn, []).append(row)
        elif kind == 'task_complete' and turn:
            ends.setdefault(turn, []).append(payload)
    if len(starts) != 1 or set(starts) != set(ends):
        return unavailable('native_task_binding_incomplete')
    turn = next(iter(starts))
    if len(starts[turn]) != 1 or len(ends[turn]) != 1:
        return unavailable('native_task_binding_ambiguous')
    milliseconds = number(ends[turn][0].get('duration_ms'))
    if milliseconds is None: return unavailable('native_duration_missing')
    return _observed(root, milliseconds / 1000, 'codex.task_complete.duration_ms', [path], turn_id=turn)


def _claude(root, path):
    rows = _rows(root, path, noise=path.name == 'agent.log')
    sessions = {row.get('session_id') for row in rows if row.get('type') == 'system'
                and row.get('subtype') == 'init' and row.get('session_id')}
    results = {}
    for row in rows:
        if row.get('type') != 'result' or not row.get('session_id'): continue
        key = (row['session_id'], row.get('uuid') or row.get('result_index'))
        if key in results and results[key] != row: return unavailable('native_result_conflict')
        results[key] = row
    if len(results) != 1: return unavailable('native_result_missing_or_ambiguous')
    row = next(iter(results.values()))
    if sessions and sessions != {row['session_id']}: return unavailable('native_session_mismatch')
    milliseconds = number(row.get('duration_ms'))
    if milliseconds is None: return unavailable('native_duration_missing')
    return _observed(root, milliseconds / 1000, 'claudecode.result.duration_ms', [path], session_id=row['session_id'])


def _opencode(root, path):
    paths = [path] + ([Path(str(path) + '-wal')] if Path(str(path) + '-wal').is_file() else [])
    with tempfile.TemporaryDirectory(prefix='native-task-timing-') as temp:
        copied = Path(temp) / 'opencode.db'
        for source in paths:
            _bytes(root, source)
            shutil.copyfile(source, str(copied) + ('-wal' if source != path else ''))
        connection = sqlite3.connect(copied.as_uri() + '?mode=ro', uri=True)
        try:
            sessions = connection.execute('SELECT id FROM session WHERE parent_id IS NULL').fetchall()
            if len(sessions) != 1: return unavailable('native_session_ambiguous')
            session = sessions[0][0]
            messages = [(identifier, json.loads(raw)) for identifier, raw in connection.execute(
                'SELECT id,data FROM message WHERE session_id=? ORDER BY time_created,id', (session,))]
        finally:
            connection.close()
    users = [(identifier, row) for identifier, row in messages if row.get('role') == 'user']
    if len(users) != 1: return unavailable('native_task_binding_ambiguous')
    user_id, user = users[0]
    assistants = [row for _, row in messages if row.get('role') == 'assistant' and row.get('parentID') == user_id]
    if not assistants: return unavailable('native_terminal_missing')
    last = assistants[-1]
    if last.get('finish') not in {'stop', 'length', 'content-filter', 'error'}:
        return unavailable('native_terminal_missing')
    start = number((user.get('time') or {}).get('created'))
    end = number((last.get('time') or {}).get('completed'))
    if start is None or end is None or end < start: return unavailable('native_task_timestamps_invalid')
    return _observed(root, (end - start) / 1000, 'opencode.user_created_to_assistant_completed', paths, session_id=session)


def _dsh(root, paths):
    mains = {}
    for path in paths:
        rows = _rows(root, path)
        if not rows or rows[0].get('type') != 'session': continue
        header = rows[0]
        if header.get('delegationDepth', 0) != 0: continue
        session = header.get('id')
        if not session: continue
        if session in mains:
            if mains[session][1] != rows: return unavailable('native_session_conflict')
            continue
        mains[session] = (path, rows)
    if len(mains) != 1: return unavailable('native_session_missing_or_ambiguous')
    session, (path, rows) = next(iter(mains.items()))
    starts = [row for row in rows if row.get('type') == 'turn/start']
    ends = [row for row in rows if row.get('type') == 'turn/end']
    if len(starts) != 1 or len(ends) != 1: return unavailable('native_turn_incomplete_or_ambiguous')
    start, end = starts[0], ends[0]
    def turn_id(row):
        value = (row.get('data') or {}).get('turn')
        return value.get('id') if isinstance(value, dict) else value
    if not turn_id(start) or turn_id(start) != turn_id(end):
        return unavailable('native_turn_mismatch')
    begin, finish = number(start.get('time')), number(end.get('time'))
    if begin is None or finish is None or finish < begin: return unavailable('native_task_timestamps_invalid')
    return _observed(root, (finish - begin) / 1000, 'dsh.turn_start_to_turn_end', [path], session_id=session)


@lru_cache(maxsize=512)
def _cached(root_name, harness, stamps):
    root = Path(root_name)
    paths = [root / name for name, _, _ in stamps]
    try:
        if harness in {'codex', 'astroncode'}:
            return _codex(root, paths[0]) if paths else unavailable('native_trace_missing')
        if harness == 'claudecode':
            result = unavailable('native_trace_missing')
            for path in paths:
                result = _claude(root, path)
                if result['status'] == 'observed': return result
            return result
        if harness == 'opencode':
            databases = [path for path in paths if path.suffix == '.db']
            return _opencode(root, databases[0]) if len(databases) == 1 else unavailable('native_database_missing_or_ambiguous')
        if harness == 'deepseek-harness': return _dsh(root, paths)
        return unavailable('native_timing_harness_unsupported')
    except (OSError, ValueError, TypeError, KeyError, AttributeError, sqlite3.Error):
        return unavailable('native_trace_unreadable')


def read_task_timing(run_dir, harness):
    root = Path(run_dir).resolve()
    if harness in {'codex', 'astroncode'}:
        paths = [root / 'chat.jsonl']
    elif harness == 'claudecode':
        paths = [root / 'agent.log', root / 'claude_code_log/chat.json']
    elif harness == 'opencode':
        paths = sorted((root / 'opencode_data').rglob('opencode*.db'))
        paths += [Path(str(path) + '-wal') for path in list(paths)]
    elif harness == 'deepseek-harness':
        paths = sorted((root / 'dsh_sessions').rglob('session*.jsonl'))
    else:
        return unavailable('native_timing_harness_unsupported')
    try:
        stamps = tuple((str(path.relative_to(root)), path.stat().st_mtime_ns, path.stat().st_size)
                       for path in paths if path.is_file())
        # The cached value is internal; callers must not mutate cached evidence.
        return json.loads(json.dumps(_cached(str(root), harness, stamps)))
    except (OSError, ValueError):
        return unavailable('native_trace_unreadable')
