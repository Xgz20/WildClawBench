"""Read-only paged evidence for CLI judges that can inspect local files."""

import hashlib
import json
from pathlib import Path
import tempfile

try:
    from _workspace_evidence import TEXT_EXTENSIONS, NativeTextError, extract_native_text, is_native_text_format
except ImportError:
    from .workspace_evidence import TEXT_EXTENSIONS, NativeTextError, extract_native_text, is_native_text_format


SCHEMA = "wildclawbench.cli-judge-evidence/v1"
PAGE_CHARS = 12_000
MAX_SOURCE_BYTES = 16 * 1024 * 1024
MAX_ARCHIVE_BYTES = 32 * 1024 * 1024


def _pages(root, folder, content):
    directory = root / folder
    directory.mkdir(exist_ok=True)
    pages = []
    for start in range(0, len(content), PAGE_CHARS):
        page = content[start:start + PAGE_CHARS]
        name = f"{folder}/{len(pages) + 1:04d}.txt"
        (root / name).write_bytes(page.encode("utf-8"))
        pages.append({"path": name, "start": start, "end": start + len(page)})
    return {"chars": len(content), "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(), "pages": pages}


def export_evidence(channel, workspace, transcript, workspace_metadata):
    """Publish the normalized transcript and declared evidence without inline limits."""
    target = Path(channel) / "full-evidence"
    if target.is_dir():
        return json.loads((target / "index.json").read_text(encoding="utf-8"))

    workspace = Path(workspace).resolve()
    with tempfile.TemporaryDirectory(prefix=".full-evidence-", dir=channel) as temporary:
        staging = Path(temporary) / "evidence"
        staging.mkdir()
        trace = "".join(f"\n[事件 {index}]\n{json.dumps(event, ensure_ascii=False)}\n"
                        for index, event in enumerate(transcript))
        manifest = {"schema": SCHEMA, "transcript": {"event_count": len(transcript)}, "files": [],
                    "missing_required": workspace_metadata.get("missing_required", []),
                    "missing_references": workspace_metadata.get("missing_references", [])}
        remaining = MAX_ARCHIVE_BYTES
        prompt_path = Path(channel) / "task-prompt.md"
        if prompt_path.is_file() and prompt_path.stat().st_size <= MAX_SOURCE_BYTES:
            prompt = prompt_path.read_bytes()
            manifest["task_prompt"] = {"status": "complete", **_pages(staging, "task", prompt.decode("utf-8"))}
            remaining -= len(prompt)
        else:
            manifest["task_prompt"] = {"status": "unavailable", "reason": "missing_or_oversized"}
        trace_bytes = len(trace.encode("utf-8"))
        if trace_bytes <= min(MAX_SOURCE_BYTES, remaining):
            manifest["transcript"].update(status="complete", **_pages(staging, "transcript", trace))
            remaining -= trace_bytes
        else:
            manifest["transcript"].update(status="unavailable", reason="source_size_limit")

        for item in workspace_metadata.get("manifest", []):
            if item.get("selection_reason") not in {"judge_evidence.required", "judge_evidence.references"}:
                continue
            relative = item["path"]
            path = workspace / relative
            descriptor = {"path": relative, "role": item.get("role"), "status": "unavailable"}
            manifest["files"].append(descriptor)
            folder = f"file-{len(manifest['files']):04d}"
            try:
                if not path.resolve().is_relative_to(workspace) or path.is_symlink() or not path.is_file():
                    descriptor["reason"] = "unsafe_or_missing_path"
                    continue
                if path.stat().st_size > min(MAX_SOURCE_BYTES, remaining):
                    descriptor["reason"] = "source_size_limit"
                    continue
                raw = path.read_bytes()
                if len(raw) > min(MAX_SOURCE_BYTES, remaining):
                    descriptor["reason"] = "source_size_limit"
                    continue
                descriptor["source_sha256"] = hashlib.sha256(raw).hexdigest()
                if path.suffix.lower() in TEXT_EXTENSIONS:
                    content = raw.decode("utf-8")
                    descriptor.update(status="complete", format="original_utf8", **_pages(staging, folder, content))
                else:
                    original = f"{folder}/{path.name}"
                    (staging / folder).mkdir()
                    (staging / original).write_bytes(raw)
                    descriptor.update(status="complete", format="original_file", original=original, bytes=len(raw))
            except (OSError, UnicodeError) as exc:
                descriptor["reason"] = type(exc).__name__
                continue
            remaining -= len(raw)
            if is_native_text_format(path):
                try:
                    projection = extract_native_text(path)
                    content = projection["text"]
                    size = len(content.encode("utf-8"))
                    if not projection.get("truncated") and size <= remaining:
                        descriptor["text_projection"] = {**_pages(staging, folder, content),
                                                         "limitations": projection.get("limitations", [])}
                        remaining -= size
                except (OSError, NativeTextError):
                    # The original binary remains available to the judge.
                    pass
        (staging / "index.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        staging.rename(target)
    return manifest
