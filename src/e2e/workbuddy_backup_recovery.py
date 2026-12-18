"""Replay WorkBuddy evidence without changing the source attempt."""
import json
from datetime import datetime
from pathlib import PureWindowsPath

from .artifacts import inventory
from .backend import GUEST_WORKSPACE
from .backup_recovery import recover_execution_backup
from .common import E2EError, digest, file_sha256, read_json
from .trace import windows_equal
from .workbuddy_trace import normalize_workbuddy


def reconciled_staging(item):
    check = item.get("attention_reconciliation") or {}
    cleanup = item.get("cleanup") or {}
    return (item["phase"] == "NEEDS_ATTENTION" and not item["resource_held"]
            and bool(item.get("dispatch_armed_at") and item.get("session_id"))
            and check.get("status") == "reconciled" and check.get("cancel_original") is False
            and check.get("attempt_id") == item["attempt_id"]
            and check.get("session_id") == cleanup.get("session_id") == item["session_id"]
            and cleanup.get("confirmed") is True and cleanup.get("disposition") == "already_absent"
            and (item.get("report") or {}).get("status") == "completed"
            and all((item.get("jobs", {}).get(name, {}).get("result") or {}).get("exit_code") == 0
                    for name in ("task-run", "task-collect")))


def timeout_review(item):
    return (item["phase"] == "FAILED" and not item["resource_held"]
            and (item.get("report") or {}).get("status") in ("task_timeout", "product_error")
            and (item.get("cleanup") or {}).get("confirmed") is True
            and bool(item.get("session_id") and item.get("dispatch_armed_at")))


def delivery_files(manifest):
    files = [entry for entry in manifest["files"]
             if entry["path"].startswith("workspace/results/") and entry["size"] > 0
             and not any(part.startswith(".") for part in entry["path"].split("/"))]
    if not files:
        raise E2EError("WORKBUDDY_DELIVERY_MISSING")
    return files


def staging_digest(source, item):
    """Bind an immutable snapshot to the attempt without moving its staging tree."""
    entries = inventory(source)
    if (source / ".execution-seal.json").exists():
        raise E2EError("WORKBUDDY_STAGING_ALREADY_SEALED")
    return digest({"attempt": item["attempt_id"], "session": item["session_id"],
                   "entries": [{k: v for k, v in row.items() if k != "mode"} for row in entries]})


def _native_paths(source, item, *, staged=False, review=False):
    if staged:
        files = read_json(source / "metadata/native-before-cleanup.json")
    else:
        observation = read_json(source / "metadata/failure-quiesced-native-observation.json")
        if observation.get("session_id") != item.get("session_id"):
            raise E2EError("WORKBUDDY_BACKUP_SESSION_MISMATCH")
        files = observation["files"]
    baseline = read_json(source / "metadata/native-before.json")
    if (staged or review) and baseline != item.get("native_before"):
        raise E2EError("WORKBUDDY_BACKUP_BASELINE_DRIFT")
    if review and (source / "native/before-cleanup").exists():
        raise E2EError("WORKBUDDY_REVIEW_MIXED_INVENTORY")
    changed = [(PureWindowsPath(path).name, entry) for path, entry in files.items() if baseline.get(path) != entry]
    expected = dict(changed)
    if len(expected) != len(changed):
        raise E2EError("WORKBUDDY_BACKUP_PRIMARY_AMBIGUOUS")
    native = "native/before-cleanup" if staged else "native/failure-quiesced"
    paths = sorted((source / native).glob("*.jsonl"))
    if set(expected) != {path.name for path in paths} or any(
            file_sha256(path) != expected[path.name]["Sha256"] or path.stat().st_size != expected[path.name]["Length"]
            for path in paths):
        raise E2EError("WORKBUDDY_BACKUP_NATIVE_INVENTORY_DRIFT")
    before = source / "native/before-cleanup"
    if not staged and not review and ({p.name for p in before.glob("*.jsonl")} != set(expected) or any(
            not path.read_bytes().startswith((before / path.name).read_bytes()) for path in paths)):
        raise E2EError("WORKBUDDY_BACKUP_NATIVE_CHANGED_DURING_CLEANUP")
    primary = [path for path in paths if not path.name.startswith("agent-")]
    if len(primary) != 1:
        raise E2EError("WORKBUDDY_BACKUP_PRIMARY_AMBIGUOUS")
    return primary[0], [path for path in paths if path.name.startswith("agent-")]


def _verify_interrupted(source, item, unit, report, diagnostics, collect):
    meta = source / "metadata"
    if (item["report"] != report or read_json(source / "run/report.json") != report
            or report.get("schema_version") != 2
            or diagnostics.get("completion_signal") != report.get("completion_signal")
            or read_json(collect / "evidence/diagnostics.json") != diagnostics):
        raise E2EError("WORKBUDDY_ORIGINAL_REPORT_DRIFT")
    request = read_json(meta / "run-request.json")
    config = request.get("product_config") or {}
    timing = diagnostics.get("task_timing") or {}
    if (request.get("product") != "workbuddy" or config.get("model") != unit["model"]
            or request.get("timeout_sec") != unit["timeout_override"]
            or config.get("ui", {}).get("max_mode", False) != unit.get("max_mode", False)
            or config.get("ui", {}).get("mode") not in (None, diagnostics.get("mode"))
            or config.get("ui", {}).get("permission") != "full access"
            or timing.get("timeout_sec") != unit["timeout_override"]
            or not windows_equal(request.get("workspace", {}).get("guest", ""), GUEST_WORKSPACE)):
        raise E2EError("WORKBUDDY_ORIGINAL_CONFIG_DRIFT")
    if not item.get("process_cleanup_intent", {}).get("path", "").endswith("wcb-cleanup-" + item["attempt_id"] + ".json"):
        raise E2EError("WORKBUDDY_ORIGINAL_CLEANUP_UNBOUND")
    if unit.get("custom_model"):
        receipt = read_json(meta / "custom-model-receipt.json")
        if (receipt.get("session_id") != item["session_id"] or receipt.get("status") != "prepared"
                or receipt.get("product") != "workbuddy" or receipt.get("model_id") != unit["model"]
                or receipt.get("reasoning_effort") != unit.get("reasoning_effort")):
            raise E2EError("WORKBUDDY_ORIGINAL_MODEL_DRIFT")


def _staged_terminal(primary, binding, trace):
    # Before-cleanup inventory alone is insufficient. The exported terminal
    # must be the last event of the same unambiguous parent and exact reply.
    rows = [json.loads(line) for line in primary.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    terminal = [r for r in rows if r.get("type") == "acp-terminal-state"]
    if len(terminal) != 1:
        return False
    end = terminal[0]
    final = rows[binding["terminal_line"] - 1]
    turn = binding["session"]["turn_id"]
    return (end.get("requestId") == end.get("rootRequestId") == turn
            and end.get("stopReason") == "end_turn" and not end.get("error")
            and end.get("timestamp") == trace.get("timestamp")
            and final.get("id") and end.get("parentId") == final["id"]
            and final.get("role") == "assistant" and final.get("status") == "completed"
            and final.get("providerData", {}).get("conversationRequestId") == turn
            and all(r.get("type") in {"context-usage", "model-usage", "session-meta"}
                    for r in rows[rows.index(end) + 1:]))


def _replay(source, item, unit, report, identity, prompt):
    staged, review = reconciled_staging(item), timeout_review(item)
    primary, children = _native_paths(source, item, staged=staged, review=review)
    collect = source / ("collect" if staged else "failure-quiesced-collect")
    product = None if review else read_json(source / "metadata/workbuddy-product-report.json")
    diagnostics = read_json(collect / "evidence/diagnostics.json" if review
                            else source / "metadata/workbuddy-diagnostics.json")
    if staged or review:
        _verify_interrupted(source, item, unit, report, diagnostics, collect)
    binding = normalize_workbuddy(primary, identity=identity, prompt=prompt,
        guest_cwd=GUEST_WORKSPACE, requested_model=unit["model"], requested_max_mode=unit.get("max_mode", False),
        requested_effort=None if unit.get("custom_model") else unit.get("reasoning_effort"),
        report=report, product_report=product, diagnostics=diagnostics, child_paths=children, delivery_review=review)
    if staged:
        trace = product.get("trace") or {}
        sid = binding["session"]["session_id"]
        before = read_json(source / "metadata/native-before.json")
        paths = read_json(source / "metadata/native-before-cleanup.json")
        try:
            started = datetime.fromisoformat(diagnostics["task_timing"]["submitted_at"]).timestamp()
            ended = datetime.fromisoformat(report["finished_at"]).timestamp()
        except (KeyError, ValueError, TypeError) as exc:
            raise E2EError("WORKBUDDY_STAGING_TIMING_INVALID") from exc
        if (not _staged_terminal(primary, binding, trace)
                or not isinstance(trace.get("timestamp"), int)
                or report.get("completion_signal") != "product_event:assistant.completed"
                or read_json(source / "metadata/task-run-process.json").get("exit_code") != 0
                or trace != diagnostics.get("trace") or trace.get("status") != "completed"
                or trace.get("signal") != "acp.end_turn" or trace.get("matching_candidates") != 1
                or trace.get("baseline_offset") != 0 or trace.get("end_offset") != primary.stat().st_size
                or trace.get("path") not in paths or trace.get("path") in before
                or PureWindowsPath(trace["path"]).name != primary.name
                or primary.stem != sid or sid != product.get("session_id") or sid != trace.get("session_id")
                or trace.get("request_id") != binding["session"]["turn_id"]
                or not started <= trace.get("timestamp", 0) / 1000 <= min(ended, started + unit["timeout_override"])):
            raise E2EError("WORKBUDDY_STAGING_TERMINAL_UNVERIFIED")
    return primary, children, binding


def recover_workbuddy_backup(root, execution_key, expected_attempt_id, expected_backup_sha256):
    return recover_execution_backup(root, execution_key, expected_attempt_id, expected_backup_sha256,
                                    expected_harness="workbuddy")
