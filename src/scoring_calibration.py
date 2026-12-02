"""Offline comparisons over frozen answers, with explicit evidence coverage."""
import math


def rows(value):
    if value.get('rounds') is not None:return value['rounds']
    result=[r for u in value.get('units',[]) for r in u.get('rows',[])]
    return result or [r for r in value.get('tasks',[]) if r.get('execution_attempt_id')]


def index(value):
    result={}
    for r in rows(value):
        key=r.get('execution_attempt_id'),r['task_id']
        if not key[0]:raise ValueError('CALIBRATION_EXECUTION_ID_MISSING')
        if key in result:raise ValueError('CALIBRATION_SCORE_SELECTION_AMBIGUOUS: one score version per execution required')
        result[key]=r
    if not result:raise ValueError('CALIBRATION_EMPTY_REPORT')
    return result


def paired(before,after):
    a,b=index(before),index(after);pairs=[];unverified=[]
    for key in sorted(a.keys()&b.keys()):
        left,right=a[key],b[key]
        ca,cb=[r.get('conditions',{}).get('candidate_sha256') for r in (left,right)]
        reason=None
        if not ca or not cb:reason='candidate_digest_missing'
        elif ca!=cb:reason='candidate_changed'
        elif any(r.get('score_status')!='valid' or type(r.get('total_score')) not in (int,float)
                 or not math.isfinite(r['total_score']) or not 0<=r['total_score']<=1 for r in (left,right)):
            reason='non_valid_score'
        if reason:
            unverified.append({'execution_attempt_id':key[0],'task_id':key[1],'reason':reason})
            continue
        pairs.append({'execution_attempt_id':key[0],'task_id':key[1],'candidate_sha256':ca,
                      'before_score':left['total_score'],'after_score':right['total_score'],
                      'delta_100':(right['total_score']-left['total_score'])*100,
                      'before_runtime':left.get('conditions',{}).get('scoring_runtime',{}).get('fingerprint'),
                      'after_runtime':right.get('conditions',{}).get('scoring_runtime',{}).get('fingerprint'),
                      'before_evidence_sha256':left.get('conditions',{}).get('evidence_sha256'),
                      'after_evidence_sha256':right.get('conditions',{}).get('evidence_sha256'),
                      'evidence_equal':(left['conditions']['evidence_sha256']==right['conditions']['evidence_sha256']
                          if left.get('conditions',{}).get('evidence_sha256') and right.get('conditions',{}).get('evidence_sha256') else None)})
    return {'schema':'wildclawbench.same-execution-scoring-audit/v1','baseline_task_runs':len(a),'candidate_task_runs':len(b),
            'same_execution_ids':len(a.keys()&b.keys()),'verified_pairs':len(pairs),'unverified':unverified,
            'different_execution_ids':len(a.keys()^b.keys()),
            'paired_mean_delta_100':sum(r['delta_100'] for r in pairs)/len(pairs) if pairs else None,
            'pairs':sorted(pairs,key=lambda r:(-abs(r['delta_100']),r['execution_attempt_id'],r['task_id'])),
            'semantics':'仅在同一执行且候选摘要相同、双方有效时配对；分差可能包含评分材料和运行时变化，不独立证明裁判模型偏差。原分不改，缺失不补0。'}


def golden_check(corpus,report):
    if corpus.get('schema')!='wildclawbench.scoring-golden-corpus/v1' or not corpus.get('cases'):
        raise ValueError('GOLDEN_CORPUS_INVALID')
    lookup={}
    for r in rows(report):
        key=r['task_id'],r.get('conditions',{}).get('candidate_sha256')
        lookup.setdefault(key,[]).append(r)
    checked=[];seen=set()
    for case in corpus['cases']:
        key=case['task_id'],case['candidate_sha256']
        if key in seen:raise ValueError('GOLDEN_CASE_DUPLICATE')
        seen.add(key)
        expected,tolerance=case['expected_score'],case.get('tolerance',0)
        if any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1 for x in (expected,tolerance)):
            raise ValueError('GOLDEN_SCORE_INVALID')
        scope=case.get('evidence_scope',corpus.get('evidence_scope','execution'))
        if scope not in {'execution','artifact_only'}:raise ValueError('GOLDEN_EVIDENCE_SCOPE_INVALID')
        if scope=='execution' and not case.get('evidence_sha256'):raise ValueError('GOLDEN_EXECUTION_EVIDENCE_REQUIRED')
        for r in lookup.get(key) or [None]:
            actual=r.get('total_score') if r and r.get('score_status')=='valid' else None
            evidence_ok=(scope=='artifact_only' or r is not None and
                         r.get('conditions',{}).get('evidence_sha256')==case['evidence_sha256'])
            passed=evidence_ok and type(actual) in (int,float) and math.isfinite(actual) and abs(actual-expected)<=tolerance+1e-12
            checked.append({'task_id':key[0],'candidate_sha256':key[1],
                            'execution_attempt_id':r.get('execution_attempt_id') if r else None,
                            'expected_score':expected,'actual_score':actual,'evidence_scope':scope,
                            'evidence_matches':evidence_ok,'tolerance':tolerance,'pass':passed})
    return {'schema':'wildclawbench.scoring-golden-check/v1','status':'PASS' if all(r['pass'] for r in checked) else 'FAIL',
            'cases':checked,'semantics':'金样本标签由提供者审核；本工具只校验已提供评分，不派发模型、不执行候选、不修改正式成绩。'}
