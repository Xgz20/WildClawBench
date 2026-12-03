"""One durable DoubaoWork reservation across batches sharing a runner."""
from pathlib import Path
import os
import sqlite3

from src.dispatch_control import gate

from .common import E2EError, atomic_json, read_json
from .store import BatchStore


CAPABILITY = "doubaowork-serial-execution-v1"
TEMPLATE = "winarena-pc-20261203-a"


def serial_root():
    configured = os.environ.get("WCB_DOUBAOWORK_SERIAL_ROOT")
    default = Path.home() / ".local/state/wildclawbench/doubaowork"
    return Path(configured or default).expanduser().resolve()


def _owner(batch, item):
    return {"batch": str(batch.resolve()), "key": item["key"], "attempt_id": item["attempt_id"]}


def owns(batch, item):
    path = serial_root() / "reservation.json"
    return path.is_file() and read_json(path) == _owner(batch, item)


def admit(batch, store, item):
    """Take the slot before creating a VM and retain it through unresolved cleanup."""
    root = serial_root()
    path = root / "reservation.json"
    candidate = _owner(batch, item)
    with gate(root):
        if path.is_file():
            previous = read_json(path)
            if previous != candidate:
                prior = BatchStore(Path(previous["batch"]))
                if not prior.path.is_file():
                    # Losing our local receipt isn't proof the prior VM was released.
                    return None
                try:
                    row = prior.get_version(previous["key"], previous["attempt_id"])
                except (E2EError, OSError, sqlite3.Error, ValueError):
                    # Only DoubaoWork waits when its preceding receipt is unreadable.
                    return None
                if row["resource_held"]:
                    return None
        # Persist ownership before the reservation becomes eligible for a worker.
        atomic_json(path, candidate)
        if item["phase"] == "PENDING":
            return store.update(item["key"], "RESERVED", resource_held=True,
                                dispatch_wait_reason=None)
        return item
