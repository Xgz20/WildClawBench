"""Install hash-pinned Windows Python artifacts in a fresh task-local environment."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


PROBE = """
import importlib.metadata as metadata, json, platform, sys
expected = json.loads(sys.argv[1])
print(json.dumps(dict(version=platform.python_version(),
    packages={name: metadata.version(name) for name in expected})))
"""


def _probe(python, lock, timeout):
    expected = lock["dependency_versions"]
    response = subprocess.run([str(python), "-I", "-c", PROBE, json.dumps(expected)],
                              capture_output=True, text=True, encoding="utf-8", timeout=min(30, timeout))
    if response.returncode:
        raise ValueError("WF50_WINDOWS_RUNTIME_PROBE_FAILED")
    reported = json.loads(response.stdout)
    if reported != {"version": lock["python_requirement"], "packages": expected}:
        raise ValueError("WF50_WINDOWS_RUNTIME_LOCK_MISMATCH")
    return reported


def _sha(path):
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def _remaining(deadline):
    left = deadline - time.monotonic()
    if left <= 0:
        raise ValueError("WF50_RUNTIME_PREPARATION_TIMEOUT")
    return left


def _clean_env():
    env = {key: os.environ[key] for key in (
        "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC", "PATHEXT", "USERPROFILE",
        "LOCALAPPDATA", "APPDATA", "PATH", "PROGRAMFILES", "PROGRAMDATA"
    ) if key in os.environ}
    env.update(PYTHONUTF8="1", PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
               PYTHONDONTWRITEBYTECODE="1")
    return env


def _install(base, target, bundle, spec, deadline, diagnostics, *, private_lock=None, additions=None):
    python = target / "Scripts/python.exe"
    wheels = [bundle / name for name in spec["files"] if name.endswith(".whl")]
    pip = next(path for path in wheels if path.name.startswith("pip-"))
    # Bootstrap from the pinned pip wheel, even when the guest's uv catalogue
    # predates this Python patch. No wheel is installed in the shared runtime.
    bootstrap = "import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module('pip',run_name='__main__')"
    commands = [
        ("VENV", [base, "-I", "-m", "venv", "--without-pip", target]),
        ("INSTALL", [python, "-I", "-c", bootstrap, pip, "--isolated", "install", "--no-index",
                     "--disable-pip-version-check", "--no-cache-dir", "--no-deps", "--no-compile", *wheels]),
    ]
    for step, command in commands:
        result = subprocess.run(command, cwd=target.parent, capture_output=True, env=_clean_env(),
                                timeout=_remaining(deadline))
        if result.returncode:
            diagnostics["setup_error"] = result.stderr.decode("utf-8", errors="replace")[-1200:]
            raise ValueError("WF50_OFFLINE_" + step + "_FAILED")
    for addition in additions.glob("*") if additions else ():
        if addition.is_file():
            shutil.copyfile(addition, target / "Lib/site-packages" / addition.name)
    reported = _probe(python, private_lock or spec, _remaining(deadline))
    diagnostics.update(python=reported["version"], dependencies=len(reported["packages"]))
    return python
