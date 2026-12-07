"""Evidence-based PDF version checks for frozen grading rules."""

import ast
import hashlib
import inspect


PROFILE = "pdf-content-integrity/v1"
RUNTIME_KEY = "pdf_content_integrity"
_LEGACY_GATE = "PDF_VERSION_REVIEW_REQUIRED"


def compare_pdf_integrity(candidate, reference, candidate_pages, reference_pages):
    """Assess two PDFs using already verified page signatures and original bytes.

    Each page signature contains normalized text, geometry, image signatures and
    the (width, height, SHA-256) of its opaque RGB render. A zeroed byte range is
    evidence of corruption only when a nonempty reference page becomes blank.
    """
    import hashlib
    from pathlib import Path

    unknown = {"status": "undetermined"}
    if not candidate_pages or len(candidate_pages) != len(reference_pages):
        return unknown
    if candidate_pages == reference_pages:
        return {"status": "equivalent"}

    lost_pages = []
    for number, (actual, expected) in enumerate(zip(candidate_pages, reference_pages), start=1):
        text, geometry, images, render = actual
        expected_text, expected_geometry, expected_images, expected_render = expected
        if text or images or not (expected_text or expected_images):
            continue
        if geometry != expected_geometry or render[:2] != expected_render[:2] or render == expected_render:
            continue
        width, height, render_sha256 = render
        rgb_bytes = width * height * 3
        if rgb_bytes <= 0:
            continue
        chunk = b"\xff" * min(rgb_bytes, 1024 * 1024)
        blank_sha = hashlib.sha256()
        for offset in range(0, rgb_bytes, len(chunk)):
            blank_sha.update(chunk[:rgb_bytes - offset])
        if blank_sha.hexdigest() == render_sha256:
            lost_pages.append(number)
    if not lost_pages:
        return unknown

    candidate, reference = Path(candidate), Path(reference)
    try:
        if any(path.is_symlink() or not path.is_file() for path in (candidate, reference)):
            return unknown
        size = candidate.stat().st_size
        if size <= 0 or size != reference.stat().st_size:
            return unknown
        changed = 0
        first_offset = None
        candidate_sha, reference_sha = hashlib.sha256(), hashlib.sha256()
        with candidate.open("rb") as submitted, reference.open("rb") as frozen:
            for offset in range(0, size, 1024 * 1024):
                length = min(1024 * 1024, size - offset)
                actual, expected = submitted.read(length), frozen.read(length)
                if len(actual) != length or len(expected) != length:
                    return unknown
                candidate_sha.update(actual)
                reference_sha.update(expected)
                if actual == expected:
                    continue
                for index, (before, after) in enumerate(zip(expected, actual)):
                    if before == after:
                        continue
                    if after != 0:
                        return unknown
                    if first_offset is None:
                        first_offset = offset + index
                    changed += 1
            if submitted.read(1) or frozen.read(1):
                return unknown
    except OSError:
        return unknown
    if not changed:
        return unknown
    return {
        "status": "corrupt",
        "reason": "zeroed_reference_bytes_and_blank_pages",
        "candidate_sha256": candidate_sha.hexdigest(),
        "reference_sha256": reference_sha.hexdigest(),
        "file_size": size,
        "zeroed_differences": changed,
        "first_difference_offset": first_offset,
        "blank_pages": lost_pages,
    }


def _syntax(source):
    return ast.dump(ast.parse(source).body[0])


def _legacy_gate(tree, lines):
    """Locate the version-gate protocol shared by legacy PDF rules."""
    comparisons = []
    gates = []
    nodes = list(ast.walk(tree))
    for node in nodes:
        if not isinstance(node, ast.If):
            continue
        if ast.dump(node) == _LEGACY_SIGNATURE_MATCH:
            comparisons.append(node)
        if isinstance(node.test, ast.Name) and node.test.id == "identified" and (
            [ast.dump(item) for item in node.body[:2]] == _LEGACY_PENDING_BODY
        ) and len(node.body) == 2:
            gates.append(node)
    if len(comparisons) != 1 or len(gates) != 1:
        return None
    comparison, gate = comparisons[0], gates[0]
    if not lines[gate.lineno - 1].lstrip().startswith("elif "):
        return None
    # The comparison has to belong to the accepted-reference loop inside the
    # same candidate branch. A similarly worded exception alone is insufficient.
    for region in nodes:
        if not isinstance(region, ast.If) or not (region.lineno < comparison.lineno < gate.lineno <= region.end_lineno):
            continue
        initializers = [item for item in region.orelse if ast.dump(item) == _LEGACY_MATCH_INITIALIZER]
        if len(initializers) != 1:
            continue
        for node in ast.walk(region):
            if (isinstance(node, ast.For) and comparison in node.body
                    and ast.dump(node.target) == _LEGACY_REFERENCE_TARGET
                    and ast.dump(node.iter) == _LEGACY_REFERENCE_ITER and gate not in ast.walk(node)):
                return initializers[0], comparison, gate
    return None


_LEGACY_SIGNATURE_MATCH = _syntax("if candidate_signature == reference_signature:\n    matched = paper_id\n    break")
_LEGACY_REFERENCE_TARGET = ast.dump(ast.parse("source, _, source_pages = values").body[0].targets[0])
_LEGACY_REFERENCE_ITER = ast.dump(ast.parse("source_versions[paper_id]", mode="eval").body)
_LEGACY_MATCH_INITIALIZER = _syntax("matched = None")
_LEGACY_PENDING_BODY = [
    _syntax('record.update(status="pending_version_review", possible_paper_ids=identified)'),
    _syntax("pending_versions.append(relative)"),
]


def _mode(source):
    if _LEGACY_GATE not in source and "PDF_INTEGRITY_PROFILE" not in source:
        return None
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    declaration = _syntax(f"PDF_INTEGRITY_PROFILE = {PROFILE!r}")
    if any(ast.dump(node) == declaration for node in tree.body):
        return "explicit"
    if _LEGACY_GATE in source and _legacy_gate(tree, source.splitlines()):
        return "legacy-gate"
    return None


def marker(source):
    if not isinstance(source, str) or not (mode := _mode(source)):
        return None
    return {
        "profile": PROFILE,
        "mode": mode,
        "source_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "validator_sha256": hashlib.sha256(inspect.getsource(compare_pdf_integrity).encode("utf-8")).hexdigest(),
    }


def effective_source(original, source, prior, *, frozen, task_id, contract_sha256=None):
    if frozen is None:
        return source, prior
    if marker(original) != frozen:
        raise ValueError("PDF_CONTENT_INTEGRITY_PROFILE_MISMATCH")
    validator = inspect.getsource(compare_pdf_integrity)
    if frozen["mode"] == "legacy-gate":
        sites = _legacy_gate(ast.parse(source), source.splitlines())
        if sites is None:
            raise ValueError("PDF_VERSION_GATE_STRUCTURE_MISMATCH")
        initialize, comparison, gate = sites
        lines = source.splitlines(keepends=True)
        for position, indent, statements in (
            (gate.lineno - 1, gate.col_offset, [
                'elif identified and _wcb_pdf_damage is not None:',
                '    record.update(status="non_equivalent_corrupt_pdf", possible_paper_ids=identified,',
                '                  integrity=_wcb_pdf_damage)',
            ]),
            (comparison.end_lineno, comparison.col_offset, [
                'if _wcb_pdf_damage is None:',
                '    _wcb_pdf_check = compare_pdf_integrity(path, source, candidate_signature, reference_signature)',
                '    if (_wcb_pdf_check["status"] == "corrupt"',
                '            and _wcb_pdf_check["candidate_sha256"] == record["sha256"]',
                '            and _wcb_pdf_check["reference_sha256"] == _):',
                '        _wcb_pdf_damage = dict(_wcb_pdf_check, reference_paper_id=paper_id)',
            ]),
            (initialize.end_lineno, initialize.col_offset, ["_wcb_pdf_damage = None"]),
        ):
            lines[position:position] = [" " * indent + line + "\n" for line in statements]
        source = "".join(lines)
    source = source.rstrip() + "\n\n" + validator
    receipt = {
        "schema_version": "wildclawbench.general-e2e-rule-source-correction/v1",
        "correction_id": PROFILE,
        "task_id": task_id,
        "original_source_sha256": frozen["source_sha256"],
        "effective_source_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "validator_sha256": frozen["validator_sha256"],
        "mode": frozen["mode"],
    }
    if contract_sha256:
        receipt["contract_sha256"] = contract_sha256
    if prior is not None:
        receipt["prior_correction"] = prior
    return source, receipt
