"""Read-only verification of a retained Claude Code execution."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.cli_native_terminal import prove_terminal
from src.e2e.common import E2EError


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--task-id", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(prove_terminal(args.output, args.task_id), ensure_ascii=False))
    except (OSError, KeyError, E2EError, ValueError) as exc:
        token = str(exc) if str(exc).startswith("CLI_NATIVE_TERMINAL_") else "CLI_NATIVE_TERMINAL_EVIDENCE_INVALID"
        print(json.dumps({"error": token}))
        sys.exit(2)
