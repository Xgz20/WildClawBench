"""Bind an OpenCode public reply to its native session and final step."""
from __future__ import annotations

from contextlib import closing
import json
from pathlib import Path
import sqlite3


def requires_final_answer(task: dict) -> bool:
    evidence = task.get("judge_evidence") or {}
    return any(
        isinstance(item, dict) and item.get("role") == "evaluator_extracted_candidate_final"
        for item in evidence.get("required") or []
    )


def last_step(log: Path) -> dict | None:
    """Read the last step of the CLI stream, never a tool's nested output."""
    if log.is_symlink() or not log.is_file():
        return None
    session = None
    step = None
    with log.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if not line.lstrip().startswith("{"):
                continue  # --print-logs also writes diagnostics to this file.
            try:
                event = json.loads(line)
            except ValueError:
                # A large tool result can be interleaved with stderr. Require
                # a new intact step after any broken record.
                step = None
                continue
            if not isinstance(event, dict) or event.get("type") in {"error", "runner.timeout"}:
                return None
            part = event.get("part")
            if not isinstance(part, dict):
                continue
            session = session or event.get("sessionID")
            if not session or event.get("sessionID") != session or part.get("sessionID") != session:
                return None
            kind = event.get("type")
            if kind == "step_start" and part.get("type") == "step-start":
                step = {"session": session, "message": part.get("messageID"), "text": None}
            elif step is None:
                continue
            elif not step["message"] or part.get("messageID") != step["message"] or "finish" in step:
                return None
            elif kind == "reasoning" and part.get("type") == "reasoning":
                continue
            elif kind == "text" and part.get("type") == "text" and step["text"] is None:
                step["text"] = part
            elif kind == "step_finish" and part.get("type") == "step-finish":
                step.update(finish=part.get("reason"), finish_id=part.get("id"))
            else:
                # Intermediate tool steps can precede a new, complete reply.
                step["mixed"] = True
    return step if step and "finish" in step and not step.get("mixed") else None


def bind_final(db_path: Path, rows: list[dict], step: dict | None) -> bool:
    """Mark only an existing, exact text part of the completed root assistant."""
    if not rows or not step or step["finish"] != "stop" or not step["text"] or not step["finish_id"]:
        return False
    part = step["text"]
    text = part.get("text")
    if not part.get("id") or not isinstance(text, str) or not text.strip() or part.get("synthetic") or part.get("ignored"):
        return False
    last = rows[-1].get("message")
    if last != {"role": "assistant", "content": [{"type": "text", "text": text.strip()}]}:
        return False
    with closing(sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT id FROM session WHERE parent_id IS NULL").fetchall() != [(step["session"],)]:
            return False
        message = db.execute(
            "SELECT id, session_id, data FROM message ORDER BY time_created DESC, id DESC LIMIT 1"
        ).fetchone()
        if not message or message[:2] != (step["message"], step["session"]):
            return False
        data = json.loads(message[2])
        if (not isinstance(data, dict) or data.get("role") != "assistant"
                or data.get("finish") != "stop" or data.get("error")):
            return False
        parts = [(key, json.loads(raw)) for key, raw in db.execute(
            "SELECT id, data FROM part WHERE message_id=? AND session_id=? ORDER BY id",
            message[:2],
        )]
    if (len(parts) < 2 or parts[-1][0] != step["finish_id"] or parts[-2][0] != part["id"]
            or any(not isinstance(p, dict) for _, p in parts)):
        return False
    terminal = parts[-1][1]
    public = [(key, p) for key, p in parts if p.get("type") == "text"]
    if (terminal.get("type") != "step-finish" or terminal.get("reason") != "stop"
            or len(public) != 1 or public[0][0] != part.get("id")
            or public[0][1].get("text") != text or public[0][1].get("synthetic")
            or public[0][1].get("ignored")):
        return False
    last.update(channel="final", end_turn=True)
    return True
