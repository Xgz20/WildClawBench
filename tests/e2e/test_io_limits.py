"""Exercise real POSIX locks, cancellations, original backups and reader statistics."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
import sys
from threading import Barrier, Event, get_ident
import time
from types import SimpleNamespace

import pytest

from src.e2e import artifacts, cli, engine, io_limits
from src.e2e.backend import AStudioSandboxDriver, ObservationPaused
from src.e2e.common import E2EError


@pytest.fixture
def slots(tmp_path, monkeypatch):
    if os.name != "posix":
        pytest.skip("file slot test requires POSIX")
    path = tmp_path / "slots"
    path.mkdir()
    for key in io_limits._OPTIONS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("WCB_E2E_IO_ROOT", str(path))
    monkeypatch.setenv("WCB_E2E_IO_CONCURRENCY", "1")
    return path


def test_disabled_does_not_touch_control_or_caller(slots, monkeypatch):
    monkeypatch.setenv("WCB_E2E_IO_CONCURRENCY", "0")
    with io_limits.bulk_io("off", checkpoint=lambda: pytest.fail("unexpected checkpoint")):
        assert not io_limits.scheduler().enabled
    assert not list(slots.iterdir())
    monkeypatch.delenv("WCB_E2E_IO_ROOT")
    monkeypatch.setenv("WCB_E2E_CONTROL_ROOT", str(slots))
    monkeypatch.setenv("WCB_E2E_IO_CONCURRENCY", "4")
    with io_limits.bulk_io("off"):
        assert not io_limits.scheduler().enabled
    assert not list(slots.iterdir())


def test_invalid_or_inconsistent_budgets_do_not_bypass_other_workers(slots):
    env = dict(os.environ)
    for value in ("-1", "65", "invalid"):
        with pytest.raises(ValueError):
            io_limits.Scheduler({**env, "WCB_E2E_IO_CONCURRENCY": value})
    for root in ("relative", "/", str(slots / "not-mounted")):
        with pytest.raises(ValueError):
            io_limits.Scheduler({**env, "WCB_E2E_IO_ROOT": root})
    runtime = io_limits.Scheduler(env)
    runtime.validate()
    other = io_limits.Scheduler(env)
    with pytest.raises(ValueError, match="different concurrency policy"):
        io_limits.Scheduler({**env, "WCB_E2E_IO_CONCURRENCY": "2"})
    with runtime.slot("archive", group="archive"):
        assert other.snapshot(probe=True)["host_active"]["global"] == 1
    assert not any(other.snapshot(probe=True)["host_active"].values())


def test_single_slot_reentry_is_charged_once_and_exceptions_release(slots):
    runtime = io_limits.scheduler()
    with pytest.raises(RuntimeError, match="inside"):
        with io_limits.bulk_io("outer", group="prepare"):
            with io_limits.bulk_io("nested", group="seal"):
                assert runtime.snapshot(probe=True)["host_active"] == {
                    "global": 1, "prepare": 1, "seal": 0, "archive": 0, "collect": 0}
                raise RuntimeError("inside")
    assert not any(runtime.snapshot(probe=True)["host_active"].values())
    stats = runtime.snapshot()["stages"]
    assert set(stats) == {"outer"}
    assert stats["outer"]["failed"] == stats["outer"]["calls"] == 1
    assert stats["outer"]["active"] == stats["outer"]["waiting"] == 0


def test_concurrent_first_use_shares_one_scheduler(slots):
    ready = Barrier(8)

    def get_runtime(_):
        ready.wait(timeout=5)
        return io_limits.scheduler()

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert len(set(pool.map(get_runtime, range(8)))) == 1


def test_publication_releases_disk_before_state_updates(slots, tmp_path, monkeypatch):
    runtime = io_limits.scheduler()
    execution = tmp_path / "execution"
    staging = execution / "staging"
    (staging / "metadata").mkdir(parents=True)
    (staging / "metadata/report.json").write_text("{}")
    (staging / "native.jsonl").write_text("{}\n")
    phases = []

    def write_trace(trace, native, binding, **kwargs):
        assert runtime.snapshot(probe=True)["host_active"]["seal"] == 1
        (trace / "raw").mkdir()
        (trace / "raw" / native.name).write_bytes(native.read_bytes())
        (trace / "trace-index.json").write_text("{}")

    def state(key, phase, **kwargs):
        assert not any(runtime.snapshot(probe=True)["host_active"].values())
        phases.append(phase)

    def ready(key, document):
        assert (execution / "backups/execution-original.zip").is_file()
        assert json.loads((execution / "execution-ready.json").read_text()) == document
        state(key, "ready")

    monkeypatch.setattr(engine, "write_trace", write_trace)
    monkeypatch.setattr(engine, "resource_metrics", lambda *args: {})
    monkeypatch.setattr(engine, "_ready_document", lambda *args: {"ready": True})
    store = SimpleNamespace(get=lambda key: {}, update=state, publish_ready=ready)
    item = {"execution_root": "execution", "key": "case", "run_index": 1}
    outcome = {"binding": {"final_response": "hello"}, "native_path": "native.jsonl",
               "report": {}, "cleanup": {}, "identity": {"attempt": "1"}}
    task = {"public_inventory": [], "prompt_sha256": "test"}
    assert engine._publish(tmp_path, store, item, {}, {}, task, outcome) == {"ready": True}
    assert phases == ["SEALING", "ready"]
    assert (execution / "original/final-response.md").read_text() == "hello"
    assert {"publish-trace", "seal-execution"} <= runtime.snapshot()["stages"].keys()


def test_class_block_does_not_reserve_global_capacity(slots, monkeypatch):
    monkeypatch.setenv("WCB_E2E_IO_CONCURRENCY", "2")
    runtime = io_limits.scheduler()
    blocked = Event()
    entered = Event()

    def archive():
        with io_limits.bulk_io("next", group="archive", checkpoint=blocked.set):
            entered.set()

    with ThreadPoolExecutor(max_workers=1) as pool:
        with io_limits.bulk_io("first", group="archive"):
            job = pool.submit(archive)
            assert blocked.wait(3)
            assert not entered.wait(0.15)
            assert runtime.snapshot()["stages"]["next"]["waiting"] == 1
            with io_limits.Scheduler(os.environ).slot("other", group="prepare"):
                active = runtime.snapshot(probe=True)["host_active"]
                assert active["global"] == 2 and active["archive"] == active["prepare"] == 1
        job.result(timeout=3)
    assert entered.is_set()
    assert runtime.snapshot()["stages"]["next"]["max_wait_ms"] >= 100


def test_cancel_while_waiting_holds_no_partial_lock(slots):
    runtime = io_limits.scheduler()
    cancelled = Event()
    seen = Event()

    def checkpoint():
        seen.set()
        if cancelled.is_set():
            raise ObservationPaused("stopped")

    def waiter():
        with io_limits.bulk_io("paused", group="prepare", checkpoint=checkpoint):
            pytest.fail("cancelled work was executed")

    with ThreadPoolExecutor(max_workers=1) as pool:
        with io_limits.bulk_io("first"):
            job = pool.submit(waiter)
            assert seen.wait(3)
            cancelled.set()
            with pytest.raises(ObservationPaused):
                job.result(timeout=3)
            active = runtime.snapshot(probe=True)["host_active"]
            assert active["prepare"] == 0 and active["global"] == 1
    row = runtime.snapshot()["stages"]["paused"]
    assert row["aborted"] == 1 and row["waiting"] == 0


def test_crash_releases_legacy_numbered_slot_without_replacing_inode(slots):
    # Simulate a legacy OpenAPI reader which knows only slot-NN.lock.
    source = """import fcntl, os, time
from pathlib import Path
root = Path(os.environ['WCB_E2E_IO_ROOT'])
with (root/'slot-00.lock').open('ab') as handle:
    fcntl.flock(handle, fcntl.LOCK_EX)
    (root/'ready').touch()
    time.sleep(30)
"""
    process = subprocess.Popen([sys.executable, "-c", source])
    try:
        deadline = time.monotonic() + 5
        while not (slots / "ready").exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        assert (slots / "ready").exists()
        inode = (slots / "slot-00.lock").stat().st_ino
        runtime = io_limits.scheduler()
        assert runtime.snapshot(probe=True)["host_active"]["global"] == 1
        with ThreadPoolExecutor(max_workers=1) as pool:
            job = pool.submit(artifacts.inventory, slots)
            time.sleep(0.2)
            assert not job.done()
            process.kill()
            process.wait(timeout=3)
            job.result(timeout=3)
        assert runtime.snapshot()["stages"]["inventory"]["wait_ms"] >= 100
        assert (slots / "slot-00.lock").stat().st_ino == inode
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=3)


def test_recovery_and_scoring_preserve_original_evidence(slots, tmp_path):
    execution = tmp_path / "execution"
    staging = execution / "staging"
    staging.mkdir(parents=True)
    (staging / "final.md").write_bytes(b"hello\n")
    (staging / "link").symlink_to("final.md")
    identity = {"attempt": "test"}
    first = artifacts.seal_execution(execution, identity)
    assert artifacts.seal_execution(execution, identity) == first
    with io_limits.bulk_io("score-context", group="prepare"):
        restored = tmp_path / "restored"
        result = artifacts.restore_execution(execution, restored)
        assert result["source_archive_sha256"] == first["archive_sha256"]
        assert (restored / "link").is_symlink()
        assert (restored / "link").read_bytes() == b"hello\n"
        assert artifacts.verify_execution(execution) == first
    assert set(io_limits.scheduler().snapshot()["stages"]) == {"seal-execution", "score-context"}
    archive = execution / first["archive"]
    assert io_limits.scheduler().snapshot()["stages"]["seal-execution"]["backup_bytes"] == archive.stat().st_size
    archive.chmod(0o600)
    archive.write_bytes(b"corrupt")
    with pytest.raises(E2EError, match="BACKUP_ARCHIVE_DRIFT"):
        artifacts.restore_execution(execution, tmp_path / "wrong")
    assert not (tmp_path / "wrong").exists()


def test_download_stops_before_local_write_but_salvage_still_works(slots, tmp_path):
    driver = object.__new__(AStudioSandboxDriver)
    driver.staging = tmp_path
    driver.stop = Event()
    driver.stop.set()
    runtime = io_limits.scheduler()

    def remote(*args, **kwargs):
        assert runtime.snapshot(probe=True)["host_active"]["global"] == 0

    def receive(*args):
        assert runtime.snapshot(probe=True)["host_active"]["collect"] == 1
        return "salvaged"

    driver._checked_job = remote
    driver._receive_tree = receive
    with pytest.raises(ObservationPaused):
        driver._download_tree("sid", "remote", "collect", checkpoint=driver.checkpoint)
    assert driver._download_tree("sid", "remote", "collect") == "salvaged"


def test_cli_telemetry_is_private_bounded_and_best_effort(slots, tmp_path, monkeypatch, capsys):
    path = tmp_path / "run.io.json"
    monkeypatch.setenv("WCB_E2E_IO_STATS_FILE", str(path))
    runtime = io_limits.scheduler()
    for _ in range(3):
        with io_limits.bulk_io("collect"):
            pass
    assert json.loads(path.read_text())["stages"]["collect"]["calls"] == 1
    runtime.report(final=True)
    value = json.loads(path.read_text())
    assert value["final"] and value["stages"]["collect"]["calls"] == 3
    assert str(tmp_path) not in path.read_text() and path.stat().st_mode & 0o077 == 0
    monkeypatch.setenv("WCB_E2E_IO_STATS_FILE", str(tmp_path / "missing" / "file"))
    assert cli.main(["--api-version", "1", "describe"]) == 0
    assert json.loads(capsys.readouterr().out)["type"] == "result"


def test_local_waiters_poll_only_at_queue_head_and_cancel_in_place(slots, monkeypatch):
    runtime = io_limits.scheduler()
    order = []
    cancelled = Event()
    probed = set()
    original = runtime._take

    def observe(stack, group):
        if group == "prepare":
            probed.add(get_ident())
        return original(stack, group)

    monkeypatch.setattr(runtime, "_take", observe)

    def enter(index):
        def check():
            if index == 1 and cancelled.is_set():
                raise ObservationPaused("stop")
        with io_limits.bulk_io("prepare", group="prepare", checkpoint=check):
            order.append(index)

    with ThreadPoolExecutor(max_workers=6) as pool:
        with io_limits.bulk_io("holding"):
            jobs = []
            for i in range(6):
                jobs.append(pool.submit(enter, i))
                deadline = time.monotonic() + 3
                while len(runtime._queues["prepare"]) < i + 1 and time.monotonic() < deadline:
                    time.sleep(0.005)
                assert len(runtime._queues["prepare"]) == i + 1
            cancelled.set()
            with pytest.raises(ObservationPaused):
                jobs[1].result(timeout=2)
            assert len(probed) == 1
            assert runtime.snapshot()["stages"]["prepare"]["waiting"] == 5
        for i, job in enumerate(jobs):
            if i != 1:
                job.result(timeout=4)
    assert order == [0, 2, 3, 4, 5]
    row = runtime.snapshot()["stages"]["prepare"]
    assert row["calls"] == 5 and row["aborted"] == 1 and row["waiting"] == 0
