"""Run WF50 CLI candidates with the same Windows graders as desktop execution."""
from __future__ import annotations

import math
from pathlib import Path
import shutil
import tempfile
import time

from .e2e.agentcube import AgentCubeConfig, PlatformError
from .e2e.backend import AStudioSandboxDriver, GUEST_WORKSPACE, WGUI, powershell
from .e2e.common import atomic_json, digest, read_json, E2EError
from .e2e.desktop_scoring import JobState, Stop
from .e2e.scoring_workspace import upload
from .e2e.windows_preprocess import PYTHON
from .e2e import workflow_bundle


def read_windows_scores(path, *, reference_only=False):
    receipt = read_json(path)
    # Windows /file may return a JSON attachment inline in its control envelope.
    if isinstance(receipt, dict) and set(receipt) == {"code", "msg", "data"}:
        if type(receipt["code"]) is not int or receipt["code"] != 0:
            raise ValueError("WF50_WINDOWS_SCORE_DOWNLOAD_REJECTED")
        receipt = receipt["data"]
    if not isinstance(receipt, dict):
        raise ValueError("WF50_WINDOWS_SCORE_RECEIPT_INVALID")
    if receipt.get("status") != ("reference_passed" if reference_only else "graded"):
        error = receipt.get("error", "")
        raise ValueError(error if isinstance(error, str) and error.startswith("WF50_") and error.replace("_", "").isalnum()
                         else "WF50_WINDOWS_RULES_FAILED")
    scores = receipt.get("scores")
    if (not isinstance(scores, dict) or "overall_score" not in scores
            or any(type(value) not in {int, float} or not math.isfinite(value) or not 0 <= value <= 1
                   for value in scores.values())):
        raise ValueError("WF50_WINDOWS_SCORE_RECEIPT_INVALID")
    return scores


def score(source, output, config, agentcube_config, manifest, *, reference_only=False):
    from .cli_scoring import copy_workspace, limit_scoring_timeout, mark_scoring_stage

    if config["transport"] != "agentcube-desktop" or config["harness"] != "astudio":
        raise ValueError("WF50_WINDOWS_ASTUDIO_SCORER_REQUIRED")
    workspace = source if reference_only else source / "workspace"
    if not (workspace / "gt/run_tests.py").is_file():
        raise ValueError("WF50_FROZEN_PRIVATE_RULES_MISSING")
    work = output / "judge-calls/wf50.request"
    payload = work / "input"
    if not payload.exists():
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as temporary:
            staged = Path(temporary) / "input"
            staged.mkdir()
            if reference_only:
                copy_workspace(workspace / "gt", staged / "candidate/gt")
            else:
                copy_workspace(workspace, staged / "candidate")
            for name in ("workflow_rule_worker.py", "workflow_windows_runtime.py", "workflow_python.py"):
                shutil.copyfile(Path(__file__).with_name("e2e") / name, staged / name)
            staged_runtime = workflow_bundle.stage(staged, private=staged / "candidate/gt")
            if reference_only:
                if not staged_runtime:
                    raise ValueError("WF50_OFFLINE_RUNTIME_REQUIRED")
                (staged / "reference-only").touch()
            staged.rename(payload)
    if reference_only != (payload / "reference-only").is_file():
        raise ValueError("WF50_CONTROL_SCOPE_MISMATCH")
    state_path = work / "control/state.json"
    state = JobState(state_path)
    item = {**state.data, "key": "wf50", "task_id": "wf50", "unit_id": "wf50", "run_index": 1,
            "attempt_id": "wf50-" + digest(manifest)[:24], "execution_root": "desktop"}
    state.update(None, item["phase"], **{key: value for key, value in item.items() if key != "phase"})
    runtime = agentcube_config if isinstance(agentcube_config, AgentCubeConfig) else AgentCubeConfig.load(agentcube_config)
    budget = limit_scoring_timeout(config["timeout_seconds"])
    stop = Stop(output / "cancel.json", time.time() + budget)
    driver = AStudioSandboxDriver(batch_root=work, store=state, item=item, task={},
                                  unit={**config, "unit_id": "wf50", "timeout_override": budget},
                                  config=runtime, stop_event=stop)
    try:
        mark_scoring_stage("prepare_grading")
        try:
            sid = driver._ensure_session(state.data, driver.config.public())
        except PlatformError as exc:
            if not exc.uncertain and not state.data.get("session_id"):
                state.update(None, "CREATING", resource_held=False)
            raise
        driver.checkpoint()
        driver._health(sid)
        if not state.data.get("payload_uploaded"):
            upload(driver, sid, payload, GUEST_WORKSPACE, WGUI, powershell)
            state.update(None, "PREPARING", payload_uploaded=True)
        mark_scoring_stage("grading")
        script = (
            "$ErrorActionPreference='Stop';$python=" + PYTHON + ";"
            "if(!(Test-Path -LiteralPath $python)){throw 'WF50_WINDOWS_PYTHON_UNAVAILABLE'};"
            f"$root='{GUEST_WORKSPACE}';$claim=Join-Path $root 'workflow.started';"
            "if(!(Test-Path -LiteralPath $claim)){"
            "$guard=[IO.File]::Open($claim,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);$guard.Dispose();"
            "$entry=Join-Path $root 'workflow_rule_worker.py';"
            f"Start-Process -FilePath $python -ArgumentList ('-I -X utf8 '+[char]34+$entry+[char]34+' '+[char]34+$root+[char]34+' {stop.remaining()}') -WindowStyle Hidden;}}"
            "if(Test-Path -LiteralPath (Join-Path $root 'workflow-result.json')){'completed'}else{'running'}"
        )
        uncertain_polls = 0
        while True:
            limit_scoring_timeout()
            driver.checkpoint()
            try:
                reply = driver.client.windows_execute(sid, powershell(script), timeout=min(30, stop.remaining()))
                uncertain_polls = 0
            except PlatformError as error:
                # VM unpacking and large test suites can temporarily starve
                # the Windows endpoint. The exclusive claim guards re-entry.
                uncertain_polls += 1
                if not error.uncertain or uncertain_polls > 3:
                    raise
                stop.wait(2)
                continue
            if reply.get("output", "").strip() == "completed":
                break
            stop.wait(2)
        destination = work / "workflow-result.json"
        destination.write_bytes(driver.client.windows_download(sid, GUEST_WORKSPACE + r"\workflow-result.json"))
        scores = read_windows_scores(destination, reference_only=reference_only)
    finally:
        try:
            current = state.data.get("session_id")
            if current and state.data.get("resource_held"):
                if not driver.client.delete_session(current).get("confirmed"):
                    raise E2EError("SCORING_RESOURCE_RELEASE_UNCONFIRMED")
                state.update(None, state.data["phase"], resource_held=False)
        finally:
            driver.client.close()
    if reference_only:
        return scores
    mark_scoring_stage("publish")
    atomic_json(output / "result.json", {
        "schema": "wildclawbench.cli-score/v1",
        "config": {key: value for key, value in config.items() if "key" not in key.lower()},
        "source_manifest_sha256": digest(manifest),
        "scores": scores, "scoring": {"transport": config["transport"], "harness": config["harness"],
                                       "rule_execution": "agentcube-windows", "method": "rules", "judge_call_count": 0},
    })
    return scores
