from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

import openpyxl

from tests.general_e2e import test_procurement_category_subtotals
from tests.general_e2e.test_local_scoring_runtime import RUNTIME


class ProcurementCountAmountSummaryTests(unittest.TestCase):
    def setUp(self):
        fixture = test_procurement_category_subtotals.ProcurementCategorySubtotalTests()
        fixture.setUp()
        self.manifest = deepcopy(fixture.manifest)
        self.source = fixture.fixture.source
        self.profile = RUNTIME.procurement_count_amount_summary
        self.manifest["runtime"]["procurement_count_amount_summary_profile"] = self.profile.marker(
            fixture.fixture.contract, RUNTIME.procurement_explicit_labels.CONTRACT, self.manifest["dataset"],
        )
        source, self.receipt = RUNTIME._effective_rule_source(self.manifest, self.source)
        self.scope = {}
        exec(source, self.scope)
        self.scope["_pc_previous_view"] = lambda tables, *_: (deepcopy(tables), {}, {}, [])

    def summary(self):
        return {"sheet": "汇总", "kind": "summary", "rows": [
            {"row": 3, "values": ["类别", "笔数", "金额（元）", "说明"]},
            {"row": 4, "values": ["已匹配订单/入库记录", 7, None, "已匹配"]},
            {"row": 5, "values": ["数量差异", 2, None, "差异明细"]},
            {"row": 6, "values": ["金额差异", 2, None, "差异明细"]},
            {"row": 7, "values": ["未入库订单", 4, 18, "未匹配订单"]},
            {"row": 8, "values": ["无对应订单的入库记录", 5, 27, "未匹配入库"]},
            {"row": 11, "values": ["核对项", "数值（元）", "说明"]},
            {"row": 12, "values": ["金额正差异合计", 99, "入库高于订单"]},
            {"row": 13, "values": ["金额负差异合计", -9, "入库低于订单"]},
            {"row": 14, "values": ["数量差异净额", 1, "入库数量减订单数量"]},
            {"row": 15, "values": ["名称无明确定义", 31, "保留由证据复核"]},
        ]}

    def view(self, table, quantity_complete=True):
        records = {"qty": [{"id": "A", "values": {"dq": 3}}, {"id": "B", "values": {"dq": -2}}],
                   "amount": [{"id": "C", "values": {"da": 8}}, {"id": "D", "values": {"da": -9}}]}
        numeric = {"categories": {"qty": {"direction": 1}, "amount": {"direction": 1}}}
        truth = {"qty": ["A", "B"] if quantity_complete else ["A", "B", "E"], "amount": ["C", "D"]}
        return self.scope["_pl_matrix_view"]([table], records, {}, numeric, truth)

    def test_keeps_candidate_values_and_checks_derived_subtotals(self):
        original = self.summary()
        snapshot = deepcopy(original)
        tables, expected, locations, audit = self.view(original)
        self.assertEqual(original, snapshot)
        rows = tables[0]["rows"]
        missing = [row for row in rows if row["row"] == 7]
        self.assertEqual([row["values"][1] for row in missing], [4, 18])
        self.assertEqual(locations[("汇总", 7, "未入库订单 · 金额（元）")]["value_location"], "汇总!C7")
        self.assertEqual(expected["pss_amount_positive"], 8)
        self.assertEqual(expected["pss_amount_negative"], -9)
        self.assertEqual(expected["pss_quantity_net"], 1)
        self.assertEqual(next(row for row in rows if row["row"] == 12)["values"][1], 99)
        self.assertEqual(next(row for row in rows if row["row"] == 15)["values"], snapshot["rows"][-1]["values"])
        self.assertTrue(audit)
        self.assertEqual(self.receipt["correction_id"], self.profile.PROFILE)
        self.assertFalse(self.receipt["rubric_and_weights_changed"])

    def test_incomplete_population_and_ambiguous_header_fail_closed(self):
        original = self.summary()
        original["rows"][4]["hidden_columns"] = [2]
        rows, expected, _, _ = self.view(original, quantity_complete=False)
        self.assertIsNone(expected["pss_quantity_net"])
        missing_amount = [row for row in rows[0]["rows"] if row["row"] == 7][1]
        self.assertEqual(missing_amount["hidden_columns"], [1])
        original["rows"][0]["values"][2] = "金额"
        rows, _, locations, _ = self.view(original)
        self.assertEqual([row for row in rows[0]["rows"] if row["row"] == 7], [original["rows"][4]])
        self.assertNotIn(("汇总", 7, "未入库订单 · 金额（元）"), locations)

    def test_explicit_summary_repair_is_bound_to_original_source_and_retains_prior_receipt(self):
        contract = {"task_id": self.manifest["identity"]["task_id"], "automated_checks": self.source}
        manifest = deepcopy(self.manifest)
        manifest["runtime"].update(RUNTIME.shared_source_repairs.table_binding(contract))
        fixed, receipt = RUNTIME._effective_rule_source(manifest, self.source)
        scope = {}
        exec(fixed, scope)
        self.assertEqual(receipt["prior_correction"], self.receipt)
        self.assertEqual(scope["summary_key"]("无对应订单的入库金额合计（未匹配金额二）"), "orphan_amount")
        self.assertEqual(scope["summary_key"]("未匹配金额合计"), "unmatched_total")
        self.assertIsNone(scope["summary_key"]("不明确的合计"))
        manifest["runtime"]["office_table_reading"]["source_sha256"] = "0" * 64
        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "OFFICE_TABLE_READING_PROFILE_MISMATCH"):
            RUNTIME._effective_rule_source(manifest, self.source)

    def test_delta_columns_keep_real_locations_and_flag_incorrect_scope_and_amount(self):
        contract = {"task_id": self.manifest["identity"]["task_id"], "automated_checks": self.source}
        self.manifest["runtime"].update(RUNTIME.shared_source_repairs.table_binding(contract))
        code, _ = RUNTIME._effective_rule_source(self.manifest, self.source)
        scope = {}
        exec(code, scope)
        scope["_pl_matrix_view"] = lambda tables, *_: (tables, {}, {}, [])
        table = {"kind": "summary", "sheet": "汇总", "rows": [
            {"row": 1, "values": ["核对类别", "笔数", "数量差额合计\n(入库-订单)", "金额差额合计\n(入库-订单)", "金额合计口径", "金额合计"]},
            {"row": 2, "values": ["采购订单与入库记录完全一致", 1, None, 0, "订单金额=入库金额", 0]},
            {"row": 3, "values": ["金额差异", 1, None, 777, "订单金额与入库金额之差", -9]},
            {"row": 4, "values": ["无对应订单的入库记录", 1, None, None, "入库金额", 8]},
            {"row": 5, "values": ["核对范围合计", 4]},
        ]}
        records = {"qty": [], "missing": [], "amount": [{"id": "A", "values": {"da": -9}}],
                   "orphan": [{"id": "B", "values": {"ra": 8}}]}
        truth = {key: {row["id"] for row in values} for key, values in records.items()}
        numeric = {"categories": {"qty": {"direction": 1}, "amount": {"direction": 1}}}
        metrics = {"orders": 2, "receipts": 3, "orders_amount": 30, "receipts_amount": 29}
        result = scope["summary_diagnostics"]([table], records, metrics, numeric, truth)
        self.assertEqual(result["unrecognized_numeric_rows"], [])
        self.assertFalse(any(c["row"] == 1 for c in result["claims"]))
        self.assertEqual([c["value_location"] for c in result["claims"] if not c["matches"]],
                         ["汇总!D3", "汇总!B5"])

    def test_directional_summary_uses_submitted_deltas_and_replays_old_binding(self):
        contract = {"task_id": self.manifest["identity"]["task_id"], "automated_checks": self.source}
        manifest = deepcopy(self.manifest)
        manifest["runtime"].update(RUNTIME.shared_source_repairs.table_binding(contract))
        code, receipt = RUNTIME._effective_rule_source(manifest, self.source)
        self.assertEqual(receipt["correction_id"], "cli-procurement-explicit-summary-labels/v5")
        scope = {}
        exec(code, scope)
        scope["_pl_matrix_view"] = lambda tables, *_: (tables, {}, {}, [])
        summary = {"kind": "summary", "sheet": "汇总", "rows": [
            {"row": 1, "values": ["少入库数量合计", 3]},
            {"row": 2, "values": ["多入库数量合计", 5]},
            {"row": 3, "values": ["订单金额高于入库金额合计", 99]},
            {"row": 4, "values": ["入库金额高于订单金额合计", 8]},
            {"row": 5, "values": ["未入库订单数量合计", 11]},
            {"row": 6, "values": ["未知小计", 12]},
        ]}
        records = {"qty": [{"id": "A", "values": {"dq": 3}}, {"id": "B", "values": {"dq": -5}}],
                   "amount": [{"id": "A", "values": {"da": -9}}, {"id": "B", "values": {"da": 8}}],
                   "missing": [{"id": "C", "values": {"oq": 11, "oa": 12}}], "orphan": []}
        numeric = {"categories": {"qty": {"direction": -1}, "amount": {"direction": 1}}}
        truth = {key: {row["id"] for row in values} for key, values in records.items()}
        metrics = {"orders": 3, "receipts": 2, "orders_amount": 30, "receipts_amount": 17}
        result = scope["summary_diagnostics"]([summary], records, metrics, numeric, truth)
        self.assertEqual([c["matches"] for c in result["claims"]], [True, True, False, True, True])
        self.assertEqual(result["unrecognized_numeric_rows"][0]["row"], 6)
        truth["missing"].add("D")
        result = scope["summary_diagnostics"]([summary], records, metrics, numeric, truth)
        self.assertIsNone(result["claims"][-1]["matches"])
        manifest["runtime"]["office_table_reading"]["profile"] = "cli-procurement-explicit-summary-labels/v4"
        v4, receipt = RUNTIME._effective_rule_source(manifest, self.source)
        self.assertNotIn("_comparison_labels", v4)
        self.assertEqual(receipt["correction_id"], "cli-procurement-explicit-summary-labels/v4")
        manifest["runtime"]["office_table_reading"]["profile"] = "cli-procurement-explicit-summary-labels/v3"
        previous, _ = RUNTIME._effective_rule_source(manifest, self.source)
        self.assertIn("amount_short_total", previous)
        self.assertNotIn("delta_table", previous)
        manifest["runtime"]["office_table_reading"]["profile"] = "cli-procurement-explicit-summary-labels/v2"
        legacy, receipt = RUNTIME._effective_rule_source(manifest, self.source)
        self.assertNotIn("amount_short_total", legacy)
        self.assertEqual(receipt["correction_id"], "cli-procurement-explicit-summary-labels/v2")

    def test_signed_totals_compare_actual_claims_in_the_declared_direction(self):
        contract = {"task_id": self.manifest["identity"]["task_id"], "automated_checks": self.source}
        self.manifest["runtime"].update(RUNTIME.shared_source_repairs.table_binding(contract))
        code, _ = RUNTIME._effective_rule_source(self.manifest, self.source)
        scope = {}
        exec(code, scope)
        scope["_pl_matrix_view"] = lambda tables, *_: (tables, {}, {}, [])
        pairs = [("订单>入库 数量合计", 4), ("订单<入库 数量合计", -7),
                 ("数量差额绝对值合计", 11), ("订单金额>入库金额 金额合计", -50),
                 ("订单金额<入库金额 金额合计", -22), ("全部订单 - 全部入库（含未匹配）", 9),
                 ("未说明口径的合计", 100)]
        table = {"kind": "summary", "sheet": "汇总", "rows": [
            {"row": n, "values": list(row)} for n, row in enumerate(pairs, 1)]}
        records = {"qty": [{"id": "A", "values": {"dq": 4}}, {"id": "B", "values": {"dq": -7}}],
                   "amount": [{"id": "A", "values": {"da": -50}}, {"id": "B", "values": {"da": 22}}],
                   "missing": [], "orphan": []}
        truth = {k: {r["id"] for r in v} for k, v in records.items()}
        numeric = {"categories": {"qty": {"direction": -1}, "amount": {"direction": 1}}}
        metrics = {"orders": 2, "receipts": 2, "orders_amount": 90, "receipts_amount": 81}
        result = scope["summary_diagnostics"]([table], records, metrics, numeric, truth)
        self.assertEqual([c["matches"] for c in result["claims"]], [True, True, True, True, False, True])
        self.assertEqual(result["claims"][4]["value_location"], "汇总!B5")
        self.assertEqual([row["row"] for row in result["unrecognized_numeric_rows"]], [7])

    def test_symbolic_note_is_retained_and_numeric_or_unrelated_formula_still_blocks(self):
        contract = {"task_id": self.manifest["identity"]["task_id"], "automated_checks": self.source}
        self.manifest["runtime"].update(RUNTIME.shared_source_repairs.table_binding(contract))
        code, _ = RUNTIME._effective_rule_source(self.manifest, self.source)
        scope = {}
        exec(code, scope)
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "汇总"
        note = "=匹配订单金额-匹配入库金额"
        sheet.append(["匹配部分金额差额合计", 103, note])
        sheet.append(["匹配部分金额差额合计", note])
        sheet.append(["匹配部分金额差额合计", 12, "=UNKNOWN(1)"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.xlsx"
            workbook.save(path)
            workbook.close()
            before = path.read_bytes()
            tables, unresolved = scope["scan_workbook"](path)
            self.assertEqual(unresolved, ["汇总!B2", "汇总!C3"])
            self.assertEqual(tables[0]["annotation_formula_errors"][0]["formula"], note)
            self.assertEqual(tables[0]["rows"][0]["values"][1], 103)
            self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
