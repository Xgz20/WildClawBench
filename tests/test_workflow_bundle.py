import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path
import zipfile

import pytest

from src.e2e import workflow_bundle as bundles
from src.e2e import workflow_windows_runtime as guest
from src.e2e import workspace_links
from src.e2e.common import E2EError
from src.workflow_cli_scoring import read_windows_scores


ROOT = Path(__file__).resolve().parents[1]
WF50 = ROOT / "workspace/workflow/wf50"


def case(number):
    private, = WF50.glob(f"*/*_task_{number:03d}_*/gt")
    return private


def test_original_materials_are_covered_without_rewriting_the_task():
    lock = bundles.read_json(bundles.LOCK)
    for n in range(1, 51):
        private = case(n)
        spec = bundles._private_spec(lock, private)
        if n > 25:
            assert spec is None
            continue
        pinned = bundles.read_json(private / "windows-runtime.json")
        assert pinned["python_requirement"] == ("3.12.7" if n in (17, 18) else "3.11.18")
        assert pinned["python_requirement"] in spec["python"]
        assert len(spec["files"]) == len(pinned["dependency_versions"]) + 1
        assert spec["source_id"] == bundles.read_json(private / "score-contract.json")["source_id"]


def fake_cache(monkeypatch, tmp_path, number=5):
    lock = bundles.read_json(bundles.LOCK)
    cache = tmp_path / "cache"
    cache.mkdir()
    monkeypatch.setenv(bundles.ROOT_ENV, str(cache))
    for entry in [*lock["python"].values(), *lock["wheels"].values()]:
        entry["sha256"] = hashlib.sha256(entry["file"].encode()).hexdigest()
    monkeypatch.setattr(bundles, "LOCK", tmp_path / "lock.json")
    bundles.atomic_json(bundles.LOCK, lock)
    spec = bundles._private_spec(lock, case(number))
    for filename in spec["files"]:
        (cache / filename).write_text(filename)
    return cache, spec


def test_staging_cli_and_desktop_send_identical_minimal_verified_artifacts(tmp_path, monkeypatch):
    _, spec = fake_cache(monkeypatch, tmp_path)
    private = case(5)
    key = private.parent.name
    archive = tmp_path / "private.zip"
    with zipfile.ZipFile(archive, "w") as package:
        for file in ("score-contract.json", "windows-runtime.json", "scoring_contract.json"):
            package.write(private / file, f"frozen/score/tasks/{key}/private-scoring/gt/{file}")
    for name in ("cli", "desktop"):
        tooling = tmp_path / name
        tooling.mkdir()
        kwargs = {"private": private} if name == "cli" else {"archive": archive, "task_id": key}
        assert bundles.stage(tooling, **kwargs)
        bundle = tooling / "wf50-runtime"
        assert guest._verify(bundle, private) == spec
        assert {p.name for p in bundle.iterdir()} == {"manifest.json", *spec["files"]}
        (bundle / spec["python"]).write_text("corrupt")
        with pytest.raises(ValueError, match="WF50_OFFLINE_ASSET_DRIFT"):
            guest._verify(bundle, private)
    with pytest.raises(E2EError, match="WF50_PRIVATE_CONTRACT_MISSING"):
        bundles.stage(tmp_path, archive=archive, task_id=case(17).parent.name)


def test_readiness_checks_only_selected_cases_and_refuses_missing_or_corrupt_wheels(tmp_path, monkeypatch):
    cache, spec = fake_cache(monkeypatch, tmp_path)
    tasks = [case(n).parent.name for n in (5, 26)]
    assert bundles.readiness(ROOT, tasks)["code_cases"] == 1
    assert bundles.readiness(ROOT, tasks[1:])["mode"] == "stdlib"
    assert not bundles.stage(tmp_path, private=case(26))
    with pytest.raises(E2EError, match="WF50_OFFLINE_ASSET_MISSING"):
        bundles.readiness(ROOT, [case(18).parent.name])
    with pytest.raises(E2EError, match="WF50_CASE_NOT_FOUND"):
        bundles.readiness(ROOT, ["../outside"])
    (cache / spec["python"]).write_bytes(b"wrong")
    with pytest.raises(E2EError, match="WF50_OFFLINE_ASSET_DRIFT"):
        bundles.readiness(ROOT, tasks)
    with pytest.raises(E2EError, match="WF50_OFFLINE_ASSET_DRIFT"):
        bundles.stage(tmp_path, private=case(5))


def test_legacy_registry_and_private_binding_are_preserved(tmp_path, monkeypatch):
    monkeypatch.delenv(bundles.ROOT_ENV, raising=False)
    monkeypatch.setattr(bundles, "cache_root", lambda: tmp_path / "absent")
    assert not bundles.stage(tmp_path, private=case(5))
    assert bundles.readiness(ROOT, [case(5).parent.name])["mode"] == "registry"
    lock = bundles.read_json(bundles.LOCK)
    with pytest.raises(E2EError, match="WF50_RUNTIME_CONTRACT_DRIFT"):
        bundles.select(lock, (case(5) / "windows-runtime.json").read_bytes(),
                       (case(17) / "scoring_contract.json").read_bytes())


def test_public_requirements_are_independently_pinned_and_isolated(tmp_path, monkeypatch):
    for n in range(1, 26):
        task = case(n).parent
        req = (task / "exec/requirements-windows.txt").read_bytes()
        spec = bundles.public_spec(task.name, req)
        assert len(spec["dependency_versions"]) == len(req.splitlines())
        assert spec["python_requirement"] == ("3.12.7" if n in (17, 18) else "3.11.18")
        with pytest.raises(E2EError, match="WF50_PUBLIC_REQUIREMENTS_DRIFT"):
            bundles.public_spec(task.name, req + b"custom==1")
    fake_cache(monkeypatch, tmp_path, 18)
    task = case(18).parent
    spec = bundles.stage_public(tmp_path, task.name, (task / "exec/requirements-windows.txt").read_bytes())
    assert set(spec) == {"python_requirement", "requirements_sha256", "dependency_versions", "python", "files"}
    assert {p.name for p in (tmp_path / "packages").iterdir()} == {"manifest.json", *spec["files"]}
    assert not (tmp_path / "workflow_windows_runtime.py").exists()
    assert not list(tmp_path.rglob("sitecustomize.py"))
    assert not list(tmp_path.rglob("gt"))


def test_snapshot_only_excludes_provisioned_top_level_venv(tmp_path):
    root = tmp_path / "source"
    for name in [".venv/Scripts/python.exe", "results/project/.venv/config", "results/project/output.json"]:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"test")
    assert any(x["path"] == ".venv/Scripts/python.exe" for x in workspace_links.entries(root))
    destination = tmp_path / "result"
    info = workspace_links.snapshot(root, destination, tmp_path / "receipt.json", {}, exclude_wf50_venv=True)
    assert info["excluded_directories"] == [".venv"]
    assert not (destination / ".venv").exists()
    assert (destination / "results/project/.venv/config").is_file()
    assert (destination / "results/project/output.json").is_file()


def test_reference_grade_is_never_accepted_as_a_candidate_result(tmp_path):
    receipt = tmp_path / "result.json"
    for reference, status in ((False, "graded"), (True, "reference_passed")):
        receipt.write_text(json.dumps({"status": status, "scores": {"overall_score": 1}}))
        assert read_windows_scores(receipt, reference_only=reference)["overall_score"] == 1
        with pytest.raises(ValueError):
            read_windows_scores(receipt, reference_only=not reference)


def test_reject_unbound_startup_module(tmp_path, monkeypatch):
    fake_cache(monkeypatch, tmp_path)
    private = tmp_path / "gt"
    shutil.copytree(case(5), private)
    bundles.stage(tmp_path, private=private)
    (private / "runtime-additions").mkdir()
    (private / "runtime-additions/sitecustomize.py").write_text("# unbound")
    with pytest.raises(ValueError, match="WF50_UNBOUND_RUNTIME_ADDITION"):
        guest._verify(tmp_path / "wf50-runtime", private)


@pytest.mark.parametrize("success,denominator,error", [
    (True, 564, None),
    (False, 564, "WF50_REFERENCE_CALIBRATION_FAILED"),
    (True, 560, "WF50_REFERENCE_DENOMINATOR_MISMATCH"),
])
def test_reference_preserves_frozen_denominator_and_requires_full_pass(tmp_path, monkeypatch, success, denominator, error):
    private = case(5)
    root = tmp_path / "ref"
    python = tmp_path / "check/Scripts/python.exe"
    python.parent.mkdir(parents=True)
    lock = bundles.read_json(private / "windows-runtime.json")

    def fake_test(cmd, **kwargs):
        assert "--calibrate" not in cmd
        assert kwargs["env"]["PIP_NO_INDEX"] == "1"
        assert "AGENTCUBE_AUTH_TOKEN" not in kwargs["env"]
        assert (python.parent.parent / "windows-runtime.json").read_bytes() == (private / "windows-runtime.json").read_bytes()
        bundles.atomic_json(root / "evidence/outcome.json", {
            "scores": {"overall_score": 1}, "full_success": success,
            "diagnostics": {"windows_applicable_denominator": denominator},
        })
        return subprocess.CompletedProcess(cmd, 0, stdout=b"", stderr=b"")

    monkeypatch.setattr(guest.subprocess, "run", fake_test)
    args = (private, python, root, lock, time.monotonic() + 30, {})
    if error:
        with pytest.raises(ValueError, match=error):
            guest._calibrate(*args)
    else:
        assert guest._calibrate(*args)["overall_score"] == 1


@pytest.mark.parametrize("rules", [True, False])
def test_desktop_workflow_is_always_rules_only(tmp_path, monkeypatch, rules):
    from unittest.mock import Mock
    from src.e2e import desktop_scoring as desktop

    driver = object.__new__(desktop.ScoringDriver)
    driver.batch = tmp_path
    driver.staging = tmp_path
    lock = {"name": "score-general-e2e", "version": "test", "inventory_sha256": "a" * 64,
            "workflow_rules_only": True}
    driver.task = {"input_root": "input", "skill_lock": lock}
    (tmp_path / "input/execution").mkdir(parents=True)
    driver.stop = Mock()
    driver.stop.remaining.return_value = 200
    driver.checkpoint = Mock()
    driver._phase = Mock()
    driver._upload_workspace = Mock()
    driver.client = Mock()
    driver.client.windows_execute.return_value = {"output": json.dumps({**lock, "status": "installed", "rules_only": rules})}
    monkeypatch.setattr(desktop, "prepare_runtime", Mock(side_effect=AssertionError("credential injection")))
    driver._prepare_runtime("session")
    with pytest.raises(desktop.RulesReady if rules else E2EError) as error:
        driver._upload("session")
    if not rules:
        assert str(error.value) == "WF50_RULES_ONLY_REQUIRED"
    driver._upload_workspace.assert_called_once_with("session", tmp_path / "input/execution")
    driver.client.upload.assert_not_called()
