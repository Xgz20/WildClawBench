"""Versioned per-sandbox compatibility for supported Doubao guest drivers.

The motherplate and external source checkout are untouched. Only the owned VM's
copy of the shared guest sources is adapted, before any candidate is dispatched.
"""
import ast
import hashlib
import time

from .backend import powershell
from .common import E2EError, atomic_json
from .controller_catalog import valid_effort

PROFILE = "wildclawbench.doubaowork-runtime/v1"
DRIVER_SHA = "b51d7a360b9bcd0b5e71f18a06e4b76ec61d3de6e228336be67ba19517987a30"
UI_SHA = "2a36ceb61053f7e65ed7f46c3a9a03d6b3b9a3e038f01f6c301a7bdc2619e54d"
DRIVER_20261203_SHA = "ee026dc05a6da7dbd6eb9b687f4f4c0af6e55b5045f08667f757dc108462a242"
UI_20261203_SHA = "fb006aee28d3e5f6d8cfec8b06e211b38017d76432ad1b52041deba5bcbf1ca1"
# The shared 20261205 image uses the same driver with window maximization in the UI source.
UI_20261205_SHA = "b87903f95c770b8cbb6eb4e0bc912c65cfaad06488428a185acb45d39b87d1ef"
UI_20261210_SHA = "d0911992d6e8f239c8ca2accd16ee1572456b37320a62ceab7c30214f24169f4"

# Read the current native submenu label again after selecting; a click or a
# visible option does not establish the selected strength.
READBACK = '''
def _wcb_reasoning(self, reasoning):
    target = DoubaoWorkReasoning.coerce(reasoning).value
    for attempt in range(3):
        self._press_escape(); self._press_escape()
        self._activate()
        items = self._open_menu(self._model_trigger(wait=8))
        header = next((item for item in items if _contains(item.window_text(), "推理强度")), None)
        if header is None:
            self._press_escape()
            raise DoubaoWorkControlNotFound("reasoning submenu unavailable")
        label = _norm(header.window_text())
        selected = label.removeprefix("推理强度").strip()
        if selected == target:
            self._press_escape(); self._press_escape()
            self._stage("reasoning readback verified: " + target)
            return target
        # This item is a submenu. Invoke/click can close the parent menu and
        # leave stale coordinates over a model row; expand/hover opens it.
        try:
            header.expand()
        except Exception:
            header.move_mouse_input()
        time.sleep(0.6)
        option = next((entry[3] for entry in self._entries() if _norm(entry[1]) == target), None)
        if option is None:
            self._press_escape()
            raise DoubaoWorkControlNotFound("reasoning option unavailable: " + target)
        self._click(option)
        time.sleep(0.5)
    raise DoubaoWorkControlNotFound("reasoning readback unverified: " + target)

DoubaoWorkUiAutomation.select_reasoning = _wcb_reasoning

_wcb_original_set_prompt = DoubaoWorkUiAutomation.set_prompt
def _wcb_set_prompt(self, prompt):
    import hashlib
    import uuid
    import win32clipboard
    from pywinauto.keyboard import send_keys
    original_write = self._clipboard_write
    previous = self._clipboard_read(win32clipboard)
    self._wcb_prompt_sha256 = None
    split = globals().get('split_paste_chunks')
    chunks = tuple(split(prompt)) if split else (prompt,)
    cursor = 0
    # Forward the controller's paste sequence, including ordered chunks of
    # long prompts. Delay its final clipboard restore until copy-back.
    def hold_until_readback(clipboard, value):
        nonlocal cursor
        if cursor == len(chunks):
            return
        if value != chunks[cursor]:
            raise DoubaoWorkAutomationError('DOUBAOWORK_PROMPT_PASTE_SEQUENCE_MISMATCH')
        original_write(clipboard, value)
        cursor += 1
    self._clipboard_write = hold_until_readback
    try:
        try:
            _wcb_original_set_prompt(self, prompt)
        except DoubaoWorkAutomationError as error:
            # The pinned controller only looks for the first 24 characters
            # in UIA labels. That check can time out after all paste calls.
            # Accept this case only if the full composer copy-back below agrees.
            if str(error) != 'DoubaoWork prompt paste was not verified' or cursor != len(chunks):
                raise
        if cursor != len(chunks):
            raise DoubaoWorkAutomationError('DOUBAOWORK_PROMPT_PASTE_SEQUENCE_INCOMPLETE')
        marker = 'wcb-copy-pending-' + uuid.uuid4().hex
        original_write(win32clipboard, marker)
        send_keys('^a', pause=0.05)
        send_keys('^c', pause=0.05)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            observed = self._clipboard_read(win32clipboard)
            if isinstance(observed, str) and observed != marker:
                if observed.replace('\\r\\n', '\\n').strip() == prompt.replace('\\r\\n', '\\n').strip():
                    self._wcb_prompt_sha256 = hashlib.sha256(prompt.encode('utf-8')).hexdigest()
                    self._wcb_prompt_observed_sha256 = hashlib.sha256(observed.encode('utf-8')).hexdigest()
                    send_keys('{RIGHT}', pause=0.02)
                    self._stage('set_prompt: full composer copy-back verified')
                    return
            time.sleep(0.2)
        raise DoubaoWorkAutomationError('DOUBAOWORK_PROMPT_READBACK_MISMATCH')
    finally:
        self._clipboard_write = original_write
        original_write(win32clipboard, previous)

DoubaoWorkUiAutomation.set_prompt = _wcb_set_prompt

def _wcb_read_navigation(self):
    import re
    values = {}
    if self.window is None:
        return None
    for control in self.window.descendants(control_type='Document'):
        try:
            if not control.is_visible(): continue
            uri = str(control.legacy_properties().get('Value', ''))
            match = re.fullmatch(r'chrome://doubaowork-chat/chat/([0-9]{10,25})', uri)
            if match:
                values[match[1]] = {'source': 'native-uia-document-url/v1', 'conversation_id': match[1],
                    'uri': uri, 'prompt_sha256': getattr(self, '_wcb_prompt_sha256', None), 'observed_at_epoch': time.time()}
        except Exception:
            continue
    return next(iter(values.values())) if len(values) == 1 else None

_wcb_original_send_task = DoubaoWorkUiAutomation.send_task
def _wcb_send_task(self):
    if not getattr(self, '_wcb_prompt_sha256', None):
        raise DoubaoWorkAutomationError('DOUBAOWORK_PROMPT_READBACK_REQUIRED')
    result = _wcb_original_send_task(self)
    self._wcb_submitted = True
    self._wcb_submission_navigation = None
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        navigation = self._wcb_read_navigation()
        if navigation and navigation['conversation_id'] not in getattr(self, '_wcb_native_baseline', set()):
            self._wcb_submission_navigation = navigation
            import json
            from pathlib import Path
            (Path('C:/ProgramData/WGUI/staging') / 'native-navigation.json').write_text(json.dumps(navigation), encoding='utf-8')
            break
        time.sleep(0.2)
    return result

DoubaoWorkUiAutomation._wcb_read_navigation = _wcb_read_navigation
DoubaoWorkUiAutomation.send_task = _wcb_send_task

def _wcb_terminal_footer(self):
    import re
    navigation = getattr(self, '_wcb_submission_navigation', None)
    if not navigation: return None
    for control in self.window.descendants(control_type='Document'):
        try:
            if str(control.legacy_properties().get('Value', '')) != navigation['uri']: continue
            text = control.iface_text.DocumentRange.GetText(-1)
            matches = list(re.finditer(r'共用时\\s*(?:(\\d+)\\s*小时\\s*)?(?:(\\d+)\\s*分(?:钟)?\\s*)?(\\d+)\\s*秒', text))
            if len(matches) != 1: return None
            hours, minutes, seconds = (int(v or 0) for v in matches[0].groups())
            return {'source': 'native-uia-completion-footer/v1', 'conversation_id': navigation['conversation_id'],
                    'agent_duration_seconds': hours * 3600 + minutes * 60 + seconds}
        except Exception: continue
    return None

class _WcbNativeCompleted(Exception):
    def __init__(self, answer): self.answer = answer
_wcb_original_wait = getattr(DoubaoWorkUiAutomation, 'wait_for_answer_stable', None)
def _wcb_wait(self, *, probe_native_answer=None, **kwargs):
    if _wcb_original_wait is None: raise DoubaoWorkAutomationError('native wait contract missing')
    original_entries = self._entries
    def entries_with_native_terminal():
        terminal = self._wcb_terminal_footer()
        if terminal and probe_native_answer:
            # The visible terminal footer and the owned, quiet native final
            # must agree. Background job timers must not keep a finished reply
            # in the old global UI-signature loop indefinitely.
            answer = probe_native_answer()
            if answer:
                self._wcb_terminal_witness = terminal
                raise _WcbNativeCompleted(answer)
        return original_entries()
    self._entries = entries_with_native_terminal
    try:
        return _wcb_original_wait(self, probe_native_answer=probe_native_answer, **kwargs)
    except _WcbNativeCompleted as completed:
        self._stage('completion: native footer and owned native final verified')
        return completed.answer
    finally:
        self._entries = original_entries

DoubaoWorkUiAutomation._wcb_terminal_footer = _wcb_terminal_footer
DoubaoWorkUiAutomation.wait_for_answer_stable = _wcb_wait
'''


def adapt_sources(driver: bytes, ui: bytes, effort: str | None):
    if effort is not None and not valid_effort(effort):
        raise E2EError("DOUBAOWORK_REASONING_UNSUPPORTED")
    fingerprints = hashlib.sha256(driver).hexdigest(), hashlib.sha256(ui).hexdigest()
    if fingerprints not in {(DRIVER_SHA, UI_SHA), (DRIVER_20261203_SHA, UI_20261203_SHA),
                            (DRIVER_20261203_SHA, UI_20261205_SHA), (DRIVER_20261203_SHA, UI_20261210_SHA)}:
        raise E2EError("DOUBAOWORK_RUNTIME_SOURCE_UNSUPPORTED")
    source = driver.decode("utf-8")
    needle = "                automation.select_model(self._model)"
    if source.count(needle) != 1:
        raise E2EError("DOUBAOWORK_RUNTIME_ANCHOR_INVALID")
    source = source.replace(needle, needle + '''
            if self._wcb_reasoning:
                stage = "set_reasoning"
                self._wcb_actual_reasoning = automation.select_reasoning(self._wcb_reasoning)
            self._wcb_actual_model = automation._model_trigger_text()
            if not self._wcb_actual_model.replace(" ", "").casefold().startswith(self._model.replace(" ", "").casefold()):
                raise DoubaoWorkAutomationError("model changed during reasoning selection")
''')
    # Artifact tasks must retain their requested file outputs. The old driver
    # unconditionally appended "do not generate documents" even to file tasks.
    hint = 'automation.set_prompt(instruction + _CHAT_DELIVERY_HINT)'
    # The pinned template has an initial send and a recovery send. Retain the
    # collector's accepted-input variants; change both actual send sites only.
    if source.count(hint) != 2:
        raise E2EError("DOUBAOWORK_PROMPT_TRANSPORT_UNSUPPORTED")
    source = source.replace(hint, 'automation.set_prompt(instruction)')
    source += '''
_wcb_original_configure = DoubaoWorkUiDriver.configure
_wcb_original_workflow = DoubaoWorkUiDriver._workflow_details
_wcb_original_native_sessions = DoubaoWorkUiDriver._native_sessions
async def _wcb_configure(self, config, credentials=None):
    await _wcb_original_configure(self, config, credentials)
    self._wcb_reasoning = REASONING
    self._wcb_actual_reasoning = None
    self._wcb_actual_model = None
    self._wcb_baseline_sessions = set()
    self._wcb_navigation = None
def _wcb_native_sessions(self):
    paths = _wcb_original_native_sessions(self)
    if paths is None:
        return None
    automation = self._automation
    if not automation or not getattr(automation, '_wcb_submitted', False):
        self._wcb_baseline_sessions = {p.name for p in paths}
        if automation: automation._wcb_native_baseline = set(self._wcb_baseline_sessions)
        return paths
    # Browser profiles synchronize other conversations during parallel runs.
    # Use the current document's native ID, never the newest modified log.
    navigation = self._wcb_navigation or getattr(automation, '_wcb_submission_navigation', None) or automation._wcb_read_navigation()
    if not navigation or navigation['conversation_id'] in self._wcb_baseline_sessions:
        return set()
    self._wcb_navigation = navigation
    return {p for p in paths if p.name == navigation['conversation_id']}
def _wcb_workflow(self):
    value = _wcb_original_workflow(self)
    value.update(reasoning=self._wcb_reasoning, actual_reasoning=self._wcb_actual_reasoning,
                 reasoning_verified=self._wcb_actual_reasoning is not None,
                 actual_model=self._wcb_actual_model,
                 prompt_verified_sha256=getattr(self._automation, "_wcb_prompt_sha256", None),
                 prompt_observed_sha256=getattr(self._automation, "_wcb_prompt_observed_sha256", None),
                 native_navigation=self._wcb_navigation,
                 native_terminal=getattr(self._automation, "_wcb_terminal_witness", None),
                 runtime_profile="wildclawbench.doubaowork-runtime/v1", prompt_transport="unchanged")
    return value
DoubaoWorkUiDriver.configure = _wcb_configure
DoubaoWorkUiDriver._workflow_details = _wcb_workflow
DoubaoWorkUiDriver._native_sessions = _wcb_native_sessions
'''.replace("REASONING", repr(None if effort in {None, "none"} else effort))
    ui_source = ui.decode("utf-8") + READBACK
    compile(source, "doubaowork/ui_driver.py", "exec")
    compile(ui_source, "doubaowork/ui_automation.py", "exec")
    return {"ui_driver.py": source.encode(), "ui_automation.py": ui_source.encode()}


def native_selection_v1(driver_source: bytes, ui_source: bytes) -> bool:
    """Detect the guest protocol without running or modifying guest code.

    The Linux CLI and the SMB guest may have different versions. Only trust
    the guest's explicit version declaration plus its native readback contract.
    The collected turn is verified independently by the replay adapter.
    """
    try:
        tree = ast.parse(driver_source)
        ui = ast.parse(ui_source)
    except (SyntaxError, ValueError):
        return False
    versions = [node.value for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "NATIVE_MODEL_SELECTION_VERSION"
                        for t in node.targets)]
    if (len(versions) != 1 or not isinstance(versions[0], ast.Constant)
            or type(versions[0].value) is not int or versions[0].value != 1):
        return False

    def methods(module, name):
        return {func.name: func for cls in module.body if isinstance(cls, ast.ClassDef) and cls.name == name
                for func in cls.body if isinstance(func, ast.FunctionDef)}

    driver = methods(tree, "DoubaoWorkUiDriver")
    automation = methods(ui, "DoubaoWorkUiAutomation")
    selectors = {"select_model", "select_reasoning", "set_permission", "set_prompt", "send_task"}
    if not selectors.issubset(automation) or not {"_workflow_details", "_do_automation"}.issubset(driver):
        return False
    keys = {key.value for node in ast.walk(driver["_workflow_details"]) if isinstance(node, ast.Dict)
            for key in node.keys if isinstance(key, ast.Constant)}
    calls = [node for node in ast.walk(driver["_do_automation"]) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
             and node.func.value.id == "automation"]
    prompts = [node for node in calls if node.func.attr == "set_prompt"]
    return ({"model_selection_version", "selected_workspace", "selected_permission",
             "selected_model", "selected_reasoning"}.issubset(keys)
            and selectors.issubset({node.func.attr for node in calls})
            and len(prompts) == 1 and len(prompts[0].args) == 1
            and isinstance(prompts[0].args[0], ast.Name) and prompts[0].args[0].id == "instruction")


def prepare(driver, sid):
    receipt_path = driver.staging / "metadata/doubaowork-runtime.json"
    if receipt_path.exists():
        # A partially dispatched attempt is never reconfigured by resume.
        return
    # The Windows guest imports the SMB source, not the Linux controller's
    # independent /wgui copy. Updating only /wgui leaves the old guest active.
    remote = "/shared/wgui/guest/products/doubaowork/"
    sources = {name: driver.client.download(sid, remote + name) for name in ("ui_driver.py", "ui_automation.py")}
    if native_selection_v1(sources["ui_driver.py"], sources["ui_automation.py"]):
        atomic_json(receipt_path, {
            "schema": "wildclawbench.doubaowork-native-selection/v1",
            "session_id": sid, "reasoning_effort": driver.unit.get("reasoning_effort"),
            "prompt_transport": "unchanged",
            "files": {name: {"original_sha256": hashlib.sha256(data).hexdigest()}
                      for name, data in sources.items()},
        })
        return
    # The legacy patch requires exact known bytes and both historical call sites.
    changed = adapt_sources(sources["ui_driver.py"], sources["ui_automation.py"], driver.unit.get("reasoning_effort"))
    evidence = driver.staging / "metadata/doubaowork-runtime"
    evidence.mkdir(parents=True, exist_ok=True)
    for name, data in changed.items():
        (evidence / (name + ".original")).write_bytes(sources[name])
        (evidence / name).write_bytes(data)
        driver.client.upload(sid, remote + name, data)
        if driver.client.download(sid, remote + name) != data:
            raise E2EError("DOUBAOWORK_RUNTIME_TRANSFER_MISMATCH")
    # GuestHost eagerly imports the product classes. Restart its exact scheduled
    # task before dispatch so it reads this VM's source; never stop the WAA API.
    script = r'''$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';
$task=Get-ScheduledTask -TaskName 'WGUI_Guest_OnLogon';Stop-ScheduledTask -InputObject $task;
$hosts=@(Get-CimInstance Win32_Process|Where-Object {$_.Name -ieq 'python.exe' -and $_.CommandLine -match '-m guest\.dev_cli\.main serve$'});
foreach($hostProcess in $hosts){$current=Get-CimInstance Win32_Process -Filter ('ProcessId='+$hostProcess.ProcessId);if($current -and $current.CreationDate -eq $hostProcess.CreationDate -and $current.CommandLine -eq $hostProcess.CommandLine){Stop-Process -Id $hostProcess.ProcessId -Force}};
Start-ScheduledTask -InputObject $task;@{status='restarted';task='WGUI_Guest_OnLogon'}|ConvertTo-Json -Compress'''
    result = driver.client.windows_execute(sid, powershell(script), timeout=60)
    if result.get("returncode") != 0:
        raise E2EError("DOUBAOWORK_RUNTIME_RESTART_FAILED")
    time.sleep(2)
    driver._health(sid)
    atomic_json(receipt_path, {"schema": PROFILE, "session_id": sid,
        "reasoning_effort": driver.unit.get("reasoning_effort"), "prompt_transport": "unchanged",
        "files": {name: {"original_sha256": hashlib.sha256(sources[name]).hexdigest(),
                          "runtime_sha256": hashlib.sha256(data).hexdigest()} for name, data in changed.items()}})
