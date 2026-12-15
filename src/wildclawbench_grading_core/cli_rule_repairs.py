"""Exact-source evidence repairs shared by CLI and single-case judges."""

import hashlib


WARRANTY_TASK = "02_Office_task_010_warranty_recovery_allocation"
NOTICE_TASK = "02_Office_task_028_inspection_notice_provenance"
PROCUREMENT_TASK = "02_Office_task_015_procurement_reconciliation"
QUOTE_TASK = "02_Office_task_024_sterilization_quote"
RESEARCH_TASK = "02_Office_task_020_research_factor_table_extract"
SALES_TASK = "03_Data_Analysis_task_005_cross_month_returns_regional_sales"
PROCUREMENT_V2 = "cli-procurement-explicit-summary-labels/v2"
PROCUREMENT_V3 = "cli-procurement-explicit-summary-labels/v3"
PROCUREMENT_V4 = "cli-procurement-explicit-summary-labels/v4"
PROCUREMENT_V5 = "cli-procurement-explicit-summary-labels/v5"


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


def _research_citations(source):
    return _replace(source, "        if len(body)>19500:raise RuntimeError(",
                    "        if len(body)>19500:\n"
                    "            body=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\\n'\n"
                    "        if len(body)>19500:raise RuntimeError(")


def _sales_chart_values(source):
    # Only resolve direct, internal literal references and two exact text
    # conditions over aligned columns. Never run workbook code or save a file.
    source = _replace(source, "def read_candidate(path):", r'''
def chart_literal(book, sheet, address):
    if sheet not in book.sheetnames:
        raise ReviewRequired('图表公式引用工作表缺失')
    cell=book[sheet][address]
    if cell.data_type in ('f','e') or cell.value is None:
        raise ReviewRequired('图表公式依赖无法只读求值：'+sheet+'!'+address)
    return cell.value

def chart_value(book, sheet, formula):
    direct=re.fullmatch(r'=(\w+)!\$?([A-Z]{1,3})\$?([1-9]\d{0,6})',formula)
    if direct:
        return chart_literal(book,direct[1],direct[2]+direct[3])
    match=re.fullmatch(
        r'=SUMIFS\((\w+)!([A-Z]{1,3}):\2,\1!([A-Z]{1,3}):\3,"([\w-]+)",'
        r'\1!([A-Z]{1,3}):\5,\$?([A-Z]{1,3})\$?([1-9]\d{0,6})\)',formula)
    if not match or match[1] not in book.sheetnames or book[match[1]].max_row>10000:
        raise ReviewRequired('图表公式超出只读求值范围')
    tab,amount,first,month,second,col,row=match.groups()
    criterion=chart_literal(book,sheet,col+row)
    if not isinstance(criterion,str) or not re.fullmatch(r'[\w-]+',criterion):
        raise ReviewRequired('图表条件不是明确的文本值')
    total=0
    for i in range(1,book[tab].max_row+1):
        left,right=(chart_literal(book,tab,k+str(i)) for k in (first,second))
        if not isinstance(left,str) or not isinstance(right,str):
            raise ReviewRequired('图表条件列不是纯文本')
        if (left.casefold(),right.casefold())==(month.casefold(),criterion.casefold()):
            value=chart_literal(book,tab,amount+str(i))
            if type(value) not in (int,float) or not math.isfinite(value):
                raise ReviewRequired('图表求和列不是数值')
            total+=value
    return total

def read_candidate(path):''')
    return _replace(source, "        header=[norm(c.value) for c in ws[1]]", r'''        if ws.title=='图表':
            for cells in formulas[ws.title].iter_rows():
                for cell in cells:
                    if cell.data_type!='f' or ws[cell.coordinate].value is not None:continue
                    evidence=info.setdefault('chart_formula_observations',[])
                    if len(evidence)>=128 or not isinstance(cell.value,str):
                        raise ReviewRequired('图表公式超出只读求值范围')
                    result=chart_value(formulas,ws.title,cell.value)
                    evidence.append({'cell':cell.coordinate,'formula':cell.value,'value':result})
                    ws[cell.coordinate].value=result
        header=[norm(c.value) for c in ws[1]]''')


def _procurement_matrix(source):
    source = _procurement_directions(source)
    # A signed-delta header is not a vertical claim for the first data row.
    source = _replace(source, "    claims=[];unknown=[];summary_present=False", """
    expected['scope_count']=metrics['orders']+expected['orphan']
    expected['clean_delta']=Decimal(0)
    qty_order,qty_receipt=total('qty','oa'),total('qty','ra')
    expected['qty_delta_money']=None if None in (qty_order,qty_receipt) else qty_receipt-qty_order
    expected['price_delta_money']=None
    if sets['amount']==set(truth['amount']) and sets['qty']==set(truth['qty']):
        price={r['id']:number(r['values'].get('da')) for r in records['amount'] if r['id'] not in sets['qty']}
        if None not in price.values():expected['price_delta_money']=sum(price.values(),Decimal(0))
    claims=[];unknown=[];summary_present=False""")
    source = _replace(source, "        summary_present=True;rows=t['rows'];note_columns=set()",
                      "        summary_present=True;rows=t['rows'];note_columns=set();delta_table=False")
    source = _replace(source, "            vals=row['values'];recognized=[];has_number=any(number(v) is not None for v in vals)", r'''
            vals=row['values'];recognized=[];has_number=any(number(v) is not None for v in vals)
            if [norm(v) for v in vals]==['核对类别','笔数','数量差额合计入库订单','金额差额合计入库订单','金额合计口径','金额合计']:
                delta_table=True
                continue
            if delta_table and has_number:
                label=vals[0]
                category={'采购订单与入库记录完全一致':'clean','核对范围合计':'scope_count'}.get(label,summary_key(label))
                keys={'clean':'clean_delta','qty':'qty_delta_money','amount':'net_amount',
                      'price_only':'price_delta_money','missing':'missing_amount','orphan':'orphan_amount'}
                if category not in keys and category!='scope_count':
                    unknown.append({'sheet':t['sheet'],'row':row['row'],'values':vals})
                    continue
                columns={1:category}
                if category=='qty':columns[2]='qty_receipt_minus_order'
                if category in ('clean','qty','amount','price_only'):columns[3]=keys[category]
                if category in keys:columns[5]=keys[category]
                for col,value in enumerate(vals):
                    n=number(value)
                    if n is None:continue
                    if col not in columns:raise EvaluationError('Unexpected numeric summary column')
                    key=columns[col]
                    # Compare the two representations only once if identical.
                    if col==5 and 3 in columns and n==number(vals[3]) and not row.get('hidden_columns'):continue
                    reported=n
                    if col in (3,5) and category in ('amount','price_only'):
                        n*=numeric['categories']['amount']['direction']
                    claims.append({'sheet':t['sheet'],'row':row['row'],'label':str(label),'key':key,'value':str(n),
                        'submitted_value':str(reported),
                        'value_location':t['sheet']+'!'+get_column_letter(col+1)+str(row['row']),
                        'expected':None if expected[key] is None else str(expected[key]),
                        'visible':not set(row.get('hidden_columns',[])).intersection({0,col})})
                continue''')
    return source + "\nMONEY_KEYS.update({'clean_delta','qty_delta_money','price_delta_money'})\n"


def _procurement_signed_totals(source):
    source = _procurement_matrix(source)
    anchor = "    claims=[];unknown=[];summary_present=False"
    source = _replace(source, anchor, """
    expected['qty_absolute_delta'] = total('qty', 'dq', True)
    for category in ('qty', 'amount'):
        direction = numeric['categories'][category]['direction']
        short = expected[category + '_short_total']
        excess = expected[category + '_excess_total']
        expected[category + '_signed_short'] = None if short is None else -direction * short
        expected[category + '_signed_excess'] = None if excess is None else direction * excess
    matched_order = expected['matched_order_amount']
    matched_receipt = expected['matched_receipt_amount']
    expected['matched_order_minus_receipt'] = (
        None if matched_order is None or matched_receipt is None else matched_order - matched_receipt)
    expected['all_order_minus_receipt'] = metrics['orders_amount'] - metrics['receipts_amount']
""" + anchor)
    source = _replace(source, "            tables.append(table)", """            if kind == 'summary':
                _record_summary_annotations(table, ws, values)
            tables.append(table)""")
    source = _replace(source, "    summary=summary_diagnostics(tables,records,metrics,nd,truth)", """
    summary=summary_diagnostics(tables,records,metrics,nd,truth)
    summary['annotation_formula_errors'] = [item for table in tables for item in table.get('annotation_formula_errors', [])]""")
    return source + r'''

_comparison_labels = {
    '成功匹配笔数(订单↔入库)': 'matched',
    '订单>入库(入库不足)笔数': 'qty_down',
    '订单<入库(入库多计)笔数': 'qty_up',
    '订单>入库数量合计': 'qty_signed_short',
    '订单<入库数量合计': 'qty_signed_excess',
    '数量差额绝对值合计': 'qty_absolute_delta',
    '订单金额>入库金额(入库少计)笔数': 'amount_down',
    '订单金额<入库金额(入库多计)笔数': 'amount_up',
    '订单金额>入库金额金额合计': 'amount_signed_short',
    '订单金额<入库金额金额合计': 'amount_signed_excess',
    '无对应订单的入库记录金额合计': 'orphan_amount',
    '匹配成功订单金额合计': 'matched_order_amount',
    '匹配成功入库金额合计': 'matched_receipt_amount',
    '匹配部分金额差额合计': 'matched_net',
    '匹配订单金额-匹配入库金额': 'matched_order_minus_receipt',
    '全部订单金额合计': 'orders_amount',
    '全部入库金额合计': 'receipts_amount',
    '全部订单-全部入库(含未匹配)': 'all_order_minus_receipt',
}
MONEY_KEYS.update({'matched_order_minus_receipt', 'all_order_minus_receipt',
                   'amount_signed_short', 'amount_signed_excess'})
_previous_summary_key = summary_key

def summary_key(value):
    # Retain inequality signs, the subtraction order and the full qualifier.
    label = re.sub(r'\s+', '', unicodedata.normalize('NFKC', str(value)))
    return _comparison_labels.get(label) or _previous_summary_key(value)

def _record_summary_annotations(table, sheet, values):
    # These equations refer to undefined labels. Column B carries the independent
    # numeric assertion. Retain the annotation error for the semantic judge.
    notes = {
        'matched_net': '=匹配订单金额-匹配入库金额',
        'all_order_minus_receipt': '=匹配差额+未入库订单金额-无对应订单入库金额',
    }
    for row in table['rows']:
        fields = row['values']
        if len(fields) != 2 or row.get('hidden_columns') or number(fields[1]) is None:
            continue
        expression = notes.get(summary_key(fields[0]))
        if not expression:
            continue
        cell = sheet.cell(row['row'], 3)
        location = sheet.title + '!' + cell.coordinate
        if (cell.data_type != 'f' or cell.value != expression or location not in values.unresolved
                or sheet.cell(row['row'], 2).data_type != 'n' or not cell_visible(sheet, cell)):
            continue
        names = re.split(r'[+-]', expression[1:])
        if any(name in values.formulas.defined_names or name in getattr(sheet, 'defined_names', {}) for name in names):
            continue
        values.unresolved.remove(location)
        table.setdefault('annotation_formula_errors', []).append({
            'location': location, 'formula': expression, 'value_location': sheet.title + '!B' + str(row['row']),
            'reason': 'undefined symbolic names in annotation', 'candidate_formula_corrected': False,
        })
'''


def _quote_delivery_headers(source):
    return source + '''

_previous_quote_role = role
def role(value):
    return _previous_quote_role(value) or {
        'totaldeliveredpriceusd': 'grand',
        'estimateddeliveryafterorderconfirmation': 'elapsed',
        'freightratevalidity': 'validity',
    }.get(norm(value))
'''


REPAIRS = {
    QUOTE_TASK: (
        "9db04e9b4d6dd9abbfbe990454b84022847355ca37093c52109770674ba4a5ee",
        "quote-delivered-price-and-terms/v1",
        "识别交付总价、确认订单后交期与运价有效期的明确英文表头，按原单元格数值核验。",
        _quote_delivery_headers,
    ),
    RESEARCH_TASK: (
        "8a5f3b2564d041a5995e8363743f896edbda8bcb0cd66ea5545291de4c56d796",
        "research-compact-evidence/v1",
        "超预算时无损移除 JSON 排版空白，保持原始证据内容和字符上限。",
        _research_citations,
    ),
    SALES_TASK: (
        "fb529c42c7a68e5f238e9c80ec71118da3afa875b7deaf5804a943b1403d4904",
        "sales-chart-literal-references/v1",
        "只读核验图表页直接引用和双文本条件 SUMIFS，保留原公式、位置及求值证据。",
        _sales_chart_values,
    ),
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
        PROCUREMENT_V5,
        "识别明确的同义汇总表头；两类未匹配金额合计沿用原规则的分项取值与金额容差。",
        _procurement_signed_totals,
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
    elif task_id == PROCUREMENT_TASK:
        reason += "按候选明细的差额方向拆分少入库、多入库小计，核对显式数量差额和未匹配数量。"
        if profile == PROCUREMENT_V3:
            current, repair = PROCUREMENT_V3, _procurement_directions
        else:
            reason += "按类别分别读取笔数、数量差额和金额，核对范围按采购订单和无单入库去重。"
            if profile == PROCUREMENT_V4:
                current, repair = PROCUREMENT_V4, _procurement_matrix
            else:
                reason += "按明细方向核验带符号的条件小计，单独留证汇总说明列的未定义名称公式。"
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
    if task not in (WARRANTY_TASK, PROCUREMENT_TASK, RESEARCH_TASK, SALES_TASK, QUOTE_TASK):
        return {}
    expected, current, _, _ = REPAIRS[task]
    if task == PROCUREMENT_TASK and profile in (PROCUREMENT_V2, PROCUREMENT_V3, PROCUREMENT_V4):
        current = profile
    if hashlib.sha256(contract.get("automated_checks", "").encode()).hexdigest() != expected:
        return {}
    return {"office_table_reading": {"profile": current, "source_sha256": expected}}
