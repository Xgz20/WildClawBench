from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest

from tests.general_e2e.test_report_general_e2e import REPORT, Fixture, write_json, sha256

VIEWS = REPORT.report_views
CASES = REPORT.report_case_views


class GeneralReportViewsTests(unittest.TestCase):
    def test_model_identity_counts_undispatched_failures_without_inventing_an_actual_model(self):
        good={'model':{'actual_id':'spark','verification_status':'verified'},'execution_phase':'COMPLETED','execution_status':'completed'}
        pending={'model':{'actual_id':None,'verification_status':'unavailable'},'execution_phase':'FAILED',
                 'execution_status':'infrastructure_error','lineage':{'execution_not_dispatched':True}}
        rows=[copy.deepcopy(good),copy.deepcopy(pending)];before=copy.deepcopy(rows)
        self.assertEqual(VIEWS.verified_model_scope(rows),({'spark'},True,1,1))
        self.assertEqual(rows,before)
        self.assertEqual(VIEWS.verified_model_scope([pending]),(set(),False,0,1))
        rows[1]['execution_phase']='COMPLETED'
        self.assertEqual(VIEWS.verified_model_scope(rows),({'spark'},False,2,0))

    def test_equal_score_counts_with_different_task_ids_do_not_establish_common_scope(self):
        tasks = [{"unit_id": unit, "task_id": task, "score_status": status}
                 for unit, task, status in [("a", "one", "valid"), ("a", "two", "unscored"),
                                             ("b", "one", "evaluation_error"), ("b", "two", "valid")]]
        before = copy.deepcopy(tasks)
        coverage = VIEWS.scoring_coverage(tasks, {"a": "A", "b": "B"})
        self.assertFalse(coverage["valid_task_sets_identical"])
        self.assertEqual([coverage[key] for key in ["task_run_count", "valid_score_count", "evaluation_error_count", "unscored_count"]], [4, 2, 1, 1])
        self.assertIn("不同有效题目子集", coverage["note"])
        self.assertEqual(tasks, before)
        tasks[2]["score_status"] = "valid"
        tasks[3]["score_status"] = "unscored"
        self.assertTrue(VIEWS.scoring_coverage(tasks, {"a": "A", "b": "B"})["valid_task_sets_identical"])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.fixture = Fixture(self.root)
        self.data = REPORT.aggregate(REPORT.validate_batch_inputs(self.fixture.batch), "2026-09-21T00:00:00Z")
        self.references = VIEWS.load_references()

    def tearDown(self):
        self.temp.cleanup()

    def test_task_timing_uses_native_duration_for_all_frozen_runs_and_linear_percentiles(self):
        for row, value in zip(self.data["tasks"], [1, 2, 3, 100]):
            row["resource"]["agent_duration_seconds"].update(value=value, known_subtotal=value, complete=True, status="observed")
            row["resource"]["duration_seconds"].update(value=1000, known_subtotal=1000, complete=True, status="observed")
        self.data["units"][0]["resources"] = REPORT.resource_summary(self.data["tasks"])
        view = VIEWS.build_views(self.data, self.references)["tables"]["效率对比"]
        timing = view["timing_table"]
        self.assertEqual(timing["headers"], ["模型@Harness", "总任务耗时(s)", "总模型耗时(s)", "总模型耗时占比", "平均任务耗时(s)", "任务耗时中位数/P50(s)", "任务耗时P90(s)", "平均模型耗时(s)", "模型耗时P50(s)", "模型耗时P90(s)"])
        self.assertEqual([timing["rows"][0][i] for i in [1, 4, 5]], [106, 26.5, 2.5])
        self.assertAlmostEqual(timing["rows"][0][6], 70.9)
        self.assertEqual(timing["metric_field"], "agent_duration_seconds")
        self.assertGreater(timing["header_row"], len(view["rows"]) + 1)
        self.assertEqual(len(self.data["tasks"]), 4)  # Includes evaluation_error and unscored runs.
        self.data["units"][0]["resources"]["agent_duration_seconds"]["total"] = 105
        with self.assertRaisesRegex(ValueError, "TASK_TIMING_TOTAL_MISMATCH"):
            VIEWS.build_views(self.data, self.references)

    def test_task_timing_preserves_partial_subtotals_and_never_falls_back_to_flow(self):
        for row in self.data["tasks"]:
            row["resource"]["agent_duration_seconds"].update(value=None, known_subtotal=None, complete=False, status="unavailable")
            row["resource"]["duration_seconds"].update(value=1000, complete=True, status="observed")
        self.data["units"][0]["resources"] = REPORT.resource_summary(self.data["tasks"])
        view = VIEWS.build_views(self.data, self.references)["tables"]["效率对比"]["timing_table"]
        self.assertEqual(view["rows"][0][1:], [None] * 9)
        self.data["tasks"][0]["resource"]["agent_duration_seconds"].update(value=0, known_subtotal=0, complete=True, status="observed")
        self.data["tasks"][1]["resource"]["agent_duration_seconds"].update(known_subtotal=10, status="partial")
        self.data["units"][0]["resources"] = REPORT.resource_summary(self.data["tasks"])
        view = VIEWS.build_views(self.data, self.references)["tables"]["效率对比"]["timing_table"]
        self.assertEqual(view["rows"][0][1:], [10, None, None, 0, 0, 0, None, None, None])
        self.assertEqual(view["cell_annotations"]["0:4"]["status"], "partial")
        self.assertEqual(view["cell_annotations"]["0:5"]["sample_count"], 1)
        self.assertEqual(view["cell_annotations"]["0:5"]["status"], "partial")
        self.assertEqual(view["coverage_table"]["rows"][0][2], '1/4')
        for row in self.data["tasks"]:
            row["resource"]["agent_duration_seconds"].update(value=0, known_subtotal=0, complete=True, status="observed")
        self.data["units"][0]["resources"] = REPORT.resource_summary(self.data["tasks"])
        self.assertEqual(VIEWS.build_views(self.data, self.references)["tables"]["效率对比"]["timing_table"]["rows"][0][1:], [0, None, None, 0, 0, 0, None, None, None])

    def test_partial_distribution_uses_only_complete_task_records_including_failures(self):
        for row, value in zip(self.data['tasks'], [0, 2, 4, 100]):
            row['resource']['agent_duration_seconds'].update(value=value, known_subtotal=value,
                complete=True, status='observed')
            row['resource']['total_tokens'].update(value=value, known_subtotal=value,
                complete=True, status='observed')
        # A failed task with a real counter remains a distribution sample.
        self.data['tasks'][0]['execution_status'] = 'candidate_error'
        for field in ('total_tokens', 'agent_duration_seconds'):
            self.data['tasks'][3]['resource'][field].update(value=None, known_subtotal=100,
                complete=False, status='partial')
        self.data['units'][0]['resources'] = REPORT.resource_summary(self.data['tasks'])
        view = VIEWS.build_views(self.data, self.references)['tables']['效率对比']
        self.assertEqual(view['headers'][2:5], ['平均 Token', '中位数Token', '输入 Token（含缓存）'])
        self.assertEqual(view['rows'][0][3], 2)
        self.assertEqual(view['cell_annotations']['0:3']['sample_count'], 3)
        self.assertEqual(view['cell_annotations']['0:3']['status'], 'partial')
        self.assertEqual(view['coverage_table']['rows'][0][3], '3/4')
        timing = view['timing_table']
        self.assertEqual(timing['rows'][0][5], 2)
        self.assertAlmostEqual(timing['rows'][0][6], 3.6)
        self.assertEqual(timing['cell_annotations']['0:6']['sample_count'], 3)

    def test_distribution_samples_do_not_admit_invalid_counters_or_partial_subtotals(self):
        rows = [{'resource': {'metric': {'complete': complete, 'value': value, 'known_subtotal': 999}}}
                for complete, value in [(True, 0), (True, 10), (True, float('nan')), (True, float('inf')),
                                        (True, -1), (True, True), (False, 20), (True, None)]]
        self.assertEqual(VIEWS.distribution_samples(rows, 'metric'), [0, 10])
        self.assertEqual(VIEWS.distribution_cell([], 8, .5, 'metric')['value'], None)
        cell = VIEWS.distribution_cell([0, 10], 8, .5, 'metric')
        self.assertEqual((cell['value'], cell['denominator'], cell['total_cases']), (5, 2, 8))

    def test_overview_has_requested_columns_and_valid_score_denominator(self):
        tables = self.data["presentation"]["tables"]
        self.assertEqual(list(tables)[:2], ["总览", "效率对比"])
        persisted = json.loads(REPORT.pretty_json_bytes(self.data))
        self.assertEqual(persisted["presentation"]["sheet_order"][:2], ["总览", "效率对比"])
        markdown = REPORT.render_markdown(persisted)
        self.assertLess(markdown.index("## 总览"), markdown.index("## 效率对比"))
        self.assertLess(markdown.index("## 效率对比"), markdown.index("## Agent能力对比"))
        overview = tables["总览"]
        values = dict(zip(overview["headers"], overview["rows"][0]))
        self.assertEqual(values["总平均分"], 40)
        self.assertEqual(values["有效评分数"], 2)
        self.assertEqual(values["用例数"], 4)
        self.assertEqual(values["正常完成数"], 4)
        for key in ("总成本(USD)", "超时数", "格式准确率", "执行成功率", "不确定占比"):
            self.assertNotIn(key, overview["headers"])
        self.assertIn("总任务耗时(s)", values)
        self.assertIn("流程耗时(s)", values)
        request = overview["headers"].index("总请求数")
        self.assertEqual(overview["headers"][request + 1], "工具调用数")

    def test_reconnects_are_counted_per_round_independently_of_token_coverage(self):
        tasks = self.data['tasks']
        for row, attempts in zip(tasks, [0, 1, 3, 0]):
            row['resource']['request_count']['reconnect_count'] = attempts
        view = VIEWS.build_views(self.data, self.references)['tables']['效率对比']
        coverage = view['coverage_table']
        self.assertEqual(coverage['headers'][-1], '发生重连的轮次')
        self.assertEqual(coverage['rows'][0][-1], '2/4')
        self.assertEqual(view['cell_annotations'], self.data['presentation']['tables']['效率对比']['cell_annotations'])

    def test_token_sort_keeps_missing_last_zero_first_and_unit_annotations_aligned(self):
        rows = [["missing", None], ["big", 100], ["tie-b", 20], ["partial", 10], ["zero", 0], ["tie-a", 20]]
        view = {
            "rows": rows,
            "cell_annotations": {f"{i}:1": {"unit": row[0], "status": "partial" if row[0] == "partial" else "complete"}
                                 for i, row in enumerate(rows)},
            "coverage_table": {"rows": [[row[0], "1/2" if row[0] == "partial" else "2/2"] for row in rows]},
            "timing_table": {"rows": [["big", 1], ["zero", 100]]},
        }
        VIEWS.attach_token_comparison(view)
        self.assertEqual([row[0] for row in view["rows"]], ["zero", "tie-a", "tie-b", "big", "partial", "missing"])
        self.assertEqual([row[0] for row in view["coverage_table"]["rows"]], [row[0] for row in view["rows"]])
        for i, row in enumerate(view["rows"]):
            self.assertEqual(view["cell_annotations"][f"{i}:1"]["unit"], row[0])
        self.assertEqual(view["cell_annotations"]["4:1"]["status"], "partial")
        self.assertEqual(view["coverage_table"]["rows"][4], ["partial", "1/2"])
        self.assertEqual(view["timing_table"]["rows"], [["big", 1], ["zero", 100]])
        once = copy.deepcopy(view)
        VIEWS.attach_token_comparison(view)
        self.assertEqual(view, once)

    def test_efficiency_uses_total_denominator_and_distinguishes_cache_write_zero(self):
        def set_metric(key, value):
            for task in self.data["tasks"]:
                task["resource"][key].update(value=None if value is None else value / len(self.data["tasks"]),
                    known_subtotal=None, status="unavailable" if value is None else "observed", complete=value is not None,
                    coverage={"known": 0 if value is None else 1, "total": 1, "unit": "response"})
            self.data["units"][0]["resources"] = REPORT.resource_summary(self.data["tasks"])
        for key, value in {"total_tokens": 440, "input_tokens": 400, "output_tokens": 40,
                           "cache_read_input_tokens": 300, "cache_creation_input_tokens": 0}.items():
            set_metric(key, value)
        table = VIEWS.build_views(self.data, self.references)["tables"]["效率对比"]
        self.assertEqual(table["rows"][0][1:], [440, 110, 110, 400, 100, 300, 0, 40, .75])
        set_metric("cache_creation_input_tokens", 20)
        row = VIEWS.build_views(self.data, self.references)["tables"]["效率对比"]["rows"][0]
        self.assertEqual(row[5:9], [80, 300, 20, 40])
        self.assertEqual(sum(row[5:9]), row[1])
        set_metric("total_tokens", None)
        set_metric("cache_creation_input_tokens", None)
        set_metric("input_tokens", 0)
        set_metric("cache_read_input_tokens", 0)
        row = VIEWS.build_views(self.data, self.references)["tables"]["效率对比"]["rows"][0]
        self.assertEqual(row[1:3], [None, None])
        self.assertIsNone(row[3])
        self.assertIsNone(row[5])
        self.assertIsNone(row[7])
        self.assertIsNone(row[9])
        set_metric("cache_read_input_tokens", 1)
        with self.assertRaisesRegex(ValueError, "CACHE_EXCEEDS_INPUT"):
            VIEWS.build_views(self.data, self.references)
        set_metric("input_tokens", 10)
        set_metric("cache_read_input_tokens", 6)
        set_metric("cache_creation_input_tokens", 5)
        with self.assertRaisesRegex(ValueError, "CACHE_EXCEEDS_INPUT"):
            VIEWS.build_views(self.data, self.references)

    def test_capabilities_average_within_task_then_between_tasks_and_keep_missing(self):
        mapping = {"a": {"x": ["code_generation"], "y": ["code_generation"]},
                   "b": {"x": ["code_generation"]}, "c": {"x": ["code_generation"]}}
        rows = [{"task_id": "a", "score_status": "valid", "checkpoints": {"values": {"x": 0, "y": 1}}},
                {"task_id": "b", "score_status": "valid", "checkpoints": {"values": {"x": 1}}},
                {"task_id": "c", "score_status": "evaluation_error", "checkpoints": {"values": {"x": 0}}}]
        result = VIEWS.capability_scores(rows, mapping)
        self.assertEqual(result["code_generation"], {"score": .75, "known": 2, "total": 3})
        self.assertEqual(result["tool_use"], {"score": None, "known": 0, "total": 0})
        del rows[0]["checkpoints"]["values"]["y"]
        self.assertEqual(VIEWS.capability_scores(rows, mapping)["code_generation"], {"score": 1, "known": 1, "total": 3})

    def test_mixed_product_five_and_frozen_hard_seven_dimensions_keep_separate_coverage(self):
        template = copy.deepcopy(next(row for row in self.data["tasks"] if row["score_status"] == "valid"))
        categories = [
            ("office_documents", "冻结文档与办公交付"), ("data_analysis", "冻结数据分析与表格建模"),
            ("research_verification", "冻结研究检索与证据核验"), ("file_operations", "冻结文件与本地资源管理"),
            ("software_engineering", "冻结软件工程与故障修复"), ("planning_coordination", "冻结规划决策与项目协作"),
            ("content_operations", "冻结内容创作与运营"),
        ]
        hard = []
        for index, ((category, label), dimension) in enumerate(zip(categories, VIEWS.CAPABILITIES)):
            row = copy.deepcopy(template)
            row.update(task_id=f"general_hard_{category}_task_001_example", category=category,
                       score_status="valid", total_score=1., task_name=label)
            contract = {"schema_version": "wildclawbench.dataset-report-contract/v1", "series_id": "general-hard",
                        "category": category, "category_name": label, "category_order": index,
                        "checkpoint_capabilities": {"automated.evidence": [dimension]}}
            row["task_definition"] = {"status": "complete", "task_id": row["task_id"],
                "task_sha256": str(index + 1) * 64, "contract_sha256": "a" * 64, "dataset_report": contract}
            row["checkpoints"] = {"values": {} if index == 1 else {"automated.evidence": (index + 1) / 10}}
            hard.append(row)
        product = copy.deepcopy(template)
        product.update(task_id="product_task", category="02_Office", score_status="evaluation_error", total_score=None)
        product["checkpoints"] = {"values": {"overall_score": 1.}, "capability_values": {"llm_judge.first": .2, "llm_judge.second": 1.},
            "independent_capability_eligible": True, "independent_capabilities": {
                "profile": "independent-business-capability/v2",
                "criteria": [{"key": key, "dimension": "tool_invocation", "score": value, "status": "judged"}
                             for key, value in [("first", .2), ("second", 1.)]],
                "dimensions": {"tool_invocation": {"score": .8}}}}
        baseline = copy.deepcopy(template)
        baseline.update(task_id="baseline_task", category="01_Productivity_Flow", total_score=.5)
        baseline["checkpoints"] = {"values": {"automated.code": .25}}
        unknown = copy.deepcopy(template)
        unknown.update(task_id="unknown_task", category="unregistered", total_score=.99)
        unknown["checkpoints"] = {"values": {"overall_score": .99}}
        self.data["tasks"] = [unknown, product, baseline, *reversed(hard)]
        unit = self.data["units"][0]
        unit["score"] = REPORT.score_summary(self.data["tasks"])
        unit["resources"] = REPORT.resource_summary(self.data["tasks"])
        references = {**self.references,
            "capabilities": {"baseline_task": {"automated.code": ["code_generation"]}},
            "capabilities5": {"product_task": {"llm_judge.first": ["tool_invocation"], "llm_judge.second": ["tool_invocation"]}}}
        original = copy.deepcopy((self.data, references))
        view = VIEWS.build_views(self.data, references)
        unit_id = unit["unit_id"]
        self.assertEqual(view["capability_profile"], "legacy7")
        self.assertEqual(view["tables"]["Agent能力对比"]["headers"][2:], list(VIEWS.CAPABILITIES.values()))
        self.assertEqual(view["tables"]["Agent五维能力对比"]["headers"][1:], list(VIEWS.CAPABILITIES5.values()))
        self.assertEqual(view["capability_coverage"][unit_id]["code_generation"], {"score": .175, "known": 2, "total": 2})
        self.assertEqual(view["capability_coverage"][unit_id]["tool_use"], {"score": None, "known": 0, "total": 1})
        self.assertEqual(view["capability_coverage5"][unit_id]["tool_invocation"], {"score": .8, "known": 1, "total": 1})
        self.assertEqual(view["capability_coverage5"][unit_id]["state_awareness"], {"score": None, "known": 0, "total": 0})
        self.assertEqual(view["score_coverage"]["valid_score_count"], 9)
        self.assertEqual(view["score_coverage"]["evaluation_error_count"], 1)
        self.assertEqual(len(view["dataset_reference_sources"]), 7)
        self.assertEqual(view["tables"]["分类对比"]["headers"][2:9], [label + "平均分(1例)" for _, label in categories])
        self.assertEqual([row[0] for row in view["case_comparison"]["rows"][:7]], [label for _, label in categories])
        for detail in view["score_details"].values():
            self.assertEqual([row[0] for row in detail["rows"][:7]], [label for _, label in categories])
        self.assertEqual(view["resource_display"][unit_id]["average_tokens"]["denominator"], 10)
        self.assertEqual((self.data, references), original)

    def test_product_only_keeps_five_dimension_nulls_without_using_task_total(self):
        row = copy.deepcopy(self.data["tasks"][0])
        row.update(task_id="product_only", score_status="valid", total_score=1.)
        row["checkpoints"] = {"values": {"overall_score": 1., "llm_judge.intent": 0.}}
        self.data["tasks"] = [row]
        self.data["units"][0]["score"] = REPORT.score_summary([row])
        self.data["units"][0]["resources"] = REPORT.resource_summary([row])
        references = {**self.references, "capabilities": {}, "capabilities5": {"product_only": {
            "llm_judge.intent": ["intent_understanding"], "llm_judge.missing": ["state_awareness"]}}}
        view = VIEWS.build_views(self.data, references)
        self.assertEqual(view["capability_profile"], "general5")
        self.assertEqual(view["tables"]["Agent能力对比"]["headers"][2:], list(VIEWS.CAPABILITIES5.values()))
        self.assertNotIn("Agent五维能力对比", view["tables"])
        coverage = view["capability_coverage"][row["unit_id"]]
        self.assertEqual(coverage["intent_understanding"], {"score": 0., "known": 1, "total": 1})
        self.assertEqual(coverage["state_awareness"], {"score": None, "known": 0, "total": 1})

    def test_capability_rounds_keep_task_denominator_and_ignore_missing_evidence(self):
        def run(task, value, status="valid"):
            return {"task_id": task, "score_status": status, "total_score": 1.,
                    "checkpoints": {"values": {} if value is None else {"automated.evidence": value}}}
        mapping = {task: {"automated.evidence": ["retrieval_verification"]} for task in ["a", "b", "c"]}
        rows = [{"task_id": "a", "rounds": [run("a", 0.), run("a", 1.)]},
                {"task_id": "b", "rounds": [run("b", .25), run("b", None)]},
                {"task_id": "c", "rounds": [run("c", 1., "evaluation_error")]}, run("unmapped", 1.)]
        result = VIEWS.capability_scores(rows, mapping)
        self.assertEqual(result["retrieval_verification"], {"score": .375, "known": 2, "total": 3})
        self.assertEqual(result["code_generation"], {"score": None, "known": 0, "total": 0})

    def test_hybrid_rule_and_semantic_checkpoints_are_bound_to_frozen_evidence(self):
        path = self.root / "rules.json"
        write_json(path, {"status": "completed", "score": .8, "raw_scores": {"first": .6, "second": 1}})
        score = {"result": {"valid": True, "total_score": .7}, "components": {"semantics": {"status": "completed"}},
                 "evaluation": {"criteria": [
                     {"key": "automated_component", "score": .8, "evidence": [{"type": "rule_result", "path": "rules.json", "sha256": sha256(path)}]},
                     {"key": "wording", "status": "judged", "score": .5}]}}
        result = VIEWS.checkpoints(score, self.root / "score.json", REPORT.resolve_file, sha256)
        self.assertEqual(result["values"], {"automated.first": .6, "automated.second": 1, "llm_judge.wording": .5, "overall_score": .7})
        path.write_text(path.read_text() + " ")
        with self.assertRaisesRegex(ValueError, "RULE_RESULT_DRIFT"):
            VIEWS.checkpoints(score, self.root / "score.json", REPORT.resolve_file, sha256)

    def test_tool_count_deduplicates_ids_without_claiming_success_and_checks_identity(self):
        identity = {"batch_id": "batch", "unit_id": "unit", "task_id": "task", "attempt_id": "attempt"}
        events = [{"identity": identity, "type": "tool_call", "tool": {"call_id": "one", "name": "Bash"}},
                  {"identity": identity, "type": "tool_result", "tool": {"call_id": "one", "status": "completed",
                   "result": "Exit Code: 2\u0085details\u2028line\u2029paragraph"}}]
        events.append(copy.deepcopy(events[0]))
        transcript = self.root / "transcript.jsonl"
        transcript.write_bytes("\r\n".join(json.dumps(row, ensure_ascii=False) for row in events).encode())
        index = {"identity": identity, "completeness": {"status": "complete"},
                 "transcript": {"path": transcript.name, "sha256": sha256(transcript), "size": transcript.stat().st_size}}
        write_json(self.root / "index.json", index)
        execution = {"identity": identity, "evidence": {"trace_index_path": "index.json"}}
        result = VIEWS.trace_tools(self.root, execution, REPORT.resolve_file, sha256)
        self.assertEqual(result["by_tool"], {"Bash": 1})
        self.assertEqual(result["total"], 1)
        self.assertNotIn("success", result)
        events[0]["identity"] = {**identity, "task_id": "other"}
        transcript.write_text("\n".join(json.dumps(row) for row in events))
        index["transcript"].update(sha256=sha256(transcript), size=transcript.stat().st_size)
        write_json(self.root / "index.json", index)
        with self.assertRaisesRegex(ValueError, "TRANSCRIPT_IDENTITY_MISMATCH"):
            VIEWS.trace_tools(self.root, execution, REPORT.resolve_file, sha256)

    def test_harness_execution_error_counts_native_interruption_and_candidate_error(self):
        row = {"harness": {"id": "astronstudio"}, "execution_status": "cancelled",
               "execution_error": {"code": "ASTRONSTUDIO_TURN_INTERRUPTED"}}
        self.assertTrue(VIEWS.harness_execution_error(row))
        self.assertFalse(VIEWS.harness_execution_error({**row, "execution_error": None}))
        self.assertFalse(VIEWS.harness_execution_error({**row, "execution_status": "infrastructure_error"}))
        self.assertTrue(VIEWS.harness_execution_error({**row, "execution_status": "candidate_error"}))

    def test_workbuddy_projection_is_excluded_only_by_frozen_call_id(self):
        identity = {"batch_id": "batch", "unit_id": "unit", "task_id": "task", "attempt_id": "attempt"}
        execution = {"identity": identity, "harness": {"id": "workbuddy"}}
        metrics = {
            "identity": identity,
            "metrics": {"tools": {"call_count": {"status": "partial", "value": None}}},
            "collection": {
                "warnings": ['WORKBUDDY_CANCELLED_ORPHAN_TOOL_V1: ["cancelled"]; verified'],
                "known_subtotals": {"call_count": 2},
                "coverage": {"call_count": {"known": 2, "total": 3, "unit": "tool_call"}},
            },
        }
        calls = {"first": "Bash", "actual": "present", "cancelled": "present"}
        persisted, omitted = VIEWS.workbuddy_persisted_calls(calls, execution, metrics)
        self.assertEqual(persisted, {"first": "Bash", "actual": "present"})
        self.assertEqual(omitted, ["cancelled"])
        metrics["collection"]["known_subtotals"]["call_count"] = 1
        with self.assertRaisesRegex(ValueError, "REPORT_WORKBUDDY_TOOL_PROJECTION_COVERAGE"):
            VIEWS.workbuddy_persisted_calls(calls, execution, metrics)

    def test_unknown_models_and_repeated_display_names_do_not_merge_units(self):
        unit = copy.deepcopy(self.data["units"][0]); unit["unit_id"] = "other"
        new_rows = copy.deepcopy(self.data["tasks"])
        for row in new_rows:
            row["unit_id"] = "other"
        self.data["units"].append(unit); self.data["tasks"].extend(new_rows)
        for row in self.data["tasks"]:
            row["model"]["verification_status"] = "unverified"
        views = VIEWS.build_views(self.data, self.references)
        rows = views["tables"]["总览"]["rows"]
        self.assertEqual(len(rows), 2)
        self.assertNotEqual(rows[0][0], rows[1][0])
        self.assertTrue(all(row[0].startswith("未知模型@") for row in rows))

    def test_platform_model_label_uses_configured_model_and_reports_readback_separately(self):
        unit = self.data["units"][0]
        self.data["schema_version"] = "wildclawbench.platform-general-report/v2"
        unit["model"]["requested_id"] = "spark-x2.6"
        unit["harness"].update(id="astronstudio", version="3.6.3.159")
        good = {"actual_id": "spark-x2.6", "verification_status": "verified"}
        for row in self.data["tasks"]:
            row["model"].update(good)
            row["harness"]["version"] = "3.6.3.159"
        row = self.data["tasks"][0]
        completed = copy.deepcopy(row)
        timed_out = copy.deepcopy(row)
        timed_out.update(execution_phase="FAILED", execution_status="timeout", score_status="unscored")
        timed_out["model"].update(actual_id=None, verification_status="unavailable")
        row["model"].update(actual_id=None, verification_status="unavailable")
        row["rounds"] = [completed, timed_out]
        before = copy.deepcopy(self.data)

        views = VIEWS.build_views(self.data, self.references)
        expected_model = self.references["models"].get(good["actual_id"], good["actual_id"])
        harness = self.references["harnesses"].get("astronstudio", "AstronStudio")
        self.assertEqual(views["unit_labels"][unit["unit_id"]], f"{expected_model}@{harness} 3.6.3.159")
        self.assertEqual(views["unit_metadata"][0][-1],
                         f'{len(self.data["tasks"])}/{len(self.data["tasks"]) + 1} 轮 · spark-x2.6')
        self.assertEqual(self.data, before)

        timed_out["model"].update(actual_id="other-model", verification_status="verified")
        views = VIEWS.build_views(self.data, self.references)
        self.assertEqual(views["unit_labels"][unit["unit_id"]], f"{expected_model}@{harness} 3.6.3.159")
        self.assertIn("other-model / spark-x2.6", views["unit_metadata"][0][-1])
        timed_out["harness"]["version"] = "3.6.2.100"
        views = VIEWS.build_views(self.data, self.references)
        self.assertEqual(views["unit_labels"][unit["unit_id"]], f"{expected_model}@{harness}")

    def test_client_versions_distinguish_units_without_a_round_suffix(self):
        other = copy.deepcopy(self.data["units"][0]);other["unit_id"] = "second-version"
        other["harness"]["version"] = "99.0"
        copied = copy.deepcopy(self.data["tasks"])
        for row in copied:row["unit_id"] = other["unit_id"]
        self.data["units"].append(other);self.data["tasks"].extend(copied)
        views = VIEWS.build_views(self.data, self.references)
        labels = views["unit_labels"]
        self.assertNotEqual(labels[other["unit_id"]], labels[self.data["units"][0]["unit_id"]])
        self.assertIn("99.0", labels[other["unit_id"]])
        self.assertEqual(len(views["score_details"]), 2)
        self.assertTrue(all("round" not in label for label in labels.values()))

    def test_client_option_display_override_preserves_unknown_actual_model(self):
        unit = self.data["units"][0];unit["harness"].update(id="qwenwork", version="1.2.0")
        for row in self.data["tasks"]:row["model"].update(actual_id=None, verification_status="unverified")
        before = copy.deepcopy(self.data["tasks"])
        self.data["display_overrides"] = {"unit_model_labels": {unit["unit_id"]: {"label":"高级", "reason":"用户指定客户端选项名"}}}
        views = VIEWS.build_views(self.data, self.references)
        self.assertEqual(views["unit_labels"][unit["unit_id"]], "高级@QwenWork 1.2.0")
        self.assertEqual(self.data["tasks"], before)

    def test_compatibility_exception_requires_exact_audited_runs_and_immutable_audit(self):
        rows = {}
        proofs = []
        signatures = {(s*64, s*64) for s in ['a','b']}
        for uid, token in [('first','a'),('second','b')]:
            row = {"unit_id":uid, "execution_attempt_id":"exec-"+uid,
                   "task_definition":{"status":"complete", "task_sha256":token*64, "contract_sha256":token*64},
                   "lineage":{"execution_record_sha256":"e"*64,"score_sha256":"f"*64,"source_batch_id":"batch-"+uid}}
            rows[uid] = row
            proofs.append({"unit_id":uid,"task_id":"task","execution_attempt_id":row["execution_attempt_id"],
                           "source_batch_id":row["lineage"]["source_batch_id"],"execution_record_sha256":"e"*64,
                           "score_sha256":"f"*64,"task_sha256":token*64,"contract_sha256":token*64})
        path = self.root/'compatibility.json';write_json(path,{"status":"PASS","material_runs":proofs})
        entry = {"status":"PASS","accepted_signatures":[list(x) for x in signatures],
                 "comparison_signature":["a"*64,"a"*64],"audit_path":str(path),"audit_sha256":sha256(path)}
        data = {"definition_compatibility":{"task":entry},"lineage":{"compatibility_audit_sha256":sha256(path)}}
        self.assertEqual(CASES.compatible_definition_signatures(data,'task',rows,signatures),{('a'*64,'a'*64)})
        changed = copy.deepcopy(rows);changed['first']['execution_attempt_id']='different'
        with self.assertRaisesRegex(ValueError,'RUN_SCOPE'):
            CASES.compatible_definition_signatures(data,'task',changed,signatures)
        changed = copy.deepcopy(rows);changed['first']['lineage']['score_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'RUN_BINDING_DRIFT'):
            CASES.compatible_definition_signatures(data,'task',changed,signatures)
        changed = copy.deepcopy(rows);changed['first']['task_definition']['status']='unavailable'
        with self.assertRaisesRegex(ValueError,'MATERIAL_UNAVAILABLE'):
            CASES.compatible_definition_signatures(data,'task',changed,signatures)
        with self.assertRaisesRegex(ValueError,'BINDING_INVALID'):
            CASES.compatible_definition_signatures(data,'task',rows,signatures|{('c'*64,'c'*64)})
        path.write_text(path.read_text()+' ')
        with self.assertRaisesRegex(ValueError,'AUDIT_DRIFT'):
            CASES.compatible_definition_signatures(data,'task',rows,signatures)

    def test_infrastructure_and_scoring_anomalies_count_once_per_task(self):
        row = next(row for row in self.data["tasks"] if row["score_status"] == "evaluation_error")
        row["execution_status"] = "infrastructure_error"
        view = VIEWS.build_views(self.data, self.references)["tables"]["总览"]
        self.assertEqual(view["rows"][0][5], 1)

    def test_case_comparison_uses_one_row_per_task_and_parallel_unit_scores(self):
        unit = copy.deepcopy(self.data["units"][0]); unit["unit_id"] = "second"
        copied = copy.deepcopy(self.data["tasks"])
        for row in copied:
            row["unit_id"] = "second"
            if row["task_id"] == "task-zero":
                row["total_score"] = .5
        self.data["units"].append(unit); self.data["tasks"].extend(copied)
        views = VIEWS.build_views(self.data, self.references)
        compare = views["case_comparison"]
        self.assertEqual(compare["headers"][:10], ["分类", "用例ID", "用例名称", "难度", "模态", "标签", "输入(Prompt)", "预期行为", "评分标准", "检查点"])
        self.assertEqual(len(compare["rows"]), 4)
        row = next(r for r in compare["rows"] if r[1] == "task-zero")
        self.assertIn("总分：0.00 / 100", row[10])
        self.assertIn("总分：50.00 / 100", row[11])
        self.assertEqual(row[-1], 50)
        self.assertEqual(row[-2], views["unit_labels"]["second"])
        tied = next(r for r in compare["rows"] if r[1] == "task-valid")
        self.assertEqual(tied[-1], 0)
        self.assertIn(views["unit_labels"]["second"], tied[-2])
        self.assertIn(views["unit_labels"][self.fixture.unit_id], tied[-2])
        missing = next(r for r in compare["rows"] if r[1] == "task-error")
        self.assertEqual(missing[-2:], [None, None])
        self.assertEqual(len(views["score_details"]), 2)
        for name, detail in views["score_details"].items():
            self.assertTrue(name.startswith("评分详情_")); self.assertLessEqual(len(name), 31)
            self.assertEqual(len(detail["rows"]), 4)
            self.assertNotIn("根因分析", detail["headers"])
            self.assertIn("裁判判词", detail["headers"])

    def test_single_unit_never_claims_best_and_conflicting_definitions_fail(self):
        self.assertTrue(all(row[-2:] == [None, None] for row in self.data["presentation"]["case_comparison"]["rows"]))
        row = copy.deepcopy(self.data["tasks"][0]); row["unit_id"] = "second"
        row["task_definition"] = {"status": "complete", "task_sha256": "a", "contract_sha256": "a"}
        self.data["tasks"][0]["task_definition"] = {"status": "complete", "task_sha256": "b", "contract_sha256": "b"}
        self.data["tasks"].append(row)
        with self.assertRaisesRegex(ValueError, "TASK_DEFINITION_CONFLICT"):
            VIEWS.build_views(self.data, self.references)

    def test_frozen_definition_checks_identity_and_sha_without_repository_fallback(self):
        identity = {"batch_id": "batch", "unit_id": "unit", "task_id": "task", "attempt_id": "exec"}
        execution = {"identity": identity, "dataset": {"id": "dataset", "digest": "d"}}
        score = {"identity": {**identity, "attempt_id": "judge"}}
        task = self.root / "task.md"
        task.write_text('---\nid: task\ntags:\n  - custom\n---\n## Prompt\nOriginal task\n```text\n## Expected Behavior\nquoted heading\n```\n## Expected Behavior\nExpected\n## Skills\nNone\n', encoding="utf-8")
        contract = self.root / "contract.json"
        write_json(contract, {"task_id": "task", "expected_behavior": "Expected", "grading_criteria": "Rubric", "automated_checks": "return 1"})
        write_json(self.root / "attempt-manifest.json", {"identity": {"batch_id": "batch", "unit_id": "unit", "task_id": "task", "execution_attempt_id": "exec", "scoring_attempt_id": "judge"},
                   "dataset": execution["dataset"], "paths": {"task": "task.md", "contract": "contract.json"},
                   "digests": {"task_sha256": sha256(task), "contract_sha256": sha256(contract)}})
        definition = CASES.frozen_task_definition({"task_id": "task"}, execution, score, self.root / "score.json", REPORT.resolve_file, sha256)
        self.assertEqual(definition["tags"], "custom")
        self.assertIn("quoted heading", definition["prompt"])
        self.assertEqual(definition["expected"], "Expected")
        self.assertEqual(definition["skills"], "None")
        self.assertIsNone(CASES.declaration("```bash\n```"))
        self.assertEqual(CASES.declaration("```text\nworkspace/task\n```"), "workspace/task")
        task.write_text(task.read_text() + "drift")
        with self.assertRaisesRegex(ValueError, "TASK_DEFINITION_DRIFT"):
            CASES.frozen_task_definition({"task_id": "task"}, execution, score, self.root / "score.json", REPORT.resolve_file, sha256)

    def test_detail_sheet_names_are_unique_legal_and_length_bounded(self):
        units = [{"unit_id": "one"}, {"unit_id": "two"}, {"unit_id": "three"}]
        labels = {"one": "model[]:" * 8, "two": "model[]:" * 8, "three": "valid@Harness"}
        names = CASES.detail_sheet_names(units, labels)
        self.assertEqual(len({n.casefold() for n in names.values()}), 3)
        for name in names.values():
            self.assertLessEqual(len(name), 31)
            self.assertNotRegex(name, r"[\\/*?:\[\]@]")
        self.assertEqual(labels["three"], "valid@Harness")
        self.assertIn("valid_Harness", names["three"])

    def test_detail_sheet_at_sanitization_keeps_colliding_units_separate(self):
        units = [{"unit_id": "at"}, {"unit_id": "underscore"}]
        labels = {"at": "M@Client", "underscore": "M_Client"}
        names = CASES.detail_sheet_names(units, labels)
        self.assertEqual(len(set(names.values())), 2)
        self.assertTrue(all("@" not in name and len(name) <= 31 for name in names.values()))

    def test_checkpoint_details_exclude_component_totals_and_diagnostics(self):
        row = {"score_status": "valid", "checkpoints": {"values": {"overall_score": .6, "automated.overall_score": .6,
                "x_earned": 2, "x_max": 5, "tool_calls": 0, "ok": 1, "partial": .5}}}
        text = CASES.checkpoint_text(row, lost_only=True)
        self.assertIn("x_earned: 2", text)
        self.assertIn("partial: 0.5", text)
        self.assertNotIn("overall_score", text)
        self.assertNotIn("tool_calls", text)
        self.assertNotIn("ok", text)


if __name__ == "__main__":
    unittest.main()
