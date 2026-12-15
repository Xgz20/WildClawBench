"""The settlement source index may substantiate a claim but must not invent a bank row."""
from copy import deepcopy
import hashlib
import json
import textwrap

import pytest

from eval_general_e2e.datasets.bundle import _parse_task_source, _strip_codeblock
from eval_general_e2e.datasets.source_history import dataset_task_path
from tests.general_e2e.test_local_scoring_runtime import REPO_ROOT, RUNTIME


reader = RUNTIME.escrow_batch_sources
public = REPO_ROOT / 'workspace/general/work/data-analysis' / reader.TASK / 'exec'
sheet = '结算_TG01_合同'
book = '托收服务结算.xlsx'
batch = 'PC09011合CNY'
claim = book + '|批次' + batch


def declaration(line, identity, status='纳入'):
    return {'来源定位': f'{book}|{sheet}|行{line}', '类型': '结算',
            '业务编号': identity, '处理状态': status}


def source(profile):
    path = next((REPO_ROOT / 'tasks/general/work').rglob(reader.TASK + '.md'))
    frozen = dataset_task_path(REPO_ROOT, path.relative_to(REPO_ROOT).as_posix(),
                               'eval_general_e2e/datasets/source-snapshots/general-custom70-v4/index.json')
    code = _strip_codeblock(_parse_task_source(frozen)[1]['Automated Checks'])
    contract = {'task_id': reader.TASK, 'automated_checks': code}
    marker = reader.marker(contract, reader.CONTRACT, profile=profile)
    assert marker and marker['source_sha256'] == reader.SOURCE
    manifest = {'identity': {'task_id': reader.TASK, 'unit_id': 'candidate'},
                'digests': {'contract_sha256': reader.CONTRACT},
                'runtime': {'rule_review_profile': 'escrow-status-equivalence-review/v6',
                            'shared_rule_source_repair': RUNTIME.shared_source_repairs.marker(contract),
                            'escrow_declared_batch_sources_profile': marker}}
    return RUNTIME._effective_rule_source(manifest, code)


@pytest.fixture(scope='module')
def scope():
    code, receipt = source(reader.PROFILE)
    assert receipt['prior_correction']['correction_id'] == reader.PROFILE
    assert not receipt['prior_correction']['candidate_rewritten']
    namespace = {}
    exec(compile(code, '<settlement-source-reader>', 'exec'), namespace)
    return namespace


@pytest.mark.parametrize('profile,receipt_sha', [
    (reader.LEGACY_PROFILE, 'dbfe88254b8495a8b5aff79ac6e7de3e7f751b8c2d766211419885b3a0393e26'),
    (reader.METADATA_PROFILE, '24fcf0659edc62e60028e72e941a98d5dbfe1bcd0c7b8f610765f1e6e27b4e8d'),
])
def test_old_claim_readers_reproduce_frozen_code_and_receipts(profile, receipt_sha):
    code, receipt = source(profile)
    assert hashlib.sha256(code.encode()).hexdigest() == 'dac79034259bee16b52d7faba2b5b74fc2f470e7d6f36d11283d27ea5cac0ea8'
    raw = json.dumps(receipt, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    assert hashlib.sha256(raw).hexdigest() == receipt_sha


def test_named_source_only_credits_public_rows_declared_by_candidate(scope):
    # Row 68 belongs to the same batch but has not been cited by the candidate.
    rows = [declaration(15, 'JS000240'), declaration(45, 'JS000951'),
            declaration(68, 'JS001426', '范围外'), declaration(5, 'JS000001')]
    row = {'批次号': batch, '账户': 'TG01', '渠道': '合同支付', '币种': 'CNY', '来源': claim}
    original = deepcopy((row, rows))
    named, audit = {}, {'examples': []}
    resolve = scope['_escrow_named_locations']
    expected = {(book, sheet, 15), (book, sheet, 45)}
    assert resolve('结算银行核对', row, {}, public, rows, [], named, audit) == expected
    assert original == (row, rows)
    issue = {'对象类型': '结算批次', '业务编号': batch, '币种': 'CNY', '来源': claim + '；银行收付记录.xlsx'}
    assert resolve('待补与差异', issue, {}, public, rows, [], named, audit) == expected
    assert audit['bank_file_only_count'] == 1
    issue['来源'] += '|银行_TG01_合同|行86'
    assert resolve('待补与差异', issue, {}, public, rows, [], named, audit) == expected | {
        ('银行收付记录.xlsx', '银行_TG01_合同', 86)}
    assert scope['normalized']('结算批次') == '批次号'
    assert scope['_escrow_object_type']('结算批次') == '批次'
    for key, value in [('币种', 'USD'), ('业务编号', 'OTHER'), ('对象类型', '退款')]:
        with pytest.raises(ValueError):
            resolve('待补与差异', {**issue, key: value}, {}, public, rows, [], named, audit)
    for key, value in [('账户', 'TG02'), ('渠道', 'unknown'), ('批次号', 'OTHER'), ('来源', claim + '；' + claim)]:
        with pytest.raises(ValueError):
            resolve('结算银行核对', {**row, key: value}, {}, public, rows, [], named, audit)


def test_index_validates_stream_identity_duplicates_and_public_workbook(scope, tmp_path):
    build = scope['_escrow_named_index']
    item = declaration(16, 'JS000241')
    duplicate = declaration(102, 'JS000241', '重复导出')
    grouped = build(public, [item, duplicate])
    assert list(next(iter(grouped.values())).values()) == [{(book, sheet, 16), (book, sheet, 102)}]
    for invalid in ([item, item], [duplicate], [declaration(16, 'JS000002')]):
        with pytest.raises(ValueError):
            build(public, invalid)
    (tmp_path / book).write_bytes(b'not the original')
    with pytest.raises(ValueError, match='版本无法核实'):
        build(tmp_path, [item])
    assert reader.marker({'task_id': reader.TASK, 'automated_checks': 'changed'}, reader.CONTRACT) is None


def test_issue_alias_discovers_pending_amounts_without_prejudging_them(scope):
    code, _ = source(reader.PROFILE)
    start = code.index("    if globals().get('_GENERAL_E2E_RULE_REVIEW',{}).get('mode')=='discover':")
    end = code.index("    for rows in actual.values():", start)
    row = {'对象类型': '结算批次', '业务编号': batch, '金额影响': '未收到回单，金额待确认'}
    original = deepcopy(row)
    ref = {'对象类型': '批次', '业务编号': batch, '金额影响': '待确认'}
    calls = []
    env = {**scope, 'actual': {'待补与差异': [row]}, 'expected': {'待补与差异': [ref]},
           '_GENERAL_E2E_RULE_REVIEW': {'mode': 'discover'},
           '_ge2e_escrow_marker': lambda *args: calls.append(args)}
    exec(textwrap.dedent(code[start:end]), env)
    assert calls == [('待补与差异', '金额影响', original, '待确认')]
    assert row == original
    ref['业务编号'] = 'OTHER'
    calls.clear()
    exec(textwrap.dedent(code[start:end]), env)
    assert not calls


def test_original_explicit_and_abbreviated_locators_are_preserved(scope):
    rows = [declaration(15, 'JS000240'), declaration(45, 'JS000951')]
    row = {'批次号': batch, '账户': 'TG01', '渠道': '合同支付', '币种': 'CNY',
           '来源': f'{book}|{sheet}|第15行'}
    cache, audit = [], {'examples': [], 'expanded_claim_count': 0, 'source_locations_count': 0}
    resolve = scope['_escrow_named_locations']
    assert resolve('结算银行核对', row, {}, public, rows, cache, {}, audit) == {(book, sheet, 15)}
    row['来源'] += '；…另1处（见来源索引）'
    assert resolve('结算银行核对', row, {}, public, rows, cache, {}, audit) == {(book, sheet, 15), (book, sheet, 45)}
    with pytest.raises(ValueError):
        resolve('合同余额', {'来源': claim}, {}, public, rows, cache, {}, audit)
