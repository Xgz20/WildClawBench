"""Close the scheduling authority of an exited execution observer."""
import json
from .common import E2EError, identifier, inside, utc_now
from .rerun_intents import PREFIX, TERMINAL
from .session_receipts import read_created_session
from .store import BatchStore, controller_lock

CAPABILITY = "execution-observer-interruption-v1"
SCHEMA = "wildclawbench.execution-observer-interruption/v1"
ERROR = "EXECUTION_OBSERVER_INTERRUPTED"


def close_interrupted(root, interruption_id, *, request_id=None):
    """Keep sealed results, release unstarted rounds and hold unknown resources."""
    from .engine import UnverifiedACode, _reconcile_sealed, load_batch, verify_ready
    from .execution_templates import effective_unit

    receipt_key = "execution-interruption:" + identifier(interruption_id, "interruption_id")
    if request_id is not None:
        identifier(request_id, "request_id")
    with controller_lock(root, require_expired=True), controller_lock(root, "scoring-queue"):
        manifest = load_batch(root)
        store = BatchStore(root)
        with store.read_transaction() as db:
            prior = db.one("metadata", "`key`=?", (receipt_key,), fields="value")
            if prior:
                receipt = json.loads(prior[0])
                if receipt["request_id"] != request_id:
                    raise E2EError("EXECUTION_INTERRUPTION_REQUEST_CONFLICT")
                return receipt
            registrations = db.select("metadata", "`key` LIKE ?", (PREFIX + "%",), fields="`key`,value")
        rows = [row for row in store.rows() if request_id is None or row.get("rerun_request_id") == request_id]
        intents = {r["key"]: json.loads(r["value"]) for r in registrations
                   if request_id is None or r["key"] == PREFIX + request_id}
        units = {unit["unit_id"]: unit for unit in manifest["units"]}
        tasks = {task["task_id"]: task for task in manifest["tasks"]}
        for row in rows:
            if row["phase"] in TERMINAL:
                continue
            execution = inside(root, row["execution_root"])
            try:
                if (execution / "execution-ready.json").is_file():
                    store.publish_ready(row["key"], verify_ready(root, row, manifest))
                elif ((execution / "backups/backup-receipt.json").is_file()
                      and (execution / "original/metadata/result.json").is_file()):
                    unit = effective_unit(units[row["unit_id"]], row)
                    _reconcile_sealed(root, store, row, manifest, unit, tasks[row["task_id"]])
                else:
                    continue
            except UnverifiedACode as error:
                store.update(row["key"], "NEEDS_ATTENTION", error={"code": str(error)}, finished_at=utc_now())
                continue
            except (E2EError, OSError, ValueError) as error:
                store.update(row["key"], row["phase"], preservation_error=str(error))
                continue
            store.update(row["key"], "COMPLETED", error=None, finished_at=row.get("finished_at") or utc_now())

        affected = {row["key"]: row["attempt_id"] for row in rows}
        created_sessions = {}
        for row in rows:
            try:
                created = read_created_session(inside(root, row["execution_root"]), row)
            except (E2EError, OSError, ValueError, KeyError):
                # An unreadable receipt leaves creation unresolved for this round.
                continue
            if created:
                created_sessions[row["attempt_id"]] = created
        changed = []
        with store.transaction() as db:
            for entry in db.select("executions", tail="ORDER BY ordinal"):
                row = store._row(entry)
                key = row["key"]
                if affected.get(key) != row["attempt_id"] or row["phase"] in TERMINAL:
                    continue
                queued = not (row.get("creation_intent_at") or row.get("session_id") or row.get("dispatch_armed_at"))
                phase = "PENDING" if queued else "NEEDS_ATTENTION"
                held = not queued
                data = json.loads(entry["data"])
                data.pop("rerun_request_id", None)
                data.pop("selected_only_generation", None)
                error = {"code": ERROR, "message": "执行观察器中断，轮次尚未派发" if queued else "执行观察器中断，需核验原沙箱"}
                if not row.get("session_id"):
                    data.update(created_sessions.get(row["attempt_id"], {}))
                data.update(error=error, interruption_id=interruption_id, updated_at=utc_now())
                db.update("executions", "phase=?,resource_held=?,data=?", "`key`=?", (phase, held, json.dumps(data), key))
                db.insert("events", (utc_now(), "EXECUTION_INTERRUPTED", key, json.dumps(error)))
                changed.append({"execution_key": key, "attempt_id": row["attempt_id"], "stage": phase})
            keys = {row["execution_key"] for row in changed}
            for key, intent in intents.items():
                for execution_key, info in intent["rounds"].items():
                    if info["state"] == "waiting" or (info["state"] == "admitted" and execution_key in keys):
                        info.update(state="skipped", reason="observer_interrupted")
                db.update("metadata", "value=?", "`key`=?", (json.dumps(intent), key))
            receipt = {"schema": SCHEMA, "batch_id": root.name, "request_id": request_id,
                       "interruption_id": interruption_id, "changed": changed}
            db.insert("metadata", (receipt_key, json.dumps(receipt)))
        store.export_events()
        return receipt
