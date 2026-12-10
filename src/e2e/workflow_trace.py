"""Bind WF50 AStudio child logs to the verified original main rollout."""
import json
from pathlib import Path

from .common import file_sha256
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


def capture(primary: Path, candidates, excluded: set[str], *, workflow_mode_verified: bool = False):
    keep = [path for path in candidates if path.name not in excluded]
    main = header(primary)
    if not main:
        return None
    parents, paths = {}, {}
    for path in keep:
        value = header(path)
        if not value:
            continue
        identifier, parent = value
        if identifier in paths:
            return None
        parents[identifier], paths[identifier] = parent, path
    ancestry = belongs_to_thread(main[0], parents)
    if not ancestry:
        return None
    selected = set(paths).intersection(ancestry)
    if main[0] not in selected:
        return None
    complete = len(selected) == len(keep) and (len(selected) > 1 or workflow_mode_verified)
    return {"main_thread_id": main[0], "complete": complete,
            "trajectories": [{"source_name": path.name, "sha256": file_sha256(path)}
                             for path in sorted(paths[identifier] for identifier in selected)]}
