"""WorkBuddy's untrimmed Windows project trace bound to one controller run."""

from pathlib import Path
import json, subprocess, re
from .common import E2EError


def normalize_workbuddy(
    path: Path,
    *,
    identity,
    prompt,
    guest_cwd,
    requested_model,
    requested_effort=None,
    report,
    product_report=None,
    diagnostics=None,
    requested_max_mode=False,
    child_paths=(),
    delivery_review=False,
):
    module = (
        Path(__file__).resolve().parents[2]
        / "tools/report/e2e-shared/general-resource-supplements/agentcube-workbuddy-binding.mjs"
    )
    value = {
        "identity": identity,
        "delivery_review": delivery_review,
        "prompt": prompt,
        "guest_cwd": guest_cwd,
        "requested_model": requested_model,
        "requested_effort": requested_effort,
        "requested_max_mode": requested_max_mode,
        "report": report,
        "product_report": product_report,
        "diagnostics": diagnostics,
        "raw_name": path.name,
        "child_paths": [str(path) for path in child_paths],
    }
    script = """import {readFileSync} from 'node:fs';
import {basename} from 'node:path';
import {pathToFileURL} from 'node:url';
const m = await import(pathToFileURL(process.argv[1]).href);
const request = JSON.parse(readFileSync(0, 'utf8'));
const primary = readFileSync(process.argv[2]);
const binding = request.delivery_review
  ? m.reviewWorkBuddyDelivery(primary, request) : m.analyzeWorkBuddy(primary, request);
if (request.child_paths.length) {
  const sources = request.child_paths.map(path => ({name: basename(path), bytes: readFileSync(path)}));
  binding.linked_children = m.bindAgentCubeWorkBuddyChildren(primary, binding, sources);
}
console.log(JSON.stringify(binding));"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script, str(module), str(path)],
        input=json.dumps(value),
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode:
        raise E2EError(
            "WORKBUDDY_NATIVE_BINDING_REJECTED: "
            + (
                re.search(r"WORKBUDDY_[A-Z0-9_]+", result.stderr).group(0)
                if re.search(r"WORKBUDDY_[A-Z0-9_]+", result.stderr)
                else "NATIVE_PARSE_FAILED"
            )
        )
    binding = json.loads(result.stdout)
    # A bound user event and terminal are on the same native clock. No orchestration fallback.
    timing = binding["native_resources"]["metrics"]["timing"]
    native = timing["duration_seconds"]
    if native["status"] == "observed" and native["basis"] == "native bound user record to native terminal; excludes scoring":
        timing["agent_duration_seconds"] = dict(native)
        timing["duration_seconds"] = {"value": None, "status": "unavailable", "basis": "controller duration not collected"}
    return binding
