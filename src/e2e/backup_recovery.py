"""Revalidate a sealed desktop binding failure without dispatching an execution."""
from pathlib import Path
import re
import shutil
import tempfile

from .artifacts import BACKUP_SCHEMA, copy_stream_readonly, remove_temporary_tree, restore_execution, verify_backup
from .backend import GUEST_WORKSPACE, validate_collect
from .common import E2EError, atomic_json, file_sha256, inside, read_json
from .engine import _publish, load_batch, verify_ready
from .execution_templates import effective_unit
from .preprocessing import execution_prompt
from .store import BatchStore, controller_lock
from .trace import windows_equal

CAPABILITY = "execution-backup-recovery-v1"
PREVIEW_SCHEMA = "wildclawbench.execution-backup-preview/v1"


def _adapters():
    from .qwenwork_backup_recovery import _replay as qwenwork
    from .workbuddy_backup_recovery import _replay as workbuddy
    return {"qwenwork": ("PRODUCT_", qwenwork), "workbuddy": ("WORKBUDDY_", workbuddy)}


def _eligible(item, rejection):
    from .workbuddy_backup_recovery import reconciled_staging, timeout_review
    if rejection == "WORKBUDDY_" and (reconciled_staging(item) or timeout_review(item)):
        return True
    error = item.get("error") or {}
    return (item["phase"] == "FAILED" and not item["resource_held"] and isinstance(error, dict)
            and error.get("report_status") in (None, "completed")
            and str(error.get("message", "")).startswith("TASK_NATIVE_BINDING_AMBIGUOUS: " + rejection))


def _identity(root, item):
    return {"batch_id": f"{root.name}-r{item['run_index']:04d}", "unit_id": item["unit_id"],
            "task_id": item["task_id"], "attempt_id": item["attempt_id"]}


def _source_receipt(root, item, execution, *, staging=False, preview=False):
    if staging:
        from .workbuddy_backup_recovery import staging_digest
        source = execution / "staging"
        return {"archive_sha256": staging_digest(source, item), "identity": _identity(root, item)}
    if preview:
        return read_json(inside(execution, "backups/backup-receipt.json"))
    return verify_backup(execution)[0]


def preview_execution_backups(root):
    """Locate original candidates. Recheck digests and validate evidence under both recovery locks."""
    from .workbuddy_backup_recovery import delivery_files, reconciled_staging, timeout_review
    manifest = load_batch(root)
    units = {u["unit_id"]: u for u in manifest["units"]}
    store = BatchStore(root)
    scored = {row["key"] for row in store.scoring_rows()}
    adapters = _adapters()
    candidates = []
    for item in store.rows():
        adapter = adapters.get(units[item["unit_id"]]["harness"])
        if not adapter or item["key"] in scored or not _eligible(item, adapter[0]):
            continue
        try:
            execution = inside(root, item["execution_root"])
            workbuddy = units[item["unit_id"]]["harness"] == "workbuddy"
            staged = workbuddy and reconciled_staging(item)
            review = workbuddy and timeout_review(item)
            if staged or review:
                source = execution / ("staging" if staged else "original")
                collect = source / ("collect" if staged else "failure-quiesced-collect")
                delivery_files(read_json(inside(collect, "manifest.json")))
                if review:
                    # A timeout alone is not a recovery candidate. Only offer
                    # review when the retained main trace contains an end_turn.
                    if item.get("delivery_review"):
                        continue
                    failure = read_json(inside(collect, "evidence/diagnostics.json")).get("failure") or {}
                    if failure.get("stage") != "wait_task_completion":
                        continue
                    primary = [p for p in inside(source, "native/failure-quiesced").glob("*.jsonl")
                               if not p.name.startswith("agent-") and not p.is_symlink()]
                    if len(primary) != 1:
                        continue
                    with primary[0].open("rb") as raw:
                        raw.seek(max(0, primary[0].stat().st_size - 65536))
                        tail = raw.read()
                        if b"acp-terminal-state" not in tail or b"end_turn" not in tail:
                            continue
            receipt = _source_receipt(root, item, execution, staging=staged, preview=True)
            sha = receipt.get("archive_sha256")
            if ((not staged and receipt.get("schema") != BACKUP_SCHEMA) or receipt.get("identity") != _identity(root, item)
                    or not isinstance(sha, str)
                    or not re.fullmatch("[a-f0-9]{64}", sha)
                    or (not staged and not inside(execution, receipt["archive"]).is_file())):
                continue
        except (OSError, KeyError, TypeError, ValueError):
            continue
        candidates.append({"execution_key": item["key"], "expected_attempt_id": item["attempt_id"],
                           "expected_session_id": item.get("session_id"), "expected_backup_sha256": sha})
    return {"schema": PREVIEW_SCHEMA, "batch_id": root.name, "rounds": candidates}


def _copy_readonly(src, dest):
    with Path(src).open("rb") as stream:
        copy_stream_readonly(stream, Path(dest))


def _review_delivery(root, target, recovery, collect, files, binding, scratch):
    # The original timeout and unpaired call remain in the source evidence.
    # A review is deliberately not an execution-ready document.
    if not binding.get("interrupted_tool_calls") or binding.get("scoring_allowed") is not False:
        raise E2EError("WORKBUDDY_REVIEW_EVIDENCE_MISSING")
    summary = {"schema": "wildclawbench.workbuddy-delivery-review/v1",
               "identity": recovery["identity"], "parent_batch_id": root.name,
               "source_backup_sha256": recovery["archive_sha256"],
               "source_execution_root": recovery["source_execution_root"],
               "review_root": target.relative_to(root).as_posix(), "trace_status": "partial",
               "scoring_allowed": False, "files": files, "missing": binding["missing"],
               "interrupted_tool_calls": binding["interrupted_tool_calls"],
               "native_session": binding["session"], "terminal_line": binding["terminal_line"],
               "prompt_sha256": binding["prompt_sha256"], "raw_sha256": binding["raw_sha256"]}
    if not target.exists():
        draft = scratch / "review"
        draft.mkdir()
        for entry in files:
            path = entry["path"]
            destination = inside(draft, path)
            destination.parent.mkdir(parents=True, exist_ok=True)
            _copy_readonly(inside(collect, path), destination)
        (draft / "final-response.md").write_text(binding["final_response"], encoding="utf-8")
        atomic_json(draft / "review.json", summary)
        draft.rename(target)
    if (target.is_symlink() or read_json(inside(target, "review.json")) != summary
            or inside(target, "final-response.md").read_text(encoding="utf-8") != binding["final_response"]
            or any(file_sha256(inside(target, f["path"])) != f["sha256"] for f in files)):
        raise E2EError("WORKBUDDY_DELIVERY_DRIFT")
    return summary


def _derive(root, store, item, manifest, unit, task, execution, target, receipt, recovery, replay):
    from .workbuddy_backup_recovery import staging_digest, delivery_files
    staged = recovery.get("source_kind") == "reconciled_staging"
    review = recovery.get("source_kind") == "timeout_review"
    product = unit["harness"].upper()
    with tempfile.TemporaryDirectory(prefix="binding-backup-", dir=execution.parent) as directory:
        scratch = Path(directory)
        try:
            source = scratch / "restored"
            if staged:
                shutil.copytree(execution / "staging", source, symlinks=True, copy_function=_copy_readonly)
                if staging_digest(source, item) != receipt["archive_sha256"]:
                    raise E2EError("WORKBUDDY_BACKUP_SOURCE_MISMATCH")
            else:
                restore_execution(execution, source)
            report = read_json(source / "metadata/report.json")
            cleanup = read_json(source / "metadata/process-cleanup.json")
            valid_status = ("task_timeout", "product_error") if review else ("completed",)
            if (report.get("status") not in valid_status or cleanup.get("phase") != "completed"
                    or cleanup.get("schema") != "wildclawbench.agentcube-process-cleanup/v1"
                    or cleanup.get("success") is not True or cleanup.get("after") != []
                    or cleanup.get("quiet_observed_milliseconds", 0) < 5000
                    or not windows_equal(cleanup.get("workspace", ""), GUEST_WORKSPACE)):
                raise E2EError(f"{product}_BACKUP_TERMINAL_UNVERIFIED")
            collect = source / ("collect" if staged else "failure-quiesced-collect")
            collection = validate_collect(collect, allow_symlinks=not (staged or review))
            files = delivery_files(collection) if staged or review else []
            prompt_path = inside(root, task["input_root"]) / "execution/PROMPT.md"
            if file_sha256(prompt_path) != task["prompt_sha256"]:
                raise E2EError("FROZEN_TASK_PROMPT_DRIFT")
            base = prompt_path.read_bytes()
            prompt = execution_prompt(source, base, item.get("prompt")).decode("utf-8")
            primary, children, binding = replay(source, item, unit, report, receipt["identity"], prompt)
            if review:
                return _review_delivery(root, target, recovery, collect, files, binding, scratch)
            if binding["missing"]:
                raise E2EError(f"{product}_BACKUP_TRACE_INCOMPLETE")
            derived = scratch / "derived"
            staging = derived / "staging"
            shutil.copytree(collect, staging / "collect", symlinks=True, copy_function=_copy_readonly)
            validate_collect(staging / "collect", allow_symlinks=not staged)
            (staging / "metadata").mkdir()
            relative = "native/before-cleanup" if staged else "native/failure-quiesced"
            (staging / relative).mkdir(parents=True)
            for path in [primary, *children]:
                shutil.copyfile(path, staging / relative / path.name)
            for name in ("report.json", "process-cleanup.json", "effective-prompt.md", "prompt.json", "prompt-plugins.json",
                         "installed-client.json", "controller-capabilities.json", "run-request.json",
                         "workbuddy-product-report.json", "workbuddy-diagnostics.json", "native-before.json",
                         "native-before-cleanup.json", "collect-transport.json", "custom-model-receipt.json"):
                path = source / "metadata" / name
                if path.is_file():
                    shutil.copyfile(path, staging / "metadata" / name)
            atomic_json(staging / "metadata/native-binding.json", {k: v for k, v in binding.items() if k != "events"})
            atomic_json(staging / "metadata/backup-recovery.json", recovery)
            outcome = {"identity": receipt["identity"], "report": report, "binding": binding,
                       "native_path": relative + "/" + primary.name,
                       "workspace": "collect/workspace", "cleanup": cleanup, "backup_recovery": recovery}
            derived_item = {**item, "execution_root": derived.relative_to(root).as_posix()}
            ready = _publish(root, store, derived_item, manifest, unit, task, outcome, publish_state=False)
            ready["execution_root"] = target.relative_to(root).as_posix()
            atomic_json(derived / "execution-ready.json", ready)
            (derived / "execution-ready.json").chmod(0o444)
            derived.rename(target)
        finally:
            for path in scratch.iterdir():
                if path.is_dir():
                    remove_temporary_tree(path)


def recover_execution_backup(root, execution_key, expected_attempt_id, expected_backup_sha256,
                             *, expected_harness=None):
    with controller_lock(root), controller_lock(root, "scoring-queue"):
        manifest = load_batch(root)
        store = BatchStore(root)
        item = store.get(execution_key)
        unit = effective_unit(next(u for u in manifest["units"] if u["unit_id"] == item["unit_id"]), item)
        harness = unit["harness"]
        if expected_harness and harness != expected_harness:
            raise E2EError(f"{expected_harness.upper()}_BACKUP_RECOVERY_NOT_ELIGIBLE")
        product = harness.upper()
        adapter = _adapters().get(harness)
        if not adapter:
            raise E2EError("EXECUTION_BACKUP_HARNESS_UNSUPPORTED")
        rejection, replay = adapter
        if item["attempt_id"] != expected_attempt_id:
            raise E2EError(f"{product}_BACKUP_ATTEMPT_MISMATCH")
        existing = item.get("backup_recovery") or {}
        if (item["phase"] == "COMPLETED" and not item["resource_held"]
                and existing.get("identity") == _identity(root, item)
                and existing.get("archive_sha256") == expected_backup_sha256):
            ready = verify_ready(root, item, manifest)
            if read_json(inside(root, item["execution_root"]) / "original/metadata/backup-recovery.json") != existing:
                raise E2EError(f"{product}_BACKUP_RECOVERY_SOURCE_DRIFT")
            return ready
        if not _eligible(item, rejection):
            raise E2EError(f"{product}_BACKUP_RECOVERY_NOT_ELIGIBLE")
        if any(row["key"] == execution_key for row in store.scoring_rows()):
            raise E2EError(f"{product}_BACKUP_SCORING_ALREADY_EXISTS")
        task = next(t for t in manifest["tasks"] if t["task_id"] == item["task_id"])
        execution = inside(root, item["execution_root"])
        from .workbuddy_backup_recovery import reconciled_staging, timeout_review
        staged = harness == "workbuddy" and reconciled_staging(item)
        review = harness == "workbuddy" and timeout_review(item)
        receipt = _source_receipt(root, item, execution, staging=staged)
        identity = _identity(root, item)
        if receipt["archive_sha256"] != expected_backup_sha256 or receipt["identity"] != identity:
            raise E2EError(f"{product}_BACKUP_SOURCE_MISMATCH")
        recovery = {"schema": f"wildclawbench.{harness}-backup-recovery/v1", "identity": identity,
                    "archive_sha256": receipt["archive_sha256"], "source_execution_root": item["execution_root"],
                    "prior_error": item["error"]}
        target = execution.with_name(item["attempt_id"] + "-recovered-" + receipt["archive_sha256"][:16])
        if review:
            recovery["source_kind"] = "timeout_review"
            target = execution.with_name(item["attempt_id"] + "-review-" + receipt["archive_sha256"][:16])
            summary = _derive(root, store, item, manifest, unit, task, execution, target, receipt, recovery, replay)
            store.record_delivery_review(item, summary)
            store.export_events()
            return summary
        if staged:
            recovery.update(source_kind="reconciled_staging", session_id=item["session_id"],
                            inventory_stage="before-cleanup", post_cleanup_inventory=False)
        if not target.exists():
            _derive(root, store, item, manifest, unit, task, execution, target, receipt, recovery, replay)
        ready = verify_ready(root, {**item, "execution_root": target.relative_to(root).as_posix()}, manifest)
        if read_json(target / "original/metadata/backup-recovery.json") != recovery:
            raise E2EError(f"{product}_BACKUP_RECOVERY_SOURCE_DRIFT")
        if staged and _source_receipt(root, item, execution, staging=True) != receipt:
            raise E2EError("WORKBUDDY_BACKUP_SOURCE_MISMATCH")
        store.publish_backup_recovery(item, ready, recovery)
        store.export_events()
        return ready
