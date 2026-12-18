"""Web report projection over native task scores, without changing any score."""
from collections import defaultdict
from pathlib import Path
from functools import lru_cache
import hashlib
import math

from .e2e.common import load_script
from . import report_layouts, wildclawbench_web3d as web3d

DETAILED='web-e2e-detailed-v1'
ARTIFACTS='artifactsbench-web-v1'
WEB_3D=web3d.METRIC_PROFILE
PROFILES={DETAILED, ARTIFACTS, WEB_3D}


@lru_cache(maxsize=1)
def reader():
    return load_script(Path(__file__).resolve().parents[1]/'tools/report/skills/web-e2e/report-web-e2e/scripts/aggregate_web_e2e_results.py','unified_web_metric_reference')


def number(value):return type(value) in (int,float) and math.isfinite(value)


def source_workspace_sha(entries):
    """Original Web sha256_tree contract, distinct from General path-tree-v1."""
    checksum=hashlib.sha256();prefix='execution/workspace/'
    for entry in sorted(entries,key=lambda item:item['path']):
        if entry['kind']=='file' and entry['path'].startswith(prefix):
            checksum.update(entry['path'][len(prefix):].encode('utf-8'))
            checksum.update(b'\0');checksum.update(bytes.fromhex(entry['sha256']))
    return checksum.hexdigest()


def mean(values):
    values=[value for value in values if number(value)]
    return sum(values)/len(values) if values else None


def measurement(receipt,kind):
    if receipt.get('schema_version')=='wildclawbench.web-e2e-task-score/v1':
        profile=receipt.get('metric_profile')
        if profile not in PROFILES:raise ValueError('REPORT_WEB_PROFILE_UNSUPPORTED')
        if receipt.get('evaluation',{}).get('status')!='completed':raise ValueError('REPORT_WEB_SCORE_INVALID')
        metric=receipt.get('metrics',{});total=metric.get('total_score')
        if not number(total) or not 0<=total<=100:raise ValueError('REPORT_WEB_SCORE_INVALID')
        for field in ('primary_dimensions','secondary_dimensions'):
            if not isinstance(metric.get(field,{}),dict) or any(value is not None and (not number(value) or not 0<=value<=100) for value in metric.get(field,{}).values()):
                raise ValueError('REPORT_WEB_SCORE_INVALID')
        aesthetic=metric.get('aesthetic') or {}
        if not isinstance(aesthetic,dict):raise ValueError('REPORT_WEB_SCORE_INVALID')
        if aesthetic:
            status=aesthetic.get('status')
            graded = reader().uses_grade_rubric([aesthetic])
            if graded and profile != DETAILED:raise ValueError('REPORT_WEB_SCORE_INVALID')
            if status not in {'completed','evaluation_error','not_applicable','scored','not_scored'}:raise ValueError('REPORT_WEB_SCORE_INVALID')
            if status in {'completed','scored'}:
                if profile!=DETAILED or not number(aesthetic.get('score')) or not 0<=aesthetic['score']<=100:
                    raise ValueError('REPORT_WEB_SCORE_INVALID')
                for field in ('primary_dimensions','secondary_dimension_scores'):
                    values=aesthetic.get(field,{})
                    if not isinstance(values,dict) or any(value is not None and (not number(value) or not 0<=value<=100) for value in values.values()):
                        raise ValueError('REPORT_WEB_SCORE_INVALID')
                statuses=aesthetic.get('secondary_dimensions',{})
                if not isinstance(statuses,dict) or any(not isinstance(value,str) or value not in {'MET','PARTIAL','UNMET','NA'} for value in statuses.values()):
                    raise ValueError('REPORT_WEB_SCORE_INVALID')
                for key,value in statuses.items():
                    if key in aesthetic.get('secondary_dimension_scores',{}) and aesthetic['secondary_dimension_scores'][key]!={'MET':100,'PARTIAL':50,'UNMET':0,'NA':None}[value]:
                        raise ValueError('REPORT_WEB_SCORE_INVALID')
            elif aesthetic.get('score') is not None:raise ValueError('REPORT_WEB_SCORE_INVALID')
        if profile==ARTIFACTS and (metric.get('primary_dimensions') or metric.get('secondary_dimensions')):
            raise ValueError('REPORT_WEB_SCORE_INVALID')
        cap = metric.get('core_zero_cap')
        if profile == WEB_3D and (
            not isinstance(cap, dict) or not number(cap.get('weighted_score')) or not 0 <= cap['weighted_score'] <= 100
            or cap.get('max_score') != 59 or not isinstance(cap.get('zero_keys'), list)
            or any(not isinstance(key, str) for key in cap['zero_keys'])
            or total != (min(cap['weighted_score'], 59) if cap['zero_keys'] else cap['weighted_score'])
        ):
            raise ValueError('REPORT_WEB_3D_CORE_CAP_INVALID')
        return {'profile':profile,'score':total/100,'raw_score':total,
            'primary':metric.get('primary_dimensions',{}),'secondary':metric.get('secondary_dimensions',{}),
            'aesthetic':aesthetic,'criteria':receipt.get('evaluation',{}).get('criteria',[]),
            **({'core_zero_cap':cap} if profile == WEB_3D else {})}
    scores=receipt.get('scores',receipt) if kind=='cli' else {}
    dimensions=scores.get('_dimensions',{})
    if dimensions.get('metric_profile')!='web-site-gen':raise ValueError('REPORT_WEB_PROFILE_MISSING')
    def values(group):
        return {key:(item.get('score') if isinstance(item,dict) else item)*100
            for key,item in dimensions.get(group,{}).items()
            if number(item.get('score') if isinstance(item,dict) else item)}
    return {'profile':DETAILED,'score':scores['overall_score'],'raw_score':scores['overall_score'],
        'primary':values('primary'),'secondary':values('secondary'),'aesthetic':{},'criteria':[],
        'evidence_mode':dimensions.get('evidence_mode')}


def overview_3d(units, table, model_names):
    headers=[label for label,_ in web3d.OVERVIEW_COLUMNS]
    rows=[];annotations={}
    resource_fields={'total_tokens':'total_tokens','total_requests':'request_count',
                     'tool_call_count':'call_count','total_agent_duration_seconds':'agent_duration_seconds'}
    columns={key:index for index,(_,key) in enumerate(web3d.OVERVIEW_COLUMNS)}
    for index,item in enumerate(units):
        unit=item['unit']; cases=item['cases']; count=len(cases); score=unit['score']
        completed=sum(row['execution_status']=='completed' for row in cases)
        valid=score['valid_score_count']
        values={'model':model_names[unit['unit_id']],
                'harness':unit['harness']['id'],'reasoning_effort':unit['model'].get('reasoning_effort'),
                'total_average_score':score['mean_score']*100 if score['mean_score'] is not None else None,
                'case_count':count,'completed_count':completed,
                'execution_error_count':sum(row['execution_status'] in {'failed','candidate_error','execution_error','timeout'} for row in cases),
                'evaluation_error_count':score['evaluation_error_count'],'completion_rate':completed/count*100 if count else None,
                'strict_full_score_rate':sum(row['score_status']=='valid' and row['total_score']==1 for row in cases)/count*100 if count else None,
                'valid_score_count':valid,'unscored_count':score['unscored_count']}
        if valid<count:
            for key in ('total_average_score','strict_full_score_rate'):
                annotations[f'{index}:{columns[key]}']={'status':'partial','coverage':{'known':valid,'total':count}}
        for key,field in resource_fields.items():
            resource=unit['resources'][field]
            values[key]=resource['total']
            if resource['total'] is None and resource['known_subtotal'] is not None:
                values[key]=resource['known_subtotal']
                annotations[f'{index}:{columns[key]}']={'status':'partial','coverage':resource['coverage']}
        rows.append([values[key] for _,key in web3d.OVERVIEW_COLUMNS])
    view=table(headers,rows,{str(columns[key]):'0.00' for key in ('total_average_score','completion_rate','strict_full_score_rate','total_agent_duration_seconds')},
        ['总平均分按每题有效轮次均分等权汇总；满分率与完成率以冻结用例数为分母。执行错误包含执行超时。',
         '总任务耗时使用被测 Harness 原生轨迹中的主任务耗时。黄色或 * 表示已知小计。'])
    return {**view,'cell_annotations':annotations,'score_columns':[columns['total_average_score'],columns['strict_full_score_rate']]}


def build(data):
    core=reader();profiles={row.get('web_metrics',{}).get('profile') for row in data['rounds'] if row.get('web_metrics',{}).get('profile')}
    if len(profiles)!=1 or not profiles.issubset(PROFILES):raise ValueError('REPORT_WEB_PROFILE_UNSUPPORTED')
    profile=next(iter(profiles));detailed=profile==DETAILED
    three_d=profile==WEB_3D
    graded = detailed and core.uses_grade_rubric(
        row.get('web_metrics', {}).get('aesthetic') for row in data['rounds'] if row['score_status']=='valid')
    aesthetic_labels = core.GRADE_LABELS if graded else core.AESTHETIC_PRIMARY_LABELS
    checklist_labels = {} if graded else core.AESTHETIC_SECONDARY_LABELS
    table=lambda headers,rows,formats=None,notes=None:{'headers':headers,'rows':rows,'formats':formats or {},'notes':notes or []}
    from .e2e.general_reports import report_module
    canonical,_=report_module();reference=report_layouts.general(data,canonical)
    primary_labels,all_secondary,secondary_parents = (web3d.PRIMARY_LABELS,web3d.SECONDARY_LABELS,web3d.SECONDARY_PRIMARY) if three_d else (
        core.PRIMARY_LABELS,core.SECONDARY_LABELS,core.SECONDARY_PRIMARY)
    labels=reference['unit_labels']
    model_references = canonical.report_views.load_references()
    model_names = {unit['unit_id']: canonical.report_views.configured_model_name(unit['model'], model_references)
                   for unit in data['units']}
    units=[]
    for unit in data['units']:
        cases=[row for row in data['tasks'] if row['unit_id']==unit['unit_id']]
        observations=[row for row in data['rounds'] if row['unit_id']==unit['unit_id']]
        by_task=defaultdict(list)
        for row in observations:by_task[row['task_id']].append(row)
        def metrics(group,key=None,difficulty=None,by_task=by_task):
            values=[]
            for rows in by_task.values():
                if difficulty is not None and (rows[0].get('difficulty') or 'unknown')!=difficulty:continue
                scores=[]
                for row in rows:
                    if row['score_status']!='valid':continue
                    record=row.get('web_metrics',{})
                    if group=='aesthetic':
                        aesthetic=record.get('aesthetic',{})
                        value=aesthetic.get('score') if aesthetic.get('status') in ('completed','scored') else None
                    elif group=='aesthetic_primary':
                        aesthetic=record.get('aesthetic',{});value=aesthetic.get('primary_dimensions',{}).get(key) if aesthetic.get('status') in ('completed','scored') else None
                    elif group=='aesthetic_secondary':
                        aesthetic=record.get('aesthetic',{});item=aesthetic.get('secondary_dimensions',{}).get(key)
                        value=item.get('average_score') if isinstance(item,dict) else {'MET':100,'PARTIAL':50,'UNMET':0}.get(item)
                        if aesthetic.get('status')!='completed':value=None
                    else:value=record.get(group,{}).get(key)
                    if number(value):scores.append(value)
                values.append(mean(scores))
            return mean(values)
        units.append({'unit':unit,'cases':cases,'rounds':observations,'label':labels[unit['unit_id']],
            'primary':{key:metrics('primary',key) for key in primary_labels},
            'aesthetic':metrics('aesthetic'),'aesthetic_primary':{key:metrics('aesthetic_primary',key) for key in aesthetic_labels},
            'aesthetic_secondary':{key:metrics('aesthetic_secondary',key) for key in checklist_labels},'metric':metrics})
    declared={criterion.get('secondary') for row in data['rounds'] for criterion in row.get('web_metrics',{}).get('criteria',[])}
    secondary=list(dict.fromkeys([key for key in all_secondary if key in declared or any(key in r.get('web_metrics',{}).get('secondary',{}) for r in data['rounds'])]+
        sorted({key for r in data['rounds'] for key in r.get('web_metrics',{}).get('secondary',{}) if key not in all_secondary})))
    if three_d:
        secondary=list(all_secondary)
    secondary_labels={key:all_secondary.get(key,key) for key in secondary}
    if three_d:
        first = overview_3d(units,table,model_names)
    else:
        summary_headers=['模型','Harness','推理强度','总平均分','得分率','满分率']+(['美观度总分'] if detailed else [])+[
            '用例数','正常完成数','执行错误数','超时数','评测异常数','完成率','总请求数','工具调用数','总tokens','总成本(USD)','任务耗时(s)','流程耗时(s)']
        summary=[]
        for item in units:
            unit=item['unit'];cases=item['cases'];n=len(cases)
            value=lambda field:unit['resources'][field]['total']
            completed=sum(row['execution_status']=='completed' for row in cases)
            score=unit['score']['mean_score'];costs=[row.get('execution_cost_usd') for row in item['rounds']]
            summary.append([model_names[unit['unit_id']],
                unit['harness']['id'],unit['model'].get('reasoning_effort'),score*100 if score is not None else None,score*100 if score is not None else None,
                sum(row['score_status']=='valid' and row['total_score']==1 for row in cases)/n*100 if n and unit['score']['valid_score_count'] else None,
                *([item['aesthetic']] if detailed else []),n,completed,
                sum(row['execution_status'] in {'failed','candidate_error','execution_error'} for row in cases),
                sum(row['execution_status']=='timeout' for row in cases),sum(row['score_status']=='evaluation_error' for row in cases),
                completed/n*100 if n else None,value('request_count'),value('call_count'),value('total_tokens'),
                sum(costs) if costs and all(number(cost) and cost>=0 for cost in costs) else None,value('agent_duration_seconds'),value('duration_seconds')])
        first=table(summary_headers,summary,{str(i):'0.00' for i in ([3,4,5,6,12,16,17,18] if detailed else [3,4,5,11,15,16,17])},
            ['沿用原有效评分，不将未评分或评测异常伪造为能力零分。',
             '美观度单独统计，不参与功能总分。' if detailed else 'ArtifactsBench 轻量 Profile 仅提供原总分与难度，不扩展维度成绩。'])
        first['score_columns']=[3,4,5]+([6] if detailed else [])
        first['cell_annotations']={}
        for index,item in enumerate(units):
            valid=item['unit']['score']['valid_score_count'];count=len(item['cases'])
            if valid<count:
                for col in [3,4,5]:first['cell_annotations'][f'{index}:{col}']={'status':'partial','coverage':{'known':valid,'total':count}}
            for field,col in [('request_count',13 if detailed else 12),('call_count',14 if detailed else 13),
                              ('total_tokens',15 if detailed else 14),('agent_duration_seconds',17 if detailed else 16),('duration_seconds',18 if detailed else 17)]:
                resource=item['unit']['resources'][field]
                if resource['total'] is None and resource['known_subtotal'] is not None:
                    first['rows'][index][col]=resource['known_subtotal']
                    first['cell_annotations'][f'{index}:{col}']={'status':'partial','coverage':resource['coverage']}
        first['notes'].append('部分有效评分的得分率仅覆盖有效用例；满分率以冻结用例数为分母，缺失评分时为已知下限。黄色及 * 表示部分统计，完整覆盖见覆盖表。')
    request_col = (next(i for i, (_, key) in enumerate(web3d.OVERVIEW_COLUMNS)
                                           if key == 'total_requests') if three_d else summary_headers.index('总请求数'))
    for index, entry in enumerate(units):
        inferred = entry['unit']['resources']['request_count'].get('inferred_rounds', 0)
        if inferred:
            first['cell_annotations'].setdefault(f'{index}:{request_col}', {})['inferred_rounds'] = inferred
    main_blocks=[{'title':'结果与效率指标','view':first}]
    colors={'content_structure':'#2F75B5','interaction_function':'#548235','visual_layout':'#8064A2',
        'intent':'#2F75B5','visual':'#8064A2','space':'#008C95','usability':'#548235',
        'render_integrity':'#2F75B5','layout_hierarchy':'#548235','color_typography':'#C55A11',
        'component_state':'#8064A2','responsive':'#008C95','tone_fit':'#A64D79'}
    def dimension(title,keys,names,value,parents=None,parent_names=None):
        view=table(['模型@Harness','总平均分' if title.startswith('站点') else '美观度总分',*[names[key] for key in keys]],
            [[item['label'],(item['unit']['score']['mean_score']*100 if item['unit']['score']['mean_score'] is not None else None) if title.startswith('站点') else item['aesthetic'],
              *[value(item,key) for key in keys]] for item in units],{str(i):'0.00' for i in range(1,len(keys)+2)})
        view['score_columns']=list(range(1,len(keys)+2))
        if parents:
            grouped=[]
            for col,key in enumerate(keys,2):
                parent=parents.get(key,'other')
                if grouped and grouped[-1]['key']==parent:grouped[-1]['end']=col
                else:grouped.append({'key':parent,'title':(parent_names or {}).get(parent,parent),'start':col,'end':col,'color':colors.get(parent,'#334155')})
            view['header_groups']=grouped
        main_blocks.append({'title':title,'view':view})
    if detailed or three_d:
        primary_headers = ({key:f"{label}（{web3d.DIMENSIONS[key]['points']}%）" for key,label in primary_labels.items()}
                           if three_d else primary_labels)
        dimension('站点评测一级维度汇总',list(primary_labels),primary_headers,lambda item,key:item['primary'][key])
        dimension('站点评测二级维度汇总',secondary,secondary_labels,lambda item,key:item['metric']('secondary',key),secondary_parents,primary_labels)
        if detailed:
            dimension('美观度六维汇总（web-aesthetic-v2）' if graded else '美观度一级维度汇总',
                      list(aesthetic_labels),aesthetic_labels,lambda item,key:item['aesthetic_primary'][key])
            if graded:
                def grade_counts(item):
                    samples=[r.get('web_metrics',{}).get('aesthetic',{}) for r in item['rounds'] if r['score_status']=='valid']
                    return [item['label'],sum(a.get('status')=='scored' for a in samples),
                            sum(a.get('status')=='not_scored' for a in samples),sum(bool(a.get('hard_issues')) for a in samples)]
                main_blocks.append({'title':'美观度取证与硬伤','view':table(
                    ['模型@Harness','已评轮次','未评分轮次','有硬伤轮次'],[grade_counts(item) for item in units],
                    notes=['仅计有效评分轮次。未评分不补零，硬伤不额外扣分。六维档位、硬伤和未评分原因见用例对比明细。'])})
            else:
                dimension('美观度二级维度汇总',list(core.AESTHETIC_SECONDARY_LABELS),core.AESTHETIC_SECONDARY_LABELS,lambda item,key:item['aesthetic_secondary'][key],core.AESTHETIC_SECONDARY_PRIMARY,core.AESTHETIC_PRIMARY_LABELS)
        if three_d:
            applicable_counts={}
            for item in units:
                applicable=defaultdict(set)
                for row in item['rounds']:
                    metrics=row.get('web_metrics',{})
                    for key in set(metrics.get('applicable_secondary',[])) | set(metrics.get('secondary',{})):
                        applicable[key].add(row['task_id'])
                applicable_counts[item['unit']['unit_id']]={key:len(applicable[key]) for key in secondary}
            counts=table(['模型@Harness',*[secondary_labels[key] for key in secondary]],
                [[item['label'],*[applicable_counts[item['unit']['unit_id']][key] for key in secondary]] for item in units],
                notes=['分母为适用该二级维度的冻结用例，维度缺失不计为零分。'])
            counts['header_groups']=[{**group,'start':group['start']-1,'end':group['end']-1}
                for group in main_blocks[-1]['view']['header_groups']]
            main_blocks.append({'title':'3D 二级维度适用用例数','view':counts})
        cross=[];spans={}
        for parent,label in primary_labels.items():
            keys=[key for key in secondary if secondary_parents.get(key)==parent]
            keys.sort(key=lambda key:(mean([item['metric']('secondary',key) for item in units]) is None,
                -(mean([item['metric']('secondary',key) for item in units]) or 0),key))
            start=len(cross)
            for key in keys:
                values=[item['metric']('secondary',key) for item in units]
                cross.append([label if len(cross)==start else '',secondary_labels[key],mean(values),*values])
            if keys:
                spans[f'{start}:0']={'row_span':len(keys)}
                for row in range(start+1,len(cross)):spans[f'{row}:0']={'row_span':0}
        matrix=table(['一级维度','二级维度','均分',*[item['label'] for item in units]],cross,
                     {str(i):'0.00' for i in range(2,len(units)+3)},
                     ['跨单元的指标均分只作维度参考，不用作任何单元的总分。'])
        matrix.update(cell_spans=spans,score_columns=list(range(2,len(units)+3)))
        main_blocks.append({'title':'功能二级维度交叉对比','view':matrix})
    cover=table(['模型@Harness','有效评分','冻结用例']+(['美观度样本'] if detailed else []),[
        [item['label'],item['unit']['score']['valid_score_count'],len(item['cases']),
         *([sum(any(r['score_status']=='valid' and r.get('web_metrics',{}).get('aesthetic',{}).get('status') in ('completed','scored')
                 for r in case.get('rounds',[case])) for case in item['cases'])] if detailed else [])] for item in units],
        notes=['无像素或美观度回执的来源保持未知，不根据功能总分推算美观度；逐指标缺失不补零。'] if detailed else ['缺失指标保持未知，不补零。'])
    main_blocks.append({'title':'有效评分与美观度覆盖' if detailed else '有效评分覆盖','view':cover})
    main={**first,'notes':[],'render_blocks':main_blocks}
    difficulties=sorted({row.get('difficulty') or 'unknown' for row in data['tasks']})
    difficulty=table(['模型@Harness','总平均分',*[f'{key}平均分({len({r["task_id"] for r in data["tasks"] if (r.get("difficulty") or "unknown")==key})}例)' for key in difficulties]],
        [[item['label'],item['unit']['score']['mean_score']*100 if item['unit']['score']['mean_score'] is not None else None,
          *[mean([row['total_score']*100 for row in item['cases'] if (row.get('difficulty') or 'unknown')==key and row['score_status']=='valid']) for key in difficulties]] for item in units],
        {str(i):'0.00' for i in range(1,len(difficulties)+2)})
    if detailed:
        difficulty_rows=[]
        for item in units:
            functional=[mean([row['total_score']*100 for row in item['cases'] if (row.get('difficulty') or 'unknown')==key and row['score_status']=='valid']) for key in difficulties]
            delta=[functional[1]-functional[0] if all(number(value) for value in functional) else None] if len(difficulties)==2 else []
            difficulty_rows.append([item['label'],*functional,*delta,*[item['metric']('aesthetic',difficulty=key) for key in difficulties]])
        comparison=table(['模型@Harness',*[f'功能 {key}' for key in difficulties],*([f'{difficulties[0]}→{difficulties[1]} 落差'] if len(difficulties)==2 else []),
            *[f'美观 {key}' for key in difficulties]],difficulty_rows,
            {str(i):'0.00' for i in range(1,1+2*len(difficulties)+(1 if len(difficulties)==2 else 0))},
            ['难度落差为后一难度均分减前一难度均分；功能与美观度分别统计，缺失不补零。'])
        comparison['score_columns']=[*range(1,1+len(difficulties)),*range(1+len(difficulties)+(1 if len(difficulties)==2 else 0),len(comparison['headers']))]
        difficulty['render_blocks']=[{'title':'难度等级总分对比','view':{**difficulty}},
                                    {'title':'功能与美观度难度对比','view':comparison}]
    # General's native-resource views implement the same paired token and timing
    # populations; keep their coverage tables and per-cell partial markers.
    original=reference['tables']['效率对比']
    def project(view,columns,headers):
        annotations={}
        for key,value in view.get('cell_annotations',{}).items():
            row,col=map(int,key.split(':'))
            if col in columns:annotations[f'{row}:{columns.index(col)}']=value
        return table(headers,[[row[col] for col in columns] for row in view['rows']],
            {str(i):view.get('formats',{}).get(str(col),'#,##0') for i,col in enumerate(columns)},view.get('notes',[]))|{'cell_annotations':annotations}
    token_headers=['模型@Harness','总 Token','平均 Token','输入 Token（含缓存）','普通输入 Token','缓存命中输入 Token','缓存写入输入 Token','输出 Token','缓存命中率']
    token=project(original,[original['headers'].index(header) for header in token_headers],token_headers)
    original_timing=original['timing_table']
    median=next(header for header in ('任务耗时P50(s)','任务耗时中位数/P50(s)','任务耗时中位数(s)') if header in original_timing['headers'])
    timing_keys=['模型@Harness','总任务耗时(s)','平均任务耗时(s)',median,'任务耗时P90(s)']
    timing=project(original_timing,[original_timing['headers'].index(header) for header in timing_keys],
        ['模型@Harness','任务耗时(s)','平均任务耗时(s)','任务耗时P50(s)','任务耗时P90(s)'])
    resources={unit['unit_id']:unit['resources'] for unit in data['units']}
    timing['notes']=['任务耗时来自原生主任务。均值和 P50/P90 仅使用计时完整的样本，样本数见资源数据覆盖。部分总量不参与排名。']
    coverage=table(['模型@Harness','指标','完整总量','已知小计','完整覆盖','部分记录数','推算轮次','来源状态','资源统计范围'],
        [[labels[unit['unit_id']],value['label'],value['total'],value['known_subtotal'],
          f"{value['coverage']['known']}/{value['coverage']['total']}",value['partial_case_count'],value.get('inferred_rounds',0),
          '; '.join(f'{key}:{count}' for key,count in value['status_counts'].items()),canonical.report_views.request_scope(unit)]
         for unit in data['units'] for value in unit['resources'].values()])
    efficiency={**token,'notes':[],'render_blocks':[{'title':'Token 对比（完整总量升序，部分和缺失另列）','view':token},
        {'title':'任务耗时对比（完整总量升序，部分和缺失另列）','view':timing},
        {'title':'资源数据覆盖','view':coverage}]}
    base_headers=['用例ID','用例名称','难度','模型','Harness','推理强度','模型@Harness','执行状态','评测状态','总分']
    resource_headers=['任务耗时(s)','流程耗时(s)','总tokens','请求数','成本(USD)','工具调用数','格式准确率','输入tokens','输出tokens','缓存读取Token','缓存写入Token','采集说明']
    primary=list(primary_labels) if detailed or three_d else []
    detail_headers=[*base_headers,*(['美观度总分'] if detailed else []),
        *(['加权原分','封顶核心项'] if three_d else []),*resource_headers,
        *[primary_labels[key] for key in primary],*[secondary_labels[key] for key in secondary],
        *([*aesthetic_labels.values(),'美观度硬伤','美观度未评分原因'] if graded else []),
        '用例轮次','执行版本','评分版本']
    detail_rows=[]
    for row in data['rounds']:
        field=lambda key:row['resource'][key]['value']
        aesthetic=row.get('web_metrics',{}).get('aesthetic',{})
        grade_cells = []
        if graded:
            detail=core.grade_detail(aesthetic if row['score_status']=='valid' else {})
            grade_cells=[*[detail['aesthetic_grades'].get(key) for key in aesthetic_labels],
                         detail['aesthetic_hard_issue_text'] or None, detail['aesthetic_reason']]
        cap=row.get('web_metrics',{}).get('core_zero_cap',{})
        detail_rows.append([row['task_id'],row['task_name'],row.get('difficulty'),model_names[row['unit_id']],
            row['harness']['id'],row['model'].get('reasoning_effort'),labels[row['unit_id']],row['execution_status'],row['score_status'],
            row['total_score']*100 if row['total_score'] is not None else None,
            *([aesthetic.get('score') if aesthetic.get('status') in ('completed','scored') else None] if detailed else []),
            *([cap.get('weighted_score'),', '.join(cap.get('zero_keys',[])) or None] if three_d else []),
            field('agent_duration_seconds'),field('duration_seconds'),field('total_tokens'),field('request_count'),row.get('execution_cost_usd'),
            field('call_count'),row.get('execution_format_accuracy'),field('input_tokens'),field('output_tokens'),
            field('cache_read_input_tokens'),field('cache_creation_input_tokens'),row.get('web_metrics',{}).get('evidence_mode') or row['resource_collection_status'],
            *[row.get('web_metrics',{}).get('primary',{}).get(key) for key in primary],
            *[row.get('web_metrics',{}).get('secondary',{}).get(key) for key in secondary],
            *grade_cells,row['run_index'],row.get('execution_version'),row.get('score_version')])
    details=table(detail_headers,detail_rows,{'10':'0.0'} if graded else {})
    tables={'站点评测指标':main,'效率对比':efficiency,'难度对比':difficulty,'用例对比明细':details}
    def checklist(item,key):
        counts={state.lower()+'_count':sum(row['score_status']=='valid' and row.get('web_metrics',{}).get('aesthetic',{}).get('status')=='completed' and
            row.get('web_metrics',{}).get('aesthetic',{}).get('secondary_dimensions',{}).get(key)==state for row in item['rounds']) for state in ('MET','PARTIAL','UNMET','NA')}
        applicable=counts['met_count']+counts['partial_count']+counts['unmet_count'];score_sum=counts['met_count']*100+counts['partial_count']*50
        return {**counts,'count_basis':'original-scoring-rounds','applicable_count':applicable,'score_sum':score_sum,
            'round_average_score':score_sum/applicable if applicable else None,'met_rate':counts['met_count']/applicable*100 if applicable else None,
            'average_score':item['aesthetic_secondary'][key],'aggregation':'case-valid-rounds/v1'}
    data['web_summary']={'metric_profile':profile,'units':{item['unit']['unit_id']:{
        'primary_dimensions':item['primary'],'secondary_dimensions':{key:item['metric']('secondary',key) for key in secondary},
        **({'applicable_secondary':applicable_counts[item['unit']['unit_id']]} if three_d else {}),
        'aesthetic_score':item['aesthetic'],'aesthetic_primary_dimensions':item['aesthetic_primary'],
        'aesthetic_secondary_dimensions':{key:checklist(item,key)
            for key in checklist_labels} if detailed else {}} for item in units}}
    if graded:
        data['web_summary'].update(aesthetic_rubric_id=core.AESTHETIC_V2, aesthetic_rubric_version='2.0.0')
    for view in tables.values():view.setdefault('render_blocks',report_layouts.blocks(view))
    return {'schema_version':report_layouts.SCHEMA,'scenario':'web','metric_profile':profile,
        'sheet_order':list(tables),'tables':tables,'unit_labels':labels,'unit_metadata':reference['unit_metadata'],
        'chapter_order':list(tables),'chapter_titles':{'站点评测指标':'一、站点评测指标','效率对比':'二、效率与资源','难度对比':'三、难度等级','用例对比明细':'附录、用例对比明细'}}
