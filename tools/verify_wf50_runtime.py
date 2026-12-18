"""Run the private reference controls in fresh AStudio scoring VMs, without model calls."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import time

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from src import workflow_cli_scoring
from src.e2e.common import atomic_json, file_sha256, read_json
from src.e2e.workflow_bundle import LOCK


def verify(number, args, config):
    private, = (REPO / "workspace/workflow/wf50").glob(f"*/*_task_{number:03d}_*/gt")
    path = args.output / private.parent.name
    path.mkdir(parents=True, exist_ok=False)
    manifest = {"task_id": private.parent.name, "purpose": "reference-only",
                "assets_sha256": file_sha256(LOCK), "contract_sha256": file_sha256(private / "scoring_contract.json")}
    atomic_json(path / "control.json", {**manifest, "template": config["template"], "binding": config["template_binding"]})
    start = time.monotonic()
    print(f"{number}: starting reference control", flush=True)
    try:
        scores = workflow_cli_scoring.score(private.parent, path, config, args.agentcube_config, manifest,
                                            reference_only=True)
        if scores["overall_score"] != 1:
            raise ValueError("WF50_REFERENCE_SCORE_NOT_FULL")
        print(f"{number}: reference passed in {time.monotonic() - start:.1f}s", flush=True)
        return True
    except Exception as error:
        print(f"{number}: {type(error).__name__} {str(error).split(':', 1)[0][:120]}", flush=True)
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=int, choices=range(1, 26), nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--capabilities", type=Path, required=True)
    parser.add_argument("--agentcube-config", type=Path, required=True)
    parser.add_argument("--concurrency", type=int, choices=range(1, 21), default=1)
    parser.add_argument("--timeout", type=int, default=7200)
    args = parser.parse_args()
    profile, = [p for p in read_json(args.capabilities)["profiles"] if p["harness"] == "astronstudio" and p["enabled"]]
    config = {"harness": "astudio", "transport": "agentcube-desktop", "timeout_seconds": args.timeout,
              "template": profile["template"], "model": "deepseek-v4.1-flash", "reasoning_effort": "high",
              "template_binding": {"namespace": profile["template_namespace"], "profile_id": profile["id"],
                                   "image_digest": profile["image_digest"], "waa_revision": profile["controller_revision"]}}
    with ThreadPoolExecutor(max_workers=args.concurrency) as workers:
        passed = list(workers.map(lambda number: verify(number, args, config), dict.fromkeys(args.cases)))
    return 0 if all(passed) else 1


if __name__ == "__main__":
    sys.exit(main())
