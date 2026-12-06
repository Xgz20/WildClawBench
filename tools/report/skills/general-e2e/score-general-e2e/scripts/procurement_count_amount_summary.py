"""Read explicit count and amount columns from the Office015 summary."""
import hashlib

import procurement_category_subtotals as parent
import procurement_explicit_labels as labels

PROFILE = "procurement-count-and-signed-amount-summary/v1"


def marker(contract, contract_sha, dataset):
    if parent.marker(contract, contract_sha, dataset) is None:
        return None
    return {
        "profile": PROFILE,
        "contract_sha256": contract_sha,
        "source_sha256": labels.SOURCE,
        "predecessor_bridge_sha256": hashlib.sha256(parent.BRIDGE.encode()).hexdigest(),
    }


BRIDGE = r'''
_pc_views = (
    (('类别', '笔数', '金额（元）', '说明'), {
        '已匹配订单/入库记录': ((1, 'matched'),),
        '数量差异': ((1, 'qty'),),
        '金额差异': ((1, 'amount'),),
        '未入库订单': ((1, 'missing'), (2, 'missing_amount')),
        '无对应订单的入库记录': ((1, 'orphan'), (2, 'orphan_amount')),
    }),
    (('核对项', '数值（元）', '说明'), {
        '采购订单金额合计': ((1, 'orders_amount'),),
        '入库记录金额合计': ((1, 'receipts_amount'),),
        '已匹配订单金额': ((1, 'matched_order_amount'),),
        '已匹配入库金额': ((1, 'matched_receipt_amount'),),
        '金额差异净额（入库-订单）': ((1, 'net_amount'),),
        '金额正差异合计': ((1, 'pss_amount_positive'),),
        '金额负差异合计': ((1, 'pss_amount_negative'),),
        '数量差异净额': ((1, 'pss_quantity_net'),),
        '数量正差异合计': ((1, 'pc_quantity_positive'),),
        '数量负差异合计': ((1, 'pc_quantity_negative'),),
    }),
)

_pc_previous_view = _pl_matrix_view
def _pl_matrix_view(tables, records, metrics, numeric, truth, *args):
    converted, expected, locations, audit = _pc_previous_view(tables, records, metrics, numeric, truth, *args)
    for index, (source, view) in enumerate(zip(tables, converted)):
        if source['kind'] != 'summary' or source['sheet'] != view['sheet']:
            continue
        replacements = {}
        rows = source['rows']
        for headers, keys in _pc_views:
            positions = [i for i, row in enumerate(rows) if tuple(row['values']) == headers
                         and not row.get('hidden_columns')]
            if len(positions) != 1:
                continue
            header = positions[0]
            quantity = _pss_deltas(records, numeric, truth, 'qty', 'dq')
            money = _pss_deltas(records, numeric, truth, 'amount', 'da')
            expected.update({
                'pss_quantity_net': None if quantity is None else sum(quantity, Decimal(0)),
                'pc_quantity_positive': None if quantity is None else sum((v for v in quantity if v > 0), Decimal(0)),
                'pc_quantity_negative': None if quantity is None else sum((v for v in quantity if v < 0), Decimal(0)),
                'pss_amount_positive': None if money is None else sum((v for v in money if v > 0), Decimal(0)),
                'pss_amount_negative': None if money is None else sum((v for v in money if v < 0), Decimal(0)),
            })
            next_row = rows[header]['row'] + 1
            seen = set()
            for row in rows[header + 1:]:
                values = row['values']
                if row['row'] != next_row or len(values) != len(headers) or values[0] not in keys:
                    break
                next_row += 1
                label = values[0]
                columns = keys[label]
                numbers = {i for i, value in enumerate(values) if number(value) is not None}
                if label in seen or numbers != {i for i, _ in columns}:
                    break
                seen.add(label)
                projections = []
                for column, key in columns:
                    original_hidden = row.get('hidden_columns', [])
                    hidden = [i for i, original in enumerate((0, column)) if original in original_hidden]
                    # Separate the count and amount assertions without changing their values.
                    claim_label = label if len(columns) == 1 else label + ' · ' + headers[column]
                    projections.append({**row, 'values': [_PssClaim(claim_label, key), values[column]],
                                        'hidden_columns': hidden})
                    location = source['sheet'] + '!' + get_column_letter(column + 1) + str(row['row'])
                    locations[(source['sheet'], row['row'], claim_label)] = {'value_location': location}
                    audit.append({'location': location, 'key': key, 'original_label': label,
                                  'profile': 'procurement-count-and-signed-amount-summary/v1'})
                replacements[row['row']] = projections
        converted[index] = {**view, 'rows': [item for row in view['rows']
                                            for item in replacements.get(row['row'], [row])]}
    return converted, expected, locations, audit
'''


def effective_source(manifest, original, current, prior):
    frozen = manifest.get("runtime", {}).get("procurement_count_amount_summary_profile")
    if frozen is None:
        return current, prior
    expected = marker(
        {"task_id": manifest["identity"]["task_id"], "automated_checks": original},
        manifest["digests"]["contract_sha256"], manifest["dataset"],
    )
    if (not expected or frozen != expected or (prior or {}).get("correction_id") != parent.PROFILE
            or hashlib.sha256(current.encode()).hexdigest() != (prior or {}).get("effective_source_sha256")):
        raise ValueError("PROCUREMENT_COUNT_AMOUNT_SUMMARY_PROFILE_MISMATCH")
    effective = current + BRIDGE
    return effective, {
        "schema_version": "wildclawbench.general-e2e-rule-source-correction/v1",
        "correction_id": PROFILE,
        "task_id": labels.TASK,
        "contract_sha256": manifest["digests"]["contract_sha256"],
        "original_source_sha256": labels.SOURCE,
        "effective_source_sha256": hashlib.sha256(effective.encode()).hexdigest(),
        "candidate_rewritten": False,
        "numeric_decisions_assigned": False,
        "rubric_and_weights_changed": False,
        "prior_correction": prior,
        "reason": "按原表显式表头分别提取笔数、未匹配金额及带方向小计。预期值沿用冻结数据与明细核对，模糊数字照常阻断。",
    }
