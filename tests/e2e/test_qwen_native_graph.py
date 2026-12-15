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


def prefixed_turn(tmp_path, skill="media-read"):
    path, ctx, rows = skill_context(tmp_path)
    text = (
        f'This request must be fulfilled using the "{skill}" skill. '
        'Invoke the Skill tool with that exact name first, then follow the returned instructions. '
        "The returned content is the skill's SKILL.md; do not reread it merely to load the skill. "
        'Resolve any required referenced files relative to the exact base directory returned by the tool; '
        'never guess, shorten, or reconstruct its cache path. If loading fails, report the tool error '
        'rather than searching unrelated directories. Do NOT claim this capability is unavailable without trying to load it.\n\n'
        'prompt'
    )
    rows[0].update(origin={"kind": "human"}, humanInput={"text": text, "mode": "prompt"},
                   message={"content": [{"type": "text", "text": text}]})
    return path, ctx, rows


def test_verified_skill_prefix_preserves_frozen_prompt_and_terminal(tmp_path):
    path, ctx, rows = prefixed_turn(tmp_path)
    write(path, rows, ctx)
    binding = normalize_product(path, **ctx)
    assert binding["prompt_transport"]["kind"] == "qwenwork-verified-skill-prefix"
    assert binding["prompt_sha256"] == hashlib.sha256(b"prompt").hexdigest()
    assert binding["terminal_line"] == 5 and not binding["missing"]


@pytest.mark.parametrize("mutation", ["extra_text", "different_message", "other_skill", "failed", "no_context",
                                      "wrong_origin", "other_tool_first", "arbitrary_prefix"])
def test_skill_prefix_requires_exact_input_and_matching_first_launch(tmp_path, mutation):
    path, ctx, rows = prefixed_turn(tmp_path, "another" if mutation == "other_skill" else "media-read")
    user, call, result, meta, answer, leaf = rows
    if mutation == "extra_text":
        user["humanInput"]["text"] += " extra instructions"
        user["message"]["content"][0]["text"] = user["humanInput"]["text"]
    elif mutation == "arbitrary_prefix":
        user["humanInput"]["text"] = user["message"]["content"][0]["text"] = "other\n\nprompt"
    elif mutation == "different_message":
        user["message"]["content"][0]["text"] = "another prompt"
    elif mutation == "failed":
        result["message"]["content"][0]["is_error"] = True
    elif mutation == "no_context":
        answer["parentUuid"] = result["uuid"]
        rows.remove(meta)
    elif mutation == "wrong_origin":
        user["origin"]["kind"] = "system"
    elif mutation == "other_tool_first":
        call["message"]["content"].insert(0, {"type": "tool_use", "id": "x", "name": "Other", "input": {}})
    write(path, rows, ctx)
    with pytest.raises(E2EError, match="PROMPT_AMBIGUOUS|SKILL_PREFIX_UNVERIFIED|ADDITIONAL_USER_TURN"):
        normalize_product(path, **ctx)


@pytest.mark.parametrize("mutation", [None, "human", "reuse", "foreign_result", "failed_launch", "sidechain"])
def test_parallel_skill_metadata_requires_its_own_launch(tmp_path, mutation):
    path, ctx, rows = parallel(tmp_path)
    user, a, b, ra, rb, answer, leaf = rows
    metas = []
    for call, result, skill in [(a, ra, "skill-a"), (b, rb, "skill-b")]:
        call["message"]["content"][0].update(name="Skill", input={"skill": skill})
        result["message"]["content"][0]["content"] = "Launching skill: " + skill
        metas.append({"type": "user", "isMeta": True, "uuid": skill, "sessionId": "sid",
                      "parentUuid": metas[-1]["uuid"] if metas else rb["uuid"],
                      "message": {"content": f"Base directory for this skill: C:\\skills\\{skill}\n\nSkill data"}})
    answer["parentUuid"] = metas[-1]["uuid"]
    if mutation == "human":
        metas[1]["humanInput"] = {"text": "another request"}
    elif mutation == "reuse":
        metas[1]["message"] = metas[0]["message"]
    elif mutation == "foreign_result":
        ra["parentUuid"] = "other"
    elif mutation == "failed_launch":
        ra["message"]["content"][0]["is_error"] = True
    elif mutation == "sidechain":
        ra["isSidechain"] = True
    write(path, [user, a, b, ra, rb, *metas, answer, leaf], ctx)
    if mutation:
        with pytest.raises(E2EError, match="ADDITIONAL_USER_TURN"):
            normalize_product(path, **ctx)
    else:
        binding = normalize_product(path, **ctx)
        assert not binding["missing"]
        assert sum(e["type"] == "user_message" for e in binding["events"]) == 1
        assert sum(e.get("native_status") == "skill_context" for e in binding["events"]) == 2
