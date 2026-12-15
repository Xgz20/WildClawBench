"""Restore frozen directory shape and permissions after Windows collection."""
import re
import stat

from .artifacts import _protect, inventory
from .common import E2EError, digest, file_sha256, inside, read_json, relative_path


def _missing_candidate_directories(attempt, manifest, before, frozen_artifact):
    """Use the controller's sealed inventory to restore directory-only ZIP omissions."""
    paths = manifest["paths"]
    if "candidate_artifact" not in paths:
        return []
    if (paths.get("candidate_original") != "candidate-original/workspace"
            or paths["candidate_artifact"] != "candidate-original/candidate-artifact.json"):
        raise E2EError("DESKTOP_SCORING_CANONICAL_COPY_INVALID")
    artifact = inside(attempt, paths["candidate_artifact"])
    expected_hash = manifest["digests"]["candidate_artifact_sha256"]
    if (file_sha256(artifact) != expected_hash
            or frozen_artifact is not None and file_sha256(frozen_artifact) != expected_hash):
        raise E2EError("DESKTOP_SCORING_CANDIDATE_ARTIFACT_DRIFT")
    entries = read_json(artifact).get("entries")
    if not isinstance(entries, list):
        raise E2EError("DESKTOP_SCORING_CANDIDATE_INVENTORY_INVALID")
    prefix = paths["candidate_original"] + "/"
    observed = {row["path"][len(prefix):]: row for row in before if row["path"].startswith(prefix)}
    workspace = inside(attempt, paths["candidate_original"])
    missing = [] if workspace.is_dir() else [workspace]
    directories = {workspace}
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise E2EError("DESKTOP_SCORING_CANDIDATE_INVENTORY_INVALID")
        name = entry.get("path")
        path = workspace / relative_path(name)
        kind = entry.get("type")
        if name in seen or kind not in ("file", "directory", "symlink"):
            raise E2EError("DESKTOP_SCORING_CANDIDATE_INVENTORY_INVALID")
        seen.add(name)
        if kind == "directory":
            directories.add(path)
        actual = observed.get(name)
        if actual is None and kind == "directory":
            missing.append(path)
        elif (actual is None or actual["kind"] != kind
              or kind != "directory" and actual["sha256"] != entry.get("sha256")):
            raise E2EError("DESKTOP_SCORING_CANDIDATE_INVENTORY_INVALID")
    if observed.keys() - seen or any(p != workspace and p.parent not in directories for p in missing):
        raise E2EError("DESKTOP_SCORING_CANDIDATE_INVENTORY_INVALID")
    return missing


def restore_general_permissions(attempt, *, frozen_artifact=None):
    """Restore collection metadata on the imported copy without editing files."""
    before = inventory(attempt, allow_symlinks=True)
    manifest = read_json(attempt / "attempt-manifest.json")
    paths = manifest.get("paths", {})
    canonical = attempt / "candidate-original"
    if not canonical.is_dir() or canonical.is_symlink():
        raise E2EError("DESKTOP_SCORING_CANONICAL_COPY_INVALID")
    # ZIP transport creates writable directories and may discard DOS readonly
    # attributes. The archived verifier still requires canonical inputs sealed.
    gt = inside(attempt, paths.get("gt"))
    # A file-only transport can omit the entire GT root if it has no files.
    observed = {row["path"]: row for row in inventory(gt)} if gt.exists() else {}
    entries = manifest.get("private_scoring", {}).get("workspace_entries")
    if not isinstance(entries, list):
        raise E2EError("DESKTOP_SCORING_GT_INVENTORY_INVALID")
    expected = set()
    modes = []
    missing_directories = []
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise E2EError("DESKTOP_SCORING_GT_PERMISSIONS_INVALID")
        name, mode, kind = entry["path"], entry.get("mode"), entry.get("type")
        if (name in expected or kind not in ("directory", "file")
                or not isinstance(mode, str) or not re.fullmatch(r"0[0-7]{3}", mode)):
            raise E2EError("DESKTOP_SCORING_GT_PERMISSIONS_INVALID")
        path = inside(gt, name)
        if path.relative_to(gt).as_posix() != name:
            raise E2EError("DESKTOP_SCORING_GT_PERMISSIONS_INVALID")
        value = observed.get(name)
        if value is None and kind == "directory":
            missing_directories.append(path)
        elif value is None:
            raise E2EError("DESKTOP_SCORING_GT_INVENTORY_INVALID")
        elif value["kind"] != kind:
            raise E2EError("DESKTOP_SCORING_GT_PERMISSIONS_INVALID")
        expected.add(name)
        modes.append((path, int(mode, 8)))
    if observed.keys() - expected:
        raise E2EError("DESKTOP_SCORING_GT_INVENTORY_INVALID")
    if not gt.exists():
        missing_directories.append(gt)
    available = {gt, *(gt / row["path"] for row in observed.values() if row["kind"] == "directory"),
                 *missing_directories}
    if any(path != gt and path.parent not in available for path in missing_directories):
        raise E2EError("DESKTOP_SCORING_GT_INVENTORY_INVALID")
    missing_candidate = _missing_candidate_directories(attempt, manifest, before, frozen_artifact)
    for path in sorted(missing_directories + missing_candidate, key=lambda path: (len(path.parts), path)):
        # The collected copy may already be sealed by the transport.
        mode = stat.S_IMODE(path.parent.stat().st_mode)
        path.parent.chmod(mode | stat.S_IWUSR)
        try:
            path.mkdir()
        finally:
            path.parent.chmod(mode)
    _protect(canonical, allow_symlinks=True)
    # Restore the manifest's exact GT modes, rather than relaxing its verifier.
    for path, mode in sorted(modes, key=lambda item: len(item[0].parts), reverse=True):
        path.chmod(mode)
    after = inventory(attempt, allow_symlinks=True)
    files = lambda rows: {row["path"]: ("symlink:" + row["sha256"] if row["kind"] == "symlink" else row["sha256"])
                          for row in rows if row["kind"] in {"file", "symlink"}}
    if files(before) != files(after):
        raise E2EError("DESKTOP_SCORING_IMPORT_CONTENT_DRIFT")
    previous = {row["path"]: row["mode"] for row in before}
    return {"profile": "windows-general-score-import/v1", "content_unchanged": True,
            "file_inventory_sha256": digest(files(after)),
            "restored_empty_candidate_directories": [path.relative_to(attempt).as_posix()
                                                     for path in sorted(missing_candidate)],
            "restored_empty_gt_directories": [path.relative_to(attempt).as_posix() for path in
                                              sorted(missing_directories)],
            "permissions": [{"path": row["path"], "before": f"{previous[row['path']]:04o}",
                             "after": f"{stat.S_IMODE(row['mode']):04o}"}
                            for row in after if row["path"] in previous and previous[row["path"]] != row["mode"]]}
