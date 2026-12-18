"""Host-side, offline selection of the Windows test runtime for a frozen WF50 case."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import zipfile

from .common import E2EError, atomic_json, file_sha256, read_json


LOCK = Path(__file__).with_name("wf50-windows.lock.json")
PUBLIC_LOCK = Path(__file__).with_name("wf50-execution.lock.json")
ROOT_ENV = "WCB_WF50_RUNTIME_DIR"


def cache_root():
    return Path(os.environ.get(ROOT_ENV) or Path.home() / ".cache/wildclawbench/wf50-windows-v1").expanduser()


def enabled():
    return bool(os.environ.get(ROOT_ENV)) or cache_root().exists()


def check_files(files):
    root = cache_root()
    for name, sha in files.items():
        source = root / name
        if source.is_symlink() or not source.is_file():
            raise E2EError("WF50_OFFLINE_ASSET_MISSING: " + name)
        if file_sha256(source) != sha:
            raise E2EError("WF50_OFFLINE_ASSET_DRIFT: " + name)


def _artifacts(lock, version, dependencies):
    python = lock["python"][version]
    wheels = [lock["wheels"][re.sub(r"[-_.]+", "-", name.lower()) + "-" + package_version]
              for name, package_version in sorted(dependencies.items())]
    return {"python": python["file"],
            "files": {item["file"]: item["sha256"] for item in [python, *wheels]}}


def _copy_artifacts(directory, spec):
    directory.mkdir()
    for name, sha in spec["files"].items():
        source = cache_root() / name
        if not source.is_file() or source.is_symlink():
            raise E2EError("WF50_OFFLINE_ASSET_MISSING: " + name)
        shutil.copyfile(source, directory / name)
        if file_sha256(directory / name) != sha:
            raise E2EError("WF50_OFFLINE_ASSET_DRIFT: " + name)
    atomic_json(directory / "manifest.json", spec)


def public_spec(task_id, requirements):
    """Resolve only public inputs. No reference, grader, private manifest or additions."""
    entry = read_json(PUBLIC_LOCK).get(task_id)
    if not entry or hashlib.sha256(requirements).hexdigest() != entry["requirements_sha256"]:
        raise E2EError("WF50_PUBLIC_REQUIREMENTS_DRIFT")
    packages = dict(row.split("==", 1) for row in requirements.decode("utf-8-sig").splitlines() if row)
    return {"python_requirement": entry["python"], "dependency_versions": packages,
            "requirements_sha256": entry["requirements_sha256"],
            **_artifacts(read_json(LOCK), entry["python"], packages)}


def stage_public(directory, task_id, requirements):
    spec = public_spec(task_id, requirements)
    _copy_artifacts(directory / "packages", spec)
    for name in ("workflow_python.py", "workflow_execution_guest.py"):
        shutil.copyfile(Path(__file__).with_name(name), directory / name)
    return spec


def prepare_execution(driver, sid, workspace):
    """Before dispatch, deliver only the pinned interpreter and public wheels."""
    from .backend import GUEST_WORKSPACE, WGUI, powershell
    from .common import identifier
    from .scoring_workspace import upload
    from .windows_preprocess import PYTHON
    requirements = workspace / "requirements-windows.txt"
    if not enabled():
        return False
    task_id = driver.task["task_id"]
    if task_id not in read_json(PUBLIC_LOCK):
        return False
    if not requirements.is_file() or requirements.is_symlink():
        raise E2EError("WF50_PUBLIC_REQUIREMENTS_MISSING")
    attempt = identifier(driver.store.get(driver.key)["attempt_id"], "attempt_id")
    guest = r"C:\ProgramData\WGUI\wf50-execution" + "\\" + attempt
    with tempfile.TemporaryDirectory(prefix="wf50-public-") as tmp:
        spec = stage_public(Path(tmp), task_id, requirements.read_bytes())
        upload(driver, sid, Path(tmp), guest, WGUI, powershell, purpose="wf50-public")
    atomic_json(driver.staging / "metadata/wf50-public-intent.json", {"task_id": task_id, "attempt": attempt})
    script = (f"$ErrorActionPreference='Stop';$py={PYTHON};"
              f"& $py -I -X utf8 '{guest}\\workflow_execution_guest.py' '{GUEST_WORKSPACE}';exit $LASTEXITCODE")
    response = driver.client.windows_execute(sid, powershell(script), timeout=960)
    proof = json.loads(response["output"].strip())
    if (proof.get("requirements_sha256") != spec["requirements_sha256"]
            or proof.get("python") != spec["python_requirement"]
            or proof.get("dependencies") != len(spec["dependency_versions"])
            or proof.get("executable") != r".venv\Scripts\python.exe"):
        raise E2EError("WF50_PUBLIC_ENV_UNVERIFIED")
    atomic_json(driver.staging / "metadata/wf50-public-runtime.json", proof)
    return True


def select(lock, runtime, binding):
    """Never let an input package pick an executable, a URL or an arbitrary cache path."""
    wanted = json.loads(runtime.decode("utf-8-sig"))
    source = wanted["source_id"]
    expected = lock["cases"].get(source)
    if not expected or expected != {"windows-runtime": hashlib.sha256(runtime).hexdigest(),
                                    "scoring_contract": hashlib.sha256(binding).hexdigest()}:
        raise E2EError("WF50_RUNTIME_CONTRACT_DRIFT")
    return {"source_id": source, "contracts": expected,
            **_artifacts(lock, wanted["python_requirement"], wanted["dependency_versions"])}


def _private_spec(lock, private):
    if read_json(private / "score-contract.json")["family"] == "WorkflowArena":
        return None
    return select(lock, (private / "windows-runtime.json").read_bytes(),
                  (private / "scoring_contract.json").read_bytes())


def readiness(repo, task_ids):
    """Check just the selected cases and hash shared blobs once per preflight."""
    ids = set(task_ids)
    lock = read_json(LOCK)
    cases = {p.parent.name: p for p in (repo / "workspace/workflow/wf50").glob("*/*/gt")}
    if not ids or not ids.issubset(cases):
        raise E2EError("WF50_CASE_NOT_FOUND")
    needed = {}
    count = 0
    for task in sorted(ids):
        spec = _private_spec(lock, cases[task])
        if spec:
            count += 1
            needed.update(spec["files"])
    if not count:
        return {"mode": "stdlib", "code_cases": 0}
    if not enabled():
        return {"mode": "registry", "code_cases": count}
    check_files(needed)
    return {"mode": "offline", "code_cases": count, "artifacts": len(needed), "lock_sha256": file_sha256(LOCK)}


def stage(tooling: Path, *, private=None, archive=None, task_id=None):
    """Support old deployments with a pre-provisioned registry until an offline cache is configured."""
    if not enabled():
        return False
    lock = read_json(LOCK)
    if private is not None:
        spec = _private_spec(lock, private)
        if not spec:
            return False
    else:
        with zipfile.ZipFile(archive) as package:
            suffix = f"/score/tasks/{task_id}/private-scoring/gt/"
            matches = [name for name in package.namelist() if name.endswith(suffix + "score-contract.json")]
            if len(matches) != 1:
                raise E2EError("WF50_PRIVATE_CONTRACT_MISSING")
            if json.loads(package.read(matches[0]))["family"] == "WorkflowArena":
                return False
            prefix = matches[0].removesuffix("score-contract.json")
            runtime = package.read(prefix + "windows-runtime.json")
            binding = package.read(prefix + "scoring_contract.json")
        spec = select(lock, runtime, binding)
    _copy_artifacts(tooling / "wf50-runtime", spec)
    return True


if __name__ == "__main__":
    try:
        print(json.dumps(readiness(LOCK.parents[2], sys.argv[1:])))
    except (OSError, ValueError, KeyError) as error:
        print(json.dumps({"error": str(error) if isinstance(error, E2EError) else "WF50_RUNTIME_CONTRACT_INVALID"}))
        sys.exit(1)
