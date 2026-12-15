import json

from src.agents.claudecode.runner import ClaudeCodeAgent
from src.agents.claudecode.workflow import native_receipt
from src.workflow_report import claude_observation


def test_workflow_settings_are_only_added_to_workflow_runs():
    assert "enableWorkflows" not in ClaudeCodeAgent._build_prompt_command("test", "spark-x2.6", "high")
    command = ClaudeCodeAgent._build_prompt_command("test", "spark-x2.6", "high", workflow=True)
    assert '--effort high' in command
    assert '{"enableWorkflows":true,"ultracode":true}' in command


def test_native_stream_deduplicates_progress_and_checks_total_usage():
    def system(subtype, **fields):
        return {"type": "system", "subtype": subtype, **fields}

    def receipt(events):
        return native_receipt(json.dumps({**event, "session_id": "main"}) for event in events)

    start = [
        system("init", tools=["Workflow"]),
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Workflow", "id": "call"}
        ]}},
        system("task_started", task_type="local_workflow", run_id="run", tool_use_id="call"),
    ]
    progress = [system("task_progress", run_id="run", workflow_progress=[
        {"type": "workflow_agent", "agentId": "agent", "state": state},
    ]) for state in ("start", "done")]
    notice = system("task_notification", run_id="run", status="completed", usage={"total_tokens": 4})
    end = {"type": "result", "is_error": False, "usage": {
        "input_tokens": 10, "cache_read_input_tokens": 5, "cache_creation_input_tokens": 0, "output_tokens": 2,
    }, "modelUsage": {"spark-x2.6": {
        "inputTokens": 13, "cacheReadInputTokens": 5, "cacheCreationInputTokens": 0, "outputTokens": 3,
    }}}
    value = claude_observation(receipt([*start, *progress, notice, end]))
    assert value["subagents"] == 1
    assert value["workflow_calls"] == 1
    assert value["tokens"] == {"input_tokens": 18, "output_tokens": 3, "total_tokens": 21}
    incomplete = claude_observation(receipt([*start, *progress, end]))
    assert incomplete["tokens"] is None
    without_progress = claude_observation(receipt([*start, end]))
    assert without_progress["trigger_status"] == "triggered"
    assert without_progress["subagents"] is None
    failure = system("task_notification", run_id="run", status="failed")
    interrupted = claude_observation(receipt([*start, *progress, failure]))
    assert interrupted["trigger_status"] == "triggered"
    assert interrupted["runs"] == {"run": "failed"}
    assert interrupted["tokens"] is None
    error = {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "call", "is_error": True}
    ]}}
    rejected = claude_observation(receipt([*start[:2], error, end]))
    assert rejected["trigger_status"] == "attempted_not_started"
    assert rejected["started_runs"] == 0
    assert rejected["workflow_calls"] == 1
    assert receipt([*start[:2], end]) is None
    assert claude_observation(receipt([start[0], end]))["trigger_status"] == "not_triggered"
