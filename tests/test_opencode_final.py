"""Replay must bind a public answer, never infer one from the last chat row."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import pytest

from src.agents.opencode.runner import OpenCodeAgent
from src.agents.base import AgentTaskSpec
from src.cli_case_session import _trace_events
from src.cli_scoring import scoring_transcript
from src.cli_scoring_inputs import read_scoring_transcript
from src.e2e.common import atomic_json, read_json


def native_run(root: Path, *, finish="stop", kind="text", parent=None):
    source = root / "scoring-input"
    source.mkdir()
    atomic_json(source / "task.json", {
        "judge_evidence": {"required": [{"role": "evaluator_extracted_candidate_final"}]}
    })
    atomic_json(root / "execution_status.json", {"harness": "opencode", "status": "finished", "exit_code": 0})
    database = root / "opencode_data/opencode.db"
    database.parent.mkdir()
    parts = [
        {"type": "step-start"},
        {"type": kind, "text": "answer"},
        {"type": "step-finish", "reason": finish},
    ]
    with closing(sqlite3.connect(database)) as db:
        db.executescript("""
            CREATE TABLE session(id, parent_id);
            CREATE TABLE message(id, session_id, data, time_created);
            CREATE TABLE part(id, session_id, message_id, data);
        """)
        db.execute("INSERT INTO session VALUES ('s', ?)", (parent,))
        db.execute("INSERT INTO message VALUES ('u','s',?,1)", (json.dumps({"role": "user"}),))
        db.execute("INSERT INTO part VALUES ('p','s','u',?)", (json.dumps({"type": "text", "text": "task"}),))
        db.execute("INSERT INTO message VALUES ('m','s',?,2)", (json.dumps({"role": "assistant", "finish": finish}),))
        db.executemany("INSERT INTO part VALUES (?,'s','m',?)",
                       [(str(i), json.dumps(part)) for i, part in enumerate(parts)])
        db.commit()
    events = [
        {"type": part["type"].replace("-", "_"), "sessionID": "s",
         "part": {**part, "id": str(i), "sessionID": "s", "messageID": "m"}}
        for i, part in enumerate(parts)
    ]
    log = root / "agent.log"
    log.write_text('{"interrupted":\n' + "".join(json.dumps(e) + "\n" for e in events))
    rows = OpenCodeAgent._opencode_db_to_openclaw(database)
    (source / "transcript.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    output = root / "score"
    output.mkdir()
    return source, output, rows


def test_new_and_historical_opencode_preserve_the_same_final_answer(tmp_path):
    source, output, rows = native_run(tmp_path)
    original = source / "transcript.jsonl"
    before = original.read_bytes()
    projected = scoring_transcript(source, output, rows)
    replay = read_scoring_transcript(projected)
    assert original.read_bytes() == before
    assert "channel" not in rows[-1]["message"]
    event = _trace_events(replay, {}, "replayed.jsonl")[-1]
    assert event["final"] and event["message"] == {**rows[-1]["message"], "end_turn": True, "channel": "final"}
    assert read_json(output / "rule-transcript-replay.json")["message_id"] == "m"
    agent = OpenCodeAgent(openrouter_api_key="test", openrouter_base_url="https://example.test")
    with patch.object(agent, "_copy_dir_from_container"), patch("subprocess.run") as run:
        run.return_value.returncode = 0
        agent._install_openclaw_transcript_shim("fixture", tmp_path)
    assert read_scoring_transcript(tmp_path / "chat_openclaw.jsonl") == replay


def test_legacy_transcript_without_session_ids_replays_only_the_final_flags(tmp_path):
    source, output, rows = native_run(tmp_path)
    for row in rows:
        assert row["sessionId"] == "s"
        del row["sessionId"]
    original = source / "transcript.jsonl"
    original.write_text("".join(json.dumps(row) + "\n" for row in rows))
    before = original.read_bytes()
    replay = scoring_transcript(source, output, read_scoring_transcript(original))
    assert original.read_bytes() == before
    assert read_scoring_transcript(replay) == [
        rows[0], {**rows[1], "message": {**rows[1]["message"], "channel": "final", "end_turn": True}},
    ]
    assert read_json(output / "rule-transcript-replay.json")["session_id"] == "s"


@pytest.mark.parametrize("fault", ["partial", "wrong", "empty", "foreign", "drift", "nested", "missing"])
def test_legacy_replay_rejects_session_ambiguity_and_message_drift(tmp_path, fault):
    source, output, rows = native_run(tmp_path)
    if fault == "partial":
        del rows[0]["sessionId"]
    elif fault in {"wrong", "empty"}:
        rows[0]["sessionId"] = "different" if fault == "wrong" else ""
    else:
        for row in rows:
            del row["sessionId"]
        if fault == "foreign":
            with closing(sqlite3.connect(tmp_path / "opencode_data/opencode.db")) as db:
                db.execute("INSERT INTO session VALUES ('child', 's')")
                db.execute("UPDATE message SET session_id='child' WHERE id='u'")
                db.execute("UPDATE part SET session_id='child' WHERE message_id='u'")
                db.commit()
        elif fault == "drift":
            rows[0]["message"]["content"][0]["text"] = "different task"
        elif fault == "nested":
            rows[0]["message"]["sessionId"] = "s"
        else:
            rows.pop(0)
    with pytest.raises(ValueError, match="CLI_OPENCODE_FINAL_UNVERIFIED"):
        scoring_transcript(source, output, rows)
    assert not list(output.iterdir())


def test_length_blocks_tasks_requiring_an_answer_but_keeps_file_grading(tmp_path):
    source, output, _ = native_run(tmp_path, finish="length", kind="reasoning")
    agent = OpenCodeAgent(openrouter_api_key="test", openrouter_base_url="https://example.test")
    task = read_json(source / "task.json")
    spec = AgentTaskSpec("fixture", task, str(tmp_path), "task", 30, output, "openrouter/test")
    with (
        patch.object(agent, "_start_container"),
        patch.object(agent, "_probe_harness_version", return_value="fixture"),
        patch.object(agent, "_prepare_workspace"),
        patch.object(agent, "_install_openclaw_transcript_shim"),
        patch.object(agent, "_should_enable_image_helper", return_value=False),
        patch("src.agents.opencode.runner.setup_skills"),
        patch("src.agents.opencode.runner.load_skill_documents", return_value=[]),
        patch("src.agents.opencode.runner.run_warmup"),
        patch("src.agents.opencode.runner.snapshot_workspace_state"),
        patch.object(agent, "_run_prompt", side_effect=lambda **_: (output / "agent.log").write_bytes(
            (tmp_path / "agent.log").read_bytes())),
    ):
        result = agent.run_task(spec)
        assert "OPENCODE_FINAL_TRUNCATED" in result.error
        assert read_json(output / "execution_status.json")["status"] == "error"
        task.clear()
        assert agent.run_task(spec).error is None


@pytest.mark.parametrize("fault", ["reasoning", "child", "drift", "late_error", "length", "wrong_message"])
def test_opencode_final_rejects_unverified_source_before_judging(tmp_path, fault):
    source, output, rows = native_run(
        tmp_path, finish="length" if fault == "length" else "stop",
        kind="reasoning" if fault in {"reasoning", "length"} else "text",
        parent="other" if fault == "child" else None,
    )
    log = tmp_path / "agent.log"
    if fault == "late_error":
        log.write_text(log.read_text() + '{"type":"error"}\n')
    elif fault == "drift":
        rows[0]["message"]["content"][0]["text"] = "another task"
    elif fault == "wrong_message":
        log.write_text(log.read_text().replace('"messageID": "m"', '"messageID": "other"'))
    elif fault == "reasoning":
        log.write_text(log.read_text().replace('"reasoning"', '"text"'))
    code = "CLI_OPENCODE_FINAL_TRUNCATED" if fault == "length" else "CLI_OPENCODE_FINAL_UNVERIFIED"
    with pytest.raises(ValueError, match=code):
        scoring_transcript(source, output, rows)
    assert not list(output.iterdir())
