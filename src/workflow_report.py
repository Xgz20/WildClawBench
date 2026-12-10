"""WF50-only statistics over frozen execution and scoring observations."""
from collections import defaultdict
from math import ceil, isfinite
from statistics import mean, median

from . import report_layouts


DATASET = "wf50"
DATASET_SIZE = 50
CATEGORIES = {
    "repository_generation": "仓库构建",
    "iterative_development": "迭代开发",
    "business_operations": "企业运营",
    "financial_accounting": "财务会计",
    "legal_analysis": "法律分析",
}
ALIASES = {"repo_build": "repository_generation", "iteration": "iterative_development",
           "operations": "business_operations", "finance": "financial_accounting", "legal": "legal_analysis"}


def category_label(category):
    return CATEGORIES.get(ALIASES.get(category, category), category)


def token_usage(row):
    if not isinstance(row, dict):
        return None
    counts = {field: row.get(field) for field in ("input_tokens", "output_tokens", "total_tokens")}
    if not all(type(number) is int and number >= 0 for number in counts.values()):
        return None
    if counts["input_tokens"] + counts["output_tokens"] != counts["total_tokens"]:
        return None
    return counts


def claude_observation(receipt):
    if not isinstance(receipt, dict):
        return {}
    totals = {}
    runs = receipt.get("native_workflow_runs")
    if not isinstance(runs, list):
        return {}
    for record in runs:
        if not isinstance(record, dict):
            return {}
        run_id, count = record.get("runId"), record.get("agentCount")
        if not isinstance(run_id, str) or not run_id or type(count) is not int or count < 0:
            return {}
        if totals.setdefault(run_id, count) != count:
            return {}
        progress = record.get("workflowProgress")
        if isinstance(progress, list):
            agents = {str(node["agentId"]) if isinstance(node.get("agentId"), (str, int)) and node["agentId"] else ("index", index)
                      for index, node in enumerate(progress) if isinstance(node, dict) and node.get("type") == "workflow_agent"}
            if agents and len(agents) != count:
                return {}
    usage = receipt.get("workflow_token_usage")
    return {"subagents": sum(totals.values()), "workflow_calls": len(totals), "basis": "ClaudeCode 原生 Workflow 节点",
            "tokens": token_usage(usage) if isinstance(usage, dict) and usage.get("includes_all_agents") is True else None}


def belongs_to_thread(main_thread_id, parents):
    """Resolve direct and nested descendants without admitting another root."""
    children = defaultdict(list)
    for identifier, parent in parents.items():
        children[parent].append(identifier)
    selected, frontier = {main_thread_id}, [main_thread_id]
    while frontier:
        child_ids = children[frontier.pop()]
        if selected.intersection(child_ids):
            return set()
        selected.update(child_ids)
        frontier.extend(child_ids)
    return selected


def astudio_observation(main_thread_id, trajectories, *, complete):
    if not complete or not isinstance(main_thread_id, str) or not main_thread_id:
        return {}
    sessions = {}
    for events in trajectories:
        metadata = [event.get("payload") for event in events if event.get("type") == "session_meta"]
        if len(metadata) != 1 or not isinstance(metadata[0], dict):
            return {}
        identifier = metadata[0].get("id")
        parent = metadata[0].get("parent_thread_id")
        if not isinstance(identifier, str) or not identifier or (parent is not None and not isinstance(parent, str)):
            return {}
        samples = []
        for event in events:
            payload = event.get("payload")
            if not isinstance(payload, dict) or payload.get("type") != "token_count":
                continue
            info = payload.get("info")
            if isinstance(info, dict) and (usage := token_usage(info.get("total_token_usage"))) is not None:
                samples.append(usage)
        usage = max(samples, key=lambda item: item["total_tokens"]) if samples else None
        if identifier in sessions:
            previous_parent, previous_usage = sessions[identifier]
            if previous_parent != parent:
                return {}
            if previous_usage and (usage is None or previous_usage["total_tokens"] > usage["total_tokens"]):
                usage = previous_usage
        sessions[identifier] = (parent, usage)
    if main_thread_id not in sessions:
        return {}
    selected = belongs_to_thread(main_thread_id, {identifier: parent for identifier, (parent, _) in sessions.items()})
    if not selected:
        return {}
    usages = [sessions[identifier][1] for identifier in selected]
    tokens = {key: sum(row[key] for row in usages) for key in usages[0]} if all(usages) else None
    return {"subagents": len(selected) - 1, "tokens": tokens, "basis": "AStudio 归属本题的实际子会话"}


def _score_summary(rows):
    valid = [row["total_score"] for row in rows if row["score_status"] == "valid"]
    return [len(valid), mean(valid) * 100 if valid else None,
            sum(score == 1 for score in valid) / len(valid) if valid else None]


def _value(observation):
    value = (observation or {}).get("value")
    return value if type(value) in (int, float) and isfinite(value) and value >= 0 else None


def _table(headers, rows, formats=None, notes=()):
    value = {"headers": headers, "rows": rows, "formats": formats or {}, "notes": list(notes)}
    value["render_blocks"] = report_layouts.blocks(value)
    return value


def add_tables(report):
    overview, scenes, details = [], [], []
    for unit in report["units"]:
        identifier, label = unit["unit_id"], unit["label"]
        rows = [row for row in report["rounds"] if row["unit_id"] == identifier]
        cases = [row for row in report["tasks"] if row["unit_id"] == identifier]
        valid, score, full = _score_summary(cases)
        elapsed = []
        observed_tokens = []
        by_category = defaultdict(list)
        for case in cases:
            by_category[case["category"]].append(case)
        for category, items in by_category.items():
            scenes.append([label, category_label(category), len(items), *_score_summary(items)])
        for row in rows:
            workflow = row.get("workflow") or {}
            tokens = workflow.get("tokens") or {}
            duration = _value(row["resource"].get("agent_duration_seconds"))
            if duration is not None:
                elapsed.append(duration)
            if tokens:
                observed_tokens.append(tokens)
            error = row.get("invalid_reason") or row.get("execution_error")
            if isinstance(error, dict):
                error = error.get("code") or error.get("message")
            checks = (row.get("checkpoints") or {}).get("values", {})
            acceptance = {0: "未通过", 1: "通过"}.get(checks.get("native_acceptance"))
            deductions = ", ".join(f"{key} {value:.1%}" for key, value in sorted(checks.items())
                                   if key not in {"overall_score", "native_acceptance", "full_success"}
                                   and type(value) in (int, float) and 0 <= value < 1)
            details.append([
                label, row["task_id"], row["run_index"], category_label(row["category"]),
                row["total_score"] * 100 if row["score_status"] == "valid" else None,
                row["execution_status"], row["score_status"], duration,
                tokens.get("input_tokens", "未核实"), tokens.get("output_tokens", "未核实"),
                tokens.get("total_tokens", "未核实"), workflow.get("subagents", "未核实"),
                workflow.get("workflow_calls", "未核实"), workflow.get("basis", "原生证据不足"),
                acceptance, deductions or None, error,
            ])
        elapsed.sort()
        overview.append([label, str(valid) + "/" + str(len(cases)), str(valid) + "/" + str(DATASET_SIZE), score, full,
                         len(elapsed), mean(elapsed) if elapsed else None, median(elapsed) if elapsed else None,
                         elapsed[ceil(len(elapsed) * .9) - 1] if elapsed else None,
                         sum(row["execution_status"] == "failed" for row in rows),
                         sum(row["execution_status"] == "timeout" for row in rows),
                         sum(row["score_status"] == "evaluation_error" for row in rows), len(observed_tokens),
                         *(sum(item[key] for item in observed_tokens) if observed_tokens else None
                           for key in ("input_tokens", "output_tokens", "total_tokens"))])
    tables = {
        "Workflow 指标": _table(["比较对象", "样本评分覆盖", "题库评分覆盖", "质量均分／100", "满分率", "耗时已核实轮次",
                                 "平均耗时（秒）", "中位耗时（秒）", "P90（秒）", "执行失败（轮）", "超时（轮）", "评分异常（轮）",
                                 "Token 已核实轮次", "输入 Token 合计", "输出 Token 合计", "总 Token 合计"],
                                overview, {"3": "0.00", "4": "0.00%", "6": "0.00", "7": "0.00", "8": "0.00"},
                                ["满分率分母为有效评分题数。P90 取最近秩。耗时与 Token 合计均按各自已核实轮次计算。"]),
        "Workflow 分类": _table(["比较对象", "场景", "选题数", "已评分数", "质量均分／100", "满分率"], scenes,
                                {"4": "0.00", "5": "0.00%"}),
        "Workflow 逐题": _table(["比较对象", "题号", "轮次", "场景", "质量分／100", "执行结果", "评分结果", "整题耗时（秒）",
                                 "输入 Token", "输出 Token", "总 Token", "子 Agent 数", "Workflow 调用数", "子 Agent 口径",
                                 "原始验收", "扣分检查点", "异常原因"],
                                details, {"4": "0.00", "7": "0.00"},
                                ["ClaudeCode 统计原生 Workflow 节点。AStudio 统计归属于主会话的实际子会话。"
                                 "Token 仅在能确认覆盖主会话与全部子会话时填写。"]),
    }
    report["presentation"]["tables"].update(tables)
    report["presentation"]["sheet_order"] = [*tables, *report["presentation"]["sheet_order"]]
