import copy
import hashlib
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.e2e.backend import DRIVERS, GUEST_WORKSPACE, process_cleanup_script
from src.e2e import DEFAULT_AGENTCUBE_TEMPLATE
from src.e2e.common import E2EError, atomic_json, read_json
from src.e2e.product_trace import normalize_product
from src.e2e.trace import resource_metrics
from src.e2e.preparation import normalize_plan, prepare_batch
from src.e2e.agentcube import AgentCubeConfig
from src.e2e.engine import run_batch
from src.e2e.handoff import prepare_scoring_context
from src.e2e.store import BatchStore
from tests.e2e.test_scheduler import FakeDriver, Provider


@pytest.mark.parametrize("observation,code", [
    ({"registered": True, "device_sha256": "5961b0dd3501e3069be8da356ef49c8376f1e085c26ff714eec9189eb914cf20"}, "TEMPLATE_DEVICE_CLONED"),
    ({"registered": False, "device_sha256": hashlib.sha256(b"").hexdigest()}, "DEVICE_REGISTRATION_MISSING"),
    ({"registered": True, "device_sha256": "not-a-digest"}, "DEVICE_OBSERVATION_INVALID"),
])
def test_doubao_device_gate_rejects_cloned_or_missing_registration(observation, code):
    from src.e2e.doubao_device import validate
    with pytest.raises(E2EError, match=code):
        validate(observation)

    if code == "TEMPLATE_DEVICE_CLONED":
        validate(observation, serial_admitted=True)
    else:
        with pytest.raises(E2EError, match=code):
            validate(observation, serial_admitted=True)


@pytest.mark.parametrize("product", ["doubaowork", "qwenwork"])
def test_failure_before_submission_never_exports_synced_history(product):
    from types import SimpleNamespace
    from src.e2e.product_driver import ProductSandboxMixin

    class Base:
        def salvage(self):
            return self._inventory_native("owned")
        def _inventory_native(self, sid):
            pytest.fail("Must not enumerate unowned history")
    class Driver(ProductSandboxMixin, Base):
        pass

    reads = []
    def download(sid, path):
        reads.append(path)
        raise FileNotFoundError(path)
    driver = Driver()
    driver.product = product
    driver.key = "attempt"
    driver.store = SimpleNamespace(get=lambda key: {})
    driver.client = SimpleNamespace(windows_download=download,
        windows_execute=lambda *args, **kwargs: pytest.fail("Must not enumerate unowned history"))
    assert driver.salvage() == {}
    assert not driver._failure_inventory_scope
    assert reads == ([r"C:\ProgramData\WGUI\staging\native-navigation.json"] if product == "doubaowork" else [])


def fixture(path, product, prompt, identity):
    workflow = {"model": "高级" if product == "qwenwork" else "自动", "permission": "full_access", "mode": "通用", "workspace": GUEST_WORKSPACE}
    if product == "doubaowork":
        workflow.update(runtime_profile="wildclawbench.doubaowork-runtime/v1", prompt_transport="unchanged", actual_model="自动 中")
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
        rows = [{"role": "assistant", "content": "读取输入",
                 "tool_calls": [{"id": "tool", "function": {"name": "read_file", "arguments": '{"path":"input.txt"}'}}]},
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
    context["usage_rows"] = []
    assert normalize_product(path, **context)["usage"] is None


@pytest.mark.parametrize("effort,label", [("low", "低"), ("auto", "自动"), ("high", "高"), ("adaptive-v2", "adaptive-v2")])
def test_qwen_reasoning_requires_matching_verified_menu(tmp_path, effort, label):
    path = tmp_path / "session.jsonl"
    context = fixture(path, "qwenwork", "prompt", {})
    context.update(requested_effort=effort, requested_model="Qwen4-Max")
    workflow = context["product_report"]["workflow"]
    workflow.update(model="Qwen4-Max", actual_model="Qwen4-Max", reasoning=label,
                    actual_reasoning=label, reasoning_verified=True)
    assert normalize_product(path, **context)["reasoning_effort"] == effort
    for invalid in ({"actual_model": "other"}, {"actual_reasoning": None},
                    {"reasoning": None}, {"reasoning_verified": False}):
        changed = copy.deepcopy(context)
        changed["product_report"]["workflow"].update(invalid)
        with pytest.raises(E2EError, match="PRODUCT_REASONING_UNVERIFIED"):
            normalize_product(path, **changed)


@pytest.mark.parametrize("effort", [None, "none", "low", "auto", "high", "adaptive-v2"])
def test_qwen_request_preserves_explicit_auto_and_omits_product_default(tmp_path, monkeypatch, effort):
    from src.e2e.backend import QwenWorkSandboxDriver
    from src.e2e import windows_workspace

    driver = object.__new__(QwenWorkSandboxDriver)
    driver.batch, driver.staging = tmp_path, tmp_path / "out"
    driver.client = Mock()
    driver.task = {"input_root": "case"}
    driver._prompt_input = Mock(return_value=(b"prompt", {}))
    driver._upload_workspace = Mock()
    monkeypatch.setattr(windows_workspace, "install", Mock())
    plan = {"selection": {"scenario": "web"}, "units": [
        {"harness": "qwenwork", "model": "Qwen4-Max", "reasoning_effort": effort}]}
    driver.unit = normalize_plan(plan)["units"][0]
    driver._upload("sandbox")
    config = read_json(driver.staging / "metadata/run-request.json")["product_config"]
    expected = {"permission": "full_access"}
    if effort not in (None, "none"):
        expected["reasoning"] = effort
    assert config == {"model": "Qwen4-Max", "ui": expected}
    assert driver.unit["reasoning_effort"] == expected.get("reasoning")


@pytest.mark.parametrize("harness,wire", [
    ("astronstudio", "Adaptive-v2"), ("chatgpt-desktop", "adaptive-v2"), ("doubaowork", "adaptive-v2"),
])
def test_client_requests_keep_new_model_and_tier(tmp_path, monkeypatch, harness, wire):
    from src.e2e import backend, windows_workspace

    driver = object.__new__(DRIVERS[("agentcube", harness)])
    driver.batch, driver.staging = tmp_path, tmp_path / "out"
    driver.client = Mock()
    driver.task = {"input_root": "case"}
    driver._prompt_input = Mock(return_value=(b"prompt", {}))
    driver._upload_workspace = Mock()
    driver._uses_gateway = Mock(return_value=False)
    driver._phase = Mock()
    driver.native_builtin_model = None
    monkeypatch.setattr(windows_workspace, "install", Mock())
    monkeypatch.setattr(backend, "read_astudio_native_model", Mock(return_value={
        "name": "new-model", "slug": "native-new-model"}))
    driver.unit = {"model": "new-model", "reasoning_effort": "adaptive-v2", "timeout_override": 300}
    if harness == "chatgpt-desktop":
        monkeypatch.setattr(backend.AStudioSandboxDriver, "preflight", Mock())
        driver.preflight()
    driver._upload("sandbox")
    config = read_json(driver.staging / "metadata/run-request.json")["product_config"]
    assert config["model"] == "new-model" and config["ui"]["reasoning"] == wire
    if harness == "astronstudio":
        backend.read_astudio_native_model.assert_not_called()
        driver.key, driver.store = "unit", Mock()
        driver.store.get.return_value = {"phase": "COLLECTING"}
        normalize = Mock(side_effect=[E2EError("TESTED_MODEL_MISMATCH"), {"verified": True}])
        monkeypatch.setattr(backend, "normalize_rollout", normalize)
        assert driver._normalize_native_turn("sandbox", tmp_path / "trace", {}, "test", {})["verified"]
        assert [call.kwargs["requested_model"] for call in normalize.call_args_list] == ["new-model", "native-new-model"]
        assert driver._native_model() == "native-new-model"
        normalize.side_effect = E2EError("TESTED_MODEL_MISMATCH")
        with pytest.raises(E2EError, match="TESTED_MODEL_MISMATCH"):
            driver._normalize_native_turn("sandbox", tmp_path / "trace", {}, "test", {})
        backend.read_astudio_native_model.assert_called_once()


def test_qwen_explicit_effort_requires_published_model_and_controller(tmp_path, monkeypatch):
    from src.e2e import protocol
    from src.e2e.cli import build_parser
    from src.e2e.backend import QwenWorkSandboxDriver

    raw = {"selection": {"scenario": "web"}, "units": [
        {"harness": "qwenwork", "model": "Qwen4-Max", "template": "test-qwen", "reasoning_effort": "auto"}]}
    args = build_parser().parse_args(["run", "--workspace-root", str(tmp_path),
                                     "--harness", "qwenwork", "--reasoning-effort", "auto"])
    assert args.reasoning_effort == "auto"
    plan = normalize_plan(raw)
    unit = plan["units"][0]
    profile = {"id": "qwen", "harness": "qwenwork", "template": unit["template"],
               "enabled": True, "scenarios": ["web"], "reasoning_efforts": ["none", "low", "auto", "high"],
               "models": [{"id": "Qwen4-Max", "reasoning_efforts": ["none"]}]}
    monkeypatch.setattr(protocol, "profiles", lambda: [profile])
    monkeypatch.setattr(protocol, "resolve", lambda *_: (plan, [], {}, None, None))
    assert "qwenwork-reasoning-v1" in protocol.describe(Path(__file__).resolve().parents[2])["capabilities"]
    assert "REASONING_NOT_PUBLISHED" in {i["code"] for i in protocol.preflight(tmp_path, raw)["issues"]}
    with pytest.raises(E2EError, match="REASONING_NOT_PUBLISHED"):
        prepare_batch(tmp_path, tmp_path, raw)
    profile["models"][0]["reasoning_efforts"].append("auto")
    assert not protocol.preflight(tmp_path, raw)["issues"]
    raw["units"][0]["reasoning_effort"] = "medium"
    unpublished = normalize_plan(raw)
    issues, _ = protocol.check_unit_profiles(unpublished["units"], [])
    assert [issue["code"] for issue in issues] == ["REASONING_NOT_PUBLISHED"]
    profile["reasoning_efforts"].append("medium")
    profile["models"][0]["reasoning_efforts"].append("medium")
    assert protocol.check_unit_profiles(unpublished["units"], []) == ([], [])
    driver = object.__new__(QwenWorkSandboxDriver)
    driver.staging, driver.unit, driver.client = tmp_path, unit, Mock()
    driver.client.checked.return_value = json.dumps({"products": ["qwenwork"], "ui_fields": ["permission", "mode"]})
    with pytest.raises(E2EError, match="QWENWORK_CONTROLLER_REASONING_UNSUPPORTED"):
        driver._prepare_runtime("sandbox")
    driver.client.upload.assert_not_called()


def test_doubao_explicit_reasoning_requires_actual_readback(tmp_path):
    path = tmp_path / "s.jsonl"
    context = fixture(path, "doubaowork", "prompt", {})
    context["requested_effort"] = "high"
    with pytest.raises(E2EError, match="REASONING_UNVERIFIED"):
        normalize_product(path, **context)
    for value in [context["product_report"]["workflow"], context["diagnostics"]["workflow"]]:
        value.update(reasoning="high", actual_reasoning="高", reasoning_verified=True, actual_model="自动 高")
    assert normalize_product(path, **context)["reasoning_effort"] == "high"


def test_doubao_native_reasoning_checks_readback_instead_of_click_success():
    from types import SimpleNamespace
    from src.e2e.doubao_runtime import READBACK

    class Menu:
        def __init__(self, *, apply=True): self.current = "中"; self.apply = apply; self.stages = []
        def _activate(self): pass
        def _press_escape(self): pass
        def _model_trigger(self, **kwargs): return "trigger"
        def _open_menu(self, trigger): return [SimpleNamespace(window_text=lambda: "推理强度 " + self.current, expand=lambda: None)]
        def _entries(self): return [("MenuItem", name, None, name) for name in ["低", "中", "高"]]
        def _click(self, control):
            if isinstance(control, str) and self.apply: self.current = control
        def _stage(self, text): self.stages.append(text)
        def set_prompt(self, prompt): pass
        def send_task(self): pass

    scope = {"DoubaoWorkUiAutomation": Menu, "DoubaoWorkReasoning": SimpleNamespace(coerce=lambda value: SimpleNamespace(value={"high": "高"}[value])),
             "_contains": lambda text, needle: needle in text, "_norm": lambda text: text.strip(),
             "DoubaoWorkControlNotFound": ValueError, "time": SimpleNamespace(sleep=lambda seconds: None)}
    exec(READBACK, scope)
    menu = Menu()
    assert menu.select_reasoning("high") == "高" and menu.current == "高"
    menu = Menu(apply=False)
    with pytest.raises(ValueError, match="readback unverified"):
        menu.select_reasoning("high")
    assert not menu.stages


@pytest.mark.parametrize(("driver_hash", "ui_hash"), [
    ("DRIVER_SHA", "UI_SHA"), ("DRIVER_20261203_SHA", "UI_20261205_SHA"),
    ("DRIVER_20261203_SHA", "UI_20261210_SHA"),
])
def test_doubao_runtime_preserves_exact_prompt_at_both_send_sites(monkeypatch, driver_hash, ui_hash):
    from src.e2e import doubao_runtime as runtime
    source = b'''class DoubaoWorkUiDriver:
    def run(self):
        if True:
            if True:
                automation.select_model(self._model)
                automation.set_prompt(instruction + _CHAT_DELIVERY_HINT)
                automation.set_prompt(instruction + _CHAT_DELIVERY_HINT)
                accepted = instruction + _CHAT_DELIVERY_HINT
'''
    ui = b'class DoubaoWorkUiAutomation: pass\n'
    monkeypatch.setattr(runtime, driver_hash, hashlib.sha256(source).hexdigest())
    monkeypatch.setattr(runtime, ui_hash, hashlib.sha256(ui).hexdigest())
    changed = runtime.adapt_sources(source, ui, "high")["ui_driver.py"].decode()
    assert changed.count('automation.set_prompt(instruction)') == 2
    assert 'accepted = instruction + _CHAT_DELIVERY_HINT' in changed
    assert "self._wcb_reasoning = 'high'" in changed
    with pytest.raises(E2EError, match="SOURCE_UNSUPPORTED"):
        runtime.adapt_sources(source + b'\n# drift', ui, 'high')
    with pytest.raises(E2EError, match="SOURCE_UNSUPPORTED"):
        runtime.adapt_sources(source, ui + b'\n# drift', 'high')


def test_prompt_clipboard_is_restored_after_exact_composer_readback(monkeypatch):
    from itertools import count
    from types import ModuleType, SimpleNamespace
    import sys
    from src.e2e.doubao_runtime import READBACK

    clipboard = ModuleType('win32clipboard'); clipboard.value = 'previous'
    keyboard = ModuleType('pywinauto.keyboard')
    package = ModuleType('pywinauto'); package.__path__ = []
    active = None
    def send_keys(keys, **kwargs):
        if keys == '^c': clipboard.value = active.editor if not active.corrupt else 'truncated'
    keyboard.send_keys = send_keys
    monkeypatch.setitem(sys.modules, 'win32clipboard', clipboard)
    monkeypatch.setitem(sys.modules, 'pywinauto', package)
    monkeypatch.setitem(sys.modules, 'pywinauto.keyboard', keyboard)

    class Editor:
        def __init__(self): self.editor = ''; self.corrupt = False; self.stages = []
        @staticmethod
        def _clipboard_read(module): return module.value
        @staticmethod
        def _clipboard_write(module, value): module.value = value
        def set_prompt(self, prompt):
            old = self._clipboard_read(clipboard)
            self._clipboard_write(clipboard, prompt)
            self._clipboard_write(clipboard, old)
            # Simulate Electron consuming Ctrl+V after the old finally block.
            self.editor = clipboard.value
        def _stage(self, value): self.stages.append(value)
        def send_task(self): pass

    ticks = count()
    scope = {'DoubaoWorkUiAutomation': Editor, 'DoubaoWorkAutomationError': ValueError,
             'time': SimpleNamespace(monotonic=lambda: next(ticks), sleep=lambda seconds: None)}
    exec(READBACK, scope)
    active = Editor(); active.set_prompt('中文\n完整题面')
    assert active.editor == '中文\n完整题面'
    assert active._wcb_prompt_sha256 == hashlib.sha256('中文\n完整题面'.encode()).hexdigest()
    assert clipboard.value == 'previous'
    active = Editor(); active.corrupt = True
    with pytest.raises(ValueError, match='READBACK_MISMATCH'): active.set_prompt('complete prompt')
    assert active._wcb_prompt_sha256 is None and clipboard.value == 'previous'


def test_native_navigation_uses_visible_document_identity_only():
    from types import SimpleNamespace
    import time
    from src.e2e.doubao_runtime import READBACK
    class UI:
        def set_prompt(self, prompt): pass
        def send_task(self): pass
    scope = {'DoubaoWorkUiAutomation': UI, 'time': time}
    exec(READBACK, scope)
    def document(uri, visible=True):
        return SimpleNamespace(is_visible=lambda: visible, legacy_properties=lambda: {'Value': uri})
    ui = UI(); ui._wcb_prompt_sha256 = 'expected'
    ui.window = SimpleNamespace(descendants=lambda **kw: [document('chrome://doubaowork-chat/chat/38457633860027650'),
        document('chrome://doubaowork-chat/chat/38457469761573890', False)])
    value = ui._wcb_read_navigation()
    assert value['conversation_id'] == '38457633860027650' and value['prompt_sha256'] == 'expected'
    ui.window = SimpleNamespace(descendants=lambda **kw: [document('chrome://doubaowork-chat/chat/38457633860027650'),
        document('chrome://doubaowork-chat/chat/38457469761573890')])
    assert ui._wcb_read_navigation() is None


def test_doubao_binds_only_controller_session_across_chromium_profiles(tmp_path):
    from unittest.mock import Mock
    from src.e2e.backend import DoubaoWorkSandboxDriver
    path = tmp_path / 'source.jsonl'
    context = fixture(path, 'doubaowork', 'prompt', {})
    driver = object.__new__(DoubaoWorkSandboxDriver)
    driver.staging = tmp_path / 'staging'; driver.unit = {'model': '自动'}
    driver.client = Mock(); driver.client.download.return_value = json.dumps(context['product_report']).encode()
    driver.client.windows_download.return_value = path.read_bytes()
    primary = driver.native_root + r'\Profile 2\.doubaowork\agent_mode\workspace\.sessions\sid\agents\main\system\trajectory.jsonl'
    other = primary.replace('\\sid\\', '\\unrelated\\')
    entry = {'Length': path.stat().st_size, 'Sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    driver._inventory_native = lambda sid: {primary: entry, other: entry}
    driver._read_diagnostics = lambda sid: context['diagnostics']
    driver._usage_rows = lambda sid, session_id: []
    _, binding = driver._bound_native('owned-vm', {}, context['report'], {}, 'prompt', 'before-cleanup')
    assert binding['session']['session_id'] == 'sid'
    driver.client.windows_download.assert_called_once_with('owned-vm', primary)
    assert read_json(driver.staging / 'metadata/before-cleanup-native-scope.json')['excluded_paths'] == [other]


@pytest.mark.parametrize("product", ["qwenwork", "doubaowork"])
@pytest.mark.parametrize("scene", ["general", "web"])
def test_seal_and_frozen_scoring_handoff(tmp_path, monkeypatch, product, scene):
    monkeypatch.setenv("WCB_DOUBAOWORK_SERIAL_ROOT", str(tmp_path / "serial"))
    repo = Path(__file__).resolve().parents[2]
    plan = {"batch_id": product + "-handoff", "selection": {"scenario": "general", "dataset": "general-custom60-v1",
        "task_ids": ["03_Social_Interaction_task_003_colleague_leave_reply"]},
        "units": [{"harness": product, "model": "高级" if product == "qwenwork" else "自动"}]}
    if scene == "web":
        plan["selection"] = {"scenario": "web", "library_dataset": "web-custom",
                             "task_ids": ["07_Website_Generation_task_001_daymark_product_website"]}
    batch = prepare_batch(repo, tmp_path, plan)
    assert normalize_plan(plan)["units"][0]["template"] == DEFAULT_AGENTCUBE_TEMPLATE
    if product == "doubaowork":
        assert normalize_plan(plan)["execution_concurrency"] == 1
        assert normalize_plan(plan)["units"][0]["max_concurrency"] == 1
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
            if scene == "web": (self.staging / "collect/workspace/index.html").write_text("<html><body>done</body></html>")
            atomic_json(self.staging / "collect/evidence/diagnostics.json", {"product_version": "synthetic"})
            return {"identity": identity, "binding": bound, "native_path": "native/session.jsonl", "report": context["report"],
                "workspace": "collect/workspace", "cleanup": {"schema": "wildclawbench.agentcube-process-cleanup/v1", "phase": "completed",
                "supported": True, "success": True, "platform": "win32", "workspace": GUEST_WORKSPACE, "before": [], "after": [], "quiet_observed_milliseconds": 5000}}

    try:
        run_batch(batch, AgentCubeConfig(user_id="test", auth_token="fake"), driver_factory=lambda **kw: Driver(**kw, provider=provider))
        store = BatchStore(batch)
        assert store.rows()[0]["phase"] == "COMPLETED", store.rows()[0].get("error")
        if product == "doubaowork":
            row = store.rows()[0]
            trace = read_json(batch / row["execution_root"] / "original/trace/trace-index.json")
            assert trace["raw_event_range"]["event_count"] == trace["transcript"]["event_count"] == 4
        claim = store.claim_score("fixture", 1, mode="streaming")
        context = prepare_scoring_context(batch, claim["key"], claim["claim_id"])
        if scene == "general":
            assert context["verification"]["status"] == "PASS"
            record = read_json(Path(context["context_root"]) / context["execution_record"])
            assert record["harness"]["id"] == product
        else:
            record = read_json(Path(context["context_root"]) / context["score_task_root"] / "execution_record.json")
            assert record["usage"]["total_tokens"] == (120 if product == "qwenwork" else None)
            assert record["tools"]["call_count"] == 1
            assert record["execution"]["duration_seconds"] == (None if product == "qwenwork" else 2)
    finally:
        for path in tmp_path.rglob("*"):
            if path.is_dir(): path.chmod(0o700)


@pytest.mark.parametrize("harness,runtime,mode", [
    ("qwenwork", {}, None), ("qwenwork", {"execution_mode": "通用"}, "通用"),
    ("doubaowork", {}, None), ("workbuddy", {}, None),
    ("workbuddy", {"workbuddy_regular_composer": True}, "日常办公"),
    ("workbuddy", {"workbuddy_regular_composer": False}, "代码开发"),
])
def test_execution_mode_is_a_frozen_capability(tmp_path, monkeypatch, harness, runtime, mode):
    from src.e2e import custom_models, windows_workspace
    from src.e2e.backend import DRIVERS

    if runtime:
        custom_models.validate_desktop_runtime(runtime, harness)
    driver = object.__new__(DRIVERS[("agentcube", harness)])
    driver.batch, driver.staging = tmp_path, tmp_path / "out"
    driver.task, driver.client = {"input_root": "case"}, Mock()
    driver._prompt_input = Mock(return_value=(b"prompt", {}))
    driver._upload_workspace = Mock()
    monkeypatch.setattr(windows_workspace, "install", Mock())
    driver.unit = {"harness": harness, "model": "selected", "timeout_override": 600,
                   "template": "future", "template_binding": {"desktop_runtime": runtime}}
    driver._upload("sandbox")
    ui = read_json(driver.staging / "metadata/run-request.json")["product_config"]["ui"]
    assert ui.get("mode") == mode and ("mode" in ui) == bool(mode)
    assert ("ask_mode" in ui) == (mode == "代码开发")
    assert ui["permission"] in ("full_access", "full access")


def test_native_doubao_uses_read_only_guest_without_restart(tmp_path):
    from src.e2e import doubao_runtime
    driver_source = b"""
NATIVE_MODEL_SELECTION_VERSION = 1
class DoubaoWorkUiDriver:
    def _do_automation(self, instruction):
        automation.set_permission(p)
        automation.select_model(m)
        automation.select_reasoning(r)
        automation.set_prompt(instruction)
        automation.send_task()
    def _workflow_details(self):
        return dict_placeholder
""".replace(b'dict_placeholder', b'{"model_selection_version": NATIVE_MODEL_SELECTION_VERSION, '
            b'"selected_workspace": x, "selected_permission": y, "selected_model": m, "selected_reasoning": r}')
    ui = b"""class DoubaoWorkUiAutomation:
    def select_model(self): pass
    def select_reasoning(self): pass
    def set_permission(self): pass
    def set_prompt(self): pass
    def send_task(self): pass
"""
    driver = Mock(staging=tmp_path, unit={"reasoning_effort": "high"})
    driver.client.download.side_effect = [driver_source, ui]
    doubao_runtime.prepare(driver, "sid")
    receipt = read_json(tmp_path / "metadata/doubaowork-runtime.json")
    assert receipt["schema"] == "wildclawbench.doubaowork-native-selection/v1"
    driver.client.upload.assert_not_called()
    driver.client.windows_execute.assert_not_called()
    for old, new in [(b"VERSION = 1", b"VERSION = 2"), (b"set_prompt(instruction)", b"set_prompt(instruction + hint)")]:
        assert not doubao_runtime.native_selection_v1(driver_source.replace(old, new), ui)
    assert not doubao_runtime.native_selection_v1(driver_source, ui.replace(b"select_reasoning", b"click"))


def native_receipt(path):
    ctx = fixture(path, "doubaowork", "test prompt", {})
    ctx["requested_effort"] = "high"
    product = ctx["product_report"]
    workflow = product["workflow"]
    workflow.clear()
    workflow.update(model_selection_version=1, selected_model=ctx["requested_model"],
                    selected_workspace=GUEST_WORKSPACE, selected_permission="全部允许",
                    selected_reasoning="高", reasoning="high", model=ctx["requested_model"],
                    workspace=GUEST_WORKSPACE, permission="full_access")
    product.update(schema_version=1, agent_id="agent-a", native_status="completed", ownership="assignment",
                   native_files=["native/trajectory.jsonl", "native/assignment.md"])
    ctx["diagnostics"].pop("instruction_sha256")
    ctx["diagnostics"].update(session_id="sid", task_timing={"submitted_at": "2026-11-30T00:00:00Z"})
    ctx["ownership"].update(
        source_path=r"C:\Users\Docker\.sessions\sid\agents\agent-a\system\trajectory.jsonl",
        assignment="# Assignment\n- Agent ID: agent-a\n- Role: main\n- Assigned by: user\n"
                   "- Created: 2026-11-30T00:00:01Z\n\n> append-only\n\n"
                   "## [2026-11-30T00:00:01Z] 需求\ntest prompt\n")
    return ctx


def test_native_doubao_replay_requires_original_assignment_and_terminal(tmp_path):
    path = tmp_path / "trajectory.jsonl"
    ctx = native_receipt(path)
    assert normalize_product(path, **ctx)["final_response"] == "done"
    for group, field, value in [
        ("ownership", "assignment", ctx["ownership"]["assignment"].replace("test prompt", "other")),
        ("diagnostics", "instruction_sha256", "bad"), ("diagnostics", "session_id", "old"),
        ("product_report", "native_status", "running"), ("ownership", "fresh", False),
        ("workflow", "selected_reasoning", "低"), ("workflow", "selected_workspace", "C:\\other"),
        ("workflow", "selected_permission", "始终询问"), ("workflow", "selected_model", "other"),
    ]:
        invalid = copy.deepcopy(ctx)
        (invalid["product_report"]["workflow"] if group == "workflow" else invalid[group])[field] = value
        with pytest.raises(E2EError):
            normalize_product(path, **invalid)
    lines = path.read_text().splitlines()
    path.write_text("\n".join([lines[0], lines[-1]]))
    ctx["ownership"]["raw_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(E2EError, match="NATIVE_TERMINAL_UNVERIFIED"):
        normalize_product(path, **ctx)


def test_current_qwen_without_legacy_hash_verifies_native_user(tmp_path):
    path = tmp_path / "sid.jsonl"
    ctx = fixture(path, "qwenwork", "prompt", {})
    ctx["diagnostics"].pop("instruction_sha256")
    ctx["diagnostics"]["task_timing"] = {"submitted_at": "2026-11-30T00:00:01Z"}
    ctx["product_report"]["schema_version"] = 1
    ctx["product_report"]["workflow"]["actual_model"] = ctx["requested_model"]
    assert normalize_product(path, **ctx)["final_response"] == "done"
    ctx["prompt"] = "wrong"
    with pytest.raises(E2EError):
        normalize_product(path, **ctx)
