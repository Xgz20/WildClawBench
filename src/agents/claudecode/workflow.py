"""Normalize Claude Code's native Workflow lifecycle from its JSONL stream."""
import json


def _tokens(value, keys):
    if not isinstance(value, dict):
        return None
    counts = [value.get(key) for key in keys]
    if all(type(count) is int and count >= 0 for count in counts):
        return (counts[0] + counts[1] + counts[2], counts[3])
    return None


def _verified_usage(results, notices, runs):
    if not results or runs.keys() != notices.keys():
        return None
    # modelUsage is cumulative across result frames and includes background
    # agents. Verify the difference from per-result main usage with the
    # terminal native Workflow totals before publishing the split.
    aggregate = results[-1].get("modelUsage")
    if not isinstance(aggregate, dict) or not aggregate:
        return None
    main = [_tokens(result.get("usage"), ("input_tokens", "cache_read_input_tokens",
                                        "cache_creation_input_tokens", "output_tokens")) for result in results]
    all_models = [_tokens(value, ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens", "outputTokens"))
                  for value in aggregate.values()]
    if None in main or None in all_models or None in notices.values():
        return None
    input_tokens, output_tokens = map(sum, zip(*all_models))
    main_input, main_output = map(sum, zip(*main))
    if (input_tokens < main_input or output_tokens < main_output
            or input_tokens + output_tokens - main_input - main_output != sum(notices.values())):
        return None
    return {"includes_all_agents": True, "input_tokens": input_tokens, "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens}


def native_receipt(lines):
    """Keep positive start evidence even when the session or a child was interrupted."""
    session, enabled, damaged = None, False, False
    runs, calls, rejected, notices, results, result_ids = {}, set(), set(), {}, [], set()
    for line in lines:
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except ValueError:
            # A truncated JSON frame obscures coverage. Startup messages are
            # outside the native stream and carry no count information.
            damaged |= line.lstrip().startswith("{")
            continue
        if not isinstance(event, dict):
            continue
        if session is None and event.get("type") == "system" and event.get("subtype") == "init":
            session = event.get("session_id")
        if not session or event.get("session_id") != session or event.get("parent_tool_use_id"):
            continue
        if event.get("type") == "result":
            identifier = event.get("uuid")
            if isinstance(identifier, str):
                if identifier in result_ids:
                    continue
                result_ids.add(identifier)
            results.append(event)
        elif event.get("type") in {"assistant", "user"}:
            message = event.get("message")
            content = message.get("content") if isinstance(message, dict) else None
            for block in content if isinstance(content, list) else ():
                if not isinstance(block, dict):
                    continue
                if event["type"] == "assistant" and block.get("type") == "tool_use" and block.get("name") == "Workflow":
                    if isinstance(block.get("id"), str) and block["id"]:
                        calls.add(block["id"])
                    else:
                        damaged = True
                if (event["type"] == "user" and block.get("type") == "tool_result"
                        and block.get("is_error") is True and isinstance(block.get("tool_use_id"), str)):
                    rejected.add(block["tool_use_id"])
        elif event.get("type") == "system":
            subtype, run_id = event.get("subtype"), event.get("run_id")
            if subtype == "init":
                enabled |= isinstance(event.get("tools"), list) and "Workflow" in event["tools"]
            if not isinstance(run_id, str) or not run_id:
                if subtype == "task_started" and event.get("task_type") == "local_workflow":
                    damaged = True
                continue
            if subtype == "task_started" and event.get("task_type") == "local_workflow":
                call = event.get("tool_use_id")
                if not isinstance(call, str) or call not in calls:
                    damaged = True
                    continue
                runs.setdefault(run_id, {"call": call, "agents": {}, "saw_progress": False, "status": "unknown"})
            elif run_id in runs and subtype == "task_progress" and isinstance(event.get("workflow_progress"), list):
                run = runs[run_id]
                run["saw_progress"] = True
                for index, node in enumerate(event["workflow_progress"]):
                    if not isinstance(node, dict) or node.get("type") != "workflow_agent":
                        continue
                    identifier = node.get("agentId")
                    ordinal = node.get("index")
                    key = identifier if isinstance(identifier, str) and identifier else ("index", ordinal if type(ordinal) is int else index)
                    run["agents"][key] = {field: node[field] for field in ("type", "agentId", "index", "state") if field in node}
            elif run_id in runs and subtype == "task_notification":
                status = event.get("status")
                if status in ("completed", "failed", "stopped", "cancelled"):
                    runs[run_id]["status"] = status
                usage = event.get("usage")
                amount = usage.get("total_tokens") if isinstance(usage, dict) else None
                notices[run_id] = amount if type(amount) is int and amount >= 0 else None
    unstarted = calls - {run["call"] for run in runs.values()}
    complete = bool(results and results[-1].get("is_error") is False and not damaged)
    if not runs and not (enabled and complete and not calls) and not (calls and calls <= rejected and not damaged):
        return None
    receipt = {"session_id": session, "workflow_call_count": len(calls),
               "workflow_rejected_count": len(unstarted & rejected),
               "workflow_trace_complete": complete, "native_workflow_runs": [
        {"runId": run_id, "status": run["status"],
         "agentCount": len(run["agents"]) if run["saw_progress"] else None,
         "workflowProgress": list(run["agents"].values())}
        for run_id, run in runs.items()
    ]}
    if complete and unstarted <= rejected:
        usage = _verified_usage(results, notices, runs)
        if usage:
            receipt["workflow_token_usage"] = usage
    return receipt
