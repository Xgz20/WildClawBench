"""Check an AStudio Web judge's evidence while its native turn is still open."""
from __future__ import annotations

import json
from pathlib import Path
from stat import FILE_ATTRIBUTE_REPARSE_POINT
import sys

from src.e2e.common import E2EError, inside, read_json
from src.e2e.desktop_web_evidence import _referenced_screenshots, verify_native_browser, verify_joint_review
from src.e2e.trace import _prompt_binding, mcp_callable_matches, windows_equal
from src.wildclawbench_workspace import WINDOWS_ROOT


MAX_ROLLOUT_BYTES = 256 * 1024 * 1024
MAX_RECORD_BYTES = 16 * 1024 * 1024


def _sessions_root():
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\AStudioStorage") as key:
        data, _ = winreg.QueryValueEx(key, "ProductionDataRoot")
    if not isinstance(data, str) or not Path(data.strip()).is_absolute():
        raise E2EError("ASTUDIO_PREFLIGHT_SESSION_ROOT_INVALID")
    return Path(data.strip()) / "acode-home-overlay" / "sessions"


def _rollout_events(path, prompt):
    """Read only complete native records and project the active turn's tool events."""
    events, calls, results = [], {}, set()
    session = None
    matched = False
    turns = set()
    remaining = MAX_ROLLOUT_BYTES
    with path.open("rb") as stream:
        while line := stream.readline(MAX_RECORD_BYTES + 1):
            remaining -= len(line)
            if remaining < 0 or len(line) > MAX_RECORD_BYTES:
                raise E2EError("ASTUDIO_PREFLIGHT_ROLLOUT_TOO_LARGE")
            # The client can append while this command is running.
            if not line.endswith(b"\n"):
                break
            envelope = json.loads(line.decode("utf-8-sig"))
            payload = envelope.get("payload") or {}
            outer, kind = envelope.get("type"), payload.get("type")
            if outer in {"session_meta", "turn_context"}:
                cwd = payload.get("cwd")
                if not isinstance(cwd, str) or not windows_equal(cwd, WINDOWS_ROOT):
                    return None
                if outer == "session_meta":
                    if session is not None or not payload.get("id"):
                        return None
                    session = payload["id"]
                else:
                    turns.add(payload.get("turn_id"))
            elif outer == "event_msg" and kind == "user_message":
                if matched or session is None:
                    return None
                try:
                    _prompt_binding(payload.get("message"), prompt)
                except E2EError:
                    return None
                matched = True
            elif matched and outer == "response_item" and kind == "function_call":
                args = payload.get("arguments")
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except ValueError:
                        args = None
                call_id = payload.get("call_id")
                calls[call_id] = {"call_id": call_id, "name": payload.get("name"), "arguments": args}
                events.append({"type": "tool_call", "tool": calls[call_id]})
            elif matched and outer == "response_item" and kind == "function_call_output":
                call_id = payload.get("call_id")
                results.add(call_id)
                events.append({"type": "tool_result", "tool": {"call_id": call_id, "result": payload.get("output")}})
            elif matched and outer == "event_msg" and kind == "mcp_tool_call_end":
                events.append({"native_status": payload})

    if not matched or len(turns) != 1 or not next(iter(turns)):
        return None
    for event in events:
        if end := event.get("native_status"):
            call_id = end.get("call_id")
            call = calls.get(call_id, {})
            invocation = end.get("invocation") or {}
            if (call_id not in results or not mcp_callable_matches(call.get("name"), invocation.get("server"), invocation.get("tool"))
                    or call.get("arguments") != invocation.get("arguments")):
                # Keep the call id visible so an MCP call cannot fall back to Direct tool proof.
                event["native_status"] = {"type": "mcp_tool_call_end", "call_id": call_id}
    return events


def _bound_rollout(sessions, prompt, installed_at):
    found = None
    if not sessions.is_dir():
        raise E2EError("ASTUDIO_PREFLIGHT_SESSION_ROOT_INVALID")
    for path in sessions.glob("*/*/*/rollout-*.jsonl"):
        parts = (path, *path.parents[:4])
        if any(getattr(part.lstat(), "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT
               or part.is_symlink() for part in parts):
            continue
        if not path.is_file() or path.stat().st_mtime < installed_at:
            continue
        events = _rollout_events(path, prompt)
        if events is not None:
            if found is not None:
                raise E2EError("ASTUDIO_PREFLIGHT_ROLLOUT_AMBIGUOUS")
            found = events
    if found is None:
        raise E2EError("ASTUDIO_PREFLIGHT_ROLLOUT_NOT_FOUND")
    return {"events": found}


def check_screenshots(binding, private, score):
    failures = []
    references = _referenced_screenshots(score)
    raw_captures = inside(private, "browser-captures")
    # Reuse the controller's checks, reporting each reference so the open turn can repair it.
    for name, viewport in sorted(references.items()):
        selection = {"site_url": score["site_url"], "criteria": [{"evidence": [{"path": name, "type": "screenshot"}]}]}
        if viewport is not None:
            selection["aesthetic"] = {"screenshots": [{"path": name, "viewport": viewport}]}
        try:
            verify_native_browser(binding, private, selection, raw_captures=raw_captures)
        except E2EError as error:
            failures.append({"path": name, "code": str(error).split(":", 1)[0]})
    if not failures:
        try:
            verify_joint_review(binding, private, score, private.parent / "desktop-scoring-tooling/score-web-e2e")
        except E2EError as error:
            failures.append({"path": "aesthetic", "code": str(error).split(":", 1)[0]})
    return {"status": "repair_required" if failures else "passed", "references": len(references), "errors": failures}


def main():
    work = Path.cwd().resolve()
    try:
        private = inside(work, "private-scoring")
        score = read_json(inside(private, "score_input.json"))
        if (score.get("evaluation_status") == "evaluation_error"
                and (score.get("aesthetic") or {}).get("status") != "scored"):
            result = {"status": "evaluation_error", "errors": []}
        else:
            tooling = inside(work, "desktop-scoring-tooling")
            prompt = inside(tooling, "astudio-web/prompt.txt").read_text(encoding="utf-8")
            installed = inside(tooling, "installation-status.bin").stat().st_mtime
            binding = _bound_rollout(_sessions_root(), prompt, installed)
            result = check_screenshots(binding, private, score)
    except E2EError as error:
        result = {"status": "repair_required", "errors": [{"code": str(error).split(":", 1)[0]}]}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        result = {"status": "repair_required", "errors": [{"code": "ASTUDIO_PREFLIGHT_INPUT_UNAVAILABLE",
                                                               "kind": type(error).__name__}]}
    print(json.dumps(result, ensure_ascii=False))
    return int(result["status"] == "repair_required")


if __name__ == "__main__":
    sys.exit(main())
