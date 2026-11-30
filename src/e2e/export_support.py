"""Portable Web evidence projections and bounded, atomic export progress."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import time
import zipfile

from .artifacts import (BACKUP_SCHEMA, SEAL, _members, _protect, _verify_archive,
                        materialize_zip_links, write_zip_member)
from .common import E2EError, atomic_json, file_sha256, inside, load_script, read_json, utc_now

PROJECTION = "wildclawbench.web-execution-export-projection/v1"
PROGRESS = "wildclawbench.export-progress/v1"
PACKAGE_MEMBERS = 500_000
PACKAGE_BYTES = 64 * 1024**3
_web_prepare = load_script(Path(__file__).resolve().parents[2] /
    "tools/report/skills/web-e2e/prepare-web-e2e-workspaces/scripts/prepare_scoring_workspace.py",
    "portable_export_web_policy")
# Reuse the already-verified Skill candidate-hash/return policy, rather than
# silently broadening filtering to candidate outputs with cache-like names.
RUNTIME_POLICY = _web_prepare.runtime_directory_policy()
RUNTIME_DIRS = frozenset(RUNTIME_POLICY["ignored_directories"])


class ExportProgress:
    def __init__(self, output):
        self.path = output.with_suffix(output.suffix + ".progress.json")
        self.started = time.monotonic()
        self.last = 0.0
        self.value = {"schema": PROGRESS, "status": "working", "started_at": utc_now()}

    def update(self, phase=None, *, force=False, **fields):
        if phase is not None and phase != self.value.get("phase"):
            self.value.update(phase=phase, phase_started_at=utc_now(), completed=0, total=None, unit="items")
            force = True
        self.value.update(fields)
        now = time.monotonic()
        if force or now - self.last >= 1:
            self.value.update(updated_at=utc_now(), elapsed_seconds=round(now - self.started, 1))
            atomic_json(self.path, self.value)
            self.last = now


def runtime_member(path):
    """Only omit rebuildable runtime trees under collected candidate workspaces."""
    parts = Path(path).parts
    # collect/workspace, failure-quiesced-collect/workspace and run/workspace.
    return (len(parts) > 2 and parts[1] == "workspace"
            and parts[0] in {"collect", "failure-quiesced-collect", "run"}
            and any(part in RUNTIME_DIRS for part in parts[2:]))


def _content(rows):
    return [{k: v for k, v in row.items() if k != "mode"} for row in rows]


def filtered_entries(entries):
    # Match the Skill: a regular file or relative link named node_modules is
    # not a dependency directory and must not be silently removed.
    roots = {row['path'] for row in entries if row['kind'] == 'directory'
             and Path(row['path']).name in RUNTIME_DIRS and runtime_member(row['path'])}
    kept, omitted = [], []
    for row in entries:
        parts = Path(row['path']).parts
        excluded = any('/'.join(parts[:i]) in roots for i in range(3, len(parts) + 1))
        (omitted if excluded else kept).append(row)
    return kept, omitted


def project_web_execution(execution, capsule, restored, progress):
    """Verify the original ZIP once, extracting only retained, SHA-bound members.

    Original server backups/seals are never changed. The portable ZIP has its own
    seal and explicitly carries the source receipt/seal and deterministic policy.
    """
    receipt = read_json(execution / "backups/backup-receipt.json")
    archive_path = inside(execution, receipt["archive"])
    if receipt.get("schema") != BACKUP_SCHEMA or file_sha256(archive_path) != receipt["archive_sha256"]:
        raise E2EError("BACKUP_ARCHIVE_DRIFT")
    capsule.mkdir(parents=True)
    restored.mkdir(parents=True)
    with zipfile.ZipFile(archive_path) as archive:
        members = _members(archive, allow_symlinks=True)
        seal_bytes = archive.read(SEAL)
        if hashlib.sha256(seal_bytes).hexdigest() != receipt["seal_sha256"]:
            raise E2EError("ARCHIVE_SEAL_MISMATCH")
        source = json.loads(seal_bytes)
        if (source.get("schema") not in {"wildclawbench.execution-original/v1", "wildclawbench.execution-original/v2"}
                or source.get("identity") != receipt["identity"]
                or len({r["path"] for r in source["entries"]}) != len(source["entries"])
                or set(members) != {r["path"] for r in source["entries"]} | {SEAL}):
            raise E2EError("PROJECTION_SOURCE_INVALID")
        kept, omitted = filtered_entries(source["entries"])
        for row in kept:
            target = inside(restored, row["path"])
            info = members[row["path"]]
            if row["kind"] == "directory":
                if not info.is_dir():
                    raise E2EError("ARCHIVE_MEMBER_TYPE_MISMATCH")
                target.mkdir(parents=True, exist_ok=True)
            elif row["kind"] == "file":
                target.parent.mkdir(parents=True, exist_ok=True)
                digest = hashlib.sha256()
                count = 0
                with archive.open(info) as stream, target.open("xb") as out:
                    while chunk := stream.read(1024 * 1024):
                        out.write(chunk); digest.update(chunk); count += len(chunk)
                        progress.update()
                if count != row["size"] or digest.hexdigest() != row["sha256"]:
                    raise E2EError("ARCHIVE_MEMBER_SHA_MISMATCH")
            elif row["kind"] == "symlink":
                if archive.read(info).decode("utf-8") != row["target"]:
                    raise E2EError("ARCHIVE_LINK_TARGET_MISMATCH")
            else:
                raise E2EError("ARCHIVE_ENTRY_INVALID")
        materialize_zip_links(archive, {row["path"]: members[row["path"]] for row in kept}, restored)
    projected = {**source, "entries": kept}
    atomic_json(restored / SEAL, projected)
    (capsule / "source-seal.json").write_bytes(seal_bytes)
    atomic_json(capsule / "source-receipt.json", receipt)
    output = capsule / "execution-export.zip"
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        for row in kept:
            write_zip_member(archive, restored, row)
        archive.write(restored / SEAL, SEAL)
    seal_sha = file_sha256(restored / SEAL)
    _verify_archive(output, seal_sha)
    derived = {**receipt, "archive": output.name, "archive_sha256": file_sha256(output),
               "seal_sha256": seal_sha, "entry_count": len(kept)}
    atomic_json(capsule / "receipt.json", derived)
    projection = {"schema": PROJECTION, "identity": receipt["identity"],
        "policy": RUNTIME_POLICY,
        "source_archive_sha256": receipt["archive_sha256"], "source_seal_sha256": receipt["seal_sha256"],
        "source_receipt_sha256": file_sha256(capsule / "source-receipt.json"),
        "export_archive_sha256": derived["archive_sha256"], "export_seal_sha256": seal_sha,
        "omitted_entries": len(omitted), "omitted_bytes": sum(row.get("size", 0) for row in omitted)}
    atomic_json(capsule / "projection.json", projection)
    _protect(restored, allow_symlinks=True)
    return receipt, projection


def verify_projection(capsule):
    value = read_json(capsule / "projection.json")
    original = read_json(capsule / "source-receipt.json")
    source = read_json(capsule / "source-seal.json")
    derived = read_json(capsule / "receipt.json")
    if (value.get("schema") != PROJECTION or value.get("policy") != RUNTIME_POLICY
            or original["schema"] != BACKUP_SCHEMA or derived.get("schema") != BACKUP_SCHEMA
            or source.get("schema") not in {"wildclawbench.execution-original/v1", "wildclawbench.execution-original/v2"}
            or source.get("identity") != original["identity"]
            or value["identity"] != original["identity"] or derived["identity"] != original["identity"]
            or value["source_archive_sha256"] != original["archive_sha256"]
            or value["source_seal_sha256"] != original["seal_sha256"]
            or file_sha256(capsule / "source-receipt.json") != value["source_receipt_sha256"]
            or file_sha256(capsule / "source-seal.json") != value["source_seal_sha256"]
            or derived["archive"] != "execution-export.zip"
            or derived["archive_sha256"] != value["export_archive_sha256"]
            or derived["seal_sha256"] != value["export_seal_sha256"]
            or file_sha256(capsule / derived["archive"]) != derived["archive_sha256"]):
        raise E2EError("EXPORT_PROJECTION_PROVENANCE_INVALID")
    projected = _verify_archive(capsule / derived["archive"], derived["seal_sha256"])
    kept, omitted = filtered_entries(source["entries"])
    if (source["identity"] != projected["identity"] or _content(kept) != _content(projected["entries"])
            or len(omitted) != value["omitted_entries"]
            or sum(row.get("size", 0) for row in omitted) != value["omitted_bytes"]):
        raise E2EError("EXPORT_PROJECTION_MEMBER_MISMATCH")
    return derived
