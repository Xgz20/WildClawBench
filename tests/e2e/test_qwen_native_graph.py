import copy
import hashlib
import json
import pytest
from src.e2e.common import E2EError
from src.e2e.product_trace import normalize_product
from tests.e2e.test_windows_office_products import fixture

def skill_context(tmp_path):
    path = tmp_path / 'skill.jsonl'
    ctx = fixture(path, 'qwenwork', 'prompt', {})
    rows = [json.loads(s) for s in path.read_text().splitlines()]
    (user, call, result, answer, leaf) = rows
    call['message']['content'][0].update(name='Skill', input={'skill': 'media-read'})
    result['message']['content'][0]['content'] = 'Launching skill: media-read'
    meta = {'type': 'user', 'uuid': 'meta', 'parentUuid': 'r', 'isMeta': True, 'isSidechain': False, 'sessionId': 'sid', 'message': {'content': 'Base directory for this skill: C:\\skills\\media-read' + '\n\nNative skill instructions'}}
    answer['parentUuid'] = 'meta'
    rows = [user, call, result, meta, answer, leaf]
    write(path, rows, ctx)
    return (path, ctx, rows)

def write(path, rows, context):
    path.write_text('\n'.join((json.dumps(r) for r in rows)))
    context['ownership']['raw_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()

def parallel(tmp_path):
    path = tmp_path / 'parallel.jsonl'
    ctx = fixture(path, 'qwenwork', 'prompt', {})
    rows = [json.loads(s) for s in path.read_text().splitlines()]
    (user, c1, r1, answer, leaf) = rows
    c2 = copy.deepcopy(c1)
    c2.update(uuid='c2', parentUuid='c')
    c2['message']['content'][0]['id'] = 'tool2'
    r2 = copy.deepcopy(r1)
    r2.update(uuid='r2', parentUuid='c2')
    r2['message']['content'][0]['tool_use_id'] = 'tool2'
    answer['parentUuid'] = 'r2'
    rows = [user, c1, c2, r1, r2, answer, leaf]
    ctx['usage_rows'] = []
    write(path, rows, ctx)
    return (path, ctx, rows)

def test_native_skill_context_is_not_a_second_human_prompt(tmp_path):
    (path, ctx, rows) = skill_context(tmp_path)
    b = normalize_product(path, **ctx)
    assert b['missing'] == []
    assert len([e for e in b['events'] if e['type'] == 'user_message']) == 1
    assert any((e.get('native_status') == 'skill_context' for e in b['events']))

@pytest.mark.parametrize('mutation', ['not_meta', 'wrong_skill', 'wrong_tool', 'human_input'])
def test_skill_context_requires_native_skill_call_chain(tmp_path, mutation):
    (path, ctx, rows) = skill_context(tmp_path)
    if mutation == 'not_meta':
        rows[3]['isMeta'] = False
    if mutation == 'wrong_skill':
        rows[1]['message']['content'][0]['input']['skill'] = 'other'
    if mutation == 'wrong_tool':
        rows[1]['message']['content'][0]['name'] = 'other'
    if mutation == 'human_input':
        rows[3]['humanInput'] = {'text': 'second request'}
    write(path, rows, ctx)
    with pytest.raises(E2EError, match='ADDITIONAL_USER_TURN'):
        normalize_product(path, **ctx)

def test_workflow_object_key_order_is_not_semantic(tmp_path):
    path = tmp_path / 's.jsonl'
    ctx = fixture(path, 'qwenwork', 'prompt', {})
    ctx['diagnostics']['workflow'] = dict(reversed(list(ctx['diagnostics']['workflow'].items())))
    assert normalize_product(path, **ctx)['missing'] == []
    ctx['diagnostics']['workflow']['model'] = 'other'
    with pytest.raises(E2EError, match='DISPATCH_UNVERIFIED'):
        normalize_product(path, **ctx)

def test_parallel_tool_result_sibling_is_included(tmp_path):
    (path, ctx, rows) = parallel(tmp_path)
    bound = normalize_product(path, **ctx)
    assert bound['missing'] == []
    assert len(bound['calls']) == 2
    assert len([e for e in bound['events'] if e['type'] == 'tool_result']) == 2

@pytest.mark.parametrize('mutation', ['wrong_parent', 'sidechain', 'foreign_call'])
def test_parallel_tool_result_requires_owned_parent_and_call(tmp_path, mutation):
    (path, ctx, rows) = parallel(tmp_path)
    if mutation == 'wrong_parent':
        rows[3]['parentUuid'] = 'other'
    if mutation == 'sidechain':
        rows[3]['isSidechain'] = True
    if mutation == 'foreign_call':
        rows[3]['message']['content'][0]['tool_use_id'] = 'other-call'
    write(path, rows, ctx)
    assert 'native-tool-trajectory-incomplete' in normalize_product(path, **ctx)['missing']

def test_parallel_tool_result_ambiguity_is_rejected(tmp_path):
    (path, ctx, rows) = parallel(tmp_path)
    duplicate = copy.deepcopy(rows[3])
    duplicate['uuid'] = 'duplicate'
    rows.insert(4, duplicate)
    write(path, rows, ctx)
    with pytest.raises(E2EError, match='TOOL_RESULT_INVALID'):
        normalize_product(path, **ctx)
