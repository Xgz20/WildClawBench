"""Observe the installed AStudio binary, independently of template metadata."""
import base64
import json
import re
import time

from requests import Timeout

from .agentcube import PlatformError
from .common import E2EError, atomic_json, read_json

PROFILE = 'wildclawbench.observed-windows-client/v1'
PROBE_TIMEOUTS = (30, 60, 60)
RETRYABLE_PLATFORM_ERRORS = {
    'AGENTCUBE_SANDBOX_UNREACHABLE', 'AGENTCUBE_SANDBOX_TIMEOUT',
    'WINDOWS_EXECUTE_HTTP_502', 'WINDOWS_EXECUTE_HTTP_503', 'WINDOWS_EXECUTE_HTTP_504',
    'WINDOWS_EXECUTE_INVALID_JSON', 'WINDOWS_EXECUTE_DATA_INVALID',
}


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


def _probe(client, sid, command, stage):
    failures = []
    for attempt, timeout in enumerate(PROBE_TIMEOUTS):
        if attempt:
            time.sleep(attempt)
        try:
            response = client.windows_execute(sid, command, timeout=timeout)
        except PlatformError as error:
            reason = str(error).split(':', 1)[0]
            if isinstance(error.__cause__, Timeout):
                reason = 'request_timeout'
            elif reason not in RETRYABLE_PLATFORM_ERRORS:
                raise
        else:
            proof, reason = _decode_probe(response)
            if reason is None:
                if valid(proof):
                    return proof
                failures.append('invalid_proof_fields')
                break  # A decoded but invalid identity requires investigation.
        failures.append(reason)
    # Only allowlisted reasons are stored in batch events and exposed by the API.
    raise E2EError(f"CLIENT_IDENTITY_UNVERIFIED: stage={stage} attempts={len(failures)} "
                   f"reasons={','.join(failures)}")


def observe(driver, sid, powershell, stage):
    if stage not in {'before','after'}:raise ValueError('invalid observation stage')
    if driver.product != 'astudio' or not driver.task.get('prompt_adaptation'):
        return None  # Frozen legacy attempts retain their original collection.
    script = r'''$ErrorActionPreference='Stop'
$exe=Join-Path $env:LOCALAPPDATA 'Programs\AStudio\AStudio.exe'
$file=Get-Item -LiteralPath $exe
$processes=@(Get-Process -Name AStudio -ErrorAction SilentlyContinue|ForEach-Object {
 if($_.Path){@{pid=$_.Id;path=$_.Path}}
})
$proof=@{profile='wildclawbench.observed-windows-client/v1';harness='astronstudio';
 executable_path=$file.FullName;product_version=$file.VersionInfo.ProductVersion;
 executable_sha256=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLower();
 observed_at=[DateTime]::UtcNow.ToString('o');processes=$processes}|ConvertTo-Json -Depth 5 -Compress
[Console]::Out.Write([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($proof)))
'''
    proof = _probe(driver.client, sid, powershell(script), stage)
    metadata = driver.staging/'metadata'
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


def read_observation(restored):
    before, after = [restored/'metadata'/f'client-identity-{stage}.json' for stage in ('before','after')]
    if not before.exists() and not after.exists():
        return None
    if any(p.is_symlink() or not p.is_file() for p in (before,after)):
        raise E2EError('CLIENT_IDENTITY_PROOF_INCOMPLETE')
    a,b=read_json(before),read_json(after)
    if (not valid(a) or not valid(b)
            or any(a.get(k)!=b.get(k) for k in ('harness','executable_path','product_version','executable_sha256'))):
        raise E2EError('CLIENT_IDENTITY_DRIFT')
    return b
