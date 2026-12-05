"""Apply approved attempt-level sandbox template bindings to frozen units."""
from . import custom_models
from .common import E2EError, identifier


RERUN_CAPABILITY = "execution-rerun-select-template-v1"


def effective_unit(unit, item):
    timeout = (item.get("run_options") or {}).get("timeout_seconds")
    if timeout is not None:
        unit = {**unit, "timeout_override": timeout}
    override = item.get("sandbox_template_override")
    if override is None:
        return unit
    if "harness" not in override:
        return custom_models.workbuddy_repair_unit(unit, item)
    from .preparation import normalize_template_binding

    if (unit["backend"] != "agentcube" or override["harness"] != unit["harness"]
            or type(override.get("policy_version")) is not int or override["policy_version"] < 0):
        raise E2EError("RERUN_TEMPLATE_INCOMPATIBLE")
    binding = normalize_template_binding({
        key: value for key, value in override.items() if key not in {"harness", "template", "policy_version"}
    }, unit["harness"])
    identifier(override.get("template"), "template")
    target = {**unit, "template": override["template"], "template_binding": binding}
    if unit.get("custom_model"):
        custom_models.normalize(unit["custom_model"], target)
        if custom_models.reasoning_effort(target) != unit.get("reasoning_effort"):
            raise E2EError("RERUN_TEMPLATE_CHANGES_CUSTOM_MODEL_REASONING")
    return target
