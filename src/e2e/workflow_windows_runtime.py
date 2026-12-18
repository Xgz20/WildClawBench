"""Select a registered interpreter or prepare an isolated offline WF50 environment.

This file also runs standalone on Windows, with only the guest standard library.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile


if __package__:
    from .workflow_python import _probe, _sha, _remaining, _install, _clean_env
else:
    # The CLI worker runs in isolated Python without an importable package.
    import runpy
    _common = runpy.run_path(str(Path(__file__).with_name("workflow_python.py")))
    _probe, _sha, _remaining, _install, _clean_env = (
        _common[key] for key in ("_probe", "_sha", "_remaining", "_install", "_clean_env")
    )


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
    _probe(python, lock, timeout)
    return python


def _verify(bundle, private):
    spec = json.loads((bundle / "manifest.json").read_bytes())
    for key in ("scoring_contract", "windows-runtime"):
        if _sha(private / (key + ".json")) != spec["contracts"][key]:
            raise ValueError("WF50_RUNTIME_CONTRACT_DRIFT")
    for name, sha in spec["files"].items():
        path = bundle / name
        if path.name != name or path.is_symlink() or not path.is_file() or _sha(path) != sha:
            raise ValueError("WF50_OFFLINE_ASSET_DRIFT")
    if spec["python"] not in spec["files"]:
        raise ValueError("WF50_OFFLINE_PYTHON_MISSING")
    # Reference programs, drivers and additions are private, content-bound materials.
    bound = json.loads((private / "scoring_contract.json").read_bytes())["private_sha256"]
    for name, sha in bound.items():
        path = private / name
        if not path.resolve().is_relative_to(private.resolve()) or path.is_symlink() or _sha(path) != sha:
            raise ValueError("WF50_PRIVATE_ASSET_DRIFT")
    if any(f"runtime-additions/{path.name}" not in bound for path in (private / "runtime-additions").glob("*")):
        raise ValueError("WF50_UNBOUND_RUNTIME_ADDITION")
    return spec


def _calibrate(private, python, root, lock, deadline, diagnostics):
    reference = private / "reference/v1/project.zip"
    with zipfile.ZipFile(reference) as archive:
        archive.extractall(root / "results/project")
    evidence = root / "evidence"
    # Preserve the original validated inventory and denominator byte for byte.
    # Never use --calibrate, which would rebuild them from the current run.
    shutil.copyfile(private / "windows-runtime.json", python.parent.parent / "windows-runtime.json")
    result = subprocess.run([python, "-I", "-X", "utf8", private / "run_tests.py",
                             "--workspace", root, "--python", python, "--evidence-dir", evidence],
                            cwd=root, capture_output=True, env=_clean_env(), timeout=_remaining(deadline))
    outcome = evidence / "outcome.json"
    report = json.loads(outcome.read_bytes()) if outcome.is_file() else {}
    scores = report.get("scores", {})
    summary = report.get("diagnostics", {})
    diagnostics["reference"] = {k: summary[k] for k in (
        "passed", "failed", "errors", "skipped", "collected", "windows_applicable_denominator",
        "candidate_install_exit_code", "tests_executed") if k in summary}
    diagnostics["reference"]["full_success"] = report.get("full_success", False)
    if ("applicable_test_count" in lock
            and summary.get("windows_applicable_denominator") != lock["applicable_test_count"]):
        raise ValueError("WF50_REFERENCE_DENOMINATOR_MISMATCH")
    if result.returncode or not report.get("full_success") or scores.get("overall_score") != 1:
        diagnostics["control_error"] = (result.stderr + result.stdout).decode("utf-8", errors="replace")[-1100:]
        diagnostics["control_logs"] = {f.name: f.read_bytes()[-600:].decode("utf-8", errors="replace")
                                       for f in list(evidence.glob("*.log"))[:12] if f.stat().st_size}
        raise ValueError("WF50_REFERENCE_CALIBRATION_FAILED")
    return scores


@contextmanager
def scoring_python(private, timeout, diagnostics, *, reference_only=False):
    """Keep the control installation and the candidate installation disjoint."""
    bundle = Path(__file__).resolve().parent / "wf50-runtime"
    if not bundle.is_dir():
        if reference_only:
            raise ValueError("WF50_OFFLINE_RUNTIME_REQUIRED")
        yield interpreter(private, timeout)
        return
    if os.name != "nt":
        raise ValueError("WF50_WINDOWS_SCORING_RUNTIME_REQUIRED")
    start = time.monotonic()
    deadline = start + timeout
    spec = _verify(bundle, private)
    lock = json.loads((private / "windows-runtime.json").read_bytes())
    diagnostics.update(source_id=spec["source_id"], manifest_sha256=_sha(bundle / "manifest.json"),
                       mode="offline", python_sha256=spec["files"][spec["python"]])
    contract = json.loads((private / "score-contract.json").read_bytes())
    if contract["family"] in {"LoopsBench", "WorkflowArenaSWE"}:
        if not Path(r"C:\Program Files\Git\bin\bash.exe").is_file():
            raise ValueError("WF50_GIT_BASH_MISSING")
    with tempfile.TemporaryDirectory(prefix="wf-", ignore_cleanup_errors=True) as tmp:
        try:
            root = Path(tmp)
            with tarfile.open(bundle / spec["python"], "r:gz") as archive:
                archive.extractall(root, filter="data")
            base = root / "python/python.exe"
            control = _install(base, root / "check", bundle, spec, deadline, diagnostics,
                               private_lock=lock, additions=private / "runtime-additions")
            diagnostics["setup_seconds"] = round(time.monotonic() - start, 2)
            scores = _calibrate(private, control, root / "ref", lock, deadline, diagnostics)
            diagnostics["reference_seconds"] = round(time.monotonic() - start - diagnostics["setup_seconds"], 2)
            if not reference_only:
                shutil.rmtree(root / "ref")
                shutil.rmtree(root / "check")
                python = _install(base, root / "case", bundle, spec, deadline, diagnostics,
                                  private_lock=lock, additions=private / "runtime-additions")
                shutil.copyfile(private / "windows-runtime.json", root / "case/windows-runtime.json")
        except subprocess.TimeoutExpired as exc:
            raise ValueError("WF50_RUNTIME_PREPARATION_TIMEOUT") from exc
        yield scores if reference_only else python
