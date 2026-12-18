"""Offline preview. No external assets or active content in the iframe."""
from html import escape

STYLE = """
*{box-sizing:border-box}body{margin:0;font:15px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;color:#17324a;background:#f4f7fb;font-variant-numeric:tabular-nums}
main{max-width:1140px;margin:auto;padding:24px 32px 44px;background:#fff}
h1{font-size:26px;line-height:1.4;margin:0 0 18px}h2{margin:26px 0 10px;border-top:1px solid #dce6ed;padding-top:16px;font-size:20px}h3{margin:14px 0 4px;font-size:15px}
p{margin:8px 0;overflow-wrap:anywhere}blockquote{margin:4px 0;background:#eff6fb;border-left:4px solid #27618b;padding:9px 14px}
small,.note{color:#506579;font-size:13px}.notice{background:#fff1ce;padding:8px 12px;color:#6d4612}
.grid{overflow:auto;margin:12px 0}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:8px 10px;text-align:center;min-width:82px;overflow-wrap:anywhere}
th{background:#244567;color:white}td{border-bottom:1px solid #e1e8f1}
tr:nth-child(2n)td{background:#f3f7fc}tr td.best{background:#d9f2e6;color:#116348;font-weight:650}
th:first-child,td:first-child{text-align:left;min-width:190px}a{color:#135c96}
.plot{min-width:190px}.bar{border-radius:4px;height:6px;background:#e1e9f0;margin:4px 0}.bar i{display:block;height:100%;border-radius:4px}
@media(max-width:600px){main{padding:14px}th:first-child,td:first-child{min-width:145px}}@media print{main{padding:0}tr{break-inside:avoid}.grid{overflow:visible}td,th,td:first-child,th:first-child{min-width:0;padding:4px;font-size:11px}*{print-color-adjust:exact}}
"""


def number_string(val):
    if val is None:
        return '—'
    if isinstance(val, float):
        return f'{val:,.2f}'
    return str(val)


def highlights(block):
    cells = set()
    for j in block['scores']:
        values = [(float(row[j]), i) for i,row in enumerate(block['rows']) if row[j] != '—']
        if len(values) > 1 and len({x for x,_ in values}) > 1:
            high = max(values)[0]
            cells.update((i,j) for v,i in values if v == high)
    return cells


def render(plan):
    def esc(v):
        return escape(number_string(v), quote=True)

    title = esc(plan['title'])
    out = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           f'<title>{title}</title><style>{STYLE}</style><main><h1>{title}</h1>']
    tags = {'heading':'h2','subheading':'h3','quote':'blockquote','note':'p','notice':'p','text':'p'}
    for b in plan['blocks']:
        k = b['type']
        if k in tags:
            out.append(f'<{tags[k]} class="{k}">{esc(b["text"])}</{tags[k]}>')
        elif k == 'link':
            out.append(f'<p><a href="{esc(b["url"])}" rel="noreferrer">{esc(b["text"])}</a></p>')
        else:
            chart = k == 'chart'
            marked = highlights(b)
            out.append('<div class="grid"><table><thead><tr>')
            for j, label in enumerate(b['headers']):
                out.append(f'<th>{esc(label)}</th>')
                if chart and j == 0:
                    out.append('<th class="plot">效果 / 体验（0–100）</th>')
            out.append('</tr></thead><tbody>')
            for i,row in enumerate(b['rows']):
                out.append('<tr>')
                for j,v in enumerate(row):
                    css = ' class="best"' if (i,j) in marked else ''
                    out.append(f'<td{css}>{esc(v)}</td>')
                    if chart and j == 0:
                        out.append('<td class="plot">')
                        for val, color in zip(row[1:3], ['#007866','#416eac']):
                            out.append('—' if val == '—' else f'<div class="bar"><i style="width:{float(val)}%;background:{color}"></i></div>')
                        out.append('</td>')
                out.append('</tr>')
            out.append('</tbody></table></div>')
            if chart:
                out.append('<p class="note">上方绿条表示任务效果，下方蓝条表示用户体验。浅绿底为该列最高分。</p>')
    return ''.join(out) + '</main></html>'
