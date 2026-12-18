import base64
import json
from unittest.mock import Mock, call

import pytest
from requests import ReadTimeout

from src.e2e import workspace_environment as env
from src.e2e.agentcube import PlatformError
from src.e2e.common import E2EError, read_json


def sandbox(tmp_path):
    return Mock(uses_scoring_runtime=False, staging=tmp_path)


def proof():
    value = {"profile": env.PROFILE, "platform": "windows", "workspace": env.WINDOWS_ROOT,
             "alias": env.WINDOWS_ALIAS, "alias_verified": True,
             "python": {"version": [3, 12], "executable": "python.exe"}}
    return {"output": base64.b64encode(json.dumps(value).encode()).decode()}


def test_workspace_retry_keeps_session_and_never_dispatches(tmp_path):
    d = sandbox(tmp_path)
    timeout = PlatformError("AGENTCUBE_REQUEST_TIMEOUT", uncertain=True)
    timeout.__cause__ = ReadTimeout("private")
    probe = {"output": "WCB_WINDOWS_READY"}
    d.client.windows_execute.side_effect = [timeout, probe, timeout,
        PlatformError("gateway", platform_code="20008"), proof()]
    assert env.prepare(d, "original", str)["alias_verified"]
    attempts = d.client.windows_execute.call_args_list
    assert attempts[0] == attempts[1] == call("original", env.CHANNEL_PROBE, timeout=15)
    assert attempts[2:] == [call("original", env.preparation_script(), timeout=120)] * 3
    assert d.stop.wait.call_args_list == [call(2), call(2), call(4)]
    assert len(d.client.method_calls) == 5
    telemetry = read_json(tmp_path / "metadata/workspace-preparation.json")
    assert telemetry["verified"] and telemetry["local_write_ms"] >= 0
    assert [entry["status"] for entry in telemetry["attempts"]] == [
        "timeout", "received", "timeout", "timeout", "received"]
    assert "private" not in json.dumps(telemetry)
    d.client.windows_execute.side_effect = [proof()]
    assert env.prepare(d, "original", str, recheck=True)["alias_verified"]
    assert read_json(tmp_path / "metadata/workspace-preparation.json") == telemetry
    recheck = read_json(tmp_path / "metadata/workspace-recheck.json")
    assert [entry["stage"] for entry in recheck["attempts"]] == ["workspace"]


@pytest.mark.parametrize("in_workspace", [False, True])
def test_retries_are_bounded_and_transport_uncertainty_preserved(tmp_path, in_workspace):
    d = sandbox(tmp_path)
    first = [{"output": "WCB_WINDOWS_READY"}] if in_workspace else []
    d.client.windows_execute.side_effect = first + [PlatformError("AGENTCUBE_REQUEST_TIMEOUT", uncertain=True)] * 3
    with pytest.raises(PlatformError, match="WINDOWS_.*_TIMEOUT") as exc:
        env.prepare(d, "original", str)
    assert exc.value.uncertain and d.client.windows_execute.call_count == len(first) + 3
    assert not read_json(tmp_path / "metadata/workspace-preparation.json")["verified"]
    assert not (tmp_path / "metadata/workspace-environment.json").exists()


def test_no_retry_on_bad_output_or_cancellation(tmp_path):
    d = sandbox(tmp_path)
    d.client.windows_execute.return_value = {"output": "not-ready"}
    with pytest.raises(E2EError, match="CHANNEL_UNVERIFIED"):
        env.prepare(d, "sid", str)
    d.client.windows_execute.assert_called_once()
    d = sandbox(tmp_path)
    d.client.windows_execute.side_effect = PlatformError("AGENTCUBE_REQUEST_TIMEOUT")
    d.checkpoint.side_effect = [None, E2EError("CANCELLED")]
    with pytest.raises(E2EError, match="CANCELLED"):
        env.prepare(d, "sid", str)
    d.client.windows_execute.assert_called_once()
