"""Capture a short-lived AStudio-owned app-server even during transport stalls."""
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path, PureWindowsPath
import secrets
import tempfile

from .agentcube import PlatformError
from .common import E2EError, digest, identifier, inside

PROBE = Path(__file__).with_name("acode_process.ps1")
GUEST_ROOT = PureWindowsPath(r"C:\ProgramData\WGUI\environment-preprocessing")


def location(row):
    steps = (row.get("preprocess_receipt") or {}).get("steps", ())
    step = next((s for s in reversed(steps) if s["kind"] == "acode" and s["status"] == "passed"), {})
    job = (row.get("jobs") or {}).get("task-run") or {}
    index = step.get("index")
    if not job.get("job_id") or not row.get("dispatch_armed_at") or type(index) is not int or index < 0:
        return None
    attempt = identifier(row["attempt_id"], "attempt_id")
    claim = digest([attempt, row["session_id"], row["dispatch_armed_at"], job["job_id"]])
    return GUEST_ROOT / attempt / str(index), claim


def _key_path(driver, claim):
    # The batch-level control directory is outside the public artifact roots.
    return inside(driver.batch, "control/acode-observer-keys/" + claim + ".key")


def arm(driver, row, encode, timeout):
    target = location(row)
    if not target:
        return
    directory, claim = target
    key_path = _key_path(driver, claim)
    key_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = secrets.token_bytes(32)
    # Private controller material, outside the sealed candidate result.
    fd, name = tempfile.mkstemp(dir=key_path.parent)
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as output:
            output.write(key)
            output.flush()
            os.fsync(output.fileno())
        os.link(tmp, key_path)
    finally:
        tmp.unlink(missing_ok=True)
    # No signing key is written to the guest filesystem. The process observes
    # only the bounded startup window and keeps its receipt outside the workspace.
    monitor = r"""
$ErrorActionPreference='Stop'
$source=[IO.File]::ReadAllBytes((Join-Path $env:WCB_WATCH_DIR 'acode_process.ps1'))
$checksum=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($source)).Replace('-','').ToLower()
if ($checksum -ne $env:WCB_WATCH_SCRIPT_SHA) { exit 2 }
. ([ScriptBlock]::Create([Text.Encoding]::UTF8.GetString($source)))
$key=[Convert]::FromBase64String($env:WCB_WATCH_KEY)
Remove-Item Env:\WCB_WATCH_KEY
$since=[datetime]::new([long]$env:WCB_WATCH_TICKS,[DateTimeKind]::Utc)
$end=$since.AddSeconds([int]$env:WCB_WATCH_SECONDS)
$claim=$env:WCB_WATCH_CLAIM
$file=Join-Path $env:WCB_WATCH_DIR ("witness-"+$claim+".json")
while ([datetime]::UtcNow -lt $end) {
    try {
        $p=Get-OwnedAcodeProof $since
        if ($p) {
            $at=[datetime]::UtcNow.ToString('o')
            $text="$claim|$($p.pid)|$($p.sha256)|$at"
            $mac=[Security.Cryptography.HMACSHA256]::new($key)
            $sig=[Convert]::ToBase64String($mac.ComputeHash([Text.Encoding]::UTF8.GetBytes($text)))
            $mac.Dispose()
            $p.claim=$claim; $p.at=$at; $p.signature=$sig
            [IO.File]::WriteAllText("$file.tmp",($p | ConvertTo-Json -Compress))
            [IO.File]::Move("$file.tmp",$file)
            break
        }
    } catch { }
    Start-Sleep -Seconds 2
}
"""
    encoded = base64.b64encode(monitor.encode("utf-16le")).decode()
    seconds = max(1, min(600, int(timeout or 600)))
    launch = (f"$env:WCB_WATCH_DIR='{directory}';$env:WCB_WATCH_CLAIM='{claim}';"
              f"$env:WCB_WATCH_SCRIPT_SHA='{hashlib.sha256(PROBE.read_bytes()).hexdigest()}';"
              "$probe=Join-Path $env:WCB_WATCH_DIR 'acode_process.ps1';"
              "if(!(Test-Path -LiteralPath $probe -PathType Leaf) -or "
              "((Get-FileHash -LiteralPath $probe -Algorithm SHA256).Hash -ine $env:WCB_WATCH_SCRIPT_SHA)){return};"
              f"$env:WCB_WATCH_KEY='{base64.b64encode(key).decode()}';$env:WCB_WATCH_SECONDS='{seconds}';"
              "$env:WCB_WATCH_TICKS=[datetime]::UtcNow.Ticks.ToString();"
              f"$p=Start-Process powershell.exe -WindowStyle Hidden -PassThru -ArgumentList '-NoProfile -NonInteractive -EncodedCommand {encoded}';"
              "[Console]::Write($p.Id)")
    try:
        ack = driver.client.windows_execute(row["session_id"], encode(launch), timeout=20)
        return str(ack.get("output", "")).strip().isdigit()
    except PlatformError:
        # It may already have started. The existing host probe remains usable.
        return False


def read(driver, row, client, encode):
    target = location(row)
    if not target:
        return None
    directory, claim = target
    key_path = _key_path(driver, claim)
    if not key_path.is_file():
        return None
    path = directory / ("witness-" + claim + ".json")
    # The Windows /file gateway may return a JSON status document for a
    # missing file. Read the exact path and distinguish absence from tampering.
    script = (f"$ErrorActionPreference='Stop';$path='{path}';"
              "if(!(Test-Path -LiteralPath $path -PathType Leaf)){[Console]::Write('pending');return};"
              "$f=[IO.File]::OpenRead($path);try{if($f.Length -gt 2048){[Console]::Write('oversize');return};"
              "$data=[IO.BinaryReader]::new($f).ReadBytes(2049);"
              "[Console]::Write('receipt:'+ [Convert]::ToBase64String($data))}finally{$f.Dispose()}")
    try:
        output = client.windows_execute(row["session_id"], encode(script), timeout=20)["output"].strip()
    except PlatformError:
        return None
    if output == "pending":
        return None
    if not output.startswith("receipt:") or len(output) > 2750:
        raise E2EError("ASTUDIO_LIVE_ACODE_RECEIPT_INVALID")
    try:
        raw = base64.b64decode(output[8:], validate=True)
        proof = json.loads(raw.decode("utf-8-sig"))
        data = f"{claim}|{proof['pid']}|{proof['sha256']}|{proof['at']}".encode()
        signature = hmac.digest(key_path.read_bytes(), data, hashlib.sha256)
        if proof["claim"] == claim and hmac.compare_digest(base64.b64encode(signature).decode(), proof["signature"]):
            return {"pid": proof["pid"], "sha256": proof["sha256"], "guest_observed_at": proof["at"]}
    except (KeyError, ValueError, TypeError, UnicodeError):
        pass
    raise E2EError("ASTUDIO_LIVE_ACODE_IDENTITY_MISMATCH")
