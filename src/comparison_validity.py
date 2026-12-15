"""Describe recorded comparison conditions without certifying judge accuracy."""
from collections import defaultdict
import copy
import hashlib
import json

SCHEMA = 'wildclawbench.comparison-conditions/v1'
RUNTIME_FIELDS = ('harness','model','reasoning_effort','transport','cli_version','image_id',
                  'score_skill_version','score_skill_inventory_sha256','reader_revision',
                  'concurrency','timeout_seconds','rule_image_id','endpoint_sha256','judge_session_mode')


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def session_label(profile):
    return {'per_case': '按用例组织会话', 'per_request': '按裁判请求组织会话'}.get(profile.get('judge_session_mode'), '未记录')


def runtime_identity(profile):
    """Only public frozen fields; never export endpoints or credentials."""
    value={key:profile.get(key) for key in RUNTIME_FIELDS}
    template=profile.get('judge_instructions',profile.get('judge_template'))
    if template is not None:
        value['judge_template_sha256']=digest(template)
    if profile.get('base_url'):
        value['endpoint_sha256']=hashlib.sha256(profile['base_url'].encode()).hexdigest()
    required=['harness','model','transport']
    if value['transport']=='docker-cli':required+=['cli_version','image_id']
    # A missing Skill/reader identity is explicitly unknown, not equality.
    required+=['reader_revision']
    return {'fingerprint':digest(value),'fields':value,
            'missing_fields':[key for key in required if value.get(key) in (None,'')]}


def assess(units):
    warnings=[]; result=[]; all_profiles=set(); platforms=set()
    for unit in units:
        rows=unit['rows'];runtimes={};versions=set();declared=set();adaptations=set()
        version_rounds=defaultdict(int)
        observed=bound=0;candidate_ids=set();by_task=defaultdict(set);efforts=set();unknown_efforts=0
        for row in rows:
            conditions=row.get('conditions') or {}
            effort=conditions.get('tested_reasoning_effort_requested',row.get('model',{}).get('reasoning_effort'))
            if isinstance(effort,str) and effort.strip():efforts.add(effort.casefold())
            else:unknown_efforts+=1
            runtime=conditions.get('scoring_runtime') or runtime_identity(unit.get('scorer') or {})
            runtimes[runtime['fingerprint']]=runtime
            all_profiles.add(runtime['fingerprint'])
            observed+=conditions.get('client_version_status')=='observed'
            if conditions.get('client_version'):versions.add(conditions['client_version'])
            version_rounds[conditions.get('client_version') or '未记录'] += 1
            if conditions.get('collector_client_version'):versions.add(conditions['collector_client_version'])
            if conditions.get('declared_client_version'):declared.add(conditions['declared_client_version'])
            adaptation=conditions.get('prompt_adaptation') or {}
            adaptations.add(adaptation.get('profile') or '未记录')
            bound+=conditions.get('actual_prompt_bound') is True
            execution=(row['task_id'],row.get('execution_attempt_id'))
            candidate_ids.add(execution);by_task[row['task_id']].add(execution)
        if not versions and unit.get('harness',{}).get('version'):
            versions.add(unit['harness']['version'])
        platform=unit.get('harness',{}).get('platform') or '未记录';platforms.add(platform)
        conflict=(len(versions)>1 or bool(versions and declared and versions!=declared)
                  or any((r.get('conditions') or {}).get('client_version_conflict') for r in rows))
        version_status='conflicting_records' if conflict else 'observed' if observed==len(rows) and rows else 'recorded' if versions else 'unavailable'
        item={'unit_id':unit['id'],'platform':platform,'client_versions':sorted(versions),'client_version_rounds':dict(sorted(version_rounds.items())),
              'declared_client_versions':sorted(declared),'client_version_status':version_status,
              'observed_version_rounds':observed,'prompt_profiles':sorted(adaptations),
              'configured_reasoning_efforts':sorted(efforts),'unknown_reasoning_effort_rounds':unknown_efforts,
              'actual_prompt_bound_rounds':bound,'task_runs':len(rows),'unique_executions':len(candidate_ids),
              'repeated_execution_tasks':sum(len(values)>1 for values in by_task.values()),
              'runtime_configurations':list(runtimes.values()),
              'valid_zero_rounds':sum(r['score_status']=='valid' and r['total_score']==0 for r in rows),
              'execution_error_rounds':sum(r['execution_status']!='completed' for r in rows),
              'evaluation_error_rounds':sum(r['score_status']=='evaluation_error' for r in rows),
              'unscored_rounds':sum(r['score_status']=='unscored' for r in rows)}
        result.append(item)
        if conflict:warnings.append({'code':'CLIENT_VERSION_CONFLICT','unit_id':unit['id'],'message':'客户端版本记录冲突；不据此认定同版本对比。'})
        elif version_status!='observed':warnings.append({'code':'CLIENT_VERSION_NOT_OBSERVED','unit_id':unit['id'],'message':'客户端版本未具备完整实测证据；声明值和未知值分别保留。'})
        if bound<len(rows):warnings.append({'code':'PROMPT_BINDING_PARTIAL','unit_id':unit['id'],'message':'部分实际发送Prompt未具备可核验的冻结绑定，不补写历史证据。'})
        if any((r.get('conditions') or {}).get('scoring_input_status')=='legacy_metadata_only' for r in rows):
            warnings.append({'code':'LEGACY_INPUT_METADATA_ONLY','unit_id':unit['id'],'message':'部分历史输入仅有题面清单，不能据此认证完整候选及轨迹载荷。'})
        if any((r.get('conditions') or {}).get('normalized_transcript_status') in {'legacy_directory','invalid'} for r in rows):
            warnings.append({'code':'SCORING_TRANSCRIPT_FORMAT_INVALID','unit_id':unit['id'],
                             'message':'部分历史评分的标准轨迹格式不正确，可能未传入已有执行证据；原分保留，不将其认证为完整证据下的能力成绩。'})
        if any(p['missing_fields'] for p in runtimes.values()):warnings.append({'code':'SCORING_RUNTIME_PARTIAL','unit_id':unit['id'],'message':'部分评分运行时身份未记录，不能仅凭裁判名称认定配置一致。'})
        if unknown_efforts:warnings.append({'code':'TESTED_REASONING_EFFORT_PARTIAL','unit_id':unit['id'],
                                          'message':'部分被测模型推理档未记录，不能把裁判的推理档当作被测模型的配置。'})
        if len(runtimes)>1:warnings.append({'code':'MIXED_SCORING_RUNTIME','unit_id':unit['id'],'message':'本单元含多个冻结评分配置；逐题实际版本保留。'})
    if len(platforms)>1:warnings.append({'code':'CROSS_PLATFORM','message':'比较对象运行平台不同，结论对应各产品及其运行环境组合。'})
    if len(all_profiles)>1:warnings.append({'code':'CROSS_SCORING_RUNTIME','message':'评分运行时或协议存在差异；平均分可作观察对照，不能据此识别纯Harness因果效应。'})
    _,conflicts=execution_resource_rows([r for unit in units for r in unit['rows']])
    if conflicts:warnings.append({'code':'REUSED_EXECUTION_RESOURCE_CONFLICT',
                                 'message':'复用的同一执行存在资源记录差异；全局汇总不重复计数，冲突指标保持未知。'})
    if any(u['repeated_execution_tasks']<len({r['task_id'] for r in source['rows']}) for u,source in zip(result,units)):
        warnings.append({'code':'SINGLE_EXECUTION_COVERAGE','message':'部分题目仅有一次独立执行，尚不能估计重跑方差；多个评分组不算多次执行。'})
    return {'schema':SCHEMA,'status':'qualified_observation','units':result,'warnings':warnings,
            'ranking_semantics':'名次是当前冻结题目和执行的观察顺序，不构成裁判准确率或稳定能力等级证明。'}


def execution_resource_rows(rows):
    groups=defaultdict(list)
    for r in rows:
        key=(r.get('lineage',{}).get('source_kind'),r.get('execution_attempt_id') or r.get('run_id'),r['task_id'])
        groups[key].append(r)
    unique=[];conflicts=[]
    for key,values in groups.items():
        item=copy.deepcopy(values[0]);metrics=set().union(*(set(r.get('resource',{})) for r in values))
        for field in metrics:
            observations=[r.get('resource',{}).get(field) for r in values]
            if any(value!=observations[0] for value in observations[1:]):
                item.setdefault('resource',{})[field]={'value':None,'known_subtotal':None,'complete':False,
                    'status':'unavailable','coverage':{'known':0,'total':1,'unit':'task_run'},
                    'basis':'同一原执行的复用来源记录冲突，不选高值、不推测或补零'}
                conflicts.append({'execution_attempt_id':key[1],'task_id':key[2],'field':field})
        unique.append(item)
    return unique,conflicts


def condition_rows(assessment, labels):
    rows=[]
    states={'observed':'实测安装二进制及进程路径；不独立证明内存加载代码或服务端版本',
            'recorded':'记录值，未独立实测','unavailable':'未记录','conflicting_records':'记录冲突'}
    positions={key:index for index,key in enumerate(labels)}
    for unit in sorted(assessment['units'],key=lambda u:positions.get(u['unit_id'],len(positions))):
        label=labels.get(unit['unit_id'],unit['unit_id'])
        entries=[('运行平台',unit['platform'],'产品及运行环境组合'),
                 ('客户端版本',' / '.join(unit['client_versions']) or None,states[unit['client_version_status']]),
                 ('模板声明版本',' / '.join(unit['declared_client_versions']) or None,'声明值不替代实测值'),
                 ('环境说明方案',' / '.join(unit['prompt_profiles']),'业务题面与实际发送Prompt分开保留'),
                 ('被测推理档（请求）',' / '.join(unit['configured_reasoning_efforts']) or None,
                  f"{unit['unknown_reasoning_effort_rounds']}题次未记录；请求配置不证明服务端内部行为"),
                 ('实际Prompt绑定',f"{unit['actual_prompt_bound_rounds']}/{unit['task_runs']}",'缺失不补造'),
                 ('执行覆盖',f"{unit['unique_executions']}次独立执行 / {unit['task_runs']}题次",'不把重复评分当成重跑'),
                 ('失败与空分',f"有效零分{unit['valid_zero_rounds']}；执行异常{unit['execution_error_rounds']}；评分异常{unit['evaluation_error_rounds']}；未评分{unit['unscored_rounds']}",'有效零分保留；评分异常和未评分不补0')]
        if len(unit.get('client_version_rounds', {})) > 1:
            entries.append(('客户端版本覆盖', ' / '.join(f'{v}：{n} 轮' for v,n in unit['client_version_rounds'].items()), '按所选轮次统计'))
        for profile in unit['runtime_configurations']:
            f=profile['fields'];value=' / '.join(str(f[k]) for k in ('harness','model','reasoning_effort','cli_version','image_id','score_skill_version') if f.get(k))
            entries.append(('评分运行时',value or None,'摘要 '+profile['fingerprint'][:12]+('；未知：'+','.join(profile['missing_fields']) if profile['missing_fields'] else '')))
        rows.extend([label,*entry] for entry in entries)
    return rows


def rank_sensitivity(units):
    """Exact leave-one-task-out diagnostic, never a replacement official score."""
    by_unit={}
    for unit in units:
        tasks=defaultdict(list)
        for row in unit['rows']:
            if row['score_status']!='valid':return {'status':'unavailable','reason':'有效覆盖不齐，不补零或删题重归一化'}
            tasks[row['task_id']].append(row['total_score'])
        by_unit[unit['id']]={task:sum(values)/len(values) for task,values in tasks.items()}
    sets=[set(values) for values in by_unit.values()]
    if not sets or len(sets[0])<2 or any(s!=sets[0] for s in sets):return {'status':'unavailable','reason':'题目集合不一致或题数不足'}
    n=len(sets[0]);order=sorted(by_unit,key=lambda u:(-sum(by_unit[u].values())/n,u));pairs=[]
    for a,b in zip(order,order[1:]):
        total=sum(by_unit[a][t]-by_unit[b][t] for t in sets[0])
        flips=sorted(t for t in sets[0] if total-(by_unit[a][t]-by_unit[b][t])<0)
        pairs.append({'a':a,'b':b,'mean_gap_100':total/n*100,'single_task_reversal_count':len(flips),'example_task_ids':flips[:5]})
    return {'status':'diagnostic_only','adjacent_pairs':pairs,
            'semantics':'逐次对所有单元同时移除一题的敏感度诊断；原分母与成绩不变，不是重跑置信区间或新的正式排名。'}
