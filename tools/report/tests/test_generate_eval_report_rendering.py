import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from tools.report.scripts import generate_eval_report


def _summary(cost_usd):
    return {
        "overview": {
            "unit_count": 1,
            "total_tasks": 1,
            "average_score": 0.956,
        },
        "run_summaries": [
            {
                "run_label": "xopglm51@DeepSeek Harness",
                "average_score": 0.956,
                "total_tokens": 1234,
                "cost_usd": cost_usd,
                "error_count": 0,
                "timeout_count": 0,
                "evaluation_anomaly_count": 0,
            }
        ],
        "case_comparisons": [],
        "capability_comparison": {},
        "dimension_comparisons": {},
        "diff_matrix": [],
    }


class ReportRenderingTest(unittest.TestCase):
    def test_platform_suffix_preserves_identity_order_and_export_formatting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = generate_eval_report.UnitResult("spark", "codex", root)
            self.assertEqual(original.unit_display, "spark@codex")
            tags = ["新版系统提示词", "配置B|A", "替换 <ACode>"]
            (root / ".wcb-unit-display.json").write_text(json.dumps({"tags": tags}), encoding="utf-8")
            tagged = generate_eval_report.UnitResult("spark", "codex", root)
        self.assertEqual(tagged.unit, original.unit)
        self.assertEqual(tagged.unit_display, "spark@codex-新版系统提示词-配置B|A-替换 <ACode>")
        summary = _summary(None)
        summary["run_summaries"][0]["run_label"] = tagged.unit_display
        self.assertIn(r"配置B\|A-替换 &lt;ACode&gt;", generate_eval_report.render_markdown(summary))
        self.assertNotIn("<ACode>", generate_eval_report.render_html(summary))
        wb = Workbook()
        sheet = wb.active
        sheet.append([tagged.unit_display, tagged.unit_display + " 得分", "普通单元"])
        generate_eval_report.fit_tagged_unit_names(wb, [tagged])
        self.assertTrue(sheet["A1"].alignment.wrap_text and sheet["B1"].alignment.wrap_text)
        self.assertGreater(sheet.row_dimensions[1].height, 18)
        self.assertFalse(sheet["C1"].alignment.wrap_text)

    def test_unavailable_cost_renders_as_dash(self):
        summary = _summary(None)

        markdown = generate_eval_report.render_markdown(summary)
        html = generate_eval_report.render_html(summary)

        self.assertIn("| 1,234 | - |", markdown)
        self.assertIn("<td>1,234</td><td>-</td>", html)

    def test_available_cost_keeps_four_decimal_places(self):
        summary = _summary(1.2)

        markdown = generate_eval_report.render_markdown(summary)
        html = generate_eval_report.render_html(summary)

        self.assertIn("| 1,234 | 1.2000 |", markdown)
        self.assertIn("<td>1,234</td><td>1.2000</td>", html)


if __name__ == "__main__":
    unittest.main()
