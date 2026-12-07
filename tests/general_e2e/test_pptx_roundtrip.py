import importlib.util
from pathlib import Path
from zipfile import ZipFile

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / ".agents/skills/score-general-e2e/scripts"
SPEC = importlib.util.spec_from_file_location("pptx_roundtrip", SCRIPTS / "pptx_roundtrip.py")
ROUNDTRIP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ROUNDTRIP)

OFFICE_TASKS = ROOT / "tasks/general/work/02_Office"
SOURCE = (OFFICE_TASKS / "02_Office_task_021_alphabet_2024q1_presentation.md").read_text(
    encoding="utf-8").split("```python\n", 1)[1].split("\n```", 1)[0]

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"


def deck(path, title, *, extra_relationship="", chart_relationship=""):
    with ZipFile(path, "w") as archive:
        archive.writestr("ppt/presentation.xml", f'<p:presentation xmlns:p="{P}" xmlns:r="{R}">'
                         '<p:sldIdLst><p:sldId r:id="rId1"/></p:sldIdLst><p:sldSz/></p:presentation>')
        archive.writestr("ppt/_rels/presentation.xml.rels", f'<Relationships xmlns="{PR}">'
                         f'<Relationship Id="rId1" Type="{R}/slide" Target="slides/slide1.xml"/>'
                         f'{extra_relationship}</Relationships>')
        archive.writestr("ppt/slides/slide1.xml", f'<p:sld xmlns:p="{P}" xmlns:a="{A}">'
                         f'<p:sp><a:t>{title}</a:t></p:sp></p:sld>')
        if chart_relationship:
            archive.writestr("ppt/charts/chart1.xml", "<chart/>")
            archive.writestr("ppt/charts/_rels/chart1.xml.rels",
                             f'<Relationships xmlns="{PR}">{chart_relationship}</Relationships>')


def test_wps_generated_roundtrip_is_read_locally_and_original_validation_stays_strict(tmp_path):
    binding = ROUNDTRIP.binding({"automated_checks": SOURCE})
    source, receipt = ROUNDTRIP.effective_source(
        {"identity": {"task_id": "arbitrary-task"}, "runtime": binding}, SOURCE, SOURCE, None)
    assert receipt["correction_id"] == ROUNDTRIP.PROFILE
    scope = {}
    exec(compile(source, "<rule fixture>", "exec"), scope)
    original = tmp_path / "candidate.pptx"
    empty_ole = f'<Relationship Id="rId1" Type="{R}/oleObject" Target="" TargetMode="External"/>'
    deck(original, "Candidate")
    submitted_bytes = original.read_bytes()
    meta = scope["package"](original)
    saved = tmp_path / "wps-saved.pptx"
    deck(saved, "Q21", chart_relationship=empty_ole)
    with pytest.raises(scope["CandidatePackageError"], match="External media dependency"):
        scope["package"](saved)
    scope.update(render=lambda *a, **kw: (tmp_path / "render.pdf", saved, "WPS Presentation COM"),
                 pdf_text=lambda _: ["Q21"])
    assert scope["edit_probe"](original, meta, tmp_path) == ([1], "WPS Presentation COM")
    assert original.read_bytes() == submitted_bytes
    scope["pdf_text"] = lambda _: ["different render"]
    assert scope["edit_probe"](original, meta, tmp_path)[0] == []
    scope["render"] = lambda *a, **kw: (tmp_path / "render.pdf", saved, "LibreOffice Impress")
    with pytest.raises(scope["CandidatePackageError"], match="External media dependency"):
        scope["edit_probe"](original, meta, tmp_path)
    scope["render"] = lambda *a, **kw: (tmp_path / "render.pdf", saved, "WPS Presentation COM")
    for extra, chart in ((empty_ole.replace("rId1", "rId2"), ""),
                         ("", empty_ole.replace('Target=""', 'Target="external.xlsx"')),
                         ("", empty_ole.replace("/oleObject", "/image"))):
        deck(saved, "Q21", extra_relationship=extra, chart_relationship=chart)
        with pytest.raises(scope["CandidatePackageError"], match="External media dependency"):
            scope["edit_probe"](original, meta, tmp_path)
    deck(saved, "Q21", chart_relationship=empty_ole.replace('Target="" TargetMode="External"', 'Target="missing"'))
    with pytest.raises(scope["CandidatePackageError"], match="Broken internal relationship"):
        scope["edit_probe"](original, meta, tmp_path)


def test_legacy_receipt_replays_and_new_attempt_rejects_a_changed_lock():
    assert ROUNDTRIP.effective_source({}, SOURCE, SOURCE, None) == (SOURCE, None)
    assert ROUNDTRIP.binding({"automated_checks": "def grade(transcript): return {}"}) == {}
    binding = ROUNDTRIP.binding({"automated_checks": SOURCE})
    binding[ROUNDTRIP.RUNTIME_KEY]["readback_source_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="PPTX_RENDERER_READBACK_PROFILE_MISMATCH"):
        ROUNDTRIP.effective_source({"runtime": binding}, SOURCE, SOURCE, None)


@pytest.mark.parametrize("case", [
    "017_ipad_product_presentation", "021_alphabet_2024q1_presentation",
    "023_bridgemind_monthly_report",
])
def test_shared_frozen_rule_shape_is_recognized(case):
    task = (OFFICE_TASKS / f"02_Office_task_{case}.md").read_text(encoding="utf-8")
    source = task.split("```python\n", 1)[1].split("\n```", 1)[0]
    assert ROUNDTRIP.binding({"automated_checks": source})
