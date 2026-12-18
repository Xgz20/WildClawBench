"""Credential-free built-in product capabilities published from WindowsAgentArena."""

from __future__ import annotations
import ast
import json
import re
from pathlib import Path
import hashlib
import subprocess
from . import (
    DEFAULT_AGENTCUBE_NAMESPACE,
    DEFAULT_AGENTCUBE_TEMPLATE,
    DEFAULT_ASTUDIO_EXECUTION_TEMPLATE,
    DEFAULT_CHATGPT_DESKTOP_TEMPLATE,
    LEGACY_DEFAULT_AGENTCUBE_TEMPLATE,
    default_execution_template,
)
from .common import E2EError

CATALOG = Path(__file__).with_name("builtin_models.json")
CHATGPT_PROFILE = Path(__file__).with_name("builtin_chatgpt_desktop.json")
OFFICE_PROFILES = Path(__file__).with_name("builtin_windows_office.json")
DEFAULT_EXECUTION_PROFILES = Path(__file__).with_name("builtin_execution_default.json")


def valid_effort(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", value) is not None


def validate_model_options(profile):
    def valid_list(values):
        return isinstance(values, list) and values and all(map(valid_effort, values)) and len(set(values)) == len(values)

    models = profile.get("models")
    if not isinstance(models, list) or not models:
        raise E2EError("EXECUTOR_PROFILE_INVALID")
    declared = profile.get("reasoning_efforts")
    if "reasoning_efforts" in profile and not valid_list(declared):
        raise E2EError("EXECUTOR_PROFILE_REASONING_INVALID")
    seen = set()
    for model in models:
        if (not isinstance(model, dict) or not isinstance(model.get("id"), str)
                or not model["id"].strip() or model["id"] in seen):
            raise E2EError("EXECUTOR_PROFILE_MODEL_INVALID")
        seen.add(model["id"])
        efforts = model.get("reasoning_efforts", declared)
        if (not valid_list(efforts) or (declared and not set(efforts).issubset(declared))
                or model.get("default_effort", efforts[0]) not in efforts):
            raise E2EError("EXECUTOR_PROFILE_REASONING_INVALID")
    if declared is None:
        profile["reasoning_efforts"] = list(dict.fromkeys(e for m in models for e in m["reasoning_efforts"]))


def matching_profiles(published, unit):
    binding = unit.get("template_binding")
    return [profile for profile in published if profile["enabled"] and profile["harness"] == unit["harness"]
            and (profile["id"] == binding["profile_id"] if binding else profile["template"] == unit["template"])]


def model_options(profile, model_id):
    model = next((m for m in profile["models"] if m["id"] == model_id), {})
    efforts = model.get("reasoning_efforts", profile["reasoning_efforts"])
    return efforts, model.get("default_effort", efforts[0])


def builtin_catalog():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def builtin_execution_profiles() -> list[dict]:
    return json.loads(DEFAULT_EXECUTION_PROFILES.read_text(encoding="utf-8"))["profiles"]


def builtin_execution_binding(harness: str, template: str | None = None) -> dict:
    if template is None:
        template = default_execution_template(harness)
    profile = next((row for row in builtin_execution_profiles()
                    if row["harness"] == harness and row["template"] == template), None)
    if profile is None:
        raise E2EError("EXECUTOR_PROFILE_UNAVAILABLE")
    return execution_profile_binding(profile)


def execution_profile_binding(profile: dict) -> dict:
    if not all(profile.get(k) for k in ("template_namespace", "controller_revision", "image_digest", "id")):
        raise E2EError("AGENTCUBE_TEMPLATE_BINDING_INVALID")
    binding = {
        "namespace": profile["template_namespace"],
        "waa_revision": profile["controller_revision"],
        "image_digest": profile["image_digest"],
        "profile_id": profile["id"],
    }
    if "desktop_runtime" in profile:
        binding["desktop_runtime"] = profile["desktop_runtime"]
    return binding


def controller_catalog(source: Path):
    source = source.resolve(strict=True)
    tree = source / "src/win-arena-container/wgui"
    astudio = tree / "guest/products/astudio/default_model_config.json"
    workbuddy = tree / "guest/products/workbuddy/model_config.py"
    document = json.loads(astudio.read_text(encoding="utf-8"))
    models = []
    for item in document["models"]:
        if item.get("provider") == "custom" or any(
            item.get(key)
            for key in ["base_url", "api_key", "api_key_env", "url", "model_connection"]
        ):
            continue
        models.append(
            {
                "id": item["id"],
                "display_name": item["label"],
                "reasoning_efforts": [
                    level.casefold() for level in item.get("reasoning_levels", [])
                ],
                "kind": "builtin",
            }
        )
    parsed = ast.parse(workbuddy.read_text(encoding="utf-8"))
    values = None
    for node in parsed.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "BUILTIN_WORKBUDDY_MODELS"
            for target in node.targets
        ):
            if (
                not isinstance(node.value, ast.Call)
                or not isinstance(node.value.func, ast.Name)
                or node.value.func.id != "frozenset"
            ):
                raise E2EError("CONTROLLER_BUILTIN_CATALOG_INVALID")
            values = ast.literal_eval(node.value.args[0])
    if not values or not all(
        isinstance(value, str) and value.strip() for value in values
    ):
        raise E2EError("CONTROLLER_BUILTIN_CATALOG_INVALID")
    revision = subprocess.run(
        ["git", "-C", str(source), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return {
        "schema": "wildclawbench.controller-builtin-models/v1",
        "source_revision": revision,
        "source_hashes": {
            path.relative_to(source)
            .as_posix(): hashlib.sha256(path.read_bytes())
            .hexdigest()
            for path in [astudio, workbuddy]
        },
        "products": {
            "astronstudio": {
                "product": "astudio",
                "display_name": "AStudio",
                "models": models,
                "reasoning_efforts": list(dict.fromkeys(e for m in models for e in m["reasoning_efforts"])),
            },
            "workbuddy": {
                "product": "workbuddy",
                "display_name": "WorkBuddy",
                "models": [
                    {"id": value, "display_name": value, "kind": "builtin"}
                    for value in sorted(values, key=str.casefold)
                ],
                "reasoning_efforts": ["none"],
                "max_mode_supported": True,
            },
        },
    }


def profiles_from_catalog(catalog, template=None):
    if template is None or template == DEFAULT_ASTUDIO_EXECUTION_TEMPLATE:
        # Per-harness defaults carry different image and controller identities.
        return [
            p for p in builtin_execution_profiles()
            if p["harness"] in catalog["products"]
            and p["template"] == (template or default_execution_template(p["harness"]))
        ]
    return [
        {
            "id": ("astudio" if name == "astronstudio" else name) + "-" + template,
            "harness": name,
            "display_name": product["display_name"],
            "backend": "agentcube",
            "template": template,
            "scenarios": ["general", "web"],
            "enabled": True,
            "models": product["models"],
            "reasoning_efforts": product["reasoning_efforts"],
            "max_mode_supported": product.get("max_mode_supported", False),
            "controller_revision": catalog["source_revision"],
            "model_catalog_source": "windows-agent-arena-builtin",
            "custom_models_supported": False,
            "allow_unlisted_builtin_models": True,
            "default_model": product.get("default_model") or product["models"][0]["id"],
        }
        for name, product in catalog["products"].items()
    ]


def chatgpt_desktop_profile(controller_root: Path, template: str, revision: str) -> dict:
    """Publish the pinned Desktop pilot only for an explicitly supplied template."""
    driver = controller_root / "src/win-arena-container/wgui/guest/products/chatgpt_desktop/ui_driver.py"
    source = driver.read_bytes()
    tree = ast.parse(source)
    required = {"PILOT_MODEL", "PILOT_EFFORT", "PRODUCT_VERSION"}
    wanted = required | {"PILOT_EFFORTS", "PILOT_SCENARIOS", "PILOT_PERMISSION", "MODEL_NAMES"}
    values = {}
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id in wanted):
            values[node.targets[0].id] = ast.literal_eval(node.value)
    if not all(isinstance(values.get(key), str) and values[key] for key in required):
        raise E2EError("CHATGPT_DESKTOP_CONTROLLER_PROFILE_INVALID")
    model, effort = values["PILOT_MODEL"], values["PILOT_EFFORT"]
    efforts = values.get("PILOT_EFFORTS", (effort,))
    scenarios = values.get("PILOT_SCENARIOS", ("general",))
    permission = values.get("PILOT_PERMISSION", "ask for approval")
    if (not isinstance(efforts, (tuple, list)) or effort not in efforts
            or not all(map(valid_effort, efforts)) or len(set(efforts)) != len(efforts)
            or not isinstance(scenarios, (tuple, list)) or not scenarios
            or not all(value in ("general", "web") for value in scenarios)
            or permission not in ("ask for approval", "full access")):
        raise E2EError("CHATGPT_DESKTOP_CONTROLLER_PROFILE_INVALID")
    models = values.get("MODEL_NAMES", {model: model})
    if (not isinstance(models, dict) or model not in models
            or not all(isinstance(key, str) and key.strip() and "/" not in key
                       and isinstance(label, str) and label for key, label in models.items())):
        raise E2EError("CHATGPT_DESKTOP_CONTROLLER_MODEL_CATALOG_INVALID")
    return {
        "id": "chatgpt-desktop-" + template,
        "harness": "chatgpt-desktop",
        "display_name": "ChatGPT 桌面端 · Codex Local",
        "backend": "agentcube",
        "template": template,
        "scenarios": list(scenarios),
        "enabled": True,
        "models": [{"id": key, "display_name": label, "reasoning_efforts": list(efforts),
                    "default_effort": effort, "kind": "builtin"}
                   for key, label in models.items()],
        "reasoning_efforts": list(efforts),
        "default_model": model,
        "default_permission": permission,
        "controller_revision": revision,
        "client_version": values["PRODUCT_VERSION"],
        "model_catalog_source": "windows-agent-arena-chatgpt-desktop-pilot",
        "allow_unlisted_builtin_models": False,
        "custom_models_supported": False,
        "driver_sha256": hashlib.sha256(source).hexdigest(),
    }


def default_profiles(template=None):
    from . import custom_models
    catalog = builtin_catalog()
    base_template = LEGACY_DEFAULT_AGENTCUBE_TEMPLATE if template in (None, DEFAULT_AGENTCUBE_TEMPLATE) else template
    profiles = profiles_from_catalog(catalog, base_template)
    if base_template == LEGACY_DEFAULT_AGENTCUBE_TEMPLATE:
        for profile in profiles:
            profile["template_namespace"] = DEFAULT_AGENTCUBE_NAMESPACE
            profile["client_version"] = catalog["default_template_client_versions"][profile["harness"]]
            profile["custom_models_supported"] = custom_models.supported(profile)
        for profile in profiles_from_catalog(catalog, custom_models.REASONING_TEMPLATE):
            profile.update(
                template_namespace=DEFAULT_AGENTCUBE_NAMESPACE,
                controller_revision=custom_models.REASONING_REVISION,
                image_digest=custom_models.REASONING_IMAGE,
                client_version=catalog["default_template_client_versions"][profile["harness"]],
                custom_models_supported=True,
            )
            profiles.append(profile)
    if template is None or template == DEFAULT_AGENTCUBE_TEMPLATE:
        profiles = [p for p in builtin_execution_profiles()
                    if template is None or p["template"] == template] + profiles
    desktop = json.loads(CHATGPT_PROFILE.read_text(encoding="utf-8"))
    if desktop["template"] != DEFAULT_CHATGPT_DESKTOP_TEMPLATE:
        raise E2EError("CHATGPT_DEFAULT_TEMPLATE_MISMATCH")
    return [*profiles, desktop, *json.loads(OFFICE_PROFILES.read_text(encoding="utf-8"))["profiles"]]
