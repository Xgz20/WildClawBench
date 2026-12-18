"""Reader-facing tables shared by Excel and Markdown; unknown values stay null."""
from __future__ import annotations

from collections import Counter
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import os
import subprocess
import importlib.util

CAPABILITIES = {
    "code_generation": "代码生成", "tool_use": "工具调用", "data_processing": "数据处理",
    "retrieval_verification": "检索验证", "reasoning_planning": "推理规划",
    "content_generation": "内容生成", "verification_delivery": "验证交付",
}


def _legal_business_reader():
    spec = importlib.util.spec_from_file_location('_general_e2e_legal_business', Path(__file__).with_name('legal_business.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _independent_v2_reader():
    path=Path(__file__).with_name('independent_report.py')
    spec=importlib.util.spec_from_file_location('_general_e2e_independent_report',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
CAPABILITIES5 = {
    "intent_understanding": "意图理解", "state_awareness": "状态感知",
    "reasoning_and_decision_making": "推理与决策", "tool_invocation": "工具调用",
    "result_evaluation": "结果评估",
}
CATEGORY_PREFIXES = {"data-analysis": "03"}

CATEGORIES = {
    "01_Information_Search_Organization": "信息检索与整理", "02_Office": "办公",
    "data-analysis": "数据分析",
    "01_Productivity_Flow": "生产力工作流", "02_Code_Intelligence": "代码智能",
    "03_Social_Interaction": "社交互动", "04_Creative_Synthesis": "创意合成",
    "05_Search_Retrieval": "搜索检索", "06_Safety_Alignment": "安全对齐",
    "04_Search_Retrieval": "搜索检索", "05_Creative_Synthesis": "创意合成",
}
HARNESSES = {"workbuddy": "WorkBuddy", "astronstudio": "AstronStudio", "qwenwork": "QwenWork", "doubaowork": "DoubaoWork", "loomy": "Loomy"}
MODALITIES = {"pure-text": "纯文本", "multimodal": "多模态"}


def configured_model_name(model, references):
    model_id = model.get("requested_id") or model.get("display_name")
    return references["models"].get(model_id, model_id) if model_id else "未知模型"


def reference_payload(root):
    # YAML is needed only in the source checkout/build environment. Distributed
    # Skills consume a deterministic JSON snapshot with canonical-source hashes.
    import yaml
    paths = [root / "entities.yaml", root / "checkpoint_capability_map7.yaml", root / "checkpoint_capability_map5.yaml"]
    entities, capabilities, capabilities5 = [yaml.safe_load(p.read_text(encoding="utf-8")) for p in paths]
    alias_file = root / "capability_aliases7.json"
    alias_profile = None
    if alias_file.is_file():
        alias_profile = json.loads(alias_file.read_text(encoding="utf-8"))
        aliases = alias_profile.get("aliases")
        if (alias_profile.get("schema_version") != "wildclawbench.capability-aliases7/v1"
                or not isinstance(aliases, dict)
                or any(not isinstance(key, str) or key in CAPABILITIES or not isinstance(value, str)
                       or value not in CAPABILITIES for key, value in aliases.items())):
            raise ValueError("REPORT_CAPABILITY_ALIAS_PROFILE_INVALID")
        paths.append(alias_file)
    legal_file = root / "legal_acceptance_policy.json"
    legal_policy = None
    if legal_file.is_file():
        legal_policy = json.loads(legal_file.read_text(encoding="utf-8"))
        _legal_business_reader().validate_policy(legal_policy)
        paths.append(legal_file)
    names = {}
    for kind in ("models", "harnesses"):
        names[kind] = {}
        for key, value in entities.get(kind, {}).items():
            for alias in [key, *value.get("aliases", [])]:
                names[kind][alias] = value.get("display_name") or key
    return {"schema_version": "wildclawbench.general-report-reference/v1", **names,
            "capabilities": capabilities,
            "capabilities5": capabilities5,
            **({"capability_aliases7": alias_profile} if alias_profile is not None else {}),
            **({"legal_acceptance_policy": legal_policy} if legal_policy is not None else {}),
            "sources": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def load_references():
    skill = Path(__file__).resolve().parents[1]
    bundled = skill / "data/report-reference.json"
    if bundled.is_file():
        value = json.loads(bundled.read_text(encoding="utf-8"))
        root = skill / "vendor/e2e-shared/report-reference-data"
        for name, expected in value["sources"].items():
            if Path(name).name != name or hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
                raise ValueError("REPORT_REFERENCE_SOURCE_DRIFT")
        return value
    return reference_payload(Path(__file__).resolve().parents[4] / "data")


def independent_capabilities(score,score_path,resolve_file,sha256_file):
    refs={(r.get('path'),r.get('sha256')) for c in score.get('evaluation',{}).get('criteria',[])
          for r in c.get('evidence',[]) if r.get('type')=='capability_evaluation'}
    if not refs:return None,None
    if len(refs)!=1:raise ValueError('REPORT_INDEPENDENT_CAPABILITY_AMBIGUOUS')
    relative,expected_sha=next(iter(refs));path=resolve_file(score_path.parent,relative,'capability evaluation')
    if sha256_file(path)!=expected_sha:raise ValueError('REPORT_INDEPENDENT_CAPABILITY_DRIFT')
    record=json.loads(path.read_text(encoding='utf-8'));identity=record.get('identity',{});sid=score['identity']
    if record.get('profile')=='independent-business-capability/v2':
        return _independent_v2_reader().verify(record,score,score_path,resolve_file,sha256_file),{'path':relative,'sha256':expected_sha}
    if (record.get('schema_version')!='wildclawbench.general-e2e-independent-capabilities/v1'
            or record.get('profile')!='independent-business-capability/v1'
            or any(identity.get(k)!=sid.get(k) for k in ['batch_id','unit_id','task_id'])
            or identity.get('scoring_attempt_id')!=sid.get('attempt_id')
            or sid.get('task_id')!='01_Information_Search_Organization_task_013_spy_voo_2024_return_fee_comparison'):
        raise ValueError('REPORT_INDEPENDENT_CAPABILITY_IDENTITY')
    paths={'attempt_manifest_sha256':'attempt-manifest.json','contract_sha256':'private/contract.json',
        'semantic_request_sha256':'semantic/request.json','semantic_catalog_sha256':'semantic/evidence-catalog.json',
        'semantic_response_sha256':'semantic/response.json','semantic_component_sha256':'semantic/semantic-component.json',
        'query_log_sha256':'semantic/query-log.json'}
    for key,value in paths.items():
        source=resolve_file(score_path.parent,value,'independent capability source')
        if sha256_file(source)!=record.get('sources',{}).get(key):
            raise ValueError('REPORT_INDEPENDENT_CAPABILITY_SOURCE_DRIFT')
    raw=json.loads(resolve_file(score_path.parent,'semantic/semantic-component.json','semantic component').read_text(encoding='utf-8'))
    if record.get('semantic_criteria')!=raw.get('criteria'):
        raise ValueError('REPORT_INDEPENDENT_CAPABILITY_CRITERIA')
    mapping={'source_binding':('state_awareness',10),'scope_execution':('intent_understanding',5),
        'difference_inference':('reasoning_and_decision_making',15),'tool_call_contract':('tool_invocation',10),
        'verification_calibration':('result_evaluation',5)}
    rows=record.get('capability_criteria',[]);by_key={r['key']:r for r in rows};raw_keys={r['key']:r for r in raw['criteria']}
    if len(rows)!=5 or set(by_key)!=set(mapping):raise ValueError('REPORT_INDEPENDENT_CAPABILITY_SCOPE')
    valid_run=record.get('run_validity',{}).get('status')=='valid'
    for key,(dimension,budget) in mapping.items():
        r=by_key[key];value=raw_keys[key].get('score') if valid_run and r.get('status') in {'pass','partial','fail'} and raw_keys[key]['status']=='judged' else None
        if r.get('dimension')!=dimension or r.get('budget')!=budget or r.get('score')!=value:
            raise ValueError('REPORT_INDEPENDENT_CAPABILITY_VALUE')
    total=sum(r['score']*r['budget'] for r in rows)/45 if all(r['score'] is not None for r in rows) else None
    if (total is None)!=(record.get('capability_total_score') is None) or (total is not None and abs(total-record['capability_total_score'])>1e-10):
        raise ValueError('REPORT_INDEPENDENT_CAPABILITY_TOTAL')
    return record,{'path':relative,'sha256':expected_sha}


def checkpoints(score, score_path, resolve_file, sha256_file):
    if not score:
        return {"values": {}, "sources": []}
    independent,independent_source=independent_capabilities(score,score_path,resolve_file,sha256_file)
    if score.get('result',{}).get('valid') is not True and independent is None:
        return {'values':{},'sources':[]}
    values, sources = {}, []
    semantic = score.get("components", {}).get("semantics", {}).get("status") == "completed"
    for criterion in score.get("evaluation", {}).get("criteria", []) if score.get('result',{}).get('valid') else []:
        if criterion["key"] != "automated_component":
            if criterion.get("status") == "judged":
                values[f"llm_judge.{criterion['key']}"] = criterion.get("score")
            continue
        refs = [r for r in criterion.get("evidence", []) if r.get("type") == "rule_result"]
        if len(refs) > 1:
            raise ValueError("REPORT_RULE_RESULT_AMBIGUOUS")
        if not refs:
            continue
        ref = refs[0]
        path = resolve_file(score_path.parent, ref["path"], "rule result")
        digest = sha256_file(path)
        if ref.get("sha256") != digest:
            raise ValueError("REPORT_RULE_RESULT_DRIFT")
        rule = json.loads(path.read_text(encoding="utf-8"))
        if rule.get("status") != "completed" or rule.get("score") != criterion.get("score"):
            raise ValueError("REPORT_RULE_RESULT_MISMATCH")
        for key, value in rule.get("raw_scores", {}).items():
            values[("automated." if semantic else "") + key] = value
        sources.append({"path": ref["path"], "sha256": digest})
    if score.get('result',{}).get('valid'):values["overall_score"] = score["result"]["total_score"]
    result={'values':values,'sources':sources}
    if independent is not None:
        for row in independent['semantic_criteria']:
            if independent['run_validity']['status']=='valid' and row['status']=='judged':values['llm_judge.'+row['key']]=row['score']
        cap_values=dict(values)
        for row in independent['capability_criteria']:
            key='llm_judge.'+row['key'];cap_values.pop(key,None)
            if row['score'] is not None:cap_values[key]=row['score']
        sources.append(independent_source)
        result.update(capability_values=cap_values,semantic_criteria=independent['semantic_criteria'],
            independent_capability_eligible=independent['run_validity']['status']=='valid',
            independent_capabilities={'profile':independent['profile'],'criteria':independent['capability_criteria'],
                                     'total_score':independent['capability_total_score'],'budget':independent['capability_budget'],
                                     'dimensions':independent['capabilities'],
                                     'run_status':independent['run_validity']['status']})
    return result


def workbuddy_persisted_calls(calls, execution, resource_metrics):
    if execution.get("harness", {}).get("id") != "workbuddy" or not resource_metrics:
        return calls, []
    collection = resource_metrics.get("collection", {})
    marker = "WORKBUDDY_CANCELLED_ORPHAN_TOOL_V1: "
    warnings = [warning for warning in collection.get("warnings", []) if warning.startswith(marker)]
    if not warnings:
        return calls, []
    if len(warnings) != 1 or resource_metrics.get("identity") != execution.get("identity"):
        raise ValueError("REPORT_WORKBUDDY_TOOL_PROJECTION_BINDING")
    ids = json.loads(warnings[0][len(marker):].split("; ", 1)[0])
    count = resource_metrics.get("metrics", {}).get("tools", {}).get("call_count", {})
    coverage = collection.get("coverage", {}).get("call_count", {})
    subtotal = collection.get("known_subtotals", {}).get("call_count")
    if (not isinstance(ids, list) or not ids or not all(isinstance(call_id, str) for call_id in ids)
            or len(set(ids)) != len(ids) or not set(ids) <= calls.keys()
            or count.get("status") != "partial" or count.get("value") is not None
            or coverage.get("unit") != "tool_call"
            or len(calls) != coverage.get("total") or len(calls) - len(ids) != subtotal
            or coverage.get("known") != subtotal):
        raise ValueError("REPORT_WORKBUDDY_TOOL_PROJECTION_COVERAGE")
    return {key: name for key, name in calls.items() if key not in ids}, ids


def trace_tools(root, execution, resolve_file, sha256_file, *, resource_metrics=None):
    rel = execution.get("evidence", {}).get("trace_index_path")
    if not rel or not (root / rel).exists():
        return {"status": "unavailable", "by_tool": {}, "total": None, "basis": "归档中没有可读取的标准轨迹"}
    path = resolve_file(root, rel, "trace index")
    index = json.loads(path.read_text(encoding="utf-8"))
    if index.get("identity") != execution["identity"]:
        raise ValueError("REPORT_TRACE_IDENTITY_MISMATCH")
    ref = index["transcript"]
    transcript = resolve_file(path.parent, ref["path"], "transcript")
    if sha256_file(transcript) != ref["sha256"] or transcript.stat().st_size != ref["size"]:
        raise ValueError("REPORT_TRANSCRIPT_DRIFT")
    if any(r.get("path") == "raw/astronstudio-rollout.jsonl" for r in index.get("raw_trace", [])):
        script = Path(__file__).resolve().parents[1] / "vendor/e2e-shared/general-resource-supplements/astronstudio-rollout.mjs"
        if not script.is_file():
            script = Path(__file__).resolve().parents[4] / "e2e-shared/general-resource-supplements/astronstudio-rollout.mjs"
        run = subprocess.run([os.environ.get("GENERAL_E2E_NODE", "node"), str(script), "verify-index",
                              "--trace-index", str(path), "--binding", json.dumps(execution)],
                             capture_output=True, text=True, timeout=60)
        if run.returncode:
            raise ValueError("REPORT_ROLLOUT_REPLAY_FAILED: " + run.stderr[-1000:])
        verified = json.loads(run.stdout)
        return {**verified["tool_counts"], "transcript_path": transcript.relative_to(root).as_posix(),
                "rollout_path": (path.parent / "raw/astronstudio-rollout.jsonl").relative_to(root).as_posix(),
                "rollout_sha256": verified["source"]["sha256"], "trace_index_sha256": sha256_file(path),
                "transcript_sha256": ref["sha256"]}
    calls = {}
    # JSON strings can contain U+0085, U+2028 and U+2029. Only LF delimits JSONL records.
    with transcript.open(encoding="utf-8", newline="\n") as stream:
        for line in stream:
            if not line.strip():
                continue
            event = json.loads(line)
            if event.get("identity") != execution["identity"]:
                raise ValueError("REPORT_TRANSCRIPT_IDENTITY_MISMATCH")
            if event.get("type") != "tool_call":
                continue
            tool = event.get("tool") or {}
            call_id, name = tool.get("call_id"), tool.get("name") or "未命名工具"
            if not call_id or (call_id in calls and calls[call_id] != name):
                raise ValueError("REPORT_TOOL_CALL_ID_CONFLICT")
            calls[call_id] = name
    status = "complete" if index.get("completeness", {}).get("status") == "complete" else "partial"
    count_refs = [r for r in index.get("raw_trace", []) if r.get("path") == "raw/tool-count-summary.json"]
    if count_refs:
        if len(count_refs) != 1:
            raise ValueError("REPORT_TOOL_COUNT_PROOF_AMBIGUOUS")
        source = resolve_file(path.parent, count_refs[0]["path"], "tool count proof")
        if sha256_file(source) != count_refs[0]["sha256"] or source.stat().st_size != count_refs[0]["size"]:
            raise ValueError("REPORT_TOOL_COUNT_PROOF_DRIFT")
        proof = json.loads(source.read_text())
        counted = Counter(e["tool_name"] for e in proof["catalog"])
        identities = {(e["id_namespace"], e["native_id"]) for e in proof["catalog"]}
        if proof["status"] != "complete" or len(identities) != proof["total"] or sum(counted.values()) != proof["total"] or dict(counted) != proof["by_tool"]:
            raise ValueError("REPORT_TOOL_COUNT_CATALOG_MISMATCH")
        return {"status": "complete", "by_tool": proof["by_tool"], "total": proof["total"],
                "transcript_path": transcript.relative_to(root).as_posix(), "basis": proof["basis"],
                "trace_index_sha256": sha256_file(path), "transcript_sha256": ref["sha256"],
                "count_proof_sha256": count_refs[0]["sha256"], "process_trace_status": status}
    calls, omitted = workbuddy_persisted_calls(calls, execution, resource_metrics)
    result = {"status": status, "by_tool": dict(sorted(Counter(calls.values()).items())), "total": len(calls),
              "transcript_path": transcript.relative_to(root).as_posix(),
              "basis": "标准轨迹 tool_call 按单题 call_id 去重，不从 completed 推断工具成功",
              "trace_index_sha256": sha256_file(path), "transcript_sha256": ref["sha256"]}
    if omitted:
        result.update(status="partial", process_trace_status=status, excluded_projection_call_ids=omitted,
                      basis="WorkBuddy 已持久化调用的小计，排除资源回执核实的取消投影")
    return result


def number(value):
    return isinstance(value, (float, int)) and not isinstance(value, bool)


def normalized(key, value, values):
    if not number(value) or re.search(r"(_max$|_calls$|_attempts$|_triggered$|^penalty)", key):
        return None
    if key.endswith("_earned"):
        maximum = values.get(key[:-7] + "_max")
        return min(1, max(0, value / maximum)) if number(maximum) and maximum > 0 else None
    return value if 0 <= value <= 1 else None


def capability_scores(rows, mapping, dimensions=CAPABILITIES):
    result = {}
    for dimension in dimensions:
        scores, eligible = [], 0
        for row in rows:
            keys = [key for key, dims in mapping.get(row["task_id"], {}).items() if dimension in dims]
            if not keys:
                continue
            eligible += 1
            if row.get("rounds"):
                observed = capability_scores(row["rounds"], mapping, dimensions)[dimension]
                if observed["score"] is not None:
                    scores.append(observed["score"])
                continue
            if row["score_status"] != "valid" and row.get('checkpoints',{}).get('independent_capability_eligible') is not True:
                continue
            independent=row.get('checkpoints',{}).get('independent_capabilities',{})
            if independent.get('profile')=='independent-business-capability/v2':
                declared=['llm_judge.'+item['key'] for item in independent['criteria'] if item['dimension']==dimension]
                if set(keys)!=set(declared):raise ValueError('REPORT_INDEPENDENT_V2_MAPPING_DRIFT')
                value=independent['dimensions'].get(dimension,{}).get('score')
                if number(value):scores.append(value)
                continue
            values = row.get("checkpoints", {}).get("capability_values",row.get('checkpoints',{}).get('values',{}))
            mapped = [normalized(key, values.get(key), values) for key in keys]
            # Missing a mapped criterion must not silently improve the task mean.
            if all(value is not None for value in mapped):
                scores.append(sum(mapped) / len(mapped))
        result[dimension] = {"score": sum(scores) / len(scores) if scores else None,
                             "known": len(scores), "total": eligible}
    return result


def _dataset_task_namespace(task_id, contract, dataset):
    series = contract.get("series_id")
    if not isinstance(series, str) or not series:
        return False
    if task_id.startswith(series.replace("-", "_").replace(".", "_") + "_"):
        return True
    # Category-directory releases have no series prefix. Bind this spelling
    # to the frozen dataset family and category; never consult today's catalog.
    match = re.fullmatch(r"\d{2,}_([A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)*)_task_\d{3,}_[a-z0-9_]+", task_id)
    return bool(match and isinstance(dataset, dict)
        and re.fullmatch(r"[0-9a-f]{64}", str(dataset.get("digest", "")))
        and re.fullmatch(re.escape(series) + r"(?:[0-9][a-z0-9._-]*|[-.][a-z0-9][a-z0-9._-]*)?", str(dataset.get("id", "")))
        and match.group(1).lower() == str(contract.get("category", "")).replace("-", "_"))


def dataset_references(data, references):
    """Use dataset-specific metadata from verified private task snapshots only."""
    mapping, categories, order = dict(references["capabilities"]), dict(CATEGORIES), {}
    snapshots, sources = {}, []
    def frozen_rows(rows):
        for row in rows:
            yield row
            yield from frozen_rows(row.get("rounds") or [])
    for row in frozen_rows(data["tasks"]):
        definition = row.get("task_definition") or {}
        contract = definition.get("dataset_report")
        if contract is None:
            continue
        task_id = row["task_id"]
        if (definition.get("status") != "complete" or not re.fullmatch(r"[0-9a-f]{64}", str(definition.get("task_sha256", "")))
                or not isinstance(contract, dict) or contract.get("schema_version") != "wildclawbench.dataset-report-contract/v1"
                or not isinstance(contract.get("series_id"), str)
                or not _dataset_task_namespace(task_id, contract, data.get("dataset"))
                or contract.get("category") != row["category"]
                or not isinstance(contract.get("category_name"), str) or not contract["category_name"].strip()
                or type(contract.get("category_order")) is not int or contract["category_order"] < 0):
            raise ValueError("REPORT_DATASET_METADATA_INVALID")
        original_map = contract.get("checkpoint_capabilities")
        alias_profile = references.get("capability_aliases7") or {}
        aliases = alias_profile.get("aliases", {})
        if (not isinstance(original_map, dict) or not original_map
                or any(not isinstance(dims, list) or any(not isinstance(dim, str) for dim in dims)
                       for dims in original_map.values())):
            raise ValueError("REPORT_DATASET_CAPABILITY_MAP_INVALID")
        task_map = {key: [aliases.get(dim, dim) for dim in dims] for key, dims in original_map.items()}
        if (not task_map
                or any(not isinstance(key, str) or not isinstance(dims, list) or not 1 <= len(dims) <= 2
                       or any(not isinstance(dim, str) or dim not in CAPABILITIES for dim in dims)
                       or len(dims) != len(set(dims))
                       or {"retrieval_verification", "verification_delivery"}.issubset(dims)
                       for key, dims in task_map.items())):
            raise ValueError("REPORT_DATASET_CAPABILITY_MAP_INVALID")
        if task_id in snapshots:
            if contract != snapshots[task_id]:
                raise ValueError("REPORT_DATASET_METADATA_CONFLICT")
            continue
        category = contract["category"]
        if category in order and (categories[category] != contract["category_name"] or order[category] != contract["category_order"]):
            raise ValueError("REPORT_DATASET_CATEGORY_CONFLICT")
        snapshots[task_id] = contract
        categories[category], order[category] = contract["category_name"], contract["category_order"]
        mapping[task_id] = task_map
        sources.append({"task_id": task_id, "series_id": contract["series_id"],
                        "task_sha256": definition["task_sha256"],
                        **({"capability_alias_profile": alias_profile["schema_version"],
                            "capability_aliases": {dim: aliases[dim] for dims in original_map.values()
                                                   for dim in dims if dim in aliases}}
                           if any(dim in aliases for dims in original_map.values() for dim in dims) else {}),
                        "report_contract_sha256": hashlib.sha256(json.dumps(contract, ensure_ascii=False,
                            sort_keys=True, separators=(",", ":")).encode()).hexdigest()})
    return mapping, categories, order, sorted(sources, key=lambda item: item["task_id"])


def table(headers, rows, formats=None, notes=None):
    return {"headers": headers, "rows": rows, "formats": formats or {}, "notes": notes or []}


def resource_display(resource):
    """Keep authoritative total=null, but expose a labelled observed subtotal."""
    value = resource.get("total")
    complete = number(value) and resource.get("status") == "complete"
    if not complete:
        value = resource.get("known_subtotal")
    coverage = resource.get("coverage", {})
    return {"value": value if number(value) else None,
            "status": "complete" if complete else "partial" if number(value) else "unavailable",
            "basis": "total" if complete else "known_subtotal" if number(value) else "unavailable",
            "complete_cases": coverage.get("known", 0),
            "partial_cases": resource.get("partial_case_count", 0),
            "total_cases": coverage.get("total", 0)}


def coverage_label(item):
    known, partial, total = item["complete_cases"], item["partial_cases"], item["total_cases"]
    return f"{known}完整+{partial}部分/{total}" if partial else f"{known}/{total}"


def timing_percentile(values, ratio):
    """Match Web's linear interpolation at (n - 1) * ratio."""
    if not values:
        return None
    ordered = sorted(Decimal(str(v)) for v in values)
    position = (len(ordered) - 1) * Decimal(str(ratio))
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return float(ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower))


def distribution_samples(rows, field):
    """Only complete per-task observations enter a distribution; keep real zero."""
    values = [row["resource"][field].get("value") for row in rows
              if row["resource"][field].get("complete")]
    return [value for value in values if number(value) and math.isfinite(value) and value >= 0]


def distribution_cell(values, task_count, ratio, field):
    return {"value": timing_percentile(values, ratio),
            "status": "complete" if values and len(values) == task_count else "partial" if values else "unavailable",
            "basis": "complete-per-task-observations-only", "metric": field,
            "complete_cases": len(values), "partial_cases": 0, "total_cases": task_count,
            "sample_count": len(values), "denominator": len(values),
            "percentile": ratio, "percentile_method": "linear-interpolation-(n-1)*p"}


def complete_mean(values, count, field):
    """Partial subtotals never enter the sample or its denominator."""
    n = len(values)
    mean = float(sum((Decimal(str(v)) for v in values), Decimal(0)) / n) if n else None
    return {"value": mean, "status": "complete" if n and n == count else "partial" if n else "unavailable",
            "basis": "complete-per-task-observations-only", "metric": field,
            "complete_cases": n, "partial_cases": 0, "total_cases": count,
            "sample_count": n, "denominator": n}


def resource_order(cell, label):
    # Only rank complete units. Keep partial and missing observations in separate groups.
    status = cell["status"]
    return ({"complete": 0, "partial": 1, "unavailable": 2}[status],
            cell["value"] if status == "complete" else 0, label)


def task_timing_comparison(data, labels):
    import maas_model_timing as model_timing
    metric = "agent_duration_seconds"
    prepared = []
    for unit in data["units"]:
        rows = [r for r in data["tasks"] if r["unit_id"] == unit["unit_id"]]
        total = resource_display(unit["resources"][metric])
        values = distribution_samples(rows, metric)
        complete = bool(rows) and len(values) == len(rows) and total["status"] == "complete"
        if complete and not math.isclose(sum(values), total["value"], rel_tol=1e-9, abs_tol=1e-6):
            raise ValueError("REPORT_TASK_TIMING_TOTAL_MISMATCH")
        if complete:
            total["value"] = float(sum((Decimal(str(v)) for v in values), Decimal(0)))
        average = complete_mean(values, len(rows), metric)
        median = distribution_cell(values, len(rows), .5, metric)
        p90 = distribution_cell(values, len(rows), .9, metric)
        model = model_timing.summarize(rows)
        model_cell = {"status": "complete" if model["complete"] else "unavailable", "value": model["total"],
                      "complete_cases": model["known_cases"], "partial_cases": 0, "total_cases": len(rows),
                      "known_subtotal": model["known_subtotal"], "basis": model_timing.PROFILE}
        share = (float(Decimal(str(model["total"])) / Decimal(str(total["value"])))
                 if model["complete"] and complete and total["value"] > 0 else None)
        cells = [total, model_cell, {**model_cell, "value": share}, average, median, p90,
                 {**model_cell, "value": float(Decimal(str(model["total"])) / len(rows)) if model["complete"] else None},
                 {**model_cell, "value": timing_percentile(model["values"], .5) if model["complete"] else None},
                 {**model_cell, "value": timing_percentile(model["values"], .9) if model["complete"] else None}]
        prepared.append((unit, cells, len(values), model))
    prepared.sort(key=lambda item: resource_order(item[1][0], item[0]["unit_id"]))
    view = table(model_timing.HEADERS,
                 [[labels[u["unit_id"]], *[c["value"] for c in cells]] for u, cells, _, _ in prepared],
                 {str(i): "0.00%" if i == 3 else "#,##0.000" for i in range(1, len(model_timing.HEADERS))},
                 ["任务耗时来自原生主任务 agent_duration_seconds，包含已确认失败任务；不使用流程耗时 duration_seconds 替代，也不等同于批次壁钟。",
                  "平均任务耗时只使用计时完整的样本，分母见任务分位数样本列。部分总量仅列已知小计，不参与排名。任务耗时中位数与P50相同，均与P90按有完整原生计时的逐题样本计算，使用排序后(n-1)×p的线性插值；包含已有计时的失败任务。",
                  "中位数/P50/P90的样本覆盖见下表；覆盖不足时标为部分样本统计，不表示70题完整分布或消耗下限。缺失、部分小计、非有限值和负值不进入分位数，未知不补零，实测零保留。",
                  "模型耗时采用关联SID去重后的 maas_cube.perf 累计值(ms÷1000)，包含重试、失败/取消及压缩请求；占比=总模型耗时÷总任务耗时，累计口径在并行请求或服务端尾部处理时可能超过100%。",
                  "模型均值及P50/P90先按每题累计模型耗时计算；仅当前比较范围内请求与ES日志全覆盖时展示完整统计，部分已知小计保留在覆盖审计。其他Harness无法确定时显示“-”。"])
    view["metric_field"] = metric
    view["unit_ids"] = [unit["unit_id"] for unit, _, _, _ in prepared]
    view["percentile_method"] = "linear-interpolation-(n-1)*p"
    view["title"] = "任务耗时对比（完整总量升序，部分和缺失另列）"
    view["model_metric_profile"] = model_timing.PROFILE
    view["cell_annotations"] = {f"{i}:{j}": c for i, (_, cells, _, _) in enumerate(prepared) for j, c in enumerate(cells, 1)}
    view["coverage_table"] = table(["模型@Harness", "任务耗时覆盖", "任务分位数样本", "比较用例数", "模型耗时完整用例", "模型请求ES覆盖"],
                                  [[labels[u["unit_id"]], coverage_label(cells[0]), f"{known}/{cells[0]['total_cases']}", cells[0]["total_cases"],
                                    f"{model['known_cases']}/{len([r for r in data['tasks'] if r['unit_id'] == u['unit_id']])}" if u.get("harness", {}).get("id") == "astronstudio" else "-",
                                    (f"{model['matched_requests']}已知/总数未知" if model["unknown_request_denominator_cases"] else f"{model['matched_requests']}/{model['expected_requests']}") if u.get("harness", {}).get("id") == "astronstudio" else "-"]
                                   for u, cells, known, model in prepared])
    return view


def attach_token_comparison(efficiency):
    """Sort displayed totals together with their coverage and partial markers."""
    rows = efficiency["rows"]
    def order_key(i):
        cell = efficiency["cell_annotations"].get(f"{i}:1")
        status = (cell or {}).get("status", "complete") if rows[i][1] is not None else "unavailable"
        return resource_order({"status": status, "value": rows[i][1]}, rows[i][0])
    order = sorted(range(len(rows)), key=order_key)
    positions = {old: new for new, old in enumerate(order)}
    efficiency["rows"] = [rows[i] for i in order]
    efficiency["cell_annotations"] = {
        f"{positions[int(key.split(':')[0])]}:{key.split(':')[1]}": value
        for key, value in efficiency.get("cell_annotations", {}).items()
    }
    coverage = efficiency.get("coverage_table")
    if coverage:
        if [row[0] for row in coverage["rows"]] != [row[0] for row in rows]:
            raise ValueError("REPORT_TOKEN_COVERAGE_ORDER_MISMATCH")
        coverage["rows"] = [coverage["rows"][i] for i in order]
    efficiency.update(title="Token 对比（完整总量升序，部分和缺失另列）", header_row=2)
    return efficiency


def attach_task_timing(data, efficiency, labels):
    timing = task_timing_comparison(data, labels)
    end = len(efficiency["rows"]) + efficiency.get("header_row", 1)
    end += len(efficiency["notes"]) + 6 + len(efficiency["coverage_table"]["rows"])
    timing["title_row"] = end + 3
    timing["header_row"] = end + 4
    timing_end = timing["header_row"] + len(timing["rows"])
    timing["coverage_title_row"] = timing_end + len(timing["notes"]) + 5
    timing["render_end_row"] = timing["coverage_title_row"] + 1 + len(timing["coverage_table"]["rows"])
    efficiency["timing_table"] = timing
    efficiency["render_row_count"] = timing["render_end_row"]
    return timing


def paired_token_measure(rows, fields, *, ratio=False):
    """Use the same task/source coverage for every operand; never zero-fill."""
    totals = [0 for _ in fields]
    complete_cases = partial_cases = 0
    for row in rows:
        observations = [row["resource"][field] for field in fields]
        values = [o.get("value") if o.get("complete") else o.get("known_subtotal") for o in observations]
        if not all(number(value) for value in values):
            continue
        complete = all(o.get("complete") for o in observations)
        signatures = [(o.get("coverage", {}).get("known"), o.get("coverage", {}).get("total"), o.get("coverage", {}).get("unit")) for o in observations]
        aligned_partial = (len(set(signatures)) == 1 and signatures[0][0] is not None
                           and signatures[0][0] > 0 and signatures[0][2] is not None)
        if not complete and not aligned_partial:
            continue
        if any(value < 0 for value in values) or sum(values[1:]) > values[0]:
            raise ValueError("REPORT_CACHE_EXCEEDS_INPUT")
        totals = [a + b for a, b in zip(totals, values)]
        if complete:
            complete_cases += 1
        else:
            partial_cases += 1
    count = complete_cases + partial_cases
    value = (totals[1] / totals[0] if totals[0] > 0 else None) if ratio else (totals[0] - sum(totals[1:]) if count else None)
    return {"value": value,
            "status": "unavailable" if value is None else "complete" if complete_cases == len(rows) else "partial",
            "basis": "paired-same-task-and-source-coverage",
            "complete_cases": complete_cases, "partial_cases": partial_cases, "total_cases": len(rows),
            "operand_fields": list(fields), "operand_subtotals": totals if count else None}


def scoring_coverage(tasks, labels):
    units = []
    valid_sets = []
    for unit_id, label in labels.items():
        rows = [row for row in tasks if row["unit_id"] == unit_id]
        counts = Counter(row["score_status"] for row in rows)
        valid_ids = sorted(row["task_id"] for row in rows if row["score_status"] == "valid")
        valid_sets.append(frozenset(valid_ids))
        units.append({"unit_id": unit_id, "label": label, "task_run_count": len(rows),
                      "valid_score_count": counts["valid"], "evaluation_error_count": counts["evaluation_error"],
                      "unscored_count": counts["unscored"], "valid_task_ids": valid_ids})
    counts = Counter(row["score_status"] for row in tasks)
    identical = len(set(valid_sets)) <= 1
    note = (f"本版保留 {len(tasks)} 项任务运行：有效评分 {counts['valid']} 项，"
            f"评测异常 {counts['evaluation_error']} 项，未评分 {counts['unscored']} 项。")
    if not identical:
        note += "各单元均分来自不同有效题目子集，仅作当前评分覆盖下的描述，不能据此对完整评测集排名。"
    return {"task_run_count": len(tasks), "valid_score_count": counts["valid"],
            "evaluation_error_count": counts["evaluation_error"], "unscored_count": counts["unscored"],
            "valid_task_sets_identical": identical, "units": units, "note": note}


def harness_execution_error(row):
    status = row["execution_status"]
    return status == "candidate_error" or (
        status == "cancelled"
        and row.get("harness", {}).get("id") == "astronstudio"
        and (row.get("execution_error") or {}).get("code") == "ASTRONSTUDIO_TURN_INTERRUPTED"
    )


def verified_model_scope(rows):
    undispatched = [row for row in rows if row.get('lineage',{}).get('execution_not_dispatched') is True
        and row.get('execution_phase') == 'FAILED' and row.get('execution_status') == 'infrastructure_error'
        and row['model'].get('actual_id') is None]
    considered = [row for row in rows if row not in undispatched]
    models = {row['model'].get('actual_id') for row in considered
              if row['model'].get('verification_status') == 'verified'}
    known = bool(considered) and len(models) == 1 and None not in models and all(
        row['model'].get('verification_status') == 'verified' for row in considered)
    return models, known, len(considered), len(undispatched)


def request_scope(unit):
    harness = unit.get("harness", {}).get("id")
    return {
        "astronstudio": "主任务，按原生用量增量推算",
        "workbuddy": "主会话及已绑定子会话，按消息 ID 去重",
        "qwenwork": "绑定的主会话，按已完成响应的请求 ID 去重",
        "doubaowork": "主会话，未提供 Token 和请求数",
        "opencode": "含任务下的子会话，按 step-finish 计请求",
        "deepseek-harness": "含归档子会话，按带用量的模型响应计数",
        "claudecode": "原生汇总及可关联子调用，缺少请求事件时按消息推算",
        "codex": "绑定会话，按用量增量推算",
    }.get(harness, "仅计原执行可观察记录")


def build_views(data, references):
    import report_case_views
    import report_display
    mapping7, category_labels, category_order, dataset_sources = dataset_references(data, references)
    mapping5 = references.get("capabilities5", {})
    has5 = any(row["task_id"] in mapping5 for row in data["tasks"])
    has7 = any(row["task_id"] in mapping7 for row in data["tasks"])
    dimensions = CAPABILITIES5 if has5 and not has7 else CAPABILITIES
    capability_mapping = mapping5 if dimensions is CAPABILITIES5 else mapping7
    units = sorted(data["units"], key=lambda u: (u["score"]["mean_score"] is None, -(u["score"]["mean_score"] or 0), u["unit_id"]))
    prepared, labels = [], Counter()
    overrides = data.get("display_overrides", {})
    if not isinstance(overrides, dict) or not isinstance(overrides.get("unit_model_labels", {}), dict):
        raise ValueError("REPORT_DISPLAY_OVERRIDES_INVALID")
    known_units = {u["unit_id"] for u in units}
    for unit_id, entry in overrides.get("unit_model_labels", {}).items():
        if unit_id not in known_units or not isinstance(entry, dict) or not isinstance(entry.get("label"), str) or not entry["label"].strip() or not entry.get("reason"):
            raise ValueError("REPORT_DISPLAY_OVERRIDE_SCOPE_INVALID")
    platform_report = data.get("schema_version") in {
        "wildclawbench.platform-general-report/v1", "wildclawbench.platform-general-report/v2",
        "wildclawbench.unified-report/v2",
    }
    client_conditions = {row["unit_id"]: row for row in (data.get("comparison") or {}).get("units", [])}
    applied_overrides = {}
    for unit in units:
        rows = [row for row in data["tasks"] if row["unit_id"] == unit["unit_id"]]
        model_rows = [round_row for row in rows for round_row in (row.get("rounds") or [row])]
        verified = [row["model"]["actual_id"] for row in model_rows
                    if row["model"].get("verification_status") == "verified" and row["model"].get("actual_id")]
        readback = f"{len(verified)}/{len(model_rows)} 轮"
        if verified:
            readback += " · " + " / ".join(sorted(set(verified)))
        display = unit.get("unit_display", {}) if platform_report else {}
        if platform_report:
            model = display.get("model") or configured_model_name(unit["model"], references)
            if connection := unit.get("custom_model"):
                model = f"三方 · {connection['display_name']} · {connection['provider_name']}"
        else:
            models, known, dispatched_count, undispatched_count = verified_model_scope(rows)
            model_id = next(iter(models)) if known else None
            model = references["models"].get(model_id, model_id) if known else ("混合模型" if len(models - {None}) > 1 else "未知模型")
            if known and undispatched_count:
                model += f"（{dispatched_count}题已核验，{undispatched_count}题未派发）"
        requested_label = overrides.get("unit_model_labels", {}).get(unit["unit_id"])
        if requested_label and not platform_report:
            model = requested_label["label"]
            applied_overrides[unit["unit_id"]] = dict(requested_label)
        if not platform_report and unit.get("execution_options",{}).get("max_mode") is not None:
            model += " · Max开启" if unit["execution_options"]["max_mode"] else " · Max关闭"
        harness_id = unit["harness"]["id"]
        harness = display.get("harness") or references["harnesses"].get(harness_id, HARNESSES.get(harness_id, harness_id))
        version = unit["harness"].get("version")
        if platform_report:
            conditions = client_conditions.get(unit["unit_id"], {})
            versions = conditions.get("client_versions") or [
                row["harness"].get("version") for row in model_rows
            ]
            known_versions = {value for value in versions if value}
            if len(known_versions) > 1 or conditions.get("client_version_status") == "conflicting_records":
                version = None
            elif known_versions:
                version = next(iter(known_versions))
        if version:
            harness += " " + str(version)
        label = "-".join([f"{model}@{harness}", *display.get("tags", [])])
        if data.get("scene") == "workflow" and display.get("preprocessing") and not display.get("tags"):
            label += " · " + display["preprocessing"]
        labels[label] += 1
        prepared.append((unit, rows, label, readback))
    overview, efficiency, tools, dimension_coverage, metadata = [], [], [], [], []
    overview_cells, efficiency_cells, tool_cells = {}, {}, {}
    tool_groups = []
    overview_coverage, efficiency_coverage, resource_display_by_unit = [], [], {}
    reconnect_coverage = []
    labels_by_id, caps = {}, {}
    for unit, rows, label, readback in prepared:
        if labels[label] > 1 and (not platform_report or data.get("scene") == "workflow"):
            if data.get("scene") == "workflow" and unit.get("unit_display", {}).get("tags"):
                if environment := unit["unit_display"].get("preprocessing"):
                    label += " · " + environment
            label += f"〔{unit['unit_id']}〕"
        labels_by_id[unit["unit_id"]] = label
        resources, score = unit["resources"], unit["score"]
        display_metrics = {key: resource_display(value) for key, value in resources.items()}
        total = lambda key: display_metrics[key]["value"]
        n = len(rows)
        completed = sum(row["execution_status"] == "completed" for row in rows)
        errors = sum(harness_execution_error(row) for row in rows)
        anomalies = sum(row["execution_status"] == "infrastructure_error" or row["score_status"] == "evaluation_error" for row in rows)
        overview.append([label, score["mean_score"] * 100 if score["mean_score"] is not None else None,
                         n, completed, errors, anomalies, completed/n if n else None,
                         score["valid_score_count"], score["unscored_count"], total("total_tokens"), total("request_count"),
                         total("call_count"), total("agent_duration_seconds"), total("duration_seconds")])
        row_index = len(overview) - 1
        overview_fields = ["total_tokens", "request_count", "call_count", "agent_duration_seconds", "duration_seconds"]
        for col, field in enumerate(overview_fields, 9):
            overview_cells[f"{row_index}:{col}"] = {**display_metrics[field], "metric": field}
            if field == "request_count":
                overview_cells[f"{row_index}:{col}"]["inferred_rounds"] = unit["resources"][field].get("inferred_rounds", 0)
        overview_coverage.append([label, *[coverage_label(display_metrics[field]) for field in overview_fields],
                                  unit["resources"]["request_count"].get("inferred_rounds", 0),
                                  request_scope(unit)])
        cached, inputs, writes = total("cache_read_input_tokens"), total("input_tokens"), total("cache_creation_input_tokens")
        ordinary = paired_token_measure(rows, ["input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"])
        hit_rate = paired_token_measure(rows, ["input_tokens", "cache_read_input_tokens"], ratio=True)
        samples = distribution_samples(rows, "total_tokens")
        average = complete_mean(samples, n, "total_tokens")
        token_median = distribution_cell(samples, n, .5, "total_tokens")
        efficiency.append([label, total("total_tokens"), average["value"],
                           token_median["value"], inputs, ordinary["value"], cached, writes, total("output_tokens"), hit_rate["value"]])
        efficiency_items = [display_metrics["total_tokens"], average, token_median, display_metrics["input_tokens"], ordinary,
                            display_metrics["cache_read_input_tokens"], display_metrics["cache_creation_input_tokens"],
                            display_metrics["output_tokens"], hit_rate]
        for col, item in enumerate(efficiency_items, 1):
            efficiency_cells[f"{row_index}:{col}"] = item
        efficiency_coverage.append([label, *[coverage_label(item) for item in efficiency_items]])
        # Count each execution once, even when the client retried several times.
        reconnects = [r["resource"]["request_count"].get("reconnect_count")
                      for row in rows for r in (row.get("rounds") or [row])]
        known = [n for n in reconnects if type(n) is int and n >= 0]
        reconnect_coverage.append(f"{sum(n > 0 for n in known)}/{len(known)}" if known else None)
        resource_display_by_unit[unit["unit_id"]] = {"metrics": display_metrics, "average_tokens": average,
                                                    "median_tokens": token_median, "ordinary_input_tokens": ordinary, "cache_hit_rate": hit_rate}
        caps[unit["unit_id"]] = capability_scores(rows, capability_mapping, dimensions)
        grouped, known = Counter(), 0
        for row in rows:
            detail = row.get("tool_calls", {})
            if detail.get("status") == "complete" and detail.get("total") == row["resource"]["call_count"]["value"]:
                known += 1
            grouped.update(detail.get("by_tool", {}))
        group_start = len(tools)
        tool_cells[f"{len(tools)}:2"] = {**display_metrics["call_count"], "metric": "call_count"}
        tools.append([label, "全部工具", total("call_count"), coverage_label(display_metrics["call_count"])])
        tools.extend([label, name, count, "计数完整" if known == n else "部分计数"] for name, count in sorted(grouped.items(), key=lambda item: (-item[1], item[0])))
        tool_groups.append({"unit_id": unit["unit_id"], "title": label,
            "headers": ["模型@Harness", "工具", "调用数", "计数覆盖"],
            "rows": tools[group_start:], "formats": {},
            "cell_annotations": {"0:2": dict(display_metrics["call_count"])} })
        judges = "; ".join(f"{group['protocol'] or '未评分'} / {group['model'] or '-'} / {group['reasoning_effort'] or '-'}: {group['frozen_task_run_count']}"
                           for group in unit["judge_groups"])
        metadata.append([unit["unit_id"], label, unit["model"].get("requested_id"),
                         " / ".join(str(unit["harness"].get(key) or "-") for key in ("id", "platform", "version")), judges, readback])
    views = {
        "总览": table(["模型@Harness", "总平均分", "用例数", "正常完成数", "执行错误数", "评测异常数", "完成率", "有效评分数", "未评分数",
                       "总 Token", "总请求数", "工具调用数", "总任务耗时(s)", "流程耗时(s)"], overview,
                      {"1": "0.00", "6": "0.00%", "12": "#,##0.000", "13": "#,##0.000"},
                      ["得分为百分制，均值只含有效评分；真实零分保留，评测异常和未评分不补零。",
                       "执行错误数统计被测 Harness 执行报错及已识别的原生中断，按用例去重。完成率=原生正常完成数/冻结用例数。执行状态和评分状态分别统计。",
                       "任务耗时=原生主任务时长之和；新流程计时 Profile 从 Prompt 发送至本机确认终态，包含发送、排队与观察等待，排除发送前准备及评分、报告。历史不同边界须按补充审计复算。总请求数按客户端可观测模型响应/请求口径；AstronStudio 为 usage 更新推算，Loomy 沿用 OpenCode CLI 的原生 step-finish 记录数，不包含无 step-finish 的失败请求或未观测 HTTP 重试。",
                       "星号或浅黄色背景表示部分统计的已知小计，完整总量仍未知；覆盖用例数见下表。缺失部分不按 0 填充，无任何可用数据时显示 -。"]),
        "效率对比": table(["模型@Harness", "总 Token", "平均 Token", "中位数Token", "输入 Token（含缓存）", "普通输入 Token", "缓存命中输入 Token", "缓存写入输入 Token", "输出 Token", "缓存命中率"],
                          efficiency, {"2": "#,##0.00", "3": "#,##0.00", "9": "0.00%"},
                          ["星号或浅黄色背景表示部分统计。平均 Token 仅按完整样本计算，分母见覆盖表。部分总量仅列已知小计，不参与排名。",
                           "中位数Token只使用总Token记录完整的逐题样本，包含有完整用量的失败任务；部分小计及缺失不进入排序，实测零保留。部分样本中位数不是全量精确值或下限，覆盖见下表。",
                           "输入 Token（含缓存）直接展示可核验的输入统计。普通输入=输入−缓存命中−缓存写入，仅使用三个字段来源覆盖一致的用例。",
                           "缓存命中输入为 Cache Read，缓存写入输入为 Cache Write；缺失显示-，不默认零。写入或命中缺失且无独立普通输入字段时，普通输入也显示-。",
                           "缓存命中率只在同一用例、相同原生覆盖的输入与命中统计上计算：命中小计/输入小计。部分统计仅代表已知样本，样本范围见下表；不平均逐题比例。"]),
    }
    views["总览"]["cell_annotations"] = overview_cells
    score_coverage = scoring_coverage(data["tasks"], labels_by_id)
    views["总览"]["notes"].insert(0, score_coverage["note"])
    views["总览"]["coverage_table"] = table(["模型@Harness", "Token覆盖", "请求覆盖", "工具覆盖", "任务耗时覆盖", "流程耗时覆盖", "推算请求轮次", "资源统计范围"], overview_coverage,
        notes=["模型请求统计可观测响应，未关联子会话及不可观测 HTTP 重试不计入。任务耗时仅计主任务，子会话并行时间不重复相加。"])
    views["效率对比"]["cell_annotations"] = efficiency_cells
    views["效率对比"]["coverage_table"] = table(["模型@Harness", "总Token覆盖", "平均Token覆盖", "中位数Token样本", "输入覆盖", "普通输入覆盖", "缓存命中覆盖", "缓存写入覆盖", "输出覆盖", "命中率样本"], efficiency_coverage)
    if any(reconnect_coverage):
        coverage = views["效率对比"]["coverage_table"]
        coverage["headers"].append("发生重连的轮次")
        for row, count in zip(coverage["rows"], reconnect_coverage):
            row.append(count or "—")
        views["效率对比"]["notes"].append(
            "重连列为发生流式重连的轮次占可核验轮次的比例。Token 与请求数只统计客户端已上报且对账一致的用量，"
            "重连时未返回用量的尝试不计入。")
    for name, key, names in [("分类对比", "category", category_labels), ("难度对比", "difficulty", {}), ("模态对比", "modality", MODALITIES)]:
        groups = sorted({row.get(key) or "unknown" for row in data["tasks"]})
        if key == "category" and category_order:
            groups.sort(key=lambda group: (0, category_order[group], group) if group in category_order else (1, 0, group))
        frozen_counts = {g: len({row["task_id"] for row in data["tasks"] if (row.get(key) or "unknown") == g}) for g in groups}
        table_rows = []
        for unit, rows, _, _ in prepared:
            label = labels_by_id[unit["unit_id"]]
            cells = []
            for group in groups:
                matching = [row for row in rows if (row.get(key) or "unknown") == group]
                values = [row["total_score"] for row in matching if row["score_status"] == "valid"]
                cells.append(sum(values)/len(values)*100 if values else None)
                dimension_coverage.append([label, name, names.get(group, group), len(values), len(matching)])
            table_rows.append([label, unit["score"]["mean_score"]*100 if unit["score"]["mean_score"] is not None else None, *cells])
        headings = [f"{names.get(g, g) if g in category_order else CATEGORY_PREFIXES.get(g, g.split('_')[0]) + '_' + names.get(g, g)}平均分({frozen_counts[g]}例)" if key == "category"
                    else f"{g}平均分({frozen_counts[g]}例)" if key == "difficulty"
                    else names.get(g, g) for g in groups]
        views[name] = table(["模型@Harness", "总平均分", *headings], table_rows,
                            {str(i): "0.00" for i in range(1, len(groups)+2)}, ["分数为百分制；有效样本数/冻结样本数见资源覆盖与异常。无样本显示—，不补零。"])
        if key in {"category", "difficulty"}:
            views[name]["group_task_counts"] = frozen_counts
            views[name]["notes"].append("表头例数为冻结的唯一用例数，参评单元不重复计数；有效评分样本数另列于覆盖统计。")
    cap_rows = []
    for unit, rows, _, _ in prepared:
        label = labels_by_id[unit["unit_id"]]
        values = caps[unit["unit_id"]]
        cap_rows.append([label, unit["score"]["mean_score"]*100 if unit["score"]["mean_score"] is not None else None,
                         *[values[key]["score"]*100 if values[key]["score"] is not None else None for key in dimensions]])
        dimension_coverage.extend([label, "Agent能力对比", dimensions[key], value["known"], value["total"]] for key, value in values.items())
    views["Agent能力对比"] = table(["模型@Harness", "总平均分", *dimensions.values()], cap_rows,
                                      {str(i): "0.00" for i in range(1, len(dimensions)+2)},
                                      ["按独立的五维映射统计。" if dimensions is CAPABILITIES5 else "按七维检查点映射统计；注册数据集使用经验证的冻结题面映射，旧题使用随发行冻结的公共映射。",
                                       "任务内映射检查点取均值，再对任务均值取平均。缺失映射检查点不补分，不使用整题总分代替。",
                                       "无涉及任务的维度显示—；本表不依据少量样本自动判定强项或短板。"])
    caps5 = {}
    if has5 and has7:
        rows5 = []
        for unit, rows, _, _ in prepared:
            values = capability_scores(rows, mapping5, CAPABILITIES5)
            caps5[unit["unit_id"]] = values
            label = labels_by_id[unit["unit_id"]]
            rows5.append([label, *[values[key]["score"] * 100 if values[key]["score"] is not None else None for key in CAPABILITIES5]])
            dimension_coverage.extend([label, "Agent五维能力对比", CAPABILITIES5[key], v["known"], v["total"]] for key, v in values.items())
        views["Agent五维能力对比"] = table(["模型@Harness", *CAPABILITIES5.values()], rows5,
            {str(i): "0.00" for i in range(1, 6)}, ["新五维与旧七维分别统计，不跨体系折算或合并。"])
    views["工具调用对比"] = table(["模型@Harness", "工具", "调用数", "计数覆盖"], tools, notes=["按原生调用 ID 或远程工具块 ID 去重计数。计数完整不代表每次调用的参数、结果内容与顺序均完整；调用次数不等于执行成功次数。"])
    views["工具调用对比"]["cell_annotations"] = tool_cells
    if any(v["status"] == "partial" for v in tool_cells.values()):
        views["工具调用对比"]["notes"].append("星号或浅黄色背景表示部分计数，未验证部分不补零。")
    for name, annotations in [("总览", overview_cells), ("效率对比", efficiency_cells)]:
        if not any(v["status"] == "partial" for v in annotations.values()):
            views[name]["notes"] = [s for s in views[name]["notes"] if not s.startswith("星号或浅黄色")]
            views[name]["notes"].append("各指标的完整统计用例数见下表；客户端未暴露的字段显示 -。" + ("平均 Token 仅按完整样本计算。" if name == "效率对比" else ""))
    import report_run_audit
    report_run_audit.attach_notes(data, views, labels_by_id)
    attach_token_comparison(views["效率对比"])
    attach_task_timing(data, views["效率对比"], labels_by_id)
    cursor = 1
    for group in tool_groups:
        group.update(title_row=cursor, header_row=cursor + 1, data_start_row=cursor + 2,
                     data_end_row=cursor + 1 + len(group["rows"]))
        cursor = group["data_end_row"] + 2
    views["工具调用对比"].update(layout="grouped_tools", groups=tool_groups,
                                 render_row_count=min(cursor + len(views["工具调用对比"]["notes"]), 160))
    order = ["总览", "效率对比", "分类对比", "难度对比", "Agent能力对比", "模态对比", "工具调用对比"]
    import report_failure_policy
    if report_failure_policy.attach_views(data, views, labels_by_id):
        order.append('端到端计分')
    if has5 and has7:
        order.insert(5, "Agent五维能力对比")
    presentation = {"schema_version": "wildclawbench.general-report-views/v1", "tables": {key: views[key] for key in order},
            **({} if data.get("resource_round_view") else report_case_views.build_case_views(
                data, units, labels_by_id, table, category_labels, MODALITIES, category_order)),
            "sheet_order": order,
            "unit_labels": labels_by_id, "dimension_coverage": dimension_coverage, "unit_metadata": metadata,
            "score_coverage": score_coverage,
            "reference_sources": references["sources"],
            **({"dataset_reference_sources": dataset_sources} if dataset_sources else {}),
            "capability_coverage": caps, "resource_display": resource_display_by_unit,
            "capability_profile": "general5" if dimensions is CAPABILITIES5 else "legacy7",
            **({"capability_coverage5": caps5} if caps5 else {}),
            "display_overrides": applied_overrides,
            "display_overrides_sha256": hashlib.sha256(json.dumps(overrides, ensure_ascii=False, sort_keys=True).encode()).hexdigest() if overrides else None}
    presentation = report_display.apply_pending_review(data, presentation)
    return _legal_business_reader().attach(data, presentation, references, table)
