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


def read_windows_scores(path):
    receipt = read_json(path)
    # Windows /file may return a JSON attachment inline in its control envelope.
    if isinstance(receipt, dict) and set(receipt) == {"code", "msg", "data"}:
        if type(receipt["code"]) is not int or receipt["code"] != 0:
            raise ValueError("WF50_WINDOWS_SCORE_DOWNLOAD_REJECTED")
        receipt = receipt["data"]
    if not isinstance(receipt, dict):
        raise ValueError("WF50_WINDOWS_SCORE_RECEIPT_INVALID")
    if receipt.get("status") != "graded":
        error = receipt.get("error", "")
        raise ValueError(error if isinstance(error, str) and error.startswith("WF50_") and error.replace("_", "").isalnum()
                         else "WF50_WINDOWS_RULES_FAILED")
    scores = receipt.get("scores")
    if (not isinstance(scores, dict) or "overall_score" not in scores
            or any(type(value) not in {int, float} or not math.isfinite(value) or not 0 <= value <= 1
                   for value in scores.values())):
        raise ValueError("WF50_WINDOWS_SCORE_RECEIPT_INVALID")
    return scores


def score(source, output, config, agentcube_config, manifest):
    from .cli_scoring import copy_workspace, limit_scoring_timeout, mark_scoring_stage

    if config["transport"] != "agentcube-desktop" or config["harness"] != "astudio":
        raise ValueError("WF50_WINDOWS_ASTUDIO_SCORER_REQUIRED")
    if not (source / "workspace/gt/run_tests.py").is_file():
        raise ValueError("WF50_FROZEN_PRIVATE_RULES_MISSING")
    work = output / "judge-calls/wf50.request"
    payload = work / "input"
    if not payload.exists():
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as temporary:
            staged = Path(temporary) / "input"
            staged.mkdir()
            copy_workspace(source / "workspace", staged / "candidate")
            for name in ("workflow_rule_worker.py", "workflow_windows_runtime.py"):
                shutil.copyfile(Path(__file__).with_name("e2e") / name, staged / name)
            staged.rename(payload)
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
        while True:
            limit_scoring_timeout()
            driver.checkpoint()
            reply = driver.client.windows_execute(sid, powershell(script), timeout=min(30, stop.remaining()))
            if reply.get("output", "").strip() == "completed":
                break
            stop.wait(2)
        destination = work / "workflow-result.json"
        destination.write_bytes(driver.client.windows_download(sid, GUEST_WORKSPACE + r"\workflow-result.json"))
        scores = read_windows_scores(destination)
    finally:
        try:
            current = state.data.get("session_id")
            if current and state.data.get("resource_held"):
                if not driver.client.delete_session(current).get("confirmed"):
                    raise E2EError("SCORING_RESOURCE_RELEASE_UNCONFIRMED")
                state.update(None, state.data["phase"], resource_held=False)
        finally:
            driver.client.close()
    mark_scoring_stage("publish")
    atomic_json(output / "result.json", {
        "schema": "wildclawbench.cli-score/v1",
        "config": {key: value for key, value in config.items() if "key" not in key.lower()},
        "source_manifest_sha256": digest(manifest),
        "scores": scores, "scoring": {"transport": config["transport"], "harness": config["harness"],
                                       "rule_execution": "agentcube-windows", "method": "rules", "judge_call_count": 0},
    })
    return scores
