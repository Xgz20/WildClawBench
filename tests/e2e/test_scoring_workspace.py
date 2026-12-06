import json
from pathlib import Path, PureWindowsPath
from unittest.mock import Mock
import zipfile

import pytest

from src.e2e import scoring_workspace
from src.e2e.agentcube import WindowsCommandError
from src.e2e.common import file_sha256
from src.e2e.scoring_workspace_guest import extended_windows_path, restore


def test_scoring_workspace_part_upload_retry_restores_verified_archive(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    (source / "empty").mkdir()
    (source / "评分资料.zip").write_bytes(bytes(range(256)) * 8)
    (source / "link.zip").symlink_to("评分资料.zip")
    staging = tmp_path / "metadata-root"
    guest = tmp_path / "guest"
    driver = Mock(staging=staging)
    driver.store.get.return_value = {"attempt_id": "desk-1234"}
    monkeypatch.setattr(scoring_workspace, "CHUNK_BYTES", 128)
    uploaded = {}

    def put(_, path, data, **__):
        uploaded[path] = data

    driver.client.upload.side_effect = put
    rejected = set()

    def deliver(name, command, **_):
        target = command.split(" --source ", 1)[1].split(" --guest ", 1)[0]
        group = Path(target).name
        if group == "group-00000" and group not in rejected:
            rejected.add(group)
            return {"exit_code": 11}
        for key, data in list(uploaded.items()):
            if key.startswith(target + "/"):
                local = guest / group / Path(key).name
                local.parent.mkdir(parents=True, exist_ok=True)
                local.write_bytes(data)
        return {"exit_code": 0}

    driver._job.side_effect = deliver

    def guest_execute(*_, **__):
        receipt = json.loads((staging / "metadata/scoring-workspace-transfer.json").read_text())
        outcome = restore(guest, tmp_path / "workspace", receipt["archive_sha256"], receipt["parts"])
        return {"output": json.dumps(outcome)}

    driver.client.windows_execute.side_effect = guest_execute
    scoring_workspace.upload(driver, "sandbox", source, r"C:\Scoring\Project", "wgui", lambda script: script)

    receipt = json.loads((staging / "metadata/scoring-workspace-transfer.json").read_text())
    assert receipt["status"] == "verified" and receipt["parts"] > 1
    assert receipt["long_paths_enabled"] is True
    command = driver.client.windows_execute.call_args.args[1]
    assert command.index("LongPathsEnabled") < command.index(" -I -X utf8 ")
    assert rejected == {"group-00000"}
    assert (tmp_path / "workspace/empty").is_dir()
    assert (tmp_path / "workspace/评分资料.zip").read_bytes() == (source / "评分资料.zip").read_bytes()
    assert not (tmp_path / "workspace/link.zip").exists()


@pytest.mark.parametrize("name", ["../outside.txt", "C:/outside.txt", "folder/NUL"])
def test_scoring_restore_rejects_invalid_windows_members(tmp_path, name):
    group = tmp_path / "group-00000"
    group.mkdir()
    part = group / "part-00000"
    with zipfile.ZipFile(part, "w") as archive:
        archive.writestr(name, "material")
    with pytest.raises(ValueError, match="SCORING_WORKSPACE_INVALID_PATH"):
        restore(tmp_path, tmp_path / "workspace", file_sha256(part), 1)
    assert not (tmp_path / "workspace").exists()



def test_restore_failure_persists_redacted_windows_output(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "input.txt").write_text("test material")
    driver = Mock(staging=tmp_path)
    driver.store.get.return_value = {"attempt_id": "desk-restore-failure"}
    driver._job.return_value = {"exit_code": 0}
    error = WindowsCommandError({
        "returncode": 1, "error": "exit 1",
        "stderr": "FileNotFoundError: material.txt (fixture-credential)",
        "output": "restoring workspace",
    }, "fixture-credential")
    driver.client.windows_execute.side_effect = error

    with pytest.raises(WindowsCommandError):
        scoring_workspace.upload(driver, "owned-session", source, r"C:\Scoring", "wgui", lambda cmd: cmd)

    receipt = json.loads((tmp_path / "metadata/scoring-workspace-transfer.json").read_text())
    assert receipt["status"] == "restore_failed"
    assert receipt["parts"] == 1
    assert receipt["restore_failure"]["code"] == "WINDOWS_COMMAND_FAILED"
    assert receipt["restore_failure"]["returncode"] == 1
    assert receipt["restore_failure"]["stderr"] == "FileNotFoundError: material.txt ([REDACTED])"
    assert receipt["restore_failure"]["output"] == "restoring workspace"


def test_extended_windows_path_preserves_long_path_and_rejects_relative_roots():
    path = PureWindowsPath("C:/ProgramData/WGUI/workspace/project") / ("a" * 200) / ("b" * 100)
    extended = extended_windows_path(path)
    assert str(extended)[4:] == str(path)
    assert extended.is_absolute() and len(str(extended)) > 260
    with pytest.raises(ValueError, match="SCORING_WORKSPACE_ROOT_INVALID"):
        extended_windows_path(PureWindowsPath("relative/project"))
