"""AStudio controller-v2 execution in one owned AgentCube sandbox."""
from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
from dataclasses import replace
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shlex
import sqlite3
from threading import Event
import time
import uuid
import zipfile

from .agentcube import AgentCubeClient, AgentCubeConfig, PlatformError, validate_chatgpt_gateway
from .artifacts import _members, _protect, copy_stream_readonly, inventory, quarantine_local_metadata, remove_temporary_tree
from .io_limits import bulk_io, io_task, scheduler
from .common import E2EError, atomic_json, digest, file_sha256, identifier, inside, read_json, redact, utc_now
from .scenarios import is_wf50, workflow_warmup
from .batch_sql import StateDatabaseError
from .session_receipts import read_created_session, write_created_session
from .trace import astudio_title_rollout, normalize_rollout, windows_equal
from .prompt_transport import PromptVerificationError
from .windows_runtime import scoring_runtime_options
from . import acode_witness, custom_models, execution_templates, preprocessing, windows_preprocess
from .controller_catalog import valid_effort
from src.wildclawbench_workspace import WINDOWS_ROOT


WGUI = "/opt/wgui-venv/bin/python -m controller.cli.main"
GUEST_WORKSPACE = WINDOWS_ROOT
NATIVE_ROOT = r"C:\Users\Docker\AppData\Local\Programs\AStudio Data\acode-home-overlay\sessions"


class ControllerRunError(E2EError):
    """A job result is not a task result. Keep both failure signals."""

    def __init__(self, result, report_state):
        details = {"exit_code": result["exit_code"], "report_state": report_state}
        reason = "CONTROLLER_PROCESS_FAILED" if result["exit_code"] else "RUN_REPORT_UNAVAILABLE"
        if result["exit_code"] == 11:
            for line in reversed(str(result.get("stderr") or "").splitlines()):
                if line == "guest connection failed":
                    # Older controllers collapsed every GuestTransportError.
                    details.update(stage="unknown", kind="unknown", submission="unknown")
                    reason = "CONTROLLER_GUEST_TRANSPORT_FAILED"
                    break
                match = re.fullmatch(
                    r"guest connection failed stage=(initialize|run|export|unknown) "
                    r"kind=(transport_init|timeout|connect|transport|unknown) "
                    r"cause=(ConnectTimeout|ReadTimeout|WriteTimeout|PoolTimeout|TimeoutException|"
                    r"ConnectError|ReadError|WriteError|RemoteProtocolError|ImportError|unknown) "
                    r"submission=(not_sent|unknown|run_returned)", line)
                if match:
                    reason = "CONTROLLER_GUEST_TRANSPORT_FAILED"
                    details.update(zip(("stage", "kind", "cause", "submission"), match.groups()))
                    break
        self.details = details
        super().__init__(reason + ": " + " ".join(f"{key}={value}" for key, value in details.items()))


class SessionStateWriteError(PlatformError):
    def __init__(self, created):
        super().__init__("SESSION_CREATION_STATE_WRITE_FAILED", uncertain=True)
        self.created = created


def _check_native_binding(staging, stage, changed, bound, failures):
    if len(bound) == 1:
        return
    if not changed:
        reasons = ["NO_CHANGED_NATIVE_ROLLOUTS"]
    elif bound:
        reasons = ["MULTIPLE_MATCHING_NATIVE_ROLLOUTS"]
    else:
        reasons = sorted({item["error"] for item in failures})
    atomic_json(staging / "metadata" / ("native-binding-" + stage + ".json"), {
        "stage": stage, "changed_count": len(changed), "matched_count": len(bound),
        "failures": failures, "reasons": reasons,
    })
    # Keep the existing outer code, but preserve the parser cause in public
    # errors instead of making one rejected rollout look like multiple matches.
    raise E2EError("TASK_NATIVE_BINDING_AMBIGUOUS: " + ", ".join(reasons))


def _verify_astudio_turn(diagnostics: Path, session: dict) -> None:
    """Check the guest's observed turn against the independently replayed raw log."""
    if not diagnostics.is_file():
        return
    data = read_json(diagnostics)
    if data.get("code") == 0 and isinstance(data.get("data"), dict):
        data = data["data"]
    native = data.get("native_trajectory")
    if not isinstance(native, dict) or native.get("binding") != "native-turn-v1":
        return  # Older controllers did not report a native turn binding.
    if any(not native.get(key) or native[key] != session.get(key) for key in ("session_id", "turn_id")):
        raise E2EError("TASK_NATIVE_BINDING_AMBIGUOUS: CONTROLLER_TURN_MISMATCH")


def astudio_model_from_catalog(catalog, model):
    rows = catalog.get("models", []) if isinstance(catalog, dict) else []
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise E2EError("DESKTOP_SCORING_MODEL_CATALOG_MISMATCH")
    matching = [row.get("slug") for row in rows if str(row.get("name", "")).casefold() == model.casefold()]
    if len(matching) != 1 or not isinstance(matching[0], str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", matching[0]):
        raise E2EError("DESKTOP_SCORING_MODEL_CATALOG_MISMATCH")
    slug = matching[0]
    if sum(str(row.get("slug", "")).casefold() == slug.casefold() for row in rows) != 1:
        raise E2EError("DESKTOP_SCORING_MODEL_CATALOG_MISMATCH")
    return {"name": model, "slug": slug, "fetched_at": catalog.get("fetched_at"), "client_version": catalog.get("client_version")}


def read_astudio_native_model(client, sid, model):
    script = r"""
$ErrorActionPreference='Stop'
$data=(Get-ItemProperty 'HKCU:\Software\AStudioStorage' -ErrorAction SilentlyContinue).ProductionDataRoot
if(!$data){$data=Join-Path $env:LOCALAPPDATA 'Programs\AStudio Data'}
$catalog=Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $data 'userdata\provider-model-catalog-v1.json')|ConvertFrom-Json
$exe=Join-Path $env:LOCALAPPDATA 'Programs\AStudio\AStudio.exe'
$safe=@{models=@($catalog.models|Select-Object name,slug);fetched_at=$catalog.fetchedAt;client_version=(Get-Item -LiteralPath $exe).VersionInfo.ProductVersion}|ConvertTo-Json -Depth 4 -Compress
[Console]::Out.Write([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($safe)))
"""
    result = client.windows_execute(sid, powershell(script), timeout=30)
    try:
        catalog = json.loads(base64.b64decode(result["output"].strip(), validate=True))
    except (KeyError, ValueError) as error:
        raise E2EError("DESKTOP_SCORING_MODEL_CATALOG_UNAVAILABLE") from error
    return astudio_model_from_catalog(catalog, model)


class ObservationPaused(E2EError):
    pass


def _powershell_arguments(script: str) -> list[str]:
    compressed = base64.b64encode(gzip.compress(script.encode("utf-8"), mtime=0)).decode()
    bootstrap = ("$m=[IO.MemoryStream]::new([Convert]::FromBase64String('" + compressed + "'));"
                 "$g=[IO.Compression.GZipStream]::new($m,[IO.Compression.CompressionMode]::Decompress);"
                 "$r=[IO.StreamReader]::new($g);&([ScriptBlock]::Create($r.ReadToEnd()))")
    encoded = base64.b64encode(bootstrap.encode("utf-16-le")).decode()
    return ["-NoProfile", "-NonInteractive", "-EncodedCommand", encoded]


def powershell(script: str) -> str:
    return " ".join(["powershell", *_powershell_arguments(script)])


def _decode_output(result: dict):
    return json.loads(base64.b64decode(result["output"].strip(), validate=True).decode("utf-8-sig"))


def process_cleanup_script(proof_path: str, workspace: str, *, product="astudio") -> str:
    # A sandbox contains one evaluated GUI product. Every kill is tied to the
    # observed executable path, PID and CreationDate, with a workspace backstop.
    script = r"""
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';
$proofPath=__PROOF__;$workspace=__WORKSPACE__;
function Snap($p){@{pid=[int]$p.ProcessId;parent_pid=[int]$p.ParentProcessId;name=$p.Name;path=$p.ExecutablePath;created=$p.CreationDate.ToUniversalTime().ToString('o');command=$p.CommandLine}}
function Save($value){$text=ConvertTo-Json -InputObject $value -Depth 15 -Compress;[IO.File]::WriteAllText($proofPath,$text,[Text.UTF8Encoding]::new($false))}
if(Test-Path -LiteralPath $proofPath){
 $proof=Get-Content -LiteralPath $proofPath -Raw|ConvertFrom-Json;
 if($proof.schema -ne 'wildclawbench.agentcube-process-cleanup/v1' -or $proof.workspace -ne $workspace){throw 'CLEANUP_PROOF_IDENTITY_MISMATCH'};
 if($proof.phase -eq 'completed' -and $proof.success -and $proof.quiet_observed_milliseconds -ge 5000){
  [Console]::Out.Write([Convert]::ToBase64String([IO.File]::ReadAllBytes($proofPath)));return
 };
 if($proof.phase -notin @('started','completed')){throw 'CLEANUP_PROOF_PHASE_INVALID'};
 $additional=@($proof.additional_targets|Where-Object {$_});
 foreach($late in @($proof.after|Where-Object {$_.command -and $_.command.IndexOf($workspace,[StringComparison]::OrdinalIgnoreCase) -ge 0})){
  if(@($proof.before+$additional|Where-Object {$_.pid -eq $late.pid}).Count -eq 0){$additional+=@($late)}
 };
 $proof|Add-Member -NotePropertyName additional_targets -NotePropertyValue $additional -Force;
 $targets=@($proof.before)+$additional;$ids=[Collections.Generic.HashSet[int]]::new();foreach($p in $targets){[void]$ids.Add([int]$p.pid)};Save $proof;
}else{
$all=@(Get-CimInstance Win32_Process);
$apps=@($all|Where-Object {$_.Name -ieq 'AStudio.exe'});
$appIds=@($apps|ForEach-Object {[int]$_.ProcessId});
$roots=@($apps|Where-Object {$appIds -notcontains [int]$_.ParentProcessId});
if($roots.Count -gt 1){throw 'HARNESS_PROCESS_ROOT_AMBIGUOUS'};
$rootPid=$null;$disposition='already_exited';
$ids=[Collections.Generic.HashSet[int]]::new();
if($roots.Count -eq 1){
 if(-not $roots[0].ExecutablePath -or -not $roots[0].CreationDate){throw 'HARNESS_PROCESS_IDENTITY_UNAVAILABLE'};
 $rootPid=[int]$roots[0].ProcessId;[void]$ids.Add($rootPid);$disposition='stopped_owned_tree';
};
foreach($p in @($all|Where-Object {$_.CommandLine -and $_.CommandLine.IndexOf($workspace,[StringComparison]::OrdinalIgnoreCase) -ge 0})){
 if(-not $p.ExecutablePath -or -not $p.CreationDate){throw 'WORKSPACE_PROCESS_IDENTITY_UNAVAILABLE'};[void]$ids.Add([int]$p.ProcessId)
};
do{$added=$false;foreach($p in $all){if($ids.Contains([int]$p.ParentProcessId) -and $ids.Add([int]$p.ProcessId)){$added=$true}}}while($added);
$targets=@($all|Where-Object {$ids.Contains([int]$_.ProcessId)}|ForEach-Object {Snap $_});
$proof=[pscustomobject]@{schema='wildclawbench.agentcube-process-cleanup/v1';phase='started';supported=$true;success=$false;platform='win32';workspace=$workspace;root_pid=$rootPid;disposition=$disposition;before=$targets};
Save $proof;
};
foreach($p in ($targets|Sort-Object @{Expression={if($_.pid -eq $proof.root_pid){0}else{1}}})){
 $live=Get-CimInstance Win32_Process -Filter ('ProcessId='+$p.pid);
 for($retry=0;$live -and -not $live.ExecutablePath -and $retry -lt 20;$retry++){Start-Sleep -Milliseconds 100;$live=Get-CimInstance Win32_Process -Filter ('ProcessId='+$p.pid)};
 if($live){
   $current=Snap $live;
   if($current.created -ne $p.created -or $current.path -ne $p.path){throw 'PROCESS_IDENTITY_CHANGED'}
   try {Stop-Process -Id $p.pid -Force -ErrorAction Stop}
   catch {
     # A child may exit on its own between identity inspection and Stop-Process.
     if($_.FullyQualifiedErrorId -ne 'NoProcessFoundForGivenId,Microsoft.PowerShell.Commands.StopProcessCommand'){throw}
     $remaining=Get-CimInstance Win32_Process -Filter ('ProcessId='+$p.pid) -ErrorAction Stop;
     if($remaining){throw}
   }
 }
};
$ownedExitGraceMs=__OWNED_EXIT_GRACE_MS__;
$settle=[Diagnostics.Stopwatch]::StartNew();
$quiet=[Diagnostics.Stopwatch]::StartNew();$late=$false;$after=@();
while($quiet.ElapsedMilliseconds -lt 5000){
 Start-Sleep -Milliseconds 250;
 $after=@(Get-CimInstance Win32_Process|Where-Object {
   $same=$false;foreach($old in $targets){if([int]$_.ProcessId -eq $old.pid -and $_.CreationDate.ToUniversalTime().ToString('o') -eq $old.created){$same=$true}};
   $same -or $ids.Contains([int]$_.ParentProcessId) -or
   ($_.Name -ieq 'AStudio.exe') -or
   ($_.ExecutablePath -and ($_.ExecutablePath -like '*\Programs\AStudio\*' -or $_.ExecutablePath -like '*\Programs\AStudio Data\*')) -or
   ($_.CommandLine -and $_.CommandLine.IndexOf($workspace,[StringComparison]::OrdinalIgnoreCase) -ge 0)
 }|ForEach-Object {Snap $_});
 if($after.Count -ne 0){
   if($settle.ElapsedMilliseconds -lt $ownedExitGraceMs){
     # Stop-Process can return before CIM drops a terminated process.
     # Wait for the same PID and creation time, including pathless CIM entries.
     $unexpected=@($after|Where-Object {
       $sample=$_;
       -not ($targets|Where-Object {$_.pid -eq $sample.pid -and $_.created -eq $sample.created}|Select-Object -First 1)
     });
     if($unexpected.Count -eq 0){$quiet.Reset();continue}
   };
   $late=$true;break
 };
 if(-not $quiet.IsRunning){$quiet.Start()}
};
$proof.phase='completed';foreach($entry in @{after=$after;late_process_detected=$late;quiet_observed_milliseconds=$quiet.ElapsedMilliseconds}.GetEnumerator()){$proof|Add-Member -NotePropertyName $entry.Key -NotePropertyValue $entry.Value -Force};$proof.success=(-not $late -and $after.Count -eq 0 -and $quiet.ElapsedMilliseconds -ge 5000);Save $proof;
[Console]::Out.Write([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes((ConvertTo-Json -InputObject $proof -Depth 15 -Compress))));
""".replace("__PROOF__", "'" + proof_path.replace("'", "''") + "'").replace(
        "__WORKSPACE__", "'" + workspace.replace("'", "''") + "'")
    if product == "workbuddy":
        launcher = "$_.Name -ieq 'WorkBuddy.exe'"
        modern = r"$_.Name -ieq 'WorkBuddy-app.exe' -and $_.ExecutablePath -like '*\Programs\WorkBuddy\versions\*'"
        script = (script.replace("$_.Name -ieq 'AStudio.exe'", f"({launcher} -or ({modern}))")
                  .replace('Programs\\AStudio\\', 'Programs\\WorkBuddy\\')
                  .replace('Programs\\AStudio Data\\', 'Programs\\WorkBuddy Data\\'))
    elif product in {"qwenwork", "doubaowork"}:
        executable, directory = (("QwenWorkCN.exe", r"*\Programs\QwenWorkCN\*") if product == "qwenwork"
                                 else ("DoubaoWork.exe", r"*\DoubaoWork\*"))
        script = script.replace("AStudio.exe", executable)
        script = script.replace(r"*\Programs\AStudio\*", directory).replace(r"*\Programs\AStudio Data\*", directory)
    elif product == "chatgpt-desktop":
        package = r"*\WindowsApps\OpenAI.Codex_*\*"
        script = script.replace("AStudio.exe", "ChatGPT.exe")
        script = script.replace(
            "$apps=@($all|Where-Object {$_.Name -ieq 'ChatGPT.exe'});",
            f"$apps=@($all|Where-Object {{$_.ExecutablePath -like '{package}'}});",
        )
        script = script.replace(
            "$roots=@($apps|Where-Object {$appIds -notcontains [int]$_.ParentProcessId});",
            "$roots=@($apps|Where-Object {$_.Name -ieq 'ChatGPT.exe' -and $appIds -notcontains [int]$_.ParentProcessId});",
        )
        script = script.replace(
            'foreach($p in @($all|Where-Object {$_.CommandLine -and',
            "foreach($app in $apps){if(-not $app.CreationDate){throw 'HARNESS_PROCESS_IDENTITY_UNAVAILABLE'};[void]$ids.Add([int]$app.ProcessId)};\n"
            'foreach($p in @($all|Where-Object {$_.CommandLine -and',
        )
        script = script.replace("($_.Name -ieq 'ChatGPT.exe') -or", "")
        script = script.replace(r"*\Programs\AStudio\*", package)
        script = script.replace(r" -or $_.ExecutablePath -like '*\Programs\AStudio Data\*'", "")
    elif product != "astudio": raise E2EError("UNSUPPORTED_PROCESS_CLEANUP_PRODUCT")
    # WorkBuddy child processes can outlive Stop-Process in CIM. Only the
    # original PID + creation time may settle, then require a full quiet period.
    settle_owned = product in {"astudio", "chatgpt-desktop", "qwenwork", "doubaowork", "workbuddy"}
    return script.replace("__OWNED_EXIT_GRACE_MS__", "15000" if settle_owned else "0")



@io_task("verify-collection")
def validate_collect(root: Path, *, allow_symlinks=False) -> dict:
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 2 or not isinstance(manifest.get("files"), list):
        raise E2EError("COLLECT_MANIFEST_INVALID")
    expected = set()
    for row in manifest["files"]:
        path = inside(root, row["path"])
        if row["path"] in expected or path.is_symlink() or not path.is_file():
            raise E2EError("COLLECT_MEMBER_INVALID")
        expected.add(row["path"])
        if path.stat().st_size != row["size"] or file_sha256(path) != row["sha256"]:
            raise E2EError("COLLECT_MEMBER_DRIFT")
    actual = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file() and (not allow_symlinks or not path.is_symlink())}
    if actual != expected | {"manifest.json"}:
        raise E2EError("COLLECT_MEMBER_SET_MISMATCH")
    return manifest


def validate_execution_runtime(row, runtime):
    frozen = row.get("runtime")
    if frozen and {key: value for key, value in frozen.items() if key != "astudio_runtime"} != runtime:
        raise E2EError("EXECUTION_RUNTIME_CONFIGURATION_DRIFT")


class AStudioSandboxDriver:
    harness_display_name = "AStudio"
    product = "astudio"
    uses_scoring_runtime = False
    accept_background_title_rollouts = True
    native_root = NATIVE_ROOT
    native_pattern = "rollout-*.jsonl"
    def __init__(self, *, batch_root: Path, store, item: dict, task: dict, unit: dict,
                 config: AgentCubeConfig, stop_event, client_factory=AgentCubeClient):
        self.batch = batch_root
        unit = execution_templates.effective_unit(unit, item)
        self.store, self.key, self.task, self.unit = store, item["key"], task, unit
        self.native_builtin_model = item.get("native_builtin_model")
        self.config = replace(
            config,
            template=unit["template"],
            namespace=unit.get("template_binding", {}).get("namespace", config.namespace),
            astudio_runtime=scoring_runtime_options(config.astudio_runtime) if self.uses_scoring_runtime else None,
        )
        self.client_factory = client_factory
        self.client = client_factory(self.config)
        self.stop = stop_event
        self.root = inside(batch_root, item["execution_root"])
        self.staging = self.root / "staging"
        self.staging.mkdir(parents=True, exist_ok=True)
        self.preprocess_recipe = None
        self.prompt_directives = {"plugin_mentions": []}
        self.prompt_plugin_validation = False

    def checkpoint(self):
        if self.stop.is_set():
            raise ObservationPaused("EXECUTION_OBSERVER_STOPPED")

    def preflight(self):
        if not self.unit.get("custom_model") and (
                self.unit["model"].casefold().startswith(("custom/", "third-party/")) or "://" in self.unit["model"]):
            raise E2EError("CUSTOM_TESTED_MODELS_NOT_SUPPORTED")
        self.failure_retention_seconds = read_json(self.batch / "batch.json")["plan"].get("failure_retention_seconds", 0) if getattr(self, "batch", None) and (self.batch / "batch.json").is_file() else 0
        if self.config.required_expire_ttl(self.unit["timeout_override"], failure_retention_seconds=self.failure_retention_seconds) > self.config.expire_ttl:
            raise E2EError("PLATFORM_TTL_TOO_SHORT_FOR_TIMEOUT: increase expire_ttl in AgentCube configuration")
        if (self.batch / "batch.json").is_file():
            self.preprocess_recipe = preprocessing.frozen_recipe(self.batch, self.unit["unit_id"], self.task["task_id"])
            self.prompt_directives = preprocessing.frozen_prompt_directives(self.batch, self.unit["unit_id"], self.task["task_id"])
            self.prompt_plugin_validation = preprocessing.requires_plugin_witness(self.batch, self.unit["unit_id"])
        bound = {**self.unit, "preprocessing": {"default": self.preprocess_recipe, "overrides": {},
                                                 **({"prompt_plugin_validation": preprocessing.PLUGIN_VALIDATION} if self.prompt_plugin_validation else {}),
                                                 "prompt_directives": {"default": self.prompt_directives["plugin_mentions"], "overrides": {}}}}
        if self.preprocess_recipe is not None and self.config.required_expire_ttl(
                self.unit["timeout_override"], preprocessing.budget(bound), self.failure_retention_seconds) > self.config.expire_ttl:
            raise E2EError("PLATFORM_TTL_TOO_SHORT_FOR_TIMEOUT: increase expire_ttl in AgentCube configuration")
        for name, value in self.task.get("requirements", {}).items():
            if name == "warmup" and workflow_warmup(self.task, value):
                continue
            if str(value).strip().casefold() not in {"", "none", "null", "n/a", "无", "{}", "[]"}:
                raise E2EError("TASK_RUNTIME_REQUIREMENT_NEEDS_ADAPTER: " + name)
        definition = inside(self.batch, self.task["input_root"])
        observed = inventory(definition, allow_symlinks=True)
        expected = self.task["definition_inventory"]
        observed = [row for row in observed if row["path"] != "task-definition.json"]
        if observed != expected:
            raise E2EError("FROZEN_TASK_INPUT_DRIFT")

    def _phase(self, phase: str, **fields):
        return self.store.update(self.key, phase, **fields)

    def _job(self, name: str, command: str, *, timeout=None) -> dict:
        self.checkpoint()
        row = self.store.get(self.key)
        jobs = row.get("jobs", {})
        job = jobs.get(name)
        if job:
            if job["command_sha256"] != digest(command):
                raise E2EError("REMOTE_JOB_COMMAND_DRIFT")
            if job.get("result") is not None:
                return job["result"]
            if job.get("submission") == "intent":
                try:
                    self.client.download(row["session_id"], job["remote_directory"] + "/pid")
                except FileNotFoundError as error:
                    raise PlatformError("REMOTE_JOB_SUBMISSION_UNCONFIRMED", uncertain=True) from error
        else:
            job_id = name + "-" + uuid.uuid4().hex
            job = {"job_id": job_id, "remote_directory": "/tmp/wcb-e2e-jobs/" + job_id,
                   "command_sha256": digest(command), "submission": "intent", "created_at": utc_now()}
            jobs[name] = job
            self._phase(row["phase"], jobs=jobs)
            if name == "task-run":
                armed = self._phase("RUNNING", dispatch_armed_at=utc_now())
                if acode_witness.arm(self, armed, powershell, timeout):
                    job["acode_observer_started"] = True
                self.checkpoint()
            self.client.submit_job(row["session_id"], job_id, command)
            job["submission"] = "confirmed"
            self._phase("RUNNING" if name == "task-run" else row["phase"], jobs=jobs)
        began = job.get("created_at") or (self.store.get(self.key).get("dispatch_armed_at") if name == "task-run" else None)
        remaining = timeout
        if timeout is not None and began:
            elapsed = (datetime.now(timezone.utc) - datetime.fromisoformat(began)).total_seconds()
            remaining = max(0, timeout - max(0, elapsed))
        heartbeat = self.checkpoint
        if (name == "task-run" and getattr(self, "failure_retention_seconds", 0)
                and self.unit["harness"] == "astronstudio" and not self.uses_scoring_runtime
                and not self.unit.get("custom_model") and not preprocessing.has_login_step(self.preprocess_recipe)
                and not row.get("dispatch_armed_at")):
            # WGUI may close the UI before it reports a startup failure. Leave
            # one early frame inside the VM, retrieved only for retained failures.
            capture_after = time.monotonic() + 12

            def heartbeat():
                nonlocal capture_after
                self.checkpoint()
                if capture_after and time.monotonic() >= capture_after:
                    capture_after = None
                    try:
                        self._startup_frame = self._capture_frame(row, "startup", timeout=10)
                    except (PlatformError, ValueError, KeyError, OSError):
                        pass

        if name == "task-run" and any(
                step["kind"] == "acode" and step["status"] == "passed"
                for step in row.get("preprocess_receipt", {}).get("steps", [])):
            # Process observation must not wait for the remote job polling
            # backoff, or block reading the terminal job receipt.
            done = Event()
            with ThreadPoolExecutor(max_workers=1) as pool:
                observer = pool.submit(self._observe_acode, row["session_id"], done)
                try:
                    result = self.client.await_job(row["session_id"], job, control_timeout=remaining, heartbeat=heartbeat)
                finally:
                    done.set()
                try:
                    observer.result()
                except StateDatabaseError:
                    # The required collection check reads the attempt-bound witness
                    # again. A probe write failure must not discard a terminal job.
                    pass
        else:
            result = self.client.await_job(row["session_id"], job, control_timeout=remaining, heartbeat=heartbeat)
        if name == custom_models.PREPARE_JOB:
            result = custom_models.public_job_result(result)
        job["result"] = result
        self._phase(self.store.get(self.key)["phase"], jobs=jobs)
        if result["exit_code"] != 0:
            atomic_json(self.staging / "metadata" / (name + "-failure.json"), result)
        return result

    def _observe_acode(self, sid, done):
        client = self.client_factory(self.config)
        try:
            began = time.monotonic()
            next_live_probe = began + 20
            while not done.is_set():
                self.checkpoint()
                now = time.monotonic()
                receipt_only = now < next_live_probe
                if windows_preprocess.bind_running_acode(self, sid, powershell, required=False, client=client,
                                                         receipt_only=receipt_only):
                    return
                if not receipt_only:
                    next_live_probe = time.monotonic() + 30
                done.wait(2 if time.monotonic() - began < 120 else 15)
        finally:
            client.close()
            acode_witness.flush_diagnostics(self)

    def _checked_job(self, name, command, timeout=300):
        result = self._job(name, command, timeout=timeout)
        if result["exit_code"] != 0:
            error = E2EError(f"CONTROLLER_{name.upper().replace('-', '_')}_FAILED: {result['stderr'][-1500:]}")
            error.exit_code = result["exit_code"]
            raise error
        return result

    def _health(self, sid):
        deadline = time.monotonic() + 1800
        last = None
        while time.monotonic() < deadline:
            self.checkpoint()
            try:
                output = self.client.checked(sid, WGUI + " vm health --timeout 10", timeout=25)
                health = json.loads(output)
                if health.get("status") == "healthy" and health.get("protocol_version") == "wgui.v2":
                    atomic_json(self.staging / "metadata/health.json", health)
                    return health
                last = health
            except (PlatformError, ValueError) as error:
                last = str(error)
            self.stop.wait(5)
        raise E2EError("VM_HEALTH_INCOMPLETE: " + str(last))

    def _inventory_native(self, sid):
        file_hash = "(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLower()"
        if self.product == "chatgpt-desktop":
            # Codex Desktop can keep its rollout open for writing after task_complete.
            file_hash = r"""
$stream = [IO.File]::Open($_.FullName, [IO.FileMode]::Open, [IO.FileAccess]::Read,
    ([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
try {
    $size = $_.Length
    if ($stream.Length -ne $size) { throw 'NATIVE_LENGTH_CHANGED_BEFORE_HASH' }
    $hash = (Get-FileHash -InputStream $stream -Algorithm SHA256).Hash
    if ($stream.Position -ne $size -or $stream.Length -ne $size) { throw 'NATIVE_LENGTH_CHANGED_DURING_HASH' }
    $hash.ToLowerInvariant()
} finally { $stream.Dispose() }
"""
        script = ("$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';$rows=@();"
                  "if(Test-Path -LiteralPath '" + self.native_root + "'){$rows=@(Get-ChildItem -LiteralPath '"
                  + self.native_root + "' -Recurse -Filter '" + self.native_pattern + "' -File|Select-Object FullName,Length,"
                  "@{Name='Sha256';Expression={" + file_hash + "}})};"
                  "$out=ConvertTo-Json -InputObject $rows -Compress;"
                  "[Console]::Out.Write([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($out)))")
        rows = _decode_output(self.client.windows_execute(sid, powershell(script), timeout=120))
        if (not isinstance(rows, list) or len(rows) > 10_000
                or (self.product == "chatgpt-desktop" and any(not row.get("Sha256") for row in rows))):
            raise E2EError("NATIVE_INVENTORY_INVALID")
        return {row["FullName"]: row for row in rows}

    def _upload_workspace(self, sid, public):
        from .execution_workspace import grouped_manifest, upload_input
        source = public / "workspace"
        entries = self.task.get("public_inventory")
        if entries is None:
            entries = inventory(source, allow_symlinks=True)
        files = grouped_manifest(entries)
        if files is not None:
            from .scoring_workspace import upload
            # Keep the archive in bounded groups through WGUI. Only the
            # Windows guest expands it, before links, warmup and task-run.
            upload(self, sid, source, GUEST_WORKSPACE, WGUI, powershell,
                   purpose="workspace", public_files=files)
            return
        upload_input(self, sid, source)
        self._checked_job("workspace-upload", WGUI + " workspace upload --source /workspace/input --guest " + shlex.quote(GUEST_WORKSPACE))

    def _upload(self, sid):
        if self.unit.get("workbuddy_full_access") is False:
            raise E2EError("GENERAL_E2E_FULL_ACCESS_REQUIRED: sandbox unit requests default permissions")
        if self.product == "workbuddy" and "permission" not in getattr(self, "ui_fields", {"permission"}):
            raise E2EError("GENERAL_E2E_FULL_ACCESS_UNVERIFIABLE: controller permission field missing")
        self.client.checked(sid, "mkdir -p /run/wgui /workspace/input /logs/agent /logs/artifacts")
        self.client.windows_execute(sid, powershell("$ErrorActionPreference='Stop';New-Item -ItemType Directory -Force -Path '"
                                                    + GUEST_WORKSPACE + "'|Out-Null"))
        public = inside(self.batch, self.task["input_root"]) / "execution"
        prompt, _ = self._prompt_input(freeze=True)
        self.client.upload(sid, "/run/wgui/instruction.txt", prompt)
        ui = {"permission": "full access"}
        effort = None if self.unit.get("custom_model") else self.unit.get("reasoning_effort")
        if self.product == "astudio" and effort is not None:
            ui["reasoning"] = effort.capitalize()
        if self.product=="workbuddy":
            mode = custom_models.execution_mode(self.unit)
            proposed = {"max_mode": self.unit.get("max_mode", False), "permission": "full access"}
            if mode:
                if "mode" not in getattr(self, "ui_fields", {"mode"}):
                    raise E2EError("WORKBUDDY_CONTROLLER_MODE_UNSUPPORTED")
                proposed["mode"] = mode
            if effort not in (None, "none"):
                if "reasoning" not in self.ui_fields:
                    raise E2EError("WORKBUDDY_CONTROLLER_REASONING_UNSUPPORTED")
                proposed["reasoning"] = effort
            if mode == "代码开发":
                proposed.update(plan_mode=False, ask_mode=False)
            ui={key:value for key,value in proposed.items() if key in getattr(self,"ui_fields",set(proposed))}
        product_config = {"model": self.unit["model"], "ui": ui}
        if self.product in {"qwenwork", "doubaowork"}:
            product_config = {"model": self.unit["model"], "ui": {"permission": "full_access"}}
            mode = custom_models.execution_mode(self.unit)
            if mode:
                product_config["ui"]["mode"] = mode
            if effort and effort != "none":
                product_config["ui"]["reasoning"] = effort
        if self.product == "chatgpt-desktop":
            product_config = self._desktop_product_config()
        if self.unit.get("custom_model"):
            custom_models.apply_to_run(self, sid, product_config)
        request = {"schema_version": 2, "product": self.product, "instruction_file": "/run/wgui/instruction.txt",
                   "workspace": {"guest": GUEST_WORKSPACE}, "timeout_sec": self.unit["timeout_override"],
                   "product_config": product_config}
        collect = {"schema_version": 2, "workspace": {"guest": GUEST_WORKSPACE}}
        self.client.upload(sid, "/run/wgui/run-request.json", json.dumps(request).encode())
        self.client.upload(sid, "/run/wgui/collect-request.json", json.dumps(collect).encode())
        atomic_json(self.staging / "metadata/run-request.json", request)
        atomic_json(self.staging / "metadata/collect-request.json", collect)
        self._upload_workspace(sid, public)
        from . import windows_workspace
        windows_workspace.install(self, sid, powershell)
        from . import workflow_bundle
        if (workflow_warmup(self.task, self.task.get("requirements", {}).get("warmup", ""))
                and not workflow_bundle.prepare_execution(self, sid, public / "workspace")):
            self.client.windows_execute(sid, powershell(
                "$ErrorActionPreference='Stop';"
                f"$python={windows_preprocess.PYTHON};"
                "if(!(Test-Path -LiteralPath $python)){throw 'WF50_WINDOWS_PYTHON_UNAVAILABLE'};"
                f"Set-Location -LiteralPath '{GUEST_WORKSPACE}';"
                "& $python -I -X utf8 prepare.py; exit $LASTEXITCODE"
            ), timeout=300)

    def _prompt_input(self, *, freeze=False):
        base = (inside(self.batch, self.task["input_root"]) / "execution/PROMPT.md").read_bytes()
        if self.task.get("prompt_sha256") and preprocessing.file_sha256_bytes(base) != self.task["prompt_sha256"]:
            raise E2EError("FROZEN_TASK_PROMPT_DRIFT")
        prompt, metadata = preprocessing.augment_prompt(base.decode("utf-8"),
            getattr(self, "prompt_directives", {"plugin_mentions": []}), getattr(self, "preprocess_recipe", None),
            scene=self.task.get("scene", "web"))
        path = self.staging / "metadata/effective-prompt.md"
        lock = self.staging / "metadata/prompt.json"
        if self.product == "astudio" and self.task.get("workspace_path_profile") == "wildclawbench.workspace-paths/v1":
            # Already locked or armed legacy attempts must keep their exact sent
            # bytes. A manual retry is a fresh attempt and gets the new title.
            saved = read_json(lock) if lock.is_file() and not lock.is_symlink() else None
            row = self.store.get(self.key)
            recorded = row.get("prompt") or {}
            legacy_lock = saved is not None and "prompt_transport" not in saved
            legacy_dispatch = saved is None and row.get("dispatch_armed_at") and not recorded.get("prompt_transport")
            if not legacy_lock and not legacy_dispatch and not metadata.get("prefix"):
                from .prompt_transport import astudio_environment_card
                prompt, metadata = astudio_environment_card(prompt, metadata)
            if row.get("dispatch_armed_at") and recorded and recorded != metadata:
                raise E2EError("EXECUTION_PROMPT_DRIFT")
        payload = prompt.encode("utf-8")
        if freeze and metadata["changed"]:
            # Before dispatch a partially published pair can safely be completed,
            # but existing bytes must already match this frozen configuration.
            if ((path.exists() and (path.is_symlink() or path.read_bytes() != payload))
                    or (lock.exists() and read_json(lock) != metadata)):
                raise E2EError("EXECUTION_PROMPT_DRIFT")
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                temporary = path.with_name(".effective-prompt-" + uuid.uuid4().hex)
                try:
                    temporary.write_bytes(payload)
                    temporary.replace(path)
                finally:
                    temporary.unlink(missing_ok=True)
            if not lock.exists():
                atomic_json(lock, metadata)
        # Resumed dispatches must use the original locked bytes. Never recreate
        # missing changed prompts once the original task could have been sent.
        payload = preprocessing.execution_prompt(self.staging, base,
            metadata if metadata["changed"] or path.exists() or lock.exists() else None)
        return payload, metadata

    def _download_tree(self, sid, remote: str, name: str, *, checkpoint=None):
        # Stop an observer waiting for admission. Failure salvage also uses
        # this path after the observer has stopped and must still collect.
        target = self.staging / name
        transport = self.staging / "metadata" / (name + "-transport.json")
        if target.is_dir() and transport.exists():
            with bulk_io("collect-resume", checkpoint=checkpoint):
                expected_files = set(read_json(transport)["files"])
                _protect(target, allow_symlinks=True)
                quarantine_local_metadata(target, expected_files,
                                          self.staging / "metadata/local-metadata" / (name + "-" + uuid.uuid4().hex), allow_symlinks=True)
            return target
        remote_zip = "/tmp/wcb-" + name + ".zip"
        script = ("import pathlib,zipfile;root=pathlib.Path(" + repr(remote) + ");"
                  "paths=list(root.rglob('*'));assert root.is_dir();assert not any(p.is_symlink() for p in paths);"
                  "z=zipfile.ZipFile(" + repr(remote_zip) + ",'w',zipfile.ZIP_DEFLATED,strict_timestamps=False);"
                  "[z.write(p,p.relative_to(root).as_posix()) for p in paths];z.close()")
        self._checked_job("archive-" + name + "-" + digest(script)[:10], "python3 -c " + shlex.quote(script), timeout=600)
        with bulk_io("collect-download", checkpoint=checkpoint):
            return self._receive_tree(sid, remote, name, remote_zip, target, transport)

    def _receive_tree(self, sid, remote, name, remote_zip, target, transport):
        archive_path = self.staging / ("." + name + ".download.zip")
        self.client.download_to(sid, remote_zip, archive_path)
        scheduler().record_size("download_bytes", archive_path)
        temporary = target.with_name("." + name + ".extract-" + uuid.uuid4().hex)
        temporary.mkdir(parents=True)
        try:
            with zipfile.ZipFile(archive_path) as archive:
                members = _members(archive)
                expected_files = {relative for relative, info in members.items() if not info.is_dir()}
                atomic_json(transport, {"schema": "wildclawbench.download-transport/v1", "source": remote,
                                        "archive_sha256": file_sha256(archive_path), "files": sorted(expected_files)})
                if target.is_dir():
                    _protect(target, allow_symlinks=True)
                    quarantine_local_metadata(target, expected_files,
                                              self.staging / "metadata/local-metadata" / (name + "-" + uuid.uuid4().hex), allow_symlinks=True)
                    return target
                for relative, info in members.items():
                    output = inside(temporary, relative)
                    if info.is_dir():
                        output.mkdir(parents=True, exist_ok=True)
                    else:
                        output.parent.mkdir(parents=True, exist_ok=True)
                        with archive.open(info) as source:
                            copy_stream_readonly(source, output)
            _protect(temporary)
            quarantine_local_metadata(temporary, expected_files,
                                      self.staging / "metadata/local-metadata" / (name + "-" + uuid.uuid4().hex))
            temporary.rename(target)
        finally:
            archive_path.unlink(missing_ok=True)
            if temporary.exists():
                remove_temporary_tree(temporary)
        return target

    def _cleanup_processes(self, sid):
        path = self.staging / "metadata/process-cleanup.json"
        proof = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        if not proof or proof.get("phase") != "completed" or proof.get("quiet_observed_milliseconds", 0) < 5000:
            row = self.store.get(self.key)
            proof_path = r"C:\Windows\Temp\wcb-cleanup-" + row["attempt_id"] + ".json"
            if not row.get("process_cleanup_intent"):
                self._phase("COLLECTING", process_cleanup_intent={"path": proof_path, "at": utc_now()})
            # The guest resumes the original target identities from its durable
            # proof and returns base64, preserving JSON bytes across the gateway.
            script = process_cleanup_script(proof_path, GUEST_WORKSPACE, product=self.product)
            # The shared cleanup script can exceed cmd.exe's command-line limit.
            command = ["powershell.exe", *_powershell_arguments(script)]
            try:
                proof = _decode_output(self.client.windows_execute(sid, command, timeout=120))
            except PlatformError as error:
                if (self.product not in ("workbuddy", "astudio") or str(error) not in ("AGENTCUBE_REQUEST_TIMEOUT", "AGENTCUBE_SANDBOX_TIMEOUT")
                        or row.get("session_id") != sid):
                    raise
                # The command may already have stopped the owned process tree.
                # Observe its attempt-specific receipt once, never resend it on timeout.
                try:
                    raw = self.client.windows_download(sid, proof_path, timeout=15)
                    proof = json.loads(raw.decode("utf-8-sig"))
                except (OSError, PlatformError, ValueError):
                    raise error from None
                if (not isinstance(proof, dict) or proof.get("phase") != "completed"
                        or proof.get("platform") != "win32" or not isinstance(proof.get("after"), list)
                        or type(proof.get("quiet_observed_milliseconds")) is not int):
                    raise error
                atomic_json(self.staging / "metadata/cleanup-receipt-readback.json",
                            {"attempt_id": row["attempt_id"], "reason": str(error)})
            if proof.get("phase") == "completed":
                atomic_json(path, proof)
        if (proof.get("schema") != "wildclawbench.agentcube-process-cleanup/v1" or proof.get("phase") != "completed"
                or proof.get("success") is not True or proof.get("supported") is not True
                or proof.get("after") or proof.get("quiet_observed_milliseconds", 0) < 5000
                or not windows_equal(proof.get("workspace", ""), GUEST_WORKSPACE)):
            raise E2EError("REMOTE_PROCESS_CLEANUP_UNVERIFIED")
        return proof

    def _native_model(self):
        model = self.unit["model"]
        mapping = getattr(self, "native_builtin_model", None)
        if mapping and self.product == "astudio" and not self.unit.get("custom_model"):
            if mapping["name"] != model:
                raise E2EError("ASTUDIO_NATIVE_MODEL_CATALOG_DRIFT")
            return mapping["slug"]
        return model

    def _normalize_native_turn(self, sid, local, identity, prompt, report):
        args = dict(identity=identity, prompt=prompt, guest_cwd=GUEST_WORKSPACE,
                    requested_effort=self.unit.get("reasoning_effort"), report=report,
                    custom_model=bool(self.unit.get("custom_model")), desktop=self.product == "chatgpt-desktop")
        try:
            return normalize_rollout(local, requested_model=self._native_model(), **args)
        except E2EError as error:
            if (str(error) != "TESTED_MODEL_MISMATCH" or self.product != "astudio" or self.uses_scoring_runtime
                    or args["custom_model"] or self.unit["model"].casefold() == "auto"
                    or getattr(self, "native_builtin_model", None)):
                raise
        # AStudio can record a provider slug instead of its menu name. Only
        # accept a unique catalog mapping and verify the same turn again.
        mapping = read_astudio_native_model(self.client, sid, self.unit["model"])
        binding = normalize_rollout(local, requested_model=mapping["slug"], **args)
        self._phase(self.store.get(self.key)["phase"], native_builtin_model=mapping)
        self.native_builtin_model = mapping
        return binding

    def _bound_native(self, sid, before, report, identity, prompt, stage):
        after = self._inventory_native(sid)
        atomic_json(self.staging / "metadata" / ("native-" + stage + ".json"), after)
        changed = [path for path in after if before.get(path) != after[path]]
        native_dir = self.staging / "native" / stage
        native_dir.mkdir(parents=True, exist_ok=True)
        bound = []
        failures = []
        default_accept_titles = "1" if self.accept_background_title_rollouts else "0"
        accept_background_titles = (
            self.product == "astudio"
            and os.environ.get("WCB_PUBLIC_ACCEPT_ASTUDIO_TITLE_ROLLOUTS", default_accept_titles) == "1"
        )
        title_skill = None
        if accept_background_titles and self.uses_scoring_runtime:
            lock = getattr(self, "task", {}).get("skill_lock") or {}
            if (lock.get("harness") == "astudio" and lock.get("task_id") and lock.get("attempt")
                    and lock["task_id"] == identity.get("task_id")
                    and lock.get("attempt") == identity.get("attempt_id")):
                title_skill = lock.get("name")
        background_titles = []
        rejected_prompts = []
        filenames = set()
        workflow_task = (self.product == "astudio" and not self.uses_scoring_runtime
                         and is_wf50(getattr(self, "task", {})))
        candidates = []
        for path in changed:
            if not path.casefold().startswith(self.native_root.casefold() + "\\"):
                raise E2EError("NATIVE_PATH_OUTSIDE_ROOT")
            name = path.replace("\\", "/").rsplit("/", 1)[-1]
            identifier(name, "native_filename")
            if accept_background_titles or workflow_task:
                if name.casefold() in filenames:
                    raise E2EError("NATIVE_ROLLOUT_FILENAME_COLLISION")
                filenames.add(name.casefold())
            data = self.client.windows_download(sid, path)
            if len(data) != after[path]["Length"] or hashlib.sha256(data).hexdigest() != after[path]["Sha256"]:
                raise E2EError("NATIVE_TRANSFER_MISMATCH")
            local = native_dir / name
            local.write_bytes(data)
            if workflow_task:
                from .workflow_trace import header
                candidates.append(local)
                session = header(local)
                if session and session[1]:
                    # A child can have the same user prompt as its parent.
                    # Bind its membership after matching the root turn.
                    continue
            try:
                binding = self._normalize_native_turn(sid, local, identity, prompt, report)
                bound.append((local, binding))
            except E2EError as error:
                if accept_background_titles and str(error) in {
                    "NATIVE_PROMPT_MISMATCH", "NATIVE_PROMPT_UNVERIFIED", "NATIVE_SINGLE_TASK_BINDING_AMBIGUOUS",
                }:
                    background = astudio_title_rollout(
                        data, GUEST_WORKSPACE, interrupted_only=str(error) == "NATIVE_SINGLE_TASK_BINDING_AMBIGUOUS",
                        execution_prompt=None if self.uses_scoring_runtime else prompt,
                        scoring_prompt=prompt if self.uses_scoring_runtime else None, scoring_skill=title_skill,
                    )
                    if background:
                        background_titles.append({
                            **background, "file": name, "size": len(data), "sha256": after[path]["Sha256"],
                        })
                        continue
                diagnostic = {"error": str(error)}
                if isinstance(error, PromptVerificationError):
                    diagnostic["prompt_verification"] = error.verification
                    rejected_prompts.append((name, error))
                atomic_json(self.staging / "metadata" / (stage + "-" + name + ".binding-error.json"), diagnostic)
                failures.append({"file": name, "error": str(error)})
        if rejected_prompts and not bound and len(failures) == 1:
            name, rejection = rejected_prompts[0]
            atomic_json(self.staging / "metadata/prompt-verification.json",
                        {**rejection.verification, "file": name, "stage": stage})
            raise rejection
        _check_native_binding(self.staging, stage, changed, bound, failures)
        local, binding = bound[0]
        if workflow_task:
            from .workflow_trace import capture
            if observation := capture(local, candidates, {row["file"] for row in background_titles}):
                binding["workflow_capture"] = observation
        elif len(changed) != 1:
            if not accept_background_titles:
                raise E2EError("ADDITIONAL_NATIVE_ROLLOUTS_NEED_BINDING")
            session = binding["session"]
            if (len(background_titles) != len(changed) - 1
                    or len({row["session_id"] for row in background_titles}) != len(background_titles)
                    or len({row["turn_id"] for row in background_titles}) != len(background_titles)
                    or any(row["session_id"] == session["session_id"] or row["turn_id"] == session["turn_id"]
                           for row in background_titles)):
                raise E2EError("ADDITIONAL_NATIVE_ROLLOUTS_NEED_BINDING")
            binding["background_title_rollouts"] = background_titles
        if self.product == "astudio" and binding.get("prompt_transport"):
            atomic_json(self.staging / "metadata/prompt-verification.json",
                        {**binding["prompt_transport"], "file": local.name, "stage": stage})
        return local, binding

    def _prepare_runtime(self, sid):
        pass

    def _task_report(self, sid, result):
        """Prefer the job failure over a secondary missing or malformed report."""
        atomic_json(self.staging / "metadata/task-run-process.json", result)
        try:
            raw = self.client.download(sid, "/logs/artifacts/run/report.json")
        except FileNotFoundError as exc:
            raise ControllerRunError(result, "missing") from exc
        except PlatformError as exc:
            # A lost read is still uncertain. Let the observer retain the session.
            if result["exit_code"]:
                exc.controller_failure = ControllerRunError(result, "unreadable").details
            raise
        (self.staging / "metadata/report.json").write_bytes(raw)
        try:
            report = json.loads(raw)
        except ValueError as exc:
            raise ControllerRunError(result, "invalid") from exc
        if not isinstance(report, dict) or report.get("schema_version") != 2:
            if result["exit_code"]:
                raise ControllerRunError(result, "invalid")
            raise E2EError("RUN_REPORT_SCHEMA_UNSUPPORTED")
        self._phase("COLLECTING", report=report, observed_terminal_at=utc_now())
        if result["exit_code"]:
            raise ControllerRunError(result, "present")
        if report.get("status") != "completed":
            raise E2EError("CONTROLLER_EXECUTION_INCOMPLETE: " + str(report.get("status")))
        return report

    def _task_run_command(self) -> str:
        return WGUI + " task run --request /run/wgui/run-request.json --output /logs/artifacts/run"

    def _run_profile(self, sid, row):
        # A resumed observation must reproduce the exact original command hash.
        # Older receipts predate profiles and always used the unflagged command.
        if row.get("dispatch_armed_at"):
            profile = row.get("wgui_profile", "harbor")
            if profile not in ("native", "harbor"):
                raise E2EError("CONTROLLER_RUN_PROFILE_INVALID")
            return profile
        health = self._health(sid)
        capabilities = health.get("capabilities") if isinstance(health, dict) else None
        if isinstance(capabilities, list) and "task-run-native-v1" in capabilities:
            return "native"
        return "harbor"

    def _ensure_session(self, row, runtime):
        if row.get("session_id"):
            return row["session_id"]
        try:
            created = read_created_session(self.root, row)
        except (E2EError, OSError, ValueError, KeyError) as error:
            raise PlatformError("SESSION_CREATION_RECEIPT_UNVERIFIABLE", uncertain=True) from error
        if created is None:
            if row["phase"] not in {"PENDING", "RESERVED"}:
                raise PlatformError("SESSION_CREATION_UNRESOLVED", uncertain=True)
            requested = str(uuid.uuid4())
            row = self._phase("CREATING", resource_held=True, runtime=runtime, creation_intent_at=utc_now(),
                              creation_session_id=requested)
            created = {"session_id": self.client.create_session(session_id=requested), "created_at": utc_now()}
            try:
                write_created_session(self.root, row, created)
            except FileExistsError as error:
                raise PlatformError("SESSION_CREATION_RECEIPT_CONFLICT", uncertain=True) from error
            except OSError:
                # The state store can still record the response if the sidecar write failed.
                pass
        try:
            self._phase("PREPARING", **created)
        except (sqlite3.Error, OSError, StateDatabaseError) as error:
            raise SessionStateWriteError(created) from error
        return created["session_id"]

    def execute(self) -> dict:
        from . import windows_workspace
        self.preflight()
        row = self.store.get(self.key)
        if self.unit.get("custom_model") and not row.get("dispatch_armed_at"):
            custom_models.credential(self.unit["custom_model"])
        runtime = self.config.public()
        if self.uses_scoring_runtime:
            frozen = dict(row.get("runtime") or {})
            if "astudio_runtime" in frozen:
                frozen["astudio_runtime"] = scoring_runtime_options(frozen["astudio_runtime"])
            if frozen and frozen != runtime:
                raise E2EError("EXECUTION_RUNTIME_CONFIGURATION_DRIFT")
        else:
            validate_execution_runtime(row, runtime)
        if "version" in (row.get("runtime_prepare") or {}) and not row.get("dispatch_armed_at"):
            # The previous bootstrap may already have changed the installed client.
            raise E2EError("ASTUDIO_TEMPLATE_RUNTIME_REQUIRES_RERUN")
        sid = self._ensure_session(row, runtime)
        current = self.store.get(self.key)
        profile = self._run_profile(sid, current)
        if not current.get("dispatch_armed_at"):
            from . import workspace_environment
            workspace_environment.prepare(self, sid, powershell)
            self._prepare_runtime(sid)
            windows_preprocess.apply_recipe(self, sid, self.preprocess_recipe, WGUI, powershell)
            if self.unit.get("custom_model"):
                custom_models.prepare(self, sid, WGUI)
            self._upload(sid)
            windows_preprocess.verify_remote_plugins(self, sid, self.preprocess_recipe, powershell)
            windows_preprocess.verify_prompt_plugins(self, sid, WGUI, powershell)
            workspace_environment.prepare(self, sid, powershell, recheck=True)
            from .client_identity import observe_advisory
            identity = observe_advisory(self, sid, powershell, 'before')
            if identity:
                self._phase('PREPARING', client_identity=identity)
            before = self._inventory_native(sid)
            atomic_json(self.staging / "metadata/native-before.json", before)
            _, prompt_metadata = self._prompt_input()
            self._phase("PREPARING", native_before=before, wgui_profile=profile,
                        **({"prompt": prompt_metadata} if prompt_metadata["changed"] else {}))
        prompt_bytes, _ = self._prompt_input()
        self._phase("RUNNING")
        # Never retry without the flag after a failed or uncertain submission.
        command = self._task_run_command()
        if profile == "native":
            command += " --profile native"
        result = self._job("task-run", command, timeout=self.unit["timeout_override"] + 1800)
        report = self._task_report(sid, result)
        from .client_identity import observe_advisory
        identity = observe_advisory(self, sid, powershell, 'after')
        if identity:
            self._phase('COLLECTING', client_identity=identity)
        windows_preprocess.verify_remote_plugins(self, sid, self.preprocess_recipe, powershell)
        windows_preprocess.verify_prompt_plugins(self, sid, WGUI, powershell, after_execution=True)
        self._download_tree(sid, "/logs/artifacts/run", "run", checkpoint=self.checkpoint)
        identity = {"batch_id": self.batch.name + f"-r{row['run_index']:04d}", "unit_id": row["unit_id"], "task_id": row["task_id"],
                    "attempt_id": row["attempt_id"]}
        prompt = prompt_bytes.decode("utf-8")
        before = self.store.get(self.key).get("native_before", {})
        with bulk_io("collect-native", checkpoint=self.checkpoint):
            before_close, before_binding = self._bound_native(sid, before, report, identity, prompt, "before-cleanup")
        identity_error = None
        try:
            witness = windows_preprocess.bind_running_acode(self, sid, powershell)
            if not witness and any(step["kind"] == "acode" for step in (self.preprocess_recipe or {}).get("steps", [])):
                raise E2EError("ASTUDIO_LIVE_ACODE_IDENTITY_UNVERIFIED")
        except E2EError as exc:
            if str(exc) != "ASTUDIO_LIVE_ACODE_IDENTITY_UNVERIFIED":
                raise
            # Still collect and seal the original result. It cannot be scored.
            identity_error = str(exc)
        cleanup = self._cleanup_processes(sid)
        windows_workspace.prepare_collection(self, sid, powershell)
        self._checked_job("task-collect", WGUI + " task collect --request /run/wgui/collect-request.json --output /logs/artifacts/collect", timeout=600)
        collected = self._download_tree(sid, "/logs/artifacts/collect", "collect", checkpoint=self.checkpoint)
        validate_collect(collected, allow_symlinks=True)
        windows_workspace.restore_collection(self, collected)
        with bulk_io("collect-native", checkpoint=self.checkpoint):
            native_path, binding = self._bound_native(sid, before, report, identity, prompt, "after-cleanup")
        if self.product == "astudio":
            _verify_astudio_turn(collected / "evidence/diagnostics.json", binding["session"])
        if (before_binding["session"] != binding["session"]
                or not native_path.read_bytes().startswith(before_close.read_bytes())):
            raise E2EError("NATIVE_CHANGED_DURING_CLEANUP")
        background_titles = {row["file"]: row for row in binding.get("background_title_rollouts", ())}
        if any(background_titles.get(row["file"]) != row for row in before_binding.get("background_title_rollouts", ())):
            raise E2EError("ASTUDIO_BACKGROUND_ROLLOUT_CHANGED_DURING_CLEANUP")
        children = {Path(row["path"]).name: row for row in binding.get("linked_children", ())}
        for child in before_binding.get("linked_children", ()):
            name = Path(child["path"]).name
            if (name not in children or children[name]["session_id"] != child["session_id"]
                    or children[name]["parent_call_id"] != child["parent_call_id"]
                    or not (native_path.parent / name).read_bytes().startswith((before_close.parent / name).read_bytes())):
                raise E2EError("WORKBUDDY_CHILD_CHANGED_DURING_CLEANUP")
        atomic_json(self.staging / "metadata/native-binding.json", {key: value for key, value in binding.items() if key != "events"})
        atomic_json(self.staging / "metadata/controller-runtime.json", {"config": runtime, "wgui_profile": profile,
                                                                      "guest_workspace": GUEST_WORKSPACE,
                                                                      "session_id": sid, "process_cleanup": cleanup})
        if binding["missing"]:
            raise E2EError("NATIVE_TRACE_INCOMPLETE: " + ",".join(binding["missing"]))
        return {"identity": identity, "report": report, "binding": binding, "native_path": str(native_path.relative_to(self.staging)),
                **({"acode_identity_error": identity_error} if identity_error else {}),
                "workspace": "collect/workspace", "cleanup": cleanup}

    def _capture_frame(self, row, stage, timeout):
        remote = rf"C:\Windows\Temp\wcb-{stage}-" + identifier(row["attempt_id"], "attempt_id") + ".png"
        script = r"""$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$r=[Windows.Forms.Screen]::PrimaryScreen.Bounds
$b=New-Object Drawing.Bitmap($r.Width,$r.Height)
$g=[Drawing.Graphics]::FromImage($b)
try{$g.CopyFromScreen($r.Location,[Drawing.Point]::Empty,$r.Size);$b.Save('__PATH__',[Drawing.Imaging.ImageFormat]::Png)}
finally{$g.Dispose();$b.Dispose()}
@{sha256=(Get-FileHash -LiteralPath '__PATH__' -Algorithm SHA256).Hash.ToLower();width=$r.Width;height=$r.Height}|ConvertTo-Json -Compress
""".replace("__PATH__", remote)
        proof = json.loads(self.client.windows_execute(row["session_id"], powershell(script), timeout=timeout)["output"].strip().lstrip("\ufeff"))
        return remote, {**proof, "captured_at": utc_now(), "purpose": "debug-scene"}

    def capture_failure_scene(self):
        """Best-effort desktop snapshots of the original owned session."""
        row = self.store.get(self.key)
        if not row.get("session_id"):
            return
        for stage in ("failure", "startup"):
            metadata = self.staging / f"metadata/{stage}-screen.json"
            try:
                if stage == "startup":
                    frame = getattr(self, "_startup_frame", None)
                    if frame is None:
                        continue
                else:
                    frame = self._capture_frame(row, stage, timeout=30)
                remote, proof = frame
                data = self.client.windows_download(row["session_id"], remote)
                if not data.startswith(b"\x89PNG\r\n\x1a\n") or hashlib.sha256(data).hexdigest() != proof["sha256"]:
                    raise E2EError("FAILURE_SCREENSHOT_TRANSFER_MISMATCH")
                target = self.staging / f"evidence/{stage}-screen.png"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                atomic_json(metadata, proof)
            except Exception as error:
                atomic_json(metadata, {"status": "unavailable", "error": str(redact(str(error), self.config.auth_token))[:1000]})

    def _failure_collect_command(self, sid, row, job_name, collect_name):
        """On uncertain export, ask even older native guests for their staged copy."""
        def command(name):
            return WGUI + f" task collect --request /run/wgui/{name}.json --output /logs/artifacts/{collect_name}"

        original = command("collect-request")
        recovery = command("failure-collect-request")
        jobs = row.get("jobs") or {}
        if job_name in jobs:
            # The observer verifies command_sha256. Never replace an armed job
            # or change its frozen request when restoring a historical batch.
            return recovery if jobs[job_name].get("command_sha256") == digest(recovery) else original
        process = (jobs.get("task-run") or {}).get("result") or {}
        native = (row.get("report") or {}).get("trajectory") or {}
        if (not row.get("dispatch_armed_at") or row.get("wgui_profile") != "native"
                or (process.get("exit_code") == 0 and native.get("status") == "native_found")):
            return original
        request = read_json(self.staging / "metadata/collect-request.json")
        # Preserve the actual workspace selected by windows_workspace.prepare_collection.
        request.update(native="always", evidence=True)
        self.client.upload(sid, "/run/wgui/failure-collect-request.json", json.dumps(request).encode())
        atomic_json(self.staging / "metadata/failure-collect-request.json", request)
        return recovery

    def salvage(self, *, include_workspace=True):
        row = self.store.get(self.key)
        sid = row.get("session_id")
        if not sid:
            return {"complete": True, "coverage": "no_session_created"}
        results = {}
        quiesced = bool(row.get("dispatch_armed_at"))
        if quiesced:
            # A controller timeout can leave the GUI agent writing its rollout
            # and workspace. Stop the owned tree before taking failure evidence.
            # Use a distinct collection job/directory so an earlier live snapshot
            # remains available and is never mistaken for this terminal snapshot.
            try:
                self._cleanup_processes(sid)
                results["process_cleanup"] = True
            except Exception as error:
                atomic_json(self.staging / "metadata/failure-cleanup-error.json", {"error": str(error)})
                partial = {"complete": False, "components": {"process_cleanup": False}, "captured_at": utc_now()}
                if self.product == "astudio" and not self.uses_scoring_runtime:
                    from . import diagnostic_snapshot
                    try:
                        partial["diagnostic_snapshot"] = diagnostic_snapshot.capture(
                            self, row, sid, GUEST_WORKSPACE, powershell, include_workspace=include_workspace)
                    except Exception as snapshot_error:
                        # A second outage cannot replace the original cleanup failure.
                        partial["snapshot_error"] = type(snapshot_error).__name__
                atomic_json(self.staging / "metadata/failure-salvage.json", partial)
                return partial
        try:
            observed = self._inventory_native(sid)
            with bulk_io("salvage-native"):
                before = row.get("native_before", {})
                raw = self.staging / ("native/failure-quiesced" if quiesced else "native/failure")
                raw.mkdir(parents=True, exist_ok=True)
                candidates = []
                for path, info in observed.items():
                    if before.get(path) == info:
                        continue
                    if not path.casefold().startswith(self.native_root.casefold() + "\\"):
                        raise E2EError("NATIVE_PATH_OUTSIDE_ROOT")
                    name = identifier(path.replace("\\", "/").rsplit("/", 1)[-1], "native_filename")
                    data = self.client.windows_download(sid, path)
                    if len(data) != info["Length"] or hashlib.sha256(data).hexdigest() != info["Sha256"]:
                        raise E2EError("NATIVE_TRANSFER_MISMATCH")
                    (raw / name).write_bytes(data)
                    candidates.append(raw / name)
                observation = "failure-quiesced-native-observation.json" if quiesced else "failure-native-observation.json"
                atomic_json(self.staging / "metadata" / observation, {
                    "coverage": "partial_unverified_terminal", "session_id": sid, "files": observed, "captured_at": utc_now()})
            results["native"] = True
        except Exception as error:
            results["native"] = False
            atomic_json(self.staging / "metadata/native-salvage-error.json", {"error": str(error)})
        if (quiesced and results["native"] and self.product == "astudio" and not self.uses_scoring_runtime
                and is_wf50(getattr(self, "task", {})) and len({p.name.casefold() for p in candidates}) == len(candidates)):
            from .workflow_trace import archive, interrupted_capture
            try:
                prompt_bytes, _ = self._prompt_input()
                observation = interrupted_capture(candidates, prompt_bytes.decode("utf-8"), GUEST_WORKSPACE)
                if observation:
                    archive(self.staging, raw.relative_to(self.staging), observation, row["attempt_id"])
            except (E2EError, OSError, ValueError) as error:
                # A missing observation must not prevent sealing the original failure.
                atomic_json(self.staging / "metadata/workflow-observation-error.json", {"error": type(error).__name__})
        if not include_workspace:
            result = {"complete": all(results.values()), "components": results, "captured_at": utc_now()}
            atomic_json(self.staging / "metadata/failure-salvage.json", result)
            return result
        try:
            collect_name = "failure-quiesced-collect" if quiesced else "collect"
            job_name = "failure-quiesced-task-collect" if quiesced else "failure-task-collect"
            from . import windows_workspace
            windows_workspace.prepare_collection(self, sid, powershell, job_name=job_name)
            command = self._failure_collect_command(sid, row, job_name, collect_name)
            self._checked_job(job_name, command, timeout=600)
            results["collect_command"] = True
        except Exception as error:
            results["collect_command"] = False
            atomic_json(self.staging / "metadata/collect-salvage-error.json", {"error": str(error)})
        for remote, name in (("/logs/artifacts/run", "run"), ("/logs/artifacts/" + collect_name, collect_name)):
            component = "collect" if name == collect_name else name
            try:
                self._download_tree(sid, remote, name)
                if component == "collect":
                    validate_collect(self.staging / name, allow_symlinks=True)
                    windows_workspace.restore_collection(self, self.staging / name)
                results[component] = True
            except Exception as error:
                results[component] = False
                atomic_json(self.staging / "metadata" / (name + "-salvage-error.json"), {"error": str(error)})
        result = {"complete": all(results.values()), "components": results, "captured_at": utc_now()}
        atomic_json(self.staging / "metadata/failure-salvage.json", result)
        return result


class WorkBuddySandboxDriver(AStudioSandboxDriver):
    harness_display_name = "WorkBuddy"
    product='workbuddy'
    native_root=r'C:\Users\Docker\.workbuddy\projects'
    native_pattern='*.jsonl'

    def _prepare_runtime(self,sid):
        # Inspect the installed controller contract before dispatch, without sending a prompt.
        script = """import ast, importlib.util, json, pathlib, typing
from controller.contracts.models import ProductUIConfig, RunRequestV2

def loads_option(node, name):
    return any(
        (isinstance(part, ast.Attribute) and part.attr in {name, '_' + name})
        or (isinstance(part, ast.Constant) and part.value == name)
        for part in ast.walk(node)
    )

def forwarded(configure, run, name):
    return bool(configure and run and loads_option(configure, name) and any(
        isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        and node.func.attr == 'run'
        and any(keyword.arg == name and loads_option(keyword.value, name) for keyword in node.keywords)
        for node in ast.walk(run)
    ))

permission_forwarded = reasoning_forwarded = False
spec = importlib.util.find_spec('guest.products.workbuddy.ui_driver')
if spec is not None and spec.origin:
    tree = ast.parse(pathlib.Path(spec.origin).read_text(encoding='utf-8'))
    for klass in tree.body:
        if not isinstance(klass, ast.ClassDef) or klass.name != 'WorkBuddyUiDriver':
            continue
        methods = {node.name: node for node in klass.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        configure = methods.get('configure')
        run = methods.get('_do_automation')
        permission_forwarded = forwarded(configure, run, 'permission')
        reasoning_forwarded = forwarded(configure, run, 'reasoning')
print(json.dumps({
    'ui_fields': list(ProductUIConfig.model_fields),
    'products': list(typing.get_args(RunRequestV2.model_fields['product'].annotation)),
    'workbuddy_permission_forwarded': permission_forwarded,
    'workbuddy_reasoning_forwarded': reasoning_forwarded,
}))"""
        value=json.loads(self.client.checked(sid,"/opt/wgui-venv/bin/python -c "+shlex.quote(script),timeout=30))
        reviewed_permission_drivers = {
            custom_models.TEMPLATE: {
                "ui_driver.py": "3f94f73baa15b38d66ddd29c2026ee3e96f417b6deba3b4cd2492b943f116d12",
                "ui_automation.py": "89f6e3959d3b898ef29309bc7322036781eefd4972e3a0d8fe793a790bfea2b9",
            },
            custom_models.WORKBUDDY_REPAIR_TEMPLATE: {
                "ui_driver.py": "51d3a8c04a3cb0a4814ce10e8566717d0a64d7d1ac91c184c22c1883e76185d0",
                "ui_automation.py": "81b663ea7c85f39be4624eb79f3ce066b679c6ad1c2793f518ab61eb2b1bcbd8",
            },
            custom_models.REASONING_TEMPLATE: {
                "ui_driver.py": "83cd506ade5b70de391a8c95ba26efa2f26199d3330114a461188257ac64140e",
                "ui_automation.py": "4ca2d49f3fe7abbdbb70ab9463ef114b5fd2c31c7d6c2e8928d26add9be62f15",
            },
        }
        expected = custom_models.desktop_runtime(self.unit).get(
            "workbuddy_permission_sha256", reviewed_permission_drivers.get(self.unit.get("template")),
        )
        if not value.get("workbuddy_permission_forwarded") and expected:
            # This template grants and reads back full access in the native
            # runner itself. Trust that path only for the reviewed guest pair.
            observed = {name: hashlib.sha256(self.client.download(
                sid, "/shared/wgui/guest/products/workbuddy/" + name)).hexdigest() for name in expected}
            value.update(workbuddy_full_access_pinned=observed == expected, workbuddy_guest_sha256=observed)
        atomic_json(self.staging/"metadata/controller-capabilities.json",value)
        if 'workbuddy' not in value.get('products',[]):raise E2EError('DEPLOYED_CONTROLLER_WORKBUDDY_UNSUPPORTED')
        self.ui_fields=set(value.get('ui_fields',[]))
        if (not self.unit.get("custom_model") and self.unit.get("reasoning_effort") not in (None, "none")
                and ("reasoning" not in self.ui_fields or not value.get("workbuddy_reasoning_forwarded"))):
            raise E2EError("WORKBUDDY_CONTROLLER_REASONING_UNSUPPORTED")
        if self.unit.get('max_mode') and 'max_mode' not in self.ui_fields:raise E2EError('DEPLOYED_CONTROLLER_MAX_MODE_UNSUPPORTED')
        if self.unit.get("workbuddy_full_access") is False:
            raise E2EError("GENERAL_E2E_FULL_ACCESS_REQUIRED: sandbox unit requests default permissions")
        explicit = "permission" in self.ui_fields and value.get("workbuddy_permission_forwarded")
        if not explicit and not value.get("workbuddy_full_access_pinned"):
            raise E2EError("WORKBUDDY_PERMISSION_NOT_SUPPORTED: 正式评测要求控制器显式传递并核验完全访问")

    def _read_evidence(self, read, *args):
        """Only retry read-only operations. Never retry a dispatch or a cleanup command."""
        try:
            return read(*args)
        except PlatformError as error:
            if str(error) != "AGENTCUBE_REQUEST_TIMEOUT":
                raise
        self.stop.wait(1)
        self.checkpoint()
        return read(*args)

    def _bound_native(self,sid,before,report,identity,prompt,stage):
        from .workbuddy_trace import normalize_workbuddy
        after=self._read_evidence(self._inventory_native,sid)
        atomic_json(self.staging/'metadata'/('native-'+stage+'.json'),after)
        changed=[path for path in after if before.get(path)!=after[path]]
        native_dir=self.staging/'native'/stage;native_dir.mkdir(parents=True,exist_ok=True)
        product_path='/logs/agent/native-trajectory/workbuddy-trajectory/report.json'
        product=json.loads(self._read_evidence(self.client.download,sid,product_path))
        # The WGUI guest retains model/Max/workspace observations under its artifact root.
        diagnostics=self._read_evidence(self._read_workbuddy_diagnostics,sid)
        atomic_json(self.staging/'metadata/workbuddy-product-report.json',product)
        atomic_json(self.staging/'metadata/workbuddy-diagnostics.json',diagnostics)
        bound=[]
        failures=[]
        primary_paths = []
        child_paths = []
        for path in changed:
            if not path.casefold().startswith(self.native_root.casefold()+'\\'):raise E2EError('NATIVE_PATH_OUTSIDE_ROOT')
            data=self._read_evidence(self.client.windows_download,sid,path)
            if len(data)!=after[path]['Length'] or hashlib.sha256(data).hexdigest()!=after[path]['Sha256']:raise E2EError('NATIVE_TRANSFER_MISMATCH')
            name=path.replace('\\','/').rsplit('/',1)[-1];identifier(name,'native_filename');local=native_dir/name;local.write_bytes(data)
            (child_paths if name.startswith("agent-") else primary_paths).append(local)
        for local in primary_paths:
            try:
                binding=normalize_workbuddy(local,identity=identity,prompt=prompt,guest_cwd=GUEST_WORKSPACE,
                    requested_model=self.unit['model'],requested_max_mode=self.unit.get('max_mode',False),
                    requested_effort=None if self.unit.get("custom_model") else self.unit.get("reasoning_effort"),
                    report=report,product_report=product,diagnostics=diagnostics,child_paths=child_paths)
                bound.append((local,binding))
            except E2EError as error:
                atomic_json(self.staging/'metadata'/(stage+'-'+local.name+'.binding-error.json'),{'error':str(error)})
                failures.append({'file':local.name,'error':str(error)})
        _check_native_binding(self.staging, stage, changed, bound, failures)
        if len(primary_paths)!=1:raise E2EError('WORKBUDDY_ADDITIONAL_NATIVE_SESSIONS_NEED_BINDING')
        return bound[0]

    def _read_workbuddy_diagnostics(self,sid):
        output=self.client.windows_download(sid,r'C:\ProgramData\WGUI\staging\diagnostics.json')
        diagnostics = json.loads(output.decode("utf-8-sig"))
        # The Windows file proxy wraps JSON files in its API response on some deployments.
        if isinstance(diagnostics, dict) and {"code", "msg", "data"} <= diagnostics.keys():
            if type(diagnostics["code"]) is not int or diagnostics["code"] != 0:
                raise E2EError("WORKBUDDY_DIAGNOSTICS_DOWNLOAD_REJECTED")
            diagnostics = diagnostics["data"]
        if not isinstance(diagnostics, dict):
            raise E2EError("WORKBUDDY_DIAGNOSTICS_INVALID")
        return diagnostics


class ChatGPTDesktopSandboxDriver(AStudioSandboxDriver):
    harness_display_name = "ChatGPT"
    product = "chatgpt-desktop"
    native_root = r"C:\Users\Docker\.codex\sessions"
    _credential_path = "/run/wgui/.chatgpt-gateway-key"

    def preflight(self):
        super().preflight()
        if (not self.unit["model"].strip() or "/" in self.unit["model"]
                or not valid_effort(self.unit.get("reasoning_effort"))):
            raise E2EError("CHATGPT_DESKTOP_MODEL_OR_REASONING_UNSUPPORTED")
        if self._uses_gateway():
            validate_chatgpt_gateway(self.config.chatgpt_gateway_url or "")
            if not self.store.get(self.key).get("dispatch_armed_at") and not self._gateway_key():
                raise E2EError("WCB_CHATGPT_API_KEY_REQUIRED")

    def _uses_gateway(self) -> bool:
        return True

    @staticmethod
    def _gateway_key() -> str:
        return os.environ.get("WCB_CHATGPT_API_KEY", "").strip()

    def _prepare_runtime(self, sid):
        key = self._gateway_key()
        if not key:
            raise E2EError("WCB_CHATGPT_API_KEY_REQUIRED")
        self.client.checked(sid, "mkdir -p /run/wgui")
        try:
            self.client.upload_private(sid, self._credential_path, key.encode("utf-8"))
        except PlatformError as error:
            raise E2EError("CHATGPT_GATEWAY_CREDENTIAL_UPLOAD_FAILED") from error

    def _desktop_product_config(self) -> dict:
        config = {
            "model": self.unit["model"],
            "ui": {"mode": custom_models.execution_mode(self.unit) or "codex", "reasoning": self.unit["reasoning_effort"],
                   "permission": self.unit.get("chatgpt_permission", "ask for approval")},
        }
        if self._uses_gateway():
            config["model_connection"] = {
                "provider": "openai",
                "base_url": self.config.chatgpt_gateway_url,
                "api_key_env": "WGUI_CHATGPT_API_KEY",
            }
        return config

    def _task_run_command(self) -> str:
        command = super()._task_run_command()
        if not self._uses_gateway():
            return command
        return (
            "set +x; set -e; "
            f'test "$(stat -c %a {self._credential_path})" = 600; '
            f"WGUI_CHATGPT_API_KEY=$(cat {self._credential_path}); "
            f"unlink {self._credential_path}; "
            "export WGUI_CHATGPT_API_KEY; exec " + command
        )


# Import after the shared lifecycle class has been defined.
from .product_driver import ProductSandboxMixin


class QwenWorkSandboxDriver(ProductSandboxMixin, AStudioSandboxDriver):
    harness_display_name = "QwenWork"
    product = "qwenwork"
    native_root = r"C:\Users\Docker\.qwenworkcn\projects"
    native_pattern = "*.jsonl"


class DoubaoWorkSandboxDriver(ProductSandboxMixin, AStudioSandboxDriver):
    harness_display_name = "DoubaoWork"
    product = "doubaowork"
    # The installed client uses a Chromium profile (Profile 2 on the current
    # template). The controller may choose any profile; bind its exact session.
    native_root = r"C:\Users\Docker\AppData\Local\DoubaoWork\User Data"
    native_pattern = "trajectory.jsonl"

    def execute(self) -> dict:
        from .doubao_serial import owns
        if not owns(self.batch, self.store.get(self.key)):
            raise E2EError("DOUBAOWORK_SERIAL_RESERVATION_REQUIRED")
        return super().execute()

# This is the dispatch table and the sole source of advertised execution
# adapters. A capabilities file can supply a template but cannot install a driver.
DRIVERS = {
    ("agentcube", "astronstudio"): AStudioSandboxDriver,
    ("agentcube", "workbuddy"): WorkBuddySandboxDriver,
    ("agentcube", "chatgpt-desktop"): ChatGPTDesktopSandboxDriver,
    ("agentcube", "qwenwork"): QwenWorkSandboxDriver,
    ("agentcube", "doubaowork"): DoubaoWorkSandboxDriver,
}


def driver_for(unit):
    harness = unit.get("harness")
    if unit.get("backend") == "agentcube" and isinstance(harness, str):
        driver = DRIVERS.get(("agentcube", harness))
        if driver is not None:
            return driver
    raise E2EError("SANDBOX_DRIVER_UNAVAILABLE: " + str(harness))


def execution_harnesses():
    result = []
    for (backend, harness), driver in DRIVERS.items():
        if backend != "agentcube" or driver is None:
            continue
        # Inheriting the sandbox lifecycle must not inherit another client's identity.
        result.append({"backend": backend, "harness": harness,
                       "display_name": vars(driver).get("harness_display_name", harness),
                       "product": vars(driver).get("product", harness)})
    return result
