"""Rebind a completed QwenWork turn from its sealed, quiesced evidence."""
import hashlib
import json
from pathlib import PureWindowsPath

from .backend import GUEST_WORKSPACE, QwenWorkSandboxDriver
from .backup_recovery import recover_binding_backup
from .common import E2EError, file_sha256, read_json
from .product_trace import normalize_product


def _replay(source, item, unit, report, identity, prompt):
    meta = source / "metadata"
    observation = read_json(meta / "failure-quiesced-native-observation.json")
    failure = read_json(meta / "failure.json")
    if (not item.get("session_id") or observation.get("session_id") != item["session_id"]
            or failure.get("message") != item["error"]["message"]
            or failure.get("report_status") != "completed"
            or read_json(meta / "failure-salvage.json").get("complete") is not True):
        raise E2EError("QWENWORK_BACKUP_SESSION_MISMATCH")
    baseline = read_json(meta / "native-before.json")
    before = read_json(meta / "native-before-cleanup.json")
    after = observation["files"]
    if len(after) != 1 or before != after:
        raise E2EError("QWENWORK_BACKUP_NATIVE_INVENTORY_DRIFT")
    path, entry = next(iter(after.items()))
    native = PureWindowsPath(path)
    if (path in baseline or native.suffix != ".jsonl" or ".." in native.parts
            or not native.is_relative_to(QwenWorkSandboxDriver.native_root)
            or entry.get("FullName") != path):
        raise E2EError("QWENWORK_BACKUP_NATIVE_SOURCE_INVALID")
    prefix = hashlib.sha256(path.encode()).hexdigest()[:12]
    primary = source / "native/failure-quiesced" / native.name
    initial = source / "native/before-cleanup" / f"{prefix}-{native.name}"
    for candidate in (primary, initial):
        if (list(candidate.parent.glob("*.jsonl")) != [candidate] or candidate.is_symlink()
                or candidate.stat().st_size != entry["Length"] or file_sha256(candidate) != entry["Sha256"]):
            raise E2EError("QWENWORK_BACKUP_NATIVE_CHANGED_DURING_CLEANUP")
    segments = json.loads((meta / "qwenwork-usage-segments.json").read_text(encoding="utf-8"))
    if not isinstance(segments, list):
        raise E2EError("QWENWORK_BACKUP_USAGE_INVALID")
    binding = normalize_product(
        primary, product="qwenwork", identity=identity, prompt=prompt, guest_cwd=GUEST_WORKSPACE,
        requested_model=unit["model"], requested_effort=unit.get("reasoning_effort"), report=report,
        product_report=read_json(meta / "qwenwork-product-report.json"),
        diagnostics=read_json(meta / "qwenwork-diagnostics.json"),
        usage_rows=segments,
        ownership={"source_path": path, "session_id": native.stem, "fresh": True,
                   "changed_count": 1, "raw_sha256": entry["Sha256"]},
    )
    final = source / "failure-quiesced-collect/evidence/final.txt"
    if not final.is_file() or final.read_text(encoding="utf-8").strip() != binding["final_response"].strip():
        raise E2EError("QWENWORK_BACKUP_FINAL_DRIFT")
    return primary, [], binding


def recover_qwenwork_backup(root, execution_key, expected_attempt_id, expected_backup_sha256):
    return recover_binding_backup(root, execution_key, expected_attempt_id, expected_backup_sha256,
                                  harness="qwenwork", rejection="PRODUCT_", replay=_replay)
