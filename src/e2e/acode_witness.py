"""Capture a short-lived AStudio-owned app-server even during transport stalls."""
import base64
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path, PureWindowsPath
import secrets
import tempfile
import time

from requests.exceptions import Timeout

from .agentcube import PlatformError
from .common import E2EError, atomic_json, digest, identifier, inside, utc_now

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


def observe(driver, row, source, status, counts=None):
    # This unsigned summary explains gaps. It is never accepted as process proof.
    diag = getattr(driver, "_acode_diagnostics", None)
    if not isinstance(diag, dict):
        diag = {"schema": "wildclawbench.acode-observation/v1",
                "attempt_id": row.get("attempt_id"), "session_id": row.get("session_id")}
        path = driver.staging / "metadata/acode-observation.json"
        if path.is_file():
            try:
                prior = json.loads(path.read_bytes())
                if isinstance(prior, dict) and all(prior.get(k) == v for k, v in diag.items()):
                    for name in ("launch", "live_probe", "receipt"):
                        fields = prior.get(name)
                        if isinstance(fields, dict) and all(type(fields.get(k)) is int for k in ("observations", "timeouts", "errors")):
                            diag[name] = fields
            except (ValueError, OSError):
                pass
        driver._acode_diagnostics = diag
    entry = diag.setdefault(source, {"observations": 0, "timeouts": 0, "errors": 0})
    entry.update(status=status, observed_at=utc_now(), observations=entry["observations"] + 1)
    if source == "receipt" and status in {"missing", "verified"}:
        entry.update(file_present=status == "verified", file_checked_at=entry["observed_at"])
    if status == "timeout":
        entry["timeouts"] += 1
    if status in {"read_error", "invalid", "probe_error"}:
        entry["errors"] += 1
    if isinstance(counts, dict):
        for field in ("samples", "probe_errors", "candidates", "app_servers", "owned"):
            value = counts.get(field)
            if type(value) is int and 0 <= value <= 1000000:
                entry[field] = value
        for value in (counts.get("owned"), counts.get("max_owned")):
            if type(value) is int and 0 <= value <= 1000000:
                entry["max_owned"] = max(entry.get("max_owned", 0), value)
                entry["counts_observed_at"] = entry["observed_at"]
        if counts.get("state") in ("searching", "probe_error", "receipt_written"):
            entry["guest_state"] = counts["state"]
    now = time.monotonic()
    if source == "launch" or now - getattr(driver, "_acode_last_flush", 0) >= 15:
        flush_diagnostics(driver)
        driver._acode_last_flush = now


def flush_diagnostics(driver):
    diag = getattr(driver, "_acode_diagnostics", None)
    if isinstance(diag, dict):
        try:
            atomic_json(driver.staging / "metadata/acode-observation.json", diag)
        except OSError as error:
            logging.getLogger(__name__).warning("Could not write ACode observation diagnostics: %s", type(error).__name__)


def transport_status(error):
    return "timeout" if isinstance(error.__cause__, (Timeout, TimeoutError)) else "read_error"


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
    # only the bounded task-run window and keeps its receipt outside the workspace.
    monitor = r"""
$ErrorActionPreference='Stop'
$source=[IO.File]::ReadAllBytes((Join-Path $env:WCB_WATCH_DIR 'acode_process.ps1'))
$checksum=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($source)).Replace('-','').ToLower()
if ($checksum -ne $env:WCB_WATCH_SCRIPT_SHA) { exit 2 }
. ([ScriptBlock]::Create([Text.Encoding]::UTF8.GetString($source)))
Watch-OwnedAcode
"""
    encoded = base64.b64encode(monitor.encode("utf-16le")).decode()
    seconds = max(1, int(timeout or 600))
    launch = (f"$env:WCB_WATCH_DIR='{directory}';$env:WCB_WATCH_CLAIM='{claim}';"
              f"$env:WCB_WATCH_SCRIPT_SHA='{hashlib.sha256(PROBE.read_bytes()).hexdigest()}';"
              "$probe=Join-Path $env:WCB_WATCH_DIR 'acode_process.ps1';"
              "if(!(Test-Path -LiteralPath $probe -PathType Leaf) -or "
              "((Get-FileHash -LiteralPath $probe -Algorithm SHA256).Hash -ine $env:WCB_WATCH_SCRIPT_SHA)){return};"
              f"$env:WCB_WATCH_KEY='{base64.b64encode(key).decode()}';$env:WCB_WATCH_SECONDS='{seconds}';"
              "$env:WCB_WATCH_TICKS=[datetime]::UtcNow.Ticks.ToString();"
              f"$p=Start-Process powershell.exe -WindowStyle Hidden -PassThru -ArgumentList '-NoProfile -NonInteractive -EncodedCommand {encoded}';"
              f"$status=Join-Path $env:WCB_WATCH_DIR 'observer-{claim}.json';"
              "$wait=[Diagnostics.Stopwatch]::StartNew();"
              "while($wait.Elapsed.TotalSeconds -lt 5 -and !$p.HasExited){"
              "if(Test-Path -LiteralPath $status -PathType Leaf){[Console]::Write('ready');return};"
              "Start-Sleep -Milliseconds 100}")
    try:
        ack = driver.client.windows_execute(row["session_id"], encode(launch), timeout=20)
        started = str(ack.get("output", "")).strip() == "ready"
        observe(driver, row, "launch", "started" if started else "unconfirmed")
        return started
    except PlatformError as exc:
        observe(driver, row, "launch", transport_status(exc))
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
    status_path = directory / ("observer-" + claim + ".json")
    script = (f"$ErrorActionPreference='Stop';$path='{path}';$status='{status_path}';$prefix='receipt:';"
              "if(!(Test-Path -LiteralPath $path -PathType Leaf)){"
              "if(!(Test-Path -LiteralPath $status -PathType Leaf)){[Console]::Write('pending');return};"
              "$path=$status;$prefix='status:'};"
              "$f=[IO.File]::OpenRead($path);try{if($f.Length -gt 2048){[Console]::Write('oversize');return};"
              "$data=[IO.BinaryReader]::new($f).ReadBytes(2049);"
              "[Console]::Write($prefix+ [Convert]::ToBase64String($data))}finally{$f.Dispose()}")
    try:
        output = client.windows_execute(row["session_id"], encode(script), timeout=20)["output"].strip()
    except PlatformError as exc:
        observe(driver, row, "receipt", transport_status(exc))
        return None
    if output == "pending" or output.startswith("status:"):
        counts = None
        if output.startswith("status:") and len(output) <= 2750:
            try:
                counts = json.loads(base64.b64decode(output[7:], validate=True))
            except (ValueError, UnicodeError):
                pass  # A concurrent advisory update may be incomplete.
        observe(driver, row, "receipt", "missing", counts)
        return None
    if not output.startswith("receipt:") or len(output) > 2750:
        observe(driver, row, "receipt", "invalid")
        raise E2EError("ASTUDIO_LIVE_ACODE_RECEIPT_INVALID")
    try:
        raw = base64.b64decode(output[8:], validate=True)
        proof = json.loads(raw.decode("utf-8-sig"))
        data = f"{claim}|{proof['pid']}|{proof['sha256']}|{proof['at']}".encode()
        signature = hmac.digest(key_path.read_bytes(), data, hashlib.sha256)
        if proof["claim"] == claim and hmac.compare_digest(base64.b64encode(signature).decode(), proof["signature"]):
            observe(driver, row, "receipt", "verified", {"owned": 1, "max_owned": 1})
            return {"pid": proof["pid"], "sha256": proof["sha256"], "guest_observed_at": proof["at"]}
    except (KeyError, ValueError, TypeError, UnicodeError):
        pass
    observe(driver, row, "receipt", "invalid")
    raise E2EError("ASTUDIO_LIVE_ACODE_IDENTITY_MISMATCH")
