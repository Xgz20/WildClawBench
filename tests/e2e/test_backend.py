import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from src.e2e.agentcube import AgentCubeClient, AgentCubeConfig, PlatformError
from src.e2e.backend import (
    AStudioSandboxDriver, ChatGPTDesktopSandboxDriver, WorkBuddySandboxDriver,
    GUEST_WORKSPACE, NATIVE_ROOT, powershell, process_cleanup_script,
)
from src.e2e.cli import build_parser, _run
from src.e2e.common import E2EError, digest
from src.e2e.desktop_scoring import ScoringDriver
from src.e2e.trace import _ASTUDIO_BACKGROUND_METADATA_PROMPT, astudio_title_rollout


def title_rollout_rows(reply='{"title":"Example"}'):
    prompt = "You generate concise chat thread titles.\nQuoted example"
    return [
        {"type": "session_meta", "payload": {"id": "title-session", "session_id": "title-session",
            "originator": "astudio_desktop", "source": "vscode", "cwd": GUEST_WORKSPACE}},
        {"type": "event_msg", "payload": {"type": "task_started", "turn_id": "title-turn"}},
        {"type": "response_item", "payload": {"type": "message", "role": "developer",
            "content": [{"type": "input_text", "text": _ASTUDIO_BACKGROUND_METADATA_PROMPT}]}},
        {"type": "turn_context", "payload": {"cwd": GUEST_WORKSPACE, "turn_id": "title-turn"}},
        {"type": "response_item", "payload": {"type": "message", "role": "user",
            "content": [{"type": "input_text", "text": prompt}]}},
        {"type": "event_msg", "payload": {"type": "user_message", "message": prompt}},
        {"type": "event_msg", "payload": {"type": "agent_message", "message": reply}},
        {"type": "response_item", "payload": {"type": "message", "role": "assistant",
            "content": [{"type": "output_text", "text": reply}]}},
        {"type": "event_msg", "payload": {"type": "task_complete", "turn_id": "title-turn",
            "last_agent_message": reply}},
    ]


def rollout_bytes(rows):
    return ("\n".join(json.dumps(row) for row in rows) + "\n").encode()


def empty_title_rows():
    rows = title_rollout_rows()
    del rows[6:8]
    rows[-1]["payload"]["last_agent_message"] = None
    return rows


def interrupted_title_rows():
    rows = empty_title_rows()[:-1]
    rows.append({"type": "response_item", "payload": {"type": "message", "role": "user",
                 "content": [{"type": "input_text", "text": "<turn_aborted>\nInterrupted\n</turn_aborted>"}]}})
    rows.append({"type": "event_msg", "payload": {"type": "turn_aborted", "reason": "interrupted",
                                                  "turn_id": "title-turn"}})
    return rows


def stream_error_title_rows(prompt="prompt"):
    rows = empty_title_rows()[:-1]
    rows[0]["payload"]["base_instructions"] = {"text": _ASTUDIO_BACKGROUND_METADATA_PROMPT}
    request = "You generate concise chat thread titles.\nReturn JSON.\n\nUser message:\n" + prompt
    rows[4]["payload"]["content"][0]["text"] = request
    rows[5]["payload"]["message"] = request
    rows[3:3] = [
        {"type": "response_item", "payload": {"type": "message", "role": "user", "content": [
            {"type": "input_text", "text": "<environment_context>\nWindows\n</environment_context>"}]}},
        {"type": "world_state", "payload": {}},
    ]
    return rows + [
        {"type": "event_msg", "payload": {"type": "token_count"}},
        {"type": "event_msg", "payload": {"type": "stream_error", "message": "reconnecting"}},
    ]


def denied_title_rows(prompt, package="score-general-e2e"):
    rows = title_rollout_rows()
    request = "You generate concise chat thread titles.\nRules:\nReturn JSON.\n\nUser message:\n" + prompt
    rows[4]["payload"]["content"][0]["text"] = request
    rows[5]["payload"]["message"] = request
    rows[6:6] = [
        {"type": "response_item", "payload": {
            "type": "function_call", "name": "skills__read", "call_id": "lookup",
            "arguments": json.dumps({"authority": {"kind": "orchestrator"}, "package": package,
                                     "resource": "SKILL.md"})}},
        {"type": "response_item", "payload": {
            "type": "function_call_output", "call_id": "lookup",
            "output": "skill package is not available from the requested authority"}},
    ]
    return rows


class BackendTests(unittest.TestCase):
    def test_astudio_template_execution_and_scoring_bootstrap_use_separate_paths(self):
        config = AgentCubeConfig(astudio_runtime={"version": "3.6.3", "sync_clock": False})
        with tempfile.TemporaryDirectory() as directory:
            driver_args = dict(batch_root=Path(directory), store=Mock(), task={},
                               item={"key": "case", "execution_root": "attempt"},
                               unit={"template": "new-template"}, config=config,
                               stop_event=Mock(), client_factory=Mock())
            candidate = AStudioSandboxDriver(**driver_args)
            scorer = ScoringDriver(**driver_args)
            self.assertEqual(candidate.config.template, "new-template")
            self.assertNotIn("astudio_runtime", candidate.config.public())
            self.assertEqual(scorer.config.astudio_runtime, {"sync_clock": False})
            with patch("src.e2e.desktop_scoring.prepare_runtime") as prepare:
                candidate._prepare_runtime("session")
                prepare.assert_not_called()
                scorer._prepare_runtime("session")
                self.assertIs(prepare.call_args.args[0], scorer)

    def test_legacy_astudio_bootstrap_can_be_observed_but_not_used_to_dispatch(self):
        driver = object.__new__(AStudioSandboxDriver)
        driver.preflight = Mock()
        driver.unit = {}
        driver.key = "case"
        driver.config = AgentCubeConfig()
        driver.store = Mock()
        driver._ensure_session = Mock(side_effect=E2EError("REACHED_SESSION"))
        frozen = {**driver.config.public(), "astudio_runtime": {"version": "3.6.3"}}
        row = {"runtime": frozen, "runtime_prepare": {"launch_intent": "earlier", "version": "3.6.3"}}
        driver.store.get.return_value = row
        with self.assertRaisesRegex(E2EError, "ASTUDIO_TEMPLATE_RUNTIME_REQUIRES_RERUN"):
            driver.execute()
        driver._ensure_session.assert_not_called()

        driver.store.get.return_value = {**row, "dispatch_armed_at": "earlier"}
        with self.assertRaisesRegex(E2EError, "REACHED_SESSION"):
            driver.execute()
        driver._ensure_session.assert_called_once_with(driver.store.get.return_value, driver.config.public())

    def test_workbuddy_diagnostics_accepts_raw_json_and_windows_proxy_envelope(self):
        driver = object.__new__(WorkBuddySandboxDriver)
        driver.client = Mock()
        diagnostics = {"model": "GLM-5.3", "workspace": GUEST_WORKSPACE, "max_mode": False}
        for payload in (diagnostics, {"code": 0, "msg": "", "data": diagnostics}):
            with self.subTest(payload=payload):
                driver.client.windows_download.return_value = json.dumps(payload).encode()
                self.assertEqual(driver._read_workbuddy_diagnostics("sid"), diagnostics)
        driver.client.windows_download.return_value = b'{"code": 10005, "msg": "", "data": null}'
        with self.assertRaisesRegex(E2EError, "WORKBUDDY_DIAGNOSTICS_DOWNLOAD_REJECTED"):
            driver._read_workbuddy_diagnostics("sid")

    def test_workbuddy_requires_explicit_full_access_and_controller_forwarding(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            driver = object.__new__(WorkBuddySandboxDriver)
            driver.client = Mock()
            driver._checked_job = Mock()
            driver.batch = root
            driver.staging = root / "staging"
            driver.task = {"input_root": "case"}
            driver.unit = {"model": "GLM-5.3", "timeout_override": 600, "template": "legacy-workbuddy", "harness": "workbuddy", "workbuddy_full_access": False}
            public = root / "case/execution"
            (public / "workspace").mkdir(parents=True)
            (public / "PROMPT.md").write_text("test prompt")

            capabilities = {"ui_fields": ["permission", "mode"], "products": ["workbuddy"],
                            "workbuddy_permission_forwarded": False}
            driver.client.checked.return_value = json.dumps(capabilities)
            with self.assertRaisesRegex(E2EError, "GENERAL_E2E_FULL_ACCESS_REQUIRED"):
                driver._prepare_runtime("sid")
            driver.client.upload.assert_not_called()

            driver.unit["workbuddy_full_access"] = True
            with self.assertRaisesRegex(E2EError, "WORKBUDDY_PERMISSION_NOT_SUPPORTED"):
                driver._prepare_runtime("sid")

            capabilities["workbuddy_permission_forwarded"] = True
            driver.unit["reasoning_effort"] = "adaptive-v2"
            capabilities["ui_fields"].append("reasoning")
            driver.client.checked.return_value = json.dumps(capabilities)
            with self.assertRaisesRegex(E2EError, "WORKBUDDY_CONTROLLER_REASONING_UNSUPPORTED"):
                driver._prepare_runtime("sid")
            capabilities["workbuddy_reasoning_forwarded"] = True
            driver.client.checked.return_value = json.dumps(capabilities)
            driver._prepare_runtime("sid")
            driver._upload("sid")
            request = json.loads((driver.staging / "metadata/run-request.json").read_text())
            self.assertEqual(request["product_config"]["ui"]["reasoning"], "adaptive-v2")
            del driver.unit["reasoning_effort"]
            driver.client.checked.return_value = json.dumps(capabilities)
            driver._prepare_runtime("sid")
            driver._upload("sid")
            request = json.loads((driver.staging / "metadata/run-request.json").read_text())
            self.assertEqual(request["product_config"]["ui"]["permission"], "full access")
            self.assertNotIn("mode", request["product_config"]["ui"])
            driver.ui_fields.update({"plan_mode", "ask_mode"})
            driver.unit["template"] = "winarena-pc-20261203-a"
            driver._upload("sid")
            request = json.loads((driver.staging / "metadata/run-request.json").read_text())
            self.assertEqual(request["product_config"]["ui"]["mode"], "日常办公")
            self.assertNotIn("plan_mode", request["product_config"]["ui"])
            self.assertNotIn("ask_mode", request["product_config"]["ui"])
            driver.unit["workbuddy_full_access"] = False
            driver.client.upload.reset_mock()
            with self.assertRaisesRegex(E2EError, "GENERAL_E2E_FULL_ACCESS_REQUIRED"):
                driver._upload("sid")
            driver.client.upload.assert_not_called()
            driver.unit["workbuddy_full_access"] = True
            driver.ui_fields.remove('permission')
            with self.assertRaisesRegex(E2EError, "GENERAL_E2E_FULL_ACCESS_UNVERIFIABLE"):
                driver._upload("sid")

    def test_cleanup_script_preserves_process_identity_and_quiet_observation(self):
        script = process_cleanup_script(r"C:\Windows\Temp\wcb-cleanup-attempt.json", GUEST_WORKSPACE)
        command = powershell(script)
        bootstrap = base64.b64decode(command.rsplit(" ", 1)[1]).decode("utf-16-le")
        compressed = bootstrap.split("FromBase64String('", 1)[1].split("'", 1)[0]
        self.assertEqual(gzip.decompress(base64.b64decode(compressed)).decode("utf-8"), script)
        self.assertIn("already_exited", script)
        self.assertLess(script.index("Save $proof"), script.index("Stop-Process"))
        self.assertIn("$targets=@($proof.before)+$additional", script)
        self.assertIn("CLEANUP_PROOF_IDENTITY_MISMATCH", script)
        self.assertIn("WORKSPACE_PROCESS_IDENTITY_UNAVAILABLE", script)

    def test_cleanup_only_ignores_missing_pid_after_cim_confirms_absence(self):
        script = process_cleanup_script("proof.json", GUEST_WORKSPACE, product="workbuddy")
        stop = script.index("Stop-Process -Id $p.pid -Force -ErrorAction Stop")
        self.assertLess(script.index("PROCESS_IDENTITY_CHANGED"), stop)
        self.assertIn(
            "if($_.FullyQualifiedErrorId -ne 'NoProcessFoundForGivenId,Microsoft.PowerShell.Commands.StopProcessCommand'){throw}",
            script[stop:],
        )
        self.assertIn(
            "$remaining=Get-CimInstance Win32_Process -Filter ('ProcessId='+$p.pid) -ErrorAction Stop;\n"
            "     if($remaining){throw}",
            script[stop:],
        )
        self.assertLess(script.index("if($remaining){throw}"), script.index("while($quiet.ElapsedMilliseconds -lt 5000)"))

    def test_cleanup_waits_only_for_original_processes_then_requires_quiescence(self):
        for product in ("chatgpt-desktop", "workbuddy", "qwenwork", "doubaowork"):
            with self.subTest(product=product):
                script = process_cleanup_script("proof.json", GUEST_WORKSPACE, product=product)
                self.assertIn("$ownedExitGraceMs=15000", script)
                self.assertIn("$_.pid -eq $sample.pid -and $_.created -eq $sample.created", script)
                self.assertIn("if($unexpected.Count -eq 0){$quiet.Reset();continue}", script)
                self.assertIn("if(-not $quiet.IsRunning){$quiet.Start()}", script)
                self.assertIn("quiet_observed_milliseconds=$quiet.ElapsedMilliseconds", script)
                self.assertIn("$quiet.ElapsedMilliseconds -ge 5000", script)
        self.assertIn("$ownedExitGraceMs=0", process_cleanup_script("proof.json", GUEST_WORKSPACE, product="astudio"))

    def test_windows_execute_preserves_explicit_argument_arrays(self):
        client = AgentCubeClient(AgentCubeConfig(user_id="test", auth_token="test"))
        self.addCleanup(client.close)
        response = Mock(status_code=200)
        response.json.return_value = {"code": 0, "data": {"returncode": 0}}
        client._request = Mock(return_value=response)
        args = ["powershell.exe", "-EncodedCommand", "A" * 8200]
        for command, shell in ((args, False), ("echo legacy", True)):
            self.assertEqual(client.windows_execute("session", command), {"returncode": 0})
            self.assertEqual(client._request.call_args.kwargs["json"], {"command": command, "shell": shell})

    def test_windows_missing_file_envelope_is_not_an_artifact(self):
        client = AgentCubeClient(AgentCubeConfig(user_id="test", auth_token="test"))
        response = Mock(status_code=200, headers={"Content-Type": "application/json; charset=utf-8"})
        response.json.return_value = {"code": 10005, "msg": "File not found", "data": None}
        client._request = Mock(return_value=response)
        with self.assertRaises(FileNotFoundError):
            client.windows_download("session", "missing.json")
        client.close()

    def test_native_binding_downloads_safe_rollout_filename(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = b'{"type":"test"}\n'
            path = NATIVE_ROOT + r"\rollout-test.jsonl"
            driver = object.__new__(AStudioSandboxDriver)
            driver.staging = Path(directory)
            driver.unit = {"model": "spark-x2.6", "reasoning_effort": "high"}
            driver.client = Mock()
            driver.client.windows_download.return_value = raw
            driver._inventory_native = Mock(return_value={path: {"Length": len(raw), "Sha256": hashlib.sha256(raw).hexdigest()}})
            with patch("src.e2e.backend.normalize_rollout", return_value={"verified": True}):
                local, binding = driver._bound_native("sid", {}, {}, {}, "prompt", "before-cleanup")
            self.assertEqual(local.read_bytes(), raw)
            self.assertTrue(binding["verified"])

    def test_wf50_binds_children_and_retains_only_verified_starts_on_timeout(self):
        with tempfile.TemporaryDirectory() as directory:
            driver = object.__new__(AStudioSandboxDriver)
            driver.staging = Path(directory)
            driver.unit = {"model": "spark-x2.6", "reasoning_effort": "high"}
            driver.task = {"task_id": "wf50_026", "dataset": {"id": "wf50-platform-v1"}}
            driver.key = "key"
            driver.store = Mock()
            driver.store.get.return_value = {"session_id": "sid", "attempt_id": "a1", "dispatch_armed_at": "earlier"}
            driver._cleanup_processes = Mock()
            driver._prompt_input = Mock(return_value=(b"prompt", {}))
            driver.client = Mock()
            files = {}
            for name, parent in (("child", "main"), ("main", None)):
                rows = [
                    {"type": "session_meta", "payload": {"id": name, "cwd": GUEST_WORKSPACE, "parent_thread_id": parent}},
                    {"type": "turn_context", "payload": {"cwd": GUEST_WORKSPACE, "turn_id": "turn"}},
                    {"type": "event_msg", "payload": {"type": "user_message", "message": "prompt"}},
                    {"type": "event_msg", "payload": {"type": "workflow_started", "run_id": "run-1"}},
                ]
                files[NATIVE_ROOT + rf"\rollout-{name}.jsonl"] = "\n".join(map(json.dumps, rows)).encode()
            driver.client.windows_download.side_effect = lambda sid, path: files[path]
            driver._inventory_native = Mock(return_value={
                path: {"Length": len(data), "Sha256": hashlib.sha256(data).hexdigest()} for path, data in files.items()})
            with patch.dict(os.environ, {"WCB_PUBLIC_ACCEPT_ASTUDIO_TITLE_ROLLOUTS": "0"}), \
                    patch("src.e2e.backend.normalize_rollout", return_value={"verified": True}) as normalized:
                main, binding = driver._bound_native("sid", {}, {}, driver.task, "prompt", "after-cleanup")
            self.assertEqual(normalized.call_count, 1)
            self.assertEqual(main.name, "rollout-main.jsonl")
            self.assertTrue(binding["workflow_capture"]["complete"])
            self.assertEqual(len(binding["workflow_capture"]["trajectories"]), 2)

            driver._prompt_input.return_value = (b"a different prompt", {})
            driver.salvage(include_workspace=False)
            metadata = driver.staging / "metadata/workflow-evidence.json"
            self.assertFalse(metadata.exists())
            driver._prompt_input.return_value = (b"prompt", {})
            self.assertTrue(driver.salvage(include_workspace=False)["complete"])
            receipt = json.loads(metadata.read_text())
            self.assertFalse(receipt["complete"])
            self.assertEqual(receipt["attempt_id"], "a1")
            self.assertEqual(receipt["main_thread_id"], "main")
            self.assertEqual(len(receipt["trajectories"]), 2)
            for log in receipt["trajectories"]:
                self.assertEqual(hashlib.sha256((driver.staging / log["path"]).read_bytes()).hexdigest(), log["sha256"])

    def test_native_binding_failure_keeps_parser_cause_in_public_error_and_diagnostics(self):
        for count, outcomes, reason in (
            (0, [], "NO_CHANGED_NATIVE_ROLLOUTS"),
            (1, [E2EError("NATIVE_MCP_INVOCATION_MISMATCH")], "NATIVE_MCP_INVOCATION_MISMATCH"),
            (2, [{"verified": True}, {"verified": True}], "MULTIPLE_MATCHING_NATIVE_ROLLOUTS"),
        ):
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as directory:
                raw = b'{"type":"test"}\n'
                driver = object.__new__(AStudioSandboxDriver)
                driver.staging = Path(directory)
                driver.unit = {"model": "spark-x2.6", "reasoning_effort": "high"}
                driver.client = Mock()
                driver.client.windows_download.return_value = raw
                driver._inventory_native = Mock(return_value={NATIVE_ROOT + rf"\rollout-{i}.jsonl": {
                    "Length": len(raw), "Sha256": hashlib.sha256(raw).hexdigest()} for i in range(count)})
                with patch("src.e2e.backend.normalize_rollout", side_effect=outcomes):
                    with self.assertRaisesRegex(E2EError, "TASK_NATIVE_BINDING_AMBIGUOUS: " + reason):
                        driver._bound_native("sid", {}, {}, {}, "prompt", "before-cleanup")
                diagnostic = json.loads((driver.staging / "metadata/native-binding-before-cleanup.json").read_text())
                self.assertEqual(diagnostic["changed_count"], count)
                self.assertEqual(diagnostic["reasons"], [reason])
                if count == 1:
                    self.assertEqual(diagnostic["failures"], [{"file": "rollout-0.jsonl", "error": reason}])
                    self.assertTrue((driver.staging / "native/before-cleanup/rollout-0.jsonl").is_file())

    def test_background_title_rollout_defaults_to_astudio(self):
        title = rollout_bytes(title_rollout_rows())
        aborted = rollout_bytes(interrupted_title_rows())
        stream_error = rollout_bytes(stream_error_title_rows())
        fenced_title = rollout_bytes(title_rollout_rows('```json\n{"title":"Example"}\n```'))
        flag = "WCB_PUBLIC_ACCEPT_ASTUDIO_TITLE_ROLLOUTS"
        for driver_type, setting, raw, accepted in (
            (AStudioSandboxDriver, None, title, True),
            (AStudioSandboxDriver, None, fenced_title, True),
            (AStudioSandboxDriver, "0", title, False),
            (AStudioSandboxDriver, "1", title, True),
            (AStudioSandboxDriver, "0", stream_error, False),
            (ScoringDriver, None, stream_error, False),
            (ScoringDriver, None, title, True),
            (ScoringDriver, None, rollout_bytes(empty_title_rows()), True),
            (ScoringDriver, None, aborted, True),
            (ScoringDriver, "0", aborted, False),
            (ScoringDriver, "0", title, False),
            (AStudioSandboxDriver, None, b'{"type":"unrelated"}\n', False),
            (ScoringDriver, None, b'{"type":"unrelated"}\n', False),
            (ChatGPTDesktopSandboxDriver, "1", title, False),
        ):
            with (self.subTest(driver=driver_type, setting=setting, valid_title=raw == title), patch.dict(os.environ),
                  tempfile.TemporaryDirectory() as directory):
                if setting is None:
                    os.environ.pop(flag, None)
                else:
                    os.environ[flag] = setting
                driver = object.__new__(driver_type)
                driver.staging = Path(directory)
                driver.unit = {"model": "test"}
                driver._native_model = Mock(return_value="test")
                driver.client = Mock()
                inputs = {
                    driver.native_root + r"\rollout-main.jsonl": b"main",
                    driver.native_root + r"\rollout-title.jsonl": raw,
                }
                driver._inventory_native = Mock(return_value={
                    path: {"Length": len(data), "Sha256": hashlib.sha256(data).hexdigest()}
                    for path, data in inputs.items()
                })
                driver.client.windows_download.side_effect = lambda sid, path: inputs[path]
                primary = {"session": {"session_id": "main-session", "turn_id": "main-turn"},
                           "events": [{"type": "assistant_message"}]}
                error = ("NATIVE_SINGLE_TASK_BINDING_AMBIGUOUS" if raw in (aborted, stream_error)
                         else "NATIVE_PROMPT_MISMATCH")
                with patch("src.e2e.backend.normalize_rollout", side_effect=[primary, E2EError(error)]):
                    if not accepted:
                        with self.assertRaisesRegex(E2EError, "ADDITIONAL_NATIVE_ROLLOUTS_NEED_BINDING"):
                            driver._bound_native("sid", {}, {}, {}, "prompt", "before-cleanup")
                        continue
                    native, binding = driver._bound_native("sid", {}, {}, {}, "prompt", "before-cleanup")
                self.assertEqual(native.read_bytes(), b"main")
                self.assertEqual(binding["events"], [{"type": "assistant_message"}])
                self.assertEqual(binding["background_title_rollouts"], [{
                    "file": "rollout-title.jsonl", "session_id": "title-session", "turn_id": "title-turn",
                    "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                }])
                self.assertEqual(native.with_name("rollout-title.jsonl").read_bytes(), raw)

    def test_only_scoring_can_bind_a_denied_title_skill_read_to_the_frozen_attempt(self):
        prompt = "Read desktop-scoring-tooling/score-general-e2e/SKILL.md for attempt A."
        raw = rollout_bytes(denied_title_rows(prompt))
        identity = {"task_id": "one", "attempt_id": "A"}
        for driver_type, attempt, accepted in (
            (ScoringDriver, "A", True), (ScoringDriver, "different", False),
            (AStudioSandboxDriver, "A", False),
        ):
            with (self.subTest(driver=driver_type, attempt=attempt), tempfile.TemporaryDirectory() as folder,
                  patch.dict(os.environ, {"WCB_PUBLIC_ACCEPT_ASTUDIO_TITLE_ROLLOUTS": "1"})):
                driver = object.__new__(driver_type)
                driver.staging = Path(folder)
                driver.unit = {"model": "test"}
                driver.task = {"skill_lock": {"name": "score-general-e2e", "task_id": "one",
                                              "attempt": attempt, "harness": "astudio"}}
                driver._native_model = Mock(return_value="test")
                driver.client = Mock()
                inputs = {driver.native_root + r"\main.jsonl": b"main", driver.native_root + r"\title.jsonl": raw}
                driver._inventory_native = Mock(return_value={
                    path: {"Length": len(data), "Sha256": hashlib.sha256(data).hexdigest()}
                    for path, data in inputs.items()})
                driver.client.windows_download.side_effect = lambda sid, path: inputs[path]
                primary = {"session": {"session_id": "primary", "turn_id": "turn"},
                           "events": [{"type": "assistant_message"}]}
                with patch("src.e2e.backend.normalize_rollout", side_effect=[primary, E2EError("NATIVE_PROMPT_MISMATCH")]):
                    if not accepted:
                        with self.assertRaisesRegex(E2EError, "ADDITIONAL_NATIVE_ROLLOUTS_NEED_BINDING"):
                            driver._bound_native("sid", {}, {}, identity, prompt, "before-cleanup")
                        continue
                    main, binding = driver._bound_native("sid", {}, {}, identity, prompt, "before-cleanup")
                self.assertEqual(binding["events"], [{"type": "assistant_message"}])
                self.assertEqual(main.with_name("title.jsonl").read_bytes(), raw)
                self.assertEqual(binding["background_title_rollouts"][0]["rejected_skill_read"], {
                    "call_id": "lookup", "call_line": 7, "result_line": 8, "package": "score-general-e2e"})

    def test_title_skill_exception_rejects_success_other_tools_and_unlinked_calls(self):
        prompt = "Read desktop-scoring-tooling/score-general-e2e/SKILL.md for attempt A."
        for change in ("success", "wrong-id", "tool", "package", "resource", "authority", "extra-argument",
                       "ambiguous-json", "prompt", "missing-result", "second-call", "reversed", "no-title"):
            rows = denied_title_rows(prompt)
            call, result = rows[6]["payload"], rows[7]["payload"]
            args = json.loads(call["arguments"])
            if change == "success":
                result["output"] = "the scoring skill contents"
            elif change == "wrong-id":
                result["call_id"] = "another-call"
            elif change == "tool":
                call["name"] = "shell"
            elif change in ("package", "resource", "authority", "extra-argument"):
                args[change] = "other"
                call["arguments"] = json.dumps(args)
            elif change == "ambiguous-json":
                call["arguments"] = '{"resource":"other",' + call["arguments"][1:]
            elif change == "prompt":
                rows = denied_title_rows(prompt + " another attempt")
            elif change == "missing-result":
                del rows[7]
            elif change == "second-call":
                rows[8:8] = rows[6:8]
            elif change == "reversed":
                rows[6:8] = rows[6:8][::-1]
            elif change == "no-title":
                del rows[8:10]
                rows[-1]["payload"]["last_agent_message"] = None
            with self.subTest(change=change):
                self.assertIsNone(astudio_title_rollout(rollout_bytes(rows), GUEST_WORKSPACE,
                    scoring_prompt=prompt, scoring_skill="score-general-e2e"))

    def test_interrupted_title_requires_bound_turn_and_only_metadata(self):
        for change in ("new-user", "wrong-turn", "tool", "both", "main", "reply", "no-marker"):
            rows = interrupted_title_rows()
            if change == "new-user":
                rows[-2]["payload"]["content"][0]["text"] = "An unrelated user request"
            elif change == "wrong-turn":
                rows[-1]["payload"]["turn_id"] = "other"
            elif change == "tool":
                rows.insert(-1, {"type": "response_item", "payload": {"type": "function_call"}})
            elif change == "both":
                rows.insert(-1, empty_title_rows()[-1])
            elif change == "main":
                rows[2]["payload"]["content"][0]["text"] = "Original scoring instructions"
            elif change == "reply":
                rows.insert(-1, title_rollout_rows()[-2])
            else:
                del rows[-2]
            with self.subTest(change=change):
                self.assertIsNone(astudio_title_rollout(rollout_bytes(rows), GUEST_WORKSPACE))

    def test_title_stream_error_must_end_an_identifiable_output_free_title_request(self):
        def bind(rows):
            return astudio_title_rollout(rollout_bytes(rows), GUEST_WORKSPACE,
                                         interrupted_only=True, execution_prompt="prompt")

        rows = stream_error_title_rows()
        self.assertEqual(bind(rows[:3] + rows[5:])["stream_error_line"], 8)
        rows.extend(rows[-2:])  # An additional retry, still no reply or terminal.
        self.assertEqual(bind(rows), {"session_id": "title-session", "turn_id": "title-turn",
                                      "interruption": "stream_error", "stream_error_line": 12})
        title = title_rollout_rows()
        for extra in (title[6], title[7], title[8], interrupted_title_rows()[-1],
                      {"type": "response_item", "payload": {"type": "function_call"}},
                      {"type": "response_item", "payload": {"type": "reasoning"}},
                      {"type": "event_msg", "payload": {"type": "agent_reasoning"}},
                      {"type": "event_msg", "payload": {"type": "error"}}):
            with self.subTest(extra=extra):
                rows = stream_error_title_rows()
                rows.insert(-1, extra)
                self.assertIsNone(bind(rows))
        for index, fields in (
            (0, {"base_instructions": {"text": "other"}}), (0, {"originator": "other"}),
            (1, {"turn_id": "other"}),
            (2, {"content": []}), (3, {"content": [{"type": "input_text", "text": "another task"}]}),
            (5, {"cwd": r"C:\other"}), (6, {"content": []}), (7, {"turn_id": "other"}),
            (-1, {"turn_id": "other"}), (-1, {"session_id": "other"}), (-1, {"message": ""}),
            (-1, {"last_agent_message": "partial output"}),
        ):
            with self.subTest(index=index, fields=fields):
                rows = stream_error_title_rows()
                rows[index]["payload"].update(fields)
                self.assertIsNone(bind(rows))
        rows = stream_error_title_rows()
        self.assertIsNone(bind(stream_error_title_rows("different task")))
        self.assertIsNone(bind(rows[:-1]))
        self.assertIsNone(bind(rows + [rows[-2]]))
        self.assertIsNone(bind(rows[:7] + [rows[-1]] + rows[7:]))
        self.assertIsNone(bind(rows[:7] + [rows[6]] + rows[7:]))
        unquoted = "You generate concise chat thread titles.\nprompt"
        rows[6]["payload"]["content"][0]["text"] = rows[7]["payload"]["message"] = unquoted
        self.assertIsNone(bind(rows))

    def test_scoring_title_wrapped_or_interrupted_after_reply_is_strictly_bound(self):
        prompt = "Read desktop-scoring-tooling/score-general-e2e/SKILL.md for attempt A."
        for interrupted in (False, True):
            reply = '{"title":"A short title"}'
            if not interrupted:
                reply = "<completion>\n" + reply + "\n</completion>"
            rows = title_rollout_rows(reply)
            question = "You generate concise chat thread titles.\nRules:\nReturn JSON.\n\nUser message:\n" + prompt
            rows[4]["payload"]["content"][0]["text"] = question
            rows[5]["payload"]["message"] = question
            if interrupted:
                rows[-1:] = interrupted_title_rows()[-2:]

            def bind(events, original=prompt):
                return astudio_title_rollout(rollout_bytes(events), GUEST_WORKSPACE, interrupted_only=interrupted,
                                             scoring_prompt=original, scoring_skill="score-general-e2e")

            self.assertEqual(bind(rows), {"session_id": "title-session", "turn_id": "title-turn"})
            self.assertIsNone(bind(rows, prompt + " other"))
            self.assertIsNone(bind(rows, None))
            self.assertIsNone(bind(rows[:6] + denied_title_rows(prompt)[6:8] + rows[6:]))
            for bad in ('{"title": "A", "score": 1}', '{"title":"A","title":"B"}', reply + " trailing"):
                corrupt = json.loads(json.dumps(rows))
                corrupt[6]["payload"]["message"] = bad
                corrupt[7]["payload"]["content"][0]["text"] = bad
                if not interrupted:
                    corrupt[-1]["payload"]["last_agent_message"] = bad
                self.assertIsNone(bind(corrupt))
            self.assertIsNone(bind(rows[:6] + rows[7:]))
            if interrupted:
                self.assertIsNone(bind(rows[:6] + rows[-2:-1] + rows[6:8] + rows[-1:]))

    def test_background_title_signature_rejects_tool_use_and_ambiguous_turns(self):
        original = title_rollout_rows()
        self.assertEqual(astudio_title_rollout(rollout_bytes(original), GUEST_WORKSPACE),
                         {"session_id": "title-session", "turn_id": "title-turn"})
        for change in ("missing-result", "unexpected-result", "assistant", "reply", "tool", "other-prompt"):
            with self.subTest(empty_title=change):
                rows = empty_title_rows()
                if change == "missing-result":
                    del rows[-1]["payload"]["last_agent_message"]
                elif change == "unexpected-result":
                    rows[-1]["payload"]["last_agent_message"] = "unverified"
                elif change == "assistant":
                    rows.insert(-1, original[7])
                elif change == "reply":
                    rows.insert(-1, original[6])
                elif change == "tool":
                    rows.insert(-1, {"type": "response_item", "payload": {"type": "function_call"}})
                else:
                    rows[5]["payload"]["message"] = "other"
                    rows[4]["payload"]["content"][0]["text"] = "other"
                self.assertIsNone(astudio_title_rollout(rollout_bytes(rows), GUEST_WORKSPACE))
        for change in ("tool", "forged-user-marker", "wrong-turn", "wrong-workspace", "no-terminal"):
            with self.subTest(change=change):
                rows = title_rollout_rows()
                if change == "tool":
                    rows.insert(6, {"type": "response_item", "payload": {"type": "function_call"}})
                elif change == "forged-user-marker":
                    rows[2]["payload"]["role"] = "user"
                elif change == "wrong-turn":
                    rows[-1]["payload"]["turn_id"] = "foreign-turn"
                elif change == "wrong-workspace":
                    rows[3]["payload"]["cwd"] = r"C:\unrelated"
                else:
                    rows.pop()
                self.assertIsNone(astudio_title_rollout(rollout_bytes(rows), GUEST_WORKSPACE))

        for response in (
            '标题如下\n```json\n{"title":"Example"}\n```',
            '```json\n{"title":"Example"}\n```\n额外文本',
            '```json\n{"title":"Example","extra":1}\n```',
            '```python\n{"title":"Example"}\n```',
        ):
            with self.subTest(response=response):
                self.assertIsNone(astudio_title_rollout(rollout_bytes(title_rollout_rows(response)), GUEST_WORKSPACE))

    def test_workbuddy_read_timeout_retries_once_and_only_for_transport_timeouts(self):
        driver = object.__new__(WorkBuddySandboxDriver)
        driver.stop, driver.checkpoint = Mock(), Mock()
        timeout = PlatformError("AGENTCUBE_REQUEST_TIMEOUT", uncertain=True)
        read = Mock(side_effect=[timeout, b"verified"])
        self.assertEqual(driver._read_evidence(read, 'sid'), b"verified")
        driver.checkpoint.assert_called_once()
        for error, count in [(timeout, 2), (PlatformError("ACCESS_DENIED"), 1)]:
            read = Mock(side_effect=error)
            with self.assertRaises(PlatformError):
                driver._read_evidence(read, 'sid')
            self.assertEqual(read.call_count, count)

    def test_workbuddy_lost_cleanup_reply_reads_same_attempt_without_repeating_command(self):
        proof = {"schema": "wildclawbench.agentcube-process-cleanup/v1", "phase": "completed",
                 "supported": True, "success": True, "platform": "win32", "after": [], "before": [],
                 "quiet_observed_milliseconds": 5000, "workspace": GUEST_WORKSPACE}
        for change in ({}, {"phase":"started"}, {"workspace":"other"}, {"quiet_observed_milliseconds":4999},
                       {"success":False}, {"after":[{"pid":8}]}, {"after":None}):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                driver = object.__new__(WorkBuddySandboxDriver)
                driver.staging, driver.key = Path(directory), "key"
                driver.store, driver.client = Mock(), Mock()
                driver.store.get.return_value = {"attempt_id":"attempt1", "session_id":"sid",
                                                 "process_cleanup_intent": {"at":"earlier"}}
                driver.client.windows_execute.side_effect = PlatformError("AGENTCUBE_REQUEST_TIMEOUT", uncertain=True)
                driver.client.windows_download.return_value = json.dumps({**proof, **change}).encode()
                if change:
                    with self.assertRaises(E2EError):
                        driver._cleanup_processes("sid")
                else:
                    self.assertEqual(driver._cleanup_processes("sid"), proof)
                    self.assertEqual(driver._cleanup_processes("sid"), proof)
                driver.client.windows_execute.assert_called_once()
                driver.client.windows_download.assert_called_once_with(
                    "sid", r"C:\Windows\Temp\wcb-cleanup-attempt1.json", timeout=15)

    def test_cleanup_discovery_can_resume_when_no_mutation_proof_exists(self):
        for driver_type in (AStudioSandboxDriver, ChatGPTDesktopSandboxDriver, WorkBuddySandboxDriver):
            with self.subTest(driver=driver_type), tempfile.TemporaryDirectory() as directory:
                driver = object.__new__(driver_type)
                driver.staging = Path(directory)
                driver.key = "key"
                driver.store = Mock()
                attempt = "exec-0123456789abcdef0123456789abcdef"
                driver.store.get.return_value = {"attempt_id": attempt, "process_cleanup_intent": {"at": "earlier"}}
                driver.client = Mock()
                driver.client.windows_download.side_effect = FileNotFoundError
                proof = {"schema": "wildclawbench.agentcube-process-cleanup/v1", "phase": "completed",
                         "supported": True, "success": True, "after": [], "before": [], "root_pid": None,
                         "disposition": "already_exited", "quiet_observed_milliseconds": 5000, "workspace": GUEST_WORKSPACE}
                driver.client.windows_execute.return_value = {"output": base64.b64encode(json.dumps(proof).encode()).decode()}
                self.assertEqual(driver._cleanup_processes("sid"), proof)
                command = driver.client.windows_execute.call_args.args[1]
                self.assertIsInstance(command, list)
                self.assertEqual(command[:-1], ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand"])
                self.assertLess(len(" ".join(command)), 32767)
                driver.client.windows_download.assert_not_called()

    def test_timeout_salvage_quiesces_agent_and_preserves_prior_live_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            driver = object.__new__(AStudioSandboxDriver)
            driver.staging = Path(directory)
            (driver.staging / "metadata").mkdir()
            old = driver.staging / "native/failure/old.jsonl"
            old.parent.mkdir(parents=True)
            old.write_bytes(b"prior live observation")
            driver.key = "key"
            driver.batch = Path(directory)
            driver.task = {"input_root": "input"}
            driver.store = Mock()
            driver.store.get.return_value = {"session_id": "sid", "dispatch_armed_at": "earlier", "native_before": {}}
            driver.client = Mock()
            raw = b'{"type":"partial"}\n'
            remote = NATIVE_ROOT + r"\rollout-timeout.jsonl"
            order = []
            driver._cleanup_processes = lambda sid: order.append("cleanup")
            def observe(sid):
                self.assertEqual(order, ["cleanup"])
                order.append("inventory")
                return {remote: {"Length": len(raw), "Sha256": hashlib.sha256(raw).hexdigest()}}
            driver._inventory_native = observe
            driver.client.windows_download.return_value = raw
            driver._checked_job = Mock()
            def download(sid, remote, name):
                target = driver.staging / name
                target.mkdir()
                if name == "failure-quiesced-collect":
                    (target / "manifest.json").write_text(json.dumps({"schema_version": 2, "files": []}))
            driver._download_tree = download
            result = driver.salvage()
            self.assertTrue(result["complete"])
            self.assertTrue(result["components"]["process_cleanup"])
            self.assertEqual(old.read_bytes(), b"prior live observation")
            self.assertEqual((driver.staging / "native/failure-quiesced/rollout-timeout.jsonl").read_bytes(), raw)
            self.assertEqual(driver._checked_job.call_args.args[0], "failure-quiesced-task-collect")
            self.assertIn("/logs/artifacts/failure-quiesced-collect", driver._checked_job.call_args.args[1])

    def test_uncertain_native_export_forces_a_separate_salvage_request_and_pins_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            driver = object.__new__(AStudioSandboxDriver)
            driver.staging = Path(directory)
            driver.client = Mock()
            original = {"schema_version": 2, "workspace": {"guest": "snapshot"}}
            metadata = driver.staging / "metadata"
            metadata.mkdir()
            path = metadata / "collect-request.json"
            path.write_text(json.dumps(original))
            job = "failure-quiesced-task-collect"
            row = {"dispatch_armed_at": "earlier", "wgui_profile": "native"}

            def command(**fields):
                return driver._failure_collect_command("sid", {**row, **fields}, job, "failure-quiesced-collect")

            legacy = command(wgui_profile="harbor")
            self.assertIn("/run/wgui/collect-request.json", legacy)
            result = {"task-run": {"result": {"exit_code": 0}}}
            self.assertEqual(command(jobs=result, report={"trajectory": {"status": "native_found"}}), legacy)
            driver.client.upload.assert_not_called()
            forced = command()
            self.assertIn("/run/wgui/failure-collect-request.json", forced)
            self.assertEqual(json.loads(driver.client.upload.call_args.args[-1]),
                             {**original, "native": "always", "evidence": True})
            self.assertEqual(json.loads(path.read_text()), original)
            for expected in (legacy, forced):
                self.assertEqual(command(jobs={job: {"command_sha256": digest(expected)}}), expected)
            driver.client.upload.assert_called_once()

    def test_salvage_keeps_vm_when_owned_process_cleanup_is_unverified(self):
        with tempfile.TemporaryDirectory() as directory:
            driver = object.__new__(AStudioSandboxDriver)
            driver.staging = Path(directory)
            (driver.staging / "metadata").mkdir()
            driver.key = "key"
            driver.store = Mock()
            driver.store.get.return_value = {"session_id": "sid", "dispatch_armed_at": "earlier"}
            driver._cleanup_processes = Mock(side_effect=E2EError("REMOTE_PROCESS_CLEANUP_UNVERIFIED"))
            driver._inventory_native = Mock()
            result = driver.salvage()
            self.assertFalse(result["complete"])
            self.assertFalse(result["components"]["process_cleanup"])
            driver._inventory_native.assert_not_called()

    def test_cli_timeout_override_wins_over_each_plan_unit(self):
        raw = {"units": [{"timeout_override": 100}, {"timeout_override": 200}], "timeout_override": 300}
        args = build_parser().parse_args(["run", "--workspace-root", "/tmp/work", "--plan", "/tmp/plan.json",
                                          "--timeout-override", "600", "--dry-run"])
        with patch("src.e2e.cli.read_json", return_value=raw), patch("src.e2e.preparation.prepare_batch") as prepare:
            prepare.side_effect = E2EError("PREPARATION_STOP")
            with self.assertRaisesRegex(E2EError, "PREPARATION_STOP"):
                _run(args)
        captured = prepare.call_args.args[2]
        self.assertEqual(captured["timeout_override"], 600)
        self.assertEqual([unit["timeout_override"] for unit in captured["units"]], [600, 600])

    def test_native_profile_is_negotiated_before_dispatch_and_pinned_for_resume(self):
        from src.e2e.backend import QwenWorkSandboxDriver, DoubaoWorkSandboxDriver
        from src.e2e.desktop_scoring import ChatGPTScoringDriver

        for cls in (AStudioSandboxDriver, WorkBuddySandboxDriver, QwenWorkSandboxDriver,
                    DoubaoWorkSandboxDriver, ChatGPTDesktopSandboxDriver, ScoringDriver, ChatGPTScoringDriver):
            with self.subTest(cls=cls.__name__):
                driver = object.__new__(cls)
                driver._health = Mock(return_value={"capabilities": ["prepare", "task-run-native-v1"]})
                self.assertEqual(driver._run_profile("sid", {}), "native")
                for capabilities in ([], ["native-evidence-v1"], ["prepare"], None, "task-run-native-v1"):
                    driver._health.return_value = {"capabilities": capabilities}
                    self.assertEqual(driver._run_profile("sid", {}), "harbor")
                driver._health.reset_mock()
                armed = {"dispatch_armed_at": "earlier"}
                self.assertEqual(driver._run_profile("sid", armed), "harbor")
                self.assertEqual(driver._run_profile("sid", {**armed, "wgui_profile": "native"}), "native")
                with self.assertRaisesRegex(E2EError, "CONTROLLER_RUN_PROFILE_INVALID"):
                    driver._run_profile("sid", {**armed, "wgui_profile": "invalid"})
                driver._health.assert_not_called()

    def test_controller_failure_never_falls_back_to_a_second_submission(self):
        for native in (True, False):
            with self.subTest(native=native), tempfile.TemporaryDirectory() as directory:
                driver = object.__new__(AStudioSandboxDriver)
                driver.staging = Path(directory)
                driver.preflight = Mock()
                driver.unit = {"timeout_override": 30}
                driver.key = "case"
                driver.store = Mock()
                driver.store.get.return_value = {}
                driver.config = AgentCubeConfig()
                driver._ensure_session = Mock(return_value="sid")
                driver._health = Mock(return_value={"capabilities": ["task-run-native-v1"] if native else []})
                driver._upload = Mock()
                driver._inventory_native = Mock(return_value={})
                driver._prompt_input = Mock(return_value=(b"prompt", {"changed": False}))
                driver._job = Mock(side_effect=E2EError("REMOTE_JOB_SUBMISSION_UNCONFIRMED"))
                driver.preprocess_recipe = None
                with patch("src.e2e.workspace_environment.prepare"), patch("src.e2e.windows_preprocess.apply_recipe"), \
                        patch("src.e2e.windows_preprocess.verify_remote_plugins"), \
                        patch("src.e2e.windows_preprocess.verify_prompt_plugins"), \
                        patch("src.e2e.client_identity.observe_advisory", return_value=None):
                    with self.assertRaisesRegex(E2EError, "SUBMISSION_UNCONFIRMED"):
                        driver.execute()
                profile = "native" if native else "harbor"
                self.assertIn(unittest.mock.call("case", "PREPARING", native_before={}, wgui_profile=profile),
                              driver.store.update.call_args_list)
                command = driver._task_run_command() + (" --profile native" if native else "")
                driver._job.assert_called_once_with("task-run", command, timeout=1830)

    def test_resume_observes_original_job_without_resetting_its_control_budget(self):
        driver = object.__new__(AStudioSandboxDriver)
        driver.key = "key"
        command = "original command"
        job = {"job_id": "original-job", "command_sha256": digest(command), "submission": "confirmed",
               "created_at": "2000-01-01T00:00:00+00:00"}
        row = {"session_id": "original-session", "phase": "RUNNING", "jobs": {"task-run": job}}
        driver.store = Mock()
        driver.store.get.return_value = row
        driver.client = Mock()
        driver.client.await_job.return_value = {"exit_code": 0, "stdout": "", "stderr": ""}
        driver.checkpoint = Mock()
        driver._phase = Mock()
        result = driver._job("task-run", command, timeout=600)
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(driver.client.await_job.call_args.kwargs["control_timeout"], 0)
        driver.client.submit_job.assert_not_called()

    def test_remote_archive_preserves_files_with_unix_epoch_timestamps(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            remote = root / "remote"
            remote.mkdir()
            (remote / "epoch.txt").write_bytes(b"original bytes")
            os.utime(remote / "epoch.txt", (0, 0))
            archive = root / "remote.zip"
            driver = object.__new__(AStudioSandboxDriver)
            driver.staging = root / "staging"
            driver.staging.mkdir()
            driver.client = Mock()

            def execute_archive(name, command, timeout):
                script = shlex.split(command)[2].replace(repr("/tmp/wcb-collect.zip"), repr(str(archive)))
                subprocess.run([sys.executable, "-c", script], check=True)

            driver._checked_job = execute_archive
            driver.client.download_to.side_effect = lambda sid, path, target: shutil.copyfile(archive, target)
            result = driver._download_tree("sid", str(remote), "collect")
            self.assertEqual((result / "epoch.txt").read_bytes(), b"original bytes")
            self.assertEqual(result.stat().st_mode & 0o222, 0)
            self.assertEqual((result / "epoch.txt").stat().st_mode & 0o222, 0)


if __name__ == "__main__":
    unittest.main()
