"""Read immutable 3D dataset locks shared by catalog, preflight, and batch creation."""
from __future__ import annotations

from src.e2e.artifacts import inventory
from src.e2e.common import E2EError, digest, file_sha256, inside, read_json

from . import METRIC_PROFILE

SCHEMA = "wildclawbench.web-3d-dataset-lock/v1"


def workspace_digest(path):
    return digest([{key: value for key, value in member.items() if key != "mode"}
                   for member in inventory(path)])


def load_release(repo, entry):
    registration = entry["web_release"]
    lock = read_json(inside(repo, registration["manifest"]))
    tasks = lock.get("tasks")
    if (lock.get("schema_version") != SCHEMA or lock.get("dataset_id") != registration["id"]
            or lock.get("metric_profile") != METRIC_PROFILE or not isinstance(tasks, list) or not tasks
            or lock.get("task_count") != len(tasks)
            or lock.get("dataset_digest") != digest({key: value for key, value in lock.items() if key != "dataset_digest"})):
        raise E2EError("WEB_3D_RELEASE_LOCK_INVALID")
    root = inside(repo, entry["task_root"])
    workspace_root = inside(repo, entry["task_root"].replace("tasks/", "workspace/", 1))
    ids = set()
    for task in tasks:
        task_id = task["task_id"]
        if (task_id in ids or "invalid" in task["tags"] or "draft" in task["tags"]
                or inside(repo, task["task_path"]) != root / task["category"] / (task_id + ".md")
                or inside(repo, task["workspace_path"]) != workspace_root / task["category"] / task_id):
            raise E2EError("WEB_3D_RELEASE_TASK_INVALID: " + task_id)
        ids.add(task_id)
    return lock


def verify_files(repo, task_id, task):
    path = inside(repo, task["task_path"])
    workspace = inside(repo, task["workspace_path"])
    if (not path.is_file() or file_sha256(path) != task["task_sha256"]
            or not (workspace / "exec").is_dir()
            or workspace_digest(workspace) != task["workspace_lock_sha256"]):
        raise E2EError("WEB_3D_RELEASE_SOURCE_DRIFT: " + task_id)
    return path, workspace
