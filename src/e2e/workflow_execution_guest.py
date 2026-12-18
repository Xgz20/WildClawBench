"""Bootstrap only public WF50 dependencies in a disposable Windows execution VM."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tarfile
import time


def prepare(workspace):
    root = Path(__file__).resolve().parent
    helper = runpy.run_path(str(root / "workflow_python.py"))
    bundle = root / "packages"
    spec = json.loads((bundle / "manifest.json").read_bytes())
    if helper["_sha"](workspace / "requirements-windows.txt") != spec["requirements_sha256"]:
        raise ValueError("WF50_PUBLIC_REQUIREMENTS_DRIFT")
    for name, sha in spec["files"].items():
        if Path(name).name != name or helper["_sha"](bundle / name) != sha:
            raise ValueError("WF50_PUBLIC_ASSET_DRIFT")
    target = workspace / ".venv"
    if target.is_symlink() or target.is_junction():
        raise ValueError("WF50_PUBLIC_ENV_CONFLICT")
    receipt = root / "verified.json"
    if receipt.is_file():
        helper["_probe"](target / "Scripts/python.exe", spec, 30)
        return json.loads(receipt.read_bytes())
    if target.exists():
        raise ValueError("WF50_PUBLIC_ENV_INCOMPLETE")
    with tarfile.open(bundle / spec["python"], "r:gz") as archive:
        archive.extractall(root, filter="data")
    result = {"requirements_sha256": spec["requirements_sha256"], "manifest_sha256": helper["_sha"](bundle / "manifest.json")}
    exe = helper["_install"](root / "python/python.exe", target, bundle, spec, time.monotonic() + 600, result)
    alias = exe.with_name("python3.exe")
    if not alias.exists():
        shutil.copyfile(exe, alias)
    env = helper["_clean_env"]()
    env["PATH"] = str(exe.parent) + os.pathsep + env["PATH"]
    env["VIRTUAL_ENV"] = str(target)
    subprocess.run([exe, "-I", "-X", "utf8", "prepare.py"], cwd=workspace, env=env, check=True,
                   capture_output=True, timeout=300)
    result["executable"] = str(exe.relative_to(workspace))
    receipt.write_text(json.dumps(result), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(prepare(Path(sys.argv[1]))))
