from src.dispatch_control import read
from src.e2e.common import E2EError, atomic_json
from src.e2e.engine import run_batch
from src.e2e.interruption import close_interrupted
from src.e2e.preparation import _revision
from src.e2e.protocol import snapshot
from src.e2e.rerun_intents import apply_waiting, register, status
from src.e2e.store import BatchStore
from tests.e2e import test_scheduler
from pathlib import Path
import pytest


@pytest.fixture
def scheduler():
    fixture = test_scheduler.SchedulerTests()
    fixture.setUp()
    try:
        yield fixture
    finally:
        fixture.tearDown()


def register_rounds(fixture, store, request_id, keys):
    revision = _revision(Path(__file__).resolve().parents[2])
    control = read(fixture.root)
    register(store, fixture.manifest, {"request_id": request_id, "execution_keys": keys,
             "expected_attempts": {key: store.get(key)["attempt_id"] for key in keys},
             "executor_revision": revision, "only_unsuccessful": True}, control, fixture.config)
    return revision


def test_interrupted_drain_retires_old_plan_and_only_explicit_pending_reruns_start(scheduler):
    root, config = scheduler.root, scheduler.config
    store = BatchStore(root)
    completed, active, queued = [row["key"] for row in store.rows()[:3]]
    run_batch(root, config, task_ids=["t0"], driver_factory=scheduler.factory)
    proof = store.get(completed)
    rev = register_rounds(scheduler, store, "original-plan", [active, queued])
    apply_waiting(store, rev, set(), read(root))
    active_row = store.update(active, "RUNNING", resource_held=True, creation_intent_at="created",
                              session_id="original-sandbox", dispatch_armed_at="sent")
    before = len(scheduler.provider.calls)
    result = close_interrupted(root, "observer-exited", request_id="original-plan")
    assert result == close_interrupted(root, "observer-exited", request_id="original-plan")
    assert [r["stage"] for r in result["changed"]] == ["NEEDS_ATTENTION", "PENDING"]
    assert store.get(completed) == proof
    assert store.get(active)["attempt_id"] == active_row["attempt_id"]
    assert store.get(active)["resource_held"]
    assert all(row["state"] == "skipped" for row in status(store, "original-plan").values())
    run_batch(root, config, drain_request="original-plan", driver_factory=scheduler.factory)
    assert len(scheduler.provider.calls) == before
    assert snapshot(root)["state"] == "needs_attention"
    register_rounds(scheduler, store, "user-selected-retry", [queued])
    run_batch(root, config, drain_request="user-selected-retry", driver_factory=scheduler.factory)
    assert len(scheduler.provider.calls) == before + 1
    assert store.get(queued)["phase"] == "COMPLETED"
    assert store.get(active)["session_id"] == "original-sandbox"


def test_recent_observer_lease_prevents_interruption(scheduler):
    owner = scheduler.root / "control/execution-owner.json"
    atomic_json(owner, {"lease_expires_at": "2099-01-01T00:00:00+00:00"})
    with pytest.raises(E2EError, match="EXECUTION_OBSERVER_LEASE_ACTIVE"):
        close_interrupted(scheduler.root, "observer-still-live")
    assert all(row["phase"] == "PENDING" for row in BatchStore(scheduler.root).rows())
