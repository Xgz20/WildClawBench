"""Keep original PPTX validation separate from the evaluator's WPS readback."""
from __future__ import annotations

import ast
import hashlib


PROFILE = "pptx-renderer-readback/v1"
RUNTIME_KEY = "pptx_renderer_readback"
_SIGNATURE = "def package(p):"
_EXTERNAL_GATE = "if not rel.get('Type', '').endswith('/hyperlink'):"
_SAVE = "pdf, saved, renderer = render(edited, work / 'edited_render', roundtrip=True)"
_READBACK = "after = package(saved)"


def _sha(source):
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def _repair(source):
    if _SAVE not in source or _READBACK not in source:
        return None
    lines = source.splitlines(keepends=True)
    definitions = {node.name: node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)}
    package = definitions.get("package")
    probe = definitions.get("edit_probe")
    if package is None or probe is None:
        return None
    package_body = "".join(lines[package.lineno - 1:package.end_lineno])
    probe_body = "".join(lines[probe.lineno - 1:probe.end_lineno])
    if (not package_body.startswith(_SIGNATURE + "\n") or package_body.count(_EXTERNAL_GATE) != 1
            or "raise CandidatePackageError('External media dependency')" not in package_body
            or probe_body.count(_SAVE + "\n    " + _READBACK) != 1):
        return None

    package_body = package_body.replace(_SIGNATURE, "def package(p, *, wps_saved_probe=False):", 1)
    # WPS adds an empty chart OLE link to its own saved copy. An actual
    # external target, or an external relationship elsewhere, still fails.
    package_body = package_body.replace(
        _EXTERNAL_GATE,
        "if (wps_saved_probe and posixpath.dirname(owner) == 'ppt/charts'\n"
        "                                        and rel.get('Type') == NS['r'] + '/oleObject'\n"
        "                                        and rel.get('Target') == ''):\n"
        "                                    continue\n"
        "                                " + _EXTERNAL_GATE,
        1,
    )
    probe_body = probe_body.replace(
        _READBACK, "after = package(saved, wps_saved_probe=renderer == 'WPS Presentation COM')", 1)
    for node, body in sorted(((package, package_body), (probe, probe_body)),
                             key=lambda item: item[0].lineno, reverse=True):
        lines[node.lineno - 1:node.end_lineno] = [body]
    return "".join(lines)


def binding(contract):
    source = contract.get("automated_checks") or ""
    repaired = _repair(source)
    if repaired is None:
        return {}
    return {RUNTIME_KEY: {"profile": PROFILE, "source_sha256": _sha(source),
                         "readback_source_sha256": _sha(repaired)}}


def effective_source(manifest, original, effective, prior):
    frozen = manifest.get("runtime", {}).get(RUNTIME_KEY)
    if frozen is None:
        return effective, prior
    if frozen != binding({"automated_checks": original}).get(RUNTIME_KEY):
        raise ValueError("PPTX_RENDERER_READBACK_PROFILE_MISMATCH")
    repaired = _repair(effective)
    if repaired is None:
        raise ValueError("PPTX_RENDERER_READBACK_SOURCE_MISMATCH")
    receipt = {
        "schema_version": "wildclawbench.general-e2e-rule-source-correction/v1",
        "correction_id": PROFILE,
        "task_id": manifest.get("identity", {}).get("task_id"),
        "contract_sha256": manifest.get("digests", {}).get("contract_sha256"),
        "original_source_sha256": frozen["source_sha256"],
        "effective_source_sha256": _sha(repaired),
    }
    if prior is not None:
        receipt["prior_correction"] = prior
    return repaired, receipt
