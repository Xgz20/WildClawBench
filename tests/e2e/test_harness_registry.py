"""A driver can be installed before its first platform-managed template."""
import json
from pathlib import Path

import pytest

from src.e2e import backend, protocol
from src.e2e.agentcube import AgentCubeConfig
from src.e2e.common import E2EError
from src.e2e.engine import run_batch
from src.e2e.preparation import normalize_plan, prepare_batch
from src.e2e.store import BatchStore
from tests.e2e.test_scheduler import FakeDriver, Provider


REPO = Path(__file__).resolve().parents[2]


class ExampleDriver:
    product = "example-office"
    harness_display_name = "Example Office"

    def __init__(self, **kwargs):
        pytest.fail("Discovery and preparation must not start a driver")


def test_executor_registry_is_independent_of_template_publication(tmp_path, monkeypatch):
    path = tmp_path / "profiles.json"
    path.write_text(json.dumps({"profiles": []}))
    monkeypatch.setenv("WCB_E2E_CAPABILITIES_FILE", str(path))
    key = ("agentcube", "example-client")
    monkeypatch.setitem(backend.DRIVERS, key, ExampleDriver)
    description = protocol.describe(REPO)
    assert "execution-harness-registry-v1" in description["capabilities"]
    assert description["profiles"] == []
    assert {entry["harness"] for entry in description["execution_harnesses"]} == {
        harness for (provider, harness) in backend.DRIVERS if provider == "agentcube"}
    assert {"backend": "agentcube", "harness": key[1], "product": "example-office",
            "display_name": "Example Office"} in description["execution_harnesses"]

    binding = {"namespace": "test-windows", "id": 7, "profile_id": "example-v1",
               "image_digest": "sha256:" + "1" * 64, "waa_revision": "a" * 40}
    profile = {"id": "example-v1", "harness": key[1], "template": "example-2026", "template_binding": binding,
               "scenarios": ["web"], "models": [{"id": "new-model", "reasoning_efforts": ["none", "adaptive"],
                                                 "default_effort": "adaptive"},
                                                {"id": "spark-x2.6", "reasoning_efforts": ["high"]}]}
    path.write_text(json.dumps({"profiles": [profile]}))
    raw = {"batch_id": "example", "selection": {"scenario": "web", "library_dataset": "web-custom",
            "task_ids": ["07_Website_Generation_task_001_daymark_product_website"]},
           "units": [{"harness": key[1], "model": "new-model"}]}
    unit = normalize_plan(raw)["units"][0]
    assert unit["template_binding"] == binding
    assert unit["template"] == "example-2026" and unit["reasoning_effort"] == "adaptive"
    assert protocol.preflight(REPO, raw)["valid"]
    batch = prepare_batch(REPO, tmp_path, raw)
    frozen = json.loads((batch / "batch.json").read_text())["units"][0]
    assert frozen["harness_display_name"] == "Example Office"
    assert frozen["template_binding"] == binding

    # Dispatch through the real table, using the local fixture's native turn.
    provider = Provider()

    class LocalDriver(FakeDriver):
        product = "example-office"
        harness_display_name = "Example Office"

        def __init__(self, **kwargs):
            super().__init__(provider=provider, **kwargs)
            self.task = {**self.task, "prompt": (self.batch / self.task["input_root"] / "execution/PROMPT.md").read_text()}

    monkeypatch.setitem(backend.DRIVERS, key, LocalDriver)
    local = prepare_batch(REPO, tmp_path, {**raw, "batch_id": "local",
                          "units": [{"harness": key[1], "model": "spark-x2.6"}]})
    run_batch(local, AgentCubeConfig(user_id="test", auth_token="fake"))
    assert len(provider.calls) == 1 and BatchStore(local).rows()[0]["phase"] == "COMPLETED"

    # A stale or forged profile never registers an adapter.
    monkeypatch.delitem(backend.DRIVERS, key)
    assert not protocol.describe(REPO)["profiles"][0]["enabled"]
    assert not any(row["harness"] == key[1] for row in protocol.describe(REPO)["execution_harnesses"])
    with pytest.raises(E2EError, match="SANDBOX_DRIVER_UNAVAILABLE"):
        normalize_plan(raw)
    with pytest.raises(E2EError, match="SANDBOX_DRIVER_UNAVAILABLE"):
        backend.driver_for(frozen)
