"""Map product scenarios to their execution and scoring contracts."""


def runtime_scene(scenario: str) -> str:
    # These scenarios share the General artifact and evidence contract.
    return "general" if scenario in {"legal", "workflow"} else scenario
