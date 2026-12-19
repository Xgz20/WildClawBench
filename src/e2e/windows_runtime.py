"""Prepare the template-installed AStudio client for execution or desktop scoring."""
from __future__ import annotations

import base64
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import re
import shlex
import time

from .agentcube import PlatformError
from .common import E2EError, atomic_json, digest, identifier, utc_now

GUEST = r"C:\ProgramData\WGUI\runtime-bootstrap"
DATA = r"C:\Users\Docker\AppData\Local\Programs\AStudio Data"
FAILURE_LOG = "astudio-runtime-failure.json"
RUNTIME_STAGES = {"starting", "quiescing", "warming-model-catalog", "stopping-warmup", "ready"}
LEGACY_INSTALLER_FIELDS = {"version", "download_url", "size", "sha512"}


def scoring_runtime_options(spec):
    if spec is None:
        return None
    if not isinstance(spec, dict) or set(spec) - (LEGACY_INSTALLER_FIELDS | {"session_file", "sync_clock"}):
        raise E2EError("ASTUDIO_RUNTIME_CONFIG_INVALID")
    return {key: value for key, value in spec.items() if key not in LEGACY_INSTALLER_FIELDS}


def validate_runtime(spec):
    session = spec.get("session_file")
    if type(spec.get("sync_clock", True)) is not bool or (session is not None and not isinstance(session, str)):
        raise E2EError("ASTUDIO_RUNTIME_CONFIG_INVALID")
    if session:
        read_session(Path(session).expanduser())


def read_session(path):
    if not path.is_file() or (os.name != "nt" and path.stat().st_mode & 0o077):
        raise E2EError("ASTRON_SESSION_FILE_MUST_BE_PRIVATE")
    raw = path.read_bytes()
    validate_session(raw)
    return raw


def validate_session(raw, *, require_account=False):
    fields = ("uid", "token", "modelBearerToken")
    if require_account:
        fields += ("accountId",)
    try:
        session = json.loads(raw.decode("utf-8-sig") if require_account else raw)
        valid = isinstance(session, dict) and all(isinstance(session.get(k), str) and session[k].strip()
                                                 for k in fields)
    except (ValueError, RecursionError):
        valid = False
    if not valid:
        raise E2EError("ASTRON_SESSION_FILE_INVALID")


def execution_session(asset):
    try:
        fd = int(os.environ["WCB_ASTUDIO_PREPROCESS_SESSION_FD"])
        bundle = json.loads(os.pread(fd, os.fstat(fd).st_size, 0))
        encoded = bundle[asset["sha256"]]
        raw = base64.b64decode(encoded, validate=True)
    except (OSError, KeyError, TypeError, ValueError):
        raise E2EError("ASTUDIO_LOGIN_SESSION_UNAVAILABLE") from None
    if len(raw) != asset["size"] or hashlib.sha256(raw).hexdigest() != asset["sha256"]:
        raise E2EError("ASTUDIO_LOGIN_SESSION_DIGEST_MISMATCH")
    validate_session(raw, require_account=True)
    # The product's own JSON reader expects UTF-8 without a BOM.
    return raw.removeprefix(b"\xef\xbb\xbf")


def _warmup_exit_seconds():
    value = os.environ.get("WCB_ASTUDIO_WARMUP_EXIT_TIMEOUT_SECONDS", "60")
    if not re.fullmatch(r"[1-9][0-9]{0,2}", value) or int(value) < 5:
        raise E2EError("ASTUDIO_WARMUP_EXIT_TIMEOUT_INVALID")
    return int(value)


def preparation_script(spec, identity=None, model="auto", *, attempt=None, execution_login=False,
                       any_catalog_model=False, timeout=900):
    values = {"GUEST": GUEST, "DATA": DATA,
              "IDENTITY": identity or digest(spec), "MODEL": model, "ATTEMPT": attempt or "",
              "RESTORE_SESSION": "$true" if spec.get("session_file") or execution_login else "$false",
              "EXECUTION_LOGIN": "$true" if execution_login else "$false",
              # Cold scoring VMs can take most of three minutes just to start
              # the desktop backend. The controller still enforces its deadline.
              "CATALOG_POLLS": "180" if execution_login else "480",
              "TIMEOUT_SECONDS": str(int(timeout)),
              "EXIT_SECONDS": str(_warmup_exit_seconds()),
              "ANY_CATALOG_MODEL": "$true" if any_catalog_model else "$false"}
    script = r'''$ErrorActionPreference='Stop'
$dir='__GUEST__';$data='__DATA__';$exe='C:\Users\Docker\AppData\Local\Programs\AStudio\AStudio.exe';$restoreSession=__RESTORE_SESSION__
$runtimeStage='starting';$publishingStatus=$false
$executionLogin=__EXECUTION_LOGIN__;$allowAnyModel=__ANY_CATALOG_MODEL__
$runtimeClock=[Diagnostics.Stopwatch]::StartNew()
$catalogBudget=__TIMEOUT_SECONDS__
$probe=$null
function State($stage,$details,$name='status.json'){
 $script:runtimeStage=$stage
 $script:publishingStatus=$true
 $receipt=@{stage=$stage;details=$details;identity='__IDENTITY__';attempt='__ATTEMPT__';utc=(Get-Date).ToUniversalTime().ToString('o')}|ConvertTo-Json -Depth 5 -Compress
 $target=Join-Path $dir $name
 $pending=Join-Path $dir ('.runtime-status-'+[Guid]::NewGuid().ToString('N')+'.tmp')
 try {
  [IO.File]::WriteAllText($pending,$receipt,[Text.Encoding]::UTF8)
  for($i=0;;$i++){
   try {
    if([IO.File]::Exists($target)){[IO.File]::Replace($pending,$target,[NullString]::Value)}
    else{[IO.File]::Move($pending,$target)}
    $script:publishingStatus=$false
    return
   } catch {
    $io=$_.Exception.GetBaseException()
    if(($io -isnot [IO.IOException]) -or (($io.HResult -band 0xFFFF) -notin @(32,33)) -or $i -ge 19){throw}
    Start-Sleep -Milliseconds 250
   }
  }
 } finally {
  Remove-Item -LiteralPath $pending -Force -ErrorAction SilentlyContinue
 }
}
function Test-WarmupClient {
 # Desktop and its Electron backend both run the template's AStudio.exe.
 try {$apps=Get-Process -Name AStudio -ErrorAction Stop}
 catch {
  if($_.FullyQualifiedErrorId -like 'NoProcessFoundForGivenName*'){return $false}
  throw 'ASTUDIO_WARMUP_PROCESS_UNVERIFIED'
 }
 foreach($app in $apps){
  if($app.Path -ieq $exe){return $true}
  if(!$app.Path -and !$app.HasExited){throw 'ASTUDIO_WARMUP_PROCESS_UNVERIFIED'}
 }
 return $false
}
function Get-DatabaseLockState {
 # Never remove or rename a lifecycle lock. AStudio reclaims a dead owner's
 # directory on startup. A failed process query is not evidence of exit.
 $lock=Join-Path $data 'userdata\state.sqlite.lifecycle-lock'
 foreach($field in 'lockOwnerPid','lockCreatedUtc','lockProcessStartedUtc','lockProcessFamily','lockReason'){
  $probe.Remove($field)
 }
 # Keep the owner nonce in memory only, so two different owners of a reused
 # PID cannot count as two stable samples.
 $script:lockGeneration=$null
 try {
  if(!(Test-Path -LiteralPath $lock -ErrorAction Stop)){return 'absent'}
  $file=Join-Path $lock 'owner.json'
  foreach($path in @($lock,$file)){
   if([IO.File]::GetAttributes($path) -band [IO.FileAttributes]::ReparsePoint){return 'unknown'}
  }
  $share=[IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete
  $stream=[IO.File]::Open($file,[IO.FileMode]::Open,[IO.FileAccess]::Read,$share)
  try {
   $reader=[IO.StreamReader]::new($stream,[Text.Encoding]::UTF8)
   try {$owner=$reader.ReadToEnd()|ConvertFrom-Json} finally {$reader.Dispose()}
  } finally {$stream.Dispose()}
  if(($owner.pid -isnot [int] -and $owner.pid -isnot [long]) -or $owner.pid -le 0 -or
     $owner.pid -gt [int]::MaxValue -or $owner.token -isnot [string] -or
     $owner.token -notmatch '^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'){return 'unknown'}
  # PowerShell 5.1 returns ISO strings. Newer versions may deserialize a DateTime.
  if($owner.createdAt -is [DateTime] -and $owner.createdAt.Kind -ne [DateTimeKind]::Unspecified){
   $created=$owner.createdAt.ToUniversalTime()
  }elseif($owner.createdAt -is [string] -and
          $owner.createdAt -match '^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,7})?(?:Z|[+-]\d\d:\d\d)$'){
   $created=[DateTimeOffset]::Parse($owner.createdAt,[Globalization.CultureInfo]::InvariantCulture).UtcDateTime
  }else{return 'unknown'}
  if($created -gt [DateTime]::UtcNow.AddSeconds(2)){return 'unknown'}
  $probe.lockOwnerPid=[int]$owner.pid
  $probe.lockCreatedUtc=$created.ToString('o')
  $script:lockGeneration=$owner.token
  try {
   $process=Get-Process -Id $probe.lockOwnerPid -ErrorAction Stop
  } catch {
   if($_.FullyQualifiedErrorId -like 'NoProcessFoundForGivenId*'){
    $probe.lockReason='owner_exited'
    return 'stale'
   }
   return 'unknown'
  }
  if(!$process -or $process.Id -ne $probe.lockOwnerPid -or
     [string]::IsNullOrWhiteSpace($process.ProcessName)){return 'unknown'}
  $startTime=$process.StartTime
  if($startTime -isnot [DateTime] -or $startTime -eq [DateTime]::MinValue){return 'unknown'}
  $started=$startTime.ToUniversalTime()
  if($started -gt [DateTime]::UtcNow.AddSeconds(2)){return 'unknown'}
  $probe.lockProcessStartedUtc=$started.ToString('o')
  $family=$process.ProcessName -replace '\.exe$',''
  $probe.lockProcessFamily=if($family -in @('astudio','astronstudio','acode','astron-code','node','bun','electron')){
   'client'
  }else{'other'}
  # Match AStudio's two-second tolerance. The process cannot own an older
  # lock, even if this boot reused the same PID for the same executable.
  if($started -gt $created.AddSeconds(2)){
   $probe.lockReason='pid_reused'
   return 'stale'
  }
  # A name mismatch alone is not sufficient permission to overwrite login data.
  if($probe.lockProcessFamily -ne 'client'){
   $probe.lockReason='unverified_owner'
   return 'unknown'
  }
  $probe.lockReason='owner_alive'
  return 'held'
 } catch {return 'unknown'}
}
function Get-WarmupProcesses {
 # Confirm identity before a second graceful request. Never infer idle from CIM.
 try {
  $processes=@(Get-CimInstance Win32_Process -Filter "Name='AStudio.exe'" -OperationTimeoutSec 2 -ErrorAction Stop)
  if($processes | Where-Object {!$_.ExecutablePath}){$probe.processObservationFailed=$true}
  foreach($app in ($processes|Where-Object {$_.ExecutablePath -ieq $exe}|Select-Object -First 16)){
   @{pid=[int]$app.ProcessId;parentPid=[int]$app.ParentProcessId;startedUtc=$app.CreationDate.ToUniversalTime().ToString('o')}
  }
 } catch {$probe.processObservationFailed=$true}
}
function Request-WarmupShutdown($deadline,$activeError){
 if($runtimeClock.Elapsed.TotalSeconds -ge $deadline){throw $activeError}
 $probe.shutdownStatus='pending'
 $probe.shutdownRequests++
 $stopper=Start-Process $exe -ArgumentList '--shutdown-for-uninstall' -PassThru
 $probe.shutdownPid=$stopper.Id
 $wait=$deadline-$runtimeClock.Elapsed.TotalSeconds
 if($wait -le 0 -or !$stopper.WaitForExit([int]($wait*1000))){
  $probe.shutdownStatus='timeout'
  throw $activeError
 }
 $probe.shutdownStatus='returned'
 $probe.shutdownExitCode=$stopper.ExitCode
}
function Stop-WarmupClient($stage='stopping-warmup'){
 $startedAt=$runtimeClock.Elapsed.TotalSeconds
 $deadline=[Math]::Min($startedAt+__EXIT_SECONDS__.0,$catalogBudget-5.0)
 $activeError=if($stage -eq 'quiescing'){'ASTUDIO_RUNTIME_STILL_ACTIVE'}else{'ASTUDIO_WARMUP_STILL_RUNNING'}
 $probe.exitBudgetMs=[int][Math]::Max(0.0,($deadline-$startedAt)*1000)
 $probe.clientRunning=Test-WarmupClient
 $probe.databaseLockState=Get-DatabaseLockState
 $probe.shutdownStatus='not_needed'
 $probe.shutdownRequests=0
 foreach($field in 'shutdownPid','shutdownExitCode','firstShutdownExitCode','remainingProcesses','processObservationFailed'){
  $probe.Remove($field)
 }
 $probe.shutdownTargets=@()
 $handoff=($stage -eq 'stopping-warmup' -and ($probe.clientRunning -or $probe.catalogAttempt))
 if($probe.clientRunning){
  $probe.shutdownTargets=@(Get-WarmupProcesses)
  $probe.shutdownStatus='pending'
 }
 State $stage $probe
 try{
  if($probe.clientRunning){
   Request-WarmupShutdown $deadline $activeError
  }
  # Only the login warmup we started is eligible for one extra graceful request.
  # A pre-existing desktop, a new process generation or an active lock is not.
  $canRetry=$executionLogin -and $handoff -and !$probe.processObservationFailed -and
    $probe.shutdownTargets.Count -gt 0 -and $probe.shutdownTargets.Count -lt 16
  # During handoff allow a late Electron child or a changing lock generation
  # to invalidate the idle streak before the controller opens a new window.
  $previous=$null;$idleSince=$null
  do {
   $probe.clientRunning=Test-WarmupClient
   $probe.databaseLockState=Get-DatabaseLockState
   $now=$runtimeClock.Elapsed.TotalSeconds
   $probe.idleWaitMs=[int](($now-$startedAt)*1000)
   $sample="$($probe.databaseLockState)/$($probe.lockOwnerPid)/$($probe.lockCreatedUtc)/$($probe.lockProcessStartedUtc)/$script:lockGeneration"
   $idle=!$probe.clientRunning -and $probe.databaseLockState -in @('absent','stale')
   if($now -ge $deadline){break}
   if(!$probe.clientRunning){$canRetry=$false}
   if($canRetry -and $now-$startedAt -ge 30 -and $deadline-$now -gt 5 -and
      $probe.databaseLockState -in @('absent','stale')){
    $canRetry=$false
    $live=@(Get-WarmupProcesses)
    $original=@($probe.shutdownTargets | ForEach-Object {"$($_.pid)/$($_.startedUtc)"})
    $foreign=@($live | Where-Object {"$($_.pid)/$($_.startedUtc)" -notin $original})
    if(!$probe.processObservationFailed -and $live.Count -gt 0 -and !$foreign.Count -and
       $deadline-$runtimeClock.Elapsed.TotalSeconds -gt 5){
     $probe.firstShutdownExitCode=$probe.shutdownExitCode
     Request-WarmupShutdown $deadline $activeError
     State $stage $probe
     $previous=$null
     continue
    }
   }
   if(!$idle -or $sample -ne $previous){$idleSince=$now}
   if($idle -and $sample -eq $previous -and (!$handoff -or $now-$idleSince -ge 3.0)){return}
   $previous=if($idle){$sample}else{$null}
   if($now+0.5 -ge $deadline){break}
   Start-Sleep -Milliseconds 500
  } while($true)
  if($probe.clientRunning){throw $activeError}
  if($probe.databaseLockState -eq 'held'){throw 'ASTUDIO_WARMUP_DATABASE_LOCKED'}
  throw 'ASTUDIO_WARMUP_IDLE_UNCONFIRMED'
 }catch{
  $probe.idleWaitMs=[int](($runtimeClock.Elapsed.TotalSeconds-$startedAt)*1000)
  $probe.remainingProcesses=@(Get-WarmupProcesses)
  throw
 }
}
try{
 if(!(Test-Path -LiteralPath $exe -PathType Leaf)){throw 'ASTUDIO_TEMPLATE_CLIENT_MISSING'}
 $clientVersion=(Get-Item -LiteralPath $exe).VersionInfo.ProductVersion
 $probe=@{}
 Stop-WarmupClient 'quiescing'
 $initialLock=$probe.Clone()
 if($restoreSession){
  $checkedGeneration=$script:lockGeneration
  if(!(Test-Path "$dir\session.json")){throw 'ASTRON_REQUESTED_SESSION_FILE_MISSING'}
  if(Get-CimInstance Win32_Process|Where-Object{$_.ExecutablePath -eq $exe}){throw 'ASTUDIO_AUTH_RESTORE_REQUIRES_IDLE_APP'}
  $s=Get-Content -Raw -Encoding UTF8 "$dir\session.json"|ConvertFrom-Json
  if(!$s.uid -or !$s.token -or !$s.modelBearerToken){throw 'ASTRON_SESSION_INVALID'}
  if($executionLogin -and !$s.accountId){throw 'ASTRON_SESSION_INVALID'}
  # CIM enumeration and parsing the staged snapshot can take time. A restarted
  # backend or a replaced lock invalidates the earlier quiescence observation.
  $probe.clientRunning=Test-WarmupClient
  $probe.databaseLockState=Get-DatabaseLockState
  if($probe.clientRunning){throw 'ASTUDIO_AUTH_RESTORE_REQUIRES_IDLE_APP'}
  if($probe.databaseLockState -eq 'held'){throw 'ASTUDIO_WARMUP_DATABASE_LOCKED'}
  if($probe.databaseLockState -notin @('absent','stale') -or $script:lockGeneration -cne $checkedGeneration){
   throw 'ASTUDIO_WARMUP_IDLE_UNCONFIRMED'
  }
  if(!$executionLogin -and (Test-Path "$data\userdata\astron-session.json")){Copy-Item "$data\userdata\astron-session.json" "$dir\previous-session.json" -Force}
  Copy-Item "$dir\session.json" "$data\userdata\astron-session.json" -Force
  $who=[Security.Principal.WindowsIdentity]::GetCurrent().Name
  & icacls "$data\userdata\astron-session.json" /inheritance:r /grant:r "$($who):F" 'SYSTEM:F'|Out-Null
  if($executionLogin -and $LASTEXITCODE -ne 0){throw 'ASTUDIO_LOGIN_SESSION_ACL_FAILED'}
  Remove-Item "$dir\session.json"
 }elseif(Test-Path "$dir\session.json"){
  # 没有显式请求账号覆盖时，旧暂存文件不得改变模板账号。
  Remove-Item "$dir\session.json" -Force
 }
 $session=Get-Content -Raw -Encoding UTF8 "$data\userdata\astron-session.json"|ConvertFrom-Json
 if($executionLogin -and $session.accountId -cne $s.accountId){throw 'ASTUDIO_LOGIN_ACCOUNT_MISMATCH'}
 $sha=[Security.Cryptography.SHA256]::Create()
 $scopes=@();foreach($namespace in @('AStudio','AstronStudio')){$key=$namespace+':provider-model-catalog:v1:account'+[char]0+$session.accountId;$scopes+=([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($key)))).Replace('-','').ToLower()}
 $catalogPath=Join-Path $data 'userdata\provider-model-catalog-v1.json'
 $matched=$false
 $priorState=$null
 for($round=1;$round -le 2;$round++){
  if(Test-Path -LiteralPath $catalogPath){
   Move-Item -LiteralPath $catalogPath -Destination "$dir\previous-provider-model-catalog.json" -Force
  }
  $probe=@{catalogAttempt=$round;catalogState='starting';previousCatalogState=$priorState}
  State 'warming-model-catalog' $probe
  $started=[DateTimeOffset]::UtcNow
  if(!(Test-WarmupClient)){Start-Process $exe|Out-Null}
  for($i=0;$i -lt __CATALOG_POLLS__;$i++){
   $probe=@{catalogAttempt=$round;previousCatalogState=$priorState;catalogState='missing'}
   if([IO.File]::Exists($catalogPath)){
    try{
     $probe.catalogState='unreadable'
     $catalog=Get-Content -Raw -Encoding UTF8 -LiteralPath $catalogPath|ConvertFrom-Json
     $fetched=[DateTimeOffset]::Parse($catalog.fetchedAt)
     $models=@($catalog.models|Where-Object{$allowAnyModel -or $_.name -ieq '__MODEL__' -or $_.slug -ieq '__MODEL__'})
     $fresh=$fetched -ge $started.AddSeconds(-2)
     $probe.catalogFetchedAt=$fetched.ToUniversalTime().ToString('o')
     $probe.catalogCount=@($catalog.models).Count
     $probe.catalogAccountMatched=$scopes -contains $catalog.accountScopeHash
     $probe.catalogFresh=$fresh
     $probe.catalogModelMatched=$models.Count -gt 0
     if($scopes -contains $catalog.accountScopeHash -and $fresh -and $models.Count -gt 0){
      $probe.catalogState='ready'
      $matched=$true
      break
     }
     if(!$fresh){$probe.catalogState='stale'}
     elseif(!$probe.catalogAccountMatched){$probe.catalogState='account_mismatch'}
     else{$probe.catalogState='model_missing'}
    }catch{$probe.catalogState='unreadable'}
   }
   if($i % 10 -eq 0){
    $probe.clientRunning=Test-WarmupClient
    State 'warming-model-catalog' $probe
   }
   if($executionLogin -and $runtimeClock.Elapsed.TotalSeconds -ge $catalogBudget-5){break}
   Start-Sleep -Seconds 1
  }
  if($matched){break}
  $probe.clientRunning=Test-WarmupClient
  State 'warming-model-catalog' $probe
  # Only retry a transient catalog failure. Never replay login or reset the step deadline.
  if(!$executionLogin -or $round -eq 2 -or $probe.catalogState -notin @('missing','stale','unreadable') -or
     $catalogBudget-$runtimeClock.Elapsed.TotalSeconds -lt 45){break}
  $priorState=$probe.catalogState
  Stop-WarmupClient
  if($catalogBudget-$runtimeClock.Elapsed.TotalSeconds -lt 20){break}
  $current=Get-Content -Raw -Encoding UTF8 "$data\userdata\astron-session.json"|ConvertFrom-Json
  if($current.accountId -cne $session.accountId){throw 'ASTUDIO_LOGIN_ACCOUNT_MISMATCH'}
 }
 if(!$matched){throw 'ASTUDIO_MODEL_CATALOG_NOT_READY'}
 # 目录预热不能替控制器占有实例；持久化目录后退出本准备步骤启动的客户端。
 Stop-WarmupClient
 State 'ready' ($probe + @{initialIdle=$initialLock;clientVersion=$clientVersion;model='__MODEL__';warmupStopped=$true;sessionRestored=$restoreSession;loginSource=$(if($restoreSession){'explicit_snapshot'}else{'template'})})
}catch{
 $failure=$_;$cause=$failure.Exception.GetBaseException()
 $reason=$cause.Message
 if($executionLogin -and $reason -cnotmatch '^(?:ASTUDIO|ASTRON)_[A-Z0-9_]{1,80}$'){$reason='ASTUDIO_RUNTIME_PREPARATION_ERROR'}
 $details=@{error=$reason;errorType=$cause.GetType().FullName;errorId=$failure.FullyQualifiedErrorId;phase=$runtimeStage;statusWrite=$publishingStatus;clientVersion=$clientVersion}
 if($probe){$details+=$probe}
 if($cause -is [IO.IOException]){$details.winerror=$cause.HResult -band 0xFFFF}
 # A locked progress receipt must not prevent reporting a terminal failure.
 State 'failed' $details 'status-failure.json'
 exit 1
}finally{
 if($executionLogin){Remove-Item -LiteralPath "$dir\session.json" -Force -ErrorAction SilentlyContinue}
}
'''
    for key, value in values.items():
        script = script.replace("__" + key + "__", value.replace("'", "''"))
    return script


def _status_reader(attempt):
    names = "@('status-failure.json','status.json')" if attempt else "@('status.json')"
    return rf"""
$ErrorActionPreference='Stop';$dir='{GUEST}'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$sharing=[IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete
foreach($name in {names}){{
 $file=$null;$reader=$null
 try {{
  $file=[IO.File]::Open((Join-Path $dir $name),[IO.FileMode]::Open,[IO.FileAccess]::Read,$sharing)
  $reader=[IO.StreamReader]::new($file,[Text.Encoding]::UTF8)
  $receipt=$reader.ReadToEnd()
  if($receipt){{[Console]::Out.WriteLine($receipt)}}
 }} catch {{
  $io=$_.Exception.GetBaseException()
  if(($io -isnot [IO.IOException]) -or (($io.HResult -band 0xFFFF) -notin @(2,3,32,33))){{throw}}
 }} finally {{
  if($reader){{$reader.Dispose()}}elseif($file){{$file.Dispose()}}
 }}
}}
"""


def _failure_receipt(driver, status, *, unresolved=False, execution_login=False):
    details = status.get("details")
    if not isinstance(details, dict):
        details = {}
    message = details.get("error")
    code = "ASTUDIO_RUNTIME_PREPARATION_ERROR"
    if unresolved:
        code = "ASTUDIO_RUNTIME_PREPARATION_UNRESOLVED"
    elif isinstance(message, str) and re.fullmatch(r"(?:ASTUDIO|ASTRON)_[A-Z0-9_]{1,80}", message):
        code = message
    elif details.get("statusWrite") is True or (
        isinstance(message, str) and (GUEST + r"\status.json").casefold() in message.casefold()
        and details.get("errorType") == "System.IO.IOException"
    ):
        code = "ASTUDIO_RUNTIME_STATUS_PUBLISH_FAILED"
    phase = details.get("phase", status.get("stage"))
    receipt = {"schema": "wildclawbench.astudio-runtime-failure/v1",
               "domain": "environment_preprocessing" if execution_login else "scoring_runtime",
               "error_code": code, "occurred_at": utc_now()}
    if isinstance(phase, str) and phase in RUNTIME_STAGES:
        receipt["phase"] = phase
    installed = details.get("clientVersion")
    if isinstance(installed, str) and re.fullmatch(r"\d+(?:\.\d+){1,3}", installed):
        receipt["installed_version"] = installed
    for field in ("errorType", "errorId"):
        value = details.get(field)
        if isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.,-]{0,127}", value):
            receipt[field] = value
    if type(details.get("winerror")) is int and 0 <= details["winerror"] <= 0xFFFF:
        receipt["winerror"] = details["winerror"]
    for field in ("catalogState", "previousCatalogState"):
        if details.get(field) in ("starting", "missing", "unreadable", "stale", "account_mismatch", "model_missing", "ready"):
            receipt[field] = details[field]
    if details.get("shutdownStatus") in ("not_needed", "pending", "timeout", "returned"):
        receipt["shutdownStatus"] = details["shutdownStatus"]
    for field in ("shutdownTargets", "remainingProcesses"):
        if isinstance(details.get(field), list):
            receipt[field] = [
                {k: entry[k] for k in ("pid", "parentPid", "startedUtc")}
                for entry in details[field][:16] if isinstance(entry, dict)
                and all(type(entry.get(k)) is int and 0 <= entry[k] <= 0xFFFFFFFF for k in ("pid", "parentPid"))
                and isinstance(entry.get("startedUtc"), str)
                and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,7})?Z", entry["startedUtc"])
            ]
    for field in ("shutdownPid", "shutdownExitCode", "firstShutdownExitCode"):
        if type(details.get(field)) is int and -(2**31) <= details[field] <= 0xFFFFFFFF:
            receipt[field] = details[field]
    if type(details.get("shutdownRequests")) is int and 0 <= details["shutdownRequests"] <= 2:
        receipt["shutdownRequests"] = details["shutdownRequests"]
    for field in ("catalogFresh", "catalogAccountMatched", "catalogModelMatched", "clientRunning",
                  "processObservationFailed"):
        if type(details.get(field)) is bool:
            receipt[field] = details[field]
    if details.get("databaseLockState") in ("absent", "stale", "held", "unknown"):
        receipt["databaseLockState"] = details["databaseLockState"]
    if type(details.get("lockOwnerPid")) is int and 0 < details["lockOwnerPid"] <= 0x7FFFFFFF:
        receipt["lockOwnerPid"] = details["lockOwnerPid"]
    if details.get("lockReason") in ("pid_reused", "owner_exited", "owner_alive", "unverified_owner"):
        receipt["lockReason"] = details["lockReason"]
    if details.get("lockProcessFamily") in ("client", "other"):
        receipt["lockProcessFamily"] = details["lockProcessFamily"]
    for field in ("lockCreatedUtc", "lockProcessStartedUtc"):
        if isinstance(details.get(field), str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,7})?Z", details[field]):
            receipt[field] = details[field]
    for field in ("catalogAttempt", "catalogCount", "idleWaitMs", "exitBudgetMs"):
        if type(details.get(field)) is int and 0 <= details[field] <= 1000000:
            receipt[field] = details[field]
    fetched = details.get("catalogFetchedAt")
    if isinstance(fetched, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT[0-9:.]{8,18}(?:Z|[+-]\d\d:\d\d)", fetched):
        receipt["catalogFetchedAt"] = fetched
    atomic_json(driver.staging / "metadata" / FAILURE_LOG, receipt)
    return receipt


def prepare_runtime(driver, sid, wgui, powershell, *, login_asset=None, timeout=900):
    execution_login = login_asset is not None
    if execution_login:
        spec = {"sync_clock": False}
        session = execution_session(login_asset)
    else:
        spec = scoring_runtime_options(driver.config.astudio_runtime)
        if spec is None:
            return
        validate_runtime(spec)
        session = read_session(Path(spec["session_file"]).expanduser()) if spec.get("session_file") else None
    unit = getattr(driver, "unit", {})
    model = unit.get("model", "auto")
    any_catalog_model = execution_login and (model.casefold() == "auto" or bool(unit.get("custom_model")))
    identity = digest({**spec, "model": model, "session_sha256": hashlib.sha256(session).hexdigest() if session else None})
    row = driver.store.get(driver.key)
    state = row.get("runtime_prepare", {})
    if state and state.get("identity") != identity:
        raise E2EError("ASTUDIO_RUNTIME_INPUT_DRIFT")
    if state.get("ready"):
        return
    if spec.get("sync_clock", True):
        script = "$ErrorActionPreference='Stop';$before=[DateTimeOffset]::UtcNow;$target=[DateTimeOffset]::Parse('" + utc_now() + "');if([Math]::Abs(($before-$target).TotalSeconds)-gt 120){Set-Date -Date $target.LocalDateTime|Out-Null};@{before=$before.ToString('o');after=[DateTimeOffset]::UtcNow.ToString('o');source='controller-utc'}|ConvertTo-Json -Compress"
        clock = driver.client.windows_execute(sid, powershell(script), timeout=30)
        atomic_json(driver.staging / "metadata/windows-clock.json", json.loads(clock["output"].strip()))
    if not state.get("launch_intent"):
        attempt = identifier(row["attempt_id"], "attempt_id")
        remote = "/tmp/wcb-runtime-" + attempt
        driver.client.checked(sid, "mkdir -p " + shlex.quote(remote) + " && chmod 700 " + shlex.quote(remote))
        # Windows PowerShell 5.1 对无 BOM 脚本按本地代码页读取，中文注释可能吞掉后续行。
        driver.client.upload(sid, remote + "/prepare.ps1",
                             preparation_script(spec, identity, model, attempt=attempt, execution_login=execution_login,
                                                any_catalog_model=any_catalog_model, timeout=timeout).encode("utf-8-sig"))
        secure = "$d='" + GUEST + "';New-Item -ItemType Directory -Force $d|Out-Null;$who=[Security.Principal.WindowsIdentity]::GetCurrent().Name;icacls $d /inheritance:r /grant:r \"$($who):(OI)(CI)F\" 'SYSTEM:(OI)(CI)F'|Out-Null"
        driver.client.windows_execute(sid, powershell(secure), timeout=30)
        try:
            if session:
                driver.client.upload_private(sid, remote + "/session.json", session)
            driver._checked_job("runtime-upload", wgui + " workspace upload --source " + shlex.quote(remote) + " --guest " + shlex.quote(GUEST))
        finally:
            if session:
                driver.client.checked(sid, "rm -f -- " + shlex.quote(remote + "/session.json"))
        state = {"identity": identity, "launch_intent": utc_now(),
                 "status_attempt": attempt, "ready": False}
        driver._phase("PREPARING", runtime_prepare=state)
        launch = "$d='" + GUEST + "';Start-Process powershell.exe -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',($d+'\\prepare.ps1') -RedirectStandardOutput ($d+'\\prepare.stdout') -RedirectStandardError ($d+'\\prepare.stderr')|Out-Null"
        try:
            driver.client.windows_execute(sid, powershell(launch), timeout=30)
        except PlatformError:
            # 启动回执不明时只观察同一状态文件，避免重复恢复登录。
            pass
    attempt = state.get("status_attempt")
    command = powershell(_status_reader(attempt))
    last_status = {}
    if execution_login:
        started = datetime.fromisoformat(state["launch_intent"].replace("Z", "+00:00"))
        remaining = max(0, timeout - (datetime.now(timezone.utc) - started).total_seconds())
    else:
        remaining = timeout
    deadline = time.monotonic() + remaining
    while time.monotonic() < deadline:
        driver.checkpoint()
        try:
            result = driver.client.windows_execute(sid, command, timeout=30)
        except PlatformError:
            result = {}
        output = result.get("output")
        for line in output.split("\n") if isinstance(output, str) else ():
            try:
                status = json.loads(line.strip().lstrip("\ufeff"))
            except ValueError:
                continue  # Old workers can still expose an incomplete in-place write.
            if (not isinstance(status, dict) or status.get("identity") != identity
                    or (attempt and status.get("attempt") != attempt)):
                continue
            last_status = status
            stage = status.get("stage")
            if stage == "failed":
                diagnostic = _failure_receipt(driver, status, execution_login=execution_login)
                status["details"] = {"error": diagnostic["error_code"], **{
                    key: value for key, value in diagnostic.items()
                    if key not in ("schema", "domain", "error_code", "occurred_at")}}
            atomic_json(driver.staging / "metadata/astudio-runtime.json", status)
            if stage == "failed":
                if execution_login:
                    raise E2EError(diagnostic["error_code"])
                raise E2EError("ASTUDIO_RUNTIME_PREPARATION_FAILED: " + diagnostic["error_code"])
            if stage == "ready":
                details = status.get("details")
                if session and (not isinstance(details, dict) or details.get("sessionRestored") is not True
                                or details.get("catalogAccountMatched") is not True):
                    raise E2EError("ASTUDIO_LOGIN_ACCOUNT_MISMATCH")
                driver._phase("PREPARING", runtime_prepare={**state, "ready": True, "completed_at": utc_now()})
                return
        time.sleep(2)
    _failure_receipt(driver, last_status, unresolved=True, execution_login=execution_login)
    if execution_login:
        raise E2EError("ASTUDIO_LOGIN_VERIFICATION_TIMEOUT")
    raise PlatformError("ASTUDIO_RUNTIME_PREPARATION_UNRESOLVED", uncertain=True)
