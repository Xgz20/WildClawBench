from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from src.e2e import doubao_serial
from src.e2e.store import BatchStore


def batch(root, label):
    store = BatchStore(root / label)
    item = {"key": "unit/run-0001/case", "unit_id": "unit", "run_index": 1,
            "task_id": "case", "attempt_id": "attempt-" + label}
    store.initialize({}, [item])
    return store, store.get(item["key"])


def test_concurrent_batches_share_reservation_until_confirmed_release(tmp_path, monkeypatch):
    monkeypatch.setenv("WCB_DOUBAOWORK_SERIAL_ROOT", str(tmp_path / "shared"))
    left = batch(tmp_path, "tenant-a")
    right = batch(tmp_path, "tenant-b")
    start = Barrier(2)

    def reserve(pair):
        store, item = pair
        start.wait(timeout=5)
        return doubao_serial.admit(store.root, store, item)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(reserve, (left, right)))
    assert sum(result is not None for result in results) == 1
    winner, loser = (left, right) if results[0] else (right, left)
    won, item = winner
    waiting, queued = loser
    assert doubao_serial.owns(won.root, item)
    assert waiting.get(queued["key"])["phase"] == "PENDING"

    # A process restart or an inconclusive delete must not free the slot.
    won.update(item["key"], "NEEDS_ATTENTION", session_id="owned-session", cleanup={"confirmed": False})
    reopened = BatchStore(won.root)
    assert doubao_serial.admit(waiting.root, waiting, queued) is None
    assert doubao_serial.admit(reopened.root, reopened, reopened.get(item["key"])) is not None
    reopened.update(item["key"], "FAILED", resource_held=False, cleanup={"confirmed": True})
    assert doubao_serial.admit(waiting.root, waiting, queued) is not None
    assert not doubao_serial.owns(won.root, item)
