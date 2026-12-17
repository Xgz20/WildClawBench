"""One small, reviewable publication plan for both the offline preview and Feishu."""
import hashlib
import json
import re
from decimal import Decimal, ROUND_HALF_UP
from statistics import median
from urllib.parse import urlsplit

from comparison import AXES, WEB, average, comparisons, display, normalize, number

SCHEMA = 'wildclawbench.feishu-report/v1'
HEADINGS = {'benchmark': '综合对比', 'configuration': '配置对比', 'version': '版本回归',
            'prompt': '系统提示词对比', 'components': '组件对比', 'stability': '执行稳定性',
            'model': '模型对比', 'harness': '客户端对比'}
DIMS = {'分类对比': '分类维度', 'Agent能力对比': 'Agent 能力', 'Agent五维能力对比': 'Agent 五维能力',
        '难度对比': '难度等级', '模态对比': '模态对比'}


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def text(s, limit=500):
    if not isinstance(s, str) or len(s) > limit or any(ord(ch) < 32 and ch not in '\n\r\t' for ch in s):
        raise ValueError(f'文本格式有误或超过 {limit} 个字符')
    return ' '.join(s.split())


def url(s):
    if not s:
        return ''
    parsed = urlsplit(s)
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password
            or re.search(r'[\s\\<>"]', s) or len(s) > 2048):
        raise ValueError('请填写有效的 HTTPS 文档链接')
    return s


def fmt(x, places=2, signed=False):
    if not number(x):
        return '—'
    # Remove binary subtraction noise (e.g. 7.474999999999994) only for display.
    value = Decimal(str(round(x, 12))).quantize(Decimal(10) ** -places, rounding=ROUND_HALF_UP)
    if not value:
        value = abs(value)
    return ('+' if signed and value > 0 else '') + f'{value:,.{places}f}'


def rank(rows, field):
    return sorted(rows, key=lambda x: (x[field] is None, -(x[field] or 0), x['name']))


def best(rows, field, noun):
    values = [r for r in rank(rows, field) if r[field] is not None]
    if not values:
        return noun + '没有可用记录。'
    top = values[0]
    if len(values) > 1 and fmt(top[field]) == fmt(values[1][field]) and top[field] != values[1][field]:
        gap = top[field] - values[1][field]
        distance = f'相差 {fmt(gap, 4)} 分' if gap >= 0.00005 else '差值小于 0.0001 分'
        return (f"{top['name']} 和 {values[1]['name']} 的{noun}保留两位小数均为 {fmt(top[field])} 分，"
                f"未舍入均分{distance}。")
    names = [u['name'] for u in values if u[field] == top[field]]
    if len(names) == len(values) and len(names) > 1:
        return f"各组{noun}均为 {fmt(top[field])} 分。"
    lead = '、'.join(names[:2]) + ('等' if len(names) > 2 else '')
    suffix = '，并列最高' if len(names) > 1 else ('，本轮最高' if len(values) > 1 else '')
    return f"{lead} 的{noun}为 {fmt(top[field])} 分{suffix}。"


def analyze_pair(pair, units):
    base, target = (units[pair[k]]['name'] for k in ('baseline', 'target'))
    change = pair['changes']
    score = change['effect']
    msg = (f"{target} 相比 {base}，效果分变化 {fmt(score['delta'], signed=True)} 分。共同有效的 {score['n']} 题中，"
           f"{score['higher']} 题得分更高，{score['same']} 题持平，{score['lower']} 题更低。")
    for key, label in [('tokens', 'Token'), ('seconds', '耗时')]:
        part = change[key]
        if part['n'] < score['n']:
            msg += f"{label}可配对 {part['n']}/{score['n']} 题。"
    return msg


def build(data, options, source_sha):
    if not isinstance(options, dict) or set(options) - {
        'title', 'goal', 'focus', 'pairs', 'aliases', 'takeaway', 'archive_url', 'details_url', 'reference_url'
    }:
        raise ValueError('飞书发布配置有误')
    web_source = data.get('schema_version') == WEB
    title = text(options.get('title') or data.get('title') or ('Web 站点评测报告' if web_source else '通用评测报告'), 200)
    goal = text(options.get('goal') or data.get('evaluation_goal') or '')
    focus = options.get('focus', 'benchmark')
    if focus not in HEADINGS or not title:
        raise ValueError('标题或报告主题有误')
    aliases = options.get('aliases', {})
    if not isinstance(aliases, dict):
        raise ValueError('单元展示名必须是映射')
    for value in aliases.values():
        if not text(value, 180):
            raise ValueError('请填写可读的单元名')
    units = normalize(data, aliases)
    pairs = comparisons(units, options.get('pairs', []))
    links = {k: url(options.get(k)) for k in ('details_url', 'archive_url', 'reference_url')}
    ranked = rank(units.values(), 'effect')
    labels = {u['original']: u['name'] for u in ranked}
    experience = [u for u in ranked if u['experience'] is not None]
    separate = any(u['marked'] or abs(u['effect'] - u['experience']) > 1e-9 for u in experience)
    count = sum(u['total'] for u in ranked)
    valid = sum(u['valid'] for u in ranked)
    common = set.intersection(*[{k for k, x in u['cases'].items() if x['effect'] is not None} for u in ranked])
    aligned = all(u['valid'] == len(common) for u in ranked)
    tables = data.get('presentation', {}).get('tables', {})
    blocks = []
    def paragraph(value, kind='text'):
        blocks.append({'type': kind, 'text': value})

    def section(name):
        paragraph(name, 'heading')

    def table(headers, rows, *, scores=(), chart=False):
        if not rows or any(len(row) != len(headers) for row in rows):
            raise ValueError('表格行列不一致')
        blocks.append({'type': 'chart' if chart else 'table', 'headers': headers, 'rows': rows,
                       'scores': list(scores)})

    if goal:
        paragraph('评测目标　' + goal, 'quote')
    task_count = len(set().union(*(u['cases'] for u in ranked)))
    paragraph(f"评测范围　{len(units)} 个单元，覆盖 {task_count} 道题，共 {count} 条用例结果，有效评分 {valid} 条，"
              f"无有效评分 {count-valid} 条。", 'quote')
    if not aligned:
        paragraph(f'各单元有效题目不同。跨单元共同有效 {len(common)} 题，专项分差按每对单元的共同有效题目计算。', 'notice')
    if (data.get('version_comparison') or {}).get('mixed'):
        paragraph('本次包含多个冻结题库版本。解读接近的成绩时，请结合题面与评分材料差异。', 'note')
    summary = best(ranked, 'effect', '任务效果分') if aligned else '各组有效范围不同，以同题配对结果为准。'
    if separate and aligned and len(experience) == len(ranked):
        summary += best(experience, 'experience', '用户体验分')
    paragraph('主要发现　' + summary, 'quote')
    if options.get('takeaway'):
        paragraph(text(options['takeaway'], 800))

    section('评测总览')
    table(['评测单元', '任务效果', '用户体验', '体验降幅', '计零题数', '未完成'],
          [[u['name'], fmt(u['effect']), fmt(u['experience']),
            fmt(u['effect']-u['experience']) if u['experience'] is not None else '—',
            fmt(u['marked'], 0), fmt(u['unfinished'], 0)] for u in ranked], scores=[1, 2], chart=separate)
    paragraph('任务效果取正常完成版本的有效成绩，多轮先按题汇总。经人工确认被测失败并最终计零的题目保留零分。')
    if experience:
        paragraph('用户体验还考虑被测对象执行失败。某题任一所选轮次有经确认的被测失败，重跑成功后仍按体验零分统计。重连本身不触发计零。')
    if len(experience) != len(ranked):
        paragraph('部分或全部单元缺少体验统计，表中用“—”表示。未根据任务效果分推算体验分。', 'notice')
    if experience and not separate and len(experience) == len(ranked):
        paragraph('各单元的两项成绩一致，合并展示。')
    section('任务效果对比')
    strongest = max(ranked, key=lambda u: u['full'])
    if strongest['full']:
        paragraph(f"{strongest['name']} 有 {strongest['full']} 题满分，{strongest['high']} 题达到 90 分。")
    table(['评测单元', '效果分', '有效 / 全部', '满分题', '≥90 分', '<60 分', '零分题'],
          [[u['name'], fmt(u['effect']), f"{u['valid']}/{u['total']}", u['full'], u['high'], u['low'], u['zero']]
           for u in ranked], scores=[1])
    if separate or (focus == 'stability' and experience):
        section('用户体验对比')
        lost = max(experience, key=lambda u: u['effect'] - u['experience'])
        paragraph(f"{lost['name']} 的效果分与体验分相差 {fmt(lost['effect'] - lost['experience'])} 分，"
                  f"有 {fmt(lost['marked'], 0)} 题体验计零。")
        table(['评测单元', '体验分', '计零题数', '有效重跑恢复轮数', '未完成题数'],
              [[u['name'], fmt(u['experience']), fmt(u['marked'], 0), fmt(u['recovered'], 0), fmt(u['unfinished'], 0)]
               for u in rank(ranked, 'experience')], scores=[1])

    if pairs:
        section('专项分析 · ' + HEADINGS[focus])
        paragraph('分差按目标减基线计算。Token 和耗时按同题完整记录的单题均值计算变化率，基线为零时不计算比例。')
        rows = []
        for p in pairs:
            fields = p['changes']
            def delta(key):
                m = fields[key]
                if key in ('effect', 'experience'):
                    return fmt(m['delta'], signed=True)
                return fmt(m['percent'], 1, True)+'%' if m['percent'] is not None else '—'
            rows.append([text(p['label'], 100), units[p['baseline']]['name'], units[p['target']]['name'],
                         f"{p['paired']}/{p['scope']}", *[delta(k) for k in ('effect', 'experience', 'tokens', 'seconds')]])
        table(['因素', '基线', '目标', '同题 / 全部', '效果分差', '体验分差', 'Token', '耗时'], rows)
        for axis in dict.fromkeys(p['axis'] for p in pairs):
            selected = [p for p in pairs if p['axis'] == axis]
            gains = [p['changes']['effect']['delta'] for p in selected]
            if len(gains) > 1:
                trend = ('有升有降' if min(gains) < 0 < max(gains) else
                         '均有提高' if min(gains) > 0 else '均有下降' if max(gains) < 0 else '包含持平的结果')
                paragraph(f"{AXES[axis]}的 {len(gains)} 组对比中，效果分{trend}，"
                          f"分差范围为 {fmt(min(gains), signed=True)} 到 {fmt(max(gains), signed=True)} 分。")
        for p in pairs:
            paragraph(analyze_pair(p, units))
            high = max(p['cases'], key=lambda c: abs(c['delta']))
            if high['delta']:
                paragraph(f"分差最大的题目之一是「{high['name']}」，从 {fmt(high['before'])} 分变为 {fmt(high['after'])} 分。", 'note')
        paragraph('对比仅描述本轮观测差异。账号、环境或多个组件同时变化时，不能将分差归因于单个因素。', 'note')

    def matrix(name, headers, rows):
        if not rows or len(headers) < 2:
            return
        section(name)
        if name == '模态对比' and len(headers) == 2:
            paragraph('本轮仅覆盖' + str(headers[1]) + '。')
            return
        cols = []
        for j in range(1, len(headers)):
            values = [(row[j], row[0]) for row in rows if number(row[j])]
            if values:
                cols.append((max(values)[0]-min(values)[0], j, max(values), min(values)))
        if cols:
            gap, j, high, low = max(cols, key=lambda v: v[0])
            paragraph((f"各单元在{headers[j]}上的分差最大，为 {fmt(gap)} 分。{high[1]} 得 {fmt(high[0])} 分，"
                       f"{low[1]} 得 {fmt(low[0])} 分。") if gap else f"{headers[j]}的有效得分为 {fmt(high[0])} 分。")
        for pos in range(1, len(headers), 7):
            h = [headers[0]] + headers[pos:pos+7]
            table(h, [[row[0], *[fmt(x) for x in row[pos:pos+7]]] for row in rows], scores=range(1, len(h)))

    for key, name in DIMS.items():
        tab = tables.get(key)
        if not tab or not tab.get('rows'):
            continue
        first = 2 if '平均分' in str(tab['headers'][1]) else 1
        headers = [re.sub(r'^\d+_', '', h).replace('平均分(', '（').replace('例)', ' 题）')
                   for h in tab['headers'][first:]]
        matrix(name, ['评测单元', *headers],
               [[labels.get(row[0], display(row[0])), *row[first:]] for row in tab['rows']])
        if key in ('Agent能力对比', 'Agent五维能力对比'):
            coverage = {(name, col):f'{valid}/{total}' for name, group, col, valid, total
                        in data.get('presentation', {}).get('dimension_coverage', []) if group == key}
            counts = []
            for u in ranked:
                if all((u['original'], h) in coverage for h in headers):
                    counts.append([u['name'], *[coverage[u['original'], h] for h in headers]])
            if counts and len(counts) == len(units):
                paragraph('能力覆盖按有效题数与涉及题数列示。一道题可以涉及多项能力。', 'note')
                table(['评测单元', *headers], counts)
    if web_source:
        rows = data.get('difficulty_rows', [])
        levels = data.get('difficulty_values', [])
        matrix('难度等级', ['评测单元', *levels], [[units[row['unit']]['name'],
               *[row['difficulties'][level]['score'] for level in levels]] for row in rows])
    if web_source or data.get('scene') == 'web':
        items = data.get('web_summary', {}).get('units', {})
        records = [(u.get('unit_id') or u.get('unit'), items.get(u.get('unit_id'), u)) for u in data['units']]
        keys = list(dict.fromkeys(key for _, u in records for key in u.get('primary_dimensions', {})))
        def value(v):
            return v.get('mean') if isinstance(v, dict) else v
        matrix('站点一级维度', ['评测单元', *[data.get('labels', {}).get('primary', {}).get(k, k) for k in keys]],
               [[units[i]['name'], *[value(u.get('primary_dimensions', {}).get(k)) for k in keys]] for i,u in records])
        if any(number(unit.get('aesthetic_score')) for _,unit in records):
            section('站点美观度')
            paragraph('仅展示已评分的美观度样本，缺测保留为空。')
            table(['评测单元', '美观度'], [[units[i]['name'], fmt(unit.get('aesthetic_score'))]
                  for i,unit in records], scores=[1])

    section('效率与资源')
    paragraph('用量和耗时只统计完整的逐题记录。耗时取原生任务时长，未上报的重连尝试不计入 Token。“—”表示没有可核对的记录。')
    efficiency, duration, token_values, times = [], [], [], []
    for u in ranked:
        cases = list(u['cases'].values())
        tokens = [c['tokens'] for c in cases if c['tokens'] is not None]
        seconds = sorted(c['seconds'] for c in cases if c['seconds'] is not None)
        if len(tokens) == len(cases):
            token_values.append((average(tokens), u['name']))
        if len(seconds) == len(cases):
            times.append((average(seconds), u['name']))
        seen = [c['reconnects'] for c in cases if c['reconnects'] is not None]
        requests = [c['requests'] for c in cases if c['requests'] is not None]
        efficiency.append([u['name'],fmt(average(tokens),0),fmt(median(tokens) if tokens else None,1),
                           f'{len(tokens)}/{len(cases)}',fmt(average(requests)), f'{len(requests)}/{len(cases)}'])
        p90 = None
        if seconds:
            z = (len(seconds) - 1) * .9
            k = int(z)
            p90 = seconds[k] + (seconds[min(k+1,len(seconds)-1)]-seconds[k])*(z-k)
        duration.append([u['name'],fmt(average(seconds)),fmt(median(seconds) if seconds else None),fmt(p90),
                         f'{len(seconds)}/{len(cases)}',f'{sum(n > 0 for n in seen)}/{len(seen)}' if seen else '—'])
    paragraph('Token 对比', 'subheading')
    if token_values:
        value, label = min(token_values)
        paragraph(f'在 {len(token_values)} 个用量记录完整的单元中，{label} 每题平均使用 {fmt(value,0)} 个 Token，用量最低。')
    table(['评测单元','平均 Token','中位 Token','用量覆盖','平均模型响应数','响应数覆盖'], efficiency)
    paragraph('任务耗时对比', 'subheading')
    if times:
        value, label = min(times)
        paragraph(f'在 {len(times)} 个计时完整的单元中，{label} 平均每题耗时 {fmt(value)} 秒，用时最短。')
    table(['评测单元','平均秒数','P50（秒）','P90（秒）','计时覆盖','重连题数 / 可核验'], duration)
    tools = tables.get('工具调用对比', {}).get('rows', [])
    if tools:
        section('工具调用')
        totals = [(r[2],labels.get(r[0],display(r[0]))) for r in tools if r[1] == '全部工具' and number(r[2])]
        if len(totals) > 1:
            high, low = max(totals), min(totals)
            paragraph(f'{high[1]} 记录了 {fmt(high[0],0)} 次工具调用，{low[1]} 记录了 {fmt(low[0],0)} 次。')
        paragraph('按原始工具名称统计调用次数。调用次数无法说明工具成功率。')
        for unit in ranked:
            rows = [r[1:] for r in tools if r[0] == unit['original']]
            if rows:
                paragraph(unit['name'], 'subheading')
                table(tables['工具调用对比']['headers'][1:], rows)
    section('附录 · 评测明细与来源')
    for k, label in [('details_url', '在线评测明细表'), ('archive_url', '原始数据归档')]:
        if links[k]:
            blocks.append({'type':'link', 'text':label, 'url':links[k]})
    table(['单元名称', '来源标识'], [[u['name'], key] for key,u in units.items()])
    return {'schema':SCHEMA, 'source_sha256':source_sha, 'brief_sha256':digest(options), 'title':title, 'blocks':blocks,
            'reference_url':links['reference_url'], 'comparisons':pairs}
