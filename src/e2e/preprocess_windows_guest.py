"""Windows-only worker copied to one owned evaluation VM by the executor."""
from __future__ import annotations

from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
from queue import Empty, Queue
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from threading import Thread
import time
import tomllib
import zipfile


EXE = "acode-windows-x64.exe"
MANIFEST = "acode-runtime-manifest.json"
PLUGIN_MANIFESTS = (".acode-plugin/plugin.json", ".codex-plugin/plugin.json", ".claude-plugin/plugin.json")
REMOTE_PLUGIN_METADATA = ".acode-remote-plugin-install.json"
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
WAIT_GATE = """import pathlib, subprocess, sys, time
gate = pathlib.Path(sys.argv[1])
for _ in range(200):
    if gate.exists():
        sys.exit(subprocess.call(sys.argv[2:]))
    time.sleep(.05)
sys.exit(124)
"""


class StepError(Exception):
    def __init__(self, code, **diagnostics):
        super().__init__(code)
        self.diagnostics = diagnostics


class BasicLimits(ctypes.Structure):
    _fields_ = [("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64),
                ("flags", wintypes.DWORD), ("min_work", ctypes.c_size_t),
                ("max_work", ctypes.c_size_t), ("process_limit", wintypes.DWORD),
                ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD)]


class ExtendedLimits(ctypes.Structure):
    _fields_ = [("basic", BasicLimits), ("io", ctypes.c_uint64 * 6),
                ("memory", ctypes.c_size_t * 4)]


class JobAccounting(ctypes.Structure):
    _fields_ = [("times", ctypes.c_int64 * 4), ("page_faults", wintypes.DWORD),
                ("total_processes", wintypes.DWORD), ("active_processes", wintypes.DWORD),
                ("terminated_processes", wintypes.DWORD)]


def stop_job(kernel, job):
    kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel.QueryInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
    ]
    if not kernel.TerminateJobObject(job, 124):
        return False
    deadline = time.monotonic() + 5
    accounting = JobAccounting()
    while time.monotonic() < deadline:
        if not kernel.QueryInformationJobObject(job, 1, ctypes.byref(accounting), ctypes.sizeof(accounting), None):
            return False
        if accounting.active_processes == 0:
            return True
        time.sleep(.05)
    return False


@contextmanager
def contained_process(argv, cwd, *, env=None, rpc=False, capture=False):
    import uuid

    # The small wrapper waits for assignment before any uploaded code may start.
    # Job close terminates descendants even if PowerShell exits first.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise StepError("WINDOWS_JOB_CREATION_FAILED")
    gate = cwd / (".start-" + uuid.uuid4().hex)
    process = None
    assigned = False
    try:
        limits = ExtendedLimits()
        limits.basic.flags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not kernel.SetInformationJobObject(job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                                              ctypes.byref(limits), ctypes.sizeof(limits)):
            raise StepError("WINDOWS_JOB_LIMIT_FAILED")
        process = subprocess.Popen([sys.executable, "-I", "-c", WAIT_GATE, str(gate), *map(str, argv)],
                                   cwd=cwd, env=env, stdin=subprocess.PIPE if rpc else subprocess.DEVNULL,
                                   stdout=subprocess.PIPE if rpc or capture else subprocess.DEVNULL,
                                   stderr=subprocess.PIPE if rpc else subprocess.DEVNULL,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
        assigned = bool(kernel.AssignProcessToJobObject(job, wintypes.HANDLE(int(process._handle))))
        if not assigned:
            raise StepError("WINDOWS_JOB_ASSIGN_FAILED")
        gate.touch(exist_ok=False)
        yield process
    finally:
        stopped = not assigned or stop_job(kernel, job)
        kernel.CloseHandle(job)
        if process is not None:
            # Also kill the wrapper when assignment itself failed.
            if process.poll() is None:
                process.kill()
            process.wait()
            if process.stdin:
                process.stdin.close()
            if process.stdout:
                process.stdout.close()
            if process.stderr:
                process.stderr.close()
        gate.unlink(missing_ok=True)
        if not stopped:
            raise StepError("WINDOWS_JOB_TERMINATION_UNCONFIRMED")


def run_command(argv, cwd, timeout, *, env=None, capture=False):
    # User PowerShell output is discarded. It can contain arbitrary material.
    with contained_process(argv, cwd, env=env, capture=capture) as process:
        if capture:
            output, _ = process.communicate(timeout=timeout)
        else:
            process.wait(timeout=timeout)
            output = b""
        return process.returncode, output


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _reparse(path):
    return bool(getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def user_path(path):
    if not path.is_absolute() or path.drive.startswith("\\\\"):
        raise StepError("WINDOWS_PRODUCT_PATH_UNSUPPORTED")
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(Path.home().resolve()):
        raise StepError("WINDOWS_PRODUCT_PATH_OUTSIDE_PROFILE")
    return resolved


def astudio_paths():
    import winreg

    home = Path.home()
    programs = Path(os.environ["LOCALAPPDATA"]) / "Programs"
    install = user_path(programs / "AStudio")
    if not (install / "AStudio.exe").is_file():
        raise StepError("ASTUDIO_INSTALLATION_NOT_FOUND")
    # The packaged production installation records its actual data and source home in HKCU.
    try:
        registry = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\AStudioStorage", 0,
                                  winreg.KEY_READ | winreg.KEY_WOW64_64KEY)
    except FileNotFoundError:
        data, source = programs / "AStudio Data", home / ".acode"
    else:
        with registry:
            values = {}
            for key in ("ProductionSchemaVersion", "ProductionDataRoot", "ProductionAcodeHome"):
                try:
                    values[key] = winreg.QueryValueEx(registry, key)[0]
                except FileNotFoundError:
                    continue
        if not values:
            data, source = programs / "AStudio Data", home / ".acode"
        elif values.get("ProductionSchemaVersion") in {1, "1"} and {"ProductionDataRoot", "ProductionAcodeHome"} <= values.keys():
            data, source = Path(values["ProductionDataRoot"]), Path(values["ProductionAcodeHome"])
        else:
            raise StepError("ASTUDIO_STORAGE_REGISTRY_INCOMPLETE")
    if os.environ.get("ASTUDIO_HOME") or os.environ.get("SYNARA_HOME"):
        raise StepError("ASTUDIO_STORAGE_OVERRIDE_UNVERIFIED")
    data = user_path(data)
    return install / "resources" / "bin" / EXE, data, source, user_path(data / "acode-home-overlay")


def _processes(cwd, query, timeout):
    command = ("$ErrorActionPreference='Stop';" + query)
    status, output = run_command(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                                 cwd, timeout, capture=True)
    if status != 0:
        raise StepError("WINDOWS_PROCESS_DISCOVERY_FAILED")
    return json.loads(output.decode("utf-8-sig").strip())


def quiescent(cwd, timeout):
    active = _processes(cwd, "@(Get-CimInstance Win32_Process -Filter "
                        "\"Name='AStudio.exe' OR Name='acode-windows-x64.exe'\").Count | ConvertTo-Json", timeout)
    if active:
        raise StepError("ASTUDIO_REPLACEMENT_REQUIRES_STOPPED_CLIENT")


class Runtime:
    def __init__(self, process, timeout):
        self.process, self.timeout = process, timeout
        self.queue = Queue()
        self.counter = 0
        self.deadline = time.monotonic() + timeout
        self.stderr = bytearray()
        self.drain = Thread(target=self._drain_stderr, daemon=True)
        self.drain.start()
        Thread(target=self._receive, daemon=True).start()

    def _drain_stderr(self):
        # Drain even after the diagnostic sample is full, otherwise the RPC
        # process can block writing its logs. Never persist the raw text.
        try:
            while chunk := self.process.stderr.read(4096):
                self.stderr.extend(chunk[:4096 - len(self.stderr)])
        except (ValueError, OSError):
            pass

    def closed(self):
        try:
            code = self.process.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            code = None
        self.drain.join(timeout=0.5)
        sample = bytes(self.stderr).lower()
        category = "other" if sample else "empty"
        for marker, label in ((b"access is denied", "permission"), (b"permission denied", "permission"),
                              (b"cannot find", "missing_file"), (b"no such file", "missing_file"), (b"panic", "panic")):
            if marker in sample:
                category = label
                break
        return StepError("ACODE_HANDSHAKE_CLOSED", process_exit_code=code, stderr_class=category)

    def _receive(self):
        try:
            while line := self.process.stdout.readline(2 * 1024 * 1024):
                try:
                    reply = json.loads(line)
                except ValueError:
                    continue
                if isinstance(reply, dict) and reply.get("id") is not None:
                    self.queue.put(reply)
        except (OSError, ValueError):
            pass
        finally:
            self.queue.put(None)

    def send(self, message):
        try:
            self.process.stdin.write(json.dumps(message, ensure_ascii=False).encode() + b"\n")
            self.process.stdin.flush()
        except BrokenPipeError as error:
            raise self.closed() from error

    def call(self, method, params):
        self.counter += 1
        self.send({"id": self.counter, "method": method, "params": params})
        try:
            while True:
                reply = self.queue.get(timeout=max(0, self.deadline - time.monotonic()))
                if reply is None:
                    raise self.closed()
                if reply.get("id") == self.counter:
                    if "error" in reply or not isinstance(reply.get("result"), dict):
                        error = reply.get("error")
                        code = error.get("code") if isinstance(error, dict) else None
                        raise StepError("ACODE_RPC_REJECTED_" + method.upper().replace("/", "_"), rpc_code=code)
                    return reply["result"]
        except Empty as exc:
            raise StepError("ACODE_RPC_TIMEOUT") from exc


@contextmanager
def runtime(binary, home, cwd, timeout):
    env = os.environ.copy()
    env.update(ACODE_HOME=str(home), CODEX_HOME=str(home))
    with contained_process([binary, "app-server"], cwd, env=env, rpc=True) as process:
        client = Runtime(process, timeout)
        info = client.call("initialize", {"clientInfo": {"name": "wcb-preprocessing", "version": "1"},
                                          "capabilities": {"experimentalApi": True}})
        runtime_home = info.get("codexHome") or info.get("acodeHome")
        if not runtime_home or Path(runtime_home).resolve() != home.resolve() or info.get("platformOs") != "windows":
            raise StepError("ACODE_RUNTIME_HOME_UNVERIFIED")
        client.send({"method": "initialized"})
        yield client


def replace_directory(source, target, work, verify):
    if not target.is_dir() or _reparse(target):
        raise StepError("PREPROCESS_REPLACEMENT_TARGET_UNSAFE")
    if sum(1 for p in target.rglob("*") if _reparse(p)):
        raise StepError("PREPROCESS_REPLACEMENT_TARGET_HAS_LINKS")
    temporary = target.with_name(target.name + ".wcb-" + work.parent.name + "-" + work.name)
    backup = work / "previous"
    if temporary.exists() or backup.exists() or target.drive.casefold() != backup.drive.casefold():
        raise StepError("PREPROCESS_REPLACEMENT_STAGING_UNSAFE")
    shutil.copytree(source, temporary)
    try:
        target.rename(backup)
        try:
            temporary.rename(target)
            return verify(backup)
        except Exception:
            if target.exists():
                shutil.rmtree(target)
            backup.rename(target)
            raise
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def tree(path):
    return {item.relative_to(path).as_posix(): sha(item) for item in sorted(path.rglob("*")) if item.is_file()}


def tree_digest(path):
    return hashlib.sha256(json.dumps(tree(path), sort_keys=True).encode()).hexdigest()


def skill_name(path):
    if not path.is_file() or _reparse(path) or path.stat().st_size > 256 * 1024:
        return None
    content = path.read_text(encoding="utf-8-sig")
    match = re.match(r"(?s)\A---[^\S\r\n]*\r?\n(.*?)\r?\n---[^\S\r\n]*(?:\r?\n|\Z)", content)
    if match:
        result = re.search(r"(?m)^name:[ \t]*([^\r\n]+)", match.group(1))
        if result:
            return result.group(1).strip().strip("'\"")
    return None


def apply_skill(work, step, binary, data, source, home):
    roots = {"user": source / "skills", "astudio": data / "skills", "runtime": home / "skills"}
    candidates = {}
    for key, root in roots.items():
        if step["source"] not in {"auto", key}:
            continue
        if not root.is_dir():
            continue
        root = user_path(root)
        for index, path in enumerate(root.iterdir()):
            if index >= 2000:
                raise StepError("ASTUDIO_SKILL_DIRECTORY_TOO_LARGE")
            if path.is_dir() and not _reparse(path) and skill_name(path / "SKILL.md") == step["target"]:
                candidates[user_path(path)] = key
    if len(candidates) != 1:
        raise StepError("ASTUDIO_SKILL_TARGET_AMBIGUOUS" if candidates else "ASTUDIO_SKILL_TARGET_NOT_FOUND")
    target, origin = next(iter(candidates.items()))
    expected = tree_digest(work / "payload")

    def verify(backup):
        with runtime(binary, home, work, _remaining(step)) as rpc:
            if origin != "runtime":
                rpc.call("skills/extraRoots/set", {"extraRoots": [str(target.parent)]})
            result = rpc.call("skills/list", {"cwds": [str(work)], "forceReload": True})
        for row in result.get("data", []):
            for skill in row.get("skills", []):
                if (skill.get("name") == step["target"] and skill.get("enabled") is True
                        and Path(skill["path"]).resolve() == (target / "SKILL.md").resolve()
                        and tree_digest(target) == expected):
                    return {"before_sha256": tree_digest(backup), "after_sha256": expected}
        raise StepError("ASTUDIO_SKILL_NOT_ACTIVE")

    return replace_directory(work / "payload", target, work, verify)


def find_plugin(rpc, step):
    result = rpc.call("plugin/installed", {"cwds": []})
    identity = step["target"] + "@" + step["marketplace"]
    matches = [(market, plugin) for market in result.get("marketplaces", [])
               if market.get("name") == step["marketplace"]
               for plugin in market.get("plugins", []) if plugin.get("id") == identity]
    if len(matches) > 1:
        raise StepError("ASTUDIO_PLUGIN_IDENTITY_AMBIGUOUS")
    return matches[0] if matches else None


def local_plugin_paths(market, plugin):
    if (not market.get("path") or plugin.get("source", {}).get("type") != "local"
            or plugin.get("remotePluginId") or plugin.get("managed")
            or plugin.get("installPolicySource") is not None
            or plugin.get("installPolicy") != "AVAILABLE" or plugin.get("availability") != "AVAILABLE"
            or plugin.get("installed") is not True):
        raise StepError("ASTUDIO_PLUGIN_SOURCE_UNSUPPORTED")
    return user_path(Path(market["path"])), Path(plugin["source"]["path"]), plugin


def apply_plugin(work, step, binary, home):
    expected = tree(work / "payload")
    with runtime(binary, home, work, _remaining(step)) as rpc:
        match = find_plugin(rpc, step)
        if match and (match[1].get("source") or {}).get("type") == "local" and not match[1].get("remotePluginId"):
            return apply_local_plugin(rpc, work, step, home, expected, match)
        cache = home / "plugins" / "cache" / step["marketplace"] / step["target"]
        metadata = cache / REMOTE_PLUGIN_METADATA
        if not match and not metadata.is_file():
            raise StepError("ASTUDIO_LOCAL_PLUGIN_NOT_FOUND")
        config = home / "config.toml"
        if config.is_file():
            with config.open("rb") as stream:
                plugins = tomllib.load(stream).get("plugins", {})
            if plugins.get(step["target"] + "@" + step["marketplace"], {}).get("enabled") is False:
                raise StepError("ASTUDIO_REMOTE_PLUGIN_NOT_ACTIVE")
        if match:
            plugin = match[1]
            if (plugin.get("installed") is not True or plugin.get("enabled") is not True
                    or plugin.get("availability") != "AVAILABLE"):
                raise StepError("ASTUDIO_REMOTE_PLUGIN_NOT_ACTIVE")
        cache, slot, identity = remote_cache(cache)
        if match and match[1].get("remotePluginId") and match[1]["remotePluginId"] != identity:
            raise StepError("ASTUDIO_REMOTE_PLUGIN_IDENTITY_MISMATCH")
    # Close the discovery runtime before swapping the cache. A fresh runtime
    # verifies the replacement under the same published cache slot, so the
    # routine synchronizer sees its original release version.
    return apply_remote_plugin(work, step, binary, home, cache, slot, identity)


def apply_local_plugin(rpc, work, step, home, expected, match):
    market, source, _ = local_plugin_paths(*match)
    if _reparse(source):
        raise StepError("ASTUDIO_PLUGIN_SOURCE_UNSAFE")
    source = user_path(source)
    if source == home or market.is_relative_to(source) or home.is_relative_to(source):
        raise StepError("ASTUDIO_PLUGIN_SOURCE_UNSAFE")
    target_cache = home / "plugins" / "cache" / step["marketplace"] / step["target"]

    def verify(backup):
        result = rpc.call("plugin/install", {"marketplacePath": str(market), "pluginName": step["target"]})
        installed = find_plugin(rpc, step)
        if not installed:
            raise StepError("ASTUDIO_LOCAL_PLUGIN_NOT_FOUND")
        _, _, installed = local_plugin_paths(*installed)
        cached = user_path(target_cache / step["version"])
        actual = tree(cached)
        if (result.get("installed") is not True or installed.get("enabled") is not True
                or installed.get("localVersion") != step["version"]
                or any(actual.get(key) != value for key, value in expected.items())):
            raise StepError("ASTUDIO_PLUGIN_VERIFICATION_FAILED")
        return {"before_sha256": tree_digest(backup), "after_sha256": tree_digest(cached),
                "version": step["version"]}

    return replace_directory(work / "payload", source, work, verify)


def remote_cache(raw_cache):
    if not raw_cache.is_dir() or _reparse(raw_cache):
        raise StepError("ASTUDIO_REMOTE_PLUGIN_CACHE_UNVERIFIED")
    cache = user_path(raw_cache)
    metadata = cache / REMOTE_PLUGIN_METADATA
    if not metadata.is_file() or _reparse(metadata) or metadata.stat().st_size > 32768:
        raise StepError("ASTUDIO_REMOTE_PLUGIN_IDENTITY_UNVERIFIED")
    document = json.loads(metadata.read_text(encoding="utf-8-sig"))
    identity = document.get("remote_plugin_id") if isinstance(document, dict) else None
    if (not isinstance(identity, str) or not identity.strip() or document.get("schema_version") != 1):
        raise StepError("ASTUDIO_REMOTE_PLUGIN_IDENTITY_UNVERIFIED")
    slots = [item for item in cache.iterdir() if item.is_dir() and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}", item.name)]
    if len(slots) != 1 or _reparse(slots[0]):
        raise StepError("ASTUDIO_REMOTE_PLUGIN_CACHE_AMBIGUOUS")
    require_plugin_name(slots[0], cache.name)
    return cache, slots[0], identity


def require_plugin_name(root, name):
    manifests = [root / relative for relative in PLUGIN_MANIFESTS if (root / relative).is_file()]
    if not manifests:
        raise StepError("ASTUDIO_REMOTE_PLUGIN_MANIFEST_MISMATCH")
    for path in manifests:
        if _reparse(path) or path.stat().st_size > 256 * 1024:
            raise StepError("ASTUDIO_REMOTE_PLUGIN_MANIFEST_MISMATCH")
        manifest = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(manifest, dict) or manifest.get("name") != name:
            raise StepError("ASTUDIO_REMOTE_PLUGIN_MANIFEST_MISMATCH")


def remote_plugin_witness(rpc, step, payload, slot, work):
    # Discover plugin skills using the runtime's normal roots. Injecting an
    # extra root here could falsely certify a cache the product never selects.
    expected = {}
    for path in payload.rglob("SKILL.md"):
        name = skill_name(path)
        if not name or name in expected:
            raise StepError("ASTUDIO_REMOTE_PLUGIN_SKILLS_INVALID")
        expected[name] = (slot / path.relative_to(payload)).resolve()
    if not expected:
        match = find_plugin(rpc, step)
        if match and match[1].get("enabled") is not True:
            raise StepError("ASTUDIO_REMOTE_PLUGIN_NOT_ACTIVE")
        return bool(match)
    result = rpc.call("skills/list", {"cwds": [str(work)], "forceReload": True})
    actual = {name: set() for name in expected}
    for item in result.get("data", []):
        for skill in item.get("skills", []):
            name = skill.get("name")
            path = skill.get("path")
            if name in actual and skill.get("enabled") is True and isinstance(path, str):
                actual[name].add(Path(path).resolve())
    # The standalone app-server does not inherit the desktop's authenticated
    # catalog session. In that case report only the verified on-disk overlay.
    if not any(actual.values()):
        return False
    if any(actual[name] != {path} for name, path in expected.items()):
        raise StepError("ASTUDIO_REMOTE_PLUGIN_SKILL_NOT_ACTIVE")
    return True


def apply_remote_plugin(work, step, binary, home, cache, slot, identity):
    payload = work / "payload"
    require_plugin_name(payload, step["target"])
    expected = tree_digest(payload)
    identity_sha = hashlib.sha256(identity.encode("utf-8")).hexdigest()

    def verify(backup):
        with runtime(binary, home, work, _remaining(step)) as rpc:
            runtime_observed = remote_plugin_witness(rpc, step, payload, slot, work)
        _, current, current_identity = remote_cache(cache)
        if current != slot or current_identity != identity or tree_digest(slot) != expected:
            raise StepError("ASTUDIO_REMOTE_PLUGIN_CACHE_DRIFT")
        return {"before_sha256": tree_digest(backup), "after_sha256": expected,
                "version": step["version"], "plugin_cache_version": slot.name,
                "plugin_identity_sha256": identity_sha,
                "plugin_runtime_observed": runtime_observed}

    return replace_directory(payload, slot, work, verify)


def verify_remote_plugin_cache(marketplace, target, version, expected_sha, identity_sha):
    if (any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}", value)
            for value in (marketplace, target, version))
            or any(not re.fullmatch(r"[a-f0-9]{64}", value) for value in (expected_sha, identity_sha))):
        raise StepError("ASTUDIO_REMOTE_PLUGIN_VERIFICATION_REQUEST_INVALID")
    _, _, _, home = astudio_paths()
    _, slot, identity = remote_cache(home / "plugins" / "cache" / marketplace / target)
    if (slot.name != version or hashlib.sha256(identity.encode("utf-8")).hexdigest() != identity_sha
            or tree_digest(slot) != expected_sha):
        raise StepError("ASTUDIO_REMOTE_PLUGIN_CACHE_DRIFT")


def apply_acode(work, step, binary, home):
    binary = user_path(binary)
    if not binary.is_file() or _reparse(binary) or not binary.with_name(MANIFEST).is_file():
        raise StepError("ASTUDIO_ACODE_TARGET_UNVERIFIED")
    previous = work / "previous"
    previous.mkdir()
    before = sha(binary)
    moved = []
    try:
        for filename in (EXE, MANIFEST):
            current = binary.with_name(filename)
            if _reparse(current):
                raise StepError("ASTUDIO_ACODE_TARGET_UNSAFE")
            current.rename(previous / filename)
            moved.append(current)
            shutil.copyfile(work / "payload" / filename, current)
            if sha(current) != sha(work / "payload" / filename):
                raise StepError("ASTUDIO_ACODE_INSTALL_DIGEST_MISMATCH")
        status, output = run_command([binary, "--version"], work, min(25, _remaining(step)), capture=True)
        expected = step["version"]
        version_output = output.decode("utf-8", errors="replace").strip()
        reported = re.fullmatch(r"(?:astron-code|acode) ([A-Za-z0-9][A-Za-z0-9.-]{0,119})", version_output)
        actual = reported[1] if status == 0 and reported else None
        matches = actual == expected if actual is not None else expected in re.findall(r"[A-Za-z0-9.-]+", version_output)
        if status != 0 or not matches:
            raise StepError("ASTUDIO_ACODE_VERSION_MISMATCH", expected_version=expected, actual_version=actual)
        with runtime(binary, home, work, _remaining(step)):
            pass
        return {"before_sha256": before, "after_sha256": sha(binary), "version": step["version"]}
    except Exception:
        for current in reversed(moved):
            (previous / current.name).replace(current)
        raise


def _upload_path_type(path):
    if path.is_relative_to(Path(r"C:\ProgramData\WGUI")):
        raise StepError("PREPROCESS_UPLOAD_DIRECTORY_PROTECTED")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise StepError("PREPROCESS_UPLOAD_TARGET_LINK")
    return stat.S_IFMT(info.st_mode)


def _make_upload_directory(directory, created):
    for folder in (*reversed(directory.parents), directory):
        existing = _upload_path_type(folder)
        if existing is None:
            folder.mkdir()
            created.append(folder)
        elif existing != stat.S_IFDIR:
            raise StepError("PREPROCESS_UPLOAD_TARGET_TYPE_CONFLICT")


def apply_uploaded_files(payload, directory):
    expected = tree(payload)
    destinations = []
    created, applied = [], []
    try:
        _make_upload_directory(directory, created)
        for relative in expected:
            target = directory / relative
            _make_upload_directory(target.parent, created)
            existing = _upload_path_type(target)
            if existing not in {None, stat.S_IFREG}:
                raise StepError("PREPROCESS_UPLOAD_TARGET_TYPE_CONFLICT")
            destinations.append((relative, target, existing is not None))
        with tempfile.TemporaryDirectory(prefix=".wcb-upload-", dir=directory) as scratch:
            staging = Path(scratch)
            for index, (relative, target, exists) in enumerate(destinations):
                if exists:
                    shutil.copy2(target, staging / f"{index}.backup")
                shutil.copyfile(payload / relative, staging / str(index))
            try:
                for index, (relative, target, exists) in enumerate(destinations):
                    (staging / str(index)).replace(target)
                    applied.append((index, target, exists))
                    if sha(target) != expected[relative]:
                        raise StepError("PREPROCESS_UPLOAD_TARGET_DIGEST_MISMATCH")
            except Exception:
                for index, target, exists in reversed(applied):
                    if exists:
                        (staging / f"{index}.backup").replace(target)
                    else:
                        target.unlink()
                raise
    except Exception:
        for folder in reversed(created):
            try:
                folder.rmdir()
            except OSError:
                pass
        raise
    return {"after_sha256": hashlib.sha256(json.dumps(expected, sort_keys=True).encode()).hexdigest(),
            "file_count": len(expected)}


def _remaining(step):
    remaining = step["timeout"] - 5
    if "_deadline" in step:
        remaining = min(remaining, step["_deadline"] - time.monotonic())
    if remaining <= 0:
        raise StepError("PREPROCESS_STEP_TIMEOUT")
    return remaining


def apply(work, step):
    if step["kind"] == "powershell":
        env = os.environ.copy()
        env["WCB_PREPROCESS_ATTACHMENTS"] = str(work / "payload" / "attachments")
        diagnostic = work / "script-error.json"
        launcher = work / "run-script.ps1"
        launcher.write_text(r"""
param([string]$ScriptFile, [string]$DiagnosticFile)
$ErrorActionPreference = 'Stop'
$global:LASTEXITCODE = 0
try {
    & $ScriptFile
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    exit 0
} catch {
    $line = 0
    if ($_.InvocationInfo.ScriptName -ieq $ScriptFile) {
        $line = [int]$_.InvocationInfo.ScriptLineNumber
    } else {
        $location = [regex]::Match([string]$_.ScriptStackTrace,
            '(?im)' + [regex]::Escape($ScriptFile) + '[^\r\n]*?(\d+)[ \t]*\r?$')
        if ($location.Success) { $line = [int]$location.Groups[1].Value }
    }
    $details = @{
        category = $_.CategoryInfo.Category.ToString()
        exception = $_.Exception.GetType().Name
        error_id = ([string]$_.FullyQualifiedErrorId -split ',', 2)[0]
    }
    if ($line -gt 0) { $details['line'] = $line }
    $details | ConvertTo-Json -Compress | Set-Content -LiteralPath $DiagnosticFile -Encoding UTF8
    exit 1
}
""", encoding="utf-8-sig")
        status, _ = run_command(["powershell.exe", "-NoProfile", "-NonInteractive", "-File",
                                 launcher, work / "payload" / "step.ps1", diagnostic], work,
                                _remaining(step), env=env)
        if status != 0:
            result = {"status": "failed", "error": "POWERSHELL_NONZERO_EXIT", "exit_code": status}
            if diagnostic.is_file() and diagnostic.stat().st_size <= 4096:
                try:
                    fields = json.loads(diagnostic.read_text(encoding="utf-8-sig"))
                    if isinstance(fields, dict):
                        result["diagnostics"] = fields
                        result["error"] = "POWERSHELL_SCRIPT_ERROR"
                except (OSError, ValueError):
                    pass
            return result
        return {"exit_code": 0}
    try:
        quiescent(work, min(60, _remaining(step)))
    except subprocess.TimeoutExpired as error:
        raise StepError("WINDOWS_PROCESS_DISCOVERY_TIMEOUT") from error
    if step["kind"] == "upload_files":
        directory = Path(step["target_directory"])
        if step["destination_base"] == "acode_bin":
            binary, *_ = astudio_paths()
            if not user_path(binary).is_file():
                raise StepError("ASTUDIO_ACODE_TARGET_UNVERIFIED")
            directory = binary.parent / directory
        if not directory.is_absolute():
            raise StepError("PREPROCESS_UPLOAD_DIRECTORY_INVALID")
        return apply_uploaded_files(work / "payload", directory)
    binary, data, source, home = astudio_paths()
    if step["kind"] == "skill":
        return apply_skill(work, step, binary, data, source, home)
    if step["kind"] == "plugin":
        return apply_plugin(work, step, binary, home)
    return apply_acode(work, step, binary, home)


def main():
    work = Path(__file__).resolve().parent
    contract = json.loads((work / "step.json").read_text(encoding="utf-8"))
    claim = work / "started"
    # Exclusive claim protects against accidental duplicate transport submissions.
    with claim.open("x"):
        pass
    started = time.monotonic()
    try:
        expected = contract["files"]
        payload = work / "payload"
        package = work / "payload.zip"
        with package.open("xb") as output:
            for part in sorted(work.glob("parts-*/part-*"), key=lambda path: path.name):
                with part.open("rb") as stream:
                    shutil.copyfileobj(stream, output)
        if sha(package) != contract["package_sha256"]:
            raise StepError("WINDOWS_PREPROCESS_ARCHIVE_DRIFT")
        with zipfile.ZipFile(package) as archive:
            if sorted(archive.namelist()) != sorted(expected):
                raise StepError("WINDOWS_PREPROCESS_ARCHIVE_FILES_INVALID")
            archive.extractall(payload)
        if contract["step"]["kind"] == "powershell":
            (payload / "attachments").mkdir(exist_ok=True)
        if tree(payload) != expected:
            raise StepError("WINDOWS_PREPROCESS_PAYLOAD_DRIFT")
        step = contract["step"]
        result = {"status": "passed", **apply(work, {**step, "_deadline": started + step["timeout"] - 5})}
    except subprocess.TimeoutExpired:
        result = {"status": "failed", "error": "PREPROCESS_STEP_TIMEOUT"}
    except StepError as exc:
        result = {"status": "failed", "error": str(exc), "diagnostics": exc.diagnostics}
    except (OSError, KeyError, UnicodeError, ValueError, zipfile.BadZipFile) as exc:
        result = {"status": "failed", "error": "WINDOWS_PREPROCESS_WORKER_FAILED",
                  "diagnostics": {"exception": type(exc).__name__, "winerror": getattr(exc, "winerror", None)}}
    result.update(invocation=contract["invocation"], duration_seconds=round(time.monotonic() - started, 2))
    temporary = work / ".receipt.tmp"
    temporary.write_text(json.dumps(result), encoding="utf-8")
    temporary.replace(work / "receipt.json")


if __name__ == "__main__":
    if len(sys.argv) == 7 and sys.argv[1] == "--verify-remote-plugin":
        try:
            verify_remote_plugin_cache(*sys.argv[2:])
            print(json.dumps({"status": "passed"}))
        except (StepError, OSError, ValueError) as exc:
            code = str(exc) if isinstance(exc, StepError) else "ASTUDIO_REMOTE_PLUGIN_CACHE_UNVERIFIED"
            print(json.dumps({"status": "failed", "error": code}))
    else:
        main()
