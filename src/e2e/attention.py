"""Reconcile stopped execution observers without dispatching work."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from .agentcube import AgentCubeConfig, AgentCubeClient, PlatformError
from .common import E2EError, atomic_json, digest, identifier, inside, utc_now
from .interruption import ERROR as OBSERVER_INTERRUPTED
from .session_receipts import read_created_session
from .store import BatchStore, controller_lock, refresh_controller_heartbeat

CAPABILITY = 'execution-attention-reconcile-v1'
SCHEMA = 'wildclawbench.execution-attention-reconciliation/v1'


BATCH_CAPABILITY = "execution-attention-reconcile-batch-v1"
CREATION_CAPABILITY = "execution-attention-reconcile-creation-v1"
BATCH_SCHEMA = "wildclawbench.execution-attention-batch-reconciliation/v1"
INSPECTION_WORKERS = 5


def _frozen_config(row, config):
    runtime = row.get("runtime")
    if (not isinstance(runtime, dict)
            or any(runtime.get(key) != getattr(config, key)
                   for key in ("user_id", "app_id", "workload_manager_url", "router_url"))):
        raise E2EError("ATTENTION_RUNTIME_IDENTITY_MISMATCH")
    try:
        return AgentCubeConfig(**{**runtime, "auth_token": config.auth_token})
    except (TypeError, ValueError) as exc:
        raise E2EError("ATTENTION_RUNTIME_IDENTITY_MISMATCH") from exc


def _publish_absence(store, key, receipt):
    store.update(key, "NEEDS_ATTENTION", resource_held=False, cleanup=receipt["proof"],
                 attention_reconciliation={field: receipt[field] for field in
                     ("schema", "status", "checked_at", "cancel_original", "attempt_id", "session_id")})


def _collect_interrupted_result(root, store, row, manifest, frozen, client_factory):
    from threading import Event
    from .engine import _worker

    job = (row.get("jobs") or {}).get("task-run") or {}
    error = row.get("error") or {}
    eligible = (error.get("code") == OBSERVER_INTERRUPTED or error.get("fault_domain") == "execution_store"
                or error.get("message") in {"ASTUDIO_LIVE_ACODE_IDENTITY_UNVERIFIED",
                                            "ADDITIONAL_NATIVE_ROLLOUTS_NEED_BINDING"})
    job_id = job.get("job_id")
    if (not eligible or not row.get("dispatch_armed_at") or not row.get("session_id")
            or not isinstance(job_id, str) or not job_id.startswith("task-run-") or "/" in job_id
            or job.get("remote_directory") != "/tmp/wcb-e2e-jobs/" + job_id):
        return None
    client = client_factory(frozen)
    try:
        if client.download(row["session_id"], job["remote_directory"] + "/exit_code").strip() != b"0":
            return None
        report = json.loads(client.download(row["session_id"], "/logs/artifacts/run/report.json"))
        if not isinstance(report, dict) or report.get("schema_version") != 2 or report.get("status") != "completed":
            return None
    except (PlatformError, OSError, ValueError):
        return None
    finally:
        client.close()
    unit = next(unit for unit in manifest["units"] if unit["unit_id"] == row["unit_id"])
    task = next(task for task in manifest["tasks"] if task["task_id"] == row["task_id"])
    # The original task-run job must already have a terminal receipt. The
    # standard worker can now collect and validate it without sending a prompt.
    _worker(root, store, row, manifest, unit, task, frozen, Event())
    current = store.get(row["key"])
    if current["phase"] == "COMPLETED":
        return {"status": "collected", "resource_held": current["resource_held"]}
    if (current["phase"] == "NEEDS_ATTENTION"
            and (current.get("error") or {}).get("code") == "ASTUDIO_LIVE_ACODE_IDENTITY_UNVERIFIED"):
        return {"status": "identity_unverified", "resource_held": current["resource_held"]}
    if current["phase"] == "FAILED":
        return {"status": "collection_failed", "resource_held": current["resource_held"]}
    return None


def reconcile_attention(root: Path, execution_key: str, expected_attempt_id: str, expected_session_id: str,
                        request_id: str, config: AgentCubeConfig, *, cancel_original=False, client_factory=None):
    from .engine import load_batch
    manifest = load_batch(root)
    identifier(request_id, 'request_id')
    store = BatchStore(root)
    with controller_lock(root):
        row = store.get(execution_key)
        if row['attempt_id'] != expected_attempt_id or row.get('session_id') != expected_session_id:
            raise E2EError('ATTENTION_EXECUTION_IDENTITY_CHANGED')
        if row['phase'] != 'NEEDS_ATTENTION':
            raise E2EError('ATTENTION_EXECUTION_NOT_STOPPED')
        result = {'schema': SCHEMA, 'execution_key': execution_key, 'attempt_id': expected_attempt_id,
                  'session_id': expected_session_id, 'cancel_original': bool(cancel_original)}
        if not row['resource_held']:
            return {**result, 'status': 'already_reconciled', 'resource_held': False, 'can_rerun': True}
        frozen = _frozen_config(row, config)
        if not cancel_original:
            collected = _collect_interrupted_result(root, store, row, manifest, frozen, client_factory or AgentCubeClient)
            if collected:
                store.export_events()
                return {**result, **collected, "can_rerun": not collected["resource_held"]}
        # This journal is outside staging/original. Existing collected evidence
        # stays in the old execution directory when a later rerun gets a new ID.
        journal = inside(root, row['execution_root']) / 'control' / ('attention-' + request_id + '.json')
        before = {**result, 'requested_at': utc_now(), 'runtime_sha256': digest(row['runtime']),
                  'prior_phase': row['phase'], 'prior_error': row.get('error'),
                  'prior_preservation_error': row.get('preservation_error'),
                  'execution_root': row['execution_root'], 'status': 'checking'}
        if journal.is_file():
            from .common import read_json
            saved = read_json(journal)
            if any(saved.get(key) != before[key] for key in result):
                raise E2EError('ATTENTION_REQUEST_CONFLICT')
        atomic_json(journal, before)
        client = (client_factory or AgentCubeClient)(frozen)
        proof = None
        try:
            if cancel_original:
                # Explicit operator intent: cancel only the recorded session.
                # No task commands, new session, or result handoff are created.
                deleted = client.delete_session(expected_session_id)
                if isinstance(deleted, dict) and deleted.get('confirmed') is True:
                    proof = {**deleted, 'session_id': expected_session_id, 'disposition': 'cancelled_by_operator'}
            if proof is None:
                try:
                    proof = client.confirm_session_absent(expected_session_id)
                except (PlatformError, OSError, ValueError):
                    proof = None
        except (PlatformError, OSError, ValueError):
            proof = None
        finally:
            client.close()
        confirmed = isinstance(proof, dict) and proof.get('confirmed') is True and proof.get('session_id') == expected_session_id
        if not confirmed:
            receipt = {**before, 'status': 'unconfirmed', 'resource_held': True, 'can_rerun': False,
                       'reason': '原任务或沙箱尚未确认结束；保留原占位，不重复派发', 'checked_at': utc_now()}
            atomic_json(journal, receipt)
            return receipt
        receipt = {**before, 'status': 'reconciled', 'resource_held': False, 'can_rerun': True,
                   'proof': proof, 'checked_at': utc_now()}
        atomic_json(journal, receipt)
        _publish_absence(store, execution_key, receipt)
        store.export_events()
        return receipt


def _inspect_session(frozen, sid, client_factory):
    client = None
    try:
        client = client_factory(frozen)
        proof = client.inspect_session(sid)
        if proof.get("session_id") == sid:
            if proof.get("confirmed") is True and proof.get("disposition") == "already_absent":
                return "reconciled", proof
            if proof.get("confirmed") is False and proof.get("disposition") == "present":
                return "present", None
    except (PlatformError, OSError, ValueError):
        pass
    finally:
        if client is not None:
            client.close()
    return "unconfirmed", None


def _dispatch_evidence(execution, row):
    return (any(row.get(field) for field in ("dispatch_armed_at", "jobs", "report", "observed_terminal_at",
                                        "preservation_error"))
            or any((execution / path).exists() for path in (
                "execution-ready.json", "backups/backup-receipt.json", "original",
                "staging/metadata/report.json", "staging/metadata/task-run-process.json")))


def reconciled_dispatch(execution, row):
    """Show the dispatch evidence without granting rerun or recovery permissions."""
    proof = row.get("attention_reconciliation") or {}
    if row["phase"] != "NEEDS_ATTENTION" or row["resource_held"] or proof.get("status") != "reconciled":
        return None
    if proof.get("attempt_id") != row["attempt_id"] or proof.get("session_id") != row.get("session_id"):
        return "unknown"
    if (row.get("report") or {}).get("status") == "completed":
        return "completed"
    return "unknown" if _dispatch_evidence(execution, row) else "not_sent"


def _inspect_creation(execution, row, frozen, client_factory):
    """Check the durable pre-dispatch boundary for a round without a bound session."""
    if _dispatch_evidence(execution, row):
        return {"status": "unconfirmed", "reason": "dispatch_cannot_be_ruled_out"}
    try:
        created = read_created_session(execution, row)
        requested = row.get("creation_session_id")
        sid = created["session_id"] if created else requested
        if sid is not None:
            identifier(sid, "session_id")
        intent_at = datetime.fromisoformat(row["creation_intent_at"])
        if (intent_at.tzinfo is None or type(frozen.create_timeout_seconds) is not int
                or type(frozen.expire_ttl) is not int or min(frozen.create_timeout_seconds, frozen.expire_ttl) <= 0):
            raise ValueError("invalid creation window")
        # Without an identity, wait out the frozen creation and expiry windows.
        # That limits overlap with a possible orphan, but does not prove its release.
        seconds = frozen.create_timeout_seconds + (0 if sid else frozen.expire_ttl)
        check_after = intent_at + timedelta(seconds=seconds)
    except (E2EError, OSError, OverflowError, ValueError, TypeError, KeyError):
        return {"status": "unconfirmed", "reason": "creation_evidence_invalid"}

    if not sid and ((row.get("error") or {}).get("code") != OBSERVER_INTERRUPTED
                    or not row.get("interruption_id") or row.get("created_at")):
        return {"status": "unconfirmed", "reason": "creation_evidence_invalid"}
    if sid:
        state, proof = _inspect_session(frozen, sid, client_factory)
        if state == "present":
            return {"status": state, "resolved_session_id": sid,
                    "created_at": created["created_at"] if created else None}
        if state == "unconfirmed":
            return {"status": state, "reason": "session_lookup_unconfirmed"}
        if created or datetime.now(timezone.utc) >= check_after:
            return {"status": "not_dispatched", "sandbox_disposition": "absent",
                    "resolved_session_id": sid, "proof": proof}
    elif datetime.now(timezone.utc) >= check_after:
        return {"status": "not_dispatched", "sandbox_disposition": "unknown"}
    return {"status": "unconfirmed", "reason": "creation_window_open", "check_after": check_after.isoformat()}


def inspect_attention_batch(root, targets, request_id, config, *, client_factory=None):
    from .engine import load_batch
    from .common import read_json

    manifest = load_batch(root)
    identifier(request_id, "request_id")
    fields = ("execution_key", "expected_attempt_id", "expected_session_id")
    if (not isinstance(targets, list) or not targets or any(
            not isinstance(target, dict) or set(target) != set(fields)
            or any(not isinstance(target[field], str) or not target[field] for field in fields[:2])
            or (target[fields[2]] is not None and (not isinstance(target[fields[2]], str) or not target[fields[2]]))
            for target in targets)):
        raise E2EError("ATTENTION_BATCH_INVALID_TARGETS")
    if len({target["execution_key"] for target in targets}) != len(targets):
        raise E2EError("ATTENTION_BATCH_DUPLICATE_EXECUTION")

    store = BatchStore(root)
    client_factory = client_factory or AgentCubeClient
    results = {}
    with controller_lock(root) as owner, ThreadPoolExecutor(max_workers=INSPECTION_WORKERS) as pool:
        active = {}
        for target in targets:
            key, attempt, sid = (target[field] for field in fields)
            receipt = {"schema": SCHEMA, "execution_key": key, "attempt_id": attempt,
                       "session_id": sid, "cancel_original": False}
            try:
                row = store.get(key)
            except E2EError:
                results[key] = {**receipt, "status": "skipped", "reason": "execution_changed"}
                continue
            if row["attempt_id"] != attempt or row.get("session_id") != sid or row["phase"] != "NEEDS_ATTENTION":
                results[key] = {**receipt, "status": "skipped", "reason": "execution_changed"}
                continue
            if not row["resource_held"]:
                prior = row.get("attention_reconciliation") or {}
                if prior.get("status") == "not_dispatched":
                    results[key] = {**receipt, **prior, "resource_held": False}
                elif sid is not None:
                    results[key] = {**receipt, "status": "already_reconciled", "resource_held": False}
                else:
                    results[key] = {**receipt, "status": "skipped", "reason": "creation_evidence_invalid"}
                continue
            try:
                frozen = _frozen_config(row, config)
            except E2EError:
                results[key] = {**receipt, "status": "unconfirmed", "resource_held": True,
                                "reason": "runtime_identity_mismatch"}
                continue
            journal = inside(root, row["execution_root"]) / "control" / ("attention-" + request_id + ".json")
            before = {**receipt, "status": "checking", "requested_at": utc_now(),
                      "runtime_sha256": digest(row["runtime"]), "prior_phase": row["phase"],
                      "execution_root": row["execution_root"]}
            if journal.is_file():
                saved = read_json(journal)
                if any(saved.get(field) != value for field, value in receipt.items()):
                    results[key] = {**receipt, "status": "skipped", "reason": "request_conflict"}
                    continue
            atomic_json(journal, before)
            if sid is None:
                future = pool.submit(_inspect_creation, inside(root, row["execution_root"]), row, frozen, client_factory)
            else:
                future = pool.submit(_inspect_session, frozen, sid, client_factory)
            active[future] = (key, journal, before, row, frozen)
        for future in as_completed(active):
            key, journal, before, row, frozen = active[future]
            refresh_controller_heartbeat(root, owner)
            if before["session_id"] is None:
                inspection = future.result()
                state = inspection["status"]
                result = {**before, **inspection, "resource_held": state != "not_dispatched", "checked_at": utc_now()}
                atomic_json(journal, result)
                if state == "not_dispatched":
                    evidence = {field: result[field] for field in ("status", "sandbox_disposition", "checked_at",
                                "resolved_session_id", "proof") if field in result}
                    store.update(key, "NEEDS_ATTENTION", resource_held=False, attention_reconciliation=evidence)
                elif state == "present":
                    store.update(key, "NEEDS_ATTENTION", session_id=result["resolved_session_id"],
                                 **({"created_at": result["created_at"]} if result["created_at"] else {}))
                results[key] = result
                continue
            state, proof = future.result()
            result = {**before, "status": state, "resource_held": state != "reconciled", "checked_at": utc_now()}
            if state == "present":
                collected = _collect_interrupted_result(root, store, row, manifest, frozen, client_factory)
                if collected:
                    result.update(collected)
            if state == "reconciled":
                result["proof"] = proof
            elif state == "unconfirmed":
                result["reason"] = "session_lookup_unconfirmed"
            atomic_json(journal, result)
            if state == "reconciled":
                _publish_absence(store, key, result)
            results[key] = result
        store.export_events()
    return {"schema": BATCH_SCHEMA, "rows": [results[target["execution_key"]] for target in targets]}
