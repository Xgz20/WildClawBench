import json
from unittest.mock import Mock

import pytest

from src import workflow_cli_scoring
from src.e2e.agentcube import AgentCubeConfig, PlatformError


@pytest.mark.parametrize("receipt", [
    {"status": "graded", "scores": {"overall_score": .9, "crosscheck": 0}},
    {"status": "evaluation_error", "error": "WF50_WINDOWS_CASE_RUNTIME_MISSING"},
])
@pytest.mark.parametrize("enveloped", [False, True])
def test_workflow_cli_scoring_uses_windows_result_and_releases_vm(monkeypatch, tmp_path, receipt, enveloped):
    source = tmp_path / "source"
    private = source / "workspace/gt"
    private.mkdir(parents=True)
    (private / "run_tests.py").write_text("# fixture")
    client = Mock()
    client.windows_execute.side_effect = [PlatformError("AGENTCUBE_REQUEST_TIMEOUT", uncertain=True),
                                          {"output": "completed"}]
    monkeypatch.setattr(workflow_cli_scoring.Stop, "wait", lambda self, seconds: False)
    downloaded = {"code": 0, "msg": "", "data": receipt} if enveloped else receipt
    client.windows_download.return_value = json.dumps(downloaded).encode()
    client.delete_session.return_value = {"confirmed": True}
    runtime = AgentCubeConfig()

    def driver(**kwargs):
        state = kwargs["store"]
        state.update(None, "PREPARING", session_id="sandbox-1", resource_held=True)
        mock = Mock(client=client, config=runtime)
        mock._ensure_session.return_value = "sandbox-1"
        return mock

    monkeypatch.setattr(workflow_cli_scoring, "AStudioSandboxDriver", driver)
    upload = Mock()
    monkeypatch.setattr(workflow_cli_scoring, "upload", upload)
    config = {"transport": "agentcube-desktop", "harness": "astudio", "timeout_seconds": 60,
              "model": "deepseek-v4.1-flash"}
    output = tmp_path / "output"
    if receipt["status"] == "graded":
        assert workflow_cli_scoring.score(source, output, config, runtime, {}) == receipt["scores"]
        result = json.loads((output / "result.json").read_text())
        assert result["scoring"]["judge_call_count"] == 0
    else:
        with pytest.raises(ValueError, match=receipt["error"]):
            workflow_cli_scoring.score(source, output, config, runtime, {})
        assert not (output / "result.json").exists()
    upload.assert_called_once()
    first, second = client.windows_execute.call_args_list
    assert first.args == second.args
    client.delete_session.assert_called_once_with("sandbox-1")
    client.close.assert_called_once()
