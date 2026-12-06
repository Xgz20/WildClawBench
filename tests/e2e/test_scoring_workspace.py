import json
from pathlib import Path
from unittest.mock import Mock
import zipfile

import pytest

from src.e2e import scoring_workspace
from src.e2e.common import file_sha256
from src.e2e.scoring_workspace_guest import restore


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
