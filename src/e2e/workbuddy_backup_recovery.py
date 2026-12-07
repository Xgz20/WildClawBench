"""Revalidate a sealed WorkBuddy binding failure without dispatching an execution."""
from pathlib import Path
import shutil
import tempfile

from .artifacts import remove_temporary_tree, restore_execution, verify_backup
from .backend import GUEST_WORKSPACE, validate_collect
from .common import E2EError, atomic_json, file_sha256, inside, read_json
from .engine import _publish, load_batch, verify_ready
from .execution_templates import effective_unit
from .preprocessing import execution_prompt
from .store import BatchStore, controller_lock
from .trace import windows_equal
from .workbuddy_trace import normalize_workbuddy


def _native_paths(source, item):
    observation = read_json(source / "metadata/failure-quiesced-native-observation.json")
    if observation.get("session_id") != item.get("session_id"):
        raise E2EError("WORKBUDDY_BACKUP_SESSION_MISMATCH")
    baseline = read_json(source / "metadata/native-before.json")
    expected = {path.replace("\\", "/").rsplit("/", 1)[-1]: entry
                for path, entry in observation["files"].items() if baseline.get(path) != entry}
    paths = sorted((source / "native/failure-quiesced").glob("*.jsonl"))
    if set(expected) != {path.name for path in paths} or any(
            file_sha256(path) != expected[path.name]["Sha256"] or path.stat().st_size != expected[path.name]["Length"]
            for path in paths):
        raise E2EError("WORKBUDDY_BACKUP_NATIVE_INVENTORY_DRIFT")
    before = source / "native/before-cleanup"
    if {p.name for p in before.glob("*.jsonl")} != set(expected) or any(
            not path.read_bytes().startswith((before / path.name).read_bytes()) for path in paths):
        raise E2EError("WORKBUDDY_BACKUP_NATIVE_CHANGED_DURING_CLEANUP")
    primary = [path for path in paths if not path.name.startswith("agent-")]
    if len(primary) != 1:
        raise E2EError("WORKBUDDY_BACKUP_PRIMARY_AMBIGUOUS")
    return primary[0], [path for path in paths if path.name.startswith("agent-")]


def _derive(root, store, item, manifest, unit, task, execution, target, receipt, recovery):
    with tempfile.TemporaryDirectory(prefix="workbuddy-backup-", dir=execution.parent) as directory:
        scratch = Path(directory)
        try:
            source = scratch / "restored"
            restore_execution(execution, source)
            report = read_json(source / "metadata/report.json")
            cleanup = read_json(source / "metadata/process-cleanup.json")
            if (report.get("status") != "completed" or cleanup.get("phase") != "completed"
                    or cleanup.get("schema") != "wildclawbench.agentcube-process-cleanup/v1"
                    or cleanup.get("success") is not True or cleanup.get("after") != []
                    or cleanup.get("quiet_observed_milliseconds", 0) < 5000
                    or not windows_equal(cleanup.get("workspace", ""), GUEST_WORKSPACE)):
                raise E2EError("WORKBUDDY_BACKUP_TERMINAL_UNVERIFIED")
            collect = source / "failure-quiesced-collect"
            validate_collect(collect, allow_symlinks=True)
            primary, children = _native_paths(source, item)
            prompt_path = inside(root, task["input_root"]) / "execution/PROMPT.md"
            if file_sha256(prompt_path) != task["prompt_sha256"]:
                raise E2EError("FROZEN_TASK_PROMPT_DRIFT")
            base = prompt_path.read_bytes()
            prompt = execution_prompt(source, base, item.get("prompt")).decode("utf-8")
            binding = normalize_workbuddy(primary, identity=receipt["identity"], prompt=prompt,
                guest_cwd=GUEST_WORKSPACE, requested_model=unit["model"], requested_max_mode=unit.get("max_mode", False),
                report=report, product_report=read_json(source / "metadata/workbuddy-product-report.json"),
                diagnostics=read_json(source / "metadata/workbuddy-diagnostics.json"), child_paths=children)
            if binding["missing"]:
                raise E2EError("WORKBUDDY_BACKUP_TRACE_INCOMPLETE")
            derived = scratch / "derived"
            staging = derived / "staging"
            shutil.copytree(collect, staging / "collect", symlinks=True)
            (staging / "metadata").mkdir()
            (staging / "native/failure-quiesced").mkdir(parents=True)
            for path in [primary, *children]:
                shutil.copyfile(path, staging / "native/failure-quiesced" / path.name)
            for name in ("report.json", "process-cleanup.json", "effective-prompt.md", "prompt.json", "prompt-plugins.json"):
                path = source / "metadata" / name
                if path.is_file():
                    shutil.copyfile(path, staging / "metadata" / name)
            atomic_json(staging / "metadata/native-binding.json", {k: v for k, v in binding.items() if k != "events"})
            atomic_json(staging / "metadata/backup-recovery.json", recovery)
            outcome = {"identity": receipt["identity"], "report": report, "binding": binding,
                       "native_path": "native/failure-quiesced/" + primary.name,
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


def recover_workbuddy_backup(root, execution_key, expected_attempt_id, expected_backup_sha256):
    with controller_lock(root), controller_lock(root, "scoring-queue"):
        manifest = load_batch(root)
        store = BatchStore(root)
        item = store.get(execution_key)
        if item["attempt_id"] != expected_attempt_id:
            raise E2EError("WORKBUDDY_BACKUP_ATTEMPT_MISMATCH")
        existing = item.get("backup_recovery") or {}
        if item["phase"] == "COMPLETED" and existing.get("archive_sha256") == expected_backup_sha256:
            return verify_ready(root, item, manifest)
        failure = (item.get("error") or {}).get("message", "")
        unit = effective_unit(next(u for u in manifest["units"] if u["unit_id"] == item["unit_id"]), item)
        if (unit["harness"] != "workbuddy" or item["phase"] != "FAILED" or item["resource_held"]
                or not failure.startswith("TASK_NATIVE_BINDING_AMBIGUOUS: WORKBUDDY_")):
            raise E2EError("WORKBUDDY_BACKUP_RECOVERY_NOT_ELIGIBLE")
        if any(row["key"] == execution_key for row in store.scoring_rows()):
            raise E2EError("WORKBUDDY_BACKUP_SCORING_ALREADY_EXISTS")
        task = next(t for t in manifest["tasks"] if t["task_id"] == item["task_id"])
        execution = inside(root, item["execution_root"])
        receipt, _ = verify_backup(execution)
        identity = {"batch_id": f"{root.name}-r{item['run_index']:04d}", "unit_id": item["unit_id"],
                    "task_id": item["task_id"], "attempt_id": item["attempt_id"]}
        if receipt["archive_sha256"] != expected_backup_sha256 or receipt["identity"] != identity:
            raise E2EError("WORKBUDDY_BACKUP_SOURCE_MISMATCH")
        recovery = {"schema": "wildclawbench.workbuddy-backup-recovery/v1", "identity": identity,
                    "archive_sha256": receipt["archive_sha256"], "source_execution_root": item["execution_root"],
                    "prior_error": item["error"]}
        target = execution.with_name(item["attempt_id"] + "-recovered-" + receipt["archive_sha256"][:16])
        if not target.exists():
            _derive(root, store, item, manifest, unit, task, execution, target, receipt, recovery)
        ready = verify_ready(root, {**item, "execution_root": target.relative_to(root).as_posix()}, manifest)
        if read_json(target / "original/metadata/backup-recovery.json") != recovery:
            raise E2EError("WORKBUDDY_BACKUP_RECOVERY_SOURCE_DRIFT")
        store.publish_backup_recovery(item, ready, recovery)
        store.export_events()
        return ready
