from pathlib import Path
import re

import pytest

from src.case_catalog import dataset_entry, document, index
from src.e2e.common import E2EError
from src.e2e.protocol import resolve
from src.wildclawbench_web3d.releases import load_release, verify_files

REPO = Path(__file__).resolve().parents[1]
REGULAR = [42, 43, 45, 46, 48, 50, 54, 55, 59, 60, 61, 64, 66, 68, 72, 74, 76, 77, 79, 80, 81,
           83, 85, 86, 89, 90, 92, 95, 97, 100, 101, 103, 105, 108, 109, 110, 115, 116, 118, 120,
           121, 127, 128, 130, 131, 132, 137, 138, 139, 140]
RSI = [41, 44, 47, 49, 51, 52, 53, 56, 57, 58, 62, 63, 65, 67, 69, 70, 71, 73, 75, 78, 82, 84, 87,
       88, 91, 93, 94, 96, 98, 99, 102, 104, 106, 107, 111, 112, 113, 114, 117, 119, 122, 123, 124,
       125, 126, 129, 133, 134, 135, 136]


def number(task_id):
    return int(re.search(r"_task_(\d{3})_", task_id).group(1))


def plan(library_dataset, **selection):
    return {"selection": {"scenario": "web", "library_dataset": library_dataset, **selection},
            "units": [{"harness": "astronstudio", "model": "spark-x2.6", "reasoning_effort": "high"}]}


@pytest.mark.parametrize("dataset,release,first,sources", [
    ("web-3d-modeling", "web-3d-regular50-v1", 1, REGULAR),
    ("web-3d-modeling-rsi", "web-3d-rsi50-v1", 51, RSI),
])
def test_frozen_3d_catalog_and_execution_use_the_same_order(dataset, release, first, sources):
    lock = load_release(REPO, dataset_entry(REPO, dataset))
    locked = lock["tasks"]
    assert [number(task["source_task_id"]) for task in locked] == sources
    assert [number(task["task_id"]) for task in locked] == list(range(first, first + 50))
    lock_ids = [task["task_id"] for task in locked]
    default, explicit = (index(REPO, dataset, version)["datasets"][0] for version in (None, release))
    assert default == explicit and default["frozen_only"] is True
    assert default["modes"] == ["e2e"]
    assert [task["task_id"] for task in default["cases"]] == lock_ids
    normalized, cases, *_ = resolve(REPO, plan(dataset))
    assert normalized["selection"]["dataset"] == release
    assert [task["task_id"] for task in cases] == lock_ids
    assert all(task["dataset"] == {"id": release, "digest": lock["dataset_digest"]} for task in cases)
    assert locked[0]["name"] in document(REPO, dataset, lock_ids[0], release)["content"]


def test_rsi_scope_rejects_regular_cases_and_wrong_release():
    regular = load_release(REPO, dataset_entry(REPO, "web-3d-modeling"))
    with pytest.raises(E2EError, match="TASK_IDS_UNKNOWN"):
        resolve(REPO, plan("web-3d-modeling-rsi", task_ids=[regular["tasks"][0]["task_id"]]))
    with pytest.raises(E2EError, match="CASE_LIBRARY_RELEASE_UNKNOWN"):
        resolve(REPO, plan("web-3d-modeling-rsi", dataset=regular["dataset_id"]))


def test_web_3d_release_protects_task_and_private_workspace(tmp_path):
    dataset = "web-3d-modeling"
    entry = dataset_entry(REPO, dataset)
    lock = load_release(REPO, entry)
    task = lock["tasks"][0]
    for path in (entry["web_release"]["manifest"], task["task_path"],
                 task["workspace_path"] + "/exec/.gitkeep", "datasets/case-library.yaml"):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((REPO / path).read_bytes())
    assert verify_files(tmp_path, task["task_id"], task)
    source = tmp_path / task["task_path"]
    source.write_text(source.read_text() + "\n额外内容")
    with pytest.raises(E2EError, match="WEB_3D_RELEASE_SOURCE_DRIFT"):
        document(tmp_path, dataset, task["task_id"])
    source.write_bytes((REPO / task["task_path"]).read_bytes())
    evaluation = tmp_path / task["workspace_path"] / "eval"
    evaluation.mkdir()
    (evaluation / "extra.txt").write_text("unfrozen reference")
    with pytest.raises(E2EError, match="WEB_3D_RELEASE_SOURCE_DRIFT"):
        document(tmp_path, dataset, task["task_id"])
