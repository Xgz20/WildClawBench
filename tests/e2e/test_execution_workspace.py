"""The input upload boundary is PicoD, before the Windows workspace job."""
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

from src.e2e import execution_workspace as upload
from src.e2e.agentcube import PlatformError
from src.e2e.backend import AStudioSandboxDriver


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
