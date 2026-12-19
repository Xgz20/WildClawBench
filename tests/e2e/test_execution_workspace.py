"""Public input must fit both PicoD and WGUI before task dispatch."""
import base64
import gzip
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from unittest.mock import Mock
import zipfile

import pytest

from src.e2e import execution_workspace as upload, scoring_workspace
from src.e2e.agentcube import PlatformError
from src.e2e.artifacts import inventory
from src.e2e.backend import AStudioSandboxDriver, GUEST_WORKSPACE
from src.e2e.common import E2EError
from src.e2e.scoring_workspace_guest import restore


class LocalController:
    def __init__(self, root, fault):
        self.root, self.fault = root, fault
        self.sizes = []
        self.commands = []

    def checked(self, sid, command, timeout):
        self.commands.append(command)
        args = shlex.split(command)
        if args[0] == "mkdir":
            self.parts = self.root / Path(args[-1]).name
            self.parts.mkdir()
        elif args[0] == "rm":
            assert Path(args[-1]).name == self.parts.name
            shutil.rmtree(self.parts)
        else:
            assert args[:2] == ["python3", "-c"] and args[-1] == "/workspace/input"
            assert Path(args[3]).name == self.parts.name
            args[0], args[3], args[-1] = sys.executable, str(self.parts), str(self.root / "input")
            subprocess.run(args, check=True, capture_output=True)

    def upload(self, sid, path, data):
        self.sizes.append(len(data))
        assert len(data) <= upload.CHUNK_BYTES
        if path == "/tmp/wcb-input.zip":
            (self.root / "small.zip").write_bytes(data)
            return
        assert Path(path).parent.name == self.parts.name
        piece = self.parts / Path(path).name
        if self.fault == "missing":
            return
        piece.write_bytes(data if self.fault != "corrupt" else b"broken")
        if self.fault == "timeout":
            self.fault = None
            raise PlatformError("AGENTCUBE_REQUEST_TIMEOUT", uncertain=True)
        if self.fault == "rejected":
            raise PlatformError("UPLOAD_REJECTED")


def controller(tmp_path, fault=None):
    driver = object.__new__(AStudioSandboxDriver)
    driver.task = {}
    driver.client = LocalController(tmp_path, fault)
    driver.staging = tmp_path / "staging"
    driver.checkpoint = Mock()
    driver._checked_job = Mock()
    return driver


@pytest.mark.parametrize("fault", [None, "timeout", "corrupt", "missing", "rejected"])
def test_parts_verified_before_windows_transfer(tmp_path, monkeypatch, fault):
    monkeypatch.setattr(upload, "CHUNK_BYTES", 1024)
    src = tmp_path / "workspace"
    src.mkdir()
    content = os.urandom(3700)
    (src / "素材.dat").write_bytes(content)
    (src / "empty").mkdir()
    (src / "alias").symlink_to("素材.dat")
    (tmp_path / "gt").mkdir()
    (tmp_path / "gt/answer").write_text("private")
    driver = controller(tmp_path, fault)
    if fault in {"corrupt", "missing", "rejected"}:
        with pytest.raises(PlatformError if fault == "rejected" else subprocess.CalledProcessError):
            driver._upload_workspace("s", tmp_path)
        driver._checked_job.assert_not_called()
        assert not (tmp_path / "input").exists()
        if fault == "rejected":
            assert len(driver.client.sizes) == 1
    else:
        driver._upload_workspace("s", tmp_path)
        driver._checked_job.assert_called_once()
        assert driver._checked_job.call_args.args[0] == "workspace-upload"
        assert (tmp_path / "input/素材.dat").read_bytes() == content
        assert (tmp_path / "input/empty").is_dir()
        assert sorted(p.name for p in (tmp_path / "input").iterdir()) == ["empty", "素材.dat"]
        assert len(driver.client.sizes) == 4 + (fault == "timeout")
    assert not driver.client.parts.exists()
    receipt = json.loads((driver.staging / "metadata/workspace-transfer.json").read_text())
    assert receipt["retries"] == int(fault == "timeout")
    assert receipt["status"] == ("verified" if fault in {None, "timeout"} else "failed")


def test_small_archives_keep_the_original_single_upload(tmp_path):
    driver = controller(tmp_path)
    driver.client.checked = Mock()
    (tmp_path / "workspace").mkdir()
    (tmp_path / "workspace/input.txt").write_text("abc")
    driver._upload_workspace("s", tmp_path)
    assert len(driver.client.sizes) == 1
    with zipfile.ZipFile(tmp_path / "small.zip") as z:
        assert z.read("input.txt") == b"abc"
    driver._checked_job.assert_called_once()


def test_wgui_limit_counts_uncompressed_files_only():
    row = {"kind": "file", "path": "data", "size": 64 * 1024 * 1024, "sha256": "a" * 64}
    assert upload.grouped_manifest([row, {"kind": "directory"}, {"kind": "symlink"}]) is None
    assert upload.grouped_manifest([dict(row, size=row["size"] + 1)]) is not None
    files = [dict(row, path=str(i), size=0) for i in range(10_001)]
    assert upload.grouped_manifest(files[:-1]) is None
    assert len(upload.grouped_manifest(files)) == len(files)


@pytest.mark.parametrize("fault", [None, "timeout", "corrupt", "missing", "receipt", "drift", "rejected"])
def test_large_execution_input_reaches_verified_guest_before_dispatch(tmp_path, monkeypatch, fault):
    monkeypatch.setattr(upload, "WGUI_MAX_BYTES", 2048)
    monkeypatch.setattr(scoring_workspace, "CHUNK_BYTES", 256)
    source = tmp_path / "workspace"
    source.mkdir()
    (source / "nested").mkdir()
    (source / "empty").mkdir()
    (source / "nested/输入.bin").write_bytes(os.urandom(1400))
    (source / "highly-compressible").write_bytes(bytes(8000))
    (source / "link").symlink_to("highly-compressible")
    (tmp_path / "gt").mkdir()
    (tmp_path / "gt/private").write_text("never upload")
    driver = controller(tmp_path)
    driver.task["public_inventory"] = inventory(source, allow_symlinks=True)
    driver.key, driver.store, driver.client = "task", Mock(), Mock()
    driver.store.get.return_value = {"attempt_id": "exec-large"}
    driver.client.config.auth_token = ""
    if fault == "drift":
        (source / "highly-compressible").write_bytes(b"changed")
    guest, dest = tmp_path / "guest", tmp_path / "delivered"
    payloads = {}
    retried = []

    def put(sid, path, data):
        assert sid == "s"
        if "/group-" in path:
            assert len(data) <= 256
        payloads[path] = data
        if fault == "timeout" and not retried and path.endswith("/part-00001"):
            retried.append(path)
            raise PlatformError("AGENTCUBE_REQUEST_TIMEOUT", uncertain=True)

    def deliver(name, command, timeout):
        args = shlex.split(command)
        folder = args[args.index("--source") + 1]
        label = Path(folder).name
        assert "execution-transfer" in args[-1] and "exec-large" in args[-1]
        assert name.startswith("workspace-")
        if fault == "rejected" and label.startswith("group-"):
            return {"exit_code": 11}
        entries = {Path(k).name: v for k, v in payloads.items() if str(Path(k).parent) == folder}
        if label.startswith("group-"):
            assert 1 <= len(entries) <= 4 and sum(map(len, entries.values())) <= 1024
        (guest / label).mkdir(parents=True)
        for file, data in entries.items():
            if file == "part-00000":
                if fault == "missing":
                    continue
                if fault == "corrupt":
                    data = b"tampered"
            (guest / label / file).write_bytes(data)
        return {"exit_code": 0}

    receipt = driver.staging / "metadata/workspace-transfer.json"

    def run(sid, command, timeout):
        bootstrap = base64.b64decode(command.split()[-1]).decode("utf-16-le")
        script = gzip.decompress(base64.b64decode(bootstrap.split("'")[1])).decode()
        assert GUEST_WORKSPACE in script and "--verify-files" in script
        assert "LongPathsEnabled" not in script
        progress = json.loads(receipt.read_bytes())
        result = restore(guest, dest, progress["archive_sha256"], progress["parts"], verify_files=True)
        if fault == "receipt":
            result["files_sha256"] = "0" * 64
        return {"output": json.dumps(result)}

    driver.client.upload.side_effect = put
    driver._job = Mock(side_effect=deliver)
    driver.client.windows_execute.side_effect = run
    errors = {"corrupt": "ARCHIVE_DRIFT", "receipt": "RECEIPT_MISMATCH",
              "rejected": "PART_UPLOAD_FAILED", "drift": "FROZEN_TASK_INPUT_DRIFT"}
    if fault == "missing":
        with pytest.raises(FileNotFoundError):
            driver._upload_workspace("s", tmp_path)
    elif fault in errors:
        with pytest.raises(ValueError if fault == "corrupt" else E2EError, match=errors[fault]):
            driver._upload_workspace("s", tmp_path)
    else:
        driver._upload_workspace("s", tmp_path)
        assert (dest / "nested/输入.bin").read_bytes() == (source / "nested/输入.bin").read_bytes()
        assert (dest / "highly-compressible").stat().st_size == 8000
        assert (dest / "empty").is_dir() and not (dest / "link").exists() and not (dest / "gt").exists()
        info = json.loads(receipt.read_bytes())
        assert info["status"] == "verified" and info["groups"] >= 2
        assert info["archive_bytes"] < 2048 < info["input_bytes"] == 9400
        assert info["retries"] == int(fault == "timeout")
    driver._checked_job.assert_not_called()
    if fault == "drift":
        driver.client.upload.assert_not_called()
    if fault in {"missing", "corrupt", "drift", "rejected"}:
        assert not dest.exists()
    if fault == "receipt":
        assert json.loads(receipt.read_bytes())["status"] == "restore_failed"
    if fault == "rejected":
        info = json.loads(receipt.read_bytes())
        assert info["status"] == "transfer_failed" and info["failed_group"] == "group-00000"
        assert info["retries"] == 1
        driver.client.windows_execute.assert_not_called()
