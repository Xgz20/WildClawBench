import json
import ntpath
import os
import struct
import subprocess
import sys

import pytest

from src.e2e import desktop_scoring
from src.e2e.common import E2EError, atomic_json, file_sha256
from src.e2e.desktop_web_preflight import _bound_rollout, check_screenshots
from src.wildclawbench_workspace import WINDOWS_ROOT


def test_preflight_reports_each_mismatch_and_requires_its_own_native_read(tmp_path):
    sessions = tmp_path / "sessions"
    rollout = sessions / "2026/12/02/rollout-current.jsonl"
    rollout.parent.mkdir(parents=True)
    private = tmp_path / "private-scoring"
    original = private / "browser-captures"
    evidence = private / "evidence"
    original.mkdir(parents=True)
    evidence.mkdir()
    prompt = "评分尝试 desk-current"
    other = rollout.with_name("rollout-other.jsonl")
    url = "http://127.0.0.1:4173/"
    tab = "current-tab"
    rows = []

    def emit(event_type, **payload):
        rows.append({"type": event_type, "payload": payload})

    def direct(call_id, name, args, output):
        emit("response_item", type="function_call", name=name, call_id=call_id, arguments=json.dumps(args))
        emit("response_item", type="function_call_output", call_id=call_id,
             output=[{"type": "input_text", "text": json.dumps(output)}])

    def read(call_id, files, invocation_files=None):
        args = {"images": files, "prompt": "查看页面"}
        emit("response_item", type="function_call", name="mcp__acode_apps__connector_image_understanding__understand_image",
             call_id=call_id, arguments=json.dumps(args))
        emit("event_msg", type="mcp_tool_call_end", call_id=call_id, invocation={
            "server": "acode_apps", "tool": "understand_image",
            "arguments": args if invocation_files is None else {**args, "images": invocation_files},
        }, result={"Ok": {"structuredContent": {"finish_reason": "stop", "content": "标题可见"}}})
        emit("response_item", type="function_call_output", call_id=call_id, output="标题可见")

    def write(path, records):
        # The last line is an in-flight append and must not invalidate earlier evidence.
        path.write_text("".join(json.dumps(row) + "\n" for row in records) + '{"type":', encoding="utf-8")

    emit("session_meta", id="current-session", cwd=WINDOWS_ROOT)
    emit("turn_context", turn_id="current-turn", cwd=WINDOWS_ROOT)
    emit("event_msg", type="user_message", message="another attempt")
    write(other, rows)
    rows[-1]["payload"]["message"] = "<pasted_text>\n" + json.dumps([{"text": prompt}]) + "\n</pasted_text>"
    direct("tab", "astron_browser_tab", {"action": "open"}, {
        "action": "open", "status": "completed", "tabs": [{"tabId": tab, "url": url}],
    })
    filenames = ["native-good.png", "native-size.png", "native-needs-read.png"]
    paths = []
    for index, name in enumerate(filenames):
        image = b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR" + struct.pack(">II", 1244, 611) + b"a" * 9
        (original / name).write_bytes(image)
        (evidence / name).write_bytes(image)
        atomic_json(evidence / (name + ".receipt.json"), {
            "path": f"private-scoring/evidence/{name}", "format": "png", "content_type": "image/png",
            "sha256": file_sha256(original / name), "bytes": len(image),
        })
        direct(f"capture-{index}", "astron_browser_inspect", {
            "action": "screenshot", "path": f"private-scoring/browser-captures/{name}", "tabId": tab, "fullPage": False,
        }, {"action": "screenshot", "result": {
            "path": ntpath.join(WINDOWS_ROOT, "private-scoring", "browser-captures", name),
            "mimeType": "image/png", "bytes": len(image),
        }})
        paths.append(ntpath.join(WINDOWS_ROOT, "private-scoring", "evidence", name))
    read("good", paths[:1])
    read("size", paths[1:2])
    read("multi", [paths[0], paths[2]])
    read("unbound", paths[:1], paths[2:])
    write(rollout, rows)

    score = {"site_url": url, "criteria": [{"evidence": [{"path": f"evidence/{name}", "type": "screenshot"}
                                                       for name in filenames]}],
             "aesthetic": {"screenshots": [{"path": "evidence/native-size.png", "viewport": {"width": 375, "height": 611}}]}}
    binding = _bound_rollout(sessions, prompt, 0)
    assert check_screenshots(binding, private, score) == {"status": "repair_required", "references": 3, "errors": [
        {"path": "evidence/native-needs-read.png", "code": "DESKTOP_SCORING_NATIVE_IMAGE_UNDERSTANDING_MISSING"},
        {"path": "evidence/native-size.png", "code": "DESKTOP_SCORING_NATIVE_SCREENSHOT_VIEWPORT_MISMATCH"},
    ]}
    write(other, rows)
    with pytest.raises(E2EError, match="ASTUDIO_PREFLIGHT_ROLLOUT_AMBIGUOUS"):
        _bound_rollout(sessions, prompt, 0)
    os.utime(other, (1, 1))
    assert _bound_rollout(sessions, prompt, 2) == binding


@pytest.mark.parametrize("harness", ["astudio", "chatgpt-desktop"])
def test_desktop_web_preflight_is_packaged_only_for_astudio(tmp_path, harness):
    work = tmp_path / "work"
    context = work / "context"
    source = context / "judge-task"
    source.mkdir(parents=True)
    skills = tmp_path / "skills"
    atomic_json(skills / "score-web-e2e/skill-metadata.json", {"version": "4.5.6"})
    atomic_json(context / "handoff.json", {"scene": "web", "score_task_root": "judge-task", "installed_skills": str(skills)})
    definition = desktop_scoring._prepare(None, {"task_id": "web-case"}, work, "desk-test", {
        "harness": harness, "model": "model", "timeout_seconds": 3600,
    })
    workspace = work / definition["input_root"] / "execution/workspace"
    bundle = workspace / "desktop-scoring-tooling/astudio-web"
    if harness == "chatgpt-desktop":
        assert not bundle.exists()
        return
    assert (bundle / "prompt.txt").read_bytes() == (workspace.parent / "PROMPT.md").read_bytes()
    atomic_json(workspace / "private-scoring/score_input.json", {"evaluation_status": "evaluation_error"})
    output = subprocess.run([sys.executable, "-E", "-B", str(bundle / "desktop_web_preflight.py")],
                            cwd=workspace, check=True, capture_output=True, timeout=10)
    assert json.loads(output.stdout)["status"] == "evaluation_error"
