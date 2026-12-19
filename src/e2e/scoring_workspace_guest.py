"""Restore a verified workspace archive inside its owned Windows guest."""
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import stat
import sys
import tempfile
import zipfile


def assert_plain(path):
    for part in (path, *path.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("SCORING_WORKSPACE_LINK_IN_PATH")


def extended_windows_path(path: PureWindowsPath) -> PureWindowsPath:
    """Use Win32 extended paths without relying on the template's long-path policy."""
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("SCORING_WORKSPACE_ROOT_INVALID")
    if path.drive.startswith("\\"):
        raise ValueError("SCORING_WORKSPACE_ROOT_INVALID")
    return PureWindowsPath("\\\\?\\" + str(path))


def file_receipt(files):
    """Compact proof of relative names, byte counts and hashes on both hosts."""
    data = json.dumps(files, sort_keys=True, separators=(",", ":")).encode("ascii")
    return {"files": len(files), "input_bytes": sum(size for size, _ in files.values()),
            "files_sha256": hashlib.sha256(data).hexdigest()}


def _readback(targets):
    files = {}
    for member, path in targets.values():
        if member.is_dir():
            continue
        assert_plain(path)
        digest = hashlib.sha256()
        with path.open("rb") as src:
            for chunk in iter(lambda: src.read(1024 * 1024), b""):
                digest.update(chunk)
            files[member.filename] = (src.tell(), digest.hexdigest())
    return file_receipt(files)


def restore(bundle, target, sha256, parts, *, verify_files=False):
    if os.name == "nt":
        bundle = Path(extended_windows_path(PureWindowsPath(bundle)))
        target = Path(extended_windows_path(PureWindowsPath(target)))
    assert_plain(bundle)
    assert_plain(target)
    digest = hashlib.sha256()
    with tempfile.TemporaryFile(dir=bundle) as stream:
        for index in range(parts):
            part = bundle / f"group-{index // 4:05d}" / f"part-{index:05d}"
            assert_plain(part)
            with part.open("rb") as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    digest.update(chunk)
                    stream.write(chunk)
        if digest.hexdigest() != sha256:
            raise ValueError("SCORING_WORKSPACE_ARCHIVE_DRIFT")
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            targets = {}
            for member in archive.infolist():
                name = member.filename.rstrip("/")
                windows = PureWindowsPath(name)
                if (windows.anchor or not name or "\\" in name or any(
                        part in {"", ".", ".."} or part.endswith((" ", ".")) or PureWindowsPath(part).is_reserved()
                        or any(c in '<>:"|?*' or ord(c) < 32 for c in part)
                        for part in name.split("/"))):
                    raise ValueError("SCORING_WORKSPACE_INVALID_PATH")
                folded = str(windows).casefold()
                if folded in targets:
                    raise ValueError("SCORING_WORKSPACE_DUPLICATE_PATH")
                targets[folded] = (member, target.joinpath(*windows.parts))
            for member, destination in targets.values():
                assert_plain(destination)
                if member.is_dir():
                    destination.mkdir(parents=True, exist_ok=True)
                    continue
                destination.parent.mkdir(parents=True, exist_ok=True)
                # ZIP CRC is checked as each member is read. Replace complete files only.
                with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as output:
                    pending = Path(output.name)
                    try:
                        with archive.open(member) as source:
                            shutil.copyfileobj(source, output)
                        output.close()
                        os.replace(pending, destination)
                    finally:
                        output.close()
                        pending.unlink(missing_ok=True)
    receipt = {"archive_sha256": sha256, "parts": parts, "entries": len(targets)}
    if verify_files:
        receipt.update(_readback(targets))
    return receipt


if __name__ == "__main__":
    print(json.dumps(restore(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]),
                             verify_files=sys.argv[5:] == ["--verify-files"])))
