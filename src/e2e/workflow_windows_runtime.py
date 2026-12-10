"""Select and verify a pre-provisioned WF50 interpreter inside the scoring VM."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys


PROBE = """
import importlib.metadata as metadata, json, platform, sys
expected = json.loads(sys.argv[1])
print(json.dumps(dict(version=platform.python_version(),
    packages={name: metadata.version(name) for name in expected})))
"""


def interpreter(private: Path, timeout: float) -> Path:
    if os.name != "nt":
        raise ValueError("WF50_WINDOWS_SCORING_RUNTIME_REQUIRED")
    contract = json.loads((private / "score-contract.json").read_text(encoding="utf-8-sig"))
    if contract["family"] == "WorkflowArena":
        return Path(sys.executable)
    if contract["family"] not in {"NL2Repo", "LoopsBench", "WorkflowArenaSWE"}:
        raise ValueError("WF50_SCORING_CONTRACT_UNSUPPORTED")
    lock = json.loads((private / "windows-runtime.json").read_text(encoding="utf-8-sig"))
    registry = Path(os.environ.get("ASTUDIO_WINDOWS_RUNTIME_REGISTRY") or
                    str(Path(os.environ["LOCALAPPDATA"]) / "AStudioEval/windows-runtime-registry.json"))
    if not registry.is_file():
        raise ValueError("WF50_WINDOWS_RUNTIME_REGISTRY_MISSING")
    runtime = json.loads(registry.read_text(encoding="utf-8-sig")).get("runtimes", {}).get(contract["source_id"])
    if not runtime or not runtime.get("python"):
        raise ValueError("WF50_WINDOWS_CASE_RUNTIME_MISSING")
    python = Path(runtime["python"])
    if not python.is_absolute() or not python.is_file():
        raise ValueError("WF50_WINDOWS_CASE_RUNTIME_MISSING")
    expected = lock["dependency_versions"]
    response = subprocess.run([str(python), "-I", "-c", PROBE, json.dumps(expected)],
                              capture_output=True, text=True, encoding="utf-8", timeout=min(30, timeout))
    if response.returncode:
        raise ValueError("WF50_WINDOWS_RUNTIME_PROBE_FAILED")
    reported = json.loads(response.stdout)
    if reported != {"version": lock["python_requirement"], "packages": expected}:
        raise ValueError("WF50_WINDOWS_RUNTIME_LOCK_MISMATCH")
    return python
