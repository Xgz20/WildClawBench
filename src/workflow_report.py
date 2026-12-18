"""WF50-only statistics over frozen execution and scoring observations."""
from collections import Counter, defaultdict
import json
from math import ceil, isfinite
from statistics import mean, median

from . import report_layouts


DATASET = "wf50"
DATASET_SIZE = 50
TRIGGER_LABELS = {
    "triggered": "已触发",
    "not_triggered": "未触发",
    "attempted_not_started": "尝试触发但未启动",
    "unverified": "未核实",
}
OUTCOMES = {"completed": "完成", "failed": "失败", "stopped": "停止", "cancelled": "取消",
            "interrupted": "中断", "blocked": "受阻", "unknown": "终态未核实"}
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


def _trigger(runs, calls, rejected, *, complete):
    """Count starts independently of the outcome of the task or the workflow."""
    if runs:
        status = "triggered"
    elif calls and rejected == calls:
        status = "attempted_not_started"
    elif complete and calls == 0:
        status = "not_triggered"
    else:
        status = "unverified"
    return {"trigger_status": status, "workflow_calls": calls, "started_runs": len(runs),
            "rejected_calls": rejected, "runs": runs, "complete": complete}


def _outcome(status):
    if status == "killed":
        return "stopped"
    return status if isinstance(status, str) and status in OUTCOMES else "unknown"


def claude_observation(receipt):
    if not isinstance(receipt, dict):
        return {}
    totals, outcomes = {}, {}
    runs = receipt.get("native_workflow_runs")
    if not isinstance(runs, list):
        return {}
    for record in runs:
        if not isinstance(record, dict):
            return {}
        run_id, count = record.get("runId"), record.get("agentCount")
        if not isinstance(run_id, str) or not run_id:
            return {}
        if count is not None and (type(count) is not int or count < 0):
            return {}
        if totals.setdefault(run_id, count) != count:
            return {}
        status = _outcome(record.get("status"))
        if run_id not in outcomes or status != "unknown":
            outcomes[run_id] = status
        progress = record.get("workflowProgress")
        if isinstance(progress, list):
            agents = set()
            for index, node in enumerate(progress):
                if not isinstance(node, dict) or node.get("type") != "workflow_agent":
                    continue
                identifier = node.get("agentId")
                ordinal = node.get("index")
                if isinstance(identifier, (str, int)) and identifier:
                    agents.add(str(identifier))
                else:
                    agents.add(("index", ordinal if type(ordinal) is int else index))
            if agents and count != len(agents):
                totals[run_id] = None
    calls = receipt.get("workflow_call_count", len(totals))
    rejected = receipt.get("workflow_rejected_count", 0)
    if type(calls) is not int or type(rejected) is not int or not 0 <= rejected <= calls:
        return {}
    complete = receipt.get("workflow_trace_complete", True) is True
    trigger = _trigger(outcomes, calls, rejected, complete=complete)
    usage = receipt.get("workflow_token_usage")
    agents = sum(totals.values()) if None not in totals.values() and (totals or complete) else None
    return {**trigger, "subagents": agents, "basis": "ClaudeCode 原生 Workflow 节点",
            "tokens": token_usage(usage) if isinstance(usage, dict) and usage.get("includes_all_agents") is True else None}


def _run_id(payload):
    for key in ("workflowRunId", "workflow_run_id", "run_id", "runId"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return None


def _astudio_trigger(events, complete):
    """Use structured lifecycle events and paired tool outputs from the bound main turn."""
    calls, rejected, runs = set(), set(), {}
    activities, launched = {}, {}
    observations = {}
    ambiguous = False
    for event in events:
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        kind = payload.get("type")
        call = payload.get("call_id")
        # The desktop can publish task.started before task.updated supplies
        # workflowRunId. Child agent task IDs must not become separate runs.
        activity = kind if event.get("type") == "event_msg" else event.get("kind")
        task = payload.get("taskId") or payload.get("task_id")
        if activity in ("task.started", "task_started") and (
                payload.get("taskType") or payload.get("task_type")) == "local_workflow":
            if not isinstance(task, str) or not task:
                task = _run_id(payload)
            if not task:
                ambiguous = True
                continue
            activities.setdefault(task, {"call": payload.get("toolUseId") or payload.get("tool_use_id"),
                                         "run": _run_id(payload), "status": "unknown"})
        elif (activity in ("task.updated", "task.completed", "task_updated", "task_completed", "task_notification")
              and isinstance(task, str) and task in activities):
            entry = activities[task]
            entry["run"] = _run_id(payload) or entry["run"]
            if (status := _outcome(payload.get("status"))) != "unknown":
                entry["status"] = status
        if event.get("type") == "event_msg" and isinstance(kind, str) and kind.startswith("workflow_"):
            run = _run_id(payload)
            if not run:
                ambiguous = True
                continue
            state = kind.removeprefix("workflow_").removeprefix("run_")
            if state in ("started", "progress"):
                runs.setdefault(run, "unknown")
            elif state in OUTCOMES:
                runs[run] = state
            else:
                ambiguous = True
        if event.get("type") != "response_item" or not isinstance(call, str) or not call:
            continue
        if kind in ("function_call", "custom_tool_call") and str(payload.get("name", "")).casefold() in {
            "workflow", "run_workflow", "workflow_run", "workflow_start", "start_workflow"
        }:
            # ACode uses the same tool for starting, inspecting and stopping
            # a run. A query can update a known run, never establish a start.
            args = payload.get("arguments", payload.get("input"))
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except ValueError:
                    args = None
            if isinstance(args, dict) and args.get("action") in ("read", "cancel"):
                observations[call] = _run_id(args)
                continue
            calls.add(call)
        if (kind not in ("function_call_output", "custom_tool_call_output")
                or (call not in calls and call not in observations)):
            continue
        output = payload.get("output")
        error_text = isinstance(output, str) and output.lstrip().casefold().startswith(("error:", "error executing tool"))
        if isinstance(output, str):
            try:
                output = json.loads(output)
            except ValueError:
                output = {}
        data = output if isinstance(output, dict) else {}
        if call in observations:
            run = observations[call]
            state = _outcome(data.get("status"))
            if run in runs and _run_id(data) == run and data.get("ok") is not False and state != "unknown":
                runs[run] = state
            continue
        if data.get("ok") is False or payload.get("is_error") is True:
            rejected.add(call)
            continue
        if run := _run_id(data):
            launched[call] = run
            state = _outcome(data.get("status"))
            if run not in runs or state != "unknown":
                runs[run] = state
        elif (error_text or payload.get("is_error") is True or data.get("is_error") is True or data.get("error")
              or data.get("status") in ("error", "failed")):
            rejected.add(call)
    for task, entry in activities.items():
        call = entry["call"]
        run = entry["run"] or (launched.get(call) if isinstance(call, str) else None) or f"task:{task}"
        if run not in runs or entry["status"] != "unknown":
            runs[run] = entry["status"]
    count = max(len(calls), len(runs) + len(rejected))
    return _trigger(runs, count, len(rejected), complete=complete and not ambiguous)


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
    if not isinstance(main_thread_id, str) or not main_thread_id:
        return {}
    sessions = {}
    main_events = []
    for events in trajectories:
        metadata = [event.get("payload") for event in events if event.get("type") == "session_meta"]
        if len(metadata) != 1 or not isinstance(metadata[0], dict):
            return {}
        identifier = metadata[0].get("id")
        parent = metadata[0].get("parent_thread_id")
        if not isinstance(identifier, str) or not identifier or (parent is not None and not isinstance(parent, str)):
            return {}
        if identifier == main_thread_id:
            main_events.extend(events)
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
    trigger = _astudio_trigger(main_events, complete)
    if not complete and trigger["trigger_status"] == "unverified":
        return {}
    usages = [sessions[identifier][1] for identifier in selected]
    tokens = {key: sum(row[key] for row in usages) for key in usages[0]} if all(usages) else None
    return {**trigger, "subagents": len(selected) - 1 if complete else None,
            "tokens": tokens if complete else None, "basis": "AStudio 归属本题的实际子会话"}


def _score_summary(rows):
    valid = [row["total_score"] for row in rows if row["score_status"] == "valid"]
    return [len(valid), mean(valid) * 100 if valid else None,
            sum(score == 1 for score in valid) / len(valid) if valid else None]


def _value(observation):
    value = (observation or {}).get("value")
    return value if type(value) in (int, float) and isfinite(value) and value >= 0 else None


def _table(headers, rows, formats=None, notes=(), children=()):
    value = {"headers": headers, "rows": rows, "formats": formats or {}, "notes": list(notes)}
    if children:
        value["additional_views"] = list(children)
    value["render_blocks"] = report_layouts.blocks(value)
    return value


def _trigger_status(row):
    workflow = row.get("workflow") or {}
    status = workflow.get("trigger_status")
    if status in TRIGGER_LABELS:
        return status
    # Old snapshots only recorded the count of distinct native runs.
    count = workflow.get("workflow_calls")
    if type(count) is int and count >= 0 and workflow.get("basis") == "ClaudeCode 原生 Workflow 节点":
        return "triggered" if count else "not_triggered"
    return "unverified"


def trigger_summary(rows):
    counts = Counter(_trigger_status(row) for row in rows)
    known = len(rows) - counts["unverified"]
    verified = [row["workflow"] for row in rows if _trigger_status(row) != "unverified"]
    triggered_tasks = {row["task_id"] for row in rows if _trigger_status(row) == "triggered"}
    outcomes = Counter(state for workflow in verified for state in workflow.get("runs", {}).values())
    agents = [item["subagents"] for item in verified if item.get("subagents") is not None]
    return {
        "rounds": len(rows), "verified": known, "rate": counts["triggered"] / known if known else None,
        "triggered_tasks": len(triggered_tasks),
        **{key: counts[key] for key in TRIGGER_LABELS},
        "workflow_calls": sum(item["workflow_calls"] for item in verified) if verified else None,
        "run_outcomes": {key: outcomes[key] for key in OUTCOMES},
        "agent_coverage": len(agents), "mean_subagents": mean(agents) if agents else None,
    }


def _configuration(row):
    lineage = row.get("lineage") or {}
    recipe = lineage.get("preprocessing") or {}
    if recipe.get("version_id"):
        name = recipe.get("name") or ("方案 #" + str(recipe["version_id"]))
        return " · ".join([f"{name} · v{recipe['version']}", *recipe.get("acode_labels", [])])
    if (row.get("conditions") or {}).get("workflow_prompt_profile"):
        return "ClaudeCode · medium 前缀"
    return "原始环境" if "preprocessing" in lineage else "未记录"


def add_tables(report):
    overview, scenes, details = [], [], []
    triggers, run_rows, results = [], [], []
    for unit in report["units"]:
        identifier, label = unit["unit_id"], unit["label"]
        rows = [row for row in report["rounds"] if row["unit_id"] == identifier]
        cases = [row for row in report["tasks"] if row["unit_id"] == identifier]
        valid, score, full = _score_summary(cases)
        metrics = trigger_summary(rows)
        unit["workflow_summary"] = metrics
        coverage = f"{metrics['verified']}/{metrics['rounds']}"
        configurations = list(dict.fromkeys(_configuration(row) for row in rows))
        triggers.append([
            label, "、".join(configurations), metrics["rate"], coverage,
            *(metrics[key] for key in TRIGGER_LABELS), metrics["workflow_calls"],
            metrics["mean_subagents"], metrics["agent_coverage"], metrics["triggered_tasks"],
        ])
        outcomes = metrics["run_outcomes"]
        results.append([label, sum(outcomes.values()), *(outcomes[key] for key in OUTCOMES)])
        elapsed = []
        observed_tokens = []
        by_category = defaultdict(list)
        for case in cases:
            by_category[case["category"]].append(case)
        for category, items in by_category.items():
            subset = trigger_summary([row for row in rows if row["category"] == category])
            scenes.append([label, category_label(category), len(items), *_score_summary(items),
                           subset["rate"], f"{subset['verified']}/{subset['rounds']}"])
        for row in rows:
            workflow = row.get("workflow") or {}
            status = _trigger_status(row)
            runs = workflow.get("runs") or {}
            for run, state in runs.items():
                run_rows.append([label, row["task_id"], row["run_index"], run, OUTCOMES[state]])
            outcomes = Counter(runs.values())
            summary = "、".join(f"{name} {outcomes[key]}" for key, name in OUTCOMES.items() if outcomes[key])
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
                tokens.get("total_tokens", "未核实"), workflow["subagents"] if workflow.get("subagents") is not None else "未核实",
                workflow.get("workflow_calls", "未核实"), workflow.get("basis", "原生证据不足"),
                TRIGGER_LABELS[status], summary or None, _configuration(row), acceptance, deductions or None, error,
            ])
        elapsed.sort()
        overview.append([label, str(valid) + "/" + str(len(cases)), str(valid) + "/" + str(DATASET_SIZE), score, full,
                         metrics["rate"], coverage,
                         len(elapsed), mean(elapsed) if elapsed else None, median(elapsed) if elapsed else None,
                         elapsed[ceil(len(elapsed) * .9) - 1] if elapsed else None,
                         sum(row["execution_status"] == "failed" for row in rows),
                         sum(row["execution_status"] == "timeout" for row in rows),
                         sum(row["score_status"] == "evaluation_error" for row in rows), len(observed_tokens),
                         *(sum(item[key] for item in observed_tokens) if observed_tokens else None
                           for key in ("input_tokens", "output_tokens", "total_tokens"))])
    rate_note = "实际触发率按已触发轮次除以已核实轮次计算。尝试但未启动计入分母，未核实单列。每轮仅统计本次采用的执行。"
    sections = [dict(title="运行结果汇总", headers=["比较对象", "已记录的运行数", *OUTCOMES.values()],
                     rows=results, formats={}, notes=[])]
    if run_rows:
        sections.append(dict(title="原生运行记录", headers=["比较对象", "用例", "轮次", "运行 ID", "运行终态"],
                             rows=run_rows, formats={}, notes=[]))
    tables = {
        "Workflow 指标": _table(["比较对象", "样本评分覆盖", "题库评分覆盖", "质量均分／100", "满分率", "实际触发率", "触发核验（轮）",
                                 "耗时已核实轮次", "平均耗时（秒）", "中位耗时（秒）", "P90（秒）",
                                 "执行失败（轮）", "超时（轮）", "评分异常（轮）",
                                 "Token 已核实轮次", "输入 Token 合计", "输出 Token 合计", "总 Token 合计"],
                                overview, {"3": "0.00", "4": "0.00%", "5": "0.00%", "8": "0.00", "9": "0.00", "10": "0.00"},
                                [rate_note, "满分率分母为有效评分题数。P90 取最近秩。耗时与 Token 合计均按各自已核实轮次计算。"]),
        "触发分析": _table(["比较对象", "执行配置", "实际触发率", "核验覆盖（轮）", *TRIGGER_LABELS.values(),
                            "Workflow 调用次数", "平均子 Agent 数", "子 Agent 已核实轮次", "已触发题数（去重）"],
                           triggers, {"2": "0.00%", "9": "0.00"},
                           [rate_note, "一次执行可启动多个 Workflow。运行失败或停止仍计为已触发。"
                            "ClaudeCode 计原生工作流节点，AStudio 计主会话下的独立子会话。"],
                           sections),
        "Workflow 分类": _table(["比较对象", "场景", "选题数", "已评分数", "质量均分／100", "满分率", "实际触发率", "核验覆盖（轮）"],
                                scenes, {"4": "0.00", "5": "0.00%", "6": "0.00%"}),
        "Workflow 逐题": _table(["比较对象", "题号", "轮次", "场景", "质量分／100", "执行结果", "评分结果", "整题耗时（秒）",
                                 "输入 Token", "输出 Token", "总 Token", "子 Agent 数", "Workflow 调用数", "子 Agent 口径",
                                 "实际触发", "运行终态", "执行配置", "原始验收", "扣分检查点", "异常原因"],
                                details, {"4": "0.00", "7": "0.00"},
                                ["ClaudeCode 统计原生 Workflow 节点。AStudio 统计归属于主会话的实际子会话。"
                                 "Token 仅在能确认覆盖主会话与全部子会话时填写。"]),
    }
    presentation = report["presentation"]
    presentation.update(scenario="workflow", chapter_order=list(tables),
                        chapter_titles=dict(zip(tables, ["一、Workflow 指标总览", "二、触发分析", "三、分类对比", "四、逐题明细"])))
    presentation["tables"].update(tables)
    presentation["sheet_order"] = [*tables, *presentation["sheet_order"]]
