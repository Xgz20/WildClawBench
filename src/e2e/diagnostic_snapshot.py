"""Best-effort read-only evidence when AStudio shutdown is unverified.

Never call task collect or change workspace links on a possibly live desktop.
These files are isolated from both execution handoff and backup recovery.
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import PureWindowsPath
import re
import time
import uuid

from .common import E2EError, atomic_json, inside, read_json, utc_now

# Bound the load on an already unhealthy VM. Only enumerate results and
# rollouts, never the profile, login materials or the whole input directory.
_MAX_FILES = 64
_MAX_BYTES = 64 * 1024 * 1024


def inventory_script(native_root, results_root):
    # Do not traverse links. Enumeration and hashing must not wait on writers.
    script = r"""
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$rows=@();$clock=[Diagnostics.Stopwatch]::StartNew()
foreach($root in @('__NATIVE__','__RESULTS__')){
 if(!$root){continue}
 try {
  $item=Get-Item -Force -LiteralPath $root
  for($d=$item;$d;$d=$d.Parent){
   if($d.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'linked root'}
  }
  $queue=[Collections.Queue]::new()
  $queue.Enqueue($item)
  while($queue.Count -and $rows.Count -lt 256 -and $clock.Elapsed.TotalSeconds -lt 10){
   foreach($f in $queue.Dequeue().EnumerateFileSystemInfos()){
    if($rows.Count -ge 256 -or $clock.Elapsed.TotalSeconds -ge 10){break}
    if($f.Attributes -band [IO.FileAttributes]::ReparsePoint){continue}
    if($f -is [IO.DirectoryInfo]){
     if($queue.Count -lt 256){$queue.Enqueue($f)}
     continue
    }
    if($root -eq '__NATIVE__' -and $f.Name -notlike 'rollout-*.jsonl'){continue}
    if($f.Length -le 0 -or $f.Length -gt 32MB){continue}
    try {
     $sha=(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
     $rows+=@{path=$f.FullName;size=$f.Length;sha256=$sha}
    } catch {continue}
   }
  }
 } catch {continue}
}
$json=ConvertTo-Json -InputObject $rows -Compress
[Console]::Out.Write([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($json)))
"""
    return script.replace("__NATIVE__", str(native_root).replace("'", "''")).replace(
        "__RESULTS__", str(results_root).replace("'", "''"))


def _relative_file(path, native, results, baseline, sha):
    if not path.is_absolute() or ".." in path.parts or ":" in str(path)[2:]:
        return None
    if path.is_relative_to(native) and path.match("rollout-*.jsonl"):
        if path not in baseline or baseline[path].get("Sha256") != sha:
            return "native/" + path.relative_to(native).as_posix()
    elif results and path.is_relative_to(results) and path != results:
        return "results/" + path.relative_to(results).as_posix()
    return None


def public_folder(execution, row):
    """Only display the current attempt's diagnostic files, never as a handoff."""
    if row.get("phase") != "NEEDS_ATTENTION" or not row.get("session_id") or not row.get("attempt_id"):
        return None
    ref = (row.get("preservation") or {}).get("diagnostic_snapshot") or {}
    path = ref.get("path")
    if (not isinstance(path, str) or not re.fullmatch(r"failure-unverified/[a-f0-9]{32}", path)
            or ref.get("scoring_allowed") is not False):
        return None
    try:
        folder = inside(execution, "staging/" + path)
        receipt = read_json(inside(folder, "snapshot.json"))
    except (OSError, ValueError):
        return None
    if (receipt.get("attempt_id") == row["attempt_id"] and receipt.get("session_id") == row["session_id"]
            and receipt.get("scope") == "partial_unverified_terminal" and receipt.get("scoring_allowed") is False
            and isinstance(receipt.get("files"), list) and len(receipt["files"]) == ref.get("file_count")):
        return folder
    return None


def capture(driver, row, sid, workspace, powershell, *, include_workspace):
    if (row.get("session_id") != sid or not row.get("attempt_id")
            or not isinstance(row.get("native_before"), dict) or not row.get("dispatch_armed_at")):
        raise E2EError("DIAGNOSTIC_SNAPSHOT_UNBOUND")
    native = PureWindowsPath(driver.native_root)
    results = PureWindowsPath(workspace) / "results" if include_workspace else None
    baseline = {PureWindowsPath(k): v for k, v in row["native_before"].items()}
    deadline = time.monotonic() + 45
    command = powershell(inventory_script(native, results or ""))
    response = driver.client.windows_execute(sid, command, timeout=15)
    files = json.loads(base64.b64decode(response["output"].strip(), validate=True))
    if not isinstance(files, list) or len(files) > 256:
        raise E2EError("DIAGNOSTIC_INVENTORY_INVALID")
    folder = driver.staging / "failure-unverified" / uuid.uuid4().hex
    copied = []
    remaining = _MAX_BYTES
    requested = 0
    for entry in files:
        if requested >= _MAX_FILES or remaining <= 0 or time.monotonic() >= deadline:
            break
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            continue
        path = PureWindowsPath(entry["path"])
        name = _relative_file(path, native, results, baseline, entry.get("sha256"))
        if name is None:
            continue
        size = entry.get("size")
        if type(size) is not int or not 0 < size <= min(remaining, 32 * 1024 * 1024):
            continue
        remaining -= size
        requested += 1
        try:
            dest = inside(folder, name)
            raw = driver.client.windows_download(sid, str(path), timeout=min(10, max(1, deadline - time.monotonic())))
            if len(raw) != size or hashlib.sha256(raw).hexdigest() != entry.get("sha256"):
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(raw)
        except (OSError, E2EError):
            continue
        copied.append({"path": name, "size": size, "sha256": entry["sha256"]})
    atomic_json(folder / "snapshot.json", {"scope": "partial_unverified_terminal", "scoring_allowed": False,
                "attempt_id": row["attempt_id"], "session_id": sid, "captured_at": utc_now(), "files": copied})
    return {"path": folder.relative_to(driver.staging).as_posix(), "file_count": len(copied),
            "scoring_allowed": False}
