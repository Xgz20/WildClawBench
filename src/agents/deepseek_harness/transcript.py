from __future__ import annotations

import hashlib
import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from src.utils.dsh_session_files import DshSessionFormatError, discover_session_files, load_session_records


@dataclass(frozen=True)
class ConversionResult:
    """Converted transcript plus source metadata and aggregate usage."""

    messages: list[dict[str, Any]]
    usage: dict[str, Any]
    sessions: list[dict[str, Any]]


_USAGE_FIELDS = (
    ("inputTokens", "input_tokens", "input"),
    ("outputTokens", "output_tokens", "output"),
    ("cacheReadTokens", "cache_read_tokens", "cacheRead"),
    ("cacheWriteTokens", "cache_write_tokens", "cacheWrite"),
)


def _empty_usage() -> dict[str, Any]:
    return {
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
        "cache_write_tokens": 0,
        "total_tokens": 0,
        "cost_usd": 0.0,
        "request_count": 0,
        "cost_status": "not_applicable",
        "cost_source": "none",
        "cost_scope": "none",
        "cost_reason": "",
    }


def _as_nonnegative_int(value: Any, *, field: str) -> int:
    if value is None:
        return 0
    if isinstance(value, bool):
        raise DshSessionFormatError(f"usage field {field} must be an integer")
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise DshSessionFormatError(f"usage field {field} must be an integer") from exc
    if number < 0 or (isinstance(value, float) and not value.is_integer()):
        raise DshSessionFormatError(f"usage field {field} must be a non-negative integer")
    return number


def _parse_json_argument(raw: Any) -> Any:
    if not isinstance(raw, str):
        return raw
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"_raw": raw}


def _tool_input(raw: Any) -> Any:
    parsed = _parse_json_argument(raw)
    if isinstance(parsed, dict):
        return parsed
    return {"_value": parsed}


def _content_blocks(content: Any) -> list[dict[str, Any]]:
    if isinstance(content, str):
        return [{"type": "text", "text": content}] if content else []
    if not isinstance(content, list):
        return []

    blocks: list[dict[str, Any]] = []
    for block in content:
        if not isinstance(block, dict):
            blocks.append({"type": "text", "text": json.dumps(block, ensure_ascii=False)})
            continue
        block_type = block.get("type")
        if block_type in {"text", "reasoning"}:
            normalized = {"type": block_type, "text": str(block.get("text", ""))}
            blocks.append(normalized)
        elif block_type in {"tool-call", "toolCall", "tool_use"}:
            blocks.append(
                {
                    "type": "tool_use",
                    "id": str(block.get("id") or block.get("callId") or ""),
                    "name": str(block.get("name") or block.get("tool_name") or ""),
                    "input": _tool_input(
                        block.get("arguments", block.get("input", block.get("args", {})))
                    ),
                }
            )
        elif block_type == "tool-result":
            blocks.append(
                {
                    "type": "tool_result",
                    "tool_use_id": str(block.get("toolCallId") or block.get("tool_use_id") or ""),
                    "content": _result_content(block.get("content", "")),
                    "status": "error" if block.get("isError") is True else "completed",
                }
            )
        else:
            blocks.append(dict(block))
    return blocks


def _result_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    return json.dumps(content, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _message_entry(role: str, content: Any) -> dict[str, Any]:
    return {"type": "message", "message": {"role": role, "content": _content_blocks(content)}}


def _assistant_entry(message: dict[str, Any], usage: dict[str, Any] | None) -> dict[str, Any]:
    entry = _message_entry("assistant", message.get("content", []))
    if usage is not None:
        openclaw_usage = {
            "input": _as_nonnegative_int(usage.get("inputTokens"), field="inputTokens"),
            "output": _as_nonnegative_int(usage.get("outputTokens"), field="outputTokens"),
            "cacheRead": _as_nonnegative_int(usage.get("cacheReadTokens"), field="cacheReadTokens"),
            "cacheWrite": _as_nonnegative_int(usage.get("cacheWriteTokens"), field="cacheWriteTokens"),
        }
        openclaw_usage["totalTokens"] = sum(openclaw_usage.values())
        openclaw_usage["cost"] = {"total": 0.0}
        entry["message"]["usage"] = openclaw_usage
    return entry


def _assistant_tool_ids(entry: dict[str, Any]) -> set[str]:
    return {
        str(block.get("id"))
        for block in entry["message"].get("content", [])
        if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("id")
    }


def _tool_result_entry(data: dict[str, Any], *, legacy: bool = False) -> dict[str, Any]:
    message = data.get("message") if isinstance(data.get("message"), dict) else {}
    source = message.get("source") if isinstance(message.get("source"), dict) else {}
    raw_blocks = message.get("content")
    blocks = raw_blocks if isinstance(raw_blocks, list) else []
    source_call_id = str(source.get("callId") or data.get("callId") or "")
    found: dict[str, Any] | None = None
    for block in blocks:
        if isinstance(block, dict) and block.get("type") == "tool-result":
            found = block
            break
    found = found or {}
    call_id = str(found.get("toolCallId") or found.get("tool_use_id") or source_call_id)
    raw_content = found.get("content", "")
    if not legacy:
        ids = {str(value) for value in (call_id, source.get("callId"), message.get("toolCallId"),
                                        data.get("callId"), found.get("tool_use_id")) if value}
        if len(ids) > 1:
            raise DshSessionFormatError("conflicting native tool result IDs")
        call_id = next(iter(ids), "")
        if not found:
            # Native v4 also emits role=tool with the result directly in content.
            # Keep rich / multiple blocks intact instead of dropping non-text evidence.
            raw_content = message.get("content", "")
            if (len(blocks) == 1 and isinstance(blocks[0], dict) and blocks[0].get("type") == "text"
                    and isinstance(blocks[0].get("text"), str)):
                raw_content = blocks[0]["text"]
    is_error = (
        data.get("error") is not None
        or message.get("isError") is True
        or found.get("isError") is True
    )
    tool_result = {
        "type": "tool_result",
        "tool_use_id": call_id,
        "content": _result_content(raw_content),
        "status": "error" if is_error else "completed",
    }
    return {"type": "message", "message": {"role": "user", "content": [tool_result]}}


def _convert_events(
    events: Iterable[dict[str, Any]],
    usage: dict[str, Any],
    *,
    legacy: bool = False,
) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    seen_tool_ids: set[str] = set()
    for event in events:
        event_type = event.get("type")
        data = event.get("data")
        if not isinstance(data, dict):
            continue
        if event_type == "user/message":
            message = data.get("message") if isinstance(data.get("message"), dict) else data
            output.append(_message_entry("user", message.get("content", [])))
        elif event_type == "assistant/message":
            message = data.get("message") if isinstance(data.get("message"), dict) else {}
            row = _assistant_entry(
                message,
                data.get("usage") if isinstance(data.get("usage"), dict) else None,
            )
            seen_tool_ids.update(_assistant_tool_ids(row))
            if not isinstance(data.get("usage"), dict) or not all(
                data["usage"].get(k) is not None for k in ("inputTokens", "outputTokens")
            ):
                usage["usage_complete"] = False
            if isinstance(data.get("usage"), dict):
                for dsh_name, aggregate_name, _ in _USAGE_FIELDS:
                    value = _as_nonnegative_int(data["usage"].get(dsh_name), field=dsh_name)
                    usage[aggregate_name] = int(usage[aggregate_name]) + value
                usage["request_count"] = int(usage["request_count"]) + 1
            output.append(row)
        elif event_type == "tool/call":
            call_id = str(data.get("callId") or "")
            if call_id and call_id in seen_tool_ids:
                continue
            # A standalone tool/call is a log-only fallback, not another model
            # request. Keep it visible for tool pairing without inflating the
            # existing WCB assistant-message request counter.
            row = {
                "type": "message",
                "message": {
                    "role": "tool",
                    "content": [
                        {
                            "type": "tool_use",
                            "id": call_id,
                            "name": str(data.get("name") or ""),
                            "input": _tool_input(data.get("arguments", {})),
                        }
                    ],
                },
            }
            seen_tool_ids.add(call_id)
            output.append(row)
        elif event_type == "tool/result":
            output.append(_tool_result_entry(data, legacy=legacy))
    return output


def _completed_turn(events: list[dict[str, Any]]) -> int | None:
    """Only a completed root turn with a matching last public message proves delivery."""
    if len(events) < 4:
        return None
    reply, step_end, turn_end = events[-3:]
    if [row.get("type") for row in (reply, step_end, turn_end)] != ["assistant/message", "step/end", "turn/end"]:
        return None
    if not all(isinstance(row.get("data"), dict) for row in (reply, step_end, turn_end)):
        return None
    data, step_receipt, terminal = reply["data"], step_end["data"], turn_end["data"]
    message = data.get("message")
    if not isinstance(message, dict) or not isinstance(terminal.get("reason"), dict):
        return None
    step, turn = data.get("step"), data.get("turn")
    if (type(turn) is not int or type(step) is not int or terminal.get("turn") != turn
            or step_receipt.get("turn") != turn or step_receipt.get("step") != step
            or terminal["reason"].get("kind") != "completed"
            or message.get("role") != "assistant" or message.get("channel") not in (None, "final")
            or message.get("end_turn") is False or message.get("isError") or data.get("error")):
        return None
    # Only the step belonging to the final, uninterrupted turn can be the answer.
    active_turn = active_step = None
    for event in events[:-3]:
        if event.get("type") == "turn/start":
            active_turn = (event.get("data") or {}).get("turn")
            active_step = None
        elif event.get("type") == "turn/end":
            active_turn = active_step = None
        elif event.get("type") == "step/start":
            start = event.get("data") or {}
            active_step = (start.get("turn"), start.get("step"))
        elif event.get("type") == "step/end":
            active_step = None
    if active_turn != turn or active_step != (turn, step):
        return None
    content = _content_blocks(message.get("content"))
    if (not content or content[-1].get("type") != "text" or not content[-1]["text"].strip()
            or any(b.get("type") not in ("reasoning", "text") for b in content)):
        return None
    return turn


def _root_session(records):
    roots = [(meta, events) for meta, events in records
             if not meta.get("parentSession") and not meta.get("delegationDepth")]
    return roots[0] if len(roots) == 1 else None


def _project_sessions(records, *, legacy=False) -> ConversionResult:
    aggregate = _empty_usage()
    messages: list[dict[str, Any]] = []
    sessions: list[dict[str, Any]] = []
    root = _root_session(records)
    for metadata, events in records:
        sessions.append(metadata)
        converted = _convert_events(events, aggregate, legacy=legacy)
        if not legacy and root and metadata is root[0] and _completed_turn(events) is not None:
            converted[-1]["message"].update(channel="final", end_turn=True)
        for row in converted:
            row["sessionId"] = metadata["id"]
            messages.append(row)
    aggregate["total_tokens"] = sum(
        int(aggregate[field])
        for field in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens")
    )
    if not aggregate["request_count"]:
        aggregate["usage_complete"] = False
    if aggregate["request_count"]:
        aggregate.update(
            {
                "cost_status": "unavailable",
                "cost_source": "none",
                "cost_scope": "model_tokens_only",
                "cost_reason": (
                    "DSH sessions expose token usage but not provider cost; "
                    "calculate cost from the model pricing registry when generating the report"
                ),
            }
        )
    return ConversionResult(messages=messages, usage=aggregate, sessions=sessions)


def convert_sessions(session_root: Path) -> ConversionResult:
    return _project_sessions(load_session_records(Path(session_root)))


def _source_hashes(root: Path) -> dict[str, str]:
    if root.is_symlink() or not root.is_dir():
        raise DshSessionFormatError("CLI_DSH_NATIVE_SESSIONS_MISSING")
    root = root.resolve()
    hashes = {}
    for path in discover_session_files(root):
        if path.is_symlink() or path.resolve() != path.absolute():
            raise DshSessionFormatError("CLI_DSH_NATIVE_SESSION_LINK")
        hashes[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def replay_frozen_transcript(run: Path, frozen: list[dict[str, Any]], *, require_final: bool):
    """Reconstruct only a verified, complete legacy conversion in the judge's output."""
    root = run / "dsh_sessions"
    hashes = _source_hashes(root)
    records = load_session_records(root)
    current = _project_sessions(records)
    if hashes != _source_hashes(root):
        raise DshSessionFormatError("CLI_DSH_NATIVE_SESSION_DRIFT")
    primary = _root_session(records)
    if not primary:
        raise DshSessionFormatError("CLI_DSH_ROOT_SESSION_AMBIGUOUS")
    meta, events = primary
    turn = _completed_turn(events)
    if require_final and (turn is None or current.messages[-1]["sessionId"] != meta["id"]):
        raise DshSessionFormatError("CLI_DSH_FINAL_UNVERIFIED")
    if frozen == current.messages:
        return None
    legacy = _project_sessions(records, legacy=True).messages
    if not any("sessionId" in row for row in frozen):
        # Older conversions omitted session IDs. Bind their order to the archived manifest.
        manifest = run / "conversion_manifest.json"
        if manifest.is_symlink() or not manifest.is_file():
            raise DshSessionFormatError("CLI_DSH_CONVERSION_MANIFEST_MISSING")
        saved = json.loads(manifest.read_bytes())
        if saved.get("source_sessions") != current.sessions or saved.get("message_count") != len(legacy):
            raise DshSessionFormatError("CLI_DSH_CONVERSION_MANIFEST_DRIFT")
        for row in legacy:
            row.pop("sessionId")
    if legacy != frozen:
        raise DshSessionFormatError("CLI_DSH_FROZEN_TRANSCRIPT_MISMATCH")
    calls = set()
    restored = 0
    for row, original in zip(current.messages, frozen):
        for block in row["message"]["content"]:
            if block.get("type") == "tool_use" and block.get("id"):
                calls.add((row["sessionId"], block["id"]))
            if block.get("type") == "tool_result" and original["message"] != row["message"]:
                if (row["sessionId"], block.get("tool_use_id")) not in calls:
                    raise DshSessionFormatError("CLI_DSH_UNBOUND_TOOL_RESULT")
                restored += 1
    receipt = {
        "schema": "wildclawbench.cli-dsh-transcript-replay/v1",
        "native_sha256": hashes, "session_id": meta["id"], "completed_turn": turn,
        "restored_tool_results": restored,
    }
    return current.messages, receipt


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
    finally:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)


def write_conversion(session_root: Path, output_dir: Path) -> ConversionResult:
    result = convert_sessions(session_root)
    output_dir = Path(output_dir)
    chat = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in result.messages)
    _atomic_write(output_dir / "chat.jsonl", chat)
    _atomic_write(
        output_dir / "usage.json",
        json.dumps(result.usage, ensure_ascii=False, indent=2) + "\n",
    )
    manifest = {
        "format": "wildclawbench-openclaw-transcript-v1",
        "source_sessions": result.sessions,
        "message_count": len(result.messages),
        "usage": result.usage,
    }
    _atomic_write(
        output_dir / "conversion_manifest.json",
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
    )
    return result
