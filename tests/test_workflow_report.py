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
    assert views["Workflow 指标"]["rows"][0][1:9] == ["2/3", "2/50", 50, .5, 2, 25, 25, 35]
    assert views["Workflow 分类"]["rows"][0][1] == "仓库构建"
    assert views["Workflow 逐题"]["rows"][2][8:12] == ["未核实"] * 4
