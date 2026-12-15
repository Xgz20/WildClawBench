"""Bind the grader's slide images to the original deck identified by the rule."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PureWindowsPath

from shared_source_repairs import _module


SUBMISSION = "evaluator_evidence/03_submission.json"
PROFILE = "submitted-pptx-pages/v1"


def binding(contract):
    """Only new Windows attempts with the legacy submission extractor opt in."""
    if os.name != "nt" or contract.get("scoring_runtime"):
        return {}
    source = contract.get("automated_checks") or ""
    required = (contract.get("judge_evidence") or {}).get("required", [])
    if "render_required" not in source or not any(
        row.get("path") == SUBMISSION and row.get("role") == "grader_generated_candidate_extract"
        for row in required
    ):
        return {}
    office = _module("office_runtime")
    program = Path(r"C:\Program Files\LibreOffice\program")
    fonts = Path(os.environ["SYSTEMROOT"]) / "Fonts"
    engine = office.create_office_lock(program / "soffice.com")
    lock = office.create_office_render_lock(engine, [], font_directories=[fonts])
    return {"submission_render": {
        "profile": PROFILE, "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
        "render_lock": lock,
    }}


def render(workspace, output, lock):
    """Run in the isolated rule worker with the scoring environment's PyMuPDF."""
    submission = json.loads((workspace / SUBMISSION).read_text(encoding="utf-8"))
    if submission.get("render_required") is False:
        return
    artifact = submission["artifact"]
    relative = Path(artifact["path"])
    if (submission.get("render_required") is not True or relative.parent != Path("results")
            or relative.suffix.lower() != ".pptx" or PureWindowsPath(artifact["path"]).drive):
        raise ValueError("PRESENTATION_SOURCE_INVALID")
    deck = workspace / relative
    office = _module("office_runtime")
    if (deck.is_symlink() or deck.parent.is_symlink() or not deck.resolve(strict=True).is_relative_to(workspace.resolve())
            or office.sha(deck) != artifact["sha256"]):
        raise ValueError("PRESENTATION_SOURCE_DRIFT")
    result = office.render_pptx_pdf(deck, lock, output)
    audit = result["audit"]
    if audit["source_sha256"] != artifact["sha256"]:
        raise ValueError("PRESENTATION_SOURCE_DRIFT")
    import pymupdf

    pages = []
    with pymupdf.open(result["path"]) as document:
        if document.page_count != audit["source_slide_count"]:
            raise ValueError("PRESENTATION_PAGE_COUNT_MISMATCH")
        for page in document:
            path = output / f"slide-{page.number + 1:03d}.png"
            scale = 1920 / max(page.rect.width, page.rect.height)
            pixels = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
            with path.open("xb") as stream:
                stream.write(pixels.tobytes("png"))
            pages.append({"file": path.name, "sha256": office.sha(path),
                          "width": pixels.width, "height": pixels.height,
                          "fonts": sorted({font[3] for font in page.get_fonts()})})
    receipt = {"profile": PROFILE, "source": artifact, "pdf_sha256": audit["derived_sha256"],
               "pymupdf": pymupdf.VersionBind, "pages": pages}
    with (output / "pages.json").open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, ensure_ascii=False, indent=2)


def verify(rt, root, manifest):
    """Verify the original page set and source binding even on a non-Windows archive reader."""
    frozen = manifest.get("runtime", {}).get("submission_render")
    if frozen is None:
        return
    worker = root / "worker"
    if (frozen.get("profile") != PROFILE
            or rt._read_json(worker / "request.json").get("render_submission") is not True
            or rt._read_json(worker / "office-render-runtime.json") != frozen.get("render_lock")):
        raise rt.ScoringRuntimeError("PRESENTATION_RENDER_PROFILE_MISMATCH")
    submission = rt._read_json(root / "grader-evidence/files" / SUBMISSION)
    directory = worker / "derived/presentation"
    if submission.get("render_required") is False:
        if directory.exists():
            raise rt.ScoringRuntimeError("PRESENTATION_UNEXPECTED_RENDER")
        return
    artifact = submission["artifact"]
    suffix = Path(manifest["runtime"]["workspace_argument"]).relative_to(manifest["paths"]["runtime_workspace"])
    candidate = root / manifest["paths"]["candidate_original"] / suffix
    deck = rt._resolve_within(candidate, artifact["path"], "submitted presentation")
    if deck.is_symlink() or rt._sha256_file(deck) != artifact.get("sha256"):
        raise rt.ScoringRuntimeError("PRESENTATION_SOURCE_DRIFT")
    receipt = rt._read_json(directory / "pages.json")
    audit = rt._read_json(directory / "render-audit.json")
    if (receipt.get("profile") != PROFILE or receipt.get("source") != artifact
            or audit.get("source_sha256") != artifact.get("sha256")
            or receipt.get("pdf_sha256") != audit.get("derived_sha256")
            or len(receipt["pages"]) != audit.get("source_slide_count")):
        raise rt.ScoringRuntimeError("PRESENTATION_RENDER_RECEIPT_MISMATCH")
    for number, page in enumerate(receipt["pages"], 1):
        name = f"slide-{number:03d}.png"
        if page.get("file") != name or page.get("sha256") != rt._sha256_file(directory / name):
            raise rt.ScoringRuntimeError("PRESENTATION_PAGE_DRIFT", name)
