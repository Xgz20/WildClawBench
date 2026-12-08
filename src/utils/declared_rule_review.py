"""Isolated discovery, independent review, and original rule replay."""
from __future__ import annotations
import ast,hashlib,json,re
from contextlib import contextmanager
from pathlib import Path
import sys
from .scoring_deadline import mark_scoring_stage, scoring_deadline

PROFILE='warranty-recovery-reason-semantic-review/v1'
TASK='02_Office_task_010_warranty_recovery_allocation'
HR_PROFILE = 'hr-fields-and-sources-semantic-review/v1'
ESCROW_PROFILE = 'escrow-status-equivalence-review/v6'
CLI_REVIEW_BINDINGS = {
    '03_Data_Analysis_task_001_hr_worktime_reconciliation': (
        '13c5130e0292799e066d59c2076f3ed2a050650c61572fa3cec3266d97dca69a', HR_PROFILE),
    '03_Data_Analysis_task_010_contract_escrow_refund_reconciliation': (
        'a16b0e1b172dd17536f754d1f5c506a3220facfec584a0d6efc16ed85006c22d', ESCROW_PROFILE),
}

def profile_for(task_id,source,*,cli_evidence_pages=False):
    if cli_evidence_pages and task_id in CLI_REVIEW_BINDINGS:
        expected, profile = CLI_REVIEW_BINDINGS[task_id]
        if hashlib.sha256(source.encode()).hexdigest() == expected:
            return profile
    declarations=[n.value.value for n in ast.parse(source).body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=='RULE_REVIEW_PROFILE' for t in n.targets)
        and isinstance(n.value,ast.Constant)]
    if not declarations:return None
    if declarations!=[PROFILE] or task_id!=TASK:raise ValueError('DECLARED_RULE_REVIEW_PROFILE_INVALID')
    return PROFILE


@contextmanager
def _general_rule_modules():
    scripts = Path(__file__).resolve().parents[2] / 'tools/report/skills/general-e2e/score-general-e2e/scripts'
    sys.path.insert(0, str(scripts))
    try:
        yield
    finally:
        sys.path.remove(str(scripts))


def review_source(profile, original, source, prior):
    if profile == PROFILE:
        return source, prior
    with _general_rule_modules():
        if profile == HR_PROFILE:
            import rule_review

            _, receipt = rule_review.effective_source(original)
            effective = source + rule_review.WRAPPERS
            receipt['effective_source_sha256'] = hashlib.sha256(effective.encode()).hexdigest()
            if prior:
                receipt['prior_correction'] = prior
            return effective, receipt
        if profile == ESCROW_PROFILE:
            import escrow_frontier_review
            import escrow_state_review

            recipe = {'identity': {'task_id': escrow_state_review.TASK},
                      'runtime': {'rule_review_profile': profile},
                      'digests': {'contract_sha256': escrow_state_review.CONTRACT_SHA}}
            effective, receipt = escrow_frontier_review.effective_source(recipe, original, source, prior)
            receipt['reference_profile_contract_sha256'] = receipt.pop('contract_sha256')
            return effective, receipt
    raise ValueError('DECLARED_RULE_REVIEW_PROFILE_INVALID')


def review_batches(contexts, *, char_budget=36_000, max_contexts=30):
    groups = {}
    for key, context in contexts.items():
        group = ('status', context['group_id']) if 'group_id' in context else ('context', key)
        groups.setdefault(group, {})[key] = context
    current = {}
    chars = 0
    for group in groups.values():
        size = len(json.dumps(group, ensure_ascii=False))
        if current and (chars + size > char_budget or len(current) + len(group) > max_contexts):
            yield current
            current = {}
            chars = 0
        current.update(group)
        chars += size
    if current:
        yield current

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def validate_decisions(request,response):
    rows=response.get('decisions') if isinstance(response,dict) else None
    expected=set(request['contexts'])
    if isinstance(rows, dict):
        if set(rows) != expected or any(not isinstance(row, dict) or row.get('context_id', key) != key
                                        for key, row in rows.items()):
            raise ValueError('RULE_REVIEW_RESPONSE_SCOPE_MISMATCH')
        # The verified map key supplies an omitted context ID.
        rows = [{**row, 'context_id': key} for key, row in rows.items()]
    if (not isinstance(rows,list) or len(rows)!=len(expected)
        or any(not isinstance(row,dict) for row in rows)
        or {row.get('context_id') for row in rows}!=expected):
        raise ValueError('RULE_REVIEW_RESPONSE_SCOPE_MISMATCH')
    values={}
    for row in rows:
        if not isinstance(row.get('reason'),str) or not re.search('[\u4e00-\u9fff]',row['reason']):
            raise ValueError('RULE_REVIEW_REASON_REQUIRED')
        locations=row.get('evidence_locations')
        if not isinstance(locations,list) or not locations or any(not isinstance(x,str) or not x.strip() for x in locations):
            raise ValueError('RULE_REVIEW_EVIDENCE_LOCATIONS_REQUIRED')
        if row.get('status')=='unresolved' and row.get('passed') is None:
            raise ValueError('RULE_REVIEW_UNRESOLVED:'+row['context_id'])
        if row.get('status')!='judged' or not isinstance(row.get('passed'),bool):
            raise ValueError('RULE_REVIEW_BOOLEAN_REQUIRED')
        values[row['context_id']]=row['passed']
    return values


def read_checkpoints(root):
    """Return only successful rule-review responses that still pass their original scope."""
    checkpoints = {}
    for path in sorted(Path(root).glob('*/judge-envelope-*.json')):
        if path.is_symlink() or path.parent.is_symlink():
            continue
        try:
            record = json.loads(path.read_text(encoding='utf-8'))
            envelope = record['envelope']
            if record['error'] or envelope['response']['finish_reason'] not in {'stop', 'end_turn'}:
                continue
            request = envelope['request']
            message, = request['messages']
            if message['role'] != 'user':
                continue
            review = json.loads(message['content'].split('\n', 1)[1])
            if review['profile'] not in {PROFILE, HR_PROFILE, ESCROW_PROFILE}:
                continue
            response = envelope['candidate_text']
            validate_decisions(review, json.loads(response))
        except (OSError, ValueError, IndexError, KeyError, TypeError, AttributeError):
            continue
        checkpoints[digest(request)] = (response, path.relative_to(root).as_posix())
    return checkpoints

def reviewer_code(request,model,max_tokens):
    scope = {
        PROFILE: '只复核原规则声明的不发起追偿原因类别；读取完整候选原行、表头和适用的共享说明。',
        HR_PROFILE: '只核对原规则标出的影响字段与来源相关性。按候选实际原文、公开工时口径及给出的参考行逐项判断，保留缺失字段。',
        ESCROW_PROFILE: '按公开口径和候选原行判定状态词等价性或未知标记。每个状态组只选一个等价项，明确均不等价时选择保留原词。标记问题独立判断。',
    }[request['profile']]
    instructions=(scope+"只判断原文所支持的内容，不替候选补事实，不判断金额或给分。明确缺失/错误为false，符合为true，"
        "证据不足为unresolved/null。逐项返回{context_id,status:judged或unresolved,passed:布尔值或null,"
        "reason:中文证据理由,evidence_locations:[上下文中的原表/行/共享说明位置]}，JSON顶层仅decisions。")
    message=instructions+'\n'+json.dumps(request,ensure_ascii=False)
    if len(message.encode())>16777216:raise ValueError('RULE_REVIEW_INPUT_RESOURCE_LIMIT')
    return ("import os,json\nimport _judge_shim\n_judge_shim.install()\nfrom openai import OpenAI\n"
        "client=OpenAI(api_key=os.environ.get('OPENROUTER_API_KEY',''),base_url=os.environ.get('OPENROUTER_BASE_URL',''))\n"
        f"message={message!r}\nmodel={model!r}\n"
        f"response=client.chat.completions.create(model=model,max_tokens={max_tokens},messages=[{{'role':'user','content':message}}],response_format={{'type':'json_object'}})\n"
        "choice=response.choices[0]\n"
        "print(json.dumps({'candidate_text':choice.message.content,'request':{'model':model,'messages':[{'role':'user','content':message}]},"
        "'response':{'finish_reason':getattr(choice,'finish_reason',None),'model':getattr(response,'model',None),"
        "'raw':response.model_dump() if callable(getattr(response,'model_dump',None)) else None}},ensure_ascii=False,default=str))\n")

def run(container_id,source,extra_env,lobster_env,transcript_path,*,task_definition_id,output_dir,grade,judge,model,max_tokens,
        cli_evidence_pages=False):
    profile=profile_for(task_definition_id,source,cli_evidence_pages=cli_evidence_pages)
    if profile is None:raise ValueError('DECLARED_RULE_REVIEW_REQUIRED')
    folder=Path(output_dir)/'rule-review';folder.mkdir(parents=True,exist_ok=True)
    # Every actual invocation receives a new audit directory, preserving failed attempts.
    import uuid
    folder=folder/uuid.uuid4().hex;folder.mkdir()
    save=lambda name,value:(folder/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    mark_scoring_stage('rule_review_discovery')
    discovered,err=grade(container_id,source,extra_env,lobster_env,transcript_path,
        rule_review_configuration={'profile':profile,'mode':'discover','decisions':{}})
    save('discovery.json',{'result':discovered,'error':err,'provisional_scores_published':False})
    if err:return None,err
    contexts=(discovered or {}).get('contexts')
    if (not isinstance(contexts,dict) or (discovered or {}).get('profile')!=profile
        or (discovered or {}).get('provisional_scores_published') is not False
        or any(digest(context)!=key for key,context in contexts.items())):
        return None,'RULE_REVIEW_DISCOVERY_INVALID'
    request={'profile':profile,'task_id':task_definition_id,'source_sha256':hashlib.sha256(source.encode()).hexdigest(),
        'contexts':contexts,'input_snapshot':discovered.get('input_snapshot'),'provisional_scores_published':False}
    save('request.json',request)
    decisions = {}
    deadline = scoring_deadline.get()
    for index, batch in enumerate(review_batches(contexts), 1):
        mark_scoring_stage('rule_review_judge')
        if deadline is not None:
            deadline.review_batch = index
        batch_request = {key: value for key, value in request.items() if key not in {'contexts', 'input_snapshot'}}
        batch_request['contexts'] = batch
        try:code=reviewer_code(batch_request,model,max_tokens)
        except ValueError as exc:return None,str(exc)
        envelope,err=judge(container_id,code,transcript_path,audit_dir=folder/'judge'/f'{index:04d}')
        save(f'judge-envelope-{index:04d}.json',{'envelope':envelope,'error':err})
        if err:return None,err
        try:
            if (envelope or {}).get('response',{}).get('finish_reason') not in {'stop','end_turn'}:
                raise ValueError('RULE_REVIEW_INCOMPLETE_RESPONSE')
            response=json.loads(envelope['candidate_text'])
            save(f'response-{index:04d}.json',response)
            decisions.update(validate_decisions(batch_request,response))
        except (KeyError,ValueError,TypeError) as exc:return None,str(exc)
        if deadline is not None:
            deadline.review_batches_completed = index
    if profile == ESCROW_PROFILE:
        with _general_rule_modules():
            import escrow_state_review

            try:
                escrow_state_review.validate_choices({'contexts': [
                    {'id': key, 'context': context} for key, context in contexts.items()
                ]}, decisions)
            except ValueError as exc:
                return None, str(exc)
    mark_scoring_stage('rule_review_apply')
    result,err=grade(container_id,source,extra_env,lobster_env,transcript_path,
        rule_review_configuration={'profile':profile,'mode':'apply','decisions':decisions,
            'expected_input_snapshot':request['input_snapshot']})
    save('apply-result.json',{'result':result,'error':err,'decision_count':len(decisions)})
    return result,err
