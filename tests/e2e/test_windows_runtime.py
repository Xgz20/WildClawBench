import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.e2e.agentcube import PlatformError
from src.e2e.common import E2EError, digest
from src.e2e.windows_runtime import FAILURE_LOG, installer_script, prepare_runtime, read_session, validate_runtime


def specification():
    return {"version": "3.6.3", "download_url": "https://example.test/installer.exe",
            "size": 1234, "sha512": "a" * 128, "sync_clock": False}


class WindowsRuntimeTests(unittest.TestCase):
    def test_invalid_release_is_rejected_before_remote_action(self):
        for change in [{"download_url": "http://example.test/file"}, {"sha512": "short"}, {"size": 0}]:
            with self.subTest(change=change), self.assertRaises(E2EError):
                validate_runtime({**specification(), **change})

    def test_session_requires_private_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.json"
            path.write_text(json.dumps({"uid": "user", "token": "login-secret", "modelBearerToken": "model-secret"}))
            path.chmod(0o644)
            with self.assertRaises(E2EError):
                read_session(path)
            path.chmod(0o600)
            self.assertEqual(json.loads(read_session(path))["uid"], "user")

    def test_unknown_launch_is_observed_without_installing_again(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = specification()
            state = {"identity": digest({**spec, "model": "auto", "session_sha256": None}), "launch_intent": "earlier"}
            driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(), key="key",
                                     staging=Path(directory), client=Mock(), checkpoint=Mock(), _phase=Mock(), _checked_job=Mock())
            driver.store.get.return_value = {"attempt_id": "exec-test", "runtime_prepare": state}
            driver.client.windows_execute.return_value = {"output": json.dumps({"version": "3.6.3", "stage": "ready", "identity": state["identity"]})}
            prepare_runtime(driver, "sid", "wgui", lambda s: s)
            driver.client.upload.assert_not_called()
            driver._checked_job.assert_not_called()
            self.assertEqual(driver.client.windows_execute.call_count, 1)
            reader = driver.client.windows_execute.call_args.args[1]
            self.assertIn("[IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete", reader)
            self.assertNotIn("status-failure.json", reader)
            self.assertTrue(driver._phase.call_args.kwargs["runtime_prepare"]["ready"])

    def test_changed_runtime_cannot_replace_an_existing_intent(self):
        driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=specification()), store=Mock(), key="key")
        driver.store.get.return_value = {"runtime_prepare": {"identity": "different", "launch_intent": "earlier"}}
        with self.assertRaisesRegex(E2EError, "INPUT_DRIFT"):
            prepare_runtime(driver, "sid", "wgui", lambda s: s)

    def test_failed_preparation_is_reported_without_being_swallowed_as_json_error(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = specification()
            state = {"identity": digest({**spec, "model": "auto", "session_sha256": None}), "launch_intent": "earlier"}
            driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(), key="key",
                                     staging=Path(directory), client=Mock(), checkpoint=Mock(), _phase=Mock())
            driver.store.get.return_value = {"runtime_prepare": state}
            driver.client.windows_execute.return_value = {"output": json.dumps({
                "version": "3.6.3", "identity": state["identity"], "stage": "failed",
                "details": {"error": "ASTUDIO_INSTALLER_EXIT_3", "installerExitCode": 3,
                            "phase": "installing", "before": "3.7.1"},
            })}
            with self.assertRaisesRegex(E2EError, "PREPARATION_FAILED: ASTUDIO_INSTALLER_EXIT_3"):
                prepare_runtime(driver, "sid", "wgui", lambda s: s)
            self.assertEqual(driver.client.windows_execute.call_count, 1)
            diagnostic = json.loads((driver.staging / "metadata" / FAILURE_LOG).read_text())
            self.assertEqual(diagnostic["installer_exit_code"], 3)
            self.assertEqual(diagnostic["phase"], "installing")
            self.assertEqual(diagnostic["installed_version"], "3.7.1")

    def test_new_resume_ignores_partial_and_stale_receipts_without_relaunching(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = specification()
            identity = digest({**spec, "model": "auto", "session_sha256": None})
            state = {"identity": identity, "launch_intent": "earlier", "status_attempt": "desk-current"}
            driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(), key="key",
                                     staging=Path(directory), client=Mock(), checkpoint=Mock(), _phase=Mock(), _checked_job=Mock())
            driver.store.get.return_value = {"attempt_id": "desk-current", "runtime_prepare": state}
            stale = {"version": "3.6.3", "identity": identity, "attempt": "desk-older", "stage": "failed"}
            ready = {**stale, "attempt": "desk-current", "stage": "ready"}
            driver.client.windows_execute.side_effect = [
                PlatformError("WINDOWS_COMMAND_FAILED"), {"output": "{partial"},
                {"output": "\n".join(map(json.dumps, (stale, ready)))},
            ]
            with patch("src.e2e.windows_runtime.time.sleep") as sleep:
                prepare_runtime(driver, "sid", "wgui", lambda s: s)
            self.assertEqual(sleep.call_count, 2)
            driver.client.upload.assert_not_called()
            driver._checked_job.assert_not_called()
            self.assertIn("status-failure.json", driver.client.windows_execute.call_args.args[1])
            self.assertTrue(driver._phase.call_args.kwargs["runtime_prepare"]["ready"])

    def test_failed_publication_archives_typed_error_without_guest_message(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = specification()
            identity = digest({**spec, "model": "auto", "session_sha256": None})
            state = {"identity": identity, "launch_intent": "earlier", "status_attempt": "desk-current"}
            driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(), key="key",
                                     staging=Path(directory), client=Mock(), checkpoint=Mock(), _phase=Mock())
            driver.store.get.return_value = {"attempt_id": "desk-current", "runtime_prepare": state}
            failure = {"version": "3.6.3", "identity": identity, "attempt": "desk-current", "stage": "failed",
                       "details": {"error": "guest-private-text", "errorType": "System.IO.IOException",
                                   "statusWrite": True, "winerror": 32, "phase": "quiescing"}}
            driver.client.windows_execute.return_value = {"output": json.dumps(failure)}
            with self.assertRaisesRegex(E2EError, "ASTUDIO_RUNTIME_STATUS_PUBLISH_FAILED"):
                prepare_runtime(driver, "sid", "wgui", lambda s: s)
            for name in (FAILURE_LOG, "astudio-runtime.json"):
                self.assertNotIn("guest-private-text", (driver.staging / "metadata" / name).read_text())
            diagnostic = json.loads((driver.staging / "metadata" / FAILURE_LOG).read_text())
            self.assertEqual(diagnostic["winerror"], 32)
            self.assertEqual(diagnostic["phase"], "quiescing")
            driver._phase.assert_not_called()

    def test_no_terminal_receipt_keeps_last_stage_and_the_existing_launch_intent(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = specification()
            identity = digest({**spec, "model": "auto", "session_sha256": None})
            state = {"identity": identity, "launch_intent": "earlier", "status_attempt": "desk-current"}
            driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(), key="key",
                                     staging=Path(directory), client=Mock(), checkpoint=Mock(), _phase=Mock())
            driver.store.get.return_value = {"attempt_id": "desk-current", "runtime_prepare": state}
            process = {"version": "3.6.3", "identity": identity, "attempt": "desk-current", "stage": "installing"}
            driver.client.windows_execute.return_value = {"output": json.dumps(process)}
            with patch("src.e2e.windows_runtime.time.monotonic", side_effect=[0, 0, 901]), \
                    patch("src.e2e.windows_runtime.time.sleep"), \
                    self.assertRaisesRegex(PlatformError, "ASTUDIO_RUNTIME_PREPARATION_UNRESOLVED") as caught:
                prepare_runtime(driver, "sid", "wgui", lambda s: s)
            self.assertTrue(caught.exception.uncertain)
            driver.client.upload.assert_not_called()
            driver._phase.assert_not_called()
            diagnostic = json.loads((driver.staging / "metadata" / FAILURE_LOG).read_text())
            self.assertEqual(diagnostic["phase"], "installing")
            self.assertEqual(diagnostic["error_code"], "ASTUDIO_RUNTIME_PREPARATION_UNRESOLVED")

    def test_windows_script_upload_preserves_unicode_with_utf8_bom(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = specification()
            identity = digest({**spec, "model": "auto", "session_sha256": None})
            driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(), key="key",
                                     staging=Path(directory), client=Mock(), checkpoint=Mock(), _phase=Mock(), _checked_job=Mock())
            driver.store.get.return_value = {"attempt_id": "exec-test", "phase": "PREPARING"}
            driver.client.windows_execute.return_value = {"output": json.dumps({"version": "3.6.3", "identity": identity,
                                                                              "stage": "ready", "attempt": "exec-test"})}
            prepare_runtime(driver, "sid", "wgui", lambda s: s)
            raw = driver.client.upload.call_args.args[2]
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
            self.assertIn("目录预热", raw.decode("utf-8-sig"))
            self.assertEqual(driver._phase.call_args_list[0].kwargs["runtime_prepare"]["status_attempt"], "exec-test")

    def test_installer_is_verified_before_execution_and_uses_private_backup(self):
        script = installer_script(specification())
        self.assertLess(script.index("ASTUDIO_INSTALLER_DIGEST_MISMATCH"), script.index("Start-Process $file"))
        self.assertIn("backup-before-install", script)
        self.assertIn("/KEEP_APP_DATA", script)
        self.assertNotIn("login-secret", script)

    def test_status_publish_uses_atomic_swap_and_bounded_sharing_retries(self):
        script = installer_script(specification(), attempt="exec-test")
        self.assertIn("[IO.File]::WriteAllText($pending,$receipt", script)
        self.assertIn("[IO.File]::Replace($pending,$target", script)
        self.assertIn("[IO.File]::Move($pending,$target)", script)
        self.assertIn("-notin @(32,33)) -or $i -ge 19", script)
        self.assertIn("State 'failed' $details 'status-failure.json'", script)
        self.assertIn("attempt='exec-test'", script)
        self.assertEqual(script.count("Start-Process $file"), 1)

    def test_session_override_requires_explicit_snapshot_request(self):
        template = installer_script(specification())
        self.assertIn("$restoreSession=$false", template)
        self.assertIn("if($restoreSession){", template)
        self.assertIn("sessionRestored=$restoreSession", template)
        self.assertIn("loginSource=", template)
        explicit = installer_script({**specification(), "session_file": "/private/session.json"})
        self.assertIn("$restoreSession=$true", explicit)
        self.assertIn("ASTRON_REQUESTED_SESSION_FILE_MISSING", explicit)
