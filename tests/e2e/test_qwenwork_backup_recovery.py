import hashlib
import json
from pathlib import PureWindowsPath

import pytest

from src.e2e.artifacts import remove_temporary_tree, seal_execution, verify_backup
from src.e2e.backup_recovery import preview_execution_backups, recover_execution_backup
from src.e2e.backend import GUEST_WORKSPACE
from src.e2e.common import E2EError, atomic_json, file_sha256
from src.e2e.qwenwork_backup_recovery import recover_qwenwork_backup
from src.e2e.store import BatchStore
from tests.e2e.test_windows_office_products import fixture


@pytest.mark.parametrize("mutation", [None, "wrong_session", "drift", "foreign", "bad_final", "timeout"])
def test_only_recover_complete_frozen_turn(tmp_path, mutation):
    root = tmp_path / "batch"
    prompt = root / "input/execution/PROMPT.md"
    prompt.parent.mkdir(parents=True)
    prompt.write_text("verify")
    manifest = {"schema": "wildclawbench.sandbox-batch/v1", "plan": {"batch_id": "batch"},
                "units": [{"unit_id": "unit", "backend": "agentcube", "harness": "qwenwork",
                           "model": "高级", "task_ids": ["case"]}],
                "tasks": [{"task_id": "case", "input_root": "input", "public_inventory": [],
                           "prompt_sha256": file_sha256(prompt)}]}
    atomic_json(root / "batch.json", manifest)
    key = "unit/run-0001/case"
    identity = {"batch_id": "batch-r0001", "unit_id": "unit", "task_id": "case", "attempt_id": "original"}
    attempt = "units/unit/runs/run-0001/tasks/case/executions/original"
    item = {**identity, "key": key, "run_index": 1, "execution_root": attempt}
    store = BatchStore(root)
    store.initialize(manifest, [item])
    error = {"message": "TASK_NATIVE_BINDING_AMBIGUOUS: PRODUCT_PROMPT_AMBIGUOUS", "report_status": "completed"}
    store.update(key, "FAILED", resource_held=False, session_id="sandbox", error=error)
    source = root / attempt
    staging = source / "staging"
    meta = staging / "metadata"
    final = staging / "native/failure-quiesced/sid.jsonl"
    final.parent.mkdir(parents=True)
    ctx = fixture(final, "qwenwork", "verify", identity)
    remote = r"C:\Users\Docker\.qwenworkcn\projects\test\sid.jsonl"
    assert PureWindowsPath(remote).name == final.name
    inventory = {remote: {"FullName": remote, "Sha256": file_sha256(final), "Length": final.stat().st_size}}
    initial = staging / "native/before-cleanup" / (hashlib.sha256(remote.encode()).hexdigest()[:12] + "-sid.jsonl")
    initial.parent.mkdir(parents=True)
    initial.write_bytes(final.read_bytes() + (b" " if mutation == "drift" else b""))
    atomic_json(meta / "native-before.json", inventory if mutation == "foreign" else {})
    atomic_json(meta / "native-before-cleanup.json", inventory)
    atomic_json(meta / "failure-quiesced-native-observation.json",
                {"session_id": "other" if mutation == "wrong_session" else "sandbox", "files": inventory})
    atomic_json(meta / "failure-salvage.json", {"complete": True})
    atomic_json(meta / "failure.json", error)
    atomic_json(meta / "process-cleanup.json", {"schema": "wildclawbench.agentcube-process-cleanup/v1",
        "phase": "completed", "success": True, "after": [], "quiet_observed_milliseconds": 5001,
        "workspace": GUEST_WORKSPACE})
    if mutation == "timeout":
        ctx["report"]["status"] = "task_timeout"
    atomic_json(meta / "report.json", ctx["report"])
    atomic_json(meta / "qwenwork-product-report.json", ctx["product_report"])
    atomic_json(meta / "qwenwork-diagnostics.json", ctx["diagnostics"])
    (meta / "qwenwork-usage-segments.json").write_text(json.dumps(ctx["usage_rows"]))
    collect = staging / "failure-quiesced-collect"
    (collect / "workspace").mkdir(parents=True)
    answer = collect / "evidence/final.txt"
    answer.parent.mkdir()
    answer.write_text("other" if mutation == "bad_final" else "done")
    atomic_json(collect / "manifest.json", {"schema_version": 2, "files": [
        {"path": "evidence/final.txt", "size": answer.stat().st_size, "sha256": file_sha256(answer)}]})
    try:
        sha = seal_execution(source, identity)["archive_sha256"]
        if mutation:
            with pytest.raises(E2EError, match="QWENWORK_BACKUP_"):
                recover_qwenwork_backup(root, key, "original", sha)
            assert store.get(key)["phase"] == "FAILED" and not store.scoring_rows()
            return
        with pytest.raises(E2EError, match="ATTEMPT_MISMATCH"):
            recover_qwenwork_backup(root, key, "different", sha)
        with pytest.raises(E2EError, match="SOURCE_MISMATCH"):
            recover_qwenwork_backup(root, key, "original", "0" * 64)
        assert preview_execution_backups(root)["rounds"] == [
            {"execution_key": key, "expected_attempt_id": "original", "expected_session_id": "sandbox",
             "expected_backup_sha256": sha}]
        assert store.get(key)["phase"] == "FAILED" and not store.scoring_rows()
        store.update(key, "FAILED", resource_held=True)
        assert not preview_execution_backups(root)["rounds"]
        store.update(key, "FAILED", resource_held=False)
        manifest["units"][0]["harness"] = "other"
        atomic_json(root / "batch.json", manifest)
        with pytest.raises(E2EError, match="BATCH_MANIFEST_DRIFT"):
            recover_execution_backup(root, key, "original", sha)
        manifest["units"][0]["harness"] = "qwenwork"
        atomic_json(root / "batch.json", manifest)
        ready = recover_execution_backup(root, key, "original", sha)
        assert ready == recover_qwenwork_backup(root, key, "original", sha)
        assert not preview_execution_backups(root)["rounds"]
        assert ready["identity"] == identity and ready["trace_status"] == "complete"
        assert store.get(key)["backup_recovery"]["prior_error"] == error
        assert store.get(key)["phase"] == "COMPLETED" and len(store.scoring_rows()) == 1
        assert verify_backup(source)[0]["archive_sha256"] == sha
    finally:
        remove_temporary_tree(root)


def test_unknown_harness_cannot_use_another_clients_backup_adapter(tmp_path):
    root = tmp_path / "batch"
    manifest = {"schema": "wildclawbench.sandbox-batch/v1", "plan": {"batch_id": "batch"},
                "units": [{"unit_id": "other", "harness": "other"}]}
    atomic_json(root / "batch.json", manifest)
    key = "other/run-0001/case"
    store = BatchStore(root)
    store.initialize(manifest, [dict(key=key, unit_id="other", task_id="case", run_index=1, attempt_id="a")])
    store.update(key, "FAILED", resource_held=False,
                 error={"message": "TASK_NATIVE_BINDING_AMBIGUOUS: PRODUCT_PROMPT_AMBIGUOUS"})
    assert not preview_execution_backups(root)["rounds"]
    with pytest.raises(E2EError, match="EXECUTION_BACKUP_HARNESS_UNSUPPORTED"):
        recover_execution_backup(root, key, "a", "0" * 64)
