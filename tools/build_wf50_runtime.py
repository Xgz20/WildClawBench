"""Download or verify the pinned WF50 Windows scoring artifacts on the host."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

import requests

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from src.e2e.common import file_sha256, read_json
from src.e2e.workflow_bundle import LOCK, cache_root, select


def fetch(item, output, check_only):
    target = output / item["file"]
    if target.is_file() and not target.is_symlink() and file_sha256(target) == item["sha256"]:
        return
    if check_only:
        raise ValueError("Missing or invalid: " + target.name)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        path = Path(tmp) / target.name
        for n in range(3):
            try:
                with requests.get(item["url"], stream=True, timeout=(15, 120)) as response:
                    response.raise_for_status()
                    with path.open("wb") as out:
                        shutil.copyfileobj(response.raw, out, length=1024 * 1024)
                if file_sha256(path) != item["sha256"]:
                    raise ValueError("Digest mismatch: " + target.name)
                os.replace(path, target)
                return
            except (OSError, requests.RequestException, ValueError):
                if n == 2:
                    raise
                time.sleep(2 ** n)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=cache_root())
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--cases", type=int, nargs="+", help="WF50 numbers, default all code cases")
    args = parser.parse_args()
    lock = read_json(LOCK)
    selected, found = set(), set()
    for private in (REPO / "workspace/workflow/wf50").glob("*/*/gt"):
        if read_json(private / "score-contract.json")["family"] == "WorkflowArena":
            continue
        number = int(private.parent.name.split("_task_")[1].split("_")[0])
        if args.cases and number not in args.cases:
            continue
        spec = select(lock, (private / "windows-runtime.json").read_bytes(),
                      (private / "scoring_contract.json").read_bytes())
        selected.update(spec["files"])
        found.add(number)
    if not found or (args.cases and set(args.cases) != found) or (not args.cases and len(found) != len(lock["cases"])):
        parser.error("Expected WF50 code cases 1–25 and their complete private contracts")
    if not args.check_only:
        args.output.mkdir(parents=True, exist_ok=True)
    assets = [item for item in [*lock["python"].values(), *lock["wheels"].values()] if item["file"] in selected]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda item: fetch(item, args.output, args.check_only), assets))
    print(f"Verified {len(found)} cases, {len(assets)} artifacts at {args.output}")


if __name__ == "__main__":
    main()
