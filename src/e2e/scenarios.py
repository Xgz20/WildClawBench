"""Map product scenarios to their execution and scoring contracts."""


def runtime_scene(scenario: str) -> str:
    # These scenarios share the General artifact and evidence contract.
    return "general" if scenario in {"legal", "workflow"} else scenario


def is_wf50(task: dict) -> bool:
    return (str((task.get("dataset") or {}).get("id", "")).startswith("wf50-")
            and str(task.get("task_id", "")).startswith("wf50_"))


def workflow_warmup(task: dict, command: str) -> bool:
    return is_wf50(task) and str(command).strip() == "python -X utf8 prepare.py"
