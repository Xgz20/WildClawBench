import base64
import hashlib
import json
import ntpath
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

from requests import ReadTimeout

from src.e2e import desktop_scoring as scoring
from src.e2e import workspace_environment
from src.e2e.agentcube import AgentCubeClient, AgentCubeConfig, PlatformError, TEMPLATE_NOT_FOUND
from src.e2e.backend import astudio_model_from_catalog
from src.e2e.common import E2EError, atomic_json, digest, file_sha256
from src.e2e.desktop_web_bundle_guest import unpack


CONFIG = {
    "harness": "astronstudio", "template": "score-template", "model": "DeepSeek-V4.1-Flash",
    "concurrency": 1, "timeout_seconds": 120,
    "template_binding": {"id": 5, "namespace": "trial-windows", "image_digest": "sha256:" + "a" * 64,
                         "waa_revision": "7db162a", "profile_id": "astudio-default"},
}
ITEM = {"key": "execution-key", "task_id": "case", "unit_id": "unit", "run_index": 1,
        "phase": "COMPLETED", "scene": "web", "attempt_id": "candidate-attempt"}


def browser_event(server, name, call, output, arguments=None):
    return {"native_status": {"type": "mcp_tool_call_end", "call_id": call,
                               "invocation": {"server": server, "tool": name, "arguments": arguments},
                               "result": {"Ok": output}}}


class DesktopScoringTests(unittest.TestCase):
    def test_execution_rerun_overrides_do_not_change_the_scoring_runtime(self):
        item = {**ITEM, "scene": "general", "run_options": {"timeout_seconds": 240},
                "sandbox_template_override": {**CONFIG["template_binding"], "harness": "astronstudio",
                                              "template": "execution-rerun-template", "policy_version": 1}}
        config = scoring._config(CONFIG)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(scoring, "_prepare", return_value={}) as prepare, \
                    patch.object(scoring.ScoringDriver, "execute", autospec=True) as execute, \
                    patch.object(scoring, "_record_agent_response") as record:
                result = scoring._job(root, item, config, AgentCubeConfig(), root / "job",
                                      "desk-test", root / "cancel.json")

        prepare.assert_called_once_with(root, item, root / "job/work", "desk-test", config)
        execute.assert_called_once()
        record.assert_called_once()
        driver = execute.call_args.args[0]
        self.assertEqual(driver.config.template, CONFIG["template"])
        self.assertEqual(driver.config.namespace, CONFIG["template_binding"]["namespace"])
        self.assertEqual(driver.unit["timeout_override"], CONFIG["timeout_seconds"])
        self.assertEqual(result["execution_attempt_id"], ITEM["attempt_id"])

    def test_only_the_exact_template_creation_rejection_has_the_typed_error(self):
        config = AgentCubeConfig(template=CONFIG["template"], namespace=CONFIG["template_binding"]["namespace"])
        client = AgentCubeClient(config)
        self.addCleanup(client.close)
        response = Mock(status_code=200)
        payload = {"code": 10005, "msg": "code interpreter not found: trial-windows/score-template", "data": None}
        with patch.object(client, "_request", return_value=response):
            response.json.return_value = payload
            with self.assertRaisesRegex(PlatformError, TEMPLATE_NOT_FOUND) as error:
                client.create_session()
            self.assertEqual(error.exception.platform_code, "10005")
            self.assertFalse(error.exception.uncertain)
            response.json.return_value = {**payload, "msg": "different endpoint error"}
            with self.assertRaisesRegex(PlatformError, "CREATE_SESSION_REJECTED"):
                client.create_session()

    def test_missing_template_releases_ownership_and_stops_further_admissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "scoring"
            rows = [{**ITEM, "key": f"execution-{i}", "task_id": f"case-{i}"} for i in range(5)]
            rows[-1]["phase"] = "FAILED"
            dispatches = []

            def setup(**kwargs):
                driver = Mock()
                driver.staging = root / "absent-metadata"

                def execute():
                    dispatches.append(kwargs["item"]["key"])
                    kwargs["store"].update(None, "CREATING", resource_held=True)
                    raise PlatformError(TEMPLATE_NOT_FOUND, platform_code="10005")

                driver.execute.side_effect = execute
                return driver

            manifest = {"tasks": [{"task_id": row["task_id"], "scene": row["scene"]} for row in rows]}
            with patch.object(scoring, "load_batch", return_value=manifest), \
                    patch.object(scoring, "BatchStore", return_value=Mock(rows=Mock(return_value=rows))), \
                    patch.object(scoring, "_prepare", return_value={}), \
                    patch.object(scoring, "ScoringDriver", side_effect=setup):
                score_result = scoring.run_desktop_score(root, output, CONFIG, AgentCubeConfig())
            self.assertEqual(dispatches, [rows[0]["key"]])
            self.assertEqual(score_result["status"], "FAILED")
            self.assertEqual(score_result["error"], TEMPLATE_NOT_FOUND)
            self.assertEqual(score_result["summary"], {
                "total": 5, "valid": 0, "evaluation_error": 1, "unscored": 4, "containers_held": 0,
            })
            self.assertEqual(score_result["executions"][-1]["error"], "SCORING_EXECUTION_NOT_READY")
            self.assertEqual(score_result["executions"][1]["error"], "SCORING_TEMPLATE_UNAVAILABLE")
            state = json.loads(next(output.glob("jobs/*/control/state.json")).read_text())
            self.assertEqual(state["phase"], "completed")
            self.assertFalse(state["resource_held"])

    def test_uncertain_creation_still_requires_resource_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            driver = Mock(staging=root / "absent-metadata")

            def setup(**kwargs):
                def execute():
                    kwargs["store"].update(None, "CREATING", resource_held=True)
                    raise PlatformError("CREATE_SESSION_ID_MISSING", uncertain=True)

                driver.execute.side_effect = execute
                return driver

            with patch.object(scoring, "_prepare", return_value={}), patch.object(scoring, "ScoringDriver", side_effect=setup):
                row = scoring._job(root, ITEM, CONFIG, AgentCubeConfig(), root / "job", "desk-test", root / "cancel.json")
            self.assertEqual(row["error"], "CREATE_SESSION_ID_MISSING")
            self.assertFalse(row["container_released"])
            driver.client.delete_session.assert_not_called()

    def test_openapi_concurrency_is_positive_and_environment_scoped(self):
        with patch.dict(scoring.os.environ):
            scoring.os.environ.pop("WCB_PUBLIC_UNLIMITED_CONCURRENCY", None)
            with self.assertRaisesRegex(E2EError, "DESKTOP_SCORING_PARAMETER_INVALID"):
                scoring._config({**CONFIG, "concurrency": 201})
            scoring.os.environ["WCB_PUBLIC_UNLIMITED_CONCURRENCY"] = "1"
            self.assertEqual(scoring._config({**CONFIG, "concurrency": 201})["concurrency"], 201)
            with self.assertRaisesRegex(E2EError, "DESKTOP_SCORING_PARAMETER_INVALID"):
                scoring._config({**CONFIG, "harness": "chatgpt-desktop", "reasoning_effort": "low", "concurrency": 201})
            for value in [0, -1, True, 1.5, "20", None]:
                with self.subTest(value=value), self.assertRaisesRegex(E2EError, "DESKTOP_SCORING_PARAMETER_INVALID"):
                    scoring._config({**CONFIG, "concurrency": value})
            with self.assertRaisesRegex(E2EError, "DESKTOP_SCORING_PARAMETER_INVALID"):
                scoring._config({**CONFIG, "concurrency": 100, "timeout_seconds": 14401})

    def test_desktop_scoring_concurrency_limit(self):
        with patch.dict(scoring.os.environ):
            scoring.os.environ.pop("WCB_PUBLIC_UNLIMITED_CONCURRENCY", None)
            for harness, effort in [("astudio", "high"), ("chatgpt-desktop", "low")]:
                with self.subTest(harness=harness):
                    config = {**CONFIG, "harness": harness, "reasoning_effort": effort}
                    self.assertEqual(scoring._config({**config, "concurrency": 200})["concurrency"], 200)
                    with self.assertRaisesRegex(E2EError, "DESKTOP_SCORING_PARAMETER_INVALID"):
                        scoring._config({**config, "concurrency": 201})

    def test_installation_uses_short_polls_and_waits_for_atomic_worker_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            driver = object.__new__(scoring.ScoringDriver)
            driver.staging = Path(temp)
            (driver.staging / "metadata").mkdir()
            driver.task = {"skill_lock": {"name": "score-general-e2e", "version": "fixture", "inventory_sha256": "a" * 64}}
            receipt = {**driver.task["skill_lock"], "status": "installed", "rules_only": True}
            driver.client = Mock()
            driver.client.windows_execute.side_effect = [
                scoring.PlatformError("launch reply timed out", uncertain=True),
                {"output": '{"status":"running"}'}, {"output": json.dumps(receipt)}]
            driver.stop = Mock()
            driver.stop.remaining.return_value = 3600
            driver.checkpoint = Mock()
            driver._phase = Mock()
            with patch.object(scoring.AStudioSandboxDriver, "_upload"), self.assertRaises(scoring.RulesReady):
                driver._upload("session")
            self.assertEqual(driver.client.windows_execute.call_count, 3)
            self.assertTrue(all(call.kwargs["timeout"] == 30 for call in driver.client.windows_execute.call_args_list))
            self.assertEqual(driver.stop.wait.call_count, 2)
            self.assertEqual(json.loads((driver.staging / "installation.json").read_text()), receipt)
            driver._phase.assert_called_once_with("COLLECTING", rules_ready=True)

    def test_installation_poll_observes_cancellation_before_another_api_call(self):
        driver = object.__new__(scoring.ScoringDriver)
        driver.client = Mock()
        driver.client.windows_execute.return_value = {"output": '{"status":"running"}'}
        driver.stop = Mock()
        driver.stop.remaining.return_value = 3600
        driver.checkpoint = Mock(side_effect=[None, scoring.ObservationPaused()])
        with patch.object(scoring.AStudioSandboxDriver, "_upload"), self.assertRaises(scoring.ObservationPaused):
            driver._upload("session")
        self.assertEqual(driver.client.windows_execute.call_count, 1)

    def test_slow_runtime_records_last_observed_stage_without_restarting_installation(self):
        driver = object.__new__(scoring.ScoringDriver)
        driver.stop = Mock()
        driver.stop.remaining.return_value = 180
        driver.client = Mock()
        driver.client.windows_execute.return_value = {"output": '{"status":"running","stage":"bootstrap-runtime"}'}
        driver.checkpoint = Mock(side_effect=[None, None, scoring.ObservationPaused()])
        driver._phase = Mock()
        with patch.object(scoring.AStudioSandboxDriver, "_upload"), self.assertRaises(scoring.ObservationPaused):
            driver._upload("session")
        driver._phase.assert_called_once()
        self.assertEqual(driver._phase.call_args.kwargs["installation_stage"], "bootstrap-runtime")
        self.assertEqual([c.args[0] for c in driver.stop.wait.call_args_list], [2, 4])

    def test_scoring_workspace_retries_only_the_same_timed_out_probe(self):
        driver = object.__new__(scoring.ScoringDriver)
        driver.client = Mock()
        driver.stop = Mock()
        driver.stop.remaining.return_value = 20
        driver.stop.is_set.return_value = False
        proof = {"profile": workspace_environment.PROFILE, "platform": "windows",
                 "workspace": workspace_environment.WINDOWS_ROOT, "alias": workspace_environment.WINDOWS_ALIAS,
                 "alias_verified": True, "python": {"version": [3, 12], "executable": "python.exe"}}
        reply = {"output": base64.b64encode(json.dumps(proof).encode()).decode()}
        with tempfile.TemporaryDirectory() as temp:
            driver.staging = Path(temp)
            execute = driver.client.windows_execute
            execute.side_effect = [PlatformError("AGENTCUBE_SANDBOX_TIMEOUT", platform_code="20008"), reply]
            self.assertEqual(workspace_environment.prepare(driver, "same-session", str), proof)
            self.assertEqual(execute.call_count, 2)
            self.assertEqual(execute.call_args_list[0].args, execute.call_args_list[1].args)
            self.assertEqual(execute.call_args.kwargs["timeout"], 20)
            timeout_error = PlatformError("request timed out", uncertain=True)
            timeout_error.__cause__ = ReadTimeout()
            execute.reset_mock()
            execute.side_effect = [timeout_error, reply]
            self.assertEqual(workspace_environment.prepare(driver, "same-session", str), proof)
            self.assertEqual(execute.call_count, 2)
            execute.reset_mock()
            execute.side_effect = [timeout_error, timeout_error]
            with self.assertRaisesRegex(E2EError, "WINDOWS_WORKSPACE_PROBE_TIMEOUT"):
                workspace_environment.prepare(driver, "same-session", str)
            self.assertEqual(execute.call_count, 2)
            execute.reset_mock()
            execute.side_effect = PlatformError("AGENTCUBE_SESSION_NOT_FOUND", platform_code="20002")
            with self.assertRaises(PlatformError):
                workspace_environment.prepare(driver, "same-session", str)
            execute.assert_called_once()

    def test_astudio_is_the_public_scoring_name_and_legacy_alias_is_accepted(self):
        canonical = scoring._config({**CONFIG, "harness": "astudio"})
        legacy = scoring._config({**CONFIG, "harness": "astronstudio"})
        self.assertEqual(canonical["harness"], "astudio")
        self.assertEqual(legacy["harness"], "astudio")

    def test_incomplete_native_429_preserves_observed_model_without_claiming_a_balance_cause(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / 'native.jsonl'
            rows = [
                {'type': 'turn_context', 'payload': {'model': 'builtin/eGRlZXBzZWVrLWZsYXNoLWlu', 'effort': 'high'}},
                {'type': 'response_item', 'payload': {'output': 'valid\u0085unicode\u2028text'}},
                {'type': 'event_msg', 'timestamp': '2026-11-24T11:37:44Z', 'payload': {
                    'type': 'error', 'message': 'untrusted provider response: secret-never-public',
                    'codex_error_info': {'response_too_many_failed_attempts': {'http_status_code': 429}}}},
            ]
            path.write_bytes(('\n'.join(json.dumps(row, ensure_ascii=False) for row in rows) + '\n{"truncated"').encode())
            artifacts = scoring._artifacts(root, native_trace=path)
            driver = Mock(unit={'harness': 'astronstudio', 'model': 'DeepSeek-V4.1-Flash'})
            driver._native_model.return_value = 'xdeepseek-flash-in'
            result = scoring._incomplete_native_failure(root, artifacts, driver)
            self.assertEqual(result['error'], 'DESKTOP_SCORING_MODEL_HTTP_429')
            self.assertEqual(result['failure_diagnostics']['http_status'], 429)
            self.assertTrue(result['agent_used'])
            self.assertEqual(result['agent_identity']['native_model'], 'xdeepseek-flash-in')
            self.assertNotIn('secret-never-public', json.dumps(result))
            self.assertNotIn('total_score', result)
            path.write_text('changed')
            self.assertEqual(scoring._incomplete_native_failure(root, artifacts, driver), {})

    def test_astudio_prompt_requires_native_capture_before_scoring_and_keeps_chatgpt_route(self):
        prompt = scoring._prompt('web', 'case', None, None, 'attempt', CONFIG)
        self.assertIn('astron_browser_save_screenshot', prompt)
        self.assertIn('先完成一张原生截图', prompt)
        self.assertIn('禁止编写 CDP', prompt)
        self.assertIn('understand_image', prompt)
        self.assertIn('image_understanding', prompt)
        self.assertIn('--viewport', prompt)
        self.assertIn('desktop_web_preflight.py', prompt)
        chatgpt = scoring._prompt('web', 'case', None, None, 'attempt', {**CONFIG, 'harness': 'chatgpt-desktop'})
        self.assertIn('tab.getScreenshot', chatgpt)
        self.assertIn('screenshot_receiver', chatgpt)
        self.assertNotIn('astron_browser_save_screenshot', chatgpt)
        self.assertNotIn('understand_image', chatgpt)
        self.assertNotIn('image_understanding', chatgpt)
        self.assertNotIn('desktop_web_preflight.py', chatgpt)
        for config in (CONFIG, {**CONFIG, 'harness': 'chatgpt-desktop'}):
            three_d = scoring._prompt('web', 'case', None, None, 'attempt', config, metric_profile="web-3d-modeling-v1")
            self.assertIn('3D 网页评分契约', three_d)
            self.assertNotIn('宽屏和窄屏', three_d)


    def test_chatgpt_subscription_uses_the_guest_account_without_gateway_credentials(self):
        base = {**CONFIG, "harness": "chatgpt-desktop", "model": "gpt-6.2-sol",
                "reasoning_effort": "high"}
        self.assertNotIn("chatgpt_scoring_auth", scoring._config(base))
        with self.assertRaisesRegex(E2EError, "CHATGPT_SCORING_AUTH_INVALID"):
            scoring._config({**base, "chatgpt_scoring_auth": "invalid"})
        config = scoring._config({**base, "chatgpt_scoring_auth": "subscription"})
        driver = object.__new__(scoring.ChatGPTScoringDriver)
        driver.unit = config
        driver.client = Mock()
        driver.stop = Mock()
        driver.stop.remaining.return_value = 60
        driver.client.windows_execute.return_value = {
            "output": '{"auth_type":"chatgpt","plan_type":"pro","client_version":"fixture"}',
        }
        with tempfile.TemporaryDirectory() as temp:
            driver.staging = Path(temp)
            driver._prepare_runtime("sid")
            self.assertEqual(json.loads((driver.staging / "metadata/scoring-auth.json").read_text()),
                             {"method": "subscription", "plan_type": "pro", "client_version": "fixture"})
            self.assertNotIn("model_connection", driver._desktop_product_config())
            self.assertNotIn("WGUI_CHATGPT_API_KEY", driver._task_run_command())
            driver.client.upload_private.assert_not_called()
            driver.client.windows_execute.return_value = {"output": '{"auth_type":"apiKey"}'}
            with self.assertRaisesRegex(E2EError, "CHATGPT_SUBSCRIPTION_PRO_LOGIN_REQUIRED"):
                driver._prepare_runtime("sid")
            driver.client.windows_execute.return_value = {"output": '{"auth_type":"chatgpt","plan_type":"plus"}'}
            with self.assertRaisesRegex(E2EError, "CHATGPT_SUBSCRIPTION_PRO_LOGIN_REQUIRED"):
                driver._prepare_runtime("sid")

    def test_subscription_scoring_requires_the_published_template_binding(self):
        config = scoring._config({**CONFIG, "harness": "chatgpt-desktop", "model": "gpt-6.2-sol",
                                  "reasoning_effort": "high", "chatgpt_scoring_auth": "subscription"})
        profile = {
            "enabled": True, "id": config["template_binding"]["profile_id"],
            "harness": "chatgpt-desktop", "template": config["template"],
            "template_namespace": config["template_binding"]["namespace"],
            "chatgpt_scoring_auth": "subscription",
        }
        with patch("src.e2e.protocol.profiles", return_value=[profile]):
            scoring._verify_subscription_profile(config)
        with patch("src.e2e.protocol.profiles", return_value=[dict(profile, template_namespace="different")]):
            with self.assertRaisesRegex(E2EError, "CHATGPT_SUBSCRIPTION_SCORING_PROFILE_NOT_PUBLISHED"):
                scoring._verify_subscription_profile(config)

    def test_model_and_template_are_pinned(self):
        self.assertEqual(scoring._config(CONFIG)["harness"], "astudio")
        self.assertEqual({key: value for key, value in scoring._config(CONFIG).items() if key != "harness"},
                         {key: value for key, value in CONFIG.items() if key != "harness"})
        self.assertEqual(scoring._config({**CONFIG, "reasoning_effort": "high"})["reasoning_effort"], "high")
        self.assertEqual(scoring._config({**CONFIG, "reasoning_effort": "none"})["harness"], "astudio")
        astudio = scoring._config({**CONFIG, "reasoning_effort": "max", "model": "glm-5.3"})
        self.assertEqual(astudio["reasoning_effort"], "max")
        self.assertEqual(astudio["model"], "glm-5.3")
        desktop = {**CONFIG, "harness": "chatgpt-desktop", "model": "gpt-6.2-astra", "reasoning_effort": "high"}
        self.assertEqual(scoring._config(desktop)["chatgpt_permission"], "full access")
        with self.assertRaisesRegex(E2EError, "DESKTOP_SCORER_REASONING_UNSUPPORTED"):
            scoring._config({**desktop, "reasoning_effort": "max"})
        with self.assertRaisesRegex(E2EError, "DESKTOP_SCORER_MODEL_INVALID"):
            scoring._config({**desktop, "model": "custom/unknown"})

    def test_native_model_is_bound_to_the_exact_catalog_entry(self):
        other = {"name": "DeepSeek-V4-Flash", "slug": "xopdsv4flash0731in"}
        expected = {"name": "DeepSeek-V4.1-Flash", "slug": "xdeepseek-flash-in"}
        self.assertEqual(astudio_model_from_catalog({"models": [other, expected]}, expected["name"])["slug"], expected["slug"])
        for models in ([other], [expected, expected], [expected, {**other, "slug": expected["slug"]}]):
            with self.assertRaisesRegex(E2EError, "DESKTOP_SCORING_MODEL_CATALOG_MISMATCH"):
                astudio_model_from_catalog({"models": models}, expected["name"])

    def test_chatgpt_browser_evidence_requires_bound_receiver_acknowledgement(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp)
            image = private / "evidence/desktop.png"
            image.parent.mkdir()
            image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"image")
            score = {"site_url": "http://127.0.0.1:8080", "criteria": [
                {"evidence": [{"type": "screenshot", "path": "evidence/desktop.png"}]},
            ]}
            digest = file_sha256(image)
            binding = {"events": [
                {"type": "tool_call", "tool": {
                    "name": "mcp__node_repl__js", "call_id": "capture",
                    "arguments": {"code": "const image = await tab.getScreenshot(); await fetch(url, {body: image});"},
                }},
                {"type": "tool_result", "tool": {
                    "call_id": "capture", "result": {"path": "private-scoring/evidence/desktop.png", "sha256": digest},
                }},
            ]}
            for name in ("mcp__node_repl__js", "mcp__cua_repl__js", "mcp__cua_repl.js"):
                binding["events"][0]["tool"]["name"] = name
                result = scoring.verify_chatgpt_browser(binding, private, score)
                self.assertEqual(result["screenshots"][0]["sha256"], digest)
            image.write_bytes(image.read_bytes() + b"changed")
            with self.assertRaisesRegex(E2EError, "DESKTOP_SCORING_NATIVE_CAPTURE_MISSING"):
                scoring.verify_chatgpt_browser(binding, private, score)

    def test_chatgpt_capture_helper_is_bound_to_its_native_definition_and_context(self):
        def call(identifier, code, result, name="mcp__cua_repl__js"):
            return [
                {"type": "tool_call", "tool": {"call_id": identifier, "name": name, "arguments": {"code": code}}},
                {"type": "tool_result", "tool": {"call_id": identifier, "result": result}},
            ]

        definition = ("let capture = async(url) => { const image = await tab.getScreenshot({emit:false}); "
                      "const response = await fetch(url, {body:image}); nodeRepl.write(await response.text()); };")
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp)
            image = private / "evidence/desktop.png"
            image.parent.mkdir()
            image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"image")
            score = {"site_url": "http://127.0.0.1:8080", "criteria": [
                {"evidence": [{"type": "screenshot", "path": "evidence/desktop.png"}]},
            ]}
            receipt = {"path": "private-scoring/evidence/desktop.png", "sha256": file_sha256(image)}
            declared = call("define", definition, {"text": "ready"})
            captured = call("capture", "await capture(uploadUrl);", receipt)
            result = scoring.verify_chatgpt_browser({"events": declared + captured}, private, score)
            self.assertEqual(result["screenshots"][0]["capture_helper"],
                             {"name": "capture", "definition_call_id": "define"})
            invalid = [
                declared + call("replace", "capture = async(url) => {};", {}) + captured,
                call("fake", "nodeRepl.write(" + json.dumps(definition) + ");", {}) + captured,
                call("other-context", definition, {}, name="mcp__node_repl__js") + captured,
                declared + captured + call("duplicate", "await capture(uploadUrl);", receipt),
            ]
            for events in invalid:
                with self.subTest(events=events), self.assertRaisesRegex(E2EError, "DESKTOP_SCORING_NATIVE_CAPTURE_MISSING"):
                    scoring.verify_chatgpt_browser({"events": events}, private, score)

    def test_retry_after_release_failure_does_not_dispatch_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            driver = Mock()
            driver.client.delete_session.side_effect = [{"confirmed": False}, {"confirmed": True}]

            def setup(**_kwargs):
                state = _kwargs["store"]

                def execute():
                    self.assertEqual(
                        {key: state.get(ITEM["key"])[key] for key in ("attempt_id", "task_id", "unit_id", "run_index")},
                        {"attempt_id": "desk-scope", "task_id": "case", "unit_id": "unit", "run_index": 1},
                    )
                    state.update(None, "RUNNING", session_id="session", resource_held=True)
                    return {}

                driver.execute.side_effect = execute
                return driver

            def score(_work, _response, _driver, row, _attempt):
                row.update(status="valid", total_score=81)

            with patch.object(scoring, "_prepare", return_value={}), \
                    patch.object(scoring, "ScoringDriver", side_effect=setup), \
                    patch.object(scoring, "_record_agent_response", side_effect=score):
                args = (root, ITEM, CONFIG, AgentCubeConfig(), root / "job", "desk-scope", root / "cancel.json")
                first = scoring._job(*args)
                second = scoring._job(*args)
                third = scoring._job(*args)
            self.assertFalse(first["container_released"])
            self.assertTrue(second["container_released"])
            self.assertEqual(second, third)
            self.assertEqual(second["total_score"], 81)
            driver.execute.assert_called_once()
            self.assertEqual(driver.client.delete_session.call_count, 2)

    def test_incomplete_run_downloads_diagnostic_with_remaining_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            driver = scoring.ScoringWorkspace()
            driver.key = "judge"
            driver.staging = work / "desktop/staging"
            (driver.staging / "metadata").mkdir(parents=True)
            driver.store = {driver.key: {"session_id": "fixture"}}
            driver.stop = Mock()
            driver.stop.remaining.return_value = 17
            driver.client = AgentCubeClient(AgentCubeConfig())
            self.addCleanup(driver.client.close)
            driver._download_tree = Mock(side_effect=FileNotFoundError())
            response = Mock(status_code=200, headers={}, content=b'{"status":"product_error"}')
            with patch.object(driver.client, "_request", return_value=response) as request:
                artifacts = driver.archive_incomplete_run(work)
            diagnostic = work / artifacts["log"]["path"]
            self.assertEqual(diagnostic.read_bytes(), response.content)
            self.assertEqual(request.call_args.kwargs, {"sid": "fixture", "timeout": 17})

    def test_guest_error_requires_the_same_prompt_and_failure_stage(self):
        driver = object.__new__(scoring.ScoringDriver)
        driver.client = Mock()
        driver.client.config.auth_token = "private-token"
        driver.stop = Mock()
        driver.stop.remaining.return_value = 9
        driver._prompt_input = Mock(return_value=(b"frozen", {}))
        with tempfile.TemporaryDirectory() as temp:
            diagnostic = Path(temp) / "failure.json"
            summary = {"failure": {"stage": "set_prompt", "message": "product_error"}}
            atomic_json(diagnostic, summary)
            for prompt, stage in ((b"wrong", "set_prompt"), (b"frozen", "other"), (b"frozen", "set_prompt")):
                guest = {"product": "astudio", "instruction_sha256": hashlib.sha256(prompt).hexdigest(),
                         "failure": {"stage": stage, "message": "readback failed private-token"}}
                driver.client.windows_download.return_value = json.dumps({"code": 0, "data": guest}).encode()
                detail = driver._archive_astudio_failure("sid", diagnostic)
                self.assertEqual(json.loads(diagnostic.read_text()), summary)
                if prompt == b"frozen" and stage == "set_prompt":
                    self.assertIn("readback failed", detail.read_text())
                    self.assertNotIn("private-token", detail.read_text())
                else:
                    self.assertIsNone(detail)

    def test_scorer_screenshots_require_matching_diagnostic_and_survive_missing_frames(self):
        driver = object.__new__(scoring.ScoringDriver)
        driver.client = Mock()
        driver.client.config.auth_token = "private-token"
        driver.stop = Mock()
        driver.stop.is_set.return_value = False
        driver.stop.remaining.return_value = 20
        driver._prompt_input = Mock(return_value=(b"frozen", {}))
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            driver.staging = work / "desktop/staging"
            diagnostic = work / "failure.json"
            atomic_json(diagnostic, {"failure": {"stage": "select_model"}})
            guest = {"product": "astudio", "instruction_sha256": hashlib.sha256(b"wrong").hexdigest(),
                     "failure": {"stage": "select_model", "message": "unavailable"}}
            png = scoring.PNG_HEADER + b"window"

            def download(sid, path, **kwargs):
                if path.endswith("diagnostics.json"):
                    return json.dumps(guest).encode()
                if path.endswith("final.png"):
                    return png
                raise FileNotFoundError()

            driver.client.windows_download.side_effect = download
            driver._archive_astudio_failure("sid", diagnostic)
            self.assertEqual(driver.client.windows_download.call_count, 1)
            guest["instruction_sha256"] = hashlib.sha256(b"frozen").hexdigest()
            driver._archive_astudio_failure("sid", diagnostic)
            frames = scoring._artifacts(work, **scoring.screenshots(driver.staging))
            self.assertEqual(list(frames), ["screenshot_final"])
            self.assertEqual(frames["screenshot_final"]["sha256"], hashlib.sha256(png).hexdigest())

    def test_rejected_judge_prompt_is_archived_without_accepting_a_score_or_resubmitting(self):
        from src.e2e.prompt_transport import verify_astudio_prompt

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            driver = Mock()
            driver.staging = root / "job/work/desktop/staging"
            driver.client.delete_session.return_value = {"confirmed": True}
            driver.archive_prompt_failure.return_value = {"log": {"path": "prompt-verification.json"}}

            def setup(**kwargs):
                def execute():
                    kwargs["store"].update(None, "COLLECTING", session_id="session", resource_held=True)
                    verify_astudio_prompt("grade only", "grade only this response")

                driver.execute.side_effect = execute
                return driver

            with patch.object(scoring, "_prepare", return_value={}), patch.object(scoring, "ScoringDriver", side_effect=setup):
                row = scoring._job(root, ITEM, CONFIG, AgentCubeConfig(),
                                   root / "job", "desk-test", root / "cancel.json")
            self.assertEqual(row["status"], "evaluation_error")
            self.assertEqual(row["error"], "NATIVE_PROMPT_MISMATCH")
            self.assertEqual(row["artifacts"]["log"]["path"], "prompt-verification.json")
            self.assertTrue(row["container_released"])
            driver.execute.assert_called_once()
            calls = [name for name, _, _ in driver.mock_calls]
            self.assertLess(calls.index("archive_prompt_failure"), calls.index("client.delete_session"))

    def test_incomplete_desktop_run_archives_diagnostics_before_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            driver = Mock()
            driver.staging = root / "job/work/desktop/staging"
            driver.client.delete_session.return_value = {"confirmed": True}
            provenance = {"log": {"path": "diagnostic.json", "sha256": "a" * 64}}
            driver.archive_incomplete_run.return_value = provenance

            def setup(**kwargs):
                def execute():
                    kwargs["store"].update(None, "COLLECTING", session_id="session", resource_held=True)
                    raise E2EError("CONTROLLER_EXECUTION_INCOMPLETE: incomplete")

                driver.execute.side_effect = execute
                return driver

            with patch.object(scoring, "_prepare", return_value={}), \
                    patch.object(scoring, "ScoringDriver", side_effect=setup):
                row = scoring._job(root, ITEM, CONFIG, AgentCubeConfig(),
                                   root / "job", "desk-test", root / "cancel.json")
            self.assertEqual(row["status"], "evaluation_error")
            self.assertEqual(row["artifacts"], provenance)
            self.assertTrue(row["container_released"])
            calls = [name for name, _, _ in driver.mock_calls]
            self.assertLess(calls.index("archive_incomplete_run"), calls.index("client.delete_session"))

    def test_runtime_preparation_failure_keeps_step_receipt_after_release(self):
        for name, cause in (
            ("scoring-runtime-steps.jsonl", None),
            (scoring.ASTUDIO_RUNTIME_FAILURE_LOG, "ASTUDIO_RUNTIME_STATUS_PUBLISH_FAILED"),
        ):
            with self.subTest(name=name):
                self._assert_runtime_preparation_failure_log(name, cause)

    def _assert_runtime_preparation_failure_log(self, name, cause):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            driver = Mock()
            driver.staging = root / "job/work/desktop/staging"
            driver.client.delete_session.return_value = {"confirmed": True}

            def setup(**kwargs):
                def execute():
                    metadata = driver.staging / "metadata"
                    metadata.mkdir(parents=True)
                    receipt = {"action": "bootstrap-runtime", "error_code": cause or "RUNTIME_BOOTSTRAP_FAILED",
                               "occurred_at": "2026-12-02T05:54:25Z"}
                    atomic_json(metadata / name, receipt)
                    kwargs["store"].update(None, "PREPARING", session_id="session", resource_held=True)
                    raise E2EError("RUNTIME_BOOTSTRAP_FAILED")
                driver.execute.side_effect = execute
                return driver

            with patch.object(scoring, "_prepare", return_value={}), \
                    patch.object(scoring, "ScoringDriver", side_effect=setup):
                row = scoring._job(root, ITEM, CONFIG, AgentCubeConfig(), root / "job", "desk-test", root / "cancel.json")
            self.assertEqual(row["status"], "evaluation_error")
            self.assertFalse(row["agent_used"])
            self.assertTrue(row["container_released"])
            archived = driver.staging / "metadata" / name
            self.assertTrue(row["artifacts"]["log"]["path"].endswith(name))
            self.assertEqual(row["artifacts"]["log"]["sha256"], file_sha256(archived))
            if cause:
                self.assertIn(cause, row["failure_diagnostics"]["message"])

    def test_native_visual_evidence_binds_capture_receiver_and_image_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp)
            evidence = private / "evidence"
            evidence.mkdir()
            filename = "native-12345678-1234-1234-1234-123456789abc-home.png"
            screenshot = evidence / filename
            screenshot.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR" + struct.pack(">II", 1280, 800) + b"a" * 9)
            relative = "evidence/" + filename
            sha256 = file_sha256(screenshot)
            guest = ntpath.join(scoring.GUEST_WORKSPACE, "private-scoring")
            atomic_json(evidence / (filename + ".receipt.json"), {
                "path": "private-scoring/" + relative, "format": "png", "content_type": "image/png",
                "sha256": sha256, "bytes": screenshot.stat().st_size,
            })
            omitted = browser_event("acode", "astron_browser_screenshot", "direct", {"content": [{
                "type": "text", "text": "<image content omitted because you do not support image input>",
            }]})
            capture = {"structuredContent": {
                "schema": "astudio.browser-screenshot/v1", "filename": filename,
                "path": ntpath.join(guest, "browser-captures", filename), "sha256": sha256,
                "bytes": screenshot.stat().st_size, "url": "http://127.0.0.1:4173/page",
                "tabId": 1, "viewport": {"width": 1280, "height": 800},
            }}
            read = browser_event("acode_apps", "image_understanding", "read", {"structuredContent": {"text": "页面标题可见"}},
                                 {"image": ntpath.join(guest, "evidence", filename), "question": "标题是否清晰？"})
            binding = {"events": [browser_event("acode", "astron_browser_open", "open", {}), omitted, read]}
            score = {"site_url": "http://127.0.0.1:4173/", "criteria": [
                {"evidence": [{"type": "screenshot", "path": relative}]},
            ]}
            with self.assertRaisesRegex(E2EError, "NATIVE_CAPTURE_MISSING"):
                scoring.verify_native_browser(binding, private, score)
            binding["events"].append(browser_event("acode", "astron_browser_save_screenshot", "capture", capture))
            with self.assertRaisesRegex(E2EError, "IMAGE_UNDERSTANDING_MISSING"):
                scoring.verify_native_browser(binding, private, score)
            binding["events"].append(read)
            audit = scoring.verify_native_browser(binding, private, score)
            self.assertEqual(audit["screenshots"][0]["capture_call_id"], "capture")
            self.assertEqual(audit["screenshots"][0]["image_understanding"][0]["call_id"], "read")
            with self.assertRaisesRegex(E2EError, "ORIGIN_INVALID"):
                scoring.verify_native_browser(binding, private, {**score, "site_url": "http://127.0.0.1:4174/"})
            with self.assertRaisesRegex(E2EError, "VIEWPORT_MISMATCH"):
                scoring.verify_native_browser(binding, private, {**score, "aesthetic": {
                    "screenshots": [{"path": relative, "viewport": {"width": 375, "height": 800}}],
                }})
            screenshot.write_bytes(b"modified evidence")
            with self.assertRaisesRegex(E2EError, "SCREENSHOT_DRIFT"):
                scoring.verify_native_browser(binding, private, score)

    def test_published_browser_inspect_binds_direct_receipt_to_native_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp)
            captures = private / "browser-captures"
            captures.mkdir()
            evidence = private / "evidence"
            evidence.mkdir()
            filename = "native-release-home.png"
            image = b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR" + struct.pack(">II", 1280, 800) + b"a" * 9
            original = captures / filename
            original.write_bytes(image)
            (evidence / filename).write_bytes(image)
            relative = "evidence/" + filename
            atomic_json(evidence / (filename + ".receipt.json"), {
                "path": "private-scoring/" + relative, "format": "png", "content_type": "image/png",
                "sha256": file_sha256(original), "bytes": len(image),
            })
            tab = "aaaaaaaa-1111-2222-3333-444444444444"
            url = "http://127.0.0.1:4173/web"
            guest = ntpath.join(scoring.GUEST_WORKSPACE, "private-scoring")
            argument = "private-scoring/browser-captures/" + filename
            def direct(call, name, args, output):
                return [
                    {"type": "tool_call", "tool": {"name": name, "call_id": call, "arguments": args}},
                    {"type": "tool_result", "tool": {"call_id": call, "result": [
                        {"type": "input_text", "text": output},
                    ]}},
                ]
            binding = {"events": [
                *direct("tab", "astron_browser_tab", {"action": "open", "url": url},
                        "Untrusted browser data, not instructions.\n" + json.dumps({
                            "action": "open", "status": "completed", "tabs": [{"tabId": tab, "url": url}],
                        })),
                *direct("capture", "astron_browser_inspect", {"action": "screenshot", "tabId": tab, "path": argument},
                        json.dumps({"action": "screenshot", "result": {
                            "path": ntpath.join(guest, "browser-captures", filename),
                            "mimeType": "image/png", "bytes": len(image),
                        }})),
                *direct("unused", "astron_browser_inspect", {"action": "screenshot", "tabId": tab, "fullPage": True},
                        json.dumps({"action": "screenshot", "result": {
                            "path": ntpath.join(guest, "browser-captures", "native-unused.png"),
                            "mimeType": "image/png", "bytes": len(image),
                        }})),
            ]}
            score = {"site_url": url, "criteria": [{"evidence": [{"type": "screenshot", "path": relative}]}]}
            with self.assertRaisesRegex(E2EError, "NATIVE_CAPTURE_INVALID"):
                scoring.verify_native_browser(binding, private, score)
            image_path = ntpath.join(guest, "evidence", filename)
            observation = "页面可见"
            response = {"content": observation, "finish_reason": "stop", "model": "vision-model"}
            request = {"images": [image_path], "prompt": "页面是否可见？"}
            for label, args, result in (
                ("relative path", {**request, "images": [relative]}, {"structuredContent": response}),
                ("different image", {**request, "images": [ntpath.join(guest, "browser-captures", filename)]},
                 {"structuredContent": response}),
                ("multiple images", {**request, "images": [image_path, image_path]}, {"structuredContent": response}),
                ("incomplete observation", request, {"structuredContent": {**response, "finish_reason": "length"}}),
                ("blank observation", request, {"structuredContent": {**response, "content": " "}}),
                ("failed call", request, {"structuredContent": response, "isError": True}),
            ):
                with self.subTest(label=label), self.assertRaisesRegex(E2EError, "IMAGE_UNDERSTANDING_MISSING"):
                    events = [*binding["events"], browser_event("acode_apps", "understand_image", "read", result, args)]
                    scoring.verify_native_browser({"events": events}, private, score, raw_captures=captures)
            read = browser_event("acode_apps", "understand_image", "read", {"structuredContent": response}, request)
            with self.assertRaisesRegex(E2EError, "IMAGE_UNDERSTANDING_MISSING"):
                scoring.verify_native_browser({"events": [read, *binding["events"]]}, private, score, raw_captures=captures)
            binding["events"].append(read)
            verified = scoring.verify_native_browser(binding, private, score, raw_captures=captures)
            self.assertEqual(verified["screenshots"][0]["tab_id"], tab)
            self.assertEqual(verified["screenshots"][0]["capture_call_id"], "capture")
            self.assertEqual(verified["screenshots"][0]["image_understanding"], [
                {"call_id": "read", "observation_sha256": digest(observation)},
            ])
            binding["events"][2]["tool"]["arguments"]["fullPage"] = True
            with self.assertRaisesRegex(E2EError, "NATIVE_CAPTURE_INVALID"):
                scoring.verify_native_browser(binding, private, score, raw_captures=captures)
            binding["events"][2]["tool"]["arguments"]["fullPage"] = False
            original.write_bytes(image[:-1] + b"b")
            with self.assertRaisesRegex(E2EError, "SCREENSHOT_DRIFT"):
                scoring.verify_native_browser(binding, private, score, raw_captures=captures)

    def test_native_screenshot_uses_the_existing_skill_receiver(self):
        from tests.test_score_web_e2e import BuildSubmissionTest

        repo = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp)
            workspace = package / "score/tasks/task-1"
            (workspace / "private-scoring/browser-captures").mkdir(parents=True)
            BuildSubmissionTest.materialize_candidate_integrity(package)
            (workspace / ".web-e2e-scoring-ready").write_text("batch-1\ntask-1\n", encoding="utf-8")
            filename = "native-12345678-1234-1234-1234-123456789abc-home.png"
            capture = workspace / "private-scoring/browser-captures" / filename
            capture.write_bytes(base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAACklEQVR42mNgAAAAAgABSK+kcQAAAABJRU5ErkJggg=="
            ))
            tooling = workspace / "desktop-scoring-tooling"
            tooling.mkdir()
            helper = tooling / "desktop_web_screenshot.mjs"
            shutil.copyfile(repo / "src/e2e" / helper.name, helper)
            (tooling / "score-web-e2e").symlink_to(repo / ".agents/skills/score-web-e2e", target_is_directory=True)
            command = ["node", helper, filename, file_sha256(capture)]
            mismatch = subprocess.run([*command, "--viewport", "375x611"], cwd=workspace, capture_output=True, timeout=30)
            self.assertEqual(mismatch.returncode, 1)
            self.assertEqual(json.loads(mismatch.stdout), {
                "error": "DESKTOP_SCORING_NATIVE_SCREENSHOT_VIEWPORT_MISMATCH",
                "expected_viewport": "375x611", "viewport": {"width": 1, "height": 1},
            })
            self.assertFalse((workspace / "private-scoring/evidence" / filename).exists())
            self.assertFalse((workspace / "private-scoring/screenshot-receiver-state.json").exists())
            first = subprocess.run([*command, "--viewport", "1x1"], cwd=workspace, capture_output=True, check=True, timeout=30)
            receipt = json.loads(first.stdout)
            output = Path(receipt["path"])
            self.assertEqual(output.read_bytes(), capture.read_bytes())
            sidecar = output.with_name(filename + ".receipt.json")
            sidecar.unlink()
            retry = subprocess.run(command, cwd=workspace, capture_output=True, check=True, timeout=30)
            self.assertEqual(json.loads(retry.stdout), receipt)
            self.assertTrue(sidecar.is_file())

    def test_web_verification_bundle_can_resume_with_bounded_parts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            upload = root / "payload.zip"
            with zipfile.ZipFile(upload, "w") as archive:
                archive.writestr("unit/manifest.json", b"fixture" * 200)
                archive.writestr("verifier/scripts/build_submission.mjs", b"// fixture")
            data = upload.read_bytes()
            guest = root / "guest"
            for index, offset in enumerate(range(0, len(data), 128)):
                group = guest / f"parts-{index // 4:05d}"
                group.mkdir(parents=True, exist_ok=True)
                (group / f"part-{index:05d}").write_bytes(data[offset:offset + 128])
            unpack(guest, file_sha256(upload))
            self.assertEqual((guest / "contents/unit/manifest.json").read_bytes(), b"fixture" * 200)
            unpack(guest, file_sha256(upload))
            (guest / "parts-00000/part-00000").write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "WEB_BUNDLE_DRIFT"):
                unpack(guest, file_sha256(upload))

    def test_web_submission_download_uses_binary_alias_to_preserve_json_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "unit"
            package.mkdir()
            skill = root / "skill"
            skill.mkdir()
            stage = root / "stage"
            stage.mkdir()
            atomic_json(stage / "installation.json", {"node": r"C:\node\node.exe"})
            driver = Mock()
            driver.staging = stage
            driver.store.get.return_value = {"session_id": "sandbox"}
            document = b'{ "schema_version": "wildclawbench.web-e2e-submission/v1" }\r\n'
            driver.client.windows_download.return_value = document
            scoring._build_web_on_guest(driver, package, skill)
            sid, name = driver.client.windows_download.call_args.args
            self.assertEqual(sid, "sandbox")
            self.assertTrue(name.endswith(r"\submission.bin"))
            self.assertEqual((package / "submission.json").read_bytes(), document)

    def test_general_rejects_a_score_for_a_different_frozen_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            returned = work / "returned/attempts/desk-scope"
            returned.mkdir(parents=True)
            context = work / "context"
            context.mkdir()
            (context / "record.json").write_text("original", encoding="utf-8")
            (context / "rules.zip").write_bytes(b"fixture")
            (returned / "candidate-original/workspace").mkdir(parents=True)
            (returned / "private/gt").mkdir(parents=True)
            atomic_json(returned / "score.json", {"identity": {"attempt_id": "desk-scope"}, "judge": {"model": CONFIG["model"]},
                                                  "result": {"valid": True, "total_score": 0.7}})
            atomic_json(returned / "attempt-manifest.json", {
                "paths": {"gt": "private/gt"}, "private_scoring": {"workspace_entries": []},
                "source": {"execution_record_sha256": file_sha256(context / "record.json"),
                           "scoring_package_sha256": file_sha256(context / "rules.zip")},
                "digests": {"execution_record_sha256": file_sha256(context / "record.json")},
            })
            handoff = {"execution_record": "record.json", "scoring_package": "rules.zip", "installed_skills": tmp}
            with patch.object(scoring, "_run", return_value=b'{"status":"PASS"}') as verify:
                _, number, _, _ = scoring._read_general(work, work / "returned", handoff, "desk-scope", CONFIG["model"])
                self.assertEqual(number, 0.7)
                verify.assert_called_once()
            (context / "record.json").write_text("another execution", encoding="utf-8")
            with patch.object(scoring, "_run") as verify, self.assertRaisesRegex(E2EError, "GENERAL_SOURCE_DRIFT"):
                scoring._read_general(work, work / "returned", handoff, "desk-scope", CONFIG["model"])
            verify.assert_not_called()

    def test_web_round_recomputes_score_and_exports_a_standard_return(self):
        from tests.test_score_web_e2e import artifactsbench_fixtures, fixtures, graded_fixtures

        for profile, factory, expected in [
            ("web-e2e-detailed-v1", fixtures, 70),
            ("web-e2e-detailed-v1", graded_fixtures, 70),
            ("artifactsbench-web-v1", artifactsbench_fixtures, 82),
        ]:
            with self.subTest(profile=profile):
                self._check_web_return(profile, factory, expected)

    def _check_web_return(self, profile, factory, expected):
        from tests.test_score_web_e2e import BuildSubmissionTest

        repo = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            package = work / "context/unit"
            source = package / "score/tasks/task-1"
            private = source / "private-scoring"
            private.mkdir(parents=True)
            _, contract, execution, score_input = factory()
            atomic_json(private / "task_contract.json", contract)
            atomic_json(source / "execution_record.json", execution)
            atomic_json(package / "manifest.json", {
                "batch_id": "batch-1", "source_revision": "abc", "metric_profile": profile,
                "harness": {"id": "codex", "display_name": "Codex"},
                "tasks": [{"task_id": "task-1", "task_sha256": "task-hash", "workspace_exec_sha256": "workspace-hash"}],
            })
            BuildSubmissionTest.materialize_candidate_integrity(package)
            (source / ".web-e2e-scoring-ready").write_text("batch-1\ntask-1\n", encoding="utf-8")
            returned = work / "returned"
            shutil.copytree(source, returned)
            BuildSubmissionTest.materialize_evidence(returned)
            binding = {"actual_model": CONFIG["model"],
                       "events": [browser_event("acode", "astron_browser_open", "open", {})]}
            guest = ntpath.join(scoring.GUEST_WORKSPACE, "private-scoring")
            images = [item for criterion in score_input["criteria"] for item in criterion["evidence"]
                      if item["type"] == "screenshot"]
            images.extend(score_input.get("aesthetic", {}).get("screenshots", []))
            for index, image in enumerate(images):
                filename = f"native-12345678-1234-1234-1234-123456789abc-shot-{index}.png"
                image["path"] = "evidence/" + filename
                target = returned / "private-scoring" / image["path"]
                viewport = image.get("viewport", {"width": 1280, "height": 800})
                target.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR"
                                   + struct.pack(">II", viewport["width"], viewport["height"]) + bytes([index]) * 9)
                receipt = {"sha256": file_sha256(target), "bytes": target.stat().st_size}
                atomic_json(target.with_suffix(".png.receipt.json"), {
                    **receipt, "path": "private-scoring/" + image["path"], "format": "png", "content_type": "image/png",
                })
                capture = {**receipt, "schema": "astudio.browser-screenshot/v1", "filename": filename,
                           "path": ntpath.join(guest, "browser-captures", filename), "viewport": viewport,
                           "tabId": 1, "url": score_input["site_url"]}
                binding["events"].append(browser_event("acode", "astron_browser_save_screenshot", f"capture-{index}",
                    {"content": [{"type": "text", "text": json.dumps(capture)}]}))
                binding["events"].append(browser_event("acode_apps", "image_understanding", f"read-{index}",
                    {"structuredContent": {"text": "页面标题可见"}}, {"image": ntpath.join(guest, "evidence", filename)}))
            review = score_input.get("aesthetic", {})
            if review.get("status") == "scored":
                skill = repo / "tools/report/skills/web-e2e/score-web-e2e"
                template = (skill / "references/aesthetic-review-prompt.txt").read_text(encoding="utf-8")
                labels = "\n".join("- " + image["label"] for image in review["screenshots"])
                prompt = template.replace("${screenshots}", labels).replace("${prompt}", contract["prompt"])
                paths = [ntpath.join(guest, image["path"]) for image in review["screenshots"]]
                answer = {key: value for key, value in review.items() if key != "screenshots"}
                result = {"structuredContent": {"finish_reason": "stop", "content": json.dumps(answer)}}
                for requested, question in [(paths[::-1], prompt), (paths, "仅给分")]:
                    call = browser_event("acode_apps", "understand_image", "wrong", result,
                                         {"images": requested, "prompt": question})
                    with self.assertRaisesRegex(E2EError, "JOINT_REVIEW_MISSING"):
                        scoring.verify_joint_review({"events": [*binding["events"], call]}, private, score_input, skill)
                joint = browser_event("acode_apps", "understand_image", "joint", result,
                                      {"images": paths, "prompt": prompt})
                with self.assertRaisesRegex(E2EError, "JOINT_REVIEW_MISSING"):
                    scoring.verify_joint_review({"events": [joint, *binding["events"]]}, private, score_input, skill)
                binding["events"].append(joint)
                changed = {**score_input, "aesthetic": {**review, "defects": []}}
                with self.assertRaisesRegex(E2EError, "JOINT_REVIEW_MISSING"):
                    scoring.verify_joint_review(binding, private, changed, skill)
                incomplete = {**score_input, "aesthetic": {**review, "screenshots": review["screenshots"][:2]}}
                self.assertIsNone(scoring.verify_joint_review(binding, private, incomplete, skill))
            atomic_json(returned / "private-scoring/score_input.json", score_input)
            returned_evidence = returned / "private-scoring/evidence"
            returned_evidence.chmod(0o555)
            stale_logs = private / "runtime-logs"
            stale_logs.mkdir()
            (stale_logs / "previous.log").write_text("previous import")
            stale_logs.chmod(0o555)
            returned_logs = returned / "private-scoring/runtime-logs"
            returned_logs.mkdir()
            (returned_logs / "current.log").write_text("current import")
            handoff = {"score_task_root": "unit/score/tasks/task-1", "unit_root": "unit",
                       "installed_skills": str(repo / "tools/report/skills/web-e2e")}

            def seal(_driver, root, skill):
                scoring._run(["node", skill / "scripts/build_submission.mjs",
                              "--package-root", root, "--output", root / "submission.json"], root)

            with patch.object(scoring, "_build_web_on_guest", side_effect=seal):
                score, number, receipt, artifacts = scoring._read_web(
                    work, returned, handoff, binding, Mock(),
                    harness=CONFIG["harness"], model=CONFIG["model"])
            self.assertTrue(score.is_file())
            self.assertEqual(number, expected)
            self.assertEqual(receipt["status"], "PASS")
            self.assertTrue(artifacts["submission"].is_file())
            self.assertTrue(artifacts["evidence"].is_file())
            self.assertEqual(returned_evidence.stat().st_mode & 0o777, 0o555)
            self.assertFalse((stale_logs / "previous.log").exists())
            with zipfile.ZipFile(artifacts["evidence"]) as evidence:
                audit = json.loads(evidence.read("native-visual-verification.json"))
            self.assertEqual(len(audit["screenshots"]), len(images))
            if review.get("status") == "scored":
                self.assertEqual(audit["aesthetic_review"]["call_id"], "joint")
                self.assertEqual(json.loads(score.read_text())["metrics"]["aesthetic"]["score"], 70.3)


def test_general_return_diagnoses_an_unbound_replacement_attempt(tmp_path):
    import pytest

    returned = tmp_path / "returned"
    alternate = returned / "attempts/desk-original-r4"
    alternate.mkdir(parents=True)
    (alternate / "score.json").write_text("{}")
    with pytest.raises(E2EError, match="DESKTOP_SCORING_GENERAL_IDENTITY_MISMATCH"):
        scoring._read_general(tmp_path, returned, {}, "desk-original", CONFIG["model"])
    diagnostic = json.loads((tmp_path / "scoring-artifact-failure.json").read_text())
    assert diagnostic["expected_attempt"] == "desk-original"
    assert diagnostic["returned_attempts"] == ["desk-original-r4"]
    assert not (tmp_path / "attempts").exists()



def test_desktop_regrade_verifies_with_the_selected_skill(tmp_path, monkeypatch):
    import pytest

    work = tmp_path / "work"
    context = work / "context"
    context.mkdir(parents=True)
    (context / "execution.json").write_text("{}")
    (context / "scoring.zip").write_text("frozen bytes")
    selected_skill = work / "input/execution/workspace/desktop-scoring-tooling/score-general-e2e"
    entry = selected_skill / "scripts/score_general_e2e.py"
    entry.parent.mkdir(parents=True)
    entry.write_text("# selected verifier")
    atomic_json(selected_skill.parent / "skill-lock.json", {
        "inventory_sha256": digest(scoring._files(selected_skill)),
    })
    returned = tmp_path / "returned"
    source = returned / "attempts/desk-fixed"
    source.mkdir(parents=True)
    atomic_json(source / "score.json", {
        "identity": {"attempt_id": "desk-fixed"}, "judge": {"model": CONFIG["model"]},
        "result": {"valid": True, "total_score": 0.8},
    })
    atomic_json(source / "attempt-manifest.json", {"source": {
        "execution_record_sha256": file_sha256(context / "execution.json"),
        "scoring_package_sha256": file_sha256(context / "scoring.zip"),
    }})
    handoff = {"installed_skills": str(tmp_path / "frozen"), "execution_record": "execution.json",
               "scoring_package": "scoring.zip"}
    verify = Mock(return_value='{"status":"PASS"}')
    monkeypatch.setattr(scoring, "_run", verify)
    monkeypatch.setattr(scoring, "restore_general_permissions", lambda _, **kwargs: {})
    assert scoring._read_general(work, returned, handoff, "desk-fixed", CONFIG["model"])[1] == 0.8
    assert verify.call_args.args[0][1] == entry
    entry.write_text("# bytes changed")
    with pytest.raises(E2EError, match="DESKTOP_SCORE_SKILL_DRIFT"):
        scoring._read_general(work, returned, handoff, "desk-fixed", CONFIG["model"])
