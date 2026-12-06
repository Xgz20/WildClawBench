"""Verify an existing Claude Code terminal response against frozen execution evidence."""
from pathlib import Path

from .agents.claudecode.transcript import replay_frozen_final
from .cli_scoring_inputs import read_scoring_transcript
from .e2e.artifacts import inventory
from .e2e.common import file_sha256, read_json


RECEIPT_NAME = "native-terminal-recovery.json"
SCHEMA = "wildclawbench.cli-native-terminal-recovery/v1"


def prove_terminal(output, task_id):
    output = Path(output).resolve()
    frozen = output / "scoring-input"
    status_path = output / "execution_status.json"
    native = output / "claude_code_log/chat.json"
    manifest = frozen / "manifest.json"
    transcript = frozen / "transcript.jsonl"
    paths = (status_path, native, manifest, transcript)
    if any(path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(output) for path in paths):
        raise ValueError("CLI_NATIVE_TERMINAL_EVIDENCE_MISSING")
    before = {path: file_sha256(path) for path in paths}
    status = read_json(status_path)
    runtime_task = status.get("task_id")
    if (not isinstance(runtime_task, str) or not runtime_task.endswith("_" + output.name)
            or status.get("harness") != "claudecode"
            or status.get("status") != "timed_out" or status.get("timed_out") is not True
            or status.get("failure_stage") != "claudecode_running"):
        raise ValueError("CLI_NATIVE_TERMINAL_WRONG_EXECUTION_STATE")
    from .cli_scoring import input_inventory

    bundle = read_json(manifest)
    if (bundle.get("schema") != "wildclawbench.cli-scoring-input/v1"
            or [item for item in input_inventory(frozen) if item["path"] != manifest.name] != bundle.get("files")
            or read_json(frozen / "task.json").get("task_id") != task_id):
        raise ValueError("CLI_NATIVE_TERMINAL_FROZEN_INPUT_DRIFT")
    normalized = replay_frozen_final(native, read_scoring_transcript(transcript))
    if not normalized:
        raise ValueError("CLI_NATIVE_TERMINAL_UNBOUND")
    original = output / "task_output/workspace/results"
    frozen_results = frozen / "workspace/results"
    if any(path.is_symlink() or not path.is_dir() or not path.resolve().is_relative_to(output)
           for path in (original, frozen_results)):
        raise ValueError("CLI_NATIVE_TERMINAL_DELIVERABLES_MISSING")
    def deliverables(root):
        return [{k: entry[k] for k in ("path", "size", "sha256")} for entry in inventory(root)
                if entry["kind"] == "file" and entry["size"] > 0]

    files = deliverables(frozen_results)
    if not files or files != deliverables(original):
        raise ValueError("CLI_NATIVE_TERMINAL_DELIVERABLES_DRIFT")
    if any(file_sha256(path) != sha for path, sha in before.items()):
        raise ValueError("CLI_NATIVE_TERMINAL_EVIDENCE_DRIFT")
    return {"schema": SCHEMA, "task_id": task_id, "runtime_task_id": runtime_task, "harness": "claudecode",
            "execution_status_sha256": before[status_path], "native_trace_sha256": before[native],
            "source_manifest_sha256": before[manifest], "frozen_transcript_sha256": before[transcript],
            "files": files}
