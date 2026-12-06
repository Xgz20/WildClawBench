import json

import pytest

from src.agents.claudecode.transcript import _normalize_rows
from src.cli_native_terminal import RECEIPT_NAME, prove_terminal
from src.cli_scoring import input_inventory, scoring_transcript


def fixture(output):
    source = output / "scoring-input"
    (source / "workspace/results").mkdir(parents=True)
    (output / "task_output/workspace/results").mkdir(parents=True)
    (output / "claude_code_log").mkdir()
    (output / "execution_status.json").write_text(json.dumps({
        "task_id": "cli_" + output.name, "harness": "claudecode",
        "status": "timed_out", "timed_out": True, "failure_stage": "claudecode_running",
    }))
    (source / "task.json").write_text(json.dumps({"task_id": "fixture-case"}))
    rows = [
        {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": "做题"}]}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "完成"}]}},
        {"type": "result", "subtype": "success", "is_error": False, "session_id": "s1", "result": "完成"},
    ]
    (output / "claude_code_log/chat.json").write_text(json.dumps(rows, ensure_ascii=False))
    frozen = _normalize_rows(rows)
    (source / "transcript.jsonl").write_text("".join(json.dumps(row) + "\n" for row in frozen))
    for target in (source / "workspace/results", output / "task_output/workspace/results"):
        (target / "delivery.docx").write_bytes(b"original retained delivery")
    (source / "manifest.json").write_text(json.dumps({
        "schema": "wildclawbench.cli-scoring-input/v1", "files": input_inventory(source),
    }))
    return source, frozen, rows


def test_timeout_terminal_recovery_binds_same_frozen_result(tmp_path):
    source, frozen, _ = fixture(tmp_path)
    scoring_dir = tmp_path / "grading"
    scoring_dir.mkdir()
    assert scoring_transcript(source, scoring_dir, frozen) == source / "transcript.jsonl"
    receipt = prove_terminal(tmp_path, "fixture-case")
    assert [item["path"] for item in receipt["files"]] == ["delivery.docx"]
    (tmp_path / RECEIPT_NAME).write_text(json.dumps(receipt))
    derived = scoring_transcript(source, scoring_dir, frozen)
    assert derived != source / "transcript.jsonl"
    last = json.loads(derived.read_text().splitlines()[-1])
    assert last["message"]["end_turn"] is True
    (tmp_path / "task_output/workspace/results/delivery.docx").write_bytes(b"different delivery")
    with pytest.raises(ValueError, match="DELIVERABLES_DRIFT"):
        prove_terminal(tmp_path, "fixture-case")


def test_timeout_recovery_requires_last_terminal_event_from_same_session(tmp_path):
    _, _, native = fixture(tmp_path)
    native.append({**native[-1], "session_id": "other"})
    (tmp_path / "claude_code_log/chat.json").write_text(json.dumps(native))
    with pytest.raises(ValueError, match="CLI_NATIVE_TERMINAL_UNBOUND"):
        prove_terminal(tmp_path, "fixture-case")
