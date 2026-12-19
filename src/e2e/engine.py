"""Bounded multi-unit execution with durable remote job identities."""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import logging
from pathlib import Path
import re
import os
import shutil
import sqlite3
import threading
import tempfile
import time

from .agentcube import AgentCubeClient, AgentCubeConfig, PlatformError
from .artifacts import execution_source, seal_execution, verify_backup, verify_execution
from .backend import ControllerRunError, driver_for, ObservationPaused, SessionStateWriteError, validate_execution_runtime
from . import doubao_serial
from .io_limits import io_task
from .common import E2EError, atomic_json, digest, file_sha256, inside, read_json, redact, utc_now
from .batch_sql import StateDatabaseError
from .store import BatchStore, controller_lock, is_sqlite_busy, refresh_controller_heartbeat, retry_state_read
from .trace import resource_metrics, write_trace
from .prompt_transport import PromptVerificationError
from .screenshots import screenshots
from .retention import execution_held, retained, preserve_failure, reap
from .preprocessing import has_login_step


READY_SCHEMA = "wildclawbench.task-execution-handoff/v1"
HEARTBEAT_INTERVAL_SECONDS = 5
SCHEDULER_STORE_RETRIES = 3


def _transient_store_error(error):
    return error.transient if isinstance(error, StateDatabaseError) else is_sqlite_busy(error)


@contextmanager
def _execution_heartbeat(root):
    """Renew while the controller owns workers, including DB waits and pool drain."""
    with controller_lock(root) as owner, ThreadPoolExecutor(max_workers=1) as pool:
        finished = threading.Event()

        def renew():
            while not finished.wait(max(0.01, HEARTBEAT_INTERVAL_SECONDS)):
                refresh_controller_heartbeat(root, owner)

        worker = pool.submit(renew)

        def check():
            if worker.done():
                worker.result()

        try:
            yield check
        finally:
            finished.set()
            worker.result()


def _error_record(error):
    value = {"code": type(error).__name__, "message": str(error)}
    if isinstance(error, ControllerRunError):
        value.update(code=str(error).split(":", 1)[0], controller_failure=error.details)
    elif isinstance(error, PlatformError) and getattr(error, "controller_failure", None):
        value["controller_failure"] = error.controller_failure
    if isinstance(error, PromptVerificationError):
        value.update(code=str(error), failure_stage="prompt_verification",
                     prompt_verification=error.verification, scoring_allowed=False)
    if str(error) == 'EXECUTION_RUNTIME_CONFIGURATION_DRIFT':
        value['fault_scope'] = 'batch'
    if is_sqlite_busy(error) or isinstance(error, (SessionStateWriteError, StateDatabaseError)):
        value["fault_domain"] = "execution_store"
    elif isinstance(error, PlatformError):
        value["fault_domain"] = "agentcube"
        if error.platform_code:
            value["platform_code"] = error.platform_code
        if (error.platform_code == "USER_QUOTA_NOT_ACTIVE"
                or re.fullmatch(r"[A-Z_]+_HTTP_(401|403)", str(error).split(":", 1)[0])):
            value["fault_scope"] = "batch"
    return value


@retry_state_read
def load_batch(root: Path) -> dict:
    manifest = read_json(root / "batch.json")
    if manifest.get("schema") != "wildclawbench.sandbox-batch/v1" or manifest["plan"]["batch_id"] != root.name:
        raise E2EError("BATCH_IDENTITY_INVALID")
    with BatchStore(root).read_transaction() as db:
        row = db.one("metadata", "`key`='plan_sha256'", fields="value")
    if row is None or row[0] != digest(manifest):
        raise E2EError("BATCH_MANIFEST_DRIFT")
    return manifest


def _artifact(path: Path, root: Path) -> dict:
    return {"path": path.relative_to(root).as_posix(), "size": path.stat().st_size, "sha256": file_sha256(path)}


class UnverifiedACode(E2EError):
    """The client finished, but this sealed execution cannot enter scoring."""


def _require_verified_acode(outcome):
    if outcome.get("acode_identity_error"):
        raise UnverifiedACode("ASTUDIO_LIVE_ACODE_IDENTITY_UNVERIFIED")


def _publish(root: Path, store: BatchStore, item: dict, manifest: dict, unit: dict, task: dict, outcome: dict,
             *, publish_state=True) -> dict:
    execution = inside(root, item["execution_root"])
    staging = execution / "staging"
    binding = outcome["binding"]
    proof = {"schema": "wildclawbench.agentcube-execution-proof/v1", "identity": outcome["identity"],
             "parent_batch_sha256": digest(manifest), "run_index": item["run_index"],
             "session_id": store.get(item["key"]).get("session_id"), "unit": unit,
             "native_binding": {key: value for key, value in binding.items() if key != "events"},
             "report": outcome["report"], "process_cleanup": outcome["cleanup"],
             "public_input_sha256": digest(task["public_inventory"]), "prompt_sha256": task["prompt_sha256"]}
    state = store.get(item["key"])
    if state.get("native_builtin_model") and unit["harness"] == "astronstudio" and not unit.get("custom_model"):
        proof["native_builtin_model"] = state["native_builtin_model"]
    prompt_metadata = state.get("prompt")
    if prompt_metadata:
        if (prompt_metadata.get("base_prompt_sha256") != task["prompt_sha256"]
                or prompt_metadata.get("effective_prompt_sha256") != binding["prompt_sha256"]):
            raise E2EError("EXECUTION_PROMPT_BINDING_MISMATCH")
        proof.update(base_prompt_sha256=task["prompt_sha256"],
                     prompt_sha256=prompt_metadata["effective_prompt_sha256"], prompt=prompt_metadata)
    if outcome.get("recovery"):
        proof["native_terminal_recovery"] = outcome["recovery"]
    if outcome.get("backup_recovery"):
        proof["backup_recovery"] = outcome["backup_recovery"]
    _publish_trace(staging, outcome, proof)
    if publish_state:
        store.update(item["key"], "SEALING", identity=outcome["identity"])
    receipt = seal_execution(execution, outcome["identity"])
    ready = _ready_document(root, item, manifest, unit, task, outcome, binding, receipt)
    atomic_json(execution / "execution-ready.json", ready, create=True)
    if publish_state:
        store.publish_ready(item["key"], ready)
    (execution / "execution-ready.json").chmod(0o444)
    return ready


@io_task("publish-trace", group="seal")
def _publish_trace(staging: Path, outcome: dict, proof: dict):
    binding = outcome["binding"]
    proof_path = staging / "trace/bindings/execution-proof.json"
    atomic_json(proof_path, proof)
    evidence = [_artifact(proof_path, staging / "trace")]
    children = binding.get("linked_children", ())
    for child in children:
        target = inside(staging / "trace", child["path"])
        path = Path(outcome["native_path"]).parent / target.name
        source = inside(staging, path.as_posix())
        if file_sha256(source) != child["sha256"] or source.stat().st_size != child["size"]:
            raise E2EError("WORKBUDDY_CHILD_ARCHIVE_SOURCE_DRIFT")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    if children:
        child_proof = staging / "trace/bindings/workbuddy-agentcube-child-sdk.json"
        atomic_json(child_proof, {"schema": "wildclawbench.agentcube-workbuddy-child-sdk/v1",
                                 "primary_sha256": binding["raw_sha256"], "children": children})
        evidence.append(_artifact(child_proof, staging / "trace"))
    write_trace(staging / "trace", staging / outcome["native_path"], binding,
                binding_artifacts=evidence)
    if workflow_capture := binding.get("workflow_capture"):
        from .workflow_trace import archive
        archive(staging, Path(outcome["native_path"]).parent, workflow_capture, outcome["identity"]["attempt_id"])
    (staging / "final-response.md").write_text(binding["final_response"], encoding="utf-8")
    sources = [_artifact(staging / "metadata/report.json", staging), _artifact(staging / "trace/trace-index.json", staging),
               _artifact(staging / "trace/raw" / Path(outcome["native_path"]).name, staging)]
    atomic_json(staging / "resource-metrics.json", resource_metrics(outcome["identity"], binding, sources))
    atomic_json(staging / "metadata/result.json", {key: value for key, value in outcome.items() if key != "binding"})


def _ready_document(root, item, manifest, unit, task, outcome, binding, receipt):
    _require_verified_acode(outcome)
    execution = inside(root, item["execution_root"])
    witness = _prompt_plugin_provenance(root, item, execution / "original")
    return {"schema": READY_SCHEMA, "identity": outcome["identity"], "parent_batch_id": root.name,
             **({"prompt_plugins_sha256": witness} if witness else {}),
             "parent_batch_sha256": digest(manifest), "unit_id": unit["unit_id"], "run_index": item["run_index"],
             "task_id": task["task_id"], "parent_task_ids": unit["task_ids"],
             "execution_root": item["execution_root"], "workspace": outcome["workspace"],
             "backup_sha256": receipt["archive_sha256"], "backup_receipt_sha256": file_sha256(execution / "backups/backup-receipt.json"),
             "native_session": binding["session"], "actual_model": binding["actual_model"],
             "reasoning_effort": binding["reasoning_effort"], "max_mode": binding.get("max_mode"), "trace_status": "partial" if binding["missing"] else "complete",
             "scoring_allowed": True, "created_at": utc_now()}


def _prompt_plugin_provenance(root, item, original):
    from .preprocessing import frozen_prompt_directives, requires_plugin_witness
    names = frozen_prompt_directives(root, item["unit_id"], item["task_id"])["plugin_mentions"]
    if not names or not requires_plugin_witness(root, item["unit_id"]):
        return None
    path = original / "metadata/prompt-plugins.json"
    if not path.is_file() or path.is_symlink():
        raise E2EError("PROMPT_PLUGIN_WITNESS_MISSING")
    witness = read_json(path)
    proof = read_json(original / "trace/bindings/execution-proof.json")
    if (witness.get("status") != "passed" or witness.get("verified_after_execution") is not True
            or witness.get("attempt_id") != item["attempt_id"] or witness.get("plugin_mentions") != names
            or not witness.get("session_id") or witness["session_id"] != proof.get("session_id")):
        raise E2EError("PROMPT_PLUGIN_WITNESS_DRIFT")
    return file_sha256(path)


def _reconcile_sealed(root, store, item, manifest, unit, task):
    from .trace import normalize_rollout
    execution = inside(root, item["execution_root"])
    receipt = verify_execution(execution)
    original = execution / "original"
    outcome = read_json(original / "metadata/result.json")
    _require_verified_acode(outcome)
    from .preprocessing import execution_prompt
    base_prompt = (inside(root, task["input_root"]) / "execution/PROMPT.md").read_bytes()
    prompt = execution_prompt(original, base_prompt, item.get("prompt")).decode("utf-8")
    if unit["harness"]=="workbuddy":
        from .workbuddy_trace import normalize_workbuddy
        archived=read_json(original/"metadata/native-binding.json")
        primary = inside(original, outcome["native_path"])
        children = [inside(original / "trace", child["path"]) for child in archived.get("linked_children", ())]
        binding=normalize_workbuddy(primary,identity=outcome["identity"],prompt=prompt,guest_cwd=archived["session"]["cwd"],
            requested_model=unit["model"],requested_max_mode=unit.get("max_mode",False),report=outcome["report"],
            requested_effort=None if unit.get("custom_model") else unit.get("reasoning_effort"),
            child_paths=children,**{k:archived["controller_binding"][k] for k in ["product_report","diagnostics"]})
        if binding.get("linked_children") != archived.get("linked_children"):
            raise E2EError("WORKBUDDY_CHILD_ARCHIVE_BINDING_DRIFT")
    elif unit["harness"] in {"qwenwork", "doubaowork"}:
        from .product_trace import normalize_product
        archived = read_json(original / "metadata/native-binding.json")
        binding = normalize_product(inside(original, outcome["native_path"]), identity=outcome["identity"],
            prompt=prompt, guest_cwd=archived["session"]["cwd"], requested_model=unit["model"],
            requested_effort=unit.get("reasoning_effort"), report=outcome["report"], **archived["controller_binding"])
    else:
        binding = normalize_rollout(inside(original, outcome["native_path"]), identity=outcome["identity"], prompt=prompt,
                                    guest_cwd=outcome["binding_cwd"] if "binding_cwd" in outcome else
                                    read_json(original / "metadata/native-binding.json")["session"]["cwd"],
                                    requested_model=(item.get("native_builtin_model") or {}).get("slug", unit["model"]),
                                    requested_effort=unit.get("reasoning_effort"), report=outcome["report"],
                                    desktop=unit["harness"] == "chatgpt-desktop", custom_model=bool(unit.get("custom_model")))
    if binding["missing"] or outcome["identity"] != receipt["identity"]:
        raise E2EError("SEALED_RESULT_BINDING_INVALID")
    ready = _ready_document(root, item, manifest, unit, task, outcome, binding, receipt)
    atomic_json(execution / "execution-ready.json", ready, create=True)
    store.publish_ready(item["key"], ready)


def verify_ready(root: Path, item: dict, manifest: dict, *, verified_source=None) -> dict:
    execution = inside(root, item["execution_root"])
    ready = read_json(execution / "execution-ready.json")
    original, receipt = verified_source if verified_source is not None else execution_source(execution)
    binding = read_json(original / "metadata/native-binding.json")
    outcome = read_json(original / "metadata/result.json")
    _require_verified_acode(outcome)
    index = read_json(original / "trace/trace-index.json")
    unit = next(unit for unit in manifest["units"] if unit["unit_id"] == item["unit_id"])
    witness = _prompt_plugin_provenance(root, item, original)
    if witness and ready.get("prompt_plugins_sha256") != witness:
        raise E2EError("PROMPT_PLUGIN_WITNESS_DRIFT")
    expected = {"batch_id": root.name + f"-r{item['run_index']:04d}", "unit_id": item["unit_id"],
                "task_id": item["task_id"], "attempt_id": item["attempt_id"]}
    if (ready.get("schema") != READY_SCHEMA or ready.get("identity") != expected
            or ready.get("parent_batch_sha256") != digest(manifest) or receipt["identity"] != expected
            or ready.get("backup_sha256") != receipt["archive_sha256"]
            or ready.get("backup_receipt_sha256") != file_sha256(execution / "backups/backup-receipt.json")
            or ready.get("parent_task_ids") != unit["task_ids"] or ready.get("unit_id") != item["unit_id"]
            or ready.get("run_index") != item["run_index"] or ready.get("task_id") != item["task_id"]
            or ready.get("actual_model") != binding["actual_model"]
            or ready.get("reasoning_effort") != binding["reasoning_effort"]
            or ready.get("native_session") != binding["session"] or ready.get("workspace") != outcome["workspace"]
            or ready.get("trace_status") != index["completeness"]["status"]
            or binding.get("missing") or outcome["cleanup"].get("success") is not True
            or ready.get("scoring_allowed") is not True):
        raise E2EError("EXECUTION_READY_PROVENANCE_INVALID")
    return ready


def _worker(root: Path, store: BatchStore, item: dict, manifest: dict, unit: dict, task: dict,
            config: AgentCubeConfig, stop, driver_factory=None):
    driver_type = driver_factory or driver_for(unit)
    driver = driver_type(batch_root=root, store=store, item=item, task=task, unit=unit, config=config, stop_event=stop)
    execution = inside(root, item["execution_root"])
    try:
        if item.get("rerun_request_id"):
            driver.preflight()
        current = store.get(item["key"])
        validate_execution_runtime(current, driver.config.public())
        failure_file = execution / "original/metadata/failure.json"
        if ((execution / "backups/backup-receipt.json").exists() and failure_file.is_file()
                and not (execution / "original/metadata/result.json").exists()):
            receipt = verify_execution(execution)
            expected = {"batch_id": root.name + f"-r{item['run_index']:04d}", "unit_id": item["unit_id"],
                        "task_id": item["task_id"], "attempt_id": item["attempt_id"]}
            if receipt["identity"] != expected:
                raise E2EError("SEALED_FAILURE_IDENTITY_MISMATCH")
            failure = read_json(failure_file)
            final_phase = failure.get("execution_phase", "FAILED")
            current = store.update(item["key"], final_phase, error=failure)
        if current["phase"] in {"FAILED", "CANCELLED"}:
            if retained(current):
                return
            try:
                cleanup = driver.client.delete_session(current["session_id"])
            except PlatformError as error:
                cleanup = {"confirmed": False, "error": str(error)}
            store.update(item["key"], current["phase"], resource_held=not cleanup["confirmed"], cleanup=cleanup)
            return
        identity_error = None
        try:
            if (execution / "execution-ready.json").exists():
                ready = verify_ready(root, item, manifest)
                store.publish_ready(item["key"], ready)
            else:
                # A completed seal can be resumed into publication without calling run again.
                if (execution / "backups/backup-receipt.json").exists():
                    _reconcile_sealed(root, store, item, manifest, unit, task)
                else:
                    outcome = driver.execute()
                    _publish(root, store, store.get(item["key"]), manifest, unit, task, outcome)
        except UnverifiedACode as exc:
            identity_error = {"code": str(exc), "message": "执行结果已封存，未取得本轮 ACode 运行进程证明，禁止评分"}
        row = store.get(item["key"])
        cleanup = row.get("cleanup")
        if row.get("resource_held") and row.get("session_id"):
            try:
                cleanup = driver.client.delete_session(row["session_id"])
            except PlatformError as error:
                cleanup = {"confirmed": False, "error": str(error)}
        store.update(item["key"], "NEEDS_ATTENTION" if identity_error else "COMPLETED",
                     resource_held=bool(row.get("resource_held") and not (cleanup or {}).get("confirmed")),
                     cleanup=cleanup, error=identity_error, observer_paused=False, finished_at=utc_now())
    except (ObservationPaused, PlatformError, sqlite3.OperationalError, StateDatabaseError) as error:
        row = store.get(item["key"])
        if isinstance(error, StateDatabaseError) and (row["attempt_id"] != item["attempt_id"]
                or row["phase"] in {"COMPLETED", "FAILED", "CANCELLED"}):
            # A lost COMMIT reply can follow a successful terminal write.
            return
        created = error.created if isinstance(error, SessionStateWriteError) else {}
        uncertain = (isinstance(error, ObservationPaused) or getattr(error, "uncertain", False)
                     or ((is_sqlite_busy(error) or isinstance(error, StateDatabaseError)) and bool(row.get("creation_intent_at")))
                     or bool(row.get("dispatch_armed_at")) or row.get("report", {}).get("status") == "completed")
        if uncertain:
            phase = "NEEDS_ATTENTION" if row.get("creation_intent_at") else "PENDING"
            store.update(item["key"], phase, resource_held=row["resource_held"] if row.get("creation_intent_at") else False,
                         error=_error_record(error),
                         observer_paused=isinstance(error, ObservationPaused), **created)
        else:
            _failure(root, store, item, driver, error)
    except Exception as error:
        row = store.get(item["key"])
        binding_failure = (isinstance(error, E2EError)
                           and str(error).split(":", 1)[0] == "TASK_NATIVE_BINDING_AMBIGUOUS")
        if row.get("report", {}).get("status") == "completed" and (
            binding_failure or isinstance(error, PromptVerificationError)
        ):
            # A deterministic parser rejection is not an unknown remote job.
            # The failure path must stop the owned processes, collect and seal
            # diagnostic evidence before retention can free the execution slot.
            # Any incomplete salvage still becomes NEEDS_ATTENTION below.
            _failure(root, store, item, driver, error)
        elif row.get("report", {}).get("status") == "completed":
            store.update(item["key"], "NEEDS_ATTENTION", error=_error_record(error))
        else:
            _failure(root, store, item, driver, error)
    finally:
        try:
            _reconcile_attention_resource(store, item['key'], driver)
        finally:
            driver.client.close()


def _reconcile_attention_resource(store, key, driver):
    row = store.get(key)
    confirm = getattr(driver.client, 'confirm_session_absent', None)
    if (row['phase'] != 'NEEDS_ATTENTION' or not row['resource_held'] or not row.get('session_id')
            or row.get('runtime') != driver.config.public() or not callable(confirm)):
        return
    try:
        proof = confirm(row['session_id'])
        if (isinstance(proof, dict) and proof.get('confirmed') is True
                and proof.get('session_id') == row['session_id']):
            store.update(key, 'NEEDS_ATTENTION', resource_held=False, cleanup=proof)
    except (PlatformError, OSError, ValueError):
        # A missing file, timeout or rejected lookup is not proof of absence.
        pass


def _failure(root, store, item, driver, error, *, final_phase="FAILED"):
    row = store.get(item["key"])
    message = str(redact(str(error), driver.config.auth_token))
    failure = {**_error_record(error), "message": message, "report_status": row.get("report", {}).get("status")}
    if failure["report_status"] == "completed" and message.split(":", 1)[0] == "TASK_NATIVE_BINDING_AMBIGUOUS":
        failure["failure_stage"] = "native_trace_validation"
    if isinstance(error,PlatformError):
        failure["fault_domain"]="agentcube"
        if error.platform_code:failure["platform_code"]=error.platform_code
    if final_phase == "CANCELLED":
        failure["execution_phase"] = final_phase
    try:
        capture = getattr(type(driver), "capture_failure_scene", None)
        # Native products store the prepared credential in their own profile.
        # Release desktops whose profiles contain credentials supplied for this run.
        private_profile = driver.unit.get("custom_model") or has_login_step(getattr(driver, "preprocess_recipe", None))
        retention = 0 if private_profile else load_batch(root)["plan"].get("failure_retention_seconds", 0)
        if final_phase == "FAILED" and capture and retention:
            driver.capture_failure_scene()
        preservation = driver.salvage()
        atomic_json(driver.staging / "metadata/failure.json", failure)
        if row.get("dispatch_armed_at") and not preservation.get("complete"):
            store.update(item["key"], "NEEDS_ATTENTION", error=failure, preservation=preservation,
                         preservation_error="FAILED_EXECUTION_COLLECTION_INCOMPLETE")
            return
        seal_execution(driver.root, {"batch_id": root.name + f"-r{item['run_index']:04d}", "unit_id": item["unit_id"],
                                     "task_id": item["task_id"], "attempt_id": item["attempt_id"]})
        screenshot = next(iter(screenshots(driver.root / "original").values()), None)
        # Before dispatch there may be diagnostic files but no run output to retain.
        if final_phase == "FAILED" and preservation.get("complete") and preserve_failure(store, item["key"], driver.config.public(),
                retention, failure=failure, preservation=preservation,
                screenshot=screenshot.relative_to(root).as_posix() if screenshot else None):
            return
        cleanup = None
        if row.get("session_id"):
            cleanup = driver.client.delete_session(row["session_id"])
        store.update(item["key"], final_phase, resource_held=bool(row.get("session_id") and row.get("resource_held") and not (cleanup or {}).get("confirmed")),
                     error=failure, cleanup=cleanup, preservation=preservation,
                     preservation_error=None, finished_at=utc_now())
    except Exception as backup_error:
        store.update(item["key"], "NEEDS_ATTENTION", error=failure,
                     preservation_error=str(redact(str(backup_error), driver.config.auth_token)))


def run_batch(root: Path, config: AgentCubeConfig, *, unit_ids: list[str] | None = None,
              task_ids: list[str] | None = None, driver_factory=None, progress=None, rerun_case: dict | None = None,
              cancel_before_dispatch: bool = False, recovery: dict | None = None,
              rerun_selection: dict | None = None, drain_request=None) -> dict:
    if rerun_selection is not None and (rerun_case is not None or unit_ids or task_ids):
        raise E2EError("RERUN_SELECTION_SCOPE_CONFLICT")
    from src import dispatch_control
    from . import rerun_intents
    original_intent=dispatch_control.read(root)
    manifest = load_batch(root)
    store = BatchStore(root)
    units = {unit["unit_id"]: unit for unit in manifest["units"]}
    tasks = {task["task_id"]: task for task in manifest["tasks"]}
    if unit_ids and set(unit_ids) - set(units):
        raise E2EError("UNIT_SELECTION_UNKNOWN")
    selected = set(unit_ids or units)
    selected_tasks = set(task_ids or ())
    selected_keys = set()
    if selected_tasks and not selected_tasks <= {task for unit_id in selected for task in units[unit_id]['task_ids']}:
        raise E2EError('TASK_RESUME_SELECTION_UNKNOWN')

    def selected_row(row):
        if drain_request and row.get("rerun_request_id") != drain_request:
            return False
        if row.get("interruption_id"):
            return False
        if (row["phase"] == "NEEDS_ATTENTION" and not row.get("resource_held")
                and (row.get("error") or {}).get("code") == "ASTUDIO_LIVE_ACODE_IDENTITY_UNVERIFIED"):
            return False
        return (row['unit_id'] in selected and (not selected_tasks or row['task_id'] in selected_tasks)
                and (not selected_keys or row['key'] in selected_keys))
    stop = threading.Event()
    from .windows_preprocess import PayloadCache
    with _execution_heartbeat(root) as heartbeat, tempfile.TemporaryDirectory(prefix="wcb-packages-") as directory:
        store.payload_cache = PayloadCache(directory)
        if recovery is not None:
            if rerun_case is not None or rerun_selection is not None or unit_ids or task_ids:
                raise E2EError("RECOVERY_MUST_PRESERVE_BATCH_SCOPE")
            from .recovery import register_recovery
            with controller_lock(root, "scoring-queue"):
                register_recovery(root, recovery)
        if rerun_case is not None or rerun_selection is not None:
            from .preprocessing import budget
            options = (rerun_selection or {}).get("run_options", {})
            for item in store.rows():
                if item["key"] not in (rerun_selection or {}).get("execution_keys", []):
                    continue
                unit = units[item["unit_id"]]
                rerun_intents.validate_unit_concurrency(unit, options)
                if "timeout_seconds" in options and config.required_expire_ttl(
                    options["timeout_seconds"], budget(unit), failure_retention_seconds=manifest["plan"].get("failure_retention_seconds", 0)
                ) > config.expire_ttl:
                    raise E2EError("PLATFORM_TTL_TOO_SHORT_FOR_TIMEOUT")
            with controller_lock(root, "scoring-queue"):
                receipt = (store.rerun_selected(**rerun_selection) if rerun_selection is not None
                           else store.rerun_case(**rerun_case))
            selected_keys.update(receipt["attempts"])
            if cancel_before_dispatch:
                for item in store.rows():
                    if item["key"] in selected_keys and item["phase"] == "PENDING":
                        store.update(item["key"], "CANCELLED", resource_held=False,
                                     cancellation_requested_at=utc_now(), finished_at=utc_now())
        if (rerun_case is not None or rerun_selection is not None or (recovery or {}).get('rerun_keys')) and not os.environ.get('WCB_DISPATCH_MANAGED'):
            if original_intent['desired']=='cancelled':
                try:
                    dispatch_control.request(root,'continue',new_work=True,expected_generation=original_intent['generation'])
                except ValueError as error:
                    if str(error)!='DISPATCH_CONTROL_GENERATION_CHANGED':raise
        from .preparation import _revision
        revision = _revision(Path(__file__).resolve().parents[2])
        errors = []
        checked = set()
        initial_rows = store.rows()
        for item in initial_rows:
            heartbeat()
            if not selected_row(item) or item["phase"] in {"COMPLETED", "FAILED", "CANCELLED"}:
                continue
            pair = (item["unit_id"], item["task_id"], digest(item.get("sandbox_template_override")),
                    (item.get("run_options") or {}).get("timeout_seconds"))
            if pair in checked:
                continue
            checked.add(pair)
            factory = driver_factory or driver_for(units[item["unit_id"]])
            driver = factory(batch_root=root, store=store, item=item, task=tasks[item["task_id"]],
                             unit=units[item["unit_id"]], config=config, stop_event=stop)
            try:
                driver.preflight()
            except E2EError as error:
                errors.append({"unit_id": item["unit_id"], "task_id": item["task_id"], "error": str(error)})
            finally:
                driver.client.close()
        atomic_json(root / "control/preflight.json", {"valid": not errors, "errors": errors, "at": utc_now()})
        if errors:
            raise E2EError("BATCH_PREFLIGHT_FAILED: " + str(root / "control/preflight.json"))
        initial_capacity = manifest["plan"]["execution_concurrency"]
        base_capacity = initial_capacity
        if drain_request:
            base_capacity = rerun_intents.concurrency(store, drain_request, initial_capacity)
        elif rerun_selection:
            base_capacity = rerun_selection.get("run_options", {}).get("concurrency", initial_capacity)
        seen = {}
        futures = {}
        cursor = 0
        interrupted = False
        store_failures = 0

        def publish_progress():
            nonlocal cursor
            try:
                events = store.export_events()
            except (StateDatabaseError, sqlite3.OperationalError) as error:
                if not _transient_store_error(error):
                    raise
                # The next poll can read from the last delivered cursor.
                logging.getLogger(__name__).warning("Event export deferred for batch %s: %s", root.name, error)
                return
            if progress:
                for event in events:
                    if event["sequence"] > cursor:
                        progress(event)
                        cursor = event["sequence"]

        # Workers are created lazily. The batch and rerun budgets below govern admission.
        with ThreadPoolExecutor(max_workers=max(1, len(initial_rows))) as pool:
            while True:
                try:
                    heartbeat()
                    with dispatch_control.gate(root):
                        rerun_intents.apply_waiting(store, revision, {key for key, _ in futures.values()},
                                                   dispatch_control.read(root), drain_request)
                    rows = store.rows()
                    # Unknown jobs retain their own resource reservation. They
                    # must not block unrelated cases with available capacity.
                    batch_blocked = any(seen.get(row["key"]) == row["attempt_id"] and (row.get("error") or {}).get("fault_scope") == "batch"
                                        for row in rows)
                    held = sum(execution_held(row) for row in rows)
                    active_units = Counter(unit for _, unit in futures.values())
                    requests = {row["key"]: row.get("rerun_request_id") for row in rows}
                    active_requests = Counter(requests[key] for key, _ in futures.values())
                    held_units = Counter(row["unit_id"] for row in rows if execution_held(row))
                    held_requests = Counter(requests[row["key"]] for row in rows if execution_held(row))
                    waiting_for_serial = False
                    from src import dispatch_control
                    dispatch = dispatch_control.read(root)
                    capacity = max(base_capacity, max((
                        (row.get("run_options") or {}).get("concurrency", 0)
                        for row in rows if selected_row(row)
                        and (row["phase"] not in rerun_intents.TERMINAL or execution_held(row))
                        and (dispatch["desired"] == "running" or rerun_intents.allowed_while_paused(row, dispatch))
                    ), default=0))
                    for row in rows:
                        key, unit_id = row["key"], row["unit_id"]
                        if (not selected_row(row) or seen.get(key) == row["attempt_id"] or stop.is_set()
                                or (dispatch["desired"] != "running" and not rerun_intents.allowed_while_paused(row, dispatch))):
                            continue
                        resumable = row["phase"] in {"RESERVED", "CREATING", "PREPARING", "RUNNING", "COLLECTING", "SEALING", "NEEDS_ATTENTION"} or execution_held(row)
                        if row["phase"] != "PENDING" and not resumable:
                            continue
                        request_id = requests[key]
                        override = (row.get("run_options") or {}).get("concurrency")
                        limit = override or initial_capacity
                        unit_limit = units[unit_id]["max_concurrency"]
                        if request_id and override and units[unit_id]["harness"] != "doubaowork":
                            unit_limit = override
                        if active_requests[request_id] >= limit:
                            continue
                        if len(futures) >= capacity or active_units[unit_id] >= unit_limit:
                            continue
                        if row["phase"] == "PENDING" and (batch_blocked or held >= capacity
                                or held_units[unit_id] >= unit_limit or held_requests[request_id] >= limit):
                            continue
                        with dispatch_control.gate(root):
                            latest_dispatch = dispatch_control.read(root)
                            rerun_intents.apply_waiting(store, revision, {k for k, _ in futures.values()}, latest_dispatch, drain_request)
                            latest_row = store.get(key)
                            if (latest_row["attempt_id"] != row["attempt_id"] or
                                    latest_row.get("rerun_request_id") != row.get("rerun_request_id")):
                                waiting_for_serial = True
                                continue
                            if latest_dispatch['desired'] != 'running' and not rerun_intents.allowed_while_paused(row, latest_dispatch):
                                continue
                            was_pending = row["phase"] == "PENDING"
                            if units[unit_id]["harness"] == "doubaowork":
                                admitted = doubao_serial.admit(root, store, row)
                                if admitted is None:
                                    waiting_for_serial = True
                                    if row.get("dispatch_wait_reason") != "doubaowork_serial":
                                        store.update(key, row["phase"], dispatch_wait_reason="doubaowork_serial")
                                    continue
                                row = admitted
                            elif was_pending:
                                row = store.update(key, "RESERVED", resource_held=True)
                            seen[key] = row["attempt_id"]
                            if was_pending:
                                held += 1
                                held_units[unit_id] += 1
                                held_requests[request_id] += 1
                            future = pool.submit(_worker, root, store, row, manifest, units[unit_id], tasks[row["task_id"]], config, stop, driver_factory)
                            futures[future] = (key, unit_id)
                            active_units[unit_id] += 1
                            active_requests[request_id] += 1
                    if not futures:
                        if waiting_for_serial and dispatch_control.read(root)['desired'] == 'running' and not stop.is_set():
                            stop.wait(2)
                            continue
                        break
                    done, _ = wait(futures, timeout=1, return_when=FIRST_COMPLETED)
                    for future in done:
                        try:
                            future.result()
                        except (StateDatabaseError, sqlite3.OperationalError) as error:
                            if not _transient_store_error(error):
                                raise
                            key, _ = futures[future]
                            current = store.get(key)
                            if current["attempt_id"] == seen[key] and current["phase"] not in rerun_intents.TERMINAL:
                                # A lost write may have committed. Fence this attempt
                                # for original-job inspection, without reissuing it.
                                store.update(key, "NEEDS_ATTENTION", error=_error_record(error))
                        futures.pop(future)
                    publish_progress()
                    store_failures = 0
                except (StateDatabaseError, sqlite3.OperationalError) as error:
                    if not _transient_store_error(error) or store_failures >= SCHEDULER_STORE_RETRIES:
                        raise
                    store_failures += 1
                    # Retry the poll outside the dispatch gate. Keep seen and
                    # futures so an already submitted attempt cannot run twice.
                    logging.getLogger(__name__).warning(
                        "Execution store busy batch=%s request=%s active=%d retry=%d/%d error=%s",
                        root.name, drain_request, len(futures), store_failures, SCHEDULER_STORE_RETRIES, error,
                    )
                    # A lost connection may outlast a short SQL lock. Keep
                    # the controller heartbeat and recheck durable ownership.
                    delay = min(30, 5 * (2 ** store_failures - 1)) if isinstance(error, StateDatabaseError) else store_failures
                    stop.wait(delay)
                except KeyboardInterrupt:
                    interrupted = True
                    stop.set()
        summary = store.summary()
        summary.update(batch_id=root.name, interrupted=interrupted,
                       status="NEEDS_ATTENTION" if summary["execution_resources_held"] or any(
                           row["phase"] in {"NEEDS_ATTENTION", "RESERVED", "CREATING", "PREPARING", "RUNNING", "COLLECTING", "SEALING"}
                           for row in summary["executions"]) else "FAILED" if summary["phase_counts"].get("FAILED")
                       else "COMPLETED" if all(row["phase"] == "COMPLETED" for row in summary["executions"]) else "PENDING")
        atomic_json(root / "batch-summary.json", summary)
        publish_progress()
        return summary


def cleanup_batch(root: Path, config: AgentCubeConfig, *, cancel: bool = False) -> dict:
    if cancel:
        return cancel_batch(root, config)
    load_batch(root)
    store = BatchStore(root)
    with controller_lock(root):
        for retained_item in store.retentions():
            reap(root, config, attempt_id=retained_item["attempt_id"], force=True)
        for item in store.rows():
            if not item["resource_held"]:
                continue
            if not item.get("session_id"):
                raise E2EError("UNKNOWN_SESSION_REQUIRES_PLATFORM_RECONCILIATION")
            completed = item["phase"] in {"COMPLETED", "FAILED", "CANCELLED"}
            if not completed and not cancel:
                raise E2EError("ACTIVE_EXECUTION_REQUIRES_EXPLICIT_CANCEL")
            if completed and item["phase"] != "CANCELLED" and not cancel:
                verify_backup(inside(root, item["execution_root"]))
            runtime = AgentCubeConfig(**{**item["runtime"], "auth_token": config.auth_token})
            if runtime.user_id != config.user_id or runtime.app_id != config.app_id:
                raise E2EError("CLEANUP_ACCOUNT_MISMATCH")
            client = AgentCubeClient(runtime)
            try:
                receipt = client.delete_session(item["session_id"])
                store.update(item["key"], item["phase"] if completed else "CANCELLED", resource_held=not receipt["confirmed"],
                             cleanup=receipt, cancellation_requested_at=utc_now() if cancel else None)
            finally:
                client.close()
    return store.summary()


def cancel_batch(root: Path, config: AgentCubeConfig, driver_factory=None) -> dict:
    """Stop new dispatch and seal owned evidence before releasing dispatched VMs."""
    manifest = load_batch(root)
    store = BatchStore(root)
    units = {unit["unit_id"]: unit for unit in manifest["units"]}
    tasks = {task["task_id"]: task for task in manifest["tasks"]}
    stop = threading.Event()
    with controller_lock(root):
        for item in store.rows():
            # Investigative scenes retain their independent release action and
            # deadline; cancelling dispatch does not release sealed scenes.
            if retained(item):
                continue
            if not item.get("session_id"):
                if item.get("creation_intent_at"):
                    store.update(item["key"], "NEEDS_ATTENTION", error={"code": "UNKNOWN_SESSION_REQUIRES_PLATFORM_RECONCILIATION"})
                elif item["phase"] not in {"COMPLETED", "FAILED", "CANCELLED"}:
                    store.update(item["key"], "CANCELLED", resource_held=False, cancellation_requested_at=utc_now())
                continue
            if not item["resource_held"]:
                continue
            runtime = item.get("runtime") or config.public()
            if runtime.get("user_id") != config.user_id or runtime.get("app_id") != config.app_id:
                raise E2EError("CLEANUP_ACCOUNT_MISMATCH")
            frozen = AgentCubeConfig(**{**runtime, "auth_token": config.auth_token})
            unit, task = units[item["unit_id"]], tasks[item["task_id"]]
            execution = inside(root, item["execution_root"])
            if (execution / "backups/backup-receipt.json").exists() or item.get("report", {}).get("status") == "completed":
                _worker(root, store, item, manifest, unit, task, frozen, stop, driver_factory)
                continue
            factory = driver_factory or driver_for(unit)
            driver = factory(batch_root=root, store=store, item=item, task=task, unit=unit, config=frozen, stop_event=stop)
            try:
                _failure(root, store, item, driver, E2EError("CANCEL_REQUESTED"), final_phase="CANCELLED")
            finally:
                driver.client.close()
        store.export_events()
    return store.summary()
