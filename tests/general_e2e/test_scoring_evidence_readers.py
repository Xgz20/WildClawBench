"""Versioned table readers preserve submitted values and refuse ambiguous evidence."""
import json

import openpyxl
import pytest

from eval_general_e2e.datasets.bundle import _parse_task_source, _strip_codeblock
from src.wildclawbench_grading_core import cli_rule_repairs as repairs
from tests.general_e2e.test_local_scoring_runtime import REPO_ROOT, RUNTIME


def bound_source(task):
    path = next((REPO_ROOT / "tasks/general/work").rglob(task + ".md"))
    _, sections, _ = _parse_task_source(path)
    source = _strip_codeblock(sections["Automated Checks"])
    contract = {"task_id": task, "automated_checks": source}
    runtime = repairs.table_binding(contract)
    assert runtime and repairs.table_binding({**contract, "automated_checks": source + "\n"}) == {}
    bridge = RUNTIME.shared_source_repairs
    manifest = {"identity": {"task_id": task}, "digests": {"contract_sha256": "test"}, "runtime": {}}
    assert bridge.apply_table_reading(manifest, source, source, None) == (source, None)
    manifest["runtime"] = runtime
    code, receipt = bridge.apply_table_reading(manifest, source, source, None)
    assert receipt["candidate_rewritten"] is False
    assert receipt["rubric_and_weights_changed"] is False
    return code


def test_research_evidence_compaction_is_lossless_and_still_bounded():
    source = bound_source(repairs.RESEARCH_TASK)
    # Exercise the exact serialization block without building a second reference workbook.
    start = source.index("        body=json.dumps(data,")
    end = source.index("        p.write_text(body,", start)
    serialize = "def serialize(data,name):\n" + source[start:end] + "        return body\n"
    scope = {"json": json}
    exec(serialize, scope)
    data = {"rows": [{"citation": "含  空格\n原文"}] * 500}
    assert len(json.dumps(data, ensure_ascii=False, indent=2)) > 19500
    packed = scope["serialize"](data, "03_citations.json")
    assert len(packed) <= 19500 and json.loads(packed) == data
    with pytest.raises(RuntimeError, match="exceeds declared"):
        scope["serialize"]({"text": "大" * 19500}, "03_citations.json")


def test_chart_values_are_read_only_and_unsupported_formulas_still_require_review(tmp_path):
    scope = {}
    exec(bound_source(repairs.SALES_TASK), scope)
    workbook = openpyxl.Workbook()
    detail = workbook.active
    detail.title = "明细"
    detail.append(["月份", "区域", "净额"])
    detail.append(["2026-08", "东", 10])
    detail.append(["2026-08", "西", 70])
    detail.append(["2026-09", "东", 99])
    detail.append(["2026-08", "东", -3])
    chart = workbook.create_sheet("图表")
    chart.append(["区域", "月份", "合计"])
    chart.append(["东", "=明细!A2", '=SUMIFS(明细!C:C,明细!A:A,"2026-08",明细!B:B,$A2)'])
    path = tmp_path / "sales.xlsx"
    workbook.save(path)
    before = path.read_bytes()
    tables, info = scope["read_candidate"](path)
    assert tables["图表"][0]["合计"] == 7 and tables["图表"][0]["月份"] == "2026-08"
    assert [entry["cell"] for entry in info["chart_formula_observations"]] == ["B2", "C2"]
    assert path.read_bytes() == before
    for formula in ("=SUM(A1:A2)", "=[external]明细!C3", "=图表!B2"):
        chart["C2"] = formula
        workbook.save(path)
        with pytest.raises(scope["ReviewRequired"]):
            scope["read_candidate"](path)
    chart["C2"] = 7
    detail["C4"] = "=1+2"
    workbook.save(path)
    with pytest.raises(scope["ReviewRequired"], match="明细!C4"):
        scope["read_candidate"](path)
