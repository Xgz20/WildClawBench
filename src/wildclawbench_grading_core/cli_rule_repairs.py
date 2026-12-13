"""Exact-source evidence repairs shared by CLI and single-case judges."""

import hashlib


WARRANTY_TASK = "02_Office_task_010_warranty_recovery_allocation"
NOTICE_TASK = "02_Office_task_028_inspection_notice_provenance"
PROCUREMENT_TASK = "02_Office_task_015_procurement_reconciliation"
PROCUREMENT_V2 = "cli-procurement-explicit-summary-labels/v2"
PROCUREMENT_V3 = "cli-procurement-explicit-summary-labels/v3"


def _replace(source, old, new, *, count=1):
    if source.count(old) != count:
        raise ValueError("CLI_RULE_REPAIR_SOURCE_DRIFT")
    return source.replace(old, new)


def _warranty_context(source):
    # The business cells still use the original bounded formula interpreter.
    # A non-business header or context cell may contain prose saved as a formula.
    source = _replace(
        source,
        "    def reference(self,text,sheet):",
        '    def context_value(self,sheet,address):\n'
        '        raw=self.formulas[sheet][address].value\n'
        '        if (norm(sheet)==norm("核算说明") and isinstance(raw,str)\n'
        '                and self.values[sheet][address].value is None\n'
        '                and re.match(r"^=\\s+.+[；。]\\s*[一-龥]",raw)):\n'
        '            return raw[1:].strip()\n'
        '        return self.cell(sheet,address)\n'
        '    def reference(self,text,sheet):',
    )
    source = _replace(source, "raw=cells.cell(ws.title,ws.cell(ri,c).coordinate);key=header_key(raw)",
                      "raw=cells.context_value(ws.title,ws.cell(ri,c).coordinate);key=header_key(raw)")
    return _replace(source,
                    "        for r in context_rows:\n            values=[cells.cell(",
                    "        for r in context_rows:\n            values=[cells.context_value(")


def _notice_budget(source):
    return _replace(source, "if sum(len(t) for _, t in payloads) > 60000:",
                    'if sum(len(t.encode("utf-8")) for _, t in payloads) > 2 * 1024 * 1024:')


def _procurement_summary(source):
    source = _replace(
        source,
        "    for side,key in [('order','missing_amount'),('receipt','orphan_amount')]:",
        "    expected['unmatched_total']=None if any(expected[k] is None for k in "
        "('missing_amount','orphan_amount')) else expected['missing_amount']+expected['orphan_amount']\n"
        "    for side,key in [('order','missing_amount'),('receipt','orphan_amount')]:",
    )
    # A cross-reference in a note column is not another numeric assertion.
    # Keep every actual value and let the original rule check missing totals.
    source = _replace(
        source,
        "        summary_present=True;rows=t['rows']",
        "        summary_present=True;rows=t['rows'];note_columns=set()",
    )
    source = _replace(
        source,
        "                key=summary_key(v)",
        """                if col==0 and not has_number:
                    note_columns={i for i,text in enumerate(vals) if text in ('备注','说明')}
                key=summary_key(v)""",
    )
    source = _replace(
        source,
        "                # A category repeated as a narrative review heading is not a numeric claim.",
        """                if (n is None and col in note_columns and has_number and
                    (summary_key(vals[0]),key) in {('missing','orders_amount'),('orphan','receipts_amount')}
                    and re.fullmatch(r'.+合计[（(]未匹配金额[一二][）)]',str(v))):continue
                # A category repeated as a narrative review heading is not a numeric claim.""",
    )
    return source + """
SUMMARY_LABELS['matched'].append('成功匹配')
SUMMARY_LABELS['clean'].append('匹配且数量、金额一致')
SUMMARY_LABELS['orphan'].append('无对应订单的入库笔数')
SUMMARY_LABELS['orphan_amount'].append('无对应订单的入库金额合计')
SUMMARY_LABELS['net_amount'].append('金额差异净额')
SUMMARY_LABELS['unmatched_total'] = ['未匹配金额合计']
MONEY_KEYS.add('unmatched_total')
"""


def _procurement_directions(source):
    # total() reads the candidate's submitted amounts and only returns a
    # value for a complete population. Normalize to receipt minus order.
    source = _procurement_summary(source)
    anchor = "    for side,key in [('order','missing_amount'),('receipt','orphan_amount')]:"
    source = _replace(source, anchor, """    for kind,field in [('qty','dq'),('amount','da')]:
        delta=total(kind,field)
        gross=total(kind,field,True)
        net=None if delta is None else numeric['categories'][kind]['direction']*delta
        expected[kind+'_short_total']=None if net is None else (gross-net)/2
        expected[kind+'_excess_total']=None if net is None else (gross+net)/2
        if kind=='qty':
            expected['qty_order_minus_receipt']=None if net is None else -net
            expected['qty_receipt_minus_order']=net
    expected['missing_quantity']=total('missing','oq')
    expected['orphan_quantity']=total('orphan','rq')
""" + anchor)
    return source + """
SUMMARY_LABELS['matched'].append('订单与入库成功匹配笔数')
SUMMARY_LABELS['qty_down'].append('少入库笔数')
SUMMARY_LABELS['qty_up'].append('多入库笔数')
SUMMARY_LABELS['amount_down'].append('订单金额高于入库笔数')
SUMMARY_LABELS['amount_up'].append('入库金额高于订单笔数')
SUMMARY_LABELS['amount_clean'].append('金额一致笔数')
SUMMARY_LABELS['orphan'].append('无对应订单的入库记录笔数')
SUMMARY_LABELS.update({
    'qty_order_minus_receipt':['数量差额合计(订单-入库)'],
    'qty_receipt_minus_order':['数量差额合计(入库-订单)'],
    'qty_short_total':['少入库数量合计'],
    'qty_excess_total':['多入库数量合计'],
    'amount_short_total':['订单金额高于入库金额合计'],
    'amount_excess_total':['入库金额高于订单金额合计'],
    'missing_quantity':['未入库订单数量合计'],
    'orphan_quantity':['无对应订单的入库数量合计'],
})
MONEY_KEYS.update({'amount_short_total','amount_excess_total'})
"""


REPAIRS = {
    WARRANTY_TASK: (
        "5b734e764fc73422f656b579feed386d41c9bd49ec4437568a8e37e4363bb810",
        "cli-warranty-prose-context/v1",
        "核算说明页明确的说明文字按原文保留；业务单元格仍走原公式和计分。",
        _warranty_context,
    ),
    NOTICE_TASK: (
        "b07de671ee37090df73d6276f8819ecc5048f00595d8717ca48bdee682e7ebb6",
        "cli-inspection-notice-paged-evidence/v1",
        "按完整分页取证提供原提取结果；保留原文件、参考指纹和独立资源上限。",
        _notice_budget,
    ),
    PROCUREMENT_TASK: (
        "7117b998478660abcb33c78c87074e0f0e89b496cfb7beb632e37a61432c979b",
        PROCUREMENT_V3,
        "识别明确的同义汇总表头；两类未匹配金额合计沿用原规则的分项取值与金额容差。",
        _procurement_directions,
    ),
}


def effective_source(task_id, original, source, prior, *, profile=None):
    entry = REPAIRS.get(task_id)
    digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
    if not entry or digest != entry[0]:
        return source, prior
    _, current, reason, repair = entry
    if task_id == PROCUREMENT_TASK and profile == PROCUREMENT_V2:
        current = PROCUREMENT_V2
        repair = _procurement_summary
    elif current == PROCUREMENT_V3:
        reason += "按候选明细的差额方向拆分少入库、多入库小计，核对显式数量差额和未匹配数量。"
    if profile is not None and profile != current:
        raise ValueError("OFFICE_TABLE_READING_PROFILE_MISMATCH")
    effective = repair(source)
    return effective, {
        "schema_version": "wildclawbench.general-e2e-rule-source-correction/v1",
        "correction_id": current, "task_id": task_id,
        "original_source_sha256": digest,
        "effective_source_sha256": hashlib.sha256(effective.encode("utf-8")).hexdigest(),
        "reason": reason, "candidate_rewritten": False, "rubric_and_weights_changed": False,
        **({"prior_correction": prior} if prior else {}),
    }


def table_binding(contract, *, profile=None):
    """Opt in at prepare time. The notice repair has its own E2E paging policy."""
    task = contract.get("task_id")
    if task not in (WARRANTY_TASK, PROCUREMENT_TASK):
        return {}
    expected, current, _, _ = REPAIRS[task]
    if task == PROCUREMENT_TASK and profile == PROCUREMENT_V2:
        current = PROCUREMENT_V2
    if hashlib.sha256(contract.get("automated_checks", "").encode()).hexdigest() != expected:
        return {}
    return {"office_table_reading": {"profile": current, "source_sha256": expected}}
