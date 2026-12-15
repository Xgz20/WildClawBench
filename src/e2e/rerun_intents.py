"""Durable per-round requests consumed under the existing execution controller lock."""

import json
import sqlite3

from .batch_sql import StateDatabaseError
from .common import E2EError, digest, identifier, inside, read_json, utc_now
from .execution_templates import effective_unit
from .preprocessing import budget
from .retention import execution_held
from .store import BatchStore, retry_state_read

PREFIX = "round-rerun:"
REGISTRATION_SCHEMA = "wildclawbench.rerun-registration-status/v1"
TERMINAL = {"COMPLETED", "FAILED", "CANCELLED", "NEEDS_ATTENTION"}


def validate_unit_concurrency(unit, options):
    if unit["harness"] == "doubaowork" and options.get("concurrency", 1) > 1:
        raise E2EError("RERUN_UNIT_CONCURRENCY_LIMIT")


def register(store, manifest, request, control, config):
    request_id = identifier(request["request_id"], "request_id")
    keys = request["execution_keys"]
    confirmed = request.get("confirmed_completed")
    if confirmed is not None and (not isinstance(confirmed, list) or set(confirmed) - set(keys)):
        raise E2EError("RERUN_CONFIRMED_COMPLETED_INVALID")
    expected = request["expected_attempts"]
    if not keys or set(expected) != set(keys) or len(set(keys)) != len(keys):
        raise E2EError("RERUN_EXPECTED_ATTEMPTS_INVALID")
    units = {u["unit_id"]: u for u in manifest["units"]}
    options = request.get("run_options", {})
    overrides = request.get("template_overrides", {})
    if set(options) - {"concurrency", "timeout_seconds"} or any(
        type(v) is not int or v < 1 for v in options.values()
    ):
        raise E2EError("RERUN_RUNTIME_INVALID")
    with store.transaction() as db:
        previous = db.one("metadata", "`key`=?", (PREFIX + request_id,), fields="value")
        if previous:
            intent = json.loads(previous[0])
            if digest(intent["request"]) != digest(request):
                raise E2EError("RERUN_REQUEST_CONFLICT")
            return
        selected = {}
        unit_ids = set()
        for key in keys:
            raw = db.one("executions", "`key`=?", (key,))
            if not raw or (row := store._row(raw))["attempt_id"] != expected[key]:
                raise E2EError("RERUN_EXECUTION_VERSION_CONFLICT")
            unit = units[row["unit_id"]]
            unit_ids.add(row["unit_id"])
            validate_unit_concurrency(unit, options)
            if (
                "timeout_seconds" in options
                and config.required_expire_ttl(
                    options["timeout_seconds"],
                    budget(unit),
                    failure_retention_seconds=manifest["plan"].get(
                        "failure_retention_seconds", 0
                    ),
                )
                > config.expire_ttl
            ):
                raise E2EError("PLATFORM_TTL_TOO_SHORT_FOR_TIMEOUT")
            if overrides:
                if (
                    row["unit_id"] not in overrides
                    or "harness" not in overrides[row["unit_id"]]
                ):
                    raise E2EError("RERUN_TEMPLATE_OVERRIDES_INVALID")
                effective_unit(
                    unit, {"sandbox_template_override": overrides[row["unit_id"]]}
                )
            selected[key] = {"state": "waiting", "original_phase": row["phase"]}
        if overrides and set(overrides) != unit_ids:
            raise E2EError("RERUN_TEMPLATE_OVERRIDES_INVALID")
        for record in db.select("metadata", "`key` LIKE ?", (PREFIX + "%",), fields="value"):
            other = json.loads(record[0])
            for key in selected.keys() & other["rounds"].keys():
                info = other["rounds"][key]
                if info["state"] == "admitted":
                    current = store._row(
                        db.one("executions", "`key`=?", (key,))
                    )
                    if (
                        current["attempt_id"] == info["attempt_id"]
                        and current["phase"] not in TERMINAL
                    ):
                        raise E2EError("RERUN_ROUND_ALREADY_SCHEDULED")
                if info["state"] == "waiting":
                    raise E2EError("RERUN_ROUND_ALREADY_SCHEDULED")
        intent = {
            "request": request,
            "rounds": selected,
            "generation": control["generation"],
            "desired": control["desired"],
            "created_at": utc_now(),
        }
        db.insert("metadata", (PREFIX + request_id, json.dumps(intent)))
        db.insert("events", (utc_now(), "EXECUTION_RERUN_SCHEDULED", None, json.dumps({"request_id": request_id, "keys": keys})))


def allowed_while_paused(row, dispatch):
    return (
        dispatch["desired"] in {"paused", "cancelled"}
        and row.get("selected_only_generation") == dispatch["generation"]
    )


def apply_waiting(store, revision, busy_keys, control, only_request=None):
    # A dedicated drain cannot admit other requests. Do not let their waiting
    # rounds force this poll into a write transaction on every scheduler tick.
    where, args = ("`key`=?", (PREFIX + only_request,)) if only_request else ("`key` LIKE ?", (PREFIX + "%",))
    with store.read_transaction() as db:
        records = db.select("metadata", where, args, fields="value")
        if not any(info["state"] == "waiting" for record in records
                   for info in json.loads(record[0])["rounds"].values()):
            return
    with store.transaction() as db:
        retentions = store._retentions_by_attempt(db)
        for record in db.select("metadata", where, args, fields="`key`,value", tail="ORDER BY rowid"):
            intent = json.loads(record["value"])
            req = intent["request"]
            if req["executor_revision"] != revision or (
                only_request and req["request_id"] != only_request
            ):
                continue
            paused_grant = (
                req.get("start_selected_only")
                and control["generation"] == intent["generation"]
            )
            after_cancel = (
                control["desired"] == intent.get("desired") == "cancelled"
                and control["generation"] == intent["generation"]
            )
            dirty = False
            for key, info in intent["rounds"].items():
                if info["state"] != "waiting" or key in busy_keys:
                    continue
                if control["desired"] == "cancelled" and not after_cancel:
                    info.update(state="skipped", reason="cancelled")
                elif control["desired"] == "paused" and not paused_grant:
                    continue
                else:
                    raw = db.one("executions", "`key`=?", (key,))
                    row = store._with_retention(store._row(raw), retentions)
                    if row["attempt_id"] != req["expected_attempts"][key]:
                        info.update(state="skipped", reason="version_changed")
                    elif (
                        row["phase"] == "COMPLETED"
                        and req["only_unsuccessful"]
                        and not (key in req["confirmed_completed"] if "confirmed_completed" in req
                                 else info["original_phase"] == "COMPLETED")
                    ):
                        info.update(state="skipped", reason="completed")
                    elif (
                        row["phase"] not in TERMINAL | {"PENDING"}
                        or execution_held(row)
                        or (row["phase"] == "NEEDS_ATTENTION" and row["resource_held"])
                    ):
                        continue
                    elif db.one("scoring", "`key`=? AND phase IN ('CLAIMED','RUNNING','NEEDS_ATTENTION')", (key,), fields="1"):
                        continue
                    else:
                        override = req.get("template_overrides", {}).get(row["unit_id"])
                        options = req.get("run_options", {})
                        if row["phase"] != "PENDING":
                            store._replace_attempts(
                                db,
                                [row],
                                req["request_id"],
                                revision,
                                template_override=override,
                                run_options=options,
                            )
                        elif row.get("session_id") or row.get("creation_intent_at"):
                            continue
                        data = json.loads(
                            db.one("executions", "`key`=?", (key,), fields="data")[0]
                        )
                        if override:
                            data["sandbox_template_override"] = override
                        data.update(
                            rerun_request_id=req["request_id"], run_options=options
                        )
                        if data.pop("interruption_id", None):
                            data.pop("error", None)
                        if paused_grant or after_cancel:
                            data["selected_only_generation"] = control["generation"]
                        else:
                            data.pop("selected_only_generation", None)
                        db.update("executions", "data=?", "`key`=?", (json.dumps(data), key))
                        info.update(state="admitted", attempt_id=data["attempt_id"])
                dirty = True
            if dirty:
                db.update("metadata", "value=?", "`key`=?", (json.dumps(intent), record["key"]))


@retry_state_read
def concurrency(store, request_id, initial):
    with store.read_transaction() as db:
        record = db.one("metadata", "`key`=?", (PREFIX + request_id,), fields="value")
        if not record:
            raise E2EError("RERUN_REQUEST_UNKNOWN")
        return json.loads(record[0])["request"].get("run_options", {}).get("concurrency", initial)


@retry_state_read
def status(store, request_id):
    with store.read_transaction() as db:
        record = db.one("metadata", "`key`=?", (PREFIX + request_id,), fields="value")
        if not record:
            raise E2EError("RERUN_REQUEST_UNKNOWN")
        intent = json.loads(record[0])
        for key, info in intent["rounds"].items():
            row = store._row(
                db.one("executions", "`key`=?", (key,))
            )
            if info["state"] == "admitted":
                info["state"] = (
                    "superseded"
                    if row["attempt_id"] != info["attempt_id"]
                    else row["phase"].lower()
                )
            info["phase"] = row["phase"]
            info["held"] = bool(row["resource_held"])
        return intent["rounds"]


def registration_status(root, request_id):
    """Read the immutable request registration without taking dispatch ownership."""
    key = PREFIX + identifier(request_id, "request_id")
    manifest = read_json(inside(root, "batch.json"))
    if manifest.get("schema") != "wildclawbench.sandbox-batch/v1" or manifest["plan"]["batch_id"] != root.name:
        raise E2EError("BATCH_IDENTITY_INVALID")
    store = BatchStore(root)
    try:
        with store.read_transaction() as db:
            manifest_sha = db.one("metadata", "`key`='plan_sha256'", fields="value")
            if not manifest_sha or manifest_sha[0] != digest(manifest):
                raise E2EError("BATCH_MANIFEST_DRIFT")
            exists = db.one("metadata", "`key`=?", (key,), fields="1") is not None
    except (sqlite3.Error, StateDatabaseError) as exc:
        raise E2EError("RERUN_REGISTRATION_STATUS_UNAVAILABLE") from exc
    return {"schema": REGISTRATION_SCHEMA, "batch_id": root.name, "request_id": request_id, "registered": exists}
