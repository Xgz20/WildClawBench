"""Keep a confirmed AgentCube session identity outside SQLite's write path."""
from .common import E2EError, atomic_json, digest, identifier, read_json


SCHEMA = "wildclawbench.agentcube-session-created/v1"


def _identity(row):
    return {"schema": SCHEMA, "attempt_id": row["attempt_id"], "creation_intent_at": row["creation_intent_at"],
            "runtime_sha256": digest(row["runtime"])}


def write_created_session(execution, row, created):
    atomic_json(execution / "control/session-created.json", {**_identity(row), **created}, create=True)


def read_created_session(execution, row):
    if (not row.get("resource_held") or row.get("session_id") or not row.get("creation_intent_at")
            or row["phase"] not in {"CREATING", "NEEDS_ATTENTION"}):
        return None
    path = execution / "control/session-created.json"
    if not path.exists() and not path.is_symlink():
        return None
    receipt = read_json(path)
    if any(receipt.get(key) != value for key, value in _identity(row).items()):
        raise E2EError("SESSION_CREATION_RECEIPT_IDENTITY_MISMATCH")
    sid = identifier(receipt.get("session_id"), "session_id")
    created_at = receipt.get("created_at")
    if not isinstance(created_at, str) or not created_at:
        raise E2EError("SESSION_CREATION_RECEIPT_INVALID")
    return {"session_id": sid, "created_at": created_at}
