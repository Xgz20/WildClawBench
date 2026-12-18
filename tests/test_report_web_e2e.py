from __future__ import annotations

import importlib.util
import io
import json
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "tools/report/skills/web-e2e/report-web-e2e/scripts/aggregate_web_e2e_results.py"


def load_module():
    spec = importlib.util.spec_from_file_location("aggregate_web_e2e_results", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


report_module = load_module()


def task(
    task_id: str,
    score: float,
    difficulty: str,
    *,
    execution="completed",
    evaluation="completed",
    aesthetic_score: float | None = None,
):
    aesthetic = {
        "score": aesthetic_score,
        "max_score": 100,
        "included_in_total": False,
        "status": "completed" if aesthetic_score is not None else "pending_definition",
        "primary_dimensions": {
            key: aesthetic_score for key in report_module.AESTHETIC_PRIMARY_LABELS
        } if aesthetic_score is not None else {},
        "secondary_dimensions": {
            key: "MET" for key in report_module.AESTHETIC_SECONDARY_LABELS
        } if aesthetic_score is not None else {},
        "secondary_dimension_scores": {
            key: 100 for key in report_module.AESTHETIC_SECONDARY_LABELS
        } if aesthetic_score is not None else {},
    }
    return {
        "identity": {
            "task_id": task_id,
            "task_name": task_id,
            "difficulty": difficulty,
        },
        "execution": {"status": execution, "duration_seconds": 10},
        "evaluation": {"status": evaluation},
        "usage": {"input_tokens": 80, "output_tokens": 20, "total_tokens": 100, "request_count": 2, "cost_usd": 0.1},
        "tools": {"call_count": 4, "format_accuracy": 1.0},
        "metrics": {
            "total_score": score,
            "aesthetic": aesthetic,
            "primary_dimensions": {
                "content_structure": score,
                "interaction_function": score,
                "visual_layout": score,
            },
            "secondary_dimensions": {"basic_content": score},
        },
    }


def submission(model: str, harness: str, scores: list[float], aesthetic_scores: list[float] | None = None):
    aesthetic_scores = aesthetic_scores or [None, None]
    tasks = [
        task("task-1", scores[0], "L1", aesthetic_score=aesthetic_scores[0]),
        task("task-2", scores[1], "L2", aesthetic_score=aesthetic_scores[1]),
    ]
    return {
        "schema_version": report_module.SUBMISSION_SCHEMA,
        "batch_id": "batch-1",
        "source_revision": "abc",
        "metric_profile": report_module.DETAILED_PROFILE,
        "unit": {
            "model_id": model,
            "model_display_name": model.upper(),
            "harness_id": harness,
            "harness_display_name": harness.title(),
        },
        "task_ids": ["task-1", "task-2"],
        "tasks": tasks,
    }


def artifactsbench_submission(model: str, harness: str, scores: list[float]):
    item = submission(model, harness, scores)
    item["metric_profile"] = report_module.ARTIFACTSBENCH_PROFILE
    for task_item in item["tasks"]:
        task_item["metric_profile"] = report_module.ARTIFACTSBENCH_PROFILE
        task_item["metrics"]["primary_dimensions"] = {}
        task_item["metrics"]["secondary_dimensions"] = {}
        task_item["metrics"]["aesthetic"] = {
            "score": None,
            "included_in_total": False,
            "status": "not_applicable",
            "primary_dimensions": {},
            "secondary_dimensions": {},
            "secondary_dimension_scores": {},
        }
    return item


def report_config():
    return {
        "schema_version": report_module.REPORT_CONFIG_SCHEMA,
        "batch_id": "batch-1",
        "metric_profile": report_module.DETAILED_PROFILE,
        "units": [
            {
                "model_id": "m1", "model_display_name": "模型一",
                "harness_id": "trae", "harness_display_name": "Trae Desktop",
                "reasoning_effort": "max", "order": 1,
            },
            {
                "model_id": "m1", "model_display_name": "模型一",
                "harness_id": "codex", "harness_display_name": "Codex Desktop",
                "reasoning_effort": "high", "order": 2,
            },
        ],
    }


class ReportWebE2ETest(unittest.TestCase):
    def test_new_graded_standalone_report_uses_only_scored_and_rejects_mixed_scales(self):
        from tests.test_score_web_e2e import graded_fixtures, run_finalize

        item = submission("m1", "codex", [70, 50])
        with tempfile.TemporaryDirectory() as tmp:
            for i, task_item in enumerate(item["tasks"]):
                values = graded_fixtures()
                if i:
                    values[3]["aesthetic"].update(status="not_scored", not_scored_reason="仅有加载框",
                                                  dimensions=[], defects=[], strengths=[])
                result = run_finalize(Path(tmp), values)
                self.assertEqual(result.returncode, 0, result.stderr)
                score = json.loads((Path(tmp) / "private-scoring/task_score.json").read_text(encoding="utf-8"))
                task_item["metrics"]["aesthetic"] = score["metrics"]["aesthetic"]
        data = report_module.build_report_data([item])
        unit = data["units"][0]
        self.assertEqual(unit["aesthetic_score"], 70.3)
        self.assertEqual(unit["aesthetic_sample_count"], 1)
        self.assertEqual(unit["aesthetic_hard_issue_count"], 1)
        self.assertEqual(unit["aesthetic_not_scored_count"], 1)
        self.assertEqual(unit["total_average_score"], 60)
        self.assertEqual(data["labels"]["aesthetic_secondary"], {})
        self.assertIsNone(unit["aesthetic_primary_dimensions"]["A-3"])
        markdown = report_module.render_markdown(data)
        for text in ["字体排印", "差", "主图破图", "仅有加载框", "70.3"]:
            self.assertIn(text, markdown)
        self.assertNotIn("美观度二级维度", markdown)
        with self.assertRaisesRegex(ValueError, "RUBRIC_MIXED"):
            report_module.build_report_data([item, submission("m2", "codex", [60, 40], [60, 40])])
        item["tasks"][0]["metrics"]["aesthetic"]["score"] = 100
        with self.assertRaisesRegex(ValueError, "SCORE_INVALID"):
            report_module.build_report_data([item])

    def test_3d_reports_show_taxonomy_and_native_timing_with_incomplete_scoring(self) -> None:
        data = submission("model", "codex", [59, 100])
        data["tasks"].extend([task("task-3", 0, "L3"), task("task-4", 0, "L3")])
        data["task_ids"].extend(["task-3", "task-4"])
        data["metric_profile"] = "web-3d-modeling-v1"
        for index, record in enumerate(data["tasks"]):
            record["identity"]["difficulty"] = "L3"
            record["execution"].update(agent_duration_seconds=(index + 1) * 2, duration_seconds=100)
            record["metrics"]["primary_dimensions"] = {"intent": 80, "space": 100, "visual": 100, "usability": 100}
            record["metrics"]["secondary_dimensions"] = {"modeling_and_material_craft": 100}
        data["tasks"][0]["metrics"]["core_zero_cap"] = {"weighted_score": 84, "zero_keys": ["core"], "max_score": 59}
        data["tasks"][2]["evaluation"]["status"] = "evaluation_error"
        data["tasks"][3]["execution"]["status"] = "timeout"
        report = report_module.build_report_data([data])
        self.assertEqual(list(report["labels"]["primary"].values()), [
            "题意与核心体验", "视觉表现", "空间结构", "运行与操作",
        ])
        self.assertEqual(len(report["labels"]["secondary"]), 12)
        summary = report["units"][0]
        self.assertEqual(summary["total_average_score"], 79.5)
        self.assertEqual(summary["total_agent_duration_seconds"], 20)
        self.assertEqual(summary["total_duration_seconds"], 400)
        self.assertEqual((summary["valid_score_count"], summary["evaluation_error_count"], summary["unscored_count"]), (2, 1, 1))
        markdown = report_module.render_markdown(report)
        self.assertIn("总任务耗时(s)", markdown)
        self.assertIn("封顶核心项", markdown)
        self.assertNotIn("美观度", markdown)

    def test_native_task_timing_statistics_are_independent_of_flow_timing(self):
        item = submission("test", "test", [70, 90])
        for entry, native, flow in zip(item["tasks"], [2, 8], [100, 200]):
            entry["execution"].update(agent_duration_seconds=native, duration_seconds=flow)
        data = report_module.build_report_data([item]);unit = data["units"][0]
        self.assertEqual(unit["total_agent_duration_seconds"], 10)
        self.assertEqual(unit["average_agent_duration_seconds"], 5)
        self.assertEqual(unit["agent_duration_p50_seconds"], 5)
        self.assertAlmostEqual(unit["agent_duration_p90_seconds"], 7.4)
        self.assertEqual(unit["total_duration_seconds"], 300)
        self.assertEqual(unit["average_duration_seconds"], 150)
        del item["tasks"][1]["execution"]["agent_duration_seconds"]
        unit = report_module.build_report_data([item])["units"][0]
        self.assertIsNone(unit["total_agent_duration_seconds"])
        self.assertEqual(unit["resource_metrics"]["agent_duration_seconds"]["covered_cases"], 1)
        self.assertEqual(unit["average_agent_duration_seconds"], 2)
        self.assertEqual(unit["agent_duration_p50_seconds"], 2)
        self.assertEqual(unit["agent_duration_p90_seconds"], 2)

    def test_resource_coverage_is_independent_in_both_profiles(self):
        for factory in (submission, artifactsbench_submission):
            item = factory("smoke-only", "qwenwork", [70, 90])
            for entry in item["tasks"]:
                entry["usage"] = {
                    "input_tokens": 293981, "output_tokens": 3115, "total_tokens": 297096,
                    "cache_read_input_tokens": 281792, "cache_creation_input_tokens": None,
                    "request_count": 8,
                    "collection": {"metrics": {
                        key: {"status": "observed"} for key in (
                            "input_tokens", "output_tokens", "total_tokens", "cache_read_input_tokens",
                            "request_count", "call_count", "agent_duration_seconds", "duration_seconds",
                        )
                    }},
                }
                entry["tools"]["call_count"] = 7
                entry["execution"]["duration_seconds"] = 176.849
                entry["execution"]["agent_duration_seconds"] = 108.356
            data = report_module.build_report_data([item])
            unit = data["units"][0]
            self.assertEqual(unit["total_tokens"], 594192)
            self.assertEqual(unit["total_input_tokens"], 587962)
            self.assertEqual(unit["total_cache_read_input_tokens"], 563584)
            self.assertIsNone(unit["total_cache_creation_input_tokens"])
            self.assertEqual(unit["total_requests"], 16)
            self.assertEqual(unit["tool_call_count"], 14)
            self.assertEqual(unit["total_agent_duration_seconds"], 216.712)
            self.assertIn("资源数据覆盖", report_module.render_markdown(data))
            self.assertIn("594192", report_module.render_markdown(data))
            last = item["tasks"][1]["usage"]
            last["total_tokens"] = None
            last["collection"]["metrics"]["total_tokens"] = {"status": "partial"}
            last["collection"]["known_subtotals"] = {"total_tokens": 20}
            unit = report_module.build_report_data([item])["units"][0]
            self.assertIsNone(unit["total_tokens"])
            self.assertEqual(unit["total_requests"], 16)
            self.assertEqual(unit["average_total_tokens"], 297096)
            self.assertEqual(unit["resource_metrics"]["total_tokens"]["known_subtotal"], 297116)
            self.assertEqual(unit["resource_metrics"]["total_tokens"]["covered_cases"], 1)
            self.assertEqual(unit["resource_metrics"]["total_tokens"]["partial_cases"], 1)
            self.assertIsNone(unit["resource_metrics"]["cache_creation_input_tokens"]["known_subtotal"])

    def test_invalid_or_unverified_resource_values_do_not_enter_totals(self):
        for value, status in [(0, "masked"), (123, "unverified"), (-1, "observed"), (1.5, "observed"), (float("nan"), "legacy"), (True, "observed")]:
            item = submission("test", "test", [70, 90])
            for entry in item["tasks"]:
                entry["usage"]["total_tokens"] = value
                entry["usage"]["collection"] = {"metrics": {"total_tokens": {"status": status}}}
            unit = report_module.build_report_data([item])["units"][0]
            self.assertIsNone(unit["total_tokens"])
            self.assertIsNone(unit["resource_metrics"]["total_tokens"]["known_subtotal"])

    def test_loads_zip_and_tar_gz_submissions(self) -> None:
        payload = submission("m1", "codex", [100, 50])
        encoded = json.dumps(payload).encode("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            zip_path = root / "submission.zip"
            tar_path = root / "submission.tar.gz"
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr("submission.json", encoded)
            with tarfile.open(tar_path, "w:gz") as archive:
                info = tarfile.TarInfo("submission.json")
                info.size = len(encoded)
                archive.addfile(info, io.BytesIO(encoded))
            loaded_zip = report_module.load_submission(zip_path)
            loaded_tar = report_module.load_submission(tar_path)
        self.assertEqual(loaded_zip["batch_id"], "batch-1")
        self.assertEqual(loaded_tar["unit"]["harness_id"], "codex")

    def test_builds_requested_metrics_and_markdown_sections(self) -> None:
        data = report_module.build_report_data([
            submission("m1", "codex", [100, 50]),
            submission("m1", "trae", [80, 20]),
        ], report_config())
        self.assertEqual(data["units"][0]["total_average_score"], 50.0)
        self.assertEqual(data["units"][0]["unit"], "模型一@Trae Desktop")
        self.assertEqual(data["units"][0]["reasoning_effort"], "max")
        self.assertEqual(data["units"][0]["case_count"], 2)
        self.assertEqual(data["units"][0]["total_tokens"], 200.0)
        self.assertIsNone(data["units"][0]["aesthetic_score"])
        markdown = report_module.render_markdown(data)
        for heading in ("## 结论", "## 总览", "## 难度等级", "## 一级维度", "## 二级维度"):
            self.assertIn(heading, markdown)
        self.assertIn("评测异常数", markdown)
        self.assertIn("没有可用的页面美观度结果", markdown)

    def test_artifactsbench_report_only_renders_overall_and_difficulty(self) -> None:
        config = report_config()
        config["metric_profile"] = report_module.ARTIFACTSBENCH_PROFILE
        data = report_module.build_report_data([
            artifactsbench_submission("m1", "codex", [70, 90]),
            artifactsbench_submission("m1", "trae", [60, 80]),
        ], config)
        self.assertEqual(data["metric_profile"], report_module.ARTIFACTSBENCH_PROFILE)
        self.assertEqual(data["labels"]["primary"], {})
        self.assertEqual(data["labels"]["secondary"], {})
        self.assertEqual(data["labels"]["aesthetic_primary"], {})
        self.assertIsNone(data["units"][0]["aesthetic_score"])
        markdown = report_module.render_markdown(data)
        for heading in ("## 结论", "## 总览", "## 难度等级"):
            self.assertIn(heading, markdown)
        for excluded in ("## 一级维度", "## 二级维度", "美观度总分"):
            self.assertNotIn(excluded, markdown)
        self.assertIn("原始 0–10 Criterion", markdown)

    def test_rejects_mixed_metric_profiles(self) -> None:
        with self.assertRaisesRegex(ValueError, "metric_profile 不一致"):
            report_module.build_report_data([
                submission("m1", "codex", [100, 50]),
                artifactsbench_submission("m1", "trae", [80, 20]),
            ])

    def test_rejects_report_config_profile_mismatch(self) -> None:
        config = report_config()
        config["units"] = [config["units"][1]]
        with self.assertRaisesRegex(ValueError, "metric_profile 与回传包不一致"):
            report_module.build_report_data([
                artifactsbench_submission("m1", "codex", [70, 90]),
            ], config)

    def test_loads_and_validates_report_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "batch-1.yaml"
            path.write_text(
                """schema_version: wildclawbench.web-e2e-report-config/v1
batch_id: batch-1
units:
  - model_id: m1
    model_display_name: 模型一
    harness_id: codex
    harness_display_name: Codex
    reasoning_effort: high
    order: 1
""",
                encoding="utf-8",
            )
            config = report_module.load_report_config(path)
        self.assertEqual(config["units"][0]["reasoning_effort"], "high")

    def test_aggregates_aesthetic_total_primary_and_secondary_metrics(self) -> None:
        item = submission("m1", "codex", [100, 50], [80, 60])
        item["tasks"][1]["metrics"]["aesthetic"]["secondary_dimensions"]["v-01"] = "PARTIAL"
        item["tasks"][1]["metrics"]["aesthetic"]["secondary_dimensions"]["v-02"] = "NA"
        data = report_module.build_report_data([item])
        unit = data["units"][0]
        self.assertEqual(unit["aesthetic_score"], 70.0)
        self.assertEqual(unit["aesthetic_primary_dimensions"]["render_integrity"], 70.0)
        self.assertEqual(unit["aesthetic_secondary_dimensions"]["v-01"]["met_count"], 1)
        self.assertEqual(unit["aesthetic_secondary_dimensions"]["v-01"]["partial_count"], 1)
        self.assertEqual(unit["aesthetic_secondary_dimensions"]["v-01"]["met_rate"], 50.0)
        self.assertEqual(unit["aesthetic_secondary_dimensions"]["v-01"]["score_sum"], 150)
        self.assertEqual(unit["aesthetic_secondary_dimensions"]["v-01"]["average_score"], 75.0)
        self.assertEqual(unit["aesthetic_secondary_dimensions"]["v-01"]["score_rate"], 75.0)
        self.assertEqual(unit["aesthetic_secondary_dimensions"]["v-02"]["na_count"], 1)
        self.assertEqual(unit["aesthetic_secondary_dimensions"]["v-02"]["met_rate"], 100.0)
        self.assertEqual(unit["aesthetic_secondary_dimensions"]["v-02"]["score_rate"], 100.0)
        markdown = report_module.render_markdown(data)
        self.assertIn("### 美观度一级维度", markdown)
        self.assertIn("### 美观度二级维度", markdown)
        self.assertIn("美观度总分", markdown)
        self.assertIn("v-01 完整渲染 平均分", markdown)

    def test_translates_new_secondary_dimensions_and_exposes_primary_groups(self) -> None:
        item = submission("m1", "codex", [100, 50], [80, 60])
        for task_item in item["tasks"]:
            task_item["metrics"]["secondary_dimensions"] = {
                "realtime_auto_progress": 100,
                "rule_settlement": 50,
            }
        data = report_module.build_report_data([item])
        self.assertEqual(data["labels"]["secondary"]["realtime_auto_progress"], "实时自动推进")
        self.assertEqual(data["labels"]["secondary"]["rule_settlement"], "规则结算")
        self.assertEqual(
            data["labels"]["secondary_primary"]["realtime_auto_progress"],
            "interaction_function",
        )
        self.assertEqual(
            data["labels"]["aesthetic_secondary_primary"]["p-01"],
            "layout_hierarchy",
        )
        aesthetic_keys = list(data["labels"]["aesthetic_secondary"])
        self.assertLess(aesthetic_keys.index("p-01"), aesthetic_keys.index("v-09"))
        markdown = report_module.render_markdown(data)
        self.assertIn("实时自动推进", markdown)
        self.assertIn("规则结算", markdown)
        self.assertNotIn("realtime_auto_progress", markdown)
        self.assertNotIn("rule_settlement", markdown)

    def test_excludes_non_completed_aesthetic_payloads(self) -> None:
        item = submission("m1", "codex", [100, 50], [80, 60])
        item["tasks"][1]["metrics"]["aesthetic"]["status"] = "evaluation_error"
        data = report_module.build_report_data([item])
        unit = data["units"][0]
        self.assertEqual(unit["aesthetic_score"], 80.0)
        self.assertEqual(unit["aesthetic_sample_count"], 1)
        self.assertEqual(unit["aesthetic_secondary_dimensions"]["v-01"]["met_count"], 1)
        self.assertIsNone(data["detail_rows"][1]["aesthetic_score"])

    def test_rejects_report_config_unit_mismatch(self) -> None:
        with self.assertRaisesRegex(ValueError, "范围不一致"):
            report_module.build_report_data([submission("m1", "codex", [100, 50])], report_config())

    def test_report_config_supplies_model_when_submission_omits_it(self) -> None:
        item = submission("m1", "codex", [100, 50])
        item["unit"]["model_id"] = None
        item["unit"]["model_display_name"] = None
        for task_item in item["tasks"]:
            task_item["identity"]["model"] = {"id": "", "display_name": ""}
        single_config = report_config()
        single_config["units"] = [single_config["units"][1]]
        data = report_module.build_report_data([item], single_config)
        self.assertEqual(data["units"][0]["model_id"], "m1")
        self.assertEqual(data["units"][0]["model"], "模型一")

    def test_rejects_inconsistent_task_lists(self) -> None:
        first = submission("m1", "codex", [100, 50])
        second = submission("m1", "trae", [80, 20])
        second["task_ids"] = ["task-2", "task-1"]
        with self.assertRaisesRegex(ValueError, "task_ids"):
            report_module.build_report_data([first, second])

    def test_counts_execution_and_evaluation_failures(self) -> None:
        item = submission("m1", "codex", [100, 0])
        item["tasks"][0]["execution"]["status"] = "timeout"
        item["tasks"][1]["evaluation"]["status"] = "evaluation_error"
        data = report_module.build_report_data([item])
        unit = data["units"][0]
        self.assertEqual(unit["timeout_count"], 1)
        self.assertEqual(unit["evaluation_error_count"], 1)
        self.assertEqual(unit["completed_count"], 0)

    def test_not_recorded_execution_is_normally_completed_after_scoring(self) -> None:
        item = submission("m1", "codex", [100, 50])
        for task_item in item["tasks"]:
            task_item["execution"] = {"status": "not_recorded", "duration_seconds": None}
            task_item["usage"] = {
                "input_tokens": None,
                "output_tokens": None,
                "total_tokens": None,
                "request_count": None,
                "cost_usd": None,
            }
            task_item["tools"] = {"call_count": None, "format_accuracy": None}
        data = report_module.build_report_data([item])
        unit = data["units"][0]
        self.assertEqual(unit["completed_count"], 2)
        self.assertEqual(unit["completion_rate"], 100.0)
        self.assertEqual(unit["execution_not_recorded_count"], 2)
        self.assertIsNone(unit["total_tokens"])
        self.assertEqual(unit["execution_error_count"], 0)
        self.assertEqual(unit["timeout_count"], 0)
        self.assertIn("执行错误数和超时数只反映显式记录", report_module.render_markdown(data))


if __name__ == "__main__":
    unittest.main()
