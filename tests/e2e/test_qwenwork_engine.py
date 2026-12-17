"""Verify scoped engine evidence separately from the legacy projects/*.jsonl format."""
import hashlib
import json
from types import SimpleNamespace

import pytest

from src.e2e.backend import GUEST_WORKSPACE, QwenWorkSandboxDriver
from src.e2e.common import E2EError
from src.e2e.product_trace import normalize_product


def sample(tmp_path, change=None):
    submitted = 1795996800300
    rows = [
        {"id": "u", "session_id": "local", "time_created": submitted, "data": {"role": "user"},
         "parts": [{"type": "text", "text": "test prompt"}]},
        {"id": "a", "session_id": "local", "time_created": submitted + 100,
         "data": {"role": "assistant", "parentID": "u", "finish": "tool-calls"},
         "parts": [{"type": "tool", "tool": "read", "callID": "call",
                    "state": {"status": "completed", "input": {"path": "input"}, "output": "data"}}]},
        {"id": "f", "session_id": "local", "time_created": submitted + 500,
         "data": {"role": "assistant", "parentID": "u", "finish": "stop",
                  "time": {"completed": submitted + 600}},
         "parts": [{"type": "text", "text": "answer"}]},
    ]
    if change:
        change(rows)
    path = tmp_path / "messages.json"
    path.write_text(json.dumps(rows) + "\n")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    workflow = {"model": "高级", "workspace": GUEST_WORKSPACE, "permission": "full_access"}
    product = {"product_report": True, "status": "completed", "completion_source": "qwenwork_engine_sqlite",
               "workflow": workflow, "session_id": "local", "native_files": ["native/messages.json"],
               "engine_evidence": {"schema": "qwenwork.engine-messages/v1", "sha256": digest,
                                   "send_started_ms": submitted - 100, "session_updated_ms": submitted + 700}}
    return path, dict(product="qwenwork", prompt="test prompt", guest_cwd=GUEST_WORKSPACE, identity={},
        requested_model="高级", report={"schema_version": 2, "status": "completed",
            "accepted_at": "2026-11-30T00:00:00Z", "finished_at": "2026-11-30T00:00:02Z"},
        product_report=product, diagnostics={"product": "qwenwork", "status": "succeeded",
            "answer_source": "qwenwork_engine_sqlite", "workflow": workflow,
            "instruction_sha256": hashlib.sha256(b"test prompt").hexdigest()},
        ownership={"raw_sha256": digest, "session_id": "local"})


@pytest.mark.parametrize("effort", [None, "auto"])
def test_engine_turn_download_and_replay(tmp_path, effort):
    path, ctx = sample(tmp_path)
    if effort:
        ctx.update(requested_model="Qwen4-Max", requested_effort=effort)
        ctx["product_report"]["workflow"].update(model="Qwen4-Max", actual_model="Qwen4-Max",
            reasoning="自动", actual_reasoning="自动", reasoning_verified=True)
    driver = object.__new__(QwenWorkSandboxDriver)
    driver.staging = tmp_path
    driver.unit = {"model": ctx["requested_model"], "reasoning_effort": effort}
    driver._read_diagnostics = lambda sid: ctx["diagnostics"]
    files = {"report.json": json.dumps(ctx["product_report"]).encode(), "native/messages.json": path.read_bytes()}
    driver.client = SimpleNamespace(download=lambda sid, name: files[name.removeprefix(
        "/logs/agent/native-trajectory/qwenwork-trajectory/")])
    local, binding = driver._bound_native("vm", {}, ctx["report"], {}, ctx["prompt"], "before-cleanup")
    assert local.read_bytes() == path.read_bytes()
    assert binding["final_response"] == "answer" and binding["missing"] == []
    assert binding["reasoning_effort"] == effort
    assert len(binding["calls"]) == 1 and binding["native_duration_ms"] == 600
    assert binding["usage"] is None
    assert normalize_product(local, **ctx)["events"] == binding["events"]
    files["native/messages.json"] += b" "
    with pytest.raises(E2EError, match="ENGINE_EXPORT_DRIFT"):
        driver._bound_native("vm", {}, ctx["report"], {}, ctx["prompt"], "after-cleanup")


@pytest.mark.parametrize("change", [
    lambda rows: rows[0]["parts"][0].update(text="test prompt changed"),
    lambda rows: rows[1].update(session_id="other"),
    lambda rows: rows[1]["parts"][0].update(sessionID="other"),
    lambda rows: rows[1]["parts"][0]["state"].update(status="running"),
    lambda rows: rows[2]["data"].update(finish="tool-calls"),
    lambda rows: rows[2]["data"].update(parentID="other"),
    lambda rows: rows[2]["data"].update(role="user"),
    lambda rows: rows[0].update(time_created=1),
    lambda rows: rows[2]["data"].update(error={"code": "error"}),
])
def test_engine_rejects_unverified_turn(tmp_path, change):
    path, ctx = sample(tmp_path, change)
    with pytest.raises(E2EError, match="ENGINE_"):
        normalize_product(path, **ctx)


@pytest.mark.parametrize("change", ["valid", "other", "old", "before_send", "wrong_hash"])
def test_failure_only_preserves_current_fresh_jsonl(monkeypatch, change):
    from src.e2e.backend import AStudioSandboxDriver

    sid = "session"
    primary = r"C:\Users\Docker\.qwenworkcn\projects\unit\session.jsonl"
    other = r"C:\Users\Docker\.qwenworkcn\projects\unit\unrelated.jsonl"
    row = {"session_id": "vm", "dispatch_armed_at": "sent", "native_before": {}}
    diagnostics = {"product": "qwenwork", "answer_source": "qwenwork_native_trace", "native_session_id": sid,
                   "instruction_sha256": hashlib.sha256(b"prompt").hexdigest()}
    if change == "other":
        row["session_id"] = "another"
    if change == "old":
        row["native_before"] = {primary: {}}
    if change == "before_send":
        row.pop("dispatch_armed_at")
    if change == "wrong_hash":
        diagnostics["instruction_sha256"] = "0" * 64
    driver = object.__new__(QwenWorkSandboxDriver)
    driver.key = "k"
    driver.store = SimpleNamespace(get=lambda key: row)
    driver._failure_inventory_scope = True
    driver._read_diagnostics = lambda _: diagnostics
    driver._prompt_input = lambda: (b"prompt", {})
    monkeypatch.setattr(AStudioSandboxDriver, "_inventory_native", lambda *_: {primary: {}, other: {}})
    assert driver._inventory_native("vm") == ({primary: {}} if change == "valid" else {})
