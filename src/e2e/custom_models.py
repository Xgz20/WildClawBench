"""Prepared desktop models. Frozen bindings never contain credential values."""
import json
import os
import re
import shlex
from urllib.parse import urlsplit

from .common import E2EError, atomic_json, identifier, read_json


CAPABILITY = "agentcube-desktop-custom-models-v1"
REASONING_CAPABILITY = "agentcube-desktop-custom-model-reasoning-v1"
RUNTIME_PROFILE_CAPABILITY = "agentcube-desktop-runtime-profile-v1"
TEMPLATE = "winarena-pc-20261203-a"
REVISION = "8c95967827643dbf332c63f0164d2de309a04cf9"
REASONING_TEMPLATE = "winarena-pc-20261205-reasoning-a"
REASONING_REVISION = "e50d2d2479a2906dba74b7645b764be8581fcee3"
REASONING_IMAGE = "sha256:c5383aaffdb39096f121b0fb7dd379da10676cf5114a5e06f5dd06a2ac85726e"
WORKBUDDY_REPAIR_CAPABILITY = "workbuddy-repair-template-rerun-v1"
WORKBUDDY_REPAIR_TEMPLATE = "winarena-pc-20261205-202100-workbuddy-fix-a04e71be-v1"
WORKBUDDY_REPAIR_REVISION = "a04e71be6dc5d202b35b21b004a4cd8adba97851"
WORKBUDDY_REPAIR_IMAGE = "sha256:d307e94707e023ab749725f10654a99848207cb5b5d47c611b89145d7dce1c6e"
WORKBUDDY_REPAIR_BINDING = {
    "template": WORKBUDDY_REPAIR_TEMPLATE, "namespace": "agentcube-windows",
    "waa_revision": WORKBUDDY_REPAIR_REVISION, "image_digest": WORKBUDDY_REPAIR_IMAGE,
}
REASONING_EFFORTS = {
    "astronstudio": ("low", "medium", "high", "xhigh", "max"),
    "workbuddy": ("low", "medium", "high"),
}
# The AStudio 3.7.1 prepare driver opens a form with no protocol selection.
# That client sends Responses even when the configured endpoint is Chat-only.
FORMATS = {"astronstudio": {"openai_response"}, "workbuddy": {"openai_chat"}}
KEYS_ENV = "WCB_E2E_CUSTOM_MODEL_KEYS"
PREPARE_JOB = "custom-model-prepare"
GUEST_KEY_ENV = "WGUI_MODEL_API_KEY"


def desktop_runtime(unit):
    return (unit.get("template_binding") or {}).get("desktop_runtime", {})


RUNTIME_OPTIONS_CAPABILITY = "desktop-execution-options-v1"


def execution_mode(unit):
    """Only request a UI mode the profile explicitly describes."""
    runtime = desktop_runtime(unit)
    if "execution_mode" in runtime:
        return runtime["execution_mode"]
    if unit.get("harness") == "workbuddy":
        if "workbuddy_regular_composer" in runtime:
            return "日常办公" if runtime["workbuddy_regular_composer"] else "代码开发"
        # Frozen profiles predating desktop_runtime only described their template.
        if not runtime and unit.get("template") in (TEMPLATE, REASONING_TEMPLATE, WORKBUDDY_REPAIR_TEMPLATE):
            return "日常办公"
    return None


def validate_desktop_runtime(value, harness):
    if not isinstance(value, dict) or not value or set(value) - {
        "custom_model_reasoning_efforts", "workbuddy_regular_composer", "workbuddy_permission_sha256",
        "execution_mode", "custom_model_api_formats", "custom_model_default_effort",
    }:
        raise E2EError("DESKTOP_TEMPLATE_RUNTIME_INVALID")
    if "execution_mode" in value:
        mode = value["execution_mode"]
        if (harness not in ("qwenwork", "workbuddy", "chatgpt-desktop")
                or not isinstance(mode, str) or not mode or mode != mode.strip()
                or len(mode) > 64 or not mode.isprintable()
                or (harness == "chatgpt-desktop" and mode != "codex")
                or ("workbuddy_regular_composer" in value and
                    value["workbuddy_regular_composer"] != (mode == "日常办公"))):
            raise E2EError("DESKTOP_EXECUTION_MODE_INVALID")
    if "custom_model_api_formats" in value:
        formats = value["custom_model_api_formats"]
        if (not isinstance(formats, list) or not formats
                or any(not isinstance(fmt, str) or fmt not in FORMATS.get(harness, ()) for fmt in formats)
                or len(formats) != len(set(formats))):
            raise E2EError("CUSTOM_MODEL_API_FORMAT_UNSUPPORTED")
    if "custom_model_reasoning_efforts" in value:
        efforts = value["custom_model_reasoning_efforts"]
        if (harness not in FORMATS or not isinstance(efforts, list) or not efforts or any(
            not isinstance(effort, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", effort)
            for effort in efforts
        ) or len(set(efforts)) != len(efforts)):
            raise E2EError("DESKTOP_TEMPLATE_REASONING_INVALID")
    if ("custom_model_default_effort" in value
            and value["custom_model_default_effort"] not in value.get("custom_model_reasoning_efforts", [])):
        raise E2EError("DESKTOP_TEMPLATE_REASONING_INVALID")
    if "workbuddy_regular_composer" in value and (
        harness != "workbuddy" or type(value["workbuddy_regular_composer"]) is not bool
    ):
        raise E2EError("WORKBUDDY_COMPOSER_INVALID")
    if "workbuddy_permission_sha256" in value:
        hashes = value["workbuddy_permission_sha256"]
        if (harness != "workbuddy" or not isinstance(hashes, dict)
                or set(hashes) != {"ui_driver.py", "ui_automation.py"}
                or any(not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
                       for digest in hashes.values())):
            raise E2EError("WORKBUDDY_PERMISSION_HASH_INVALID")


def uses_reasoning_template(unit):
    if "desktop_runtime" in unit.get("template_binding", {}):
        return bool(desktop_runtime(unit).get("custom_model_reasoning_efforts"))
    return unit["template"] == REASONING_TEMPLATE or (
        unit["harness"] == "workbuddy" and unit["template"] == WORKBUDDY_REPAIR_TEMPLATE
    )


def workbuddy_repair_unit(unit, item):
    override = item.get("sandbox_template_override")
    if override is None:
        return unit
    if (override != WORKBUDDY_REPAIR_BINDING or unit["backend"] != "agentcube"
            or unit["harness"] != "workbuddy" or unit["template"] != REASONING_TEMPLATE):
        raise E2EError("WORKBUDDY_REPAIR_TEMPLATE_INCOMPATIBLE")
    return {**unit, "template": override["template"], "template_binding": {
        key: override[key] for key in ("namespace", "waa_revision", "image_digest")
    }}


def supported(profile):
    if profile.get("harness") not in FORMATS:
        return False
    if profile.get("desktop_runtime"):
        validate_desktop_runtime(profile["desktop_runtime"], profile["harness"])
        return (profile.get("custom_models_supported") is True
                and bool(profile["desktop_runtime"].get("custom_model_reasoning_efforts")))
    if profile.get("template") == TEMPLATE:
        return profile.get("controller_revision") == REVISION
    binding = profile.get("template_binding") or {}
    return (profile.get("template") == REASONING_TEMPLATE
            and profile.get("controller_revision") == REASONING_REVISION
            and (binding.get("image_digest") or profile.get("image_digest")) == REASONING_IMAGE
            and (binding.get("namespace") or profile.get("template_namespace")) == "agentcube-windows")


def allowed_efforts(unit):
    if uses_reasoning_template(unit):
        return desktop_runtime(unit).get("custom_model_reasoning_efforts", REASONING_EFFORTS[unit["harness"]])
    return ("none",) if unit["harness"] == "workbuddy" else ()


def reasoning_effort(unit):
    effort = unit.get("reasoning_effort")
    if uses_reasoning_template(unit):
        if effort is None:
            allowed = allowed_efforts(unit)
            effort = desktop_runtime(unit).get("custom_model_default_effort") or ("high" if "high" in allowed else allowed[0])
        elif isinstance(effort, str):
            effort = effort.casefold()
        if unit.get("max_mode"):
            raise E2EError("CUSTOM_MODEL_REASONING_CONFLICTS_WITH_MAX_MODE")
    if effort is not None and effort not in allowed_efforts(unit):
        raise E2EError("CUSTOM_MODEL_REASONING_UNSUPPORTED")
    return effort


def normalize(binding, unit):
    harness = unit["harness"]
    if harness not in FORMATS or not (unit["template"] == TEMPLATE or uses_reasoning_template(unit)):
        raise E2EError("CUSTOM_MODEL_TEMPLATE_UNSUPPORTED")
    expected = {"registry_id", "provider_id", "provider_name", "display_name", "api_format", "base_url"}
    if not isinstance(binding, dict) or set(binding) != expected:
        raise E2EError("CUSTOM_MODEL_BINDING_INVALID")
    if any(type(binding[k]) is not int or binding[k] < 1 for k in ("registry_id", "provider_id")):
        raise E2EError("CUSTOM_MODEL_BINDING_INVALID")
    if binding["api_format"] not in desktop_runtime(unit).get("custom_model_api_formats", FORMATS[harness]):
        raise E2EError("CUSTOM_MODEL_API_FORMAT_UNSUPPORTED")
    for name in ("provider_name", "display_name", "base_url"):
        value = binding[name]
        if (not isinstance(value, str) or not value.strip() or len(value) > 2048
                or re.search(r"[\x00-\x1f\x7f]", value)):
            raise E2EError("CUSTOM_MODEL_BINDING_INVALID")
    model = unit["model"]
    if (len(model) > 256 or model.strip() != model or re.search(r"[\x00-\x1f\x7f]", model)
            or model.casefold() == "auto" or model.startswith("builtin/") or "://" in model):
        raise E2EError("CUSTOM_MODEL_ID_INVALID")
    try:
        address = binding["base_url"]
        endpoint = urlsplit(address)
        if (any(c.isspace() for c in address) or endpoint.scheme not in {"http", "https"}
                or not endpoint.hostname or endpoint.username is not None or endpoint.password is not None
                or endpoint.query or endpoint.fragment):
            raise ValueError
        endpoint.port
    except ValueError:
        raise E2EError("CUSTOM_MODEL_ENDPOINT_INVALID") from None
    template_binding = unit.get("template_binding")
    if template_binding:
        if "desktop_runtime" in template_binding:
            if not uses_reasoning_template(unit):
                raise E2EError("CUSTOM_MODEL_TEMPLATE_UNSUPPORTED")
        elif uses_reasoning_template(unit):
            repaired = unit["template"] == WORKBUDDY_REPAIR_TEMPLATE
            if (template_binding["waa_revision"] != (WORKBUDDY_REPAIR_REVISION if repaired else REASONING_REVISION)
                    or template_binding["image_digest"] != (WORKBUDDY_REPAIR_IMAGE if repaired else REASONING_IMAGE)
                    or template_binding["namespace"] != "agentcube-windows"):
                raise E2EError("CUSTOM_MODEL_TEMPLATE_UNSUPPORTED")
        elif template_binding["waa_revision"] != REVISION:
            raise E2EError("CUSTOM_MODEL_TEMPLATE_UNSUPPORTED")
    return dict(binding)


def credential(binding):
    try:
        keys = json.loads(os.environ.get(KEYS_ENV, "{}"))
        value = keys.get(str(binding["registry_id"])) if isinstance(keys, dict) else None
    except ValueError:
        raise E2EError("CUSTOM_MODEL_CREDENTIAL_UNAVAILABLE") from None
    if (not isinstance(value, str) or not value.strip() or len(value) > 16384
            or re.search(r"[\x00-\x1f\x7f]", value)):
        raise E2EError("CUSTOM_MODEL_CREDENTIAL_UNAVAILABLE")
    return value


def public_job_result(result):
    # WGUI stdout normally contains a small receipt. Never persist arbitrary
    # diagnostic text from a process that had access to a credential.
    return {"exit_code": result["exit_code"], "stdout": "", "stderr": ""}


def report_binding(binding):
    return {key: binding[key] for key in
            ("registry_id", "provider_id", "provider_name", "display_name", "api_format")}


def prepare(driver, sid, wgui):
    binding = driver.unit["custom_model"]
    health = read_json(driver.staging / "metadata/health.json")
    if "prepare" not in health.get("capabilities", ()):
        raise E2EError("CUSTOM_MODEL_PREPARE_UNAVAILABLE")
    key = credential(binding)
    attempt = identifier(driver.store.get(driver.key)["attempt_id"], "attempt_id")
    root = shlex.quote("/run/wgui/model-" + attempt)
    remote = "/run/wgui/model-" + attempt
    model = {"id": driver.unit["model"], "base_url": binding["base_url"], "api_key_env": GUEST_KEY_ENV}
    if driver.product == "workbuddy":
        model["options"] = {"supports_tool_call": True, "use_custom_protocol": False}
    effort = driver.unit.get("reasoning_effort") if uses_reasoning_template(driver.unit) else None
    if effort is not None:
        model.setdefault("options", {})["reasoning"] = {"default_effort": effort}
    request = {"schema_version": 2, "product": driver.product, "timeout_sec": 180, "custom_model": model}
    path = driver.staging / "metadata/custom-model-prepare.json"
    atomic_json(path, request)
    jobs = driver.store.get(driver.key).get("jobs", {})
    if PREPARE_JOB not in jobs:
        driver.client.checked(sid, "install -d -m 700 " + root)
        driver.client.upload(sid, remote + "/prepare.json", path.read_bytes())
        # This file is outside the execution workspace and read only by the
        # single preparation process in the owned sandbox.
        try:
            driver.client.upload_private(sid, remote + "/key", key.encode("utf-8"))
        except (OSError, ValueError):
            raise E2EError("CUSTOM_MODEL_CREDENTIAL_UPLOAD_FAILED") from None
    command = (
        f"set +x; set -e; cd {root}; test \"$(stat -c %a key)\" = 600; "
        f"{GUEST_KEY_ENV}=$(cat key); unlink key; export {GUEST_KEY_ENV}; "
        f"exec {wgui} task prepare --request {root}/prepare.json --output {root}"
    )
    try:
        result = driver._job(PREPARE_JOB, command, timeout=210)
    finally:
        # The job also removes the file before starting. This covers failed
        # submission and cancellation before it started.
        try:
            driver.client.checked(sid, f"rm -f {root}/key")
        except (OSError, ValueError):
            pass
    if result["exit_code"] != 0:
        raise E2EError(f"CUSTOM_MODEL_PREPARE_FAILED: WGUI exit {result['exit_code']}")
    try:
        received = json.loads(driver.client.download(sid, remote + "/prepare-receipt.json"))
    except (OSError, ValueError):
        raise E2EError("CUSTOM_MODEL_PREPARE_RECEIPT_UNAVAILABLE") from None
    expected = {"schema_version": 2, "status": "prepared", "product": driver.product,
                "model_id": model["id"], "selection_name": model["id"]}
    if received != expected:
        raise E2EError("CUSTOM_MODEL_PREPARE_RECEIPT_MISMATCH")
    atomic_json(driver.staging / "metadata/custom-model-receipt.json",
                {**expected, "session_id": sid, "api_format": binding["api_format"],
                 **({"reasoning_effort": effort} if effort is not None else {})})


def apply_to_run(driver, sid, config):
    receipt = read_json(driver.staging / "metadata/custom-model-receipt.json")
    if (receipt.get("session_id") != sid or receipt.get("model_id") != driver.unit["model"]
            or receipt.get("product") != driver.product or receipt.get("status") != "prepared"):
        raise E2EError("CUSTOM_MODEL_PREPARE_RECEIPT_MISMATCH")
    if uses_reasoning_template(driver.unit) and receipt.get("reasoning_effort") != driver.unit["reasoning_effort"]:
        raise E2EError("CUSTOM_MODEL_PREPARE_RECEIPT_MISMATCH")
    config["model"] = receipt["selection_name"]
    if driver.product == "astudio" or (driver.product == "workbuddy"
            and "prepared_model_id" in getattr(driver, "ui_fields", ())):
        config["prepared_model_id"] = receipt["model_id"]
