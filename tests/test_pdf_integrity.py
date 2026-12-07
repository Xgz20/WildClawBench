import hashlib

import pytest

from src.wildclawbench_grading_core import pdf_integrity


LEGACY_RULE = """
def grade(path, source_versions, candidate_signature):
    pdf_pass = set()
    pending_versions = []
    identified = ["reference-paper"]
    record = {"sha256": sha256(path)}
    relative = path.name
    if not identified:
        record["status"] = "unidentified"
    else:
        matched = None
        for paper_id in identified:
            for source, _, source_pages in source_versions[paper_id]:
                reference_signature = pdf_signature(source)
                if candidate_signature == reference_signature:
                    matched = paper_id
                    break
            if matched:
                break
        if matched:
            pdf_pass.add(matched)
            record["status"] = "verified_content"
        elif identified:
            record.update(status="pending_version_review", possible_paper_ids=identified)
            pending_versions.append(relative)
    if pending_versions:
        raise ValueError("PDF_VERSION_REVIEW_REQUIRED: " + ", ".join(pending_versions))
    return len(pdf_pass) / len(source_versions), record
"""


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def page(text, pixel):
    return text, (0, 0, 2, 2), (), (2, 2, hashlib.sha256(bytes([pixel]) * 12).hexdigest())


@pytest.fixture
def pdf_pair(tmp_path):
    reference = tmp_path / "reference.pdf"
    candidate = tmp_path / "delivered.pdf"
    reference.write_bytes(b"\x13\x45\x12\x67")
    candidate.write_bytes(b"\x13\x00\x00\x67")
    return candidate, reference


def test_only_zeroed_reference_and_blank_render_prove_corruption(pdf_pair):
    candidate, reference = pdf_pair
    actual = (page("", 255),)
    expected = (page("original text", 63),)
    result = pdf_integrity.compare_pdf_integrity(candidate, reference, actual, expected)
    assert result == {
        "status": "corrupt", "reason": "zeroed_reference_bytes_and_blank_pages",
        "candidate_sha256": sha256(candidate), "reference_sha256": sha256(reference),
        "file_size": 4, "zeroed_differences": 2, "first_difference_offset": 1, "blank_pages": [1],
    }
    assert pdf_integrity.compare_pdf_integrity(candidate, reference, expected, expected) == {"status": "equivalent"}
    # Byte changes alone, altered artwork, and merely absent extractable text
    # are insufficient evidence for this automatic decision.
    for contents, signatures in (
        (candidate.read_bytes(), (page("visible text", 72),)),
        (candidate.read_bytes(), (page("", 72),)),
        (b"\x13\x00\x12\x68", actual),
        (b"\x13\x00\x00", actual),
    ):
        candidate.write_bytes(contents)
        assert pdf_integrity.compare_pdf_integrity(candidate, reference, signatures, expected) == {"status": "undetermined"}


def test_legacy_gate_only_continues_with_bound_proof(pdf_pair):
    candidate, reference = pdf_pair
    marker = pdf_integrity.marker(LEGACY_RULE)
    assert marker and marker["mode"] == "legacy-gate"
    assert pdf_integrity.effective_source(LEGACY_RULE, LEGACY_RULE, None, frozen=None, task_id="old") == (
        LEGACY_RULE, None,
    )
    source, receipt = pdf_integrity.effective_source(
        LEGACY_RULE, LEGACY_RULE, None, frozen=marker, task_id="any-legacy-task", contract_sha256="a" * 64,
    )
    assert receipt["contract_sha256"] == "a" * 64
    signatures = {reference: (page("original text", 63),)}
    namespace = {"sha256": sha256, "pdf_signature": signatures.__getitem__}
    exec(compile(source, "worker.py", "exec"), namespace)
    grade = namespace["grade"]
    accepted = {"reference-paper": [(reference, sha256(reference), 1)]}
    with pytest.raises(ValueError, match="PDF_VERSION_REVIEW_REQUIRED"):
        grade(candidate, accepted, (page("", 72),))
    score, record = grade(candidate, accepted, (page("", 255),))
    assert score == 0
    assert record["status"] == "non_equivalent_corrupt_pdf"
    assert record["integrity"]["reference_paper_id"] == "reference-paper"
    assert grade(candidate, accepted, signatures[reference])[0] == 1
    # An approved equivalent version still takes precedence over corruption
    # detected against another version.
    accepted["reference-paper"].append((candidate, sha256(candidate), 1))
    signatures[candidate] = (page("", 255),)
    assert grade(candidate, accepted, signatures[candidate])[0] == 1
    with pytest.raises(ValueError, match="PROFILE_MISMATCH"):
        pdf_integrity.effective_source(
            LEGACY_RULE + "\n# drift", LEGACY_RULE, None, frozen=marker, task_id="another-task",
        )


def test_new_rules_can_declare_the_shared_pdf_api():
    source = """
PDF_INTEGRITY_PROFILE = "pdf-content-integrity/v1"

def grade(candidate, reference, candidate_pages, reference_pages):
    return compare_pdf_integrity(candidate, reference, candidate_pages, reference_pages)
"""
    marker = pdf_integrity.marker(source)
    assert marker and marker["mode"] == "explicit"
    effective, receipt = pdf_integrity.effective_source(
        source, source, None, frozen=marker, task_id="future-task",
    )
    namespace = {}
    exec(compile(effective, "worker.py", "exec"), namespace)
    signatures = (page("source text", 63),)
    assert namespace["grade"](None, None, signatures, signatures) == {"status": "equivalent"}
    assert receipt["validator_sha256"] == marker["validator_sha256"]
    assert pdf_integrity.marker('raise ValueError("PDF_VERSION_REVIEW_REQUIRED")') is None
