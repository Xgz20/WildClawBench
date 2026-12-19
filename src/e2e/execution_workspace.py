"""Choose a transfer from the frozen public input, before any task dispatch."""
import hashlib
from pathlib import Path
import shlex
import tempfile
import uuid
import zipfile

from .agentcube import PlatformError
from .common import atomic_json
from .io_limits import bulk_io
from .windows_preprocess import CHUNK_BYTES


# WorkspaceStager checks the uncompressed source tree before GuestClient
# can split HTTP requests. Directories and separately installed links don't count.
WGUI_MAX_BYTES = 64 * 1024 * 1024
WGUI_MAX_FILES = 10_000


def grouped_manifest(entries):
    files = [row for row in entries if row["kind"] == "file"]
    if len(files) <= WGUI_MAX_FILES and sum(row["size"] for row in files) <= WGUI_MAX_BYTES:
        return None
    return {row["path"]: (row["size"], row["sha256"]) for row in files}


def upload_part(driver, sid, path, part, progress):
    """Only retry replacement of the same part, never an uncertain job."""
    try:
        driver.client.upload(sid, path, part)
    except PlatformError as exc:
        if not exc.uncertain or exc.platform_code in {"20002", "20007"}:
            raise
        driver.checkpoint()
        progress["retries"] += 1
        driver.client.upload(sid, path, part)


# The controller already has Python. Only verified bytes may reach /workspace/input.
# Part names are positional so a missing part cannot shift subsequent data.
_RESTORE = """
import hashlib, pathlib, sys, tempfile, zipfile
root, count, expected, destination = sys.argv[1:]
digest = hashlib.sha256()
with tempfile.TemporaryFile(dir=root) as stream:
    for index in range(int(count)):
        part = pathlib.Path(root) / ('part-%06d' % index)
        with part.open('rb') as source:
            for block in iter(lambda: source.read(1024 * 1024), b''):
                digest.update(block)
                stream.write(block)
        part.unlink()
    if digest.hexdigest() != expected:
        raise ValueError('EXECUTION_WORKSPACE_ARCHIVE_DRIFT')
    stream.seek(0)
    with zipfile.ZipFile(stream) as archive:
        archive.extractall(destination)
"""


def _send_parts(driver, sid, stream, size):
    remote = "/tmp/wcb-input-" + uuid.uuid4().hex
    receipt = driver.staging / "metadata/workspace-transfer.json"
    progress = {"archive_bytes": size, "part_bytes": CHUNK_BYTES, "parts": 0, "retries": 0}
    digest = hashlib.sha256()
    driver.client.checked(sid, "mkdir -m 700 " + remote, timeout=30)
    try:
        progress["status"] = "uploading"
        atomic_json(receipt, progress)
        while True:
            driver.checkpoint()
            with bulk_io("input-read", group="prepare", checkpoint=driver.checkpoint):
                part = stream.read(CHUNK_BYTES)
            if not part:
                break
            digest.update(part)
            path = f"{remote}/part-{progress['parts']:06d}"
            upload_part(driver, sid, path, part, progress)
            progress["parts"] += 1
        progress.update(status="restoring", archive_sha256=digest.hexdigest())
        atomic_json(receipt, progress)
        driver.checkpoint()
        command = shlex.join(["python3", "-c", _RESTORE, remote, str(progress["parts"]),
                              digest.hexdigest(), "/workspace/input"])
        driver.client.checked(sid, command, timeout=300)
        progress["status"] = "verified"
    finally:
        if progress.get("status") != "verified":
            progress["status"] = "failed"
        try:
            driver.client.checked(sid, "rm -rf -- " + remote, timeout=30)
        except PlatformError:
            progress["cleanup_unconfirmed"] = True
        atomic_json(receipt, progress)


def upload_input(driver, sid: str, source: Path):
    """Keep small workspaces on the original path, bound all PicoD uploads."""
    with tempfile.SpooledTemporaryFile(max_size=CHUNK_BYTES) as stream:
        with bulk_io("input-zip", group="prepare", checkpoint=driver.checkpoint):
            with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as archive:
                for path in sorted(source.rglob("*")):
                    if not path.is_symlink():
                        archive.write(path, path.relative_to(source).as_posix())
            size = stream.tell()
            stream.seek(0)
        if size > CHUNK_BYTES:
            _send_parts(driver, sid, stream, size)
        else:
            driver.client.upload(sid, "/tmp/wcb-input.zip", stream.read())
            unpack = ("import pathlib,zipfile;pathlib.Path('/workspace/input').mkdir(parents=True,exist_ok=True);"
                      "zipfile.ZipFile('/tmp/wcb-input.zip').extractall('/workspace/input')")
            driver.client.checked(sid, "python3 -c " + shlex.quote(unpack), 120)
