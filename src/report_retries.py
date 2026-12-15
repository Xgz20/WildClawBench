"""Dual report views derived from frozen, version-bound execution outcomes."""
from statistics import mean

from . import confirmed_candidate_failure

POLICY = 'wildclawbench.candidate-retries/v2'
# V1 snapshots used three retries and did not store a limit.
LEGACY_LIMIT = 3


def row_limit(row):
    limit = row.get('candidate_retry_limit', LEGACY_LIMIT)
    if type(limit) is not int or not 1 <= limit <= 3:
        raise ValueError('REPORT_RETRY_LIMIT_INVALID')
    return limit


def effective_attempts(history, limit=LEGACY_LIMIT):
    attempts = []
    for entry in history:
        if entry['outcome'] == 'unconfirmed':
            continue
        attempts.append(entry)
        if entry['outcome'] == 'completed' or len(attempts) == 1 + limit:
            break
    return attempts


def validate(row):
    history = row['retry_attempts']
    if (not history or [a['version'] for a in history] != list(range(1, len(history) + 1))
            or len({a['attempt_id'] for a in history}) != len(history)):
        raise ValueError('REPORT_RETRY_HISTORY_INVALID')
    for entry in history:
        outcome = entry['outcome']
        if outcome == 'candidate_failure':
            confirmed_candidate_failure.verify(entry['confirmation'], task_id=row['task_id'],
                attempt_id=entry['attempt_id'], version=entry['version'])
        elif outcome not in {'completed', 'unconfirmed'} or entry.get('confirmation'):
            raise ValueError('REPORT_RETRY_HISTORY_INVALID')
    limit = row_limit(row)
    attempts = effective_attempts(history, limit)
    if not attempts:
        raise ValueError('REPORT_EXECUTION_RETRY_REQUIRED')
    chosen = attempts[-1]
    if (chosen['attempt_id'] != row['execution_attempt_id'] or chosen['version'] != row['execution_version']
            or (chosen['outcome'] == 'candidate_failure' and len(attempts) < 1 + limit and chosen != history[-1])):
        raise ValueError('REPORT_RETRY_HISTORY_INVALID')
    receipt = (row.get('evaluation') or {}).get('candidate_failure')
    if chosen['outcome'] == 'candidate_failure':
        if row['score_status'] != 'valid' or row['total_score'] != 0 or chosen['confirmation'] != receipt:
            raise ValueError('REPORT_RETRY_HISTORY_INVALID')
    elif receipt or row['execution_status'] != 'completed':
        raise ValueError('REPORT_RETRY_HISTORY_INVALID')


def overview_tables(data, labels):
    largest_limit = max(row_limit(row) for case in data['tasks'] for row in case.get('rounds', [case]))
    slots = ['首跑', *[f'第 {i} 次重跑' for i in range(1, largest_limit + 1)]]
    headers = ['比较对象', '体验均分 / 100', '有效用例', '用例数', '人工计零用例', '被测异常用例占比', '未完成用例',
               '重跑上限', *[name + '被测异常率' for name in slots],
               '第 ' + ' / '.join(str(i) for i in range(1, largest_limit + 1)) + ' 次有效重跑恢复轮数', '重跑额度耗尽轮数']
    rows = []
    details = []
    for unit in data['units']:
        cases = [case for case in data['tasks'] if case['unit_id'] == unit['unit_id']]
        limits = {row_limit(row) for case in cases for row in case.get('rounds', [case])}
        if len(limits) != 1:
            raise ValueError('REPORT_RETRY_LIMIT_INVALID')
        limit = limits.pop()
        scores = []
        failures = unfinished = 0
        totals = [0] * (limit + 1)
        failed = [0] * (limit + 1)
        recovered = [0] * limit
        exhausted = 0
        for case in cases:
            marked = False
            incomplete = False
            for row in case.get('rounds', [case]):
                history = row['retry_attempts']
                marked |= any(a['outcome'] == 'candidate_failure' for a in history)
                attempts = effective_attempts(history, limit)
                incomplete |= attempts[-1]['outcome'] != 'completed'
                for slot, attempt in enumerate(attempts):
                    totals[slot] += 1
                    failed[slot] += attempt['outcome'] == 'candidate_failure'
                retry_count = len(attempts) - 1
                if retry_count and attempts[-1]['outcome'] == 'completed':
                    recovered[retry_count - 1] += 1
                exhausted += retry_count == limit and attempts[-1]['outcome'] == 'candidate_failure'
                details.append([labels[unit['unit_id']], case['task_id'], row['run_index'], row['execution_version'],
                                retry_count, ', '.join('v' + str(a['version']) for a in history if a['outcome'] == 'candidate_failure'),
                                ', '.join('v' + str(a['version']) for a in history if a['outcome'] == 'unconfirmed')])
            failures += marked
            unfinished += incomplete
            case['experience_score'] = 0 if marked else case['total_score']
            if case['experience_score'] is not None:
                scores.append(case['experience_score'])
        average = mean(scores) if scores else None
        unit['retry_summary'] = {'experience_mean': average, 'experience_valid_cases': len(scores),
            'candidate_retry_limit': limit, 'affected_cases': failures, 'unfinished_cases': unfinished, 'recovered_on_retry': recovered,
            'exhausted_rounds': exhausted,
            'slots': [{'attempted': n, 'failed': f, 'rate': f / n if n else None} for n, f in zip(totals, failed)]}
        rates = [f'{f}/{n}（{f/n:.1%}）' if n else '—' for n, f in zip(totals, failed)]
        unavailable = ['—'] * (largest_limit - limit)
        recovery_counts = [str(n) for n in recovered] + unavailable
        rows.append([labels[unit['unit_id']], average * 100 if scores else None, len(scores), len(cases), failures,
                     failures / len(cases) if cases else None, unfinished,
                     limit, *rates, *unavailable, ' / '.join(recovery_counts), exhausted])
    rows.sort(key=lambda r: (r[1] is None, -(r[1] or 0), r[0]))
    experience = {'headers': headers, 'rows': rows, 'formats': {'1': '0.00', '5': '0.00%'}, 'score_columns': [1],
        'notes': ['所选轮次的任一执行版本有人工确认的被测失败，该用例体验分计 0。各阶段异常率为该阶段已确认被测失败数除以实际有效执行数，按原始用例轮次计。']}
    effectiveness = {'headers': ['比较对象', '效果均分 / 100', '有效用例', '未完成用例'],
        'rows': [[labels[u['unit_id']], u['score']['mean_score'] * 100 if u['score']['mean_score'] is not None else None,
                  u['score']['valid_score_count'], u['retry_summary']['unfinished_cases']] for u in data['units']],
        'formats': {'1': '0.00'}, 'score_columns': [1],
        'notes': ['取首个正常完成版本的评分。以人工确认失败定稿的轮次计 0；多轮先按题求均分。未完成用例按至少一个所选轮次未正常完成统计。']}
    detail = {'headers': ['比较对象', '用例 ID', '轮次', '定稿执行版本', '有效重跑数', '人工计零版本', '未标注异常版本'],
              'rows': details, 'score_columns': []}
    return experience, effectiveness, detail


def add_overview(data, sheet):
    presentation = data['presentation']
    experience, effectiveness, detail = overview_tables(data, presentation['unit_labels'])
    view = presentation['tables'][sheet]
    blocks = view['render_blocks']
    if sheet == '总览':
        # Keep the familiar effectiveness columns and move supplementary coverage to the resource appendix.
        coverage_sheet = '资源覆盖' if '资源覆盖' in presentation['tables'] else '资源覆盖与异常'
        if len(blocks) > 1 and coverage_sheet in presentation['tables']:
            presentation['tables'][coverage_sheet]['render_blocks'].extend(blocks[1:])
            del blocks[1:]
            view.pop('coverage_table', None)
            view['notes'] = [note.replace('见下表', f'见「{coverage_sheet}」') for note in view.get('notes', [])]
        main = blocks[0]['view']
        main['headers'] = [*main['headers'], '未完成用例']
        ordered = sorted(data['units'], key=lambda u: (u['score']['mean_score'] is None, -(u['score']['mean_score'] or 0), u['unit_id']))
        main['rows'] = [[*r, u['retry_summary']['unfinished_cases']] for r, u in zip(main['rows'], ordered, strict=True)]
        main['notes'] = [*effectiveness['notes'],
            f'资源按选定执行版本统计。星号或浅黄色表示已知小计，缺失不补零。推算请求和子会话统计范围见「{coverage_sheet}」。']
        blocks[0]['title'] = '任务效果对比'
        view.update(headers=main['headers'], rows=main['rows'])
    else:
        blocks.insert(0, {'title': '任务效果对比', 'view': effectiveness})
    blocks.insert(0, {'title': '原生执行体验对比', 'view': experience})
    appendix = presentation['tables'].get('分轮明细') or presentation['tables']['用例对比明细']
    appendix['render_blocks'].append({'title': '执行重跑与人工标注', 'view': detail})
    data['semantics']['retry_policy'] = POLICY
