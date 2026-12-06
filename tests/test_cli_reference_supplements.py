import json
from pathlib import Path
import runpy

import pytest

from eval_general_e2e.datasets.bundle import (
    compile_dataset, dataset_manifest_path, load_manifest_lock,
    GENERAL70_V6_DEFINITION, GENERAL70_V7_DEFINITION,
)
from src import cli_reference_supplements as supplements
from src.e2e.common import atomic_json, digest
from src.utils.cli_judge_evidence import SCHEMA


ROOT = Path(__file__).resolve().parents[1]
TASK = "01_Information_Search_Organization_task_004_luxun_national_character_source_comparison"
FILENAME = "R7-scholar-claim-references.md"


@pytest.fixture(scope="module")
def releases():
    return tuple(compile_dataset(ROOT, definition=definition)
                 for definition in (GENERAL70_V6_DEFINITION, GENERAL70_V7_DEFINITION))


def test_004_reference_release_preserves_original_execution_and_other_tasks(releases):
    (baseline, old_members), (revised, members) = releases
    assert baseline == load_manifest_lock(dataset_manifest_path("general-custom70-v6"))
    assert revised == load_manifest_lock(dataset_manifest_path("general-custom70-v7"))
    assert [old["task_id"] for old, new in zip(baseline["tasks"], revised["tasks"], strict=True)
            if old != new] == [TASK]
    old, new = (next(task for task in manifest["tasks"] if task["task_id"] == TASK)
                for manifest in (baseline, revised))
    for field in ("prompt_sha256", "execution_contract_sha256", "workspace_exec_sha256"):
        assert new["digests"][field] == old["digests"][field]
    assert new["grading_weights"] == old["grading_weights"]
    [reference] = [member for member in members if member.path.endswith("/" + FILENAME)]
    assert reference.path == f"tasks/{TASK}/private-scoring/gt/source_evidence/{FILENAME}"
    assert not any(member.path.endswith(FILENAME) for member in old_members)
    source = ROOT / "workspace/general/work/01_Information_Search_Organization/01_Information_Search_Organization_task_004_luxun_national_character_source_comparison/gt/source_evidence/R7-scholar-claim-references.md"
    assert reference.data == source.read_bytes()


def test_historical_regrade_binds_original_reference_and_exports_citable_pages(releases, tmp_path):
    (_, old_members), _ = releases
    paths = {member.path: member.data for member in old_members}
    source_prefix = f"tasks/{TASK}/private-scoring"
    task = json.loads(paths[f"{source_prefix}/contract.json"])
    reference = tmp_path / "workspace/gt/reference_sources.json"
    reference.parent.mkdir(parents=True)
    reference.write_bytes(paths[f"{source_prefix}/gt/reference_sources.json"])
    original_inventory = tuple(tmp_path.rglob("*"))
    original_bytes = reference.read_bytes()
    selected = supplements.resolve(tmp_path, task)
    assert selected is not None
    assert supplements.resolve(tmp_path, {**task, "automated_checks": "modified"}) is None
    assert tuple(tmp_path.rglob("*")) == original_inventory
    archive = tmp_path / "score-job/full-evidence"
    index = archive / "index.json"
    atomic_json(index, {"schema": SCHEMA, "files": [], "transcript": {"status": "complete"}})
    input_sha = digest({"input": "frozen fixture"})
    receipt = supplements.publish(archive, selected, input_sha)
    assert receipt["source_manifest_sha256"] == input_sha
    [descriptor] = json.loads(index.read_bytes())["files"]
    assert descriptor["role"] == "evaluator_reference_not_agent_output"
    assert descriptor["source_sha256"] == receipt["sha256"]
    assert b"".join((archive / page["path"]).read_bytes() for page in descriptor["pages"]) == selected[1]
    assert reference.read_bytes() == original_bytes


def test_revised_rules_export_the_verified_private_reference(releases, tmp_path):
    _, (_, members) = releases
    prefix = f"tasks/{TASK}/private-scoring/"
    data = {member.path.removeprefix(prefix): member.data for member in members
            if member.kind == "file" and member.path.startswith(prefix)}
    for relative, payload in data.items():
        if relative.startswith("gt/"):
            path = tmp_path / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
    task = json.loads(data["contract.json"])
    evaluator = {}
    exec(compile(task["automated_checks"], TASK, "exec"), evaluator)
    transcript = [{"role": "assistant", "channel": "final", "content": "https://example.com/source"}]
    assert evaluator["grade"](transcript, str(tmp_path))["overall_score"] == 1.0
    assert (tmp_path / f"evaluator_evidence/source_evidence/{FILENAME}").read_bytes() == data[
        f"gt/source_evidence/{FILENAME}"]
    assert supplements.resolve(tmp_path, task) is None


def test_reference_only_release_carries_forward_exact_v6_evidence_globs(releases):
    _, (manifest, members) = releases
    contracts = {member.path: json.loads(member.data) for member in members
                 if member.path.endswith("/private-scoring/contract.json")}
    scripts = ROOT / "tools/report/skills/general-e2e"
    for skill in ("score-general-e2e", "orchestrate-general-e2e"):
        globs = runpy.run_path(str(scripts / skill / "scripts/generated_evidence_globs.py"))
        profiles = globs["registry"](manifest["dataset_id"])
        assert len(profiles) == 4
        for profile in profiles:
            task = next(row for row in manifest["tasks"] if row["task_id"] == profile["task_id"])
            contract = contracts[task["bundle"]["scoring_contract_path"]]
            attempt = {
                "identity": {"task_id": task["task_id"]},
                "digests": {"contract_sha256": task["digests"]["scoring_contract_sha256"]},
                "dataset": {"id": manifest["dataset_id"], "digest": manifest["dataset_digest"]},
            }
            assert globs["policy"](attempt, contract) == profile
            attempt["dataset"]["digest"] = "0" * 64
            assert globs["policy"](attempt, contract) is None
