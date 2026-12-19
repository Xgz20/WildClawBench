import base64
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.e2e.agentcube import PlatformError
from src.e2e.common import E2EError, digest
from src.e2e.preprocessing import freeze_assets, normalize_recipe
from src.e2e.windows_preprocess import apply_recipe
from src.e2e.windows_runtime import FAILURE_LOG, preparation_script, prepare_runtime, read_session, validate_runtime


def specification():
    return {"sync_clock": False}


class WindowsRuntimeTests(unittest.TestCase):
    def test_no_scoring_runtime_skips_warmup(self):
        driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=None))
        prepare_runtime(driver, "sid", "wgui", lambda script: script)

    def test_warmup_wait_precedes_login_retry_and_handoff(self):
        for login in (True, False):
            script = preparation_script(specification(), execution_login=login)
            self.assertLess(script.index("Stop-WarmupClient 'quiescing'"), script.index('Copy-Item "$dir\\session.json"'))
            self.assertLess(script.index("Stop-WarmupClient\n", script.index("$priorState=$probe.catalogState")),
                            script.index("$current=Get-Content"))
            self.assertIn("Stop-WarmupClient\n State 'ready'", script)
            self.assertNotIn("Stop-Process", script)

    @unittest.skipUnless(shutil.which("pwsh") or shutil.which("powershell.exe"), "PowerShell unavailable")
    def test_guest_waits_for_stable_idle_without_modifying_lifecycle_lock(self):
        # Load only the generated helper definitions. No product or sandbox is launched.
        test = r'''
$ErrorActionPreference='Stop'
$source=Get-Content -LiteralPath ./prepare.ps1 -Raw -Encoding UTF8
$ast=[scriptblock]::Create($source).Ast
foreach($fn in $ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 . ([scriptblock]::Create($fn.Extent.Text))
}
$data=$dir=$PWD.Path
$lock=Join-Path $data 'userdata\state.sqlite.lifecycle-lock'
$file=Join-Path $lock 'owner.json'
$secret=[guid]::NewGuid().ToString()
$lockTime=[datetime]::UtcNow.AddHours(-1)
$catalogBudget=10
function Test-WarmupClient {return $false}
function Start-Process {throw 'unexpected launch'}
function Get-Process($Id){
 if($scenario -eq 'stale'){return Microsoft.PowerShell.Management\Get-Process -Id 2147483647 -ErrorAction Stop}
 if($scenario -eq 'denied'){throw 'denied'}
 $name=if($scenario -in 'unrelated','reused'){'powershell'}else{'AStudio'}
 $start=switch($scenario){
  'unreadable' {$null}
  'boundary' {$lockTime.AddSeconds(2)}
  'reused' {$lockTime.AddHours(1)}
  'reused-client' {$lockTime.AddMinutes(5)}
  'new-generation' {$lockTime.AddMinutes(5)}
  default {$lockTime.AddMinutes(-1)}
 }
 [pscustomobject]@{Id=$Id;StartTime=$start;ProcessName=$name}
}
function Start-Sleep($Milliseconds){
 $runtimeClock.Elapsed.TotalSeconds+=$Milliseconds/1000.0
 if($scenario -eq 'released'){Remove-Item -LiteralPath $lock -Recurse -Force -ErrorAction SilentlyContinue}
 if($scenario -eq 'new-generation' -and $runtimeClock.Elapsed.TotalSeconds -eq 0.5){
  $owner.token=[guid]::NewGuid().ToString()
  $owner|ConvertTo-Json|Set-Content -LiteralPath $file -Encoding UTF8
 }
}
foreach($scenario in 'absent','held','stale','invalid','bad-time','future','unrelated','boundary',
                     'denied','unreadable','reused','reused-client','new-generation','released'){
 $runtimeClock=@{Elapsed=@{TotalSeconds=0.0}}
 $probe=@{}
 if($scenario -ne 'absent'){
  New-Item -ItemType Directory -Force -Path $lock|Out-Null
  $owner=@{pid=8024;token=$secret;createdAt=$lockTime.ToString('o')}
  if($scenario -eq 'stale'){$owner.pid=2147483647}
  if($scenario -eq 'invalid'){$owner.pid='unverified'}
  if($scenario -eq 'bad-time'){$owner.createdAt='not-a-time'}
  if($scenario -eq 'future'){$owner.createdAt=[datetime]::UtcNow.AddDays(1).ToString('o')}
  $owner|ConvertTo-Json|Set-Content -LiteralPath $file -Encoding UTF8
 }
 try {Stop-WarmupClient; $result='ok'} catch {$result=$_.Exception.Message}
 if($scenario -notin 'absent','released'){
  if((Get-Content -Raw -LiteralPath $file|ConvertFrom-Json).token -ne $owner.token){throw 'owner changed'}
  if(($probe|ConvertTo-Json).Contains($owner.token)){throw 'owner token leaked'}
 }
 @{scenario=$scenario;result=$result;state=$probe.databaseLockState;wait=$probe.idleWaitMs;reason=$probe.lockReason}|ConvertTo-Json -Compress
}
'''
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "prepare.ps1").write_text(preparation_script(specification()), encoding="utf-8-sig")
            (root / "check.ps1").write_text(test, encoding="utf-8-sig")
            result = subprocess.run([shutil.which("pwsh") or shutil.which("powershell.exe"),
                                     "-NoProfile", "-NonInteractive", "-File", "check.ps1"],
                                    cwd=root, capture_output=True, text=True, timeout=25)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual({r["scenario"] for r in rows if r["reason"] == "pid_reused"},
                         {"reused", "reused-client", "new-generation"})
        self.assertEqual({row["scenario"]: (row["result"], row["state"], row["wait"]) for row in rows}, {
            "absent": ("ok", "absent", 500),
            "held": ("ASTUDIO_WARMUP_DATABASE_LOCKED", "held", 4500),
            "stale": ("ok", "stale", 500),
            "boundary": ("ASTUDIO_WARMUP_DATABASE_LOCKED", "held", 4500),
            "reused": ("ok", "stale", 500),
            "reused-client": ("ok", "stale", 500),
            "new-generation": ("ok", "stale", 1000),
            **{key: ("ASTUDIO_WARMUP_IDLE_UNCONFIRMED", "unknown", 4500)
               for key in ("invalid", "bad-time", "future", "unrelated", "denied", "unreadable")},
            "released": ("ok", "absent", 1000),
        })

    def test_lock_failure_is_redacted_and_does_not_mark_preparation_ready(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = specification()
            identity = digest({**spec, "model": "auto", "session_sha256": None})
            driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(), key="key",
                                     staging=Path(directory), client=Mock(), checkpoint=Mock(), _phase=Mock())
            driver.store.get.return_value = {"runtime_prepare": {
                "identity": identity, "launch_intent": "earlier", "status_attempt": "current",
            }}
            observation = {"phase": "stopping-warmup", "databaseLockState": "held",
                           "lockReason": "owner_alive", "lockProcessFamily": "client",
                           "lockCreatedUtc": "2026-12-18T07:20:59.9240000Z",
                           "lockProcessStartedUtc": "2026-12-18T07:20:58.0000000Z",
                           "lockOwnerPid": 2744, "idleWaitMs": 29900, "clientRunning": False,
                           "shutdownStatus": "returned", "shutdownPid": 114, "exitBudgetMs": 60000,
                           "shutdownExitCode": 0, "shutdownTargets": [
                               {"pid": 113, "parentPid": 22, "startedUtc": "2026-12-18T07:20:59.9240000Z"}]}
            driver.client.windows_execute.return_value = {"output": json.dumps({
                "stage": "failed", "identity": identity, "attempt": "current",
                "details": {**observation, "error": "ASTUDIO_WARMUP_DATABASE_LOCKED",
                            "token": "private", "processCommand": "private", "processName": "private",
                            "shutdownTargets": [{**observation["shutdownTargets"][0], "command": "private"},
                                                {"pid": 1, "parentPid": 2, "startedUtc": "private"}]},
            })}
            with self.assertRaisesRegex(E2EError, "ASTUDIO_WARMUP_DATABASE_LOCKED"):
                prepare_runtime(driver, "sid", "wgui", lambda s: s)
            driver._phase.assert_not_called()
            driver.client.upload.assert_not_called()
            for name in (FAILURE_LOG, "astudio-runtime.json"):
                raw = (driver.staging / "metadata" / name).read_text()
                self.assertNotIn("private", raw)
                data = json.loads(raw)
                details = data.get("details", data)
                self.assertEqual({k: details[k] for k in observation}, observation)

    def test_invalid_scoring_options_are_rejected_before_remote_action(self):
        for change in [{"sync_clock": "false"}, {"session_file": 42}]:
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

    def test_execution_preprocessing_applies_frozen_login_without_exporting_it(self):
        session = b'{"uid":"fixture","accountId":"fixture","token":"fixture-token","modelBearerToken":"fixture-model"}'
        raw = b"\xef\xbb\xbf" + session
        sha = sha256(raw).hexdigest()
        asset = {"kind": "astudio_login", "name": "session_file.json", "size": len(raw), "sha256": sha}
        recipe = normalize_recipe({"version_id": 1, "version": 1, "name": "login", "steps": [
            {"kind": "astudio_login", "asset": asset, "timeout": 300},
        ]}, "astronstudio")
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryFile() as transfer:
            root = Path(directory)
            freeze_assets([{"preprocessing": {"overrides": {}, "default": recipe}}], None, root / "assets")
            self.assertFalse((root / "assets").exists())
            transfer.write(json.dumps({sha: base64.b64encode(raw).decode("ascii")}).encode("ascii"))
            transfer.flush()
            driver = SimpleNamespace(unit={"model": "auto"}, store=Mock(), key="key", staging=root, client=Mock(),
                                     checkpoint=Mock(), _phase=Mock(), _checked_job=Mock())
            driver.store.get.return_value = {"attempt_id": "exec-test"}
            identity = digest({"sync_clock": False, "model": "auto", "session_sha256": sha256(session).hexdigest()})
            driver.client.windows_execute.side_effect = [{}, {}, {"output": json.dumps({
                "stage": "ready", "attempt": "exec-test", "identity": identity,
                "details": {"sessionRestored": True, "catalogAccountMatched": True},
            })}]
            with patch.dict("os.environ", {"WCB_ASTUDIO_PREPROCESS_SESSION_FD": str(transfer.fileno())}):
                apply_recipe(driver, "sid", recipe, "wgui", lambda script: script)
            driver.client.upload_private.assert_called_once_with("sid", "/tmp/wcb-runtime-exec-test/session.json", session)
            script = driver.client.upload.call_args.args[2]
            self.assertIn(b"$allowAnyModel=$true", script)
            self.assertNotIn(b"fixture-token", script)
            self.assertIn("rm -f", driver.client.checked.call_args.args[1])
            receipt = json.loads((root / "metadata/preprocessing.json").read_text())
            self.assertEqual(receipt["status"], "passed")
            for path in (root / "metadata").iterdir():
                self.assertNotIn(b"fixture-token", path.read_bytes())

    def test_scoring_login_upload_is_private_and_cleared_even_on_transfer_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            session = root / "fixture.json"
            session.write_bytes(b'{"uid":"fixture","token":"fixture-token","modelBearerToken":"fixture-model"}')
            session.chmod(0o600)
            spec = {**specification(), "session_file": str(session)}
            for result in ("ready", "wrong-account", "upload-failed"):
                with self.subTest(result=result):
                    driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(), key="key",
                                             staging=root, client=Mock(), checkpoint=Mock(), _phase=Mock(), _checked_job=Mock())
                    driver.store.get.return_value = {"attempt_id": "judge"}
                    identity = digest({**spec, "model": "auto", "session_sha256": sha256(session.read_bytes()).hexdigest()})
                    driver.client.windows_execute.return_value = {"output": json.dumps({
                        "attempt": "judge", "stage": "ready", "identity": identity,
                        "details": {"sessionRestored": True, "catalogAccountMatched": result == "ready"},
                    })}
                    if result == "upload-failed":
                        driver._checked_job.side_effect = PlatformError("TRANSFER_FAILED")
                        with self.assertRaisesRegex(PlatformError, "TRANSFER_FAILED"):
                            prepare_runtime(driver, "sid", "wgui", lambda script: script)
                    elif result == "wrong-account":
                        with self.assertRaisesRegex(E2EError, "ASTUDIO_LOGIN_ACCOUNT_MISMATCH"):
                            prepare_runtime(driver, "sid", "wgui", lambda script: script)
                    else:
                        prepare_runtime(driver, "sid", "wgui", lambda script: script)
                        self.assertTrue(driver._phase.call_args.kwargs["runtime_prepare"]["ready"])
                    driver.client.upload_private.assert_called_once_with(
                        "sid", "/tmp/wcb-runtime-judge/session.json", session.read_bytes())
                    self.assertEqual(driver.client.upload.call_count, 1)
                    self.assertNotIn(b"fixture-token", driver.client.upload.call_args.args[2])
                    self.assertIn("/tmp/wcb-runtime-judge/session.json", driver.client.checked.call_args.args[1])

    def test_unknown_launch_is_observed_without_restarting_preparation(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = specification()
            state = {"identity": digest({**spec, "model": "auto", "session_sha256": None}), "launch_intent": "earlier"}
            driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(), key="key",
                                     staging=Path(directory), client=Mock(), checkpoint=Mock(), _phase=Mock(), _checked_job=Mock())
            driver.store.get.return_value = {"attempt_id": "exec-test", "runtime_prepare": state}
            driver.client.windows_execute.return_value = {"output": json.dumps({"stage": "ready", "identity": state["identity"]})}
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
                "identity": state["identity"], "stage": "failed",
                "details": {"error": "ASTUDIO_MODEL_CATALOG_NOT_READY",
                            "phase": "warming-model-catalog", "clientVersion": "3.7.1.255"},
            })}
            with self.assertRaisesRegex(E2EError, "PREPARATION_FAILED: ASTUDIO_MODEL_CATALOG_NOT_READY"):
                prepare_runtime(driver, "sid", "wgui", lambda s: s)
            self.assertEqual(driver.client.windows_execute.call_count, 1)
            diagnostic = json.loads((driver.staging / "metadata" / FAILURE_LOG).read_text())
            self.assertEqual(diagnostic["phase"], "warming-model-catalog")
            self.assertEqual(diagnostic["installed_version"], "3.7.1.255")

    def test_new_resume_ignores_partial_and_stale_receipts_without_relaunching(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = specification()
            identity = digest({**spec, "model": "auto", "session_sha256": None})
            state = {"identity": identity, "launch_intent": "earlier", "status_attempt": "desk-current"}
            driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(), key="key",
                                     staging=Path(directory), client=Mock(), checkpoint=Mock(), _phase=Mock(), _checked_job=Mock())
            driver.store.get.return_value = {"attempt_id": "desk-current", "runtime_prepare": state}
            stale = {"identity": identity, "attempt": "desk-older", "stage": "failed"}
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
            failure = {"identity": identity, "attempt": "desk-current", "stage": "failed",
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
            process = {"identity": identity, "attempt": "desk-current", "stage": "warming-model-catalog"}
            driver.client.windows_execute.return_value = {"output": json.dumps(process)}
            with patch("src.e2e.windows_runtime.time.monotonic", side_effect=[0, 0, 901]), \
                    patch("src.e2e.windows_runtime.time.sleep"), \
                    self.assertRaisesRegex(PlatformError, "ASTUDIO_RUNTIME_PREPARATION_UNRESOLVED") as caught:
                prepare_runtime(driver, "sid", "wgui", lambda s: s)
            self.assertTrue(caught.exception.uncertain)
            driver.client.upload.assert_not_called()
            driver._phase.assert_not_called()
            diagnostic = json.loads((driver.staging / "metadata" / FAILURE_LOG).read_text())
            self.assertEqual(diagnostic["phase"], "warming-model-catalog")
            self.assertEqual(diagnostic["error_code"], "ASTUDIO_RUNTIME_PREPARATION_UNRESOLVED")

    def test_windows_script_upload_preserves_unicode_with_utf8_bom(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = specification()
            identity = digest({**spec, "model": "auto", "session_sha256": None})
            driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(), key="key",
                                     staging=Path(directory), client=Mock(), checkpoint=Mock(), _phase=Mock(), _checked_job=Mock())
            driver.store.get.return_value = {"attempt_id": "exec-test", "phase": "PREPARING"}
            driver.client.windows_execute.return_value = {"output": json.dumps({"identity": identity,
                                                                              "stage": "ready", "attempt": "exec-test"})}
            prepare_runtime(driver, "sid", "wgui", lambda s: s)
            raw = driver.client.upload.call_args.args[2]
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
            self.assertIn("目录预热", raw.decode("utf-8-sig"))
            self.assertEqual(driver._phase.call_args_list[0].kwargs["runtime_prepare"]["status_attempt"], "exec-test")

    def test_preparation_only_reads_the_template_client_version(self):
        script = preparation_script({**specification(), "version": "3.6.3",
                                     "download_url": "https://example.test/installer.exe"})
        self.assertIn(".VersionInfo.ProductVersion", script)
        self.assertIn("ASTUDIO_TEMPLATE_CLIENT_MISSING", script)
        for token in ("3.6.3", "installer.exe", "DownloadFile", "Start-Process $file", "login-secret"):
            self.assertNotIn(token, script)

    def test_cold_scoring_catalog_wait_preserves_execution_budget_and_model_check(self):
        for execution, polls in ((False, 480), (True, 180)):
            with self.subTest(execution=execution):
                script = preparation_script(specification(), model="spark-x2.6", execution_login=execution)
                self.assertIn(f"for($i=0;$i -lt {polls};$i++)", script)
                self.assertIn("$_.slug -ieq 'spark-x2.6'", script)
                self.assertIn("$scopes -contains $catalog.accountScopeHash -and $fresh", script)
                self.assertIn("ASTUDIO_MODEL_CATALOG_NOT_READY", script)

    def test_catalog_diagnostics_include_only_safe_observations_after_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            spec = specification()
            identity = digest({**spec, "model": "auto", "session_sha256": None})
            driver = SimpleNamespace(config=SimpleNamespace(astudio_runtime=spec), store=Mock(),
                                     key="key", staging=Path(directory), client=Mock(), checkpoint=Mock())
            driver.store.get.return_value = {"runtime_prepare": {
                "identity": identity, "launch_intent": "earlier", "status_attempt": "same-attempt",
            }}
            observation = {
                "catalogState": "model_missing", "catalogAttempt": 2,
                "previousCatalogState": "missing", "catalogFresh": True,
                "catalogModelMatched": False, "catalogAccountMatched": True,
                "catalogCount": 4, "catalogFetchedAt": "2026-12-14T15:35:11.0000000+00:00",
                "clientRunning": True,
            }
            driver.client.windows_execute.return_value = {"output": json.dumps({
                "stage": "failed", "identity": identity, "attempt": "same-attempt",
                "details": {**observation, "error": "ASTUDIO_MODEL_CATALOG_NOT_READY",
                            "phase": "warming-model-catalog", "accountScopeHash": "private",
                            "models": ["private"], "token": "private"},
            })}
            with self.assertRaisesRegex(E2EError, "ASTUDIO_MODEL_CATALOG_NOT_READY"):
                prepare_runtime(driver, "sid", "wgui", lambda s: s)
            driver.client.upload.assert_not_called()
            for name in (FAILURE_LOG, "astudio-runtime.json"):
                raw = (driver.staging / "metadata" / name).read_text()
                self.assertNotIn("private", raw)
                data = json.loads(raw)
                details = data.get("details", data)
                self.assertEqual({k: details[k] for k in observation}, observation)

    def test_status_publish_uses_atomic_swap_and_bounded_sharing_retries(self):
        script = preparation_script(specification(), attempt="exec-test")
        self.assertIn("[IO.File]::WriteAllText($pending,$receipt", script)
        self.assertIn("[IO.File]::Replace($pending,$target", script)
        self.assertIn("[IO.File]::Move($pending,$target)", script)
        self.assertIn("-notin @(32,33)) -or $i -ge 19", script)
        self.assertIn("State 'failed' $details 'status-failure.json'", script)
        self.assertIn("attempt='exec-test'", script)

    def test_session_override_requires_explicit_snapshot_request(self):
        template = preparation_script(specification())
        self.assertIn("$restoreSession=$false", template)
        self.assertIn("if($restoreSession){", template)
        self.assertIn("sessionRestored=$restoreSession", template)
        self.assertIn("loginSource=", template)
        explicit = preparation_script({**specification(), "session_file": "/private/session.json"})
        self.assertIn("$restoreSession=$true", explicit)
        self.assertIn("ASTRON_REQUESTED_SESSION_FILE_MISSING", explicit)
