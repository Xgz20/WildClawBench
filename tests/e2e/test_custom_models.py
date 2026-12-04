import base64
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.e2e import custom_models as custom
from src.e2e.common import E2EError
from src.e2e.preparation import normalize_plan
from src.e2e.trace import custom_model_identity


def plan(harness, api_format):
    return {"selection": {"scenario": "web"},
            "units": [{"harness": harness, "model": "org/model",
                       "custom_model": {"registry_id": 4, "provider_id": 1,
                                        "provider_name": "Fixture", "display_name": "Smoke model",
                                        "api_format": api_format, "base_url": "https://fixture.invalid/v1"}}]}


def test_custom_model_plan_enforces_template_protocols_and_default_astudio_reasoning():
    valid = normalize_plan(plan("astronstudio", "openai_response"))["units"][0]
    assert valid["model"] == "org/model" and valid["custom_model"]["api_format"] == "openai_response"
    with pytest.raises(E2EError, match="CUSTOM_MODEL_API_FORMAT_UNSUPPORTED"):
        normalize_plan(plan("astronstudio", "openai_chat"))
    with pytest.raises(E2EError, match="CUSTOM_MODEL_API_FORMAT_UNSUPPORTED"):
        normalize_plan(plan("workbuddy", "openai_response"))
    invalid = plan("workbuddy", "openai_chat")
    invalid["units"][0]["custom_model"]["api_key"] = "must-not-freeze"
    with pytest.raises(E2EError, match="CUSTOM_MODEL_BINDING_INVALID"):
        normalize_plan(invalid)
    custom_reasoning = plan("astronstudio", "openai_response")
    custom_reasoning["units"][0]["reasoning_effort"] = "high"
    with pytest.raises(E2EError, match="CUSTOM_MODEL_REASONING_UNSUPPORTED"):
        normalize_plan(custom_reasoning)


def test_astudio_custom_model_alias_preserves_the_exact_api_id():
    provider = base64.b64encode(b"11111111-2222-3333-4444-555555555555").decode()
    model = "org/My-model-v2"
    encoded = base64.b64encode(model.encode()).decode().rstrip("=")
    assert custom_model_identity(f"custom/{provider}/1/{encoded}") == model
    assert custom_model_identity(f"custom/{provider}/2/{encoded}", allow_config_revision=True) == model
    for invalid in (model, f"builtin/{encoded}", f"custom/{provider}/1/{encoded}==="):
        with pytest.raises(E2EError, match="NATIVE_CUSTOM_MODEL_ENCODING_INVALID"):
            custom_model_identity(invalid)
    with pytest.raises(E2EError, match="NATIVE_CUSTOM_MODEL_ENCODING_INVALID"):
        custom_model_identity(f"custom/{provider}/2/{encoded}")


@pytest.mark.parametrize("harness,api_format,pin", [
    ("astronstudio", "openai_response", {"prepared_model_id": "org/model"}),
    ("workbuddy", "openai_chat", {}),
])
@pytest.mark.parametrize("template,requested,expected", [
    (custom.TEMPLATE, None, None),
    (custom.REASONING_TEMPLATE, None, "high"),
    (custom.REASONING_TEMPLATE, "low", "low"),
])
def test_prepare_uses_private_credential_and_binds_run_to_its_session(
        tmp_path, monkeypatch, harness, api_format, pin, template, requested, expected):
    key = "synthetic-prepare-key"
    monkeypatch.setenv(custom.KEYS_ENV, json.dumps({"4": key}))
    raw = plan(harness, api_format)
    raw["units"][0].update(template=template, reasoning_effort=requested)
    unit = normalize_plan(raw)["units"][0]
    assert unit["reasoning_effort"] == expected
    product = "astudio" if harness == "astronstudio" else harness
    (tmp_path / "metadata").mkdir()
    (tmp_path / "metadata/health.json").write_text(json.dumps({"capabilities": ["prepare"]}))
    client = Mock()
    client.download.return_value = json.dumps({"schema_version": 2, "status": "prepared",
        "product": product, "model_id": "org/model", "selection_name": "org/model"}).encode()
    driver = SimpleNamespace(unit=unit, product=product, client=client, staging=tmp_path,
        store=Mock(), key="key", _job=Mock(return_value={"exit_code":0}))
    driver.store.get.return_value = {"attempt_id":"exec-fixture"}
    custom.prepare(driver, "owned", "wgui")
    prepared = json.loads((tmp_path / "metadata/custom-model-prepare.json").read_text())
    assert prepared["custom_model"].get("options", {}).get("reasoning") == (
        {"default_effort": expected} if expected else None
    )
    private = client.upload_private.call_args.args
    assert private[0] == "owned" and private[2] == key.encode()
    assert key not in repr(driver._job.call_args.args)
    assert key not in "".join(file.read_text() for file in (tmp_path / "metadata").glob("*.json"))
    config = {"model":"placeholder"}
    custom.apply_to_run(driver, "owned", config)
    assert config == {"model": "org/model", **pin}
    with pytest.raises(E2EError,match="CUSTOM_MODEL_PREPARE_RECEIPT_MISMATCH"):
        custom.apply_to_run(driver, "another", config)
