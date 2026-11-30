import copy
import hashlib
import json
from pathlib import Path

import pytest

from src.e2e.backend import DRIVERS, GUEST_WORKSPACE, process_cleanup_script
from src.e2e.common import E2EError, atomic_json, read_json
from src.e2e.product_trace import normalize_product
from src.e2e.trace import resource_metrics
from src.e2e.preparation import normalize_plan, prepare_batch
from src.e2e.agentcube import AgentCubeConfig
from src.e2e.engine import run_batch
from src.e2e.handoff import prepare_scoring_context
from src.e2e.store import BatchStore
from tests.e2e.test_scheduler import FakeDriver, Provider


def fixture(path, product, prompt, identity):
    workflow = {"model": "高级" if product == "qwenwork" else "自动", "permission": "full_access", "mode": "通用", "workspace": GUEST_WORKSPACE}
    if product == "qwenwork":
        rows = [
            {"type": "user", "uuid": "u", "parentUuid": None, "sessionId": "sid", "cwd": GUEST_WORKSPACE,
             "timestamp": "2026-11-30T00:00:00Z", "humanInput": {"text": prompt}, "message": {"content": prompt}},
            {"type": "assistant", "uuid": "c", "parentUuid": "u", "sessionId": "sid", "timestamp": "2026-11-30T00:00:01Z",
             "requestTokenAnchor": {"requestId": "req"}, "message": {"content": [{"type": "tool_use", "id": "tool", "name": "read_file", "input": {"path": "input.txt"}}]}},
            {"type": "user", "uuid": "r", "parentUuid": "c", "sessionId": "sid", "message": {"content": [{"type": "tool_result", "tool_use_id": "tool", "content": "input"}]}},
            {"type": "assistant", "uuid": "a", "parentUuid": "r", "sessionId": "sid", "timestamp": "2026-11-30T00:00:02Z", "message": {"content": [{"type": "text", "text": "done"}]}},
            {"type": "active-leaf", "leafUuid": "a"},
        ]
    else:
        # Current Doubao versions omit the user row and all timestamps.
        rows = [{"role": "assistant", "tool_calls": [{"id": "tool", "function": {"name": "read_file", "arguments": '{"path":"input.txt"}'}}]},
                {"role": "tool", "tool_call_id": "tool", "content": "input"},
                {"role": "assistant", "content": "done"}]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows))
    usage_rows = [{"type": kind, "turn_id": "turn", "session_id": "sid", "data": data, **extra} for kind, data, extra in [
        ("turn.started", {"is_subagent": False}, {}), ("input.prompt.submitted", {}, {}),
        ("model.request.started", {}, {"request_id": "req"}),
        ("model.response.completed", {"provider": "qoder", "input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": 10}, {"request_id": "req"}),
        ("turn.finished", {"input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": 10}, {})]]
    return dict(product=product, identity=identity, prompt=prompt, guest_cwd=GUEST_WORKSPACE, requested_model=workflow["model"],
        report={"schema_version": 2, "status": "completed", "accepted_at": "2026-11-30T00:00:00Z", "finished_at": "2026-11-30T00:00:02Z"},
        product_report={"product_report": True, "status": "completed", "completion_source": product + "_native_trace", "workflow": workflow, "session_id": "sid"},
        diagnostics={"product": product, "status": "succeeded", "workflow": workflow, "instruction_sha256": hashlib.sha256(prompt.encode()).hexdigest()},
        ownership={"session_id": "sid", "fresh": True, "changed_count": 1, "raw_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}, usage_rows=usage_rows)


@pytest.mark.parametrize("product", ["qwenwork", "doubaowork"])
def test_bound_native_usage_timing_and_permission(tmp_path, product):
    path = tmp_path / "session.jsonl"
    context = fixture(path, product, "请读取输入", {"batch_id": "b", "unit_id": "u", "task_id": "t", "attempt_id": "a"})
    bound = normalize_product(path, **context)
    metrics = resource_metrics(context["identity"], bound, [])
    assert not bound["missing"] and len(bound["calls"]) == 1
    assert metrics["metrics"]["usage"]["total_tokens"]["value"] == (120 if product == "qwenwork" else None)
    assert metrics["metrics"]["timing"]["agent_duration_seconds"]["value"] == (2 if product == "qwenwork" else None)
    assert metrics["metrics"]["timing"]["duration_seconds"]["value"] == (2 if product == "doubaowork" else None)
    for field, value in [("fresh", False), ("changed_count", 2)]:
        changed = copy.deepcopy(context); changed["ownership"][field] = value
        with pytest.raises(E2EError, match="FRESH_SESSION_REQUIRED"):
            normalize_product(path, **changed)
    changed = copy.deepcopy(context); changed["diagnostics"]["instruction_sha256"] = "0" * 64
    with pytest.raises(E2EError, match="DISPATCH_UNVERIFIED"):
        normalize_product(path, **changed)
    script = process_cleanup_script("C:\\proof.json", GUEST_WORKSPACE, product=product)
    assert ("QwenWorkCN.exe" if product == "qwenwork" else "DoubaoWork.exe") in script
    assert "AStudio.exe" not in script


def test_qwen_usage_requires_complete_bound_reconciliation(tmp_path):
    path = tmp_path / "s.jsonl"
    context = fixture(path, "qwenwork", "prompt", {})
    context["usage_rows"][-1]["data"]["input_tokens"] += 1
    assert normalize_product(path, **context)["usage"] is None


def test_doubao_explicit_reasoning_requires_actual_readback(tmp_path):
    path = tmp_path / "s.jsonl"
    context = fixture(path, "doubaowork", "prompt", {})
    context["requested_effort"] = "high"
    with pytest.raises(E2EError, match="REASONING_UNVERIFIED"):
        normalize_product(path, **context)
    for value in [context["product_report"]["workflow"], context["diagnostics"]["workflow"]]:
        value.update(reasoning="high", actual_reasoning="高", reasoning_verified=True)
    assert normalize_product(path, **context)["reasoning_effort"] == "high"
    context["usage_rows"] = []
    assert normalize_product(path, **context)["usage"] is None


@pytest.mark.parametrize("product", ["qwenwork", "doubaowork"])
def test_general_seal_and_frozen_scoring_handoff(tmp_path, product):
    repo = Path(__file__).resolve().parents[2]
    plan = {"batch_id": product + "-handoff", "selection": {"scenario": "general", "dataset": "general-custom60-v1",
        "task_ids": ["03_Social_Interaction_task_003_colleague_leave_reply"]},
        "units": [{"harness": product, "model": "高级" if product == "qwenwork" else "自动"}]}
    batch = prepare_batch(repo, tmp_path, plan)
    assert normalize_plan(plan)["units"][0]["template"] == "winarena-pc-20261125-a"
    assert ("agentcube", product) in DRIVERS
    provider = Provider()

    class Driver(FakeDriver):
        def execute(self):
            self.store.update(self.item["key"], "CREATING", creation_intent_at="created", runtime=self.config.public())
            self.store.update(self.item["key"], "RUNNING", session_id="fake")
            identity = {"batch_id": batch.name + "-r0001", "unit_id": self.item["unit_id"], "task_id": self.item["task_id"], "attempt_id": self.item["attempt_id"]}
            prompt = (batch / self.task["input_root"] / "execution/PROMPT.md").read_text()
            raw = self.staging / "native/session.jsonl"
            context = fixture(raw, product, prompt, identity)
            bound = normalize_product(raw, **context)
            atomic_json(self.staging / "metadata/native-binding.json", {k: v for k, v in bound.items() if k != "events"})
            atomic_json(self.staging / "metadata/report.json", context["report"])
            (self.staging / "collect/workspace").mkdir(parents=True)
            (self.staging / "collect/workspace/answer.txt").write_text("done")
            atomic_json(self.staging / "collect/evidence/diagnostics.json", {"product_version": "synthetic"})
            return {"identity": identity, "binding": bound, "native_path": "native/session.jsonl", "report": context["report"],
                "workspace": "collect/workspace", "cleanup": {"schema": "wildclawbench.agentcube-process-cleanup/v1", "phase": "completed",
                "supported": True, "success": True, "platform": "win32", "workspace": GUEST_WORKSPACE, "before": [], "after": [], "quiet_observed_milliseconds": 5000}}

    try:
        run_batch(batch, AgentCubeConfig(user_id="test", auth_token="fake"), driver_factory=lambda **kw: Driver(**kw, provider=provider))
        store = BatchStore(batch)
        assert store.rows()[0]["phase"] == "COMPLETED", store.rows()[0].get("error")
        claim = store.claim_score("fixture", 1, mode="streaming")
        context = prepare_scoring_context(batch, claim["key"], claim["claim_id"])
        assert context["verification"]["status"] == "PASS"
        record = read_json(Path(context["context_root"]) / context["execution_record"])
        assert record["harness"]["id"] == product
    finally:
        for path in tmp_path.rglob("*"):
            if path.is_dir(): path.chmod(0o700)
