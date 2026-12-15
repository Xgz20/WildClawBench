"""Project sealed execution evidence without consulting any scoring work directory."""
from collections import Counter
import json
from pathlib import Path

from .common import file_sha256, inside, read_json

CHILD_PROOF = 'trace/bindings/workbuddy-agentcube-child-sdk.json'


def status(resource):
    main = [resource[field] for field in ('total_tokens', 'request_count', 'call_count', 'agent_duration_seconds')]
    if all(item['complete'] for item in main):
        return 'complete'
    return 'partial' if any(item['known_subtotal'] is not None for item in main) else 'unavailable'


def execution_files(root, identity):
    """The independent reader has already verified the backup. Recheck the same seal on both paths."""
    seal = read_json(root / '.execution-seal.json')
    if seal.get('identity') != identity:
        raise ValueError('REPORT_EXECUTION_RESOURCE_IDENTITY')
    entries = {r['path']: r for r in seal['entries'] if r.get('kind') == 'file'}

    def read(name, expected=None):
        item = entries.get(name)
        path = inside(root, name)
        if not item or (expected and expected != item['sha256']) or file_sha256(path) != item['sha256']:
            raise ValueError('REPORT_EXECUTION_RESOURCE_DRIFT')
        return path
    return entries, read


def transcript_counts(path, identity):
    calls = {}
    with path.open(encoding='utf-8-sig') as stream:
        for line in stream:
            if not line.strip():
                continue
            event = json.loads(line)
            if event.get('identity') != identity:
                raise ValueError('REPORT_TRANSCRIPT_IDENTITY_MISMATCH')
            if event.get('type') == 'tool_call':
                tool = event['tool']
                key, name = tool.get('call_id'), tool.get('name') or '未命名工具'
                if not key or calls.setdefault(key, name) != name:
                    raise ValueError('REPORT_TOOL_CALL_ID_CONFLICT')
    return Counter(calls.values())


def workbuddy_child(path, child):
    # A provider message can span several SDK records. Count it once within its bound session.
    ids, usage, calls = set(), {}, {}
    details = {'cache_read_input_tokens': {}, 'reasoning_output_tokens': {}}
    with path.open(encoding='utf-8-sig') as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            pd = row.get('providerData') or {}
            if row.get('type') not in ('session-meta', 'acp-terminal-state', 'model-usage') and row.get('sessionId') != child['session_id']:
                raise ValueError('REPORT_CHILD_SESSION_MISMATCH')
            if row.get('type') == 'function_call':
                key, name = row.get('callId'), row.get('name') or '未命名工具'
                if not key or calls.setdefault(key, name) != name:
                    raise ValueError('REPORT_TOOL_CALL_ID_CONFLICT')
            mid = pd.get('messageId')
            if not mid:
                continue
            ids.add(mid)
            raw = pd.get('rawUsage') or {}
            values = (raw.get('prompt_tokens', raw.get('inputTokens')), raw.get('completion_tokens', raw.get('outputTokens')),
                      raw.get('total_tokens', raw.get('totalTokens')))
            if not all(type(v) is int and v >= 0 for v in values) or not values[2]:
                continue
            if sum(values[:2]) != values[2] or usage.setdefault(mid, values) != values:
                raise ValueError('REPORT_CHILD_USAGE_CONFLICT')
            for field, bucket, key, limit in (
                ('cache_read_input_tokens', raw.get('prompt_tokens_details') or raw.get('inputTokensDetails'), 'cached_tokens', values[0]),
                ('reasoning_output_tokens', raw.get('completion_tokens_details') or raw.get('outputTokensDetails'), 'reasoning_tokens', values[1]),
            ):
                if isinstance(bucket, dict) and key in bucket:
                    v = bucket[key]
                    if type(v) is not int or not 0 <= v <= limit or details[field].setdefault(mid, v) != v:
                        raise ValueError('REPORT_CHILD_USAGE_CONFLICT')
    values = {'call_count': len(calls), 'request_count': len(ids) if ids else None}
    for field, readings in details.items():
        if ids and ids == readings.keys():
            values[field] = sum(readings.values())
    if ids and len(ids) == len(usage):
        for i, field in enumerate(('input_tokens', 'output_tokens', 'total_tokens')):
            values[field] = sum(v[i] for v in usage.values())
    return values, Counter(calls.values())


def project(core, root: Path, identity, resource, tools, *, supplement=False):
    entries, read = execution_files(root, identity)
    if 'resource-metrics.json' not in entries:
        return tools
    metrics = read_json(read('resource-metrics.json'))
    if metrics.get('identity') != identity:
        raise ValueError('REPORT_EXECUTION_RESOURCE_IDENTITY')
    for field in resource:
        value = core.metric_observation(metrics, field)
        if not supplement or resource[field]['status'] == 'unavailable':
            resource[field] = value
    if 'trace/trace-index.json' not in entries:
        return tools
    index = read_json(read('trace/trace-index.json'))
    if index.get('identity') != identity:
        raise ValueError('REPORT_TRACE_IDENTITY_MISMATCH')
    ref = index.get('transcript')
    if ref and tools.get('status') != 'complete':
        counts = transcript_counts(read('trace/' + ref['path'], ref['sha256']), identity)
        total = sum(counts.values())
        complete = index.get('completeness', {}).get('status') == 'complete' and resource['call_count']['value'] == total
        tools = {'status': 'complete' if complete else 'partial', 'total': total, 'by_tool': dict(counts)}
    if CHILD_PROOF not in entries:
        return tools
    proof = read_json(read(CHILD_PROOF))
    if (index.get('adapter', {}).get('id') != 'agentcube-workbuddy-native'
            or proof.get('schema') != 'wildclawbench.agentcube-workbuddy-child-sdk/v1'
            or proof.get('primary_sha256') not in {v['sha256'] for v in index.get('raw_trace', [])}):
        raise ValueError('REPORT_CHILD_PROOF_MISMATCH')
    sessions, parents = set(), set()
    counts = Counter(tools.get('by_tool', {}))
    for child in proof['children']:
        if (child['session_id'] in sessions or child['parent_call_id'] in parents
                or child['root_request_id'] != index['session']['turn_id']
                or not child['path'].startswith('raw/workbuddy-subagents/')):
            raise ValueError('REPORT_CHILD_SESSION_MISMATCH')
        sessions.add(child['session_id'])
        parents.add(child['parent_call_id'])
        values, calls = workbuddy_child(read('trace/' + child['path'], child['sha256']), child)
        counts.update(calls)
        for field, item in resource.items():
            if field not in {'call_count', 'request_count'} and not field.endswith('_tokens'):
                continue
            extra = values.get(field)
            known = [v for v in (item.get('known_subtotal'), extra) if v is not None]
            complete = item['complete'] and extra is not None
            item.update(value=sum(known) if complete else None, known_subtotal=sum(known) if known else None,
                        status='observed' if complete else 'partial' if known else 'unavailable', complete=complete,
                        coverage={'known': int(complete), 'total': 1, 'unit': 'task-turn'},
                        basis='主会话与可验证的 WorkBuddy 子会话，按会话和消息或调用 ID 去重')
    return {**tools, 'total': resource['call_count']['value'], 'by_tool': dict(counts),
            'linked_child_count': len(sessions)}
