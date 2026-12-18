"""Contract checks at the final dispatch boundary. No container or network needed."""
import json
import subprocess
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from src.agents.astronclaw import AstronClawAgent
from src.agents.openclaw import OpenClawAgent
from src.agents.opencode import OpenCodeAgent
from src.agents.codex import CodexAgent
from src.agents.astroncode import AstronCodeAgent
from src.utils.grading import _build_grading_env_args


@pytest.mark.parametrize("adapter", [OpenClawAgent, AstronClawAgent])
def test_custom_endpoint_owns_both_model_routes(adapter):
    runner = adapter(gateway_port=1000, openrouter_api_key="unrelated")
    providers = {"platform": {"api": "openai-responses", "models": [{"id": "org/model"}]}}
    spec = SimpleNamespace(model="platform/org/model", task_id="test", models_config={"providers": providers})
    with (patch("src.agents.openclaw.runner.inject_openclaw_models") as inject,
          patch("subprocess.run", return_value=SimpleNamespace(returncode=0)) as run):
        runner._configure_models(spec)
        inject.assert_called_once_with(spec.task_id, spec.models_config)
        assert [call.args[0][-1] for call in run.call_args_list] == [spec.model, spec.model]
        assert all("unrelated" not in str(call) for call in run.call_args_list)
        runner.image_model = "unknown/img"
        with pytest.raises(ValueError):
            runner._configure_models(spec)
        assert run.call_count == 2


@pytest.mark.parametrize("adapter", [OpenClawAgent, AstronClawAgent])
def test_cli_version_comes_from_selected_image(adapter):
    with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, "AstronClaw 9.1.4-rc.5 (build)\n", "")) as run:
        assert adapter._probe_harness_version("container") == "9.1.4-rc.5"
        assert run.call_args.args[0] == ["docker", "exec", "container", "openclaw", "--version"]
        run.return_value = subprocess.CompletedProcess([], 1, "", "not installed")
        assert adapter._probe_harness_version("container") == ""


@pytest.mark.parametrize("api,module", [
    ("openai_chat", "@ai-sdk/openai-compatible"),
    ("openai_response", "@ai-sdk/openai"),
    ("anthropic", "@ai-sdk/anthropic"),
])
def test_opencode_honors_endpoint_protocol(monkeypatch, api, module):
    monkeypatch.setenv("WCB_OPENCODE_API_FORMAT", api)
    runner = OpenCodeAgent(openrouter_base_url="https://test.invalid/v1")
    config = json.loads(runner._render_opencode_config("openrouter/org/model", True))
    provider, = config["provider"].values()
    assert provider["npm"] == module and "org/model" in provider["models"]


def test_managed_provider_precedes_astroncode_prefix(monkeypatch):
    monkeypatch.setenv("ASTRONCODE_MODEL_PROVIDER", "openrouter")
    agent = AstronCodeAgent(openrouter_base_url="https://probe.invalid/v1")
    for model in ("xspark-test", "xop-test", "gpt-test"):
        cfg = agent._render_codex_config(model, "high", None, "test", True)
        assert 'base_url = "https://probe.invalid/v1"' in cfg
        assert f'model = "{model}"' in cfg


def test_grading_takes_own_endpoint_only(monkeypatch):
    for suffix in ("API_KEY", "BASE_URL"):
        monkeypatch.setenv("OPENROUTER_" + suffix, "candidate")
        monkeypatch.setenv("WCB_JUDGE_OPENROUTER_" + suffix, "judge")
    args = _build_grading_env_args("test", "", None)
    assert "OPENROUTER_BASE_URL=judge" in args
    assert "OPENROUTER_API_KEY=judge" in args
    assert "OPENROUTER_API_KEY=candidate" not in args


@pytest.mark.parametrize("agent", [CodexAgent, AstronCodeAgent])
def test_no_implicit_cli_effort(monkeypatch, agent):
    monkeypatch.delenv("CODEX_REASONING_EFFORT", raising=False)
    monkeypatch.delenv("ASTRONCODE_REASONING_EFFORT", raising=False)
    assert agent()._default_reasoning_effort_for_model("model") is None
    assert agent(reasoning_effort_default="low")._default_reasoning_effort_for_model("model") == "low"
