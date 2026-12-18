import json

import pytest

from src.e2e.artifacts import remove_temporary_tree, seal_execution
from src.e2e.attention import reconciled_dispatch
from src.e2e.backend import GUEST_WORKSPACE as CWD
from src.e2e.backup_recovery import preview_execution_backups, recover_execution_backup
from src.e2e.common import E2EError, atomic_json, file_sha256
from src.e2e.protocol import snapshot
from src.e2e.store import BatchStore


@pytest.fixture
def attempt(tmp_path):
    root = tmp_path / "batch"
    prompt = root / "frozen/execution/PROMPT.md"
    prompt.parent.mkdir(parents=True)
    prompt.write_text("demo")
    identity = dict(batch_id="batch-r0001", unit_id="unit", task_id="t", attempt_id="a")
    key = "unit/run-0001/t"
    unit = dict(unit_id="unit", backend="agentcube", harness="workbuddy", model="M",
                timeout_override=600, task_ids=["t"])
    task = dict(task_id="t", input_root="frozen", public_inventory=[], prompt_sha256=file_sha256(prompt))
    manifest = dict(schema="wildclawbench.sandbox-batch/v1", plan={"batch_id": "batch"}, units=[unit], tasks=[task])
    atomic_json(root / "batch.json", manifest)
    item = dict(**identity, key=key, run_index=1, execution_root="executions/a")
    store = BatchStore(root)
    store.initialize(manifest, [item])

    def build(*, timeout=False, tool="ToolSearch", late=False, changed=False, cancelled=False, interrupted=False):
        base = root / item["execution_root"]
        source = base / "staging"
        meta = source / "metadata"
        collect = source / ("failure-quiesced-collect" if timeout else "collect")
        native = source / "native" / ("failure-quiesced" if timeout else "before-cleanup") / "s.jsonl"
        native.parent.mkdir(parents=True)
        report = dict(schema_version=2, status="task_timeout" if timeout else "completed",
                      completion_signal="product_state:timeout" if timeout else "product_event:assistant.completed",
                      accepted_at="2026-01-01T00:00:00Z", finished_at="2026-01-01T00:12:00Z")
        if interrupted:
            report.update(status="product_error", completion_signal="product_event:driver.error")
        store.update(key, "FAILED" if timeout else "NEEDS_ATTENTION", resource_held=False, session_id="vm",
                     report=report, dispatch_armed_at=report["accepted_at"], native_before={},
                     error={"message": "interrupted"}, process_cleanup_intent={"path": "wcb-cleanup-a.json"},
                     jobs={name: {"result": {"exit_code": 0}} for name in ("task-run", "task-collect")},
                     cleanup={"session_id": "vm", "confirmed": True, "disposition": "already_absent"},
                     attention_reconciliation={"status": "reconciled", "attempt_id": "a", "session_id": "vm",
                                               "cancel_original": cancelled})
        for path in [meta / "report.json", source / "run/report.json"]:
            atomic_json(path, report)
        atomic_json(meta / "task-run-process.json", {"exit_code": 0})
        atomic_json(meta / "run-request.json", dict(product="workbuddy", workspace={"guest": CWD},
                    product_config={"model": "M", "ui": {"permission": "full access"}}, timeout_sec=600))
        atomic_json(meta / "native-before.json", {})
        atomic_json(meta / "process-cleanup.json", dict(schema="wildclawbench.agentcube-process-cleanup/v1",
                    phase="completed", success=True, after=[], quiet_observed_milliseconds=5100, workspace=CWD))
        start = 1767225600000
        end = start + (601000 if late else 8000)
        pd = dict(conversationRequestId="req", requestModelName="M", agent="cli")
        common = dict(type="message", sessionId="s", cwd=CWD, providerData=pd, role="user")
        events = [dict(common, id="u", timestamp=start, content="<user_query>demo</user_query>")]
        if timeout:
            events += [dict(common, type="function_call", callId="search", name=tool, arguments="{}", timestamp=start+100),
                       dict(common, id="compact", providerData=dict(pd, isCompactInternal=True, skipRun=False),
                            timestamp=start+500, content="context")]
        events += [dict(common, id="f", role="assistant", timestamp=end-100, status="completed", content="Answer"),
                   dict(type="acp-terminal-state", requestId="req", rootRequestId="req", timestamp=end,
                        parentId="f", stopReason="end_turn")]
        native.write_text("".join(json.dumps(x) + "\n" for x in events))
        path = r"C:\project\s.jsonl"
        sha = "0"*64 if changed else file_sha256(native)
        listing = {path: dict(Length=native.stat().st_size, Sha256=sha)}
        diagnostics = dict(workspace=CWD, max_mode=False, model="M", completion_signal=report["completion_signal"],
                           task_timing=dict(submitted_at=report["accepted_at"], timeout_sec=600))
        if timeout:
            diagnostics.update(failure={"stage": "wait_task_completion"})
            if interrupted:
                diagnostics["failure"]["message"] = "WORKBUDDY_DELIVERY_REVIEW_REQUIRED: interrupted discovery"
                diagnostics["blocked"] = {"reason": "unresolved_end_turn", "compacted_search_count": 1}
            atomic_json(meta / "failure-quiesced-native-observation.json", dict(session_id="vm", files=listing))
        else:
            trace = dict(signal="acp.end_turn", status="completed", session_id="s", request_id="req",
                         matching_candidates=1, baseline_offset=0, end_offset=native.stat().st_size,
                         path=path, timestamp=end)
            diagnostics.update(trace=trace)
            atomic_json(meta / "native-before-cleanup.json", listing)
            atomic_json(meta / "workbuddy-diagnostics.json", diagnostics)
            atomic_json(meta / "workbuddy-product-report.json", dict(product_report=True, session_id="s",
                        workflow=dict(workspace=CWD, model="M"), trace=trace, product_version="future"))
        atomic_json(collect / "evidence/diagnostics.json", diagnostics)
        answer = collect / "workspace/results/output.txt"
        answer.parent.mkdir(parents=True)
        answer.write_text("original")
        atomic_json(collect / "manifest.json", dict(schema_version=2, files=[
            dict(path=str(x.relative_to(collect)), size=x.stat().st_size, sha256=file_sha256(x))
            for x in [answer, collect / "evidence/diagnostics.json"]]))
        if timeout:
            seal_execution(base, identity)
        return source
    try:
        yield root, key, store, build
    finally:
        remove_temporary_tree(root)


def recover(root, key):
    target, = preview_execution_backups(root)["rounds"]
    return recover_execution_backup(root, key, "a", target["expected_backup_sha256"])


def test_staging_only_when_reconciled_and_complete(attempt):
    root, key, store, build = attempt
    source = build()
    assert snapshot(root)["executions"][0]["reconciled_dispatch"] == "completed"
    target, = preview_execution_backups(root)["rounds"]
    sha = target["expected_backup_sha256"]
    answer = source / "collect/workspace/results/output.txt"
    answer.write_text("modified")
    with pytest.raises(E2EError, match="SOURCE_MISMATCH"):
        recover_execution_backup(root, key, "a", sha)
    answer.write_text("original")
    ready = recover(root, key)
    assert ready == recover_execution_backup(root, key, "a", sha)
    assert ready["scoring_allowed"] and ready["trace_status"] == "complete"
    assert store.get(key)["phase"] == "COMPLETED" and len(store.scoring_rows()) == 1
    assert source.exists() and answer.read_text() == "original"


def test_staging_rejects_missing_collect_or_unconfirmed_release(attempt):
    root, key, store, build = attempt
    source = build(cancelled=True)
    assert not preview_execution_backups(root)["rounds"]
    store.update(key, "NEEDS_ATTENTION", attention_reconciliation=dict(
        status="reconciled", attempt_id="a", session_id="vm", cancel_original=False))
    (source / "collect/manifest.json").unlink()
    assert not preview_execution_backups(root)["rounds"]


@pytest.mark.parametrize("params", [{"late": True}, {"changed": True}, {"tool": "Write", "timeout": True},
                                    {"late": True, "timeout": True}])
def test_never_accept_unverified_evidence(attempt, params):
    root, key, store, build = attempt
    build(**params)
    with pytest.raises(E2EError):
        recover(root, key)
    assert not store.scoring_rows() and not store.get(key).get("delivery_review")


@pytest.mark.parametrize("interrupted", [False, True])
def test_timeout_delivery_is_review_only(attempt, interrupted):
    root, key, store, build = attempt
    build(timeout=True, interrupted=interrupted)
    target, = preview_execution_backups(root)["rounds"]
    result = recover(root, key)
    assert result["scoring_allowed"] is False and result["trace_status"] == "partial"
    assert result["interrupted_tool_calls"] == ["search"]
    assert (root / result["review_root"] / "workspace/results/output.txt").read_text() == "original"
    assert store.get(key)["phase"] == "FAILED" and not store.scoring_rows()
    row = snapshot(root)["executions"][0]
    assert row["delivery_review"]["scoring_allowed"] is False
    assert {"diagnostic_response", "delivery_receipt"} <= {a["kind"] for a in row["artifacts"]}
    assert recover_execution_backup(root, key, "a", target["expected_backup_sha256"]) == result
    assert not preview_execution_backups(root)["rounds"]



def test_reconciled_dispatch_requires_matching_release_and_no_dispatch_evidence(tmp_path):
    row = dict(phase="NEEDS_ATTENTION", resource_held=False, attempt_id="a", session_id="s",
               attention_reconciliation={"status": "reconciled", "attempt_id": "a", "session_id": "s"})
    assert reconciled_dispatch(tmp_path, row) == "not_sent"
    assert reconciled_dispatch(tmp_path, {**row, "resource_held": True}) is None
    assert reconciled_dispatch(tmp_path, {**row, "attempt_id": "b"}) == "unknown"
    assert reconciled_dispatch(tmp_path, {**row, "dispatch_armed_at": "sent"}) == "unknown"
    (tmp_path / "staging/metadata").mkdir(parents=True)
    (tmp_path / "staging/metadata/report.json").touch()
    assert reconciled_dispatch(tmp_path, row) == "unknown"
