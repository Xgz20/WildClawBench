"""Windows ZIP imports must keep frozen bytes and restore verifier protections."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

from src.e2e import desktop_scoring as scoring
from src.e2e.artifacts import extract_zip, inventory, remove_temporary_tree
from src.e2e.common import E2EError, atomic_json, digest, file_sha256
from src.e2e.desktop_score_import import restore_general_permissions
from tests.e2e.test_desktop_scoring import CONFIG, ITEM


class DesktopScoreImportTests(unittest.TestCase):
    def fixture(self, root):
        archive = root / "windows.zip"
        manifest = {"paths": {"gt": "private/gt"}, "private_scoring": {"workspace_entries": [
            {"path": "nested", "type": "directory", "mode": "0555"},
            {"path": "nested/expected.json", "type": "file", "mode": "0444"},
        ]}}
        with zipfile.ZipFile(archive, "w") as output:
            for name, body in {
                "candidate-original/workspace/results/result.json": b'\xef\xbb\xbf{"answer": 42}',
                "private/gt/nested/expected.json": b'{"answer": 42}',
                "score.json": b'{"result":{"valid":true,"total_score":0}}',
                "attempt-manifest.json": json.dumps(manifest).encode(),
            }.items():
                entry = zipfile.ZipInfo(name)
                entry.create_system = 0  # Windows/DOS attributes do not encode POSIX protections.
                entry.external_attr = 1
                output.writestr(entry, body)
        returned = root / "returned"
        extract_zip(archive, returned)
        target = root / "imported"
        shutil.copytree(returned, target)
        self.addCleanup(lambda: remove_temporary_tree(target) if target.exists() else None)
        return returned, target

    def test_zip_roundtrip_restores_exact_gt_modes_and_seals_all_candidate_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            source, target = self.fixture(Path(directory))
            before = {row["path"]: row["sha256"] for row in inventory(target) if row["kind"] == "file"}
            self.assertTrue((target / "candidate-original").stat().st_mode & 0o222)
            receipt = restore_general_permissions(target)
            for path in [target / "candidate-original", *(target / "candidate-original").rglob("*")]:
                self.assertFalse(path.stat().st_mode & 0o222)
            self.assertEqual((target / "private/gt/nested").stat().st_mode & 0o777, 0o555)
            self.assertEqual((target / "private/gt/nested/expected.json").stat().st_mode & 0o777, 0o444)
            after = {row["path"]: row["sha256"] for row in inventory(target) if row["kind"] == "file"}
            self.assertEqual(before, after)
            self.assertTrue(receipt["content_unchanged"])
            self.assertTrue((source / "candidate-original").stat().st_mode & 0o222)
            self.assertEqual(restore_general_permissions(target)["permissions"], [])

    def test_unexpected_gt_entries_and_symlink_are_rejected_before_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            _, target = self.fixture(Path(directory))
            (target / "private/gt/extra.json").write_text("unexpected")
            with self.assertRaisesRegex(E2EError, "GT_INVENTORY_INVALID"):
                restore_general_permissions(target)
            (target / "private/gt/extra.json").unlink()
            (target / "escape").symlink_to(Path(directory))
            with self.assertRaisesRegex(E2EError, "WORKSPACE_LINK_TARGET_INVALID"):
                restore_general_permissions(target)

    def test_file_only_collection_restores_frozen_empty_directories(self):
        with tempfile.TemporaryDirectory() as directory:
            source, target = self.fixture(Path(directory))
            manifest_path = target / "attempt-manifest.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["private_scoring"]["workspace_entries"].extend([
                {"path": "nested/empty", "type": "directory", "mode": "0555"},
                {"path": "nested/empty/child", "type": "directory", "mode": "0500"},
            ])
            manifest_path.write_text(json.dumps(manifest))
            parent = target / "private/gt/nested"
            parent.chmod(0o555)
            receipt = restore_general_permissions(target)
            self.assertEqual(receipt["restored_empty_gt_directories"], [
                "private/gt/nested/empty", "private/gt/nested/empty/child",
            ])
            self.assertEqual(parent.stat().st_mode & 0o777, 0o555)
            self.assertEqual((parent / "empty/child").stat().st_mode & 0o777, 0o500)
            self.assertEqual(list((parent / "empty/child").iterdir()), [])
            self.assertFalse((source / "private/gt/nested/empty").exists())
            self.assertEqual(restore_general_permissions(target)["restored_empty_gt_directories"], [])

    def test_missing_reference_file_cannot_be_restored_as_an_empty_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            _, target = self.fixture(Path(directory))
            shutil.rmtree(target / "private/gt/nested")
            with self.assertRaisesRegex(E2EError, "GT_INVENTORY_INVALID"):
                restore_general_permissions(target)
            self.assertFalse((target / "private/gt/nested").exists())

    def test_candidate_restore_uses_frozen_inventory_and_only_adds_empty_directories(self):
        with tempfile.TemporaryDirectory() as directory:
            original, target = self.fixture(Path(directory))
            canonical = target / "candidate-original"
            workspace = canonical / "workspace"
            result = workspace / "results/result.json"
            artifact = canonical / "candidate-artifact.json"
            frozen = original / "candidate-original/candidate-artifact.json"
            entries = [
                {"path": "results", "type": "directory"},
                {"path": "results/result.json", "type": "file", "sha256": file_sha256(result)},
                {"path": ".tmp/search", "type": "directory"},
                {"path": ".tmp", "type": "directory"},
            ]
            atomic_json(artifact, {"entries": entries})
            atomic_json(frozen, {"entries": entries[:-1]})
            manifest = json.loads((target / "attempt-manifest.json").read_text())
            manifest["paths"].update(candidate_original="candidate-original/workspace",
                                     candidate_artifact="candidate-original/candidate-artifact.json")
            manifest["digests"] = {"candidate_artifact_sha256": file_sha256(artifact)}
            atomic_json(target / "attempt-manifest.json", manifest)
            with self.assertRaisesRegex(E2EError, "CANDIDATE_ARTIFACT_DRIFT"):
                restore_general_permissions(target, frozen_artifact=frozen)
            shutil.copyfile(artifact, frozen)
            data = result.read_bytes()
            result.unlink()
            with self.assertRaisesRegex(E2EError, "CANDIDATE_INVENTORY_INVALID"):
                restore_general_permissions(target, frozen_artifact=frozen)
            self.assertFalse((workspace / ".tmp").exists())
            result.write_bytes(data)
            workspace.chmod(0o555)
            receipt = restore_general_permissions(target, frozen_artifact=frozen)
            self.assertEqual(receipt["restored_empty_candidate_directories"], [
                "candidate-original/workspace/.tmp", "candidate-original/workspace/.tmp/search",
            ])
            self.assertEqual(result.read_bytes(), data)
            self.assertEqual(list((workspace / ".tmp/search").iterdir()), [])
            self.assertFalse((workspace / ".tmp/search").stat().st_mode & 0o222)
            self.assertFalse((original / "candidate-original/workspace/.tmp").exists())
            again = restore_general_permissions(target, frozen_artifact=frozen)
            self.assertEqual(again["restored_empty_candidate_directories"], [])

    def test_nested_skill_output_must_match_the_only_score_and_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            returned = Path(directory)
            execution = {"batch_id": "batch", "unit_id": "unit", "task_id": "task", "attempt_id": "source"}
            manifest = {"identity": {"batch_id": "batch", "unit_id": "unit", "task_id": "task",
                                     "execution_attempt_id": "other", "scoring_attempt_id": "fixed"}}
            nested = returned / "attempts/batch__unit/task/fixed"
            atomic_json(nested / "attempt-manifest.json", manifest)
            atomic_json(nested / "score.json", {})
            with self.assertRaisesRegex(E2EError, "GENERAL_IDENTITY_MISMATCH"):
                scoring._general_score_path(returned, "fixed", execution)
            manifest["identity"]["execution_attempt_id"] = "source"
            atomic_json(nested / "attempt-manifest.json", manifest)
            self.assertEqual(scoring._general_score_path(returned, "fixed", execution), nested / "score.json")
            atomic_json(returned / "attempts/fixed/score.json", {})
            with self.assertRaisesRegex(E2EError, "GENERAL_IDENTITY_MISMATCH"):
                scoring._general_score_path(returned, "fixed", execution)

    def test_reimport_reuses_the_original_verified_receipt_and_never_changes_the_job(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, _ = self.fixture(root)
            attempt = "desk-original"
            job = root / attempt
            work = job / "work"
            returned = work / "desktop/staging/collect/workspace/attempts" / attempt
            returned.parent.mkdir(parents=True)
            shutil.copytree(source, returned)
            manifest = json.loads((returned / "attempt-manifest.json").read_text())
            identity = {"task_id": "office", "unit_id": "unit", "execution_attempt_id": "exec-1"}
            judge = {"model": "judge"}
            state_path = job / "control/state.json"
            atomic_json(state_path, {"phase": "completed", "attempt_id": attempt, "resource_held": False,
                                    "task_id": "office", "unit_id": "unit", "run_index": 1, "result": {
                **identity, "scoring_attempt_id": attempt, "execution_key": "key", "run_index": 1,
                "scene": "general", "status": "evaluation_error", "agent_used": True, "judge": judge,
                "error": "DESKTOP_SCORING_GT_INVENTORY_INVALID",
            }})
            source_state = state_path.read_bytes()
            context = work / "context"
            atomic_json(context / "handoff.json", {"installed_skills": "unused", "execution_record": "execution.json",
                                                   "scoring_package": "scoring.zip"})
            atomic_json(context / "execution.json", {})
            (context / "scoring.zip").write_bytes(b"package")
            manifest.update(identity={**identity, "scoring_attempt_id": attempt}, source={
                "execution_record_sha256": file_sha256(context / "execution.json"),
                "scoring_package_sha256": file_sha256(context / "scoring.zip"),
            })
            atomic_json(returned / "attempt-manifest.json", manifest)
            atomic_json(returned / "score.json", {"identity": {"attempt_id": attempt}, "judge": judge,
                                                 "result": {"valid": True, "total_score": 0}})
            skill = work / "input/execution/workspace/desktop-scoring-tooling/score-general-e2e"
            verifier = skill / "scripts/score_general_e2e.py"
            verifier.parent.mkdir(parents=True)
            verifier.write_text('print(\'{"status":"PASS"}\')\n')
            atomic_json(skill.parent / "skill-lock.json", {
                "attempt": attempt, "model": judge["model"], "inventory_sha256": digest(scoring._files(skill)),
            })
            output = root / "output"
            try:
                recovered = scoring.reimport_general_score(job, output)
                self.assertEqual(recovered["total_score"], 0)
                self.assertEqual(recovered, scoring.reimport_general_score(job, output))
                self.assertEqual(state_path.read_bytes(), source_state)
                self.assertTrue((returned / "candidate-original").stat().st_mode & 0o222)
                (output / recovered["artifacts"]["log"]["path"]).write_text("{}")
                with self.assertRaisesRegex(E2EError, "DESKTOP_SCORING_REIMPORT_ARTIFACT_DRIFT"):
                    scoring.reimport_general_score(job, output)
            finally:
                if output.is_dir():
                    remove_temporary_tree(output)

    def test_failed_verification_keeps_diagnostic_code_and_redacted_log(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = root / "scoring-verification.json"
            result = subprocess.CompletedProcess([], 2, stdout=b"", stderr=json.dumps({"error": {
                "code": "CANDIDATE_ORIGINAL_DRIFT", "detail": "secret-value-never-public Bearer hidden-token " + "x" * 20000}}).encode())
            with patch.object(scoring.subprocess, "run", return_value=result), patch.dict(scoring.os.environ, {"WCB_API_KEY": "secret-value-never-public"}):
                with self.assertRaisesRegex(E2EError, "DESKTOP_SCORING_VERIFICATION_FAILED"):
                    scoring._run(["python", "verify.py", "verify-score"], root, log=log)
            data = json.loads(log.read_text())
            self.assertEqual(data["steps"][-1]["error_code"], "CANDIDATE_ORIGINAL_DRIFT")
            self.assertEqual(data["steps"][-1]["exit_code"], 2)
            self.assertNotIn("secret-value-never-public", log.read_text())
            self.assertNotIn("hidden-token", log.read_text())

    def test_timeout_is_logged_as_a_verification_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = root / "scoring-verification.json"
            with patch.object(scoring.subprocess, "run", side_effect=subprocess.TimeoutExpired("verify", 180)):
                with self.assertRaisesRegex(E2EError, "DESKTOP_SCORING_VERIFICATION_FAILED"):
                    scoring._run(["python", "verify.py"], root, log=log)
            self.assertEqual(json.loads(log.read_text())["steps"][-1]["error_code"], "DESKTOP_SCORING_VERIFICATION_TIMEOUT")

    def test_verification_error_is_attached_to_the_round_and_sandbox_cleanup_continues(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            work = root / "work"
            work.mkdir()
            log = work / "scoring-verification.json"
            atomic_json(log, {"steps": [{"error_code": "CANDIDATE_ORIGINAL_DRIFT", "occurred_at": "fixture-time"}]})
            driver = Mock()
            driver.execute.side_effect = E2EError("DESKTOP_SCORING_VERIFICATION_FAILED")
            driver.staging = work / "desktop"
            with patch.object(scoring, "_prepare", return_value={}), patch.object(scoring, "ScoringDriver", return_value=driver):
                row = scoring._job(root, ITEM, CONFIG, Mock(), root, "judge", root / "cancel.json")
            self.assertEqual(row["status"], "evaluation_error")
            self.assertIsNone(row["total_score"])
            self.assertEqual(row["failure_diagnostics"]["message"], "评分产物校验失败：CANDIDATE_ORIGINAL_DRIFT")
            self.assertEqual(row["artifacts"]["log"]["sha256"], file_sha256(log))
            driver.client.close.assert_called_once()
