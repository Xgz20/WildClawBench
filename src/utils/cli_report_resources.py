"""Resource observations for selected CLI execution attempts. Scores are never usage sources."""
import math

from ..report_observations import transcript_tools
from .task_timing import read_task_timing

FIELDS = ('total_tokens', 'request_count', 'task_duration_seconds', 'call_count', 'elapsed_time')


def scope(harness):
    scopes = {
        'opencode': '含任务下的子会话，按 step-finish 计请求',
        'deepseek-harness': '含归档子会话，按带用量的模型响应计数',
        'claudecode': '含原生汇总及轨迹内可关联的子调用，缺少请求事件时按消息推算',
        'codex': '绑定会话，按用量增量推算，未关联子会话不计入',
    }
    return scopes.get(harness, '仅计原执行可观察记录')


def number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def observed_usage(source):
    data = dict(source or {})
    if data.get('usage_complete') is False or data.get('usage_source') == 'unavailable':
        for key in list(data):
            if key.endswith('_tokens') or (key == 'request_count' and not data[key]):
                data.pop(key)
    return data


def read_round(path, harness, source, usage, status, classify):
    harness = source.get('harness') or harness
    timing = source.get('task_timing') or read_task_timing(path, harness)
    raw = usage
    usage = observed_usage(raw)
    if (raw.get('usage_complete') is False and raw.get('usage_source') != 'unavailable'
            and number(raw.get('total_tokens')) and raw['total_tokens'] > 0):
        usage['partial_total_tokens'] = raw['total_tokens']
    usage['task_duration_seconds'] = timing.get('seconds') if timing.get('status') == 'observed' else None
    if not number(usage.get('elapsed_time')):
        usage['elapsed_time'] = status.get('elapsed_time')
    transcript = next((path / name for name in ('chat_openclaw.jsonl', 'chat.jsonl') if (path / name).is_file()), None)
    frozen = path / 'scoring-input/transcript.jsonl'
    detail = classify(transcript or (frozen if frozen.is_file() else None), harness, path)
    usage['call_count'] = detail['total'] or usage.get('call_count')
    if frozen.is_file() and harness in {'claudecode', 'codex', 'deepseek-harness', 'opencode'}:
        calls = transcript_tools(frozen)
        if calls['total'] is not None:
            usage['call_count'] = calls['total'] if calls['status'] == 'complete' else None
            if calls['status'] == 'partial':
                usage['partial_call_count'] = calls['total']
            actual = {k: v['total'] for k, v in detail['by_tool'].items()}
            if actual != calls['by_tool']:
                # Missing results do not erase attempts. Never impute a successful call.
                detail = {'by_tool': {}, 'format_unresolved': 0}
                for name, count in calls['by_tool'].items():
                    detail['by_tool'][name] = {'total': count, 'unclear': count, 'failure': 0,
                                              'success': 0, 'format_error': 0}
                detail.update(total=calls['total'], unclear=calls['total'], format_unresolved=calls['total'])
    usage['request_inferred'] = harness in {'codex', 'claudecode'} and usage.get('request_count_source') != 'native'
    return usage, detail


def summarize(rounds):
    result = {}
    for key in FIELDS:
        values = [row[key] for row in rounds if number(row.get(key))]
        known, count = len(values), len(rounds)
        partial = [row['partial_' + key] for row in rounds if number(row.get('partial_' + key)) and not number(row.get(key))]
        result[key] = {'total': sum(values) if known and known == count else None,
                       'known_subtotal': sum(values + partial) if values or partial else None,
                       'known': known, 'partial': len(partial), 'count': count}
    result['request_count']['inferred'] = sum(bool(row.get('request_inferred')) and number(row.get('request_count'))
                                              for row in rounds)
    return result


def display(resources, field):
    metric = resources[field]
    if metric['total'] is not None:
        return round(metric['total'], 3) if field in ('elapsed_time', 'task_duration_seconds') else metric['total']
    if metric['known_subtotal'] is None:
        return '-'
    partial = f"+{metric['partial']}部分" if metric.get('partial') else ''
    return f"{round(metric['known_subtotal'], 3)}* ({metric['known']}{partial}/{metric['count']})"


def formatted(item, field):
    resources = item.get('resource_coverage')
    value = display(resources, field) if resources else item.get(field)
    return f'{value:,}' if number(value) else value or '-'
