"""Run one frozen WF50 grading package without invoking a model."""
from __future__ import annotations

import json
import os
from pathlib import Path
import runpy
import subprocess
import sys


def main(root: Path, timeout: int):
    target = root / "workflow-result.json"
    try:
        private = root / "candidate/gt"
        workspace = private.parent
        interpreter = runpy.run_path(str(Path(__file__).with_name("workflow_windows_runtime.py")))["interpreter"]
        python = interpreter(private, timeout)
        evidence = root / "workflow-rule-evidence"
        evidence.mkdir(exist_ok=False)
        # The tests have the native toolchain and disposable workspace, but
        # receive no API keys or inherited proxy/authentication variables.
        clean = {key: os.environ[key] for key in
                 ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC", "PATHEXT", "USERPROFILE", "LOCALAPPDATA", "PATH")
                 if key in os.environ}
        clean.update(PYTHONUTF8="1", PIP_NO_INDEX="1", PYTHONDONTWRITEBYTECODE="1")
        response = subprocess.run(
            [str(python), "-I", "-X", "utf8", str(private / "run_tests.py"),
             "--workspace", str(workspace), "--python", str(python), "--evidence-dir", str(evidence)],
            cwd=workspace, env=clean, capture_output=True, timeout=timeout,
        )
        (evidence / "runner.stderr.log").write_bytes(response.stderr)
        outcome = json.loads(response.stdout)
        if response.returncode or outcome.get("status") != "graded":
            raise ValueError("WF50_WINDOWS_RULES_FAILED")
        receipt = {"status": "graded", "scores": outcome["scores"]}
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        code = str(exc)
        if not code.startswith("WF50_") or not code.replace("_", "").isalnum():
            code = "WF50_WINDOWS_RULES_FAILED"
        receipt = {"status": "evaluation_error", "error": code}
    staging = target.with_suffix(".tmp")
    staging.write_text(json.dumps(receipt), encoding="utf-8")
    staging.replace(target)


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]))
