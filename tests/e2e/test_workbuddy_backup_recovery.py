import json

import pytest

from src.e2e.artifacts import remove_temporary_tree, seal_execution
from src.e2e.backend import GUEST_WORKSPACE
from src.e2e.common import E2EError, atomic_json, file_sha256
from src.e2e.store import BatchStore
from src.e2e.workbuddy_backup_recovery import recover_workbuddy_backup
from src.e2e.backup_recovery import preview_execution_backups, recover_execution_backup
from src.e2e.qwenwork_backup_recovery import recover_qwenwork_backup


def test_workbuddy_failure_backup_recovers_same_attempt_without_changing_source(tmp_path):
    root = tmp_path / "batch"
    prompt = "Check the input table"
    base = root / "input/execution/PROMPT.md"
    base.parent.mkdir(parents=True)
    base.write_text(prompt)
    model = "spark-x2.6"
    manifest = {"schema": "wildclawbench.sandbox-batch/v1", "plan": {"batch_id": "batch"},
                "units": [{"unit_id": "unit", "backend": "agentcube", "harness": "workbuddy",
                           "model": model, "task_ids": ["case"]}],
                "tasks": [{"task_id": "case", "input_root": "input", "public_inventory": [],
                           "prompt_sha256": file_sha256(base)}]}
    atomic_json(root / "batch.json", manifest)
    key = "unit/run-0001/case"
    identity = {"batch_id": "batch-r0001", "unit_id": "unit", "run_index": 1, "task_id": "case",
                "attempt_id": "original"}
    attempt_rel = "units/unit/runs/run-0001/tasks/case/executions/original"
    item = {**identity, "key": key, "execution_root": attempt_rel}
    store = BatchStore(root)
    store.initialize(manifest, [item])
    store.update(key, "FAILED", session_id="sandbox", resource_held=False,
                 error={"message": "TASK_NATIVE_BINDING_AMBIGUOUS: WORKBUDDY_SINGLE_TASK_BINDING_AMBIGUOUS"})
    source = root / attempt_rel
    staging = source / "staging"
    meta = staging / "metadata"
    atomic_json(meta / "report.json", {"schema_version": 2, "status": "completed"})
    atomic_json(meta / "process-cleanup.json", {"schema": "wildclawbench.agentcube-process-cleanup/v1",
        "phase": "completed", "success": True, "after": [],
        "quiet_observed_milliseconds": 5050, "workspace": GUEST_WORKSPACE})
    atomic_json(meta / "native-before.json", {})
    atomic_json(meta / "workbuddy-product-report.json", {"product_version": "5.12.2", "product_report": True,
        "workflow": {"workspace": GUEST_WORKSPACE, "model": model}})
    atomic_json(meta / "workbuddy-diagnostics.json", {"workspace": GUEST_WORKSPACE, "model": model, "max_mode": False})
    original = staging / "native/before-cleanup/session.jsonl"
    original.parent.mkdir(parents=True)
    ctx = {"type": "message", "sessionId": "native", "cwd": GUEST_WORKSPACE, "timestamp": "2026-12-07T08:00:00Z"}
    original.write_text("\n".join(map(json.dumps, [
        {**ctx, "role": "user", "content": f"<user_query>{prompt}</user_query>", "id": "user",
         "providerData": {"agent": "cli", "conversationRequestId": "main"}},
        {**ctx, "role": "user", "id": "notice", "content": '<teammate-message teammate_id="system">Task ready</teammate-message>',
         "providerData": {"agent": "cli", "conversationRequestId": "main", "teammateMessage": {"from": "system"}}},
        {**ctx, "role": "assistant", "status": "completed", "content": "Final",
         "providerData": {"conversationRequestId": "main", "requestModelName": model}},
    ])) + "\n")
    final = staging / "native/failure-quiesced/session.jsonl"
    final.parent.mkdir()
    final.write_bytes(original.read_bytes())
    atomic_json(meta / "failure-quiesced-native-observation.json", {"session_id": "sandbox", "files": {
        r"C:\profile\session.jsonl": {"Sha256": file_sha256(final), "Length": final.stat().st_size},
    }})
    collect = staging / "failure-quiesced-collect"
    candidate = collect / "workspace/results/answer.txt"
    candidate.parent.mkdir(parents=True)
    candidate.write_bytes(b"frozen candidate")
    atomic_json(collect / "manifest.json", {"schema_version": 2, "files": [
        {"path": "workspace/results/answer.txt", "size": candidate.stat().st_size, "sha256": file_sha256(candidate)}
    ]})
    archive = source / "backups/execution-original.zip"
    try:
        receipt = seal_execution(source, {k: v for k, v in identity.items() if k != "run_index"})
        sha = receipt["archive_sha256"]
        with pytest.raises(E2EError, match="WORKBUDDY_BACKUP_SOURCE_MISMATCH"):
            recover_workbuddy_backup(root, key, "original", "0" * 64)
        assert store.get(key)["phase"] == "FAILED"
        assert preview_execution_backups(root)["rounds"][0]["expected_backup_sha256"] == sha
        with pytest.raises(E2EError, match="QWENWORK_BACKUP_RECOVERY_NOT_ELIGIBLE"):
            recover_qwenwork_backup(root, key, "original", sha)
        ready = recover_execution_backup(root, key, "original", sha)
        assert ready == recover_workbuddy_backup(root, key, "original", sha)
        assert preview_execution_backups(root)["rounds"] == []
        assert store.get(key)["phase"] == "COMPLETED"
        assert ready["identity"]["attempt_id"] == "original" and ready["trace_status"] == "complete"
        output = root / ready["execution_root"] / "original"
        assert (output / "collect/workspace/results/answer.txt").read_bytes() == b"frozen candidate"
        assert (output / "native/failure-quiesced/session.jsonl").read_bytes() == (source / "original/native/failure-quiesced/session.jsonl").read_bytes()
        assert file_sha256(archive) == sha
        assert len(store.scoring_rows()) == 1
    finally:
        remove_temporary_tree(root)
