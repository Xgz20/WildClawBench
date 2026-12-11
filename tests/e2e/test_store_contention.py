from concurrent.futures import ThreadPoolExecutor
import sqlite3
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from src.e2e import rerun_intents, store as state
from src.e2e.agentcube import PlatformError
from src.e2e.backend import AStudioSandboxDriver, SessionStateWriteError
from src.e2e.engine import _worker
from src.e2e.interruption import close_interrupted
from src.e2e.protocol import snapshot
from tests.e2e.test_interruption import scheduler


def test_status_and_events_read_committed_state_while_writer_is_reserved(scheduler):
    store = state.BatchStore(scheduler.root)
    item = store.rows()[0]
    with store.transaction() as db:
        db.execute("UPDATE executions SET phase='RESERVED' WHERE key=?", (item["key"],))
        assert store.get(item["key"])["phase"] == "PENDING"
        assert snapshot(scheduler.root)["counts"] == {"PENDING": 10}
        assert store.events() == []
        with store.read_transaction() as reader, pytest.raises(sqlite3.OperationalError, match="readonly"):
            reader.execute("DELETE FROM executions")
    assert store.get(item["key"])["phase"] == "RESERVED"


@pytest.mark.parametrize("held_lock", ["read", "write"])
def test_write_retries_lock_acquisition_and_commit_once(scheduler, monkeypatch, held_lock):
    store = state.BatchStore(scheduler.root)
    item = store.rows()[0]
    retrying, resume = Event(), Event()

    def wait_for_unlock(_delay):
        retrying.set()
        assert resume.wait(3)

    monkeypatch.setattr(state, "SQLITE_WRITE_TIMEOUT", 0.01)
    monkeypatch.setattr(state, "time", SimpleNamespace(sleep=wait_for_unlock))
    blocker = sqlite3.connect(store.path)
    try:
        blocker.execute("BEGIN IMMEDIATE" if held_lock == "write" else "BEGIN")
        blocker.execute("SELECT phase FROM executions WHERE key=?", (item["key"],)).fetchone()
        with ThreadPoolExecutor(max_workers=1) as pool:
            update = pool.submit(store.update, item["key"], "RESERVED", resource_held=True)
            try:
                assert retrying.wait(3)
            finally:
                blocker.rollback()
                resume.set()
            assert update.result(timeout=3)["resource_held"]
    finally:
        blocker.close()
    assert [event["type"] for event in store.events()] == ["RESERVED"]


def test_rerun_poll_waits_for_exclusive_lock_and_admits_once(scheduler, monkeypatch):
    store = state.BatchStore(scheduler.root)
    item = store.rows()[0]
    store.update(item["key"], "FAILED")
    control = {"generation": 0, "desired": "running"}
    request = {"request_id": "retry", "executor_revision": "test", "execution_keys": [item["key"]],
               "expected_attempts": {item["key"]: item["attempt_id"]}, "only_unsuccessful": True}
    rerun_intents.register(store, scheduler.manifest, request, control, scheduler.config)
    retrying, resume = Event(), Event()

    def wait_for_unlock(_delay):
        retrying.set()
        assert resume.wait(3)

    monkeypatch.setattr(state, "SQLITE_READ_TIMEOUT", 0.01)
    monkeypatch.setattr(state, "time", SimpleNamespace(sleep=wait_for_unlock))
    blocker = sqlite3.connect(store.path)
    try:
        blocker.execute("BEGIN EXCLUSIVE")
        with ThreadPoolExecutor(max_workers=1) as pool:
            poll = pool.submit(rerun_intents.apply_waiting, store, "test", set(), control)
            try:
                assert retrying.wait(3)
            finally:
                blocker.rollback()
                resume.set()
            poll.result(timeout=3)
    finally:
        blocker.close()

    admitted = store.get(item["key"])
    assert admitted["execution_version"] == 2 and admitted["phase"] == "PENDING"
    assert admitted["rerun_request_id"] == "retry"
    rerun_intents.apply_waiting(store, "test", set(), control)
    assert store.get(item["key"]) == admitted
    assert sum(event["type"] == "EXECUTION_RERUN_REQUESTED" for event in store.events()) == 1


@pytest.mark.parametrize("observer_exited", [False, True])
def test_created_session_survives_locked_state_write(scheduler, observer_exited):
    store = state.BatchStore(scheduler.root)
    item = store.rows()[0]
    client = Mock()

    def create_session(*, session_id):
        current = store.get(item["key"])
        assert current["phase"] == "CREATING" and current["resource_held"]
        assert current["creation_session_id"] == session_id and not current.get("session_id")
        return "original-sandbox"

    client.create_session.side_effect = create_session

    def driver():
        return AStudioSandboxDriver(batch_root=scheduler.root, store=store, item=item,
            task=scheduler.manifest["tasks"][0], unit=scheduler.manifest["units"][0],
            config=scheduler.config, stop_event=Event(), client_factory=lambda _: client)

    first = driver()
    update = first._phase

    def fail_when_receipt_reaches_sqlite(phase, **fields):
        if phase == "PREPARING":
            raise sqlite3.OperationalError("database is locked")
        return update(phase, **fields)

    with patch.object(first, "_phase", side_effect=fail_when_receipt_reaches_sqlite):
        with pytest.raises(SessionStateWriteError):
            first._ensure_session(item, first.config.public())
    assert store.get(item["key"])["phase"] == "CREATING"
    assert store.get(item["key"]).get("session_id") is None
    if observer_exited:
        close_interrupted(scheduler.root, "observer-exited")
        current = store.get(item["key"])
        assert current["phase"] == "NEEDS_ATTENTION" and current["resource_held"]
        assert current["session_id"] == "original-sandbox"
    restarted = driver()
    assert restarted._ensure_session(store.get(item["key"]), restarted.config.public()) == "original-sandbox"
    assert store.get(item["key"])["session_id"] == "original-sandbox"
    client.create_session.assert_called_once()


def test_create_timeout_keeps_requested_identity_without_sending_another_post(scheduler):
    store = state.BatchStore(scheduler.root)
    item = store.rows()[0]
    client = Mock()
    client.create_session.side_effect = PlatformError("AGENTCUBE_CREATE_REQUEST_TIMEOUT", uncertain=True)
    driver = AStudioSandboxDriver(batch_root=scheduler.root, store=store, item=item,
        task=scheduler.manifest["tasks"][0], unit=scheduler.manifest["units"][0],
        config=scheduler.config, stop_event=Event(), client_factory=lambda _: client)

    with pytest.raises(PlatformError, match="AGENTCUBE_CREATE_REQUEST_TIMEOUT"):
        driver._ensure_session(item, driver.config.public())
    close_interrupted(scheduler.root, "observer-exited")
    current = store.get(item["key"])
    assert current["phase"] == "NEEDS_ATTENTION" and current["resource_held"]
    assert current["creation_session_id"] == client.create_session.call_args.kwargs["session_id"]
    assert current.get("session_id") is None
    with pytest.raises(PlatformError, match="SESSION_CREATION_UNRESOLVED"):
        driver._ensure_session(current, driver.config.public())
    client.create_session.assert_called_once()
    client.submit_job.assert_not_called()


def test_worker_keeps_exact_session_reserved_after_state_timeout(scheduler):
    store = state.BatchStore(scheduler.root)
    item = store.rows()[0]
    created = {"session_id": "created-session", "created_at": "2026-12-10T01:00:00+00:00"}
    driver = Mock(config=scheduler.config)
    driver.client.confirm_session_absent.return_value = {"confirmed": False}

    def execute():
        store.update(item["key"], "CREATING", resource_held=True, creation_intent_at=created["created_at"],
                     runtime=scheduler.config.public())
        raise SessionStateWriteError(created)

    driver.execute.side_effect = execute
    _worker(scheduler.root, store, item, scheduler.manifest, scheduler.manifest["units"][0],
            scheduler.manifest["tasks"][0], scheduler.config, Event(), driver_factory=lambda **_: driver)
    row = store.get(item["key"])
    assert row["resource_held"] and row["phase"] == "NEEDS_ATTENTION"
    assert row["session_id"] == created["session_id"] and row["error"]["fault_domain"] == "execution_store"
    driver.client.delete_session.assert_not_called()
