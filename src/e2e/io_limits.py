"""Same-host admission for disk-intensive file operations.

Loaded by both the executor and the platform. Keep this module standard-library
only. The caller keeps its thread, transaction context and cleanup ownership.
"""
from __future__ import annotations

from collections import Counter, deque
from contextlib import contextmanager, ExitStack
from functools import lru_cache, wraps
import json
import logging
import os
from pathlib import Path
import random
import tempfile
import threading
import time

IO_LIMITS_API = 2
_DEFAULTS = {"global": 4, "collect": 2, "seal": 2, "prepare": 2, "archive": 1}
_LIMIT_KEYS = {
    group: "WCB_E2E_IO_" + ("" if group == "global" else group.upper() + "_") + "CONCURRENCY"
    for group in _DEFAULTS
}
_OPTIONS = ("WCB_E2E_IO_ROOT", "WCB_E2E_IO_STATS_FILE", *_LIMIT_KEYS.values())
_LOG = logging.getLogger(__name__)
_init_lock = threading.Lock()


def _atomic_json(path, value, *, create=False):
    stream = tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            json.dump(value, stream, sort_keys=True)
        if create:
            try:
                os.link(temporary, path)
            except FileExistsError:
                pass  # Another worker initialized the policy first.
        else:
            os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _lock(path, *, probe=False):
    import fcntl

    flags = os.O_RDONLY if probe else os.O_RDWR | os.O_CREAT
    try:
        fd = os.open(path, flags | os.O_NOFOLLOW, 0o600)
    except FileNotFoundError:
        if probe:
            return None
        raise
    try:
        mode = fcntl.LOCK_SH if probe else fcntl.LOCK_EX
        fcntl.flock(fd, mode | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return False
    except BaseException:
        os.close(fd)
        raise
    return fd


class Scheduler:
    def __init__(self, env):
        root = env.get("WCB_E2E_IO_ROOT", "").strip()
        self.enabled = False
        self.limits = {}
        self._owner = threading.local()
        self._mutex = threading.Lock()
        self._queues = {group: deque() for group in _DEFAULTS if group != "global"}
        self._stats = {}
        self._next_report = 0
        self._report = env.get("WCB_E2E_IO_STATS_FILE")
        if not root:
            return
        for group, default in _DEFAULTS.items():
            key = _LIMIT_KEYS[group]
            value = int(env.get(key, default))
            if not (0 if group == "global" else 1) <= value <= 64:
                raise ValueError(f"Invalid {key}")
            self.limits[group] = value
        if not self.limits["global"]:
            return
        directory = Path(root)
        if os.name != "posix" or not directory.is_absolute() or directory.resolve() == Path("/"):
            raise ValueError("WCB_E2E_IO_ROOT requires a dedicated absolute POSIX directory")
        # The deployer must mount the shared directory. Never silently fall back
        # to a private container directory or unlink a live slot inode.
        if not directory.is_dir():
            raise ValueError("WCB_E2E_IO_ROOT is not mounted")
        policy = directory / "limits-v2.json"
        if not policy.exists():
            _atomic_json(policy, self.limits, create=True)
        if json.loads(policy.read_text()) != self.limits:
            raise ValueError("WCB_E2E_IO_ROOT has a different concurrency policy")
        self._paths = {
            group: tuple(directory / f"{'slot' if group == 'global' else group}-{i:02d}.lock"
                         for i in range(min(limit, self.limits["global"])))
            for group, limit in self.limits.items()
        }
        self.enabled = True

    def validate(self):
        """Preflight the bind mount and flock support without waiting on live jobs."""
        if self.enabled:
            for paths in self._paths.values():
                for path in paths:
                    fd = _lock(path)
                    if fd is not False:
                        os.close(fd)

    def _take(self, stack, group):
        for path in self._paths[group]:
            fd = _lock(path)
            if fd is not False:
                stack.callback(os.close, fd)
                return True
        return False

    @contextmanager
    def _admit(self, group, checkpoint):
        # Only the head of each local queue polls the filesystem. A large
        # backlog of threads must not itself create a metadata I/O storm.
        queue = self._queues[group]
        turn = threading.Event()
        with self._mutex:
            if not queue:
                turn.set()
            queue.append(turn)
        with ExitStack() as locks:
            try:
                while not turn.wait(0.1 if checkpoint else None):
                    checkpoint()
                while True:
                    if checkpoint:
                        checkpoint()
                    if self._take(locks, group) and self._take(locks, "global"):
                        break
                    # Never retain a partial reservation while waiting.
                    locks.close()
                    self.report()
                    time.sleep(random.uniform(0.06, 0.12))
            finally:
                with self._mutex:
                    queue.remove(turn)
                    if queue:
                        queue[0].set()
            yield

    @contextmanager
    def slot(self, stage, *, group, checkpoint=None):
        if not self.enabled or getattr(self._owner, "pid", None) == os.getpid():
            yield
            return
        queued = time.monotonic()
        started = None
        succeeded = False
        with self._mutex:
            row = self._stats.setdefault(stage, Counter())
            row["waiting"] += 1
        try:
            with self._admit(group, checkpoint):
                started = time.monotonic()
                with self._mutex:
                    row["waiting"] -= 1
                    row["active"] += 1
                    row["peak"] = max(row["peak"], row["active"])
                self._owner.pid = os.getpid()
                self._owner.row = row
                try:
                    yield
                    succeeded = True
                finally:
                    del self._owner.row, self._owner.pid
        finally:
            ended = time.monotonic()
            wait_ms = round(((started or ended) - queued) * 1000)
            with self._mutex:
                if started is None:
                    row["waiting"] -= 1
                    row["aborted"] += 1
                else:
                    row["active"] -= 1
                    row["calls"] += 1
                    row["failed"] += int(not succeeded)
                    row["work_ms"] += round((ended - started) * 1000)
                row["wait_ms"] += wait_ms
                row["max_wait_ms"] = max(row["max_wait_ms"], wait_ms)
            self.report()

    def record_size(self, metric, path):
        """Charge a single known archive to its outer stage, without rescanning."""
        if getattr(self._owner, "pid", None) != os.getpid():
            return
        try:
            size = path.stat().st_size
        except OSError:
            return
        with self._mutex:
            self._owner.row[metric] += size

    def snapshot(self, *, probe=False):
        with self._mutex:
            result = {"enabled": self.enabled, "limits": dict(self.limits),
                      "stages": {stage: dict(row) for stage, row in self._stats.items()}}
        if probe and self.enabled:
            active = Counter()
            for group, paths in self._paths.items():
                active[group] = 0
                for path in paths:
                    fd = _lock(path, probe=True)
                    if fd is False:
                        active[group] += 1
                    elif fd is not None:
                        os.close(fd)
            result["host_active"] = dict(active)
        return result

    def report(self, *, final=False):
        """One private per-invocation snapshot, never on the evidence path."""
        if not self.enabled or not self._report:
            return
        with self._mutex:
            now = time.monotonic()
            if not final and now < self._next_report:
                return
            self._next_report = float("inf") if final else now + 30
        try:
            _atomic_json(Path(self._report), {"schema": "wcb.io/v2", "updated_at": time.time(),
                                             "final": final, **self.snapshot()})
        except (OSError, ValueError):
            _LOG.warning("Could not publish I/O statistics")


@lru_cache(maxsize=1)
def _scheduler(pid, config):
    return Scheduler(dict(config))


def scheduler():
    options = ()
    if os.environ.get("WCB_E2E_IO_ROOT"):
        options = tuple((key, os.environ[key]) for key in _OPTIONS if key in os.environ)
    # lru_cache can run its factory twice on concurrent cold misses. All
    # threads must see one queue and one thread-local owner for reentry.
    with _init_lock:
        return _scheduler(os.getpid(), options)


def bulk_io(stage, *, group="collect", checkpoint=None):
    return scheduler().slot(stage, group=group, checkpoint=checkpoint)


def io_task(stage, *, group="collect"):
    def decorate(action):
        @wraps(action)
        def wrapped(*args, **kwargs):
            with bulk_io(stage, group=group):
                return action(*args, **kwargs)
        return wrapped
    return decorate
