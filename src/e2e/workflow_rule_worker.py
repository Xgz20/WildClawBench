"""Run one frozen WF50 grading package without invoking a model."""
from __future__ import annotations

import json
from pathlib import Path
import runpy
import subprocess
import sys
import time


def main(root: Path, timeout: int):
    target = root / "workflow-result.json"
    diagnostics = {}
    deadline = time.monotonic() + timeout
    reference = (root / "reference-only").is_file()
    try:
        private = root / "candidate/gt"
        helper = runpy.run_path(str(Path(__file__).with_name("workflow_windows_runtime.py")))
        with helper["scoring_python"](private, timeout, diagnostics, reference_only=reference) as runtime:
            if reference:
                receipt = {"status": "reference_passed", "scores": runtime}
            else:
                evidence = root / "workflow-rule-evidence"
                evidence.mkdir(exist_ok=False)
                response = subprocess.run(
                    [runtime, "-I", "-X", "utf8", private / "run_tests.py",
                     "--workspace", private.parent, "--python", runtime, "--evidence-dir", evidence],
                    cwd=private.parent, env=helper["_clean_env"](), capture_output=True,
                    timeout=helper["_remaining"](deadline),
                )
                (evidence / "runner.stderr.log").write_bytes(response.stderr)
                outcome = json.loads(response.stdout)
                if response.returncode or outcome.get("status") != "graded":
                    raise ValueError("WF50_WINDOWS_RULES_FAILED")
                receipt = {"status": "graded", "scores": outcome["scores"]}
    except Exception as exc:
        code = str(exc)
        if not code.startswith("WF50_") or not code.replace("_", "").isalnum():
            code = "WF50_WINDOWS_RULES_FAILED"
        receipt = {"status": "evaluation_error", "error": code}
        diagnostics["exception"] = type(exc).__name__
        if reference:
            diagnostics["diagnostic"] = str(exc)[:400]
    if not reference:
        for key in ("control_logs", "control_error", "setup_error"):
            diagnostics.pop(key, None)
    receipt["runtime"] = diagnostics
    staging = target.with_suffix(".tmp")
    staging.write_text(json.dumps(receipt), encoding="utf-8")
    staging.replace(target)


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]))
