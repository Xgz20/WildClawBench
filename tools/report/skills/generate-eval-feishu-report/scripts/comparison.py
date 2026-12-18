"""Read verified per-case observations. Never infer a failed attempt from a low score."""
from collections import defaultdict
from math import isfinite, isclose
from statistics import fmean
import re

AXES = {'prompt': '系统提示词', 'components': '组件', 'version': '客户端版本',
        'model': '模型', 'harness': '客户端', 'configuration': '配置', 'stability': '稳定性'}
WEB = 'wildclawbench.web-e2e-report-data/v1'


def number(x):
    return type(x) in (int, float) and isfinite(x)


def average(xs):
    values = [v for v in xs if number(v)]
    return fmean(values) if values else None


def points(x, scale=100):
    if x is None:
        return None
    if not number(x) or x < 0 or x * scale > 100.000001:
        raise ValueError('分值超出报告约定的范围')
    return x * scale


def resource(row, key, standalone_web):
    """A multi-round comparison must not use an incomplete sum as a case mean."""
    if standalone_web:
        value = (row.get('resource_metrics') or {}).get(key, row.get(key))
        return value if number(value) and value >= 0 else None
    values = []
    for original in row.get('rounds') or [row]:
        obs = (original.get('resource') or {}).get(key) or {}
        val = obs.get('value')
        if obs.get('complete') is not True or not number(val) or val < 0:
            return None
        values.append(val)
    return average(values)


def display(text):
    # Batch IDs belong in the evidence index only.
    return re.sub(r'(?:(?:批次|执行|评分组|CLI|端到端)\s*)?#\d+\b', '', text).strip(' ·-')


def normalize(data, aliases=None):
    standalone = data.get('schema_version') == WEB
    labels = (data.get('presentation') or {}).get('unit_labels', {})
    aliases = aliases or {}
    grouped = defaultdict(dict)
    for t in data['detail_rows' if standalone else 'tasks']:
        uid = t['unit' if standalone else 'unit_id']
        tid = t['task_id']
        if not isinstance(tid, str) or not tid or tid in grouped[uid]:
            raise ValueError('逐题数据缺少任务 ID 或同一单元重复计题')
        effect = t.get('total_score') if standalone or t.get('score_status') == 'valid' else None
        experience = t.get('experience_score') if effect is not None else None
        rounds = t.get('rounds') or [t]
        observed = [((r.get('resource') or {}).get('request_count') or {}).get('reconnect_count') for r in rounds]
        grouped[uid][tid] = {
            'effect': points(effect, 1 if standalone else 100), 'experience': points(experience),
            'tokens': resource(t, 'total_tokens', standalone),
            'seconds': resource(t, 'agent_duration_seconds', standalone),
            'requests': resource(t, 'request_count', standalone),
            'tools': resource(t, 'call_count', standalone),
            'reconnects': sum(observed) if all(type(n) is int and n >= 0 for n in observed) else None,
            'name': t.get('task_name') or tid, 'category': t.get('category'), 'difficulty': t.get('difficulty'),
        }
    units = {}
    for unit in data['units']:
        uid = unit['unit' if standalone else 'unit_id']
        if not uid or uid in units or uid not in grouped:
            raise ValueError('报告缺少逐题数据或单元标识不唯一')
        cases = grouped[uid]
        label = labels.get(uid) or unit.get('label') or uid
        name = display(aliases.get(uid) or label)
        if not name or name in {u['name'] for u in units.values()}:
            raise ValueError('单元展示名为空或重复，请用 aliases 提供可区分的配置名')
        score = unit.get('score', {})
        mean = points(unit['total_average_score'], 1) if standalone else points(score['mean_score'])
        retry = unit.get('retry_summary') or {}
        exp = points(retry.get('experience_mean'))
        valid = [c['effect'] for c in cases.values() if number(c['effect'])]
        exps = [c['experience'] for c in cases.values() if number(c['experience'])]
        for expected, vals in ((mean, valid), (exp, exps)):
            # The standalone Web exporter stores a two-decimal percentage.
            if (expected is None) != (not vals) or (vals and not isclose(
                    expected, fmean(vals), abs_tol=0.00500001 if standalone else 1e-6)):
                raise ValueError(f'{name} 的汇总分和逐题成绩不一致')
        if score.get('valid_score_count', len(valid)) != len(valid):
            raise ValueError('有效题数与逐题数据不一致')
        if exp is not None and len(exps) != len(valid):
            raise ValueError('体验分与效果分的有效题目不一致')
        units[uid] = dict(name=name, original=label, cases=cases, effect=mean, experience=exp,
                          valid=len(valid), total=len(cases), marked=retry.get('affected_cases'),
                          unfinished=retry.get('unfinished_cases'), recovered=sum(retry.get('recovered_on_retry', [])) if retry else None,
                          full=sum(v == 100 for v in valid), high=sum(v >= 90 for v in valid),
                          low=sum(v < 60 for v in valid), zero=valid.count(0),
                          tags=(unit.get('unit_display') or {}).get('tags', []))
    if not units or set(units) != set(grouped) or set(aliases) - set(units):
        raise ValueError('报告单元与明细或展示配置不匹配')
    return units


def contrast(units, spec):
    a, b = spec['baseline'], spec['target']
    if a == b or a not in units or b not in units:
        raise ValueError('请选择报告内两个不同的单元')
    axis = spec.get('axis', 'configuration')
    if axis not in AXES:
        raise ValueError('未知的对比因素')
    base, target = units[a]['cases'], units[b]['cases']
    ids = sorted(t for t in base.keys() & target.keys()
                 if base[t]['effect'] is not None and target[t]['effect'] is not None)
    if not ids:
        raise ValueError('两个单元没有共同有效题目，无法逐题比较')
    result = dict(axis=axis, label=spec.get('label') or AXES[axis], baseline=a, target=b,
                  paired=len(ids), scope=len(base.keys() | target.keys()), changes={})
    for key in ('effect', 'experience', 'tokens', 'seconds', 'requests', 'tools'):
        values = [(base[t][key], target[t][key]) for t in ids
                  if number(base[t][key]) and number(target[t][key])]
        left, right = average(x for x, _ in values), average(y for _, y in values)
        result['changes'][key] = {
            'n': len(values), 'before': left, 'after': right,
            'delta': right - left if values else None,
            'percent': (right / left - 1) * 100 if left else None,
            'higher': sum(y > x for x, y in values), 'same': sum(y == x for x, y in values),
            'lower': sum(y < x for x, y in values),
        }
    result['cases'] = [{'task_id': t, 'name': base[t]['name'], 'before': base[t]['effect'],
                        'after': target[t]['effect'], 'delta': target[t]['effect'] - base[t]['effect']}
                       for t in ids]
    return result


def comparisons(units, pairs):
    if not isinstance(pairs, list) or len(pairs) > 30:
        raise ValueError('专项对比最多 30 组')
    seen = set()
    results = []
    for spec in pairs:
        if not isinstance(spec, dict) or set(spec) - {'axis', 'label', 'baseline', 'target'}:
            raise ValueError('专项对比参数有误')
        pair = contrast(units, spec)
        key = pair['baseline'], pair['target']
        if key in seen:
            raise ValueError('请删除重复的对比')
        seen.add(key)
        results.append(pair)
    return results
