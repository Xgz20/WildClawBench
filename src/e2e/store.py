"""Transactional batch state and crash-safe ownership for execution and scoring."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import socket
import sqlite3
import time
import uuid

from .common import E2EError, atomic_json, digest, read_json, utc_now


CONTROLLER_LEASE_SECONDS = 120
SQLITE_READ_TIMEOUT = 5
SQLITE_WRITE_TIMEOUT = 5
SQLITE_LOCK_ATTEMPTS = 6


def is_sqlite_busy(error):
    code = getattr(error, "sqlite_errorcode", None)
    return (isinstance(error, sqlite3.OperationalError) and code is not None
            and (code & 0xFF) in {sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED})


def _retry_busy(action):
    for attempt in range(SQLITE_LOCK_ATTEMPTS):
        try:
            return action()
        except sqlite3.OperationalError as error:
            if not is_sqlite_busy(error) or attempt + 1 == SQLITE_LOCK_ATTEMPTS:
                raise
            time.sleep(0.05 * (attempt + 1))


def _lease_times():
    now = datetime.now(timezone.utc)
    return {"heartbeat_at": now.isoformat(),
            "lease_expires_at": (now + timedelta(seconds=CONTROLLER_LEASE_SECONDS)).isoformat()}


def _lease_status(lease):
    if lease is None:
        return None
    status = "unknown"
    if lease.get("released_at"):
        status = "released"
    elif lease.get("lease_expires_at"):
        try:
            deadline = datetime.fromisoformat(lease["lease_expires_at"])
            status = "fresh" if deadline > datetime.now(timezone.utc) else "stale"
        except (TypeError, ValueError):
            status = "invalid"
    return {**lease, "lease_status": status}


def refresh_controller_heartbeat(batch_root: Path, owner: dict, name="execution"):
    path = batch_root / "control" / (name + "-owner.json")
    current = read_json(path)
    if current.get("instance_id") != owner["instance_id"] or current.get("released_at"):
        raise E2EError("CONTROLLER_HEARTBEAT_OWNER_MISMATCH")
    owner.update(_lease_times())
    atomic_json(path, owner)


@contextmanager
def controller_lock(batch_root: Path, name="execution", *, require_expired=False):
    directory = batch_root / "control"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (name + ".lock")
    with path.open("a+b") as stream:
        if stream.tell() == 0:
            stream.write(b"\0")
            stream.flush()
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise E2EError(f"CONTROLLER_ALREADY_RUNNING: {name}") from error
        owner_path = directory / (name + "-owner.json")
        if require_expired and owner_path.is_file():
            previous = _lease_status(read_json(owner_path))
            if previous["lease_status"] == "fresh":
                raise E2EError("EXECUTION_OBSERVER_LEASE_ACTIVE")
        owner = {"pid": os.getpid(), "host": socket.gethostname(), "instance_id": uuid.uuid4().hex,
                 "started_at": utc_now(), **_lease_times()}
        atomic_json(owner_path, owner)
        try:
            yield owner
        finally:
            released_at = utc_now()
            atomic_json(owner_path, {**owner, "released_at": released_at, "lease_expires_at": released_at})
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


class BatchStore:
    def __init__(self, root: Path):
        self.root = root
        self.path = root / "control/state.sqlite"

    @contextmanager
    def transaction(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=SQLITE_WRITE_TIMEOUT)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            _retry_busy(lambda: connection.execute("BEGIN IMMEDIATE"))
            yield connection
            # Retry the commit boundary without replaying the transaction body.
            _retry_busy(connection.commit)
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    @contextmanager
    def read_transaction(self):
        # Open an existing file with query-only SQL so SQLite can still recover
        # a hot rollback journal left by an interrupted writer.
        connection = sqlite3.connect(self.path.resolve().as_uri() + "?mode=rw", uri=True, timeout=SQLITE_READ_TIMEOUT)
        connection.row_factory = sqlite3.Row

        def begin_snapshot():
            connection.execute("BEGIN")
            try:
                # BEGIN defers the shared lock until the first actual read.
                connection.execute("SELECT name FROM sqlite_master LIMIT 1").fetchone()
            except sqlite3.OperationalError:
                connection.rollback()
                raise

        try:
            connection.execute("PRAGMA query_only=ON")
            _retry_busy(begin_snapshot)
            yield connection
        finally:
            connection.close()

    def initialize(self, plan: dict, items: list[dict]):
        with self.transaction() as db:
            db.execute("CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS executions (key TEXT PRIMARY KEY, unit_id TEXT NOT NULL, run_index INTEGER NOT NULL, task_id TEXT NOT NULL, ordinal INTEGER NOT NULL, phase TEXT NOT NULL, resource_held INTEGER NOT NULL DEFAULT 0, data TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS events (sequence INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, kind TEXT NOT NULL, item_key TEXT, data TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS scoring (key TEXT PRIMARY KEY REFERENCES executions(key), source_sha256 TEXT NOT NULL, phase TEXT NOT NULL, data TEXT NOT NULL)")
            existing = db.execute("SELECT value FROM metadata WHERE key='plan_sha256'").fetchone()
            if existing:
                if existing[0] != digest(plan):
                    raise E2EError("BATCH_PLAN_CONFLICT")
                return
            db.execute("INSERT INTO metadata VALUES ('schema',?)", ("wildclawbench.e2e-store/v1",))
            db.execute("INSERT INTO metadata VALUES ('plan_sha256',?)", (digest(plan),))
            for order, item in enumerate(items):
                db.execute("INSERT INTO executions VALUES (?,?,?,?,?,'PENDING',0,?)", (
                    item["key"], item["unit_id"], item["run_index"], item["task_id"], order, json.dumps(item)))

    def rows(self) -> list[dict]:
        with self.read_transaction() as db:
            retentions = self._retentions_by_attempt(db)
            return [self._with_retention(self._row(row), retentions) for row in db.execute("SELECT * FROM executions ORDER BY ordinal")]

    @staticmethod
    def _retentions(db):
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='retained_sandboxes'").fetchone():
            return []
        return [json.loads(row[0]) for row in db.execute("SELECT data FROM retained_sandboxes ORDER BY rowid")]

    def retentions(self):
        with self.read_transaction() as db:
            return self._retentions(db)

    @classmethod
    def _retentions_by_attempt(cls, db):
        return {item["attempt_id"]: item for item in cls._retentions(db)}

    @staticmethod
    def _with_retention(row, retentions):
        from .retention import public_record
        value = retentions.get(row.get("attempt_id"))
        if value:
            row = {**row, "sandbox_retention": public_record(value)}
            if value["status"] == "released":
                row["resource_held"] = False
        return row

    def retain_failure(self, key, value, **fields):
        from .retention import public_record
        with self.transaction() as db:
            row = db.execute("SELECT * FROM executions WHERE key=?", (key,)).fetchone()
            data = json.loads(row["data"])
            if data["attempt_id"] != value["attempt_id"] or data.get("session_id") != value["session_id"]:
                raise E2EError("RETENTION_EXECUTION_IDENTITY_MISMATCH")
            db.execute("CREATE TABLE IF NOT EXISTS retained_sandboxes (attempt_id TEXT PRIMARY KEY,data TEXT NOT NULL)")
            existing = db.execute("SELECT data FROM retained_sandboxes WHERE attempt_id=?", (value["attempt_id"],)).fetchone()
            if existing:
                return
            db.execute("INSERT INTO retained_sandboxes VALUES (?,?)", (value["attempt_id"], json.dumps(value)))
            data.update(fields, updated_at=utc_now())
            db.execute("UPDATE executions SET phase='FAILED',resource_held=1,data=? WHERE key=?", (json.dumps(data), key))
            db.execute("INSERT INTO events(at,kind,item_key,data) VALUES (?,?,?,?)",
                       (utc_now(), "SANDBOX_RETAINED", key, json.dumps(public_record(value))))

    def update_retention(self, attempt_id, **fields):
        from .retention import public_record
        with self.transaction() as db:
            row = db.execute("SELECT data FROM retained_sandboxes WHERE attempt_id=?", (attempt_id,)).fetchone()
            if not row:
                raise E2EError("RETAINED_ATTEMPT_UNKNOWN")
            value = {**json.loads(row[0]), **fields}
            db.execute("UPDATE retained_sandboxes SET data=? WHERE attempt_id=?", (json.dumps(value), attempt_id))
            current = db.execute("SELECT * FROM executions WHERE key=?", (value["execution_key"],)).fetchone()
            if current and json.loads(current["data"])["attempt_id"] == attempt_id and value["status"] == "released":
                db.execute("UPDATE executions SET resource_held=0 WHERE key=?", (value["execution_key"],))
            db.execute("INSERT INTO events(at,kind,item_key,data) VALUES (?,?,?,?)",
                       (utc_now(), "SANDBOX_RETENTION_UPDATED", value["execution_key"], json.dumps(public_record(value))))
            return value

    @staticmethod
    def _row(row) -> dict:
        return {**json.loads(row["data"]), "phase": row["phase"], "resource_held": bool(row["resource_held"])}

    def get(self, key: str) -> dict:
        with self.read_transaction() as db:
            row = db.execute("SELECT * FROM executions WHERE key=?", (key,)).fetchone()
            if row is None:
                raise E2EError("EXECUTION_KEY_UNKNOWN")
            return self._with_retention(self._row(row), self._retentions_by_attempt(db))

    def versions(self, key: str | None = None) -> list[dict]:
        """Return immutable attempts without changing the active execution set."""
        with self.read_transaction() as db:
            current = [self._row(row) for row in db.execute("SELECT * FROM executions ORDER BY ordinal")]
            if key is not None and key not in {row["key"] for row in current}:
                raise E2EError("EXECUTION_KEY_UNKNOWN")
            history = []
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='execution_history'").fetchone():
                query = "SELECT data FROM execution_history" + (" WHERE key=?" if key is not None else "") + " ORDER BY version"
                history = [json.loads(row[0]) for row in db.execute(query, (key,) if key is not None else ())]
            retentions = self._retentions_by_attempt(db)
            history = [self._with_retention(row, retentions) for row in history]
            current = [self._with_retention(row, retentions) for row in current]
        active = {row["key"]: row["attempt_id"] for row in current}
        return [{**row, "execution_version": row.get("execution_version", 1),
                 "is_final": active.get(row["key"]) == row["attempt_id"]}
                for row in [*history, *current] if key is None or row["key"] == key]

    def history_summary(self):
        with self.read_transaction() as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='execution_history'").fetchone():
                return {}
            records = db.execute("""SELECT key, COUNT(*),
                MIN(CASE WHEN json_extract(data, '$.phase') = 'COMPLETED' THEN version END)
                FROM execution_history GROUP BY key""")
            return {key: (count, first_completed) for key, count, first_completed in records}

    def history_counts(self):
        return {key: count for key, (count, _) in self.history_summary().items()}

    def scoring_for_version(self, key, attempt_id):
        with self.read_transaction() as db:
            active = db.execute("SELECT data FROM executions WHERE key=?", (key,)).fetchone()
            if active and json.loads(active[0])["attempt_id"] == attempt_id:
                score = db.execute("SELECT data FROM scoring WHERE key=?", (key,)).fetchone()
            elif db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='execution_history'").fetchone():
                score = db.execute("SELECT scoring_data FROM execution_history WHERE key=? AND attempt_id=?", (key, attempt_id)).fetchone()
            else:
                score = None
            return json.loads(score[0]) if score and score[0] else None

    def get_version(self, key: str, attempt_id: str) -> dict:
        matches = [row for row in self.versions(key) if row["attempt_id"] == attempt_id]
        if len(matches) != 1:
            raise E2EError("EXECUTION_VERSION_UNKNOWN")
        return matches[0]

    def rerun_case(self, unit_id: str, task_id: str, request_id: str, *, run_indices=None,
                   expected_attempts=None, executor_revision=None) -> dict:
        """Atomically replace only this case's selected rounds, retaining old attempts."""
        rounds = sorted(set(run_indices or []))
        if any(type(value) is not int or value < 1 for value in rounds):
            raise E2EError("RERUN_ROUND_INVALID")
        request = {"unit_id": unit_id, "task_id": task_id, "run_indices": rounds,
                   "expected_attempts": expected_attempts or {}, "executor_revision": executor_revision}
        return self._rerun(request_id, request)

    def rerun_selected(self, execution_keys: list[str], request_id: str, *,
                       expected_attempts=None, executor_revision=None, workbuddy_repair_template=False,
                       template_overrides=None, run_options=None) -> dict:
        """Replace an explicit multi-case/round selection in one transaction."""
        if (not isinstance(execution_keys, list) or not execution_keys
                or any(not isinstance(key, str) or not key for key in execution_keys)
                or len(set(execution_keys)) != len(execution_keys)):
            raise E2EError("RERUN_EXECUTION_SELECTION_INVALID")
        request = {"execution_keys": sorted(execution_keys), "expected_attempts": expected_attempts or {},
                   "executor_revision": executor_revision}
        if run_options is not None:
            if (not isinstance(run_options, dict) or set(run_options) - {"concurrency", "timeout_seconds"}
                    or any(type(v) is not int or v < 1 for v in run_options.values())):
                raise E2EError("RERUN_RUNTIME_INVALID")
            request["run_options"] = dict(run_options)
        repair_units = None
        if workbuddy_repair_template:
            from .custom_models import WORKBUDDY_REPAIR_BINDING
            from .engine import load_batch
            request["sandbox_template_override"] = WORKBUDDY_REPAIR_BINDING
            repair_units = {unit["unit_id"]: unit for unit in load_batch(self.root)["units"]}
        if template_overrides is not None:
            from .engine import load_batch
            if workbuddy_repair_template or not isinstance(template_overrides, dict) or not template_overrides:
                raise E2EError("RERUN_TEMPLATE_OVERRIDES_INVALID")
            request["template_overrides"] = template_overrides
            repair_units = {unit["unit_id"]: unit for unit in load_batch(self.root)["units"]}
        return self._rerun(request_id, request, repair_units=repair_units)

    def _rerun(self, request_id: str, request: dict, *, repair_units=None) -> dict:
        if not isinstance(request_id, str) or not request_id or len(request_id) > 96:
            raise E2EError("RERUN_REQUEST_ID_INVALID")
        expected = request["expected_attempts"]
        executor_revision = request["executor_revision"]
        metadata_key = "case-rerun:" + request_id
        with self.transaction() as db:
            existing = db.execute("SELECT value FROM metadata WHERE key=?", (metadata_key,)).fetchone()
            rows = [self._row(row) for row in db.execute("SELECT * FROM executions ORDER BY ordinal")]
            if existing:
                receipt = json.loads(existing[0])
                if receipt["request_sha256"] != digest(request):
                    raise E2EError("RERUN_REQUEST_CONFLICT")
                active = {row["key"]: row["attempt_id"] for row in rows}
                if any(active.get(key) != value for key, value in receipt["attempts"].items()):
                    raise E2EError("RERUN_REQUEST_SUPERSEDED")
                return {**receipt, "reused": True}
            from .retention import execution_held
            retentions = self._retentions_by_attempt(db)
            rows = [self._with_retention(row, retentions) for row in rows]
            if any(execution_held(row) or row["phase"] not in {"COMPLETED", "FAILED", "CANCELLED", "NEEDS_ATTENTION"} for row in rows):
                raise E2EError("RERUN_REQUIRES_RELEASED_EXECUTIONS")
            if "execution_keys" in request:
                keys = set(request["execution_keys"])
                if keys - {row["key"] for row in rows}:
                    raise E2EError("RERUN_EXECUTION_SELECTION_UNKNOWN")
                selected = [row for row in rows if row["key"] in keys]
            else:
                case = [row for row in rows if row["unit_id"] == request["unit_id"] and row["task_id"] == request["task_id"]]
                rounds = request["run_indices"]
                if not case or set(rounds) - {row["run_index"] for row in case}:
                    raise E2EError("RERUN_CASE_OR_ROUND_UNKNOWN")
                selected = [row for row in case if not rounds or row["run_index"] in rounds]
            if any(row["phase"] == "NEEDS_ATTENTION" and row["resource_held"] for row in selected):
                raise E2EError("RERUN_REQUIRES_RECONCILED_ATTENTION_EXECUTION")
            keys = {row["key"] for row in selected}
            if not isinstance(expected, dict) or set(expected) - keys:
                raise E2EError("RERUN_EXPECTED_ATTEMPTS_INVALID")
            if any(expected.get(row["key"], row["attempt_id"]) != row["attempt_id"] for row in selected):
                raise E2EError("RERUN_EXECUTION_VERSION_CONFLICT")
            active_scores = db.execute("SELECT key,phase FROM scoring WHERE phase IN ('CLAIMED','RUNNING','NEEDS_ATTENTION')").fetchall()
            if any(row["key"] in keys for row in active_scores):
                raise E2EError("RERUN_SCORING_STILL_ACTIVE")
            override = request.get("sandbox_template_override")
            if override:
                from .custom_models import workbuddy_repair_unit
                if set(expected) != keys or any(row["phase"] not in {"FAILED", "NEEDS_ATTENTION"} for row in selected):
                    raise E2EError("WORKBUDDY_REPAIR_REQUIRES_EXPLICIT_FAILED_ATTEMPTS")
                for row in selected:
                    workbuddy_repair_unit(repair_units[row["unit_id"]], {"sandbox_template_override": override})
            overrides = request.get("template_overrides")
            if overrides:
                from .execution_templates import effective_unit
                if (set(overrides) != {row["unit_id"] for row in selected} or set(expected) != keys
                        or any(row["phase"] not in {"FAILED", "NEEDS_ATTENTION", "COMPLETED", "CANCELLED"} for row in selected)):
                    raise E2EError("RERUN_TEMPLATE_REQUIRES_EXPLICIT_FAILED_ATTEMPTS")
                for unit_id, candidate in overrides.items():
                    if not isinstance(candidate, dict) or "harness" not in candidate:
                        raise E2EError("RERUN_TEMPLATE_OVERRIDES_INVALID")
                    effective_unit(repair_units[unit_id], {"sandbox_template_override": candidate})
            attempts = self._replace_attempts(db, selected, request_id, executor_revision,
                                              template_override=override, template_overrides=overrides,
                                              run_options=request.get("run_options"))
            receipt = {"request_id": request_id, "request_sha256": digest(request), "attempts": attempts, "created_at": utc_now()}
            db.execute("INSERT INTO metadata VALUES (?,?)", (metadata_key, json.dumps(receipt)))
            return receipt

    def _replace_attempts(self, db, selected, request_id, executor_revision, *, preserve_runtime=False,
                          template_override=None, template_overrides=None, run_options=None):
        """Reset prevalidated versions in the caller's transaction, preserving history."""
        db.execute("CREATE TABLE IF NOT EXISTS execution_history (key TEXT NOT NULL,attempt_id TEXT NOT NULL,version INTEGER NOT NULL,data TEXT NOT NULL,scoring_data TEXT,PRIMARY KEY(key,attempt_id))")
        attempts = {}
        for row in selected:
            version = row.get("execution_version", 1)
            previous_score = db.execute("SELECT data FROM scoring WHERE key=?", (row["key"],)).fetchone()
            historical = {**row, "execution_version": version, "superseded_at": utc_now()}
            db.execute("INSERT INTO execution_history VALUES (?,?,?,?,?)", (
                row["key"], row["attempt_id"], version, json.dumps(historical), previous_score[0] if previous_score else None))
            attempt = "exec-" + uuid.uuid4().hex
            fresh = {key: row[key] for key in ("key", "unit_id", "task_id", "run_index")}
            fresh.update(attempt_id=attempt, execution_root=(Path(row["execution_root"]).parent / attempt).as_posix(),
                         execution_version=version + 1, previous_attempt_id=row["attempt_id"],
                         rerun_request_id=request_id, executor_revision=executor_revision, created_at=utc_now())
            if run_options or (preserve_runtime and row.get("run_options")):
                fresh["run_options"] = run_options or row["run_options"]
            if preserve_runtime and row.get("runtime"):
                fresh["runtime"] = row["runtime"]
            effective_template = ((template_overrides or {}).get(row["unit_id"])
                                  or template_override or row.get("sandbox_template_override"))
            if effective_template:
                fresh["sandbox_template_override"] = effective_template
            db.execute("DELETE FROM scoring WHERE key=?", (row["key"],))
            db.execute("UPDATE executions SET phase='PENDING',resource_held=0,data=? WHERE key=?", (json.dumps(fresh), row["key"]))
            db.execute("INSERT INTO events(at,kind,item_key,data) VALUES (?,?,?,?)", (
                utc_now(), "EXECUTION_RERUN_REQUESTED", row["key"], json.dumps({"attempt_id": attempt,
                "previous_attempt_id": row["attempt_id"], "execution_version": version + 1, "request_id": request_id})))
            attempts[row["key"]] = attempt
        return attempts

    def update(self, key: str, phase: str, *, resource_held: bool | None = None, **fields) -> dict:
        with self.transaction() as db:
            row = db.execute("SELECT * FROM executions WHERE key=?", (key,)).fetchone()
            if row is None:
                raise E2EError("EXECUTION_KEY_UNKNOWN")
            data = json.loads(row["data"])
            data.update(fields, updated_at=utc_now())
            held = row["resource_held"] if resource_held is None else int(resource_held)
            db.execute("UPDATE executions SET phase=?,resource_held=?,data=? WHERE key=?",
                       (phase, held, json.dumps(data), key))
            db.execute("INSERT INTO events(at,kind,item_key,data) VALUES (?,?,?,?)",
                       (utc_now(), phase, key, json.dumps(fields)))
            return {**data, "phase": phase, "resource_held": bool(held)}

    def publish_ready(self, key: str, ready: dict):
        with self.transaction() as db:
            existing = db.execute("SELECT source_sha256 FROM scoring WHERE key=?", (key,)).fetchone()
            source_sha = ready["backup_sha256"]
            if existing:
                if existing[0] != source_sha:
                    raise E2EError("SCORING_SOURCE_CONFLICT")
                return
            db.execute("INSERT INTO scoring VALUES (?,?,'READY',?)", (key, source_sha, json.dumps(ready)))
            db.execute("INSERT INTO events(at,kind,item_key,data) VALUES (?,?,?,?)",
                       (utc_now(), "SCORING_READY", key, json.dumps({"backup_sha256": source_sha})))

    def publish_backup_recovery(self, item, ready, recovery):
        with self.transaction() as db:
            raw = db.execute("SELECT * FROM executions WHERE key=?", (item["key"],)).fetchone()
            row = self._row(raw)
            if (row["phase"] != "FAILED" or row["resource_held"] or row["attempt_id"] != item["attempt_id"]
                    or row["execution_root"] != item["execution_root"]
                    or db.execute("SELECT 1 FROM scoring WHERE key=?", (item["key"],)).fetchone()):
                raise E2EError("EXECUTION_BACKUP_RECOVERY_STATE_CHANGED")
            data = json.loads(raw["data"])
            data.update(execution_root=ready["execution_root"], error=None, backup_recovery=recovery, updated_at=utc_now())
            db.execute("UPDATE executions SET phase='COMPLETED',data=? WHERE key=?", (json.dumps(data), item["key"]))
            db.execute("INSERT INTO scoring VALUES (?,?,'READY',?)",
                       (item["key"], ready["backup_sha256"], json.dumps(ready)))
            for kind, payload in (("EXECUTION_BACKUP_RECOVERED", recovery),
                                  ("SCORING_READY", {"backup_sha256": ready["backup_sha256"]})):
                db.execute("INSERT INTO events(at,kind,item_key,data) VALUES (?,?,?,?)",
                           (utc_now(), kind, item["key"], json.dumps(payload)))

    def scoring_rows(self) -> list[dict]:
        with self.read_transaction() as db:
            return [{**json.loads(row["data"]), "key": row["key"], "phase": row["phase"]}
                    for row in db.execute("SELECT * FROM scoring ORDER BY rowid")]

    def pipeline_owner(self, owner: str):
        with self.transaction() as db:
            existing = db.execute("SELECT value FROM metadata WHERE key='pipeline_owner'").fetchone()
            if existing and existing[0] != owner:
                active = db.execute("SELECT COUNT(*) FROM scoring WHERE phase IN ('CLAIMED','RUNNING','NEEDS_ATTENTION')").fetchone()[0]
                lease = db.execute("SELECT value FROM metadata WHERE key='pipeline_owner_lease'").fetchone()
                current = _lease_status(json.loads(lease[0])) if lease else None
                if active or (current and current["lease_status"] != "stale"):
                    raise E2EError("PIPELINE_CONTROLLER_OWNER_CONFLICT")
            db.execute("INSERT OR REPLACE INTO metadata VALUES ('pipeline_owner',?)", (owner,))
            lease = {"owner": owner, **_lease_times()}
            db.execute("INSERT OR REPLACE INTO metadata VALUES ('pipeline_owner_lease',?)", (json.dumps(lease),))

    def check_claim_owner(self, key: str, claim_id: str, owner: str):
        with self.read_transaction() as db:
            row = db.execute("SELECT data FROM scoring WHERE key=?", (key,)).fetchone()
            data = json.loads(row[0]) if row else {}
            if data.get("claim_id") != claim_id or data.get("owner") != owner:
                raise E2EError("SCORING_CLAIM_OWNER_MISMATCH")

    def transfer_pipeline_owner(self, previous: str, owner: str, reason: str):
        if not reason.strip() or previous == owner:
            raise E2EError("PIPELINE_TAKEOVER_REASON_REQUIRED")
        with self.transaction() as db:
            existing = db.execute("SELECT value FROM metadata WHERE key='pipeline_owner'").fetchone()
            if not existing or existing[0] != previous:
                raise E2EError("PIPELINE_PREVIOUS_OWNER_MISMATCH")
            for row in db.execute("SELECT * FROM scoring WHERE phase IN ('CLAIMED','RUNNING','NEEDS_ATTENTION')").fetchall():
                data = json.loads(row["data"])
                if data.get("owner") != previous:
                    raise E2EError("PIPELINE_ACTIVE_OWNER_MISMATCH")
                data.setdefault("controller_history", []).append({"owner": previous, "transferred_at": utc_now(), "reason": reason})
                data.update(owner=owner, takeover_requires_reconciliation=bool(data.get("orchestration")))
                db.execute("UPDATE scoring SET data=? WHERE key=?", (json.dumps(data), row["key"]))
            db.execute("UPDATE metadata SET value=? WHERE key='pipeline_owner'", (owner,))
            lease = {"owner": owner, **_lease_times()}
            db.execute("INSERT OR REPLACE INTO metadata VALUES ('pipeline_owner_lease',?)", (json.dumps(lease),))
            db.execute("INSERT INTO events(at,kind,item_key,data) VALUES (?,?,NULL,?)",
                       (utc_now(), "PIPELINE_OWNER_TRANSFER", json.dumps({"previous": previous, "owner": owner, "reason": reason})))

    def claim_score(self, owner: str, slots: int, *, mode: str, execution_key: str | None = None) -> dict | None:
        with self.transaction() as db:
            controller = db.execute("SELECT value FROM metadata WHERE key='pipeline_owner'").fetchone()
            if controller and controller[0] != owner:
                raise E2EError("PIPELINE_CONTROLLER_OWNER_CONFLICT")
            if mode == "batch" and db.execute("SELECT COUNT(*) FROM executions WHERE phase NOT IN ('COMPLETED','FAILED','CANCELLED')").fetchone()[0]:
                return None
            active = db.execute("SELECT COUNT(*) FROM scoring WHERE phase IN ('CLAIMED','RUNNING','NEEDS_ATTENTION')").fetchone()[0]
            if active >= slots:
                return None
            row = (db.execute("SELECT * FROM scoring WHERE phase='READY' AND key=?", (execution_key,)).fetchone()
                   if execution_key is not None else
                   db.execute("SELECT * FROM scoring WHERE phase='READY' ORDER BY rowid LIMIT 1").fetchone())
            if row is None:
                return None
            data = json.loads(row["data"])
            data.update(owner=owner, claim_id=uuid.uuid4().hex, claimed_at=utc_now())
            db.execute("UPDATE scoring SET phase='CLAIMED',data=? WHERE key=?", (json.dumps(data), row["key"]))
            return {**data, "key": row["key"], "phase": "CLAIMED"}

    def score_update(self, key: str, claim_id: str, phase: str, **fields):
        if phase not in {"CLAIMED", "RUNNING", "SCORED", "FAILED", "NEEDS_ATTENTION"}:
            raise E2EError("SCORING_PHASE_INVALID")
        with self.transaction() as db:
            row = db.execute("SELECT * FROM scoring WHERE key=?", (key,)).fetchone()
            if row is None:
                raise E2EError("SCORING_KEY_UNKNOWN")
            data = json.loads(row["data"])
            if data.get("claim_id") != claim_id:
                raise E2EError("SCORING_CLAIM_MISMATCH")
            if row["phase"] == "SCORED" and phase != "SCORED":
                raise E2EError("SCORING_RESULT_ALREADY_RECORDED")
            data.update(fields, updated_at=utc_now())
            db.execute("UPDATE scoring SET phase=?,data=? WHERE key=?", (phase, json.dumps(data), key))

    def events(self, after: int = 0) -> list[dict]:
        with self.read_transaction() as db:
            return [{"sequence": r["sequence"], "at": r["at"], "type": r["kind"], "key": r["item_key"],
                     "details": json.loads(r["data"])} for r in db.execute("SELECT * FROM events WHERE sequence>? ORDER BY sequence", (after,))]

    def export_events(self):
        rows = self.events()
        target = self.root / "control/events.jsonl"
        temporary = target.with_name(".events-" + uuid.uuid4().hex + ".tmp")
        temporary.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        temporary.replace(target)
        return rows

    def summary(self) -> dict:
        from .retention import execution_held, public_record, HELD_STATES
        rows = self.rows()
        counts = {}
        for row in rows:
            counts[row["phase"]] = counts.get(row["phase"], 0) + 1
        owner_path = self.root / "control/execution-owner.json"
        execution_owner = read_json(owner_path) if owner_path.exists() else None
        with self.read_transaction() as db:
            metadata = dict(db.execute("SELECT key,value FROM metadata WHERE key IN ('pipeline_owner','pipeline_owner_lease')"))
        pipeline_owner = json.loads(metadata["pipeline_owner_lease"]) if metadata.get("pipeline_owner_lease") else (
            {"owner": metadata["pipeline_owner"]} if metadata.get("pipeline_owner") else None)
        retained = [value for value in self.retentions() if value["status"] in HELD_STATES]
        active_attempts = {row.get("attempt_id") for row in rows}
        held = sum(row["resource_held"] for row in rows) + sum(value["attempt_id"] not in active_attempts for value in retained)
        return {"schema": "wildclawbench.e2e-batch-summary/v1", "executions": rows,
                "phase_counts": counts, "resource_held": held,
                "execution_resources_held": sum(execution_held(row) for row in rows),
                "attention_resources_held": sum(row['phase'] == 'NEEDS_ATTENTION' and row['resource_held'] for row in rows),
                "retained_sandboxes_held": len(retained),
                "retained_sandboxes": [public_record(value) for value in self.retentions()],
                "scoring": self.scoring_rows(), "observed_at": utc_now(),
                "controllers": {"execution": _lease_status(execution_owner), "pipeline": _lease_status(pipeline_owner)}}
