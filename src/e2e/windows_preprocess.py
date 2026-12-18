"""Apply the frozen environment steps before handing a case to WGUI."""
from __future__ import annotations

import base64
from contextlib import contextmanager
from threading import Lock
import json
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
import re
import shlex
import shutil
import tempfile
import time
import zipfile

from . import acode_witness, preprocessing
from .agentcube import PlatformError
from .batch_sql import StateDatabaseError
from .common import E2EError, atomic_json, digest, file_sha256, read_json, utc_now
from .preprocessing import EXE, MANIFEST, SHA, TRANSFER_TIMEOUT, LOGIN_STEP, UPLOAD_STEP, PREFIX_STEP, checked_asset, inspect_asset, mac_metadata


CHUNK_BYTES = 8 * 1024 * 1024
# WGUI's workspace command limits the total size of each source directory.
CHUNKS_PER_UPLOAD = 4
SIMPLE_ERROR = re.compile(r"[A-Z0-9_]{1,100}\Z")
WINDOWS_ROOT = PureWindowsPath(r"C:\ProgramData\WGUI\environment-preprocessing")
PYTHON = r"Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'"


def diagnostic_code(error, default):
    # Only stable identifiers are safe to project. Provider bodies can contain
    # arbitrary guest text, paths or credentials.
    code = str(error).partition(":")[0]
    return code if SIMPLE_ERROR.fullmatch(code) else default


def public_diagnostics(value, code=None):
    if not isinstance(value, dict):
        return {}
    data = {key: value[key] for key in ("line", "winerror", "rpc_code", "process_exit_code", "read_failures")
            if type(value.get(key)) is int and abs(value[key]) <= 2 ** 31}
    for key in ("category", "exception", "error_id"):
        field = value.get(key)
        if isinstance(field, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,63}", field):
            data[key] = field
    if value.get("stderr_class") in ("permission", "missing_file", "panic", "other", "empty"):
        data["stderr_class"] = value["stderr_class"]
    if code == "ASTUDIO_ACODE_VERSION_MISMATCH":
        for key in ("expected_version", "actual_version"):
            field = value.get(key)
            if isinstance(field, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,119}", field):
                data[key] = field
    return data


def _asset(batch, asset):
    path = batch / "preprocess-assets" / asset["sha256"]
    checked_asset(path, asset)
    return path


def build_payload(batch, step, destination):
    asset = step["asset"]
    kind = step["kind"]
    path = _asset(batch, asset)
    metadata = inspect_asset(path, asset["kind"], asset["name"])
    recipe = {key: value for key, value in step.items() if key not in {"asset", "attachments", "acode_label"}}
    if kind == UPLOAD_STEP and asset["kind"] == "file":
        destination.mkdir()
        shutil.copyfile(path, destination / metadata["name"])
        return recipe
    if kind == "powershell":
        destination.mkdir()
        (destination / "step.ps1").write_text(path.read_text(encoding="utf-8-sig"), encoding="utf-8-sig", newline="")
        attachments = destination / "attachments"
        attachments.mkdir()
        for attachment in step["attachments"]:
            shutil.copyfile(_asset(batch, attachment), attachments / attachment["name"])
        return recipe
    if kind == "skill":
        if step["target"] not in metadata["skills"]:
            raise E2EError("PREPROCESS_SKILL_ASSET_TARGET_MISMATCH")
        prefix = metadata["skills"][step["target"]]
    elif kind == "plugin":
        if metadata["plugin"] != step["target"]:
            raise E2EError("PREPROCESS_PLUGIN_ASSET_TARGET_MISMATCH")
        recipe["version"] = metadata["version"]
        prefix = metadata["root"]
    elif kind == "acode":
        prefix = ""
        recipe["version"] = metadata["version"]
    else:
        prefix = ""
    prefix = prefix + "/" if prefix else ""
    destination.mkdir()
    with zipfile.ZipFile(path) as archive:
        ignored = sum(not row.is_dir() and mac_metadata(row.filename) for row in archive.infolist())
        if ignored:
            recipe["ignored_metadata_count"] = ignored
        for row in archive.infolist():
            if row.is_dir() or mac_metadata(row.filename) or not row.filename.startswith(prefix):
                continue
            relative = row.filename[len(prefix):]
            if kind == "acode" and relative not in {EXE, MANIFEST}:
                continue
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(row) as stream, target.open("xb") as output:
                shutil.copyfileobj(stream, output)
    return recipe


def _pack(batch, step, staging):
    payload = staging / "payload"
    recipe = build_payload(batch, step, payload)
    files = {path.relative_to(payload).as_posix(): file_sha256(path)
             for path in sorted(payload.rglob("*")) if path.is_file()}
    packed = staging / "payload.zip"
    # Windows kernels can be hundreds of MiB uncompressed. Keep the
    # chunked transfer within the step budget without changing file hashes.
    with zipfile.ZipFile(packed, "w") as archive:
        for path in sorted(files):
            # A resumed upload can reuse earlier WGUI jobs. Keep the same
            # archive bytes even when files were extracted at a new time.
            entry = zipfile.ZipInfo(path)
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.file_size = (payload / path).stat().st_size
            with (payload / path).open("rb") as source, archive.open(entry, "w") as target:
                shutil.copyfileobj(source, target)
    checksum = file_sha256(packed)
    shutil.rmtree(payload)
    return packed, recipe, files, checksum


class PayloadCache:
    """One private, immutable package per step during a controller lifetime."""

    def __init__(self, directory):
        self.directory = Path(directory)
        self.lock = Lock()
        self.packages = {}

    def get(self, batch, step):
        key = digest(step)
        with self.lock:
            if key not in self.packages:
                staging = Path(tempfile.mkdtemp(dir=self.directory))
                self.packages[key] = _pack(batch, step, staging)
            return self.packages[key]


@contextmanager
def _package(driver, step):
    cache = getattr(getattr(driver, "store", None), "payload_cache", None)
    if isinstance(cache, PayloadCache) and step["kind"] in ("acode", UPLOAD_STEP):
        # The cached package is only reusable for an intact frozen asset.
        _asset(driver.batch, step["asset"])
        yield cache.get(driver.batch, step)
    else:
        with tempfile.TemporaryDirectory(prefix="wcb-preprocessing-") as scratch:
            yield _pack(driver.batch, step, Path(scratch))


def _upload(driver, sid, step, job, remote, guest, wgui, encode):
    deadline = time.monotonic() + TRANSFER_TIMEOUT

    def remaining():
        available = deadline - time.monotonic()
        if available <= 0:
            raise E2EError("PREPROCESS_UPLOAD_TIMEOUT")
        return max(1, int(available))

    with _package(driver, step) as (packed, recipe, files, checksum):
        contract = {"invocation": job["invocation"], "files": files, "step": recipe,
                    "package_sha256": checksum}
        if recipe.get("ignored_metadata_count"):
            job["ignored_metadata_count"] = recipe["ignored_metadata_count"]

        def prepare(source):
            quoted = shlex.quote(source)
            driver.client.checked(sid, "mkdir -p " + quoted + " && chmod 700 " + quoted,
                                  timeout=min(30, remaining()))

        def upload_workspace(label, source, destination):
            name = f"preprocess-upload-{job['index']}-{label}"
            command = (wgui + " workspace upload --source " + shlex.quote(source)
                       + " --guest " + shlex.quote(str(destination)))
            try:
                driver._checked_job(name, command, timeout=remaining())
            except E2EError as exc:
                # Only replay a terminal guest transfer failure. Never retry
                # submission uncertainty or execute a Windows worker twice.
                if getattr(exc, "exit_code", None) != 11:
                    raise
                driver.checkpoint()
                job["transfer_retries"] = job.get("transfer_retries", 0) + 1
                driver._checked_job(name + "-retry", command, timeout=remaining())

        control = remote + "/control"
        prepare(control)
        driver.client.upload(sid, control + "/step.json", json.dumps(contract, ensure_ascii=False).encode(),
                             timeout=remaining())
        worker = Path(__file__).with_name("preprocess_windows_guest.py")
        driver.client.upload(sid, control + "/worker.py", worker.read_bytes(), timeout=remaining())
        if step.get("kind") == "acode":
            driver.client.upload(sid, control + "/acode_process.ps1", acode_witness.PROBE.read_bytes(), timeout=remaining())
        upload_workspace("control", control, guest)
        with packed.open("rb") as input_file:
            chunk = input_file.read(CHUNK_BYTES)
            index = 0
            while chunk:
                label = f"parts-{index // CHUNKS_PER_UPLOAD:05d}"
                source = remote + "/" + label
                prepare(source)
                for _ in range(CHUNKS_PER_UPLOAD):
                    driver.checkpoint()
                    driver.client.upload(sid, f"{source}/part-{index:05d}", chunk, timeout=remaining())
                    index += 1
                    chunk = input_file.read(CHUNK_BYTES)
                    if not chunk:
                        break
                upload_workspace(label, source, guest / label)
        # Remote upload bookkeeping is controller-owned and separate from user code.
        probe = (f"$d='{guest}';$py={PYTHON};if(!(Test-Path -LiteralPath $py -PathType Leaf))"
                 "{throw 'WINDOWS_PREPROCESS_PYTHON_UNAVAILABLE'};"
                 "if(!(Test-Path -LiteralPath (Join-Path $d 'worker.py') -PathType Leaf))"
                 "{throw 'WINDOWS_PREPROCESS_WORKER_UNAVAILABLE'}")
        driver.client.windows_execute(sid, encode(probe), timeout=min(30, remaining()))


def _elapsed(start):
    return (datetime.now(timezone.utc) - datetime.fromisoformat(start)).total_seconds()


def _launch(driver, sid, guest, encode):
    script = (f"$d='{guest}';$py={PYTHON};$ErrorActionPreference='Stop';"
              "Start-Process -FilePath $py -ArgumentList ('-I ' + [char]34 + (Join-Path $d 'worker.py') + [char]34)"
              " -WorkingDirectory $d -WindowStyle Hidden | Out-Null")
    try:
        driver.client.windows_execute(sid, encode(script), timeout=30)
    except PlatformError as exc:
        if not exc.uncertain:
            raise E2EError("PREPROCESS_STEP_LAUNCH_FAILED") from exc
        # The remote process may already be running. Only observe the same claim.


def _receipt(driver, sid, guest, job, step, encode):
    # The Windows file route can return a gateway response while the worker is
    # starting. Probe the exact receipt path inside the owned session instead.
    path = str(guest / "receipt.json").replace("'", "''")
    script = (
        "$ErrorActionPreference='Stop';"
        f"$p='{path}';"
        "if(!(Test-Path -LiteralPath $p -PathType Leaf)){[Console]::Write('pending');return};"
        "$f=[IO.File]::OpenRead($p);"
        "try{if($f.Length -gt 8192){[Console]::Write('oversize');return};"
        "$r=[IO.BinaryReader]::new($f);$data=$r.ReadBytes(8193);"
        "if($data.Length -gt 8192){[Console]::Write('oversize');return};"
        "[Console]::Write('receipt:'+ [Convert]::ToBase64String($data))}finally{$f.Dispose()}"
    )
    read_failures = 0
    while (remaining := step["timeout"] + 40 - _elapsed(job["started_at"])) > 0:
        driver.checkpoint()
        try:
            response = driver.client.windows_execute(sid, encode(script), timeout=max(1, min(30, int(remaining))))
        except PlatformError:
            read_failures += 1
            driver.stop.wait(1)
            continue
        output = response.get("output")
        if isinstance(output, str) and output.strip() == "pending":
            driver.stop.wait(1)
            continue
        if not isinstance(output, str) or not output.strip().startswith("receipt:") or len(output) > 11000:
            raise E2EError("PREPROCESS_STEP_RECEIPT_INVALID")
        try:
            value = base64.b64decode(output.strip().removeprefix("receipt:"), validate=True)
            row = json.loads(value)
        except ValueError as exc:
            raise E2EError("PREPROCESS_STEP_RECEIPT_INVALID") from exc
        if (len(value) > 8192 or not isinstance(row, dict) or row.get("invocation") != job["invocation"]
                or row.get("status") not in {"passed", "failed"}
                or type(row.get("duration_seconds")) not in {int, float}
                or not 0 <= row["duration_seconds"] <= step["timeout"] + 40):
            raise E2EError("PREPROCESS_STEP_RECEIPT_INVALID")
        result = {key: row[key] for key in ("status", "duration_seconds")}
        for key in ("before_sha256", "after_sha256"):
            if SHA.fullmatch(str(row.get(key))):
                result[key] = row[key]
        if isinstance(row.get("version"), str) and re.fullmatch(r"[A-Za-z0-9._-]{1,120}", row["version"]):
            result["version"] = row["version"]
        if "plugin_cache_version" in row or "plugin_identity_sha256" in row:
            slot = row.get("plugin_cache_version")
            identity = row.get("plugin_identity_sha256")
            if (step["kind"] != "plugin" or not isinstance(slot, str)
                    or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}", slot)
                    or not SHA.fullmatch(str(identity))):
                raise E2EError("PREPROCESS_STEP_RECEIPT_INVALID")
            result.update(plugin_cache_version=slot, plugin_identity_sha256=identity)
            if type(row.get("plugin_runtime_observed")) is bool:
                result["plugin_runtime_observed"] = row["plugin_runtime_observed"]
        if type(row.get("exit_code")) is int:
            result["exit_code"] = row["exit_code"]
        if row["status"] == "failed":
            code = row.get("error")
            result["error"] = code if isinstance(code, str) and SIMPLE_ERROR.fullmatch(code) else "PREPROCESS_STEP_FAILED"
            details = public_diagnostics(row.get("diagnostics"), result["error"])
            if details:
                result["diagnostics"] = details
        elif step["kind"] == UPLOAD_STEP:
            if (type(row.get("file_count")) is not int or not 1 <= row["file_count"] <= 2000
                    or "after_sha256" not in result):
                raise E2EError("PREPROCESS_STEP_RECEIPT_INVALID")
            result["file_count"] = row["file_count"]
        elif step["kind"] != "powershell" and not {"before_sha256", "after_sha256"} <= result.keys():
            raise E2EError("PREPROCESS_STEP_RECEIPT_INVALID")
        elif step["kind"] == "powershell" and result.get("exit_code") != 0:
            raise E2EError("PREPROCESS_STEP_RECEIPT_INVALID")
        return result
    error = E2EError("PREPROCESS_STEP_RESULT_UNCONFIRMED")
    error.diagnostics = {"read_failures": read_failures}
    raise error


def apply_recipe(driver, sid, recipe, wgui, encode):
    if recipe is None:
        return
    row = driver.store.get(driver.key)
    attempt = row["attempt_id"]
    identity = digest({"recipe": recipe, "session": sid, "attempt": attempt})
    state = row.get("preprocess_receipt") or {"recipe": {key: recipe[key] for key in ("version_id", "version", "name") if key in recipe},
                                               "recipe_sha256": digest(recipe), "status": "running", "steps": []}
    jobs = row.get("preprocess_jobs", {})
    if not row.get("preprocess_receipt"):
        if labels := preprocessing.acode_labels(recipe):
            state["recipe"]["acode_labels"] = labels
        driver._phase("PREPARING", preprocess_receipt=state)
    for index, step in enumerate(recipe["steps"]):
        if step["kind"] == "prompt_plugin" and index >= len(state["steps"]):
            # The declarative final step is verified after all environment
            # changes and workspace delivery, immediately before dispatch.
            state["current"] = {"index": index, "kind": step["kind"], "stage": "verify",
                                "started_at": state.get("current", {}).get("started_at") or utc_now()}
            atomic_json(driver.staging / "metadata/preprocessing.json", state)
            driver._phase("PREPARING", preprocess_receipt=state)
            return
        key = str(index)
        invocation = digest({"identity": identity, "step": index})
        job = jobs.get(key)
        if job and job.get("invocation") != invocation:
            raise E2EError("PREPROCESS_STEP_INVOCATION_DRIFT")
        if index < len(state["steps"]):
            if state["steps"][index]["status"] != "passed":
                raise E2EError("PREPROCESS_STEP_PREVIOUSLY_FAILED")
            continue
        if step["kind"] == PREFIX_STEP:
            state["steps"].append({"index": index, "kind": PREFIX_STEP, "stage": "verify", "status": "passed",
                                   "after_sha256": digest(step), "duration_seconds": 0})
            continue
        base = {"index": index, "kind": step["kind"], "asset_sha256": step["asset"]["sha256"]}
        if step.get("acode_label"):
            base["acode_label"] = step["acode_label"]
        guest = WINDOWS_ROOT / attempt / key
        remote = "/tmp/wcb-preprocess-" + attempt + "/" + key
        stage = "receipt" if job else "upload"
        try:
            if step["kind"] == LOGIN_STEP:
                from .windows_runtime import prepare_runtime
                stage = "verify"
                state["current"] = {**base, "stage": stage}
                driver._phase("PREPARING", preprocess_receipt=state)
                prepare_runtime(driver, sid, wgui, encode, login_asset=step["asset"], timeout=step["timeout"])
                result = {"status": "passed"}
            else:
                if job is None:
                    state["current"] = {**base, "stage": stage}
                    driver._phase("PREPARING", preprocess_receipt=state)
                    job = {"invocation": invocation, "index": index}
                    _upload(driver, sid, step, job, remote, guest, wgui, encode)
                    stage = "launch"
                    job["started_at"] = utc_now()
                    jobs[key] = job
                    state["current"] = {**base, "stage": stage}
                    driver._phase("PREPARING", preprocess_jobs=jobs, preprocess_receipt=state)
                    _launch(driver, sid, guest, encode)
                stage = "receipt"
                state["current"] = {**base, "stage": stage}
                driver._phase("PREPARING", preprocess_receipt=state)
                result = _receipt(driver, sid, guest, job, step, encode)
                stage = "verify"
        except (E2EError, OSError, ValueError, zipfile.BadZipFile) as exc:
            from .backend import ObservationPaused
            if isinstance(exc, (ObservationPaused, StateDatabaseError)):
                raise
            result = {"status": "failed", "error": diagnostic_code(exc, "PREPROCESS_STEP_TRANSPORT_FAILED")}
            details = public_diagnostics(getattr(exc, "diagnostics", None))
            if details:
                result["diagnostics"] = details
        for field in ("ignored_metadata_count", "transfer_retries"):
            if job and job.get(field):
                result[field] = job[field]
        state.pop("current", None)
        state["steps"].append({**base, "stage": stage, **result})
        state["status"] = "failed" if result["status"] != "passed" else "running"
        atomic_json(driver.staging / "metadata/preprocessing.json", state)
        driver._phase("PREPARING", preprocess_jobs=jobs, preprocess_receipt=state)
        if state["status"] == "failed":
            raise E2EError("PREPROCESS_STEP_FAILED: " + result["error"])
    state["status"] = "passed"
    atomic_json(driver.staging / "metadata/preprocessing.json", state)
    driver._phase("PREPARING", preprocess_jobs=jobs, preprocess_receipt=state)


def verify_remote_plugins(driver, sid, recipe, encode):
    if not recipe:
        return
    row = driver.store.get(driver.key)
    state = row.get("preprocess_receipt") or {}
    for receipt in state.get("steps", []):
        if receipt.get("status") != "passed" or not receipt.get("plugin_cache_version"):
            continue
        step = recipe["steps"][receipt["index"]]
        if step["kind"] != "plugin":
            raise E2EError("ASTUDIO_REMOTE_PLUGIN_VERIFICATION_REQUEST_INVALID")
        guest = WINDOWS_ROOT / row["attempt_id"] / str(receipt["index"])
        args = [step["marketplace"], step["target"], receipt["plugin_cache_version"],
                receipt["after_sha256"], receipt["plugin_identity_sha256"]]
        command = " ".join("'" + arg.replace("'", "''") + "'" for arg in args)
        script = (f"$ErrorActionPreference='Stop';$py={PYTHON};"
                  f"& $py -I '{guest / 'worker.py'}' --verify-remote-plugin {command};exit $LASTEXITCODE")
        try:
            data = json.loads(driver.client.windows_execute(sid, encode(script), timeout=75)["output"])
        except (PlatformError, ValueError, KeyError) as exc:
            raise E2EError("ASTUDIO_REMOTE_PLUGIN_CACHE_UNVERIFIED") from exc
        if not isinstance(data, dict) or data.get("status") != "passed":
            code = data.get("error") if isinstance(data, dict) else ""
            raise E2EError(code if isinstance(code, str) and SIMPLE_ERROR.fullmatch(code)
                           else "ASTUDIO_REMOTE_PLUGIN_CACHE_UNVERIFIED")


def _finish_prompt_step(driver, error=None):
    recipe = getattr(driver, "preprocess_recipe", None)
    if not isinstance(recipe, dict):
        return
    index = next((i for i, step in enumerate(recipe["steps"]) if step["kind"] == "prompt_plugin"), None)
    row = driver.store.get(driver.key)
    state = row.get("preprocess_receipt")
    if index is None or not isinstance(state, dict) or index < len(state["steps"]):
        return
    if len(state["steps"]) != index:
        raise E2EError("PREPROCESS_STEP_RECEIPT_SEQUENCE_INVALID")
    from datetime import datetime
    started = state.get("current", {}).get("started_at") or utc_now()
    witness = row.get("prompt_plugin_witness", {})
    success = error is None and witness.get("status") == "passed"
    result = {"index": index, "kind": "prompt_plugin", "stage": "verify", "status": "passed" if success else "failed",
              "plugin_mentions": recipe["steps"][index]["plugin_mentions"],
              "duration_seconds": max(0, (datetime.fromisoformat(utc_now()) - datetime.fromisoformat(started)).total_seconds())}
    if success:
        result["after_sha256"] = digest(witness.get("plugins", []))
    else:
        result["error"] = diagnostic_code(error or witness.get("error", ""), "PROMPT_PLUGIN_INSPECTION_FAILED")
    state.pop("current", None)
    state["steps"].append(result)
    state["status"] = result["status"]
    atomic_json(driver.staging / "metadata/preprocessing.json", state)
    driver._phase(row["phase"], preprocess_receipt=state)
    if not success and error is None:
        raise E2EError(result["error"])


def verify_prompt_plugins(driver, sid, wgui, encode, *, after_execution=False):
    try:
        _verify_prompt_plugins(driver, sid, wgui, encode, after_execution=after_execution)
    except (PlatformError, OSError, ValueError) as error:
        from .backend import ObservationPaused
        if not after_execution and not isinstance(error, ObservationPaused):
            _finish_prompt_step(driver, error)
        raise
    if not after_execution:
        _finish_prompt_step(driver)


def _verify_prompt_plugins(driver, sid, wgui, encode, *, after_execution=False):
    from .backend import GUEST_WORKSPACE
    names = driver.prompt_directives.get("plugin_mentions", [])
    if not names or not getattr(driver, "prompt_plugin_validation", False):
        return
    row = driver.store.get(driver.key)
    previous = row.get("prompt_plugin_witness")
    guest = WINDOWS_ROOT / row["attempt_id"] / "plugin-references"
    remote = "/tmp/wcb-plugin-references-" + row["attempt_id"]
    files = {"check_plugins.py": Path(__file__).with_name("prompt_plugins_guest.py").read_bytes(),
             "preprocess_windows_guest.py": Path(__file__).with_name("preprocess_windows_guest.py").read_bytes(),
             "request.json": json.dumps({"names": names, "cwd": GUEST_WORKSPACE}, sort_keys=True).encode()}
    identity = digest({"session_id": sid, "attempt_id": row["attempt_id"], "names": names,
                       "files": {name: digest_bytes(data) for name, data in files.items()}})
    if previous and previous.get("identity") != identity:
        raise E2EError("PROMPT_PLUGIN_WITNESS_DRIFT")
    if after_execution and (not previous or previous.get("status") != "passed"):
        raise E2EError("PROMPT_PLUGIN_WITNESS_MISSING")
    if not after_execution:
        driver.client.checked(sid, "mkdir -p " + shlex.quote(remote) + " && chmod 700 " + shlex.quote(remote))
        for name, data in files.items():
            driver.client.upload(sid, remote + "/" + name, data)
        driver._checked_job("prompt-plugin-inspector-upload", wgui + " workspace upload --source "
                            + shlex.quote(remote) + " --guest " + shlex.quote(str(guest)), timeout=120)
    checks = "".join("if((Get-FileHash -Algorithm SHA256 -LiteralPath '" + str(guest / name)
                     + "').Hash.ToLower() -ne '" + digest_bytes(data)
                     + "'){throw 'PROMPT_PLUGIN_INSPECTOR_DRIFT'};" for name, data in files.items())
    command = "$ErrorActionPreference='Stop';" + checks + "$py=" + PYTHON + ";& $py -I -X utf8 '" + str(guest / "check_plugins.py") + "'"
    state = {"identity": identity, "status": "failed", "checked_at": utc_now(),
             "session_id": sid, "attempt_id": row["attempt_id"], "plugin_mentions": names}
    observed = None
    if len(names) == 1:
        state["plugin_name"] = names[0]
    try:
        driver.checkpoint()
        value = json.loads(driver.client.windows_execute(sid, encode(command), timeout=105)["output"])
        if not isinstance(value, dict) or value.get("status") != "passed":
            raise E2EError(diagnostic_code(value.get("error", "") if isinstance(value, dict) else "", "PROMPT_PLUGIN_INSPECTION_FAILED"))
        observed = value.get("plugins")
        if (not isinstance(observed, list) or any(not isinstance(p, dict) for p in observed)
                or [p.get("name") for p in observed] != names
                or any(p.get("enabled") is not True or not isinstance(p.get("tree_sha256"), str)
                       or not SHA.fullmatch(p["tree_sha256"]) for p in observed)):
            raise E2EError("PROMPT_PLUGIN_INSPECTION_FAILED")
        def stable(plugins):
            return [{key: item.get(key) for key in ["name", "marketplace", "source_path", "version", "cache_version",
                                                   "tree_sha256", "hash_scope", "identity_sha256", "enabled"]} for item in plugins]
        if previous and stable(previous.get("plugins", [])) != stable(observed):
            raise E2EError("PROMPT_PLUGIN_CHANGED_DURING_EXECUTION")
        state.update(status="passed", plugins=observed, verified_after_execution=after_execution)
        before = driver.staging / "metadata/prompt-plugins-before.json"
        if not before.exists():
            atomic_json(before, state)
    except (PlatformError, ValueError, KeyError, E2EError) as error:
        from .backend import ObservationPaused
        if isinstance(error, ObservationPaused):
            raise
        state["error"] = diagnostic_code(error, "PROMPT_PLUGIN_INSPECTION_FAILED")
        if previous:
            state["plugins"] = previous.get("plugins", [])
        if isinstance(observed, list):
            state["observed_plugins"] = observed
    atomic_json(driver.staging / "metadata/prompt-plugins.json", state)
    driver._phase(row["phase"], prompt_plugin_witness=state)
    if state["status"] != "passed":
        raise E2EError(state["error"])


def digest_bytes(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


def bind_running_acode(driver, sid, encode, *, required=True, client=None, receipt_only=False):
    try:
        return _bind_running_acode(driver, sid, encode, required=required, client=client, receipt_only=receipt_only)
    finally:
        if required:
            acode_witness.flush_diagnostics(driver)


def _bind_running_acode(driver, sid, encode, *, required, client, receipt_only):
    row = driver.store.get(driver.key)
    state = row.get("preprocess_receipt")
    if not state:
        return
    steps = [step for step in state["steps"] if step["kind"] == "acode" and step["status"] == "passed"]
    if not steps:
        return
    expected = steps[-1]["after_sha256"]
    dispatch = row.get("dispatch_armed_at")
    existing = state.get("observed_acode", {})
    identity = {"session_id": sid, "dispatch_armed_at": dispatch}
    if row.get("attempt_id"):
        identity["attempt_id"] = row["attempt_id"]

    def matches(proof):
        return (dispatch and proof.get("sha256") == expected and type(proof.get("pid")) is int
                and proof["pid"] > 0 and all(proof.get(k) == v for k, v in identity.items()))

    # Old receipts predate attempt_id, but were recorded in this exact attempt.
    if matches({"attempt_id": row.get("attempt_id"), **existing}):
        return existing
    path = driver.staging.parent / "control/acode-witness.json" if row.get("attempt_id") else None
    if path and path.is_file():
        proof = read_json(path)
        if not matches(proof):
            raise E2EError("ASTUDIO_LIVE_ACODE_IDENTITY_MISMATCH")
        state["observed_acode"] = proof
        atomic_json(driver.staging / "metadata/preprocessing.json", state)
        driver._phase(row["phase"], preprocess_receipt=state)
        return proof
    if not dispatch or (row.get("session_id") and row["session_id"] != sid):
        raise E2EError("ASTUDIO_LIVE_ACODE_IDENTITY_MISMATCH")
    # Capture while task-run is active. The controller can close the subprocess
    # before returning its completed report.
    client = client or driver.client
    proof = acode_witness.read(driver, row, client, encode)
    if proof is None and not required and receipt_only and (row.get("jobs") or {}).get("task-run", {}).get("acode_observer_started"):
        return
    if proof is None:
        script = acode_witness.PROBE.read_text(encoding="utf-8") + """
$ErrorActionPreference='Stop'
$counts=@{}
$proof=Get-OwnedAcodeProof -Stats $counts
if ($proof) { $proof | ConvertTo-Json -Compress } else { [Console]::Write('pending:'+($counts | ConvertTo-Json -Compress)) }
"""
        try:
            output = client.windows_execute(sid, encode(script), timeout=20)["output"].strip()
            if output == "pending" or output.startswith("pending:"):
                counts = json.loads(output[8:]) if output.startswith("pending:") else None
                acode_witness.observe(driver, row, "live_probe", "no_unique_match", counts)
                proof = None
            else:
                proof = json.loads(output)
                acode_witness.observe(driver, row, "live_probe", "matched", {"owned": 1})
        except (PlatformError, ValueError, KeyError) as exc:
            acode_witness.observe(driver, row, "live_probe", acode_witness.transport_status(exc))
            if not required:
                return
            # Hashing may have finished on the guest while the HTTP probe timed out.
            proof = acode_witness.read(driver, row, client, encode)
            if proof is None:
                raise E2EError("ASTUDIO_LIVE_ACODE_IDENTITY_UNVERIFIED") from exc
        if required and proof is None:
            proof = acode_witness.read(driver, row, client, encode)
    if proof is None:
        if not required:
            return
        raise E2EError("ASTUDIO_LIVE_ACODE_IDENTITY_UNVERIFIED")
    if not isinstance(proof, dict) or proof.get("sha256") != expected or type(proof.get("pid")) is not int or proof["pid"] <= 0:
        raise E2EError("ASTUDIO_LIVE_ACODE_IDENTITY_MISMATCH")
    state["observed_acode"] = {"sha256": expected, "pid": proof["pid"], "version": steps[-1]["version"],
                               "observed_at": utc_now(), **identity}
    if proof.get("guest_observed_at"):
        state["observed_acode"]["guest_observed_at"] = proof["guest_observed_at"]
    if path:
        # Persist before touching the state database. Recovery still has the
        # original process evidence if the database write is interrupted.
        atomic_json(path, state["observed_acode"], create=True)
    atomic_json(driver.staging / "metadata/preprocessing.json", state)
    driver._phase(row["phase"], preprocess_receipt=state)
    return state["observed_acode"]
