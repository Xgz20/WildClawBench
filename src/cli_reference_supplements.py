"""Reviewed evaluator references for compatible regrading of frozen CLI tasks."""
import hashlib
from pathlib import Path

from .e2e.common import atomic_json, file_sha256, read_json


# Bind the supplement to the original rubric, rule and reference index, not to
# a particular run or scoring group. New dataset revisions carry their own GT.
PROFILES = {
    "01_Information_Search_Organization_task_004_luxun_national_character_source_comparison": {
        "rubric_sha256": "af86326d4b00f6f4591f6bd223fb3bccce1784de897819cceef8813e57db0da0",
        "rule_sha256": "779832ce9c7af2bf7f472540200ec325361daaa7e792af451ae4378600fb4140",
        "reference_index_sha256": "d065a0e77e3009dabf0f9ee617b791182eb2943ddfb1d50bd3ad82c79c4985c8",
        "path": "workspace/general/work/01_Information_Search_Organization/01_Information_Search_Organization_task_004_luxun_national_character_source_comparison/gt/source_evidence/R7-scholar-claim-references.md",
        "sha256": "4dccd56912a143e907c4b06ac074cea0f90675f9f8dc4e08105e16148cd5bf87",
    },
}


def resolve(source, task):
    profile = PROFILES.get(task.get("task_id"))
    if profile is None:
        return None
    index = source / "workspace/gt/reference_sources.json"
    if (not index.is_file() or index.is_symlink() or file_sha256(index) != profile["reference_index_sha256"]
            or hashlib.sha256(task["llm_judge_rubric"].encode()).hexdigest() != profile["rubric_sha256"]
            or hashlib.sha256(task["automated_checks"].encode()).hexdigest() != profile["rule_sha256"]):
        return None
    file = Path(__file__).resolve().parents[1] / profile["path"]
    if not file.is_file() or file.is_symlink():
        raise ValueError("CLI_REFERENCE_SUPPLEMENT_MISSING")
    content = file.read_bytes()
    if hashlib.sha256(content).hexdigest() != profile["sha256"]:
        raise ValueError("CLI_REFERENCE_SUPPLEMENT_DRIFT")
    return profile, content


def publish(archive, supplement, source_manifest_sha256):
    from .utils.cli_judge_evidence import SCHEMA, _pages

    profile, content = supplement
    index_file = archive / "index.json"
    if archive.is_symlink() or index_file.is_symlink() or not index_file.is_file():
        raise ValueError("CLI_REFERENCE_SUPPLEMENT_EVIDENCE_MISSING")
    index = read_json(index_file)
    if index.get("schema") != SCHEMA or (archive / "reference-supplement").exists():
        raise ValueError("CLI_REFERENCE_SUPPLEMENT_EVIDENCE_INVALID")
    name = Path(profile["path"]).name
    role = "evaluator_reference_not_agent_output"
    index["files"].append({
        "path": f"reference-supplement/{name}", "role": role, "status": "complete",
        "format": "original_utf8", "source_sha256": profile["sha256"],
        **_pages(archive, "reference-supplement", content.decode("utf-8")),
    })
    atomic_json(index_file, index)
    return {
        "schema": "wildclawbench.cli-reference-supplement/v1",
        "file": name, "role": role, "sha256": profile["sha256"],
        "source_manifest_sha256": source_manifest_sha256,
    }
