"""Bind WF50 AStudio child logs to the verified original main rollout."""
import json
from pathlib import Path
import shutil

from .common import E2EError, atomic_json, file_sha256, inside
from .prompt_transport import verify_astudio_prompt
from .trace import _rollout_rows, windows_equal
from src.workflow_report import belongs_to_thread


def header(path: Path):
    try:
        with path.open(encoding="utf-8-sig") as source:
            for _ in range(16):
                line = source.readline(256 * 1024 + 1)
                if not line or len(line) > 256 * 1024:
                    return None
                event = json.loads(line)
                if isinstance(event, dict) and event.get("type") == "session_meta":
                    value = event.get("payload")
                    if isinstance(value, dict) and isinstance(value.get("id"), str) and value["id"]:
                        parent = value.get("parent_thread_id")
                        if parent is None or isinstance(parent, str):
                            return value["id"], parent
                    return None
    except (OSError, UnicodeError, ValueError):
        pass
    return None


def capture(primary: Path, candidates, excluded: set[str]):
    keep = [path for path in candidates if path.name not in excluded]
    main = header(primary)
    if not main:
        return None
    parents, paths = {}, []
    for path in keep:
        value = header(path)
        if not value:
            continue
        identifier, parent = value
        if identifier in parents and parents[identifier] != parent:
            return None
        parents[identifier] = parent
        paths.append((identifier, path))
    ancestry = belongs_to_thread(main[0], parents)
    if not ancestry:
        return None
    selected = [path for identifier, path in paths if identifier in ancestry]
    if primary not in selected:
        return None
    # An inventoried, bound main session can be the only session on a
    # baseline run. An unrelated or unreadable rollout prevents proving zero.
    complete = len(selected) == len(keep)
    return {"main_thread_id": main[0], "complete": complete,
            "trajectories": [{"source_name": path.name, "sha256": file_sha256(path)}
                             for path in sorted(selected)]}


def interrupted_capture(paths, prompt, guest_cwd):
    """Bind an interrupted turn for observations only. Never certify a terminal or a zero."""
    matched = []
    for path in paths:
        session = header(path)
        if not session or session[1]:
            continue
        try:
            rows = [item for _, item in _rollout_rows(path.read_bytes())]
            headers = [item["payload"] for item in rows if item["type"] == "session_meta"]
            contexts = [item["payload"] for item in rows if item["type"] == "turn_context"]
            users = [item["payload"] for item in rows if item["type"] == "event_msg"
                     and item["payload"].get("type") == "user_message"]
            if len(headers) != 1 or len(users) != 1 or not contexts:
                continue
            turn = contexts[0].get("turn_id")
            if (not turn or users[0].get("turn_id", turn) != turn
                    or any(context.get("turn_id") != turn for context in contexts)
                    or any(not isinstance(item.get("cwd"), str) or not windows_equal(item["cwd"], guest_cwd)
                           for item in headers + contexts)):
                continue
            verify_astudio_prompt(users[0].get("message"), prompt)
            matched.append(path)
        except (E2EError, OSError, KeyError, ValueError):
            continue
    if len(matched) == 1 and (bound := capture(matched[0], paths, set())):
        return {**bound, "complete": False}
    return None


def archive(staging, directory, observation, attempt_id):
    trajectories = []
    for member in observation["trajectories"]:
        name = Path(member["source_name"]).name
        origin = inside(staging, (directory / name).as_posix())
        if file_sha256(origin) != member["sha256"]:
            raise E2EError("WF50_NATIVE_TRAJECTORY_DRIFT")
        relative = "trace/workflow-native/" + name
        destination = inside(staging, relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, destination)
        trajectories.append({"path": relative, "sha256": member["sha256"]})
    atomic_json(staging / "metadata/workflow-evidence.json", {
        "attempt_id": attempt_id, "main_thread_id": observation["main_thread_id"],
        "complete": observation["complete"], "trajectories": trajectories,
    })
