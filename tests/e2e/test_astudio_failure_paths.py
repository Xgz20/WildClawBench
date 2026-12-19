"""AStudio failure paths. No guest launch, model request or execution replay."""
import base64
import hashlib
import json
import os
from pathlib import PureWindowsPath
import shutil
import subprocess
from unittest.mock import Mock

import pytest

from src.e2e import diagnostic_snapshot, windows_runtime
from src.e2e.agentcube import PlatformError
from src.e2e.backend import AStudioSandboxDriver, ControllerRunError, GUEST_WORKSPACE, NATIVE_ROOT
from src.e2e.common import E2EError, read_json
from src.e2e.engine import _error_record


def sandbox(tmp_path):
    driver = object.__new__(AStudioSandboxDriver)
    (tmp_path / "metadata").mkdir(parents=True, exist_ok=True)
    driver.staging = tmp_path
    driver.key = "unit"
    driver.client = Mock()
    driver.store = Mock()
    driver.store.get.return_value = {
        "session_id": "sid", "attempt_id": "attempt", "native_before": {},
        "dispatch_armed_at": "sent", "process_cleanup_intent": {"at": "earlier"},
    }
    return driver


@pytest.mark.parametrize(("stderr", "stage", "submission"), [
    ("guest connection failed\n", "unknown", "unknown"),
    ("guest connection failed stage=run kind=timeout cause=ReadTimeout submission=unknown\n",
     "run", "unknown"),
    ("guest connection failed stage=export kind=connect cause=ConnectError submission=run_returned",
     "export", "run_returned"),
])
def test_missing_report_keeps_guest_error_and_never_resends(tmp_path, stderr, stage, submission):
    driver = sandbox(tmp_path)
    driver.client.download.side_effect = FileNotFoundError("/logs/artifacts/run/report.json")
    with pytest.raises(ControllerRunError) as ex:
        driver._task_report("sid", {"exit_code": 11, "stderr": "private\n" + stderr})
    failure = _error_record(ex.value)
    assert failure["code"] == "CONTROLLER_GUEST_TRANSPORT_FAILED"
    assert "private" not in json.dumps(failure)
    detail = failure["controller_failure"]
    assert detail["stage"] == stage and detail["submission"] == submission
    assert detail["exit_code"] == 11 and detail["report_state"] == "missing"
    assert not (tmp_path / "metadata/report.json").exists()
    driver.client.download.assert_called_once()
    driver.client.submit_job.assert_not_called()


def test_controller_exit_and_report_are_independent(tmp_path):
    driver = sandbox(tmp_path)
    driver.client.download.return_value = b'{"schema_version":2,"status":"completed"}'
    with pytest.raises(ControllerRunError, match="exit_code=13"):
        driver._task_report("sid", {"exit_code": 13})
    assert driver.store.update.call_args.kwargs["report"]["status"] == "completed"
    driver.client.download.return_value = b"private"
    with pytest.raises(ControllerRunError, match="report_state=invalid"):
        driver._task_report("sid", {"exit_code": 11, "stderr": "guest connection failed private"})
    driver.client.download.side_effect = PlatformError("AGENTCUBE_SANDBOX_TIMEOUT", uncertain=True)
    with pytest.raises(PlatformError) as exc:
        driver._task_report("sid", {"exit_code": 11, "stderr": "guest connection failed"})
    assert exc.value.uncertain
    assert _error_record(exc.value)["controller_failure"]["report_state"] == "unreadable"


@pytest.mark.parametrize("message", ["AGENTCUBE_REQUEST_TIMEOUT", "AGENTCUBE_SANDBOX_TIMEOUT"])
@pytest.mark.parametrize("valid", [True, False])
def test_cleanup_timeout_is_observed_once(tmp_path, message, valid):
    driver = sandbox(tmp_path)
    driver.client.windows_execute.side_effect = PlatformError(message, uncertain=True)
    receipt = dict(schema="wildclawbench.agentcube-process-cleanup/v1", platform="win32", phase="completed",
                   success=True, supported=True, after=[], quiet_observed_milliseconds=5000 if valid else 4999,
                   workspace=GUEST_WORKSPACE)
    driver.client.windows_download.return_value = json.dumps(receipt).encode()
    if valid:
        assert driver._cleanup_processes("sid") == receipt
        assert driver._cleanup_processes("sid") == receipt
    else:
        with pytest.raises(E2EError, match="REMOTE_PROCESS_CLEANUP_UNVERIFIED"):
            driver._cleanup_processes("sid")
    driver.client.windows_execute.assert_called_once()
    driver.client.windows_download.assert_called_once_with(
        "sid", r"C:\Windows\Temp\wcb-cleanup-attempt.json", timeout=15)


def test_live_evidence_is_isolated_unverified_and_bounded(tmp_path):
    execution = tmp_path
    tmp_path = execution / "staging"
    driver = sandbox(tmp_path)
    driver._cleanup_processes = Mock(side_effect=E2EError("REMOTE_PROCESS_CLEANUP_UNVERIFIED"))
    root = PureWindowsPath(GUEST_WORKSPACE) / "results"
    native = PureWindowsPath(NATIVE_ROOT)
    stable = root / "subfolder" / "answer.txt"
    trace = native / "date" / "rollout-current.jsonl"
    old = native / "rollout-old.jsonl"
    digest = hashlib.sha256(b"same").hexdigest()
    driver.store.get.return_value["native_before"][str(old)] = {"Sha256": digest}
    files = [{"path": str(p), "size": 4, "sha256": digest} for p in [
        stable, trace, old, root / "changed", root / ".." / "outside", native / "secret.txt",
        root.parent / "results2" / "private", root / "x:stream",
    ]]
    driver.client.windows_execute.return_value = {"output": base64.b64encode(json.dumps(files).encode()).decode()}
    driver.client.windows_download.side_effect = [b"same", b"same", b"late"]
    result = driver.salvage()
    assert not result["complete"] and not result["components"]["process_cleanup"]
    snapshot = tmp_path / result["diagnostic_snapshot"]["path"]
    manifest = read_json(snapshot / "snapshot.json")
    assert manifest["attempt_id"] == "attempt" and manifest["session_id"] == "sid"
    assert manifest["scoring_allowed"] is False and result["diagnostic_snapshot"]["file_count"] == 2
    assert [f["path"] for f in manifest["files"]] == ["results/subfolder/answer.txt", "native/date/rollout-current.jsonl"]
    assert (snapshot / "results/subfolder/answer.txt").read_bytes() == b"same"
    assert not (snapshot / "results/changed").exists()
    assert driver.client.windows_download.call_count == 3
    driver.client.submit_job.assert_not_called()
    assert not (tmp_path / "failure-quiesced-collect").exists()
    assert not (tmp_path / "execution-ready.json").exists()
    row = dict(driver.store.get("unit"), phase="NEEDS_ATTENTION", preservation=result)
    assert diagnostic_snapshot.public_folder(execution, row) == snapshot
    for modified in ({"attempt_id": "another"}, {"session_id": "different"}, {"phase": "COMPLETED"}):
        assert diagnostic_snapshot.public_folder(execution, {**row, **modified}) is None
    result["diagnostic_snapshot"]["path"] = "../other"
    assert diagnostic_snapshot.public_folder(execution, row) is None


def test_secondary_outage_does_not_hide_cleanup_error(tmp_path):
    driver = sandbox(tmp_path)
    driver._cleanup_processes = Mock(side_effect=E2EError("REMOTE_PROCESS_CLEANUP_UNVERIFIED"))
    driver.client.windows_execute.side_effect = PlatformError("private")
    result = driver.salvage()
    assert result["snapshot_error"] == "PlatformError" and result["complete"] is False
    assert "private" not in json.dumps(result)
    assert read_json(tmp_path / "metadata/failure-cleanup-error.json")["error"] == "REMOTE_PROCESS_CLEANUP_UNVERIFIED"
    driver.client.windows_download.assert_not_called()


PWSH = shutil.which("pwsh") or shutil.which("powershell.exe")


def guest_test(tmp_path, script):
    file = tmp_path / "check.ps1"
    file.write_text(script, encoding="utf-8-sig")
    result = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-File", str(file)],
                            cwd=tmp_path, capture_output=True, text=True, timeout=25)
    assert not result.returncode, result.stderr
    return result.stdout.strip()


@pytest.mark.skipif(not PWSH, reason="PowerShell unavailable")
def test_read_only_inventory_ignores_links_and_other_logs(tmp_path):
    native = tmp_path / "native"
    results = tmp_path / "results"
    native.mkdir()
    results.mkdir()
    (native / "rollout-test.jsonl").write_bytes(b"record")
    (native / "private").write_bytes(b"private")
    (results / "folder").mkdir()
    (results / "folder/delivery.txt").write_bytes(b"answer")
    if os.name != "nt":
        (results / "redirect").symlink_to(native, target_is_directory=True)
    output = guest_test(tmp_path, diagnostic_snapshot.inventory_script(native, results))
    manifest = json.loads(base64.b64decode(output))
    assert {entry["path"] for entry in manifest} == {str(native / "rollout-test.jsonl"), str(results / "folder/delivery.txt")}


def test_invalid_exit_override_cannot_enter_powershell(monkeypatch):
    monkeypatch.setenv("WCB_ASTUDIO_WARMUP_EXIT_TIMEOUT_SECONDS", "10; private")
    with pytest.raises(E2EError, match="ASTUDIO_WARMUP_EXIT_TIMEOUT_INVALID"):
        windows_runtime.preparation_script({})


@pytest.mark.skipif(not PWSH, reason="PowerShell unavailable")
@pytest.mark.parametrize(("exit_after", "limit", "total", "expected"), [
    (35, None, 100, "ok"), (35, 30, 100, "ASTUDIO_WARMUP_STILL_RUNNING"),
    (35, 60, 40, "ASTUDIO_WARMUP_STILL_RUNNING"), (51, 65, 100, "ok"),
])
def test_warmup_wait_respects_budget_and_late_restart(tmp_path, monkeypatch, exit_after, limit, total, expected):
    key = "WCB_ASTUDIO_WARMUP_EXIT_TIMEOUT_SECONDS"
    if limit is None:
        monkeypatch.delenv(key, raising=False)
    else:
        monkeypatch.setenv(key, str(limit))
    source = windows_runtime.preparation_script({"sync_clock": False}, execution_login=True)
    (tmp_path / "prepare.ps1").write_text(source, encoding="utf-8-sig")
    code = r"""
$ErrorActionPreference='Stop'
$ast=[scriptblock]::Create((Get-Content -LiteralPath ./prepare.ps1 -Raw -Encoding UTF8)).Ast
foreach($fn in $ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 . ([scriptblock]::Create($fn.Extent.Text))
}
$dir=$PWD.Path
$runtimeClock=@{Elapsed=@{TotalSeconds=0.0}}
$probe=@{catalogAttempt=1}
$catalogBudget=__TOTAL__
function Get-DatabaseLockState {return 'stale'}
function Get-WarmupProcesses {@{pid=22;parentPid=4;startedUtc='2026-01-01T00:00:00Z'}}
function Test-WarmupClient {
 $now=$runtimeClock.Elapsed.TotalSeconds
 return $now -lt __STOP__ -or $now -eq (__STOP__+1)
}
function Start-Sleep($Milliseconds){$runtimeClock.Elapsed.TotalSeconds+=$Milliseconds/1000.0}
function Start-Process {
 $mock=[pscustomobject]@{Id=33;ExitCode=0}
 $mock|Add-Member ScriptMethod WaitForExit {param($ms) return $true}
 return $mock
}
try{Stop-WarmupClient; $result='ok'}catch{$result=$_.Exception.Message}
@{result=$result;probe=$probe}|ConvertTo-Json -Compress -Depth 5
"""
    data = json.loads(guest_test(tmp_path, code.replace("__TOTAL__", str(total)).replace("__STOP__", str(exit_after))))
    assert data["result"] == expected
    probe = data["probe"]
    assert probe["shutdownPid"] == 33 and probe["shutdownStatus"] == "returned"
    assert probe["shutdownTargets"][0]["pid"] == 22
    assert probe["exitBudgetMs"] == min(limit or 60, total - 5) * 1000
    if expected == "ok":
        assert probe["idleWaitMs"] >= (exit_after + 4) * 1000
    else:
        assert probe["remainingProcesses"][0]["pid"] == 22
        assert probe["idleWaitMs"] <= probe["exitBudgetMs"]


@pytest.mark.skipif(not PWSH, reason="PowerShell unavailable")
def test_warmup_retry_only_targets_original_processes_with_time_remaining(tmp_path, monkeypatch):
    monkeypatch.delenv("WCB_ASTUDIO_WARMUP_EXIT_TIMEOUT_SECONDS", raising=False)
    source = windows_runtime.preparation_script({"sync_clock": False}, execution_login=True)
    (tmp_path / "prepare.ps1").write_text(source, encoding="utf-8-sig")
    # Exercise the PowerShell helpers with a virtual clock. No real desktop or login.
    code = r"""
$ErrorActionPreference='Stop'
$ast=[scriptblock]::Create((Get-Content -LiteralPath ./prepare.ps1 -Raw -Encoding UTF8)).Ast
foreach($fn in $ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 . ([scriptblock]::Create($fn.Extent.Text))
}
$dir=$PWD.Path
function Get-DatabaseLockState {if($case -eq 'held'){return 'held'};return 'stale'}
function Get-WarmupProcesses {
 if($case -eq 'unknown'){$probe.processObservationFailed=$true;return}
 $start=if($case -eq 'reused' -and $script:calls){'2026-01-01T00:00:05Z'}else{'2026-01-01T00:00:00Z'}
 @{pid=22;parentPid=4;startedUtc=$start}
}
function Test-WarmupClient {return $script:calls -lt 2 -or $case -eq 'stuck'}
function Start-Sleep($Milliseconds){$runtimeClock.Elapsed.TotalSeconds+=$Milliseconds/1000.0}
function Start-Process {
 $script:calls++
 $mock=[pscustomobject]@{Id=33;ExitCode=0}
 $mock|Add-Member ScriptMethod WaitForExit {param($ms) return $true}
 return $mock
}
foreach($case in 'retry','unknown','held','reused','scoring','startup','stuck','short'){
 $executionLogin=($case -ne 'scoring')
 $catalogBudget=if($case -eq 'short'){38}else{120}
 $script:calls=0
 $runtimeClock=@{Elapsed=@{TotalSeconds=0.0}}
 $probe=@{catalogAttempt=1}
 $stage=if($case -eq 'startup'){'quiescing'}else{'stopping-warmup'}
 try{Stop-WarmupClient $stage; $result='ok'}catch{$result=$_.Exception.Message}
 @{case=$case;result=$result;requests=$probe.shutdownRequests;elapsed=$probe.idleWaitMs}|ConvertTo-Json -Compress
}
"""
    rows = [json.loads(line) for line in guest_test(tmp_path, code).splitlines()]
    assert len(rows) == 8
    for row in rows:
        assert row["requests"] == (2 if row["case"] in {"retry", "stuck"} else 1)
        assert row["elapsed"] <= (33000 if row["case"] == "short" else 60000)
        if row["case"] == "retry":
            assert row["result"] == "ok" and row["elapsed"] >= 33000
        elif row["case"] == "startup":
            assert row["result"] == "ASTUDIO_RUNTIME_STILL_ACTIVE"
        else:
            assert row["result"] == "ASTUDIO_WARMUP_STILL_RUNNING"
