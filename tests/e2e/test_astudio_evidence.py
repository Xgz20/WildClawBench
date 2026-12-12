from concurrent.futures import ThreadPoolExecutor
import io
import json
from pathlib import PureWindowsPath
from types import SimpleNamespace
from unittest.mock import Mock
import zipfile

import pytest

from src.e2e import preprocess_windows_guest as guest, windows_preprocess as prep
from src.e2e.agentcube import PlatformError
from src.e2e.common import E2EError, read_json
from src.e2e.engine import run_batch
from src.e2e.preprocessing import inspect_asset
from src.e2e.store import BatchStore
from tests.e2e.test_execution_recovery import FakeDriver, fixture


def test_result_without_process_proof_is_sealed_but_never_published(fixture):
    class Driver(FakeDriver):
        def execute(self):
            return {**super().execute(), "acode_identity_error": "ASTUDIO_LIVE_ACODE_IDENTITY_UNVERIFIED"}

    def factory(**kwargs):
        return Driver(provider=fixture.provider, **kwargs)

    store = BatchStore(fixture.root)
    item = store.rows()[0]
    run_batch(fixture.root, fixture.config, task_ids=["t0"], driver_factory=factory)
    row = store.get(item["key"])
    assert row["phase"] == "NEEDS_ATTENTION" and not row["resource_held"]
    assert row["error"]["code"] == "ASTUDIO_LIVE_ACODE_IDENTITY_UNVERIFIED"
    folder = fixture.root / row["execution_root"]
    assert (folder / "original/final-response.md").read_text() == "done"
    assert (folder / "backups/backup-receipt.json").is_file()
    assert not (folder / "execution-ready.json").exists()
    run_batch(fixture.root, fixture.config, task_ids=["t0"], driver_factory=factory)
    assert not store.scoring_rows()
    assert len(fixture.provider.calls) == 1


def test_witness_survives_lost_state_write_and_cannot_cross_attempts(tmp_path):
    sha = "a" * 64
    row = {"attempt_id": "one", "session_id": "sid", "dispatch_armed_at": "when", "phase": "RUNNING",
           "preprocess_receipt": {"steps": [{"status": "passed", "kind": "acode",
                                              "version": "example", "after_sha256": sha}]}}
    driver = SimpleNamespace(key="k", store=Mock(), client=Mock(), staging=tmp_path / "staging", _phase=Mock())
    driver.store.get.side_effect = lambda key: json.loads(json.dumps(row))
    driver.client.windows_execute.return_value = {"output": json.dumps({"pid": 42, "sha256": sha})}
    driver._phase.side_effect = OSError()
    with pytest.raises(OSError):
        prep.bind_running_acode(driver, "sid", str)
    driver._phase.side_effect = None
    assert prep.bind_running_acode(driver, "sid", str)["pid"] == 42
    assert read_json(driver.staging / "metadata/preprocessing.json")["observed_acode"]["attempt_id"] == "one"
    row["attempt_id"] = "two"
    with pytest.raises(E2EError, match="MISMATCH"):
        prep.bind_running_acode(driver, "sid", str)
    driver.client.windows_execute.assert_called_once()


def upload_step(root):
    assets = root / "preprocess-assets"
    assets.mkdir()
    archive = root / "bundle.zip"
    with zipfile.ZipFile(archive, "w") as package:
        for name in ("libexec/ok.dll", "__MACOSX/libexec/._ok.dll", "libexec/.DS_Store", "libexec/._ok.dll"):
            package.writestr(name, "data")
    asset = inspect_asset(archive, "upload_zip", "bundle.zip")
    archive.rename(assets / asset["sha256"])
    return {"kind": "upload_files", "asset": asset, "timeout": 120}


def test_twenty_workers_share_only_checked_payload(tmp_path, monkeypatch):
    step = upload_step(tmp_path)
    driver = SimpleNamespace(batch=tmp_path, store=SimpleNamespace(payload_cache=prep.PayloadCache(tmp_path)))
    pack = Mock(wraps=prep._pack)
    monkeypatch.setattr(prep, "_pack", pack)

    def package(_):
        with prep._package(driver, step) as (path, recipe, files, checksum):
            assert recipe["ignored_metadata_count"] == 3
            assert list(files) == ["libexec/ok.dll"]
            assert zipfile.ZipFile(path).namelist() == ["libexec/ok.dll"]
            return checksum

    with ThreadPoolExecutor(max_workers=20) as pool:
        assert len(set(pool.map(package, range(20)))) == 1
    pack.assert_called_once()
    (tmp_path / "preprocess-assets" / step["asset"]["sha256"]).write_bytes(b"changed")
    with pytest.raises(E2EError, match="CONTENT_DRIFT"):
        package(None)


def test_only_known_terminal_upload_failure_is_retried(tmp_path):
    step = upload_step(tmp_path)
    failure = E2EError("GUEST_TRANSFER_FAILED")
    failure.exit_code = 11
    driver = SimpleNamespace(batch=tmp_path, client=Mock(), checkpoint=Mock(),
                             _checked_job=Mock(side_effect=[failure, {}, {}]))
    job = {"index": 0, "invocation": "upload"}
    args = driver, "sid", step, job, "/tmp/parts", PureWindowsPath("C:/test"), "wgui", str
    prep._upload(*args)
    calls = driver._checked_job.call_args_list
    assert calls[1].args == (calls[0].args[0] + "-retry", calls[0].args[1])
    assert job["transfer_retries"] == 1 and job["ignored_metadata_count"] == 3
    driver._checked_job = Mock(side_effect=PlatformError("UNKNOWN", uncertain=True))
    with pytest.raises(PlatformError):
        prep._upload(*args)
    driver._checked_job.assert_called_once()


def test_handshake_failure_has_sanitized_diagnostics_only():
    process = Mock(stdin=io.BytesIO(), stdout=io.BytesIO(), stderr=io.BytesIO(b"panic: secret text"))
    process.wait.return_value = 42
    with pytest.raises(guest.StepError, match="ACODE_HANDSHAKE_CLOSED") as info:
        guest.Runtime(process, 10).call("initialize", {})
    assert prep.public_diagnostics(info.value.diagnostics) == {"process_exit_code": 42, "stderr_class": "panic"}


def test_discovery_uses_step_budget(tmp_path, monkeypatch):
    query = Mock(return_value=0)
    monkeypatch.setattr(guest, "_processes", query)
    monkeypatch.setattr(guest, "apply_uploaded_files", Mock(return_value={}))
    guest.apply(tmp_path, {"kind": "upload_files", "destination_base": "absolute",
                           "target_directory": str(tmp_path), "timeout": 120})
    assert query.call_args.args[-1] == 60


def test_process_observation_does_not_depend_on_remote_poll_heartbeat(fixture):
    from threading import Event
    from src.e2e.backend import AStudioSandboxDriver

    store = BatchStore(fixture.root)
    row = store.rows()[0]
    sha = "b" * 64
    store.update(row["key"], "RUNNING", session_id="original", preprocess_receipt={
        "steps": [{"kind": "acode", "status": "passed", "after_sha256": sha, "version": "v"}]})
    observer, primary, queried = Mock(), Mock(), Event()

    def probe(*args, **kwargs):
        queried.set()
        return {"output": json.dumps({"pid": 12, "sha256": sha})}

    def await_job(*args, **kwargs):
        assert queried.wait(timeout=5)
        return {"exit_code": 0, "stdout": "", "stderr": ""}

    observer.windows_execute.side_effect = probe
    primary.await_job.side_effect = await_job
    driver = AStudioSandboxDriver(batch_root=fixture.root, store=store, item=row, task=fixture.manifest["tasks"][0],
                                  unit=fixture.manifest["units"][0], config=fixture.config, stop_event=Event(),
                                  client_factory=Mock(side_effect=[primary, observer]))
    assert driver._job("task-run", "task", timeout=60)["exit_code"] == 0
    updated = store.get(row["key"])
    proof = updated["preprocess_receipt"]["observed_acode"]
    assert proof["attempt_id"] == row["attempt_id"] and proof["dispatch_armed_at"] == updated["dispatch_armed_at"]
    primary.submit_job.assert_called_once()
    observer.close.assert_called_once()


def test_failed_scene_can_recover_early_frame_when_late_capture_fails(tmp_path):
    from hashlib import sha256
    from src.e2e.backend import AStudioSandboxDriver

    driver = object.__new__(AStudioSandboxDriver)
    driver.store, driver.key, driver.client = Mock(), "key", Mock()
    driver.store.get.return_value = {"session_id": "owned-session", "attempt_id": "exec-1"}
    driver.staging, driver.config = tmp_path, SimpleNamespace(auth_token="token")
    png = b"\x89PNG\r\n\x1a\nframe"
    driver._startup_frame = ("early", {"sha256": sha256(png).hexdigest()})
    driver.client.windows_execute.side_effect = PlatformError("SCREEN_UNAVAILABLE")
    driver.client.windows_download.return_value = png
    driver.capture_failure_scene()
    assert (tmp_path / "evidence/startup-screen.png").read_bytes() == png
    assert read_json(tmp_path / "metadata/failure-screen.json")["status"] == "unavailable"
    driver.client.windows_download.assert_called_once_with("owned-session", "early")
