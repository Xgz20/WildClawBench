"""Verify shared Windows workspace aliases before any desktop client dispatch."""
from __future__ import annotations

import base64
import json
import time

from requests import Timeout

from src.wildclawbench_workspace import PROFILE, WINDOWS_ALIAS, WINDOWS_ROOT
from .agentcube import PlatformError
from .common import E2EError, atomic_json, utc_now


def preparation_script():
    # Get-Item sees broken junctions too; never replace an unrelated path. A
    # write/read probe proves the alias actually reaches the requested target.
    return r'''$ErrorActionPreference='Stop'
$workspace='C:\ProgramData\WGUI\workspace\project';$alias='C:\tmp_workspace'
if(Test-Path -LiteralPath $workspace){if((Get-Item -LiteralPath $workspace -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'WINDOWS_WORKSPACE_ROOT_CONFLICT'}}
New-Item -ItemType Directory -Force -Path $workspace|Out-Null
$item=Get-Item -LiteralPath $alias -Force -ErrorAction SilentlyContinue
if($item){
 if($item.LinkType -ne 'Junction' -or (@($item.Target)[0]).TrimEnd([char]92) -ine $workspace){throw 'WINDOWS_WORKSPACE_ALIAS_CONFLICT'}
}else{New-Item -ItemType Junction -Path $alias -Target $workspace|Out-Null}
$name='.wcb-alias-'+[guid]::NewGuid().ToString('N');$nonce=[guid]::NewGuid().ToString('N')
try{
 [IO.File]::WriteAllText((Join-Path $workspace $name),$nonce)
 if([IO.File]::ReadAllText((Join-Path $alias $name)) -ne $nonce){throw 'WINDOWS_WORKSPACE_ALIAS_UNREACHABLE'}
}finally{Remove-Item -LiteralPath (Join-Path $workspace $name) -Force -ErrorAction SilentlyContinue}
$python=Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
if(!(Test-Path -LiteralPath $python)){$cmd=Get-Command python.exe -ErrorAction SilentlyContinue;$python=$cmd.Source}
if(!$python){throw 'WINDOWS_WORKSPACE_PYTHON_UNAVAILABLE'}
$raw=& $python -c 'import json,sys;print(json.dumps(dict(executable=sys.executable,version=list(sys.version_info[:3]))))'
if($LASTEXITCODE -ne 0){throw 'WINDOWS_WORKSPACE_PYTHON_UNAVAILABLE'}
$runtime=$raw|ConvertFrom-Json
if($runtime.version[0] -ne 3){throw 'WINDOWS_WORKSPACE_PYTHON_MISMATCH'}
$proof=@{profile='wildclawbench.workspace-paths/v1';platform='windows';workspace=$workspace;alias=$alias;alias_verified=$true;python=$runtime}|ConvertTo-Json -Depth 4 -Compress
[Console]::Out.Write([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($proof)))
'''


# Only these pre-dispatch operations are replayable. Keep task-run, cleanup
# and model setup outside this retry loop.
EXECUTION_TIMEOUT = 120
RETRY_DELAYS = (2, 4)
CHANNEL_PROBE = "[Console]::Out.Write('WCB_WINDOWS_READY')"


def _probe(driver, sid, name, command, seconds, attempts):
    scoring = driver.uses_scoring_runtime
    delays = RETRY_DELAYS[:1] if scoring else RETRY_DELAYS
    for index in range(len(delays) + 1):
        driver.checkpoint()
        timeout = min(seconds, driver.stop.remaining()) if scoring else seconds
        if timeout <= 0:
            raise E2EError("WINDOWS_WORKSPACE_PROBE_TIMEOUT")
        observation = {"stage": name, "attempt": index + 1, "timeout_seconds": timeout, "started_at": utc_now()}
        start = time.monotonic()
        try:
            reply = driver.client.windows_execute(sid, command, timeout=timeout)
            observation["status"] = "received"
            return reply
        except PlatformError as exc:
            transient = (exc.platform_code == "20008" or isinstance(exc.__cause__, Timeout)
                         or str(exc) == "AGENTCUBE_REQUEST_TIMEOUT")
            observation.update(status="timeout" if transient else "failed", platform_code=exc.platform_code)
            if not transient:
                raise
            if index == len(delays):
                code = "WINDOWS_COMMAND_CHANNEL_TIMEOUT" if name == "channel" else "WINDOWS_WORKSPACE_PROBE_TIMEOUT"
                raise PlatformError(code, uncertain=exc.uncertain, platform_code=exc.platform_code) from exc
        finally:
            observation.update(finished_at=utc_now(), elapsed_ms=round((time.monotonic() - start) * 1000))
            attempts.append(observation)
        driver.stop.wait(delays[index])


def prepare(driver, sid, powershell, *, recheck=False):
    attempts = []
    timing = {"attempts": attempts, "verified": False}
    try:
        if not recheck and not driver.uses_scoring_runtime:
            # A healthy wgui guest need not be able to serve /execute yet.
            probe = _probe(driver, sid, "channel", powershell(CHANNEL_PROBE), 15, attempts)
            if str(probe.get("output") or "").strip() != "WCB_WINDOWS_READY":
                raise E2EError("WINDOWS_COMMAND_CHANNEL_UNVERIFIED")
        result = _probe(driver, sid, "workspace", powershell(preparation_script()),
                        60 if driver.uses_scoring_runtime else EXECUTION_TIMEOUT, attempts)
        proof = _verify(result)
        start = time.monotonic()
        try:
            atomic_json(driver.staging / "metadata/workspace-environment.json", proof)
        finally:
            timing["local_write_ms"] = round((time.monotonic() - start) * 1000)
        timing["verified"] = True
        return proof
    finally:
        # The check after upload must not overwrite first-contact timings.
        name = "workspace-recheck.json" if recheck else "workspace-preparation.json"
        try:
            atomic_json(driver.staging / "metadata" / name, timing)
        except OSError:
            if timing["verified"]:
                raise  # Otherwise preserve the original failure and its uncertainty.


def _verify(result):
    try:
        proof = json.loads(base64.b64decode(result["output"].strip(), validate=True))
        valid = (proof["profile"] == PROFILE and proof["platform"] == "windows"
                 and proof["workspace"] == WINDOWS_ROOT and proof["alias"] == WINDOWS_ALIAS
                 and proof["alias_verified"] is True and proof["python"]["version"][0] == 3
                 and isinstance(proof["python"]["executable"], str))
    except (KeyError, ValueError, TypeError, IndexError):
        valid = False
    if not valid:
        raise E2EError("WINDOWS_WORKSPACE_ENVIRONMENT_UNVERIFIED")
    return proof
