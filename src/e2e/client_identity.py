"""Observe the installed AStudio binary, independently of template metadata."""
import base64
import json
import logging
import re
import time
import uuid

from requests import Timeout

from .agentcube import PlatformError
from .common import E2EError, atomic_json, read_json

PROFILE = 'wildclawbench.observed-windows-client/v1'
PROBE_TIMEOUTS = (20, 20)
PROBE_BUDGET_SECONDS = 90
PENDING = "WCB_IDENTITY_PENDING"
RETRYABLE_PLATFORM_ERRORS = {
    'AGENTCUBE_SANDBOX_UNREACHABLE', 'AGENTCUBE_SANDBOX_TIMEOUT',
    'WINDOWS_EXECUTE_HTTP_502', 'WINDOWS_EXECUTE_HTTP_503', 'WINDOWS_EXECUTE_HTTP_504',
    'WINDOWS_EXECUTE_INVALID_JSON', 'WINDOWS_EXECUTE_DATA_INVALID',
}
CONFLICT_ERRORS = {'CLIENT_IDENTITY_DRIFT', 'CLIENT_PROCESS_INSTALLATION_MISMATCH'}
LOGGER = logging.getLogger(__name__)


def valid(proof):
    return (isinstance(proof,dict) and proof.get('profile')==PROFILE and proof.get('harness')=='astronstudio'
            and isinstance(proof.get('product_version'),str) and bool(proof['product_version'].strip())
            and isinstance(proof.get('executable_sha256'),str) and bool(re.fullmatch('[0-9a-f]{64}',proof['executable_sha256']))
            and isinstance(proof.get('executable_path'),str)
            and proof['executable_path'].casefold().endswith('\\programs\\astudio\\astudio.exe')
            and isinstance(proof.get('processes'),list)
            and all(isinstance(p,dict) and type(p.get('pid')) is int and isinstance(p.get('path'),str)
                    for p in proof['processes']))


def _decode_probe(response):
    output = response.get('output') if isinstance(response, dict) else None
    if not isinstance(output, str) or not output.strip():
        return None, 'missing_or_empty_output'
    try:
        payload = base64.b64decode(output.strip(), validate=True)
    except ValueError:
        return None, 'invalid_base64'
    try:
        return json.loads(payload), None
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, 'invalid_json'


def _probe(client, sid, command, stage, timing):
    """Retry transport against one guest-side sample, not a new binary hash."""
    failures = []
    deadline = time.monotonic() + PROBE_BUDGET_SECONDS
    while len(failures) < len(PROBE_TIMEOUTS):
        if timing["requests"]:
            time.sleep(1)
        remaining = deadline - time.monotonic()
        if remaining < 1:
            failures.append("probe_deadline")
            break
        timeout = min(PROBE_TIMEOUTS[len(failures)], int(remaining))
        timing["requests"] += 1
        started = time.monotonic()
        try:
            response = client.windows_execute(sid, command, timeout=timeout)
        except PlatformError as error:
            reason = str(error).split(':', 1)[0]
            if isinstance(error.__cause__, Timeout):
                reason = 'request_timeout'
            elif reason not in RETRYABLE_PLATFORM_ERRORS:
                raise
        else:
            if isinstance(response, dict) and str(response.get("output", "")).strip() == PENDING:
                timing["pending"] += 1
                continue
            proof, reason = _decode_probe(response)
            if reason is None:
                if isinstance(proof, dict):
                    metrics = proof.pop("probe_ms", None)
                    if isinstance(metrics, dict):
                        timing["guest_ms"] = {
                            key: value for key, value in metrics.items()
                            if key in {"version", "processes", "hash", "total"}
                            and type(value) is int and 0 <= value <= 600_000
                        }
                    if proof.get("error") == "binary_changed":
                        raise E2EError("CLIENT_IDENTITY_DRIFT")
                    if proof.get("error") in ("version", "processes", "hash"):
                        failures.append("guest_" + proof["error"])
                        break
                if valid(proof):
                    return proof
                failures.append('invalid_proof_fields')
                break  # A decoded but invalid identity requires investigation.
        finally:
            timing["request_ms"].append(round((time.monotonic() - started) * 1000))
        failures.append(reason)
    # Only allowlisted reasons are stored in batch events and exposed by the API.
    raise E2EError(f"CLIENT_IDENTITY_UNVERIFIED: stage={stage} attempts={timing['requests']} "
                   f"reasons={','.join(failures)}")


def _sample_script():
    # A fresh name per stage keeps an old session or earlier observation from
    # satisfying this one. Replaying the same command after a lost HTTP reply
    # reads the atomic result, including when the first request is still running.
    return r'''$ErrorActionPreference='Stop'
$base=Join-Path ([IO.Path]::GetTempPath()) 'wcb-identity-__ID__'
$worker={
 $ErrorActionPreference='Stop'
 $base=Join-Path ([IO.Path]::GetTempPath()) 'wcb-identity-__ID__'
 $clock=[Diagnostics.Stopwatch]::StartNew()
 $ms=@{}
 try {
  $step='version'
  $exe=Join-Path $env:LOCALAPPDATA 'Programs\AStudio\AStudio.exe'
  $file=Get-Item -LiteralPath $exe
  $version=$file.VersionInfo.ProductVersion
  $length=$file.Length
  $written=$file.LastWriteTimeUtc
  $ms.version=$clock.ElapsedMilliseconds
  $step='processes'
  $processes=@(Get-Process -Name AStudio -ErrorAction SilentlyContinue|ForEach-Object {
   if($_.Path){@{pid=$_.Id;path=$_.Path}}
  })
  $ms.processes=$clock.ElapsedMilliseconds-$ms.version
  $step='hash'
  $t=$clock.ElapsedMilliseconds
  $sha=[Security.Cryptography.SHA256]::Create()
  try {
   $share=[IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete
   $stream=[IO.FileStream]::new($exe,[IO.FileMode]::Open,[IO.FileAccess]::Read,$share,1048576,[IO.FileOptions]::SequentialScan)
   try {$hash=[BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','').ToLowerInvariant()}
   finally {$stream.Dispose()}
  } finally {$sha.Dispose()}
  $ms.hash=$clock.ElapsedMilliseconds-$t
  $file.Refresh()
  if(!$file.Exists -or $file.Length -ne $length -or $file.LastWriteTimeUtc -ne $written){
   $step='binary_changed';throw 'changed'
  }
  $proof=@{profile='wildclawbench.observed-windows-client/v1';harness='astronstudio';
   executable_path=$file.FullName;product_version=$version;executable_sha256=$hash;
   observed_at=[DateTime]::UtcNow.ToString('o');processes=$processes}
 } catch {$proof=@{error=$step}}
 $ms.total=$clock.ElapsedMilliseconds
 $proof.probe_ms=$ms
 $json=$proof|ConvertTo-Json -Depth 5 -Compress
 [IO.File]::WriteAllText("$base.tmp",$json,[Text.UTF8Encoding]::new($false))
 [IO.File]::Move("$base.tmp","$base.json")
}
if(![IO.File]::Exists("$base.json")){
 $claimed=$false
 try {
  $claim=[IO.File]::Open("$base.started",[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
  $claim.Dispose()
  $claimed=$true
 } catch {
  if(![IO.File]::Exists("$base.started")){throw}
 }
 if($claimed){
  $encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($worker.ToString()))
  Start-Process -FilePath "$PSHOME\powershell.exe" -WindowStyle Hidden -ArgumentList '-NoProfile','-NonInteractive','-EncodedCommand',$encoded
 }
 for($i=0;$i -lt 12 -and ![IO.File]::Exists("$base.json");$i++){Start-Sleep -Milliseconds 250}
}
if([IO.File]::Exists("$base.json")){
 [Console]::Out.Write([Convert]::ToBase64String([IO.File]::ReadAllBytes("$base.json")))
}else{[Console]::Out.Write('WCB_IDENTITY_PENDING')}
'''.replace("__ID__", uuid.uuid4().hex)


def observe(driver, sid, powershell, stage):
    if stage not in {'before','after'}:raise ValueError('invalid observation stage')
    if driver.product != 'astudio' or not driver.task.get('prompt_adaptation'):
        return None  # Frozen legacy attempts retain their original collection.
    metadata = driver.staging/'metadata'
    timing = {"stage": stage, "requests": 0, "pending": 0, "request_ms": []}
    started = time.monotonic()
    try:
        proof = _probe(driver.client, sid, powershell(_sample_script()), stage, timing)
    finally:
        timing["total_ms"] = round((time.monotonic() - started) * 1000)
        try:
            atomic_json(metadata / f"client-identity-{stage}-timing.json", timing)
        except OSError:
            LOGGER.warning("Could not persist identity timings for stage %s", stage)
    proof['observation_scope']='installed_binary_and_process_path'
    proof['running_path_verified']=bool(proof['processes']) and all(
        p['path'].casefold()==proof['executable_path'].casefold() for p in proof['processes'])
    if proof['processes'] and not proof['running_path_verified']:
        raise E2EError('CLIENT_PROCESS_INSTALLATION_MISMATCH')
    before = metadata/'client-identity-before.json'
    if before.exists():
        prior = read_json(before)
        if any(prior.get(k) != proof.get(k) for k in ('executable_path','product_version','executable_sha256')):
            raise E2EError('CLIENT_IDENTITY_DRIFT')
    elif stage != 'before':
        raise E2EError('CLIENT_IDENTITY_BEFORE_MISSING')
    atomic_json(metadata/f'client-identity-{stage}.json', proof)
    return proof


def observe_advisory(driver, sid, powershell, stage):
    """Capture optional version evidence without changing the execution outcome."""
    try:
        if stage == 'after' and not (driver.staging/'metadata/client-identity-before.json').is_file():
            return None  # There is no baseline to compare against. Keep any prior warning.
        proof = observe(driver, sid, powershell, stage)
        return {**proof, 'status': 'matched' if stage == 'after' else 'before_recorded'} if proof else None
    except (OSError, ValueError) as error:
        if isinstance(error, PlatformError):
            # Free-form gateway diagnostics may include internal details.
            reason = 'WINDOWS_IDENTITY_PROBE_REJECTED'
            if re.fullmatch(r'[0-9]{3,6}', str(error.platform_code)):
                reason += f' ({error.platform_code})'
        elif str(error).split(':', 1)[0] in CONFLICT_ERRORS | {'CLIENT_IDENTITY_UNVERIFIED', 'CLIENT_IDENTITY_BEFORE_MISSING'}:
            reason = str(error)
        else:
            reason = 'CLIENT_IDENTITY_EVIDENCE_IO_OR_FORMAT_ERROR'
        status = 'conflicting_records' if reason in CONFLICT_ERRORS else 'unavailable'
        warning = {'status': status, 'stage': stage, 'reason': reason}
        try:
            atomic_json(driver.staging/'metadata'/f'client-identity-{stage}-warning.json', warning)
        except OSError:
            LOGGER.warning('Could not persist client identity warning for stage %s', stage)
        return warning


def read_observation(restored):
    """Return comparable proof only for a valid matching pair, with advisory status."""
    metadata = restored/'metadata'
    proofs = []
    warnings = []
    for stage in ('before', 'after'):
        path = metadata/f'client-identity-{stage}.json'
        warning = metadata/f'client-identity-{stage}-warning.json'
        for file, items in ((path, proofs), (warning, warnings)):
            try:
                if file.is_symlink():
                    items.append({})
                elif file.exists():
                    items.append(read_json(file))
            except (OSError, ValueError):
                items.append({})
    if not proofs and not warnings:
        return None, None
    if any(w.get('status') == 'conflicting_records' for w in warnings):
        return None, {'status': 'conflicting_records', 'warnings': warnings}
    if len(proofs) != 2 or not all(valid(proof) for proof in proofs):
        return None, {'status': 'unavailable', 'warnings': warnings}
    before, after = proofs
    if any(before[key] != after[key] for key in ('executable_path', 'product_version', 'executable_sha256')):
        return None, {'status': 'conflicting_records', 'warnings': warnings}
    return after, {'status': 'matched', 'warnings': warnings}
