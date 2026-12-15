import json
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from src.e2e.batch_sql import StateDatabaseError
from src.e2e.common import E2EError
from src.e2e.store import BatchStore


def create(root):
    store = BatchStore(root)
    store.initialize({"plan": "test"}, [
        {"key": str(i), "unit_id": "unit", "run_index": 1, "task_id": str(i),
         "attempt_id": "exec-" + str(i), "execution_root": f"executions/exec-{i}"}
        for i in range(20)
    ])
    return store


def test_incremental_export_recovers_truncated_tail(tmp_path, monkeypatch):
    monkeypatch.delenv("WCB_E2E_STATE_BACKEND", raising=False)
    store = create(tmp_path)
    store.update("1", "RUNNING", jobs={"task-run": {"result": {"exit_code": 0, "stdout": "private"}}})
    assert "private" not in json.dumps(store.export_events())
    target = tmp_path / "control/events.jsonl"
    with target.open("ab") as stream:
        stream.write(b'{"sequence":2')
    store.update("1", "COLLECTING")
    assert [event["sequence"] for event in store.export_events()] == [2]
    assert store.export_events() == []
    assert BatchStore(tmp_path).export_events() == store.events()
    assert [json.loads(line) for line in target.read_text().splitlines()] == store.events()
    assert store.get("1")["jobs"]["task-run"]["result"]["stdout"] == "private"


@pytest.mark.parametrize("backend", ["sqlite", "mysql"])
def test_twenty_workers_and_batch_isolation(tmp_path, monkeypatch, backend):
    if backend == "mysql" and not os.environ.get("MYSQL_DATABASE", "").endswith("_test"):
        pytest.skip("Set MYSQL_DATABASE to an isolated *_test database")
    monkeypatch.setenv("WCB_E2E_STATE_BACKEND", backend)
    store = create(tmp_path / "one")
    other = create(tmp_path / "two")
    monkeypatch.setenv("WCB_E2E_STATE_BACKEND", "sqlite" if backend == "mysql" else "mysql")
    store = BatchStore(store.root)
    assert bool(store.batch_id) == (backend == "mysql")
    assert store.path.exists() == (backend == "sqlite")
    barrier = Barrier(20)

    def write(key):
        barrier.wait(timeout=10)
        store.update(key, "RUNNING")
        store.update(key, "COMPLETED")
        store.publish_ready(key, {"backup_sha256": "abc"})

    with ThreadPoolExecutor(max_workers=20) as pool:
        futures = [pool.submit(write, str(i)) for i in range(20)]
        observed = []
        while any(not f.done() for f in futures):
            observed.extend(store.events(len(observed)))
        for f in futures:
            f.result()
    observed.extend(store.events(len(observed)))
    assert [e["sequence"] for e in observed] == list(range(1, 61))
    assert len(store.scoring_rows()) == 20
    assert other.events() == [] and other.summary()["phase_counts"] == {"PENDING": 20}
    with pytest.raises(RuntimeError):
        with store.transaction() as db:
            db.update("executions", "phase='FAILED'", "`key`=?", ("1",))
            raise RuntimeError()
    assert store.get("1")["phase"] == "COMPLETED"
    receipt = store.rerun_selected(["1"], "request")
    assert store.rerun_selected(["1"], "request")["attempts"] == receipt["attempts"]
    assert store.history_summary() == {"1": (1, 1)}
    assert len(store.scoring_rows()) == 19
    assert store.scoring_for_version("1", "exec-1")["backup_sha256"] == "abc"
    store.pipeline_owner("owner")
    assert store.claim_score("owner", 1, mode="stream")["key"] != "1"
    assert store.claim_score("owner", 1, mode="stream") is None
    if backend == "mysql":
        monkeypatch.delenv("MYSQL_HOST")
        with pytest.raises(StateDatabaseError, match="CONFIG_MISSING"):
            BatchStore(store.root).rows()
        assert not store.path.exists()


def test_invalid_binding_never_falls_back(tmp_path, monkeypatch):
    monkeypatch.setenv("WCB_E2E_STATE_BACKEND", "sqlite")
    store = create(tmp_path)
    store.binding.write_text("{}")
    with pytest.raises(E2EError):
        BatchStore(tmp_path)


def test_mysql_counter_lock_is_acquired_only_at_commit(tmp_path, monkeypatch):
    """An event inside a long transaction must not hold the global sequence lock."""
    if not os.environ.get("MYSQL_DATABASE", "").endswith("_test"):
        pytest.skip("Requires isolated MySQL")
    import pymysql

    monkeypatch.setenv("WCB_E2E_STATE_BACKEND", "mysql")
    store = create(tmp_path)
    with store.transaction() as db:
        db.insert("events", ("time", "first", None, "{}"))
        with pymysql.connect(host=os.environ["MYSQL_HOST"], user=os.environ["MYSQL_USER"],
                             port=int(os.environ.get("MYSQL_PORT", 3306)), password=os.environ.get("MYSQL_PASSWORD", ""),
                             database=os.environ["MYSQL_DATABASE"]) as other:
            with other.cursor() as cursor:
                cursor.execute("SELECT value FROM wcb_e2e_state_metadata WHERE batch_id=%s "
                               "AND `key`='event_sequence' FOR UPDATE NOWAIT", (store.batch_id,))
                assert int(cursor.fetchone()[0]) == 0
    with pytest.raises(RuntimeError):
        with store.transaction() as db:
            db.insert("events", ("time", "rolled_back", None, "{}"))
            raise RuntimeError()
    with store.transaction() as db:
        for phase in ("second", "third"):
            db.insert("events", ("time", phase, None, "{}"))
    assert [(r["sequence"], r["type"]) for r in store.events()] == [(1, "first"), (2, "second"), (3, "third")]


@pytest.mark.parametrize("failure", ["before_commit", "lost_reply", "concurrent_change"])
def test_state_retry_preserves_attempt_and_emits_one_event(tmp_path, monkeypatch, failure):
    from contextlib import contextmanager

    monkeypatch.delenv("WCB_E2E_STATE_BACKEND", raising=False)
    store = create(tmp_path)
    transaction = store.transaction
    first = True

    @contextmanager
    def interrupted(**kwargs):
        nonlocal first
        if not first:
            with transaction(**kwargs) as db:
                yield db
            return
        first = False
        with transaction(**kwargs) as db:
            yield db
            if failure == "before_commit":
                raise StateDatabaseError("BATCH_MYSQL_ERROR_1205")
        if failure == "concurrent_change":
            store.update("1", "PENDING", attempt_id="replacement")
        raise StateDatabaseError("BATCH_MYSQL_ERROR_2013")

    monkeypatch.setattr(store, "transaction", interrupted)
    if failure == "concurrent_change":
        with pytest.raises(StateDatabaseError, match="CHANGED_DURING_UPDATE_RETRY"):
            store.update("1", "PREPARING", session_id="initial-session")
        assert store.get("1")["attempt_id"] == "replacement"
        assert store.get("1")["phase"] == "PENDING"
    else:
        result = store.update("1", "PREPARING", session_id="initial-session")
        assert result["session_id"] == store.get("1")["session_id"] == "initial-session"
    assert [e["type"] for e in store.events()].count("PREPARING") == 1


@pytest.mark.parametrize("read", ["get", "rows", "summary", "events", "history_summary"])
def test_read_reopens_snapshot_after_mysql_connection_loss(tmp_path, monkeypatch, read):
    from contextlib import contextmanager

    monkeypatch.delenv("WCB_E2E_STATE_BACKEND", raising=False)
    store = create(tmp_path)
    snapshot = store.read_transaction
    attempts = []

    @contextmanager
    def disconnect_once():
        attempts.append(True)
        with snapshot() as db:
            yield db
            if len(attempts) == 1:
                raise StateDatabaseError("BATCH_MYSQL_ERROR_2013")

    monkeypatch.setattr(store, "read_transaction", disconnect_once)
    value = store.get("1") if read == "get" else getattr(store, read)()
    assert value is not None
    assert len(attempts) == 2
