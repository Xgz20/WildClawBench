"""Versioned per-sandbox compatibility for the 20261125 Doubao guest driver.

The motherplate and external source checkout are untouched. Only the owned VM's
copy of the shared guest sources is adapted, before any candidate is dispatched.
"""
import hashlib
import time

from .backend import powershell
from .common import E2EError, atomic_json

PROFILE = "wildclawbench.doubaowork-runtime/v1"
DRIVER_SHA = "b51d7a360b9bcd0b5e71f18a06e4b76ec61d3de6e228336be67ba19517987a30"
UI_SHA = "2a36ceb61053f7e65ed7f46c3a9a03d6b3b9a3e038f01f6c301a7bdc2619e54d"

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
'''


def adapt_sources(driver: bytes, ui: bytes, effort: str | None):
    if effort not in {None, "none", "low", "medium", "high"}:
        raise E2EError("DOUBAOWORK_REASONING_UNSUPPORTED")
    if hashlib.sha256(driver).hexdigest() != DRIVER_SHA or hashlib.sha256(ui).hexdigest() != UI_SHA:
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
async def _wcb_configure(self, config, credentials=None):
    await _wcb_original_configure(self, config, credentials)
    self._wcb_reasoning = REASONING
    self._wcb_actual_reasoning = None
    self._wcb_actual_model = None
def _wcb_workflow(self):
    value = _wcb_original_workflow(self)
    value.update(reasoning=self._wcb_reasoning, actual_reasoning=self._wcb_actual_reasoning,
                 reasoning_verified=self._wcb_actual_reasoning is not None,
                 actual_model=self._wcb_actual_model,
                 runtime_profile="wildclawbench.doubaowork-runtime/v1", prompt_transport="unchanged")
    return value
DoubaoWorkUiDriver.configure = _wcb_configure
DoubaoWorkUiDriver._workflow_details = _wcb_workflow
'''.replace("REASONING", repr(None if effort in {None, "none"} else effort))
    ui_source = ui.decode("utf-8") + READBACK
    compile(source, "doubaowork/ui_driver.py", "exec")
    compile(ui_source, "doubaowork/ui_automation.py", "exec")
    return {"ui_driver.py": source.encode(), "ui_automation.py": ui_source.encode()}


def prepare(driver, sid):
    receipt_path = driver.staging / "metadata/doubaowork-runtime.json"
    if receipt_path.exists():
        # A partially dispatched attempt is never reconfigured by resume.
        return
    # The Windows guest imports the SMB source, not the Linux controller's
    # independent /wgui copy. Updating only /wgui leaves the old guest active.
    remote = "/shared/wgui/guest/products/doubaowork/"
    sources = {name: driver.client.download(sid, remote + name) for name in ("ui_driver.py", "ui_automation.py")}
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
