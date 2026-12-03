"""Prepared desktop models. Frozen bindings never contain credential values."""
import json
import os
import re
import shlex
from urllib.parse import urlsplit

from .common import E2EError, atomic_json, identifier, read_json


CAPABILITY = "agentcube-desktop-custom-models-v1"
TEMPLATE = "winarena-pc-20261203-a"
REVISION = "8c95967827643dbf332c63f0164d2de309a04cf9"
# The AStudio 3.7.1 prepare driver opens a form with no protocol selection.
# That client sends Responses even when the configured endpoint is Chat-only.
FORMATS = {"astronstudio": {"openai_response"}, "workbuddy": {"openai_chat"}}
KEYS_ENV = "WCB_E2E_CUSTOM_MODEL_KEYS"
PREPARE_JOB = "custom-model-prepare"
GUEST_KEY_ENV = "WGUI_MODEL_API_KEY"


def supported(profile):
    return (profile.get("harness") in FORMATS and profile.get("template") == TEMPLATE
            and profile.get("controller_revision") == REVISION)


def normalize(binding, unit):
    harness = unit["harness"]
    if unit["template"] != TEMPLATE or harness not in FORMATS:
        raise E2EError("CUSTOM_MODEL_TEMPLATE_UNSUPPORTED")
    expected = {"registry_id", "provider_id", "provider_name", "display_name", "api_format", "base_url"}
    if not isinstance(binding, dict) or set(binding) != expected:
        raise E2EError("CUSTOM_MODEL_BINDING_INVALID")
    if any(type(binding[k]) is not int or binding[k] < 1 for k in ("registry_id", "provider_id")):
        raise E2EError("CUSTOM_MODEL_BINDING_INVALID")
    if binding["api_format"] not in FORMATS[harness]:
        raise E2EError("CUSTOM_MODEL_API_FORMAT_UNSUPPORTED")
    if harness == "astronstudio" and unit.get("reasoning_effort") is not None:
        raise E2EError("CUSTOM_MODEL_REASONING_UNSUPPORTED")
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
    if template_binding and template_binding["waa_revision"] != REVISION:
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
                {**expected, "session_id": sid, "api_format": binding["api_format"]})


def apply_to_run(driver, sid, config):
    receipt = read_json(driver.staging / "metadata/custom-model-receipt.json")
    if (receipt.get("session_id") != sid or receipt.get("model_id") != driver.unit["model"]
            or receipt.get("product") != driver.product or receipt.get("status") != "prepared"):
        raise E2EError("CUSTOM_MODEL_PREPARE_RECEIPT_MISMATCH")
    config["model"] = receipt["selection_name"]
    if driver.product == "astudio":
        config["prepared_model_id"] = receipt["model_id"]
