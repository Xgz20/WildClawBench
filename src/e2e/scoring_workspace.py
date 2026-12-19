"""Deliver scoring workspaces, execution inputs and runtimes in bounded parts."""
import hashlib
import json
from pathlib import Path, PureWindowsPath
import shlex
import shutil
import tempfile
import zipfile

from .agentcube import PlatformError, WindowsCommandError
from .io_limits import bulk_io, scheduler
from .common import E2EError, atomic_json, file_sha256, identifier, redact, utc_now
from .execution_workspace import upload_part
from .scoring_workspace_guest import file_receipt
from .windows_preprocess import CHUNK_BYTES, CHUNKS_PER_UPLOAD, PYTHON


# This runs in the newly reserved AStudio scoring guest before the scoring
# worker starts. Fresh long-path-aware processes see the guest policy.
_ENABLE_LONG_PATHS = r"""
$key='HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem'
if ((Get-ItemProperty -LiteralPath $key -ErrorAction Stop).LongPathsEnabled -ne 1) {
    New-ItemProperty -LiteralPath $key -Name LongPathsEnabled -Value 1 -PropertyType DWORD -Force | Out-Null
}
if ((Get-ItemProperty -LiteralPath $key -ErrorAction Stop).LongPathsEnabled -ne 1) {
    throw 'SCORING_WORKSPACE_LONG_PATH_POLICY_NOT_ENABLED'
}
"""


def _copy_frozen(data, target, expected):
    digest = hashlib.sha256()
    for chunk in iter(lambda: data.read(1024 * 1024), b""):
        digest.update(chunk)
        target.write(chunk)
    if (data.tell(), digest.hexdigest()) != expected:
        raise E2EError("FROZEN_TASK_INPUT_DRIFT")


def _pack(source, archive_path, public_files=None):
    count = 0
    file_count = 0
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(source.rglob("*")):
            if path.is_symlink():
                # The existing workspace link transport installs these after delivery.
                continue
            relative = path.relative_to(source).as_posix()
            entry = zipfile.ZipInfo(relative + ("/" if path.is_dir() else ""))
            if path.is_dir():
                archive.writestr(entry, b"")
            else:
                if public_files is not None and relative not in public_files:
                    raise E2EError("FROZEN_TASK_INPUT_DRIFT")
                entry.compress_type = zipfile.ZIP_DEFLATED
                entry.file_size = path.stat().st_size
                with path.open("rb") as data, archive.open(entry, "w") as target:
                    if public_files is None:
                        shutil.copyfileobj(data, target)
                    else:
                        _copy_frozen(data, target, public_files[relative])
                        file_count += 1
            count += 1
    if public_files is not None and file_count != len(public_files):
        raise E2EError("FROZEN_TASK_INPUT_DRIFT")
    return count


def read_part(driver, stream, size):
    # Release the disk reservation before the network upload and guest job.
    with bulk_io("score-workspace-read", group="prepare", checkpoint=driver.checkpoint):
        return stream.read(size)


def upload(driver, sid, source, guest_workspace, wgui, encode, *, purpose="scoring-workspace", public_files=None):
    execution = purpose == "workspace"
    if (purpose not in {"scoring-workspace", "wf50-public", "workspace"}
            or execution != (public_files is not None)):
        raise E2EError("WORKSPACE_TRANSFER_PURPOSE_INVALID")
    scoring = purpose == "scoring-workspace"
    error_prefix = "EXECUTION_WORKSPACE" if execution else "SCORING_WORKSPACE"
    attempt = identifier(driver.store.get(driver.key)["attempt_id"], "attempt_id")
    with tempfile.TemporaryDirectory(prefix="wcb-scoring-transfer-") as temporary:
        archive = Path(temporary) / "workspace.zip"
        with bulk_io("score-workspace-zip", group="prepare", checkpoint=driver.checkpoint):
            entries = _pack(source, archive, public_files)
            sha256 = file_sha256(archive)
            scheduler().record_size("package_bytes", archive)
        transfer = attempt + "-" + sha256[:16]
        remote = ("/tmp/wcb-execution-workspace-" if execution else "/tmp/wcb-score-workspace-") + transfer
        guest = PureWindowsPath(r"C:\ProgramData\WGUI") / ("execution-transfer" if execution else "scoring-transfer") / transfer
        metadata = driver.staging / "metadata" / (purpose + "-transfer.json")
        progress = {"archive_sha256": sha256, "archive_bytes": archive.stat().st_size,
                    "entries": entries, "parts": 0, "status": "transferring"}
        proof = file_receipt(public_files) if execution else {}
        if execution:
            progress.update(proof, transport="wgui-archive", part_bytes=CHUNK_BYTES, groups=0, retries=0)
        atomic_json(metadata, progress)

        def prepare(directory):
            driver.checkpoint()
            driver.client.checked(sid, "mkdir -p " + shlex.quote(directory), timeout=30)

        def deliver(label):
            source = remote + "/" + label
            destination = guest / label
            command = (wgui + " workspace upload --source " + shlex.quote(source)
                       + " --guest " + shlex.quote(str(destination)))
            # Only retry a confirmed failure before dispatch.
            for number in range(2):
                receipt = driver._job(f"{purpose}-{sha256[:12]}-{label}-{number}", command, timeout=180)
                if receipt["exit_code"] == 0:
                    progress.pop("failed_group", None)
                    progress.pop("exit_code", None)
                    return
                progress.update(failed_group=label, exit_code=receipt["exit_code"])
                if execution and number == 0:
                    progress["retries"] += 1
                atomic_json(metadata, progress)
            raise E2EError(error_prefix + "_PART_UPLOAD_FAILED")

        label = "control"
        try:
            prepare(remote + "/control")
            worker = Path(__file__).with_name("scoring_workspace_guest.py")
            driver.client.upload(sid, remote + "/control/restore.py", worker.read_bytes())
            deliver(label)
            with archive.open("rb") as stream:
                part = read_part(driver, stream, CHUNK_BYTES)
                while part:
                    label = f"group-{progress['parts'] // CHUNKS_PER_UPLOAD:05d}"
                    prepare(remote + "/" + label)
                    for _ in range(CHUNKS_PER_UPLOAD):
                        driver.checkpoint()
                        path = f"{remote}/{label}/part-{progress['parts']:05d}"
                        if execution:
                            upload_part(driver, sid, path, part, progress)
                        else:
                            driver.client.upload(sid, path, part, timeout=120)
                        progress["parts"] += 1
                        part = read_part(driver, stream, CHUNK_BYTES)
                        if not part:
                            break
                    deliver(label)
                    if execution:
                        progress["groups"] += 1
                    atomic_json(metadata, progress)
        except (E2EError, OSError):
            atomic_json(metadata, {**progress, "status": "transfer_failed", "failed_group": label})
            raise
        arguments = (str(guest / "control/restore.py"), str(guest), guest_workspace, sha256, str(progress["parts"]))
        if execution:
            arguments += ("--verify-files",)
        quoted = " ".join("'" + argument.replace("'", "''") + "'" for argument in arguments)
        atomic_json(metadata, {**progress, "status": "restoring"})
        try:
            result = driver.client.windows_execute(sid, encode(
                "$ErrorActionPreference='Stop';" + (_ENABLE_LONG_PATHS if scoring else "") + "$p=" + PYTHON
                + ";if(!(Test-Path -LiteralPath $p)){throw '" + error_prefix + "_PYTHON_UNAVAILABLE'};"
                + " & $p -I -X utf8 " + quoted + ";exit $LASTEXITCODE"
            ), timeout=600)
            expected = {key: progress[key] for key in ("archive_sha256", "parts", "entries")}
            expected.update(proof)
            try:
                receipt = json.loads(result["output"].strip().lstrip("\ufeff"))
            except (AttributeError, KeyError, ValueError) as error:
                raise E2EError(error_prefix + "_RESTORE_RECEIPT_INVALID") from error
            if receipt != expected:
                raise E2EError(error_prefix + "_TRANSFER_RECEIPT_MISMATCH")
        except (E2EError, OSError) as error:
            if isinstance(error, WindowsCommandError):
                details = error.diagnostics
            else:
                details = {"message": str(redact(str(error), driver.client.config.auth_token))[:1500]}
                if isinstance(error, PlatformError) and error.platform_code:
                    details["platform_code"] = error.platform_code
            atomic_json(metadata, {**progress, "status": "restore_failed", "restore_failure": {
                "code": str(error).split(":", 1)[0] if isinstance(error, E2EError) else type(error).__name__,
                "occurred_at": utc_now(),
                **details,
            }})
            raise
        atomic_json(metadata, {**progress, "status": "verified", **({"long_paths_enabled": True} if scoring else {})})
