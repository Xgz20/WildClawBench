import json

from src import workflow_report as report
from src.e2e.workflow_trace import capture


def test_claude_nodes_deduplicate_native_runs_and_refuse_inconsistent_counts():
    run = {"runId": "r1", "agentCount": 2, "workflowProgress": [
        {"type": "workflow_agent", "agentId": "agent-a"},
        {"type": "workflow_agent", "agentId": "agent-a"},
        {"type": "workflow_agent", "status": "cancelled"},
    ]}
    receipt = {"native_workflow_runs": [run, run, {"runId": "r2", "agentCount": 1}],
               "workflow_token_usage": {"includes_all_agents": True, "input_tokens": 12,
                                        "output_tokens": 8, "total_tokens": 20}}
    observed = report.claude_observation(receipt)
    assert observed["subagents"] == 3
    assert observed["workflow_calls"] == 2
    assert observed["tokens"]["total_tokens"] == 20
    assert report.claude_observation({"native_workflow_runs": [run, {**run, "agentCount": 3}]}) == {}
    assert report.claude_observation({}) == {}
    assert report.claude_observation({"native_workflow_runs": []})["subagents"] == 0


def _trace(identifier, parent, count):
    return [
        {"type": "session_meta", "payload": {"id": identifier, "parent_thread_id": parent}},
        {"type": "event_msg", "payload": {"type": "token_count", "info": {
            "total_token_usage": {"input_tokens": count, "output_tokens": count, "total_tokens": 2 * count},
        }}},
    ]


def test_astudio_counts_nested_children_only_and_sums_each_session_once(tmp_path):
    events = [_trace("main", None, 4), _trace("child", "main", 3), _trace("nested", "child", 2),
              _trace("other-root", None, 50)]
    paths = []
    for index, log in enumerate(events):
        path = tmp_path / f"rollout-{index}.jsonl"
        path.write_text("".join(json.dumps(event) + "\n" for event in log), encoding="utf-8")
        paths.append(path)
    assert capture(paths[0], paths, set())["complete"] is False
    binding = capture(paths[0], paths, {paths[-1].name})
    assert binding["complete"] is True
    assert len(binding["trajectories"]) == 3
    observed = report.astudio_observation("main", [*events, events[1]], complete=True)
    assert observed["subagents"] == 2
    assert observed["tokens"] == {"input_tokens": 9, "output_tokens": 9, "total_tokens": 18}
    assert report.astudio_observation("main", events, complete=False) == {}


def test_astudio_trigger_is_proved_by_native_run_instead_of_prompt_or_child(tmp_path):
    events = _trace("main", None, 4)
    events.append({"type": "event_msg", "payload": {"type": "user_message", "message": "/Workflow Authoring 试题"}})
    main = tmp_path / "rollout-main.jsonl"
    main.write_text("\n".join(map(json.dumps, events)))
    assert capture(main, [main], set())["complete"]
    baseline = report.astudio_observation("main", [events], complete=True)
    assert (baseline["trigger_status"], baseline["subagents"]) == ("not_triggered", 0)
    events.extend([
        {"type": "response_item", "payload": {"type": "function_call", "name": "run_workflow", "call_id": "c1"}},
        {"type": "response_item", "payload": {"type": "function_call_output", "call_id": "c1",
                                             "output": '{"error":"invalid arguments"}'}},
    ])
    attempted = report.astudio_observation("main", [events], complete=True)
    assert (attempted["trigger_status"], attempted["workflow_calls"]) == ("attempted_not_started", 1)
    events.extend([
        {"type": "response_item", "payload": {"type": "function_call", "name": "run_workflow", "call_id": "c2"}},
        {"type": "response_item", "payload": {"type": "function_call_output", "call_id": "c2",
                                             "output": '{"run_id":"run-01"}'}},
        {"type": "event_msg", "payload": {"type": "workflow_run_started", "run_id": "run-01"}},
        {"type": "event_msg", "payload": {"type": "workflow_run_failed", "run_id": "run-01"}},
    ])
    started = report.astudio_observation("main", [events, _trace("child", "main", 2)], complete=True)
    assert started["trigger_status"] == "triggered"
    assert started["runs"] == {"run-01": "failed"}
    assert (started["workflow_calls"], started["subagents"]) == (2, 1)
    assert report.astudio_observation("main", [events], complete=False)["tokens"] is None
    summary = report.trigger_summary([{"task_id": "t", "workflow": wf} for wf in (baseline, attempted, started, {})])
    assert summary["rate"] == 1 / 3
    assert summary["verified"] == 3 and summary["unverified"] == 1
    assert summary["run_outcomes"]["failed"] == 1
    assert report.trigger_summary([{}])["rate"] is None


def test_workflow_tables_use_valid_score_denominator_and_native_duration():
    samples = [
        {"task_id": "a", "score_status": "valid", "total_score": 1, "execution_status": "completed"},
        {"task_id": "b", "score_status": "valid", "total_score": 0, "execution_status": "completed"},
        {"task_id": "c", "score_status": "evaluation_error", "total_score": None, "execution_status": "timeout"},
    ]
    rows = [{
        **item, "unit_id": "u", "run_index": 1, "category": "repo_build",
        "resource": {"agent_duration_seconds": {"value": secs}, "duration_seconds": {"value": 999}},
    } for item, secs in zip(samples, [15, 35, None])]
    value = {"units": [{"unit_id": "u", "label": "Spark-X2.6@AStudio"}],
             "rounds": rows, "tasks": rows, "presentation": {"sheet_order": [], "tables": {}}}
    report.add_tables(value)
    views = value["presentation"]["tables"]
    assert views["Workflow 指标"]["rows"][0][1:11] == ["2/3", "2/50", 50, .5, None, "0/3", 2, 25, 25, 35]
    assert views["Workflow 分类"]["rows"][0][1] == "仓库构建"
    assert views["Workflow 逐题"]["rows"][2][8:12] == ["未核实"] * 4


def test_astudio_joins_late_run_id_without_counting_member_tasks_or_tool_echoes():
    events = _trace("main", None, 4) + [
        {"type": "response_item", "payload": {"type": "function_call", "name": "Workflow", "call_id": "c"}},
        {"kind": "task.started", "payload": {"taskType": "local_workflow", "taskId": "wf", "toolUseId": "c"}},
        {"kind": "task.started", "payload": {"taskId": "sub", "workflowTaskId": "wf", "taskType": "agent"}},
        {"kind": "task.updated", "payload": {"taskId": "wf", "workflowRunId": "wf_x"}},
        {"type": "response_item", "payload": {"type": "function_call_output", "call_id": "c",
                                              "output": {"runId": "wf_x"}}},
        {"kind": "task.completed", "payload": {"taskId": "sub", "status": "completed"}},
        {"kind": "task.completed", "payload": {"taskId": "wf", "status": "stopped"}},
    ]
    partial = report.astudio_observation("main", [events[:4]], complete=False)
    assert partial["runs"] == {"task:wf": "unknown"}
    assert partial["tokens"] is None
    observed = report.astudio_observation("main", [events], complete=True)
    assert observed["runs"] == {"wf_x": "stopped"}
    assert observed["workflow_calls"] == 1


def test_astudio_workflow_label_and_reads_are_not_starts():
    def invocation(call, action, status):
        return [
            {"type": "response_item", "payload": {"type": "function_call", "name": "workflow", "call_id": call,
             "arguments": json.dumps({"action": action, "runId": "w1"} if action != "run" else {"action": "run"})}},
            {"type": "response_item", "payload": {"type": "function_call_output", "call_id": call,
             "output": json.dumps({"ok": True, "runId": "w1", "status": status})}},
        ]
    trace = _trace("main", None, 2)
    reads = invocation("inspect", "read", "completed") + invocation("stop", "cancel", "cancelled")
    result = report.astudio_observation("main", [trace + reads], complete=True)
    assert result["trigger_status"] == "not_triggered" and result["workflow_calls"] == 0
    started = invocation("launch", "run", "running")
    result = report.astudio_observation("main", [trace + started + reads], complete=True)
    assert result["workflow_calls"] == 1 and result["runs"] == {"w1": "cancelled"}
    assert report._configuration({"lineage": {"preprocessing": {
        "version_id": 1, "version": 2, "name": "替换内核", "acode_labels": ["Workflow"]}}}) == "替换内核 · v2 · Workflow"


def test_astudio_workflow_script_failure_and_retry_are_one_triggered_round():
    events = _trace("main", None, 4)
    for call, response in (
        ("invalid", {"ok": False, "error": {"code": "INVALID_ARGS"}}),
        ("first", {"ok": True, "runId": "r1", "attemptId": "a1", "status": "failed",
                   "error": {"code": "SCRIPT_ERROR"}}),
        ("second", {"ok": True, "runId": "r2", "attemptId": "a2", "status": "completed"}),
    ):
        events.extend([
            {"type": "response_item", "payload": {"type": "function_call", "name": "workflow", "call_id": call,
             "arguments": json.dumps({"action": "run", "apiVersion": 1, "scriptPath": "workflow.mjs"})}},
            {"type": "response_item", "payload": {"type": "function_call_output", "call_id": call,
             "output": json.dumps(response)}},
        ])
    observed = report.astudio_observation("main", [events], complete=True)
    assert observed["runs"] == {"r1": "failed", "r2": "completed"}
    assert observed["rejected_calls"] == 1 and observed["workflow_calls"] == 3
    summary = report.trigger_summary([{"task_id": "task", "workflow": observed}])
    assert summary["triggered"] == 1 and summary["run_outcomes"]["failed"] == 1
