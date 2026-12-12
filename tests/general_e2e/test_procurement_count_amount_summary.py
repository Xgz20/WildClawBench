from copy import deepcopy
import unittest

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


if __name__ == "__main__":
    unittest.main()
