"""Scenario-specific leadership tables shared by every report renderer."""
from copy import deepcopy
import html as html_module

SCHEMA = 'wildclawbench.leadership-presentation/v2'
GENERAL_CHAPTERS = {'总览':'一、总览', '分类对比':'二、分类维度', 'Agent能力对比':'三、Agent能力',
                    '难度对比':'四、难度等级', '模态对比':'五、模态对比', '效率对比':'六、效率与资源',
                    '工具调用对比':'七、工具调用'}


def blocks(view):
    """Include every primary, timing, coverage and additional Excel subtable."""
    def bits(value):
        return {key:deepcopy(item) for key,item in value.items() if key not in
                {'render_blocks','groups','coverage_table','timing_table','additional_views'}}
    output = ([{'title':group['title'], 'view':bits(group)} for group in view['groups']]
              if view.get('layout') == 'grouped_tools' else [{'title':view.get('title'), 'view':bits(view)}])
    if view.get('layout')!='grouped_tools' and output[0]['title']:
        output[0]['view']['notes']=[]  # Parent notes are printed once after its subtables.
    def children(value):
        for key in ('coverage_table','timing_table'):
            child=value.get(key)
            if child:
                yield {'title':child.get('title') or ('统计覆盖' if key=='coverage_table' else '任务耗时对比'),'view':bits(child)}
                yield from children(child)
        for child in value.get('additional_views',[]):
            yield {'title':child.get('title'),'view':bits(child)}
            yield from children(child)
    return [*output,*children(view)]


def general(data, core):
    # This is the published General renderer, including its independent 5/7
    # capability mappings, paired resource populations and partial-value marks.
    references=core.report_views.load_references()
    view_data={**data, 'resource_round_view':True,
        'display_overrides':{'unit_model_labels':{unit['unit_id']:{
            'label':unit['model'].get('actual_id') or str(unit['model'].get('display_name') or
                unit['model'].get('requested_id') or '未知模型')+'（配置值，未回读）',
            'reason':'比较对象取冻结请求/原生回读标识；回读状态独立保留'} for unit in data['units']}}}
    presentation=core.report_views.build_views(view_data,references)
    # Keep source scoring groups distinguishable even when model/client match.
    for name,view in presentation['tables'].items():
        view['render_blocks']=blocks(view)
    presentation.update(schema_version=SCHEMA,scenario='general',
        chapter_order=[name for name in GENERAL_CHAPTERS if name in presentation['tables']],
        chapter_titles=GENERAL_CHAPTERS)
    return presentation


def markdown(data):
    from .e2e.general_reports import cell_text
    presentation=data['presentation'];titles=presentation.get('chapter_titles',{})
    names=list(dict.fromkeys([*presentation.get('chapter_order',[]),*presentation['sheet_order']]))
    lines=['# '+data['title']+' · 领导版报告','',
        f"评测集：{data['dataset']['id']}；比较单元：{data['scope']['unit_count']}；冻结用例：{data['scope']['unique_task_count']}。",'']
    for name in names:
        view=presentation['tables'][name];lines.extend(['## '+titles.get(name,'附录 · '+name),''])
        for block in view.get('render_blocks') or blocks(view):
            matrix=block['view']
            if block.get('title'):lines.extend(['### '+block['title'],''])
            headers=list(matrix['headers'])
            for group in matrix.get('header_groups',[]):
                for col in range(group['start'],group['end']+1):headers[col]=group['title']+' / '+headers[col]
            def escape(value):return html_module.escape(str(value),quote=False).replace('|','\\|').replace('\n','<br>')
            lines.extend(['| '+' | '.join(map(escape,headers))+' |','|'+'|'.join('---' for _ in headers)+'|'])
            for row_index,row in enumerate(matrix['rows']):
                cells=[]
                for col,value in enumerate(row):
                    text=cell_text(value,matrix.get('formats',{}).get(str(col)))
                    if matrix.get('cell_annotations',{}).get(f'{row_index}:{col}',{}).get('status')=='partial' and value is not None:text+='*'
                    cells.append(escape(text))
                lines.append('| '+' | '.join(cells)+' |')
            lines.append('')
            if block.get('title'):lines.extend(matrix.get('notes',[]));lines.append('')
        lines.extend(view.get('notes',[]));lines.append('')
    return '\n'.join(lines)


def html(data):
    from .e2e.general_reports import cell_text, score_column, score_value
    esc=lambda value:html_module.escape(str(value),quote=True)
    parts=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        '<title>'+esc(data['title'])+'</title><style>body{font:14px system-ui;color:#172033;margin:24px}section{margin:24px 0}.scroll{overflow:auto}table{border-collapse:collapse;min-width:900px}th,td{border:1px solid #d8dee8;padding:9px;min-width:130px;max-width:460px;white-space:pre-wrap;overflow-wrap:anywhere}th{background:#334155;color:white}td{vertical-align:top}.partial{background:#fffbe6}.note{color:#58677c}h1,h2,h3{color:#16324f}</style><h1>'+esc(data['title'])+'</h1>']
    p=data['presentation']
    for name in p['sheet_order']:
        view=p['tables'][name];parts.append('<section><h2>'+esc(name)+'</h2>')
        for block in view.get('render_blocks') or blocks(view):
            matrix=block['view'];groups=matrix.get('header_groups',[])
            if block.get('title'):parts.append('<h3>'+esc(block['title'])+'</h3>')
            parts.append('<div class="scroll"><table><thead><tr>')
            if groups:
                col=0
                while col<len(matrix['headers']):
                    group=next((g for g in groups if g['start']==col),None)
                    if group:parts.append('<th style="background:'+esc(group.get('color','#334155'))+'" colspan="'+str(group['end']-col+1)+'">'+esc(group['title'])+'</th>');col=group['end']+1
                    else:parts.append('<th rowspan="2">'+esc(matrix['headers'][col])+'</th>');col+=1
                parts.append('</tr><tr>')
                for col,header in enumerate(matrix['headers']):
                    group=next((g for g in groups if g['start']<=col<=g['end']),None)
                    if group:parts.append('<th style="background:'+esc(group.get('color','#334155'))+'">'+esc(header)+'</th>')
            else:parts.extend('<th>'+esc(header)+'</th>' for header in matrix['headers'])
            parts.append('</tr></thead><tbody>')
            for row_index,row in enumerate(matrix['rows']):
                parts.append('<tr>')
                for col,value in enumerate(row):
                    span=matrix.get('cell_spans',{}).get(f'{row_index}:{col}',{})
                    if span.get('row_span',1)==0 or span.get('col_span',1)==0:continue
                    partial=matrix.get('cell_annotations',{}).get(f'{row_index}:{col}',{}).get('status')=='partial'
                    attrs=(' class="partial" title="部分统计 / 已知小计"' if partial else '')
                    observed=score_value(matrix,row_index,col,value)
                    eligible=(col in matrix['score_columns'] if 'score_columns' in matrix else score_column(name,matrix['headers'][col],col)) or matrix.get('layout')=='case_compare' and 10<=col<10+len(matrix.get('unit_scores',[[]])[row_index])
                    if not partial and eligible and observed is not None:
                        color='#dcfce7' if observed>=90 else '#dbeafe' if observed>=70 else '#fef3c7' if observed>=50 else '#fee2e2'
                        attrs+=' style="background:'+color+'"'
                    attrs+=' rowspan="'+str(span.get('row_span',1))+'" colspan="'+str(span.get('col_span',1))+'"'
                    parts.append('<td'+attrs+'>'+esc(cell_text(value,matrix.get('formats',{}).get(str(col))))+'</td>')
                parts.append('</tr>')
            parts.append('</tbody></table></div>')
            if block.get('title'):parts.extend('<p class="note">'+esc(note)+'</p>' for note in matrix.get('notes',[]))
        parts.extend('<p class="note">'+esc(note)+'</p>' for note in view.get('notes',[]));parts.append('</section>')
    parts.append('</html>');return ''.join(parts)
