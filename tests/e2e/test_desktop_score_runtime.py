import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock, patch

from src.e2e import desktop_score_runtime as runtime
from src.e2e import preprocess_windows_guest

with patch.dict(sys.modules, {"preprocess_windows_guest": preprocess_windows_guest,
                             "desktop_score_runtime": runtime}):
    from src.e2e import desktop_score_guest as guest


class DesktopScoreRuntimeTests(unittest.TestCase):
    def test_installation_exception_leaves_a_sanitized_failure_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            tooling = work / "desktop-scoring-tooling"
            tooling.mkdir()
            with patch.object(guest, "install", side_effect=TypeError("private-details")), patch("builtins.print"):
                guest.run_installation(work)
            receipt = json.loads((tooling / "installation-status.bin").read_text())
            self.assertEqual(receipt["status"], "failed")
            self.assertEqual(receipt["error"], "DESKTOP_SCORING_SKILL_INSTALLATION_FAILED")
            self.assertEqual(receipt["exception"], "TypeError")
            self.assertNotIn("private-details", str(receipt))
            self.assertFalse((tooling / "installation-status.bin.tmp").exists())

    def test_astudio_first_install_checks_processes_and_registers_the_frozen_skill(self):
        for scene, timeout, has_directory in (("general", 7200, True), ("web", 23, False)):
            with self.subTest(scene=scene), tempfile.TemporaryDirectory() as temp:
                work = Path(temp).resolve()
                home = work / "home"
                home.mkdir()
                if has_directory:
                    (home / "skills").mkdir()
                tooling = work / "desktop-scoring-tooling"
                name = f"score-{scene}-e2e"
                source = tooling / name
                source.mkdir(parents=True)
                (source / "SKILL.md").write_text("frozen")
                request = {"scene": scene, "harness": "astudio", "name": name,
                           "files": guest.contents(source), "timeout_seconds": timeout}
                (tooling / "skill-lock.json").write_text(json.dumps(request))
                target = home / "skills" / name
                rpc = MagicMock()
                rpc.__enter__.return_value.call.return_value = {"data": [{"skills": [
                    {"name": name, "enabled": True, "path": str(target / "SKILL.md")},
                ]}]}
                with (patch.object(guest, "astudio_paths", return_value=("acode", None, None, home)),
                      patch.object(preprocess_windows_guest, "run_command", return_value=(0, b"0")) as query,
                      patch.object(guest, "runtime", return_value=rpc),
                      patch.object(guest.shutil, "which", return_value="node.exe"),
                      patch.object(guest, "describe_installation") as describe):
                    guest.install(work)
                    query.assert_called_once()
                    self.assertEqual(query.call_args.args[1:], (work, min(60, timeout)))
                    self.assertEqual(guest.contents(target), request["files"])
                    describe.assert_called_once_with(work, tooling, request, target, "node.exe", "installed")

    def test_uv_reuse_rejects_changed_executable_before_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "uv.exe").write_bytes(b"changed")
            with patch.object(runtime.urllib.request, "urlopen") as download:
                with self.assertRaisesRegex(ValueError, "UV_DIGEST_MISMATCH"):
                    runtime.uv_executable(directory, lambda: 60)
            download.assert_not_called()

    def test_corrupt_uv_download_does_not_publish_executable(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            with patch.object(runtime.urllib.request, "urlopen", return_value=io.BytesIO(b"broken wheel")):
                with self.assertRaisesRegex(ValueError, "UV_DIGEST_MISMATCH"):
                    runtime.uv_executable(directory, lambda: 60)
            self.assertFalse((directory / "uv.exe").exists())
            self.assertFalse((directory / "uv.whl.part").exists())

    def fixture(self, root):
        skill = root / "skill"
        (skill / "references").mkdir(parents=True)
        lock = {"python": {"major": 3, "minor": 11},
                "dependencies": [{"import_roots": ["playwright"], "runtime_assets": [{"name":"chromium"}]},
                                 {"import_roots": ["openpyxl"]}]}
        (skill / "references/scoring-runtime-lock.json").write_text(json.dumps(lock))
        tooling = root / "work/tooling"
        tooling.mkdir(parents=True)
        lock_sha = hashlib.sha256((skill / "references/scoring-runtime-lock.json").read_bytes()).hexdigest()
        probe = {"status": "PASS", "runtime_lock_sha256": lock_sha,
                 "probe": {"python": {"major": 3, "minor": 11, "in_virtualenv": True}}}
        return skill, tooling, probe

    def test_windows_preinstall_is_shared_offline_and_bound_to_the_frozen_lock(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            skill, tooling, probe = self.fixture(root)
            refs = skill / "references"
            requirements = refs / "scoring-runtime-requirements.txt"
            requirements.write_text("fixture")
            lock = json.loads((refs / "scoring-runtime-lock.json").read_text())
            lock["python"]["minor"] = 12
            lock["requirements"] = {"sha256": runtime._sha256(requirements)}
            windows_lock = refs / "scoring-runtime-lock-windows.json"
            windows_lock.write_text(json.dumps(lock))
            probe["runtime_lock_sha256"] = runtime._sha256(windows_lock)
            probe["probe"]["python"]["minor"] = 12
            installed = root / "preinstalled"
            venv = installed / "runtime"
            probe["probe"]["python"]["executable"] = str(venv / "Scripts/python.exe")
            files = {}
            for name in ("Scripts/python.exe", "pyvenv.cfg", "Lib/site-packages/library.py",
                         "playwright-browsers/engine.exe"):
                path = venv / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"sealed")
                files[name] = runtime._sha256(path)
            inventory = installed / "runtime-files.json"
            inventory.write_text(json.dumps(files))
            (venv / "general-e2e-runtime.json").write_text(json.dumps({
                "schema_version": "wildclawbench.general-e2e-rule-runtime-marker/v1",
                "runtime_lock_sha256": runtime._sha256(windows_lock),
                "inventory_sha256": runtime._sha256(inventory),
                "playwright_browsers_path": "playwright-browsers",
            }))
            response = Mock(returncode=0, stdout=json.dumps(probe).encode())
            with patch.object(runtime, "PREINSTALLED_ROOT", installed), \
                    patch.object(runtime, "os", SimpleNamespace(name="nt")), \
                    patch.object(runtime, "uv_executable") as install, \
                    patch.object(runtime, "requires_browser", side_effect=[False, True, False, False]), \
                    patch.object(runtime.subprocess, "run", return_value=response) as run:
                for browser in (False, True):
                    result = runtime.prepare_runtime(skill, tooling, 60)
                    self.assertEqual(result["python"], str(venv / "Scripts/python.exe"))
                    self.assertTrue(result["preinstalled"])
                    self.assertEqual(result["bootstrap_count"], 0)
                    self.assertEqual("--playwright-browsers-path" in run.call_args.args[0], browser)
                    self.assertIn(str(windows_lock), run.call_args.args[0])
                self.assertIsNone(runtime._preinstalled_runtime("0" * 64, False))
                probe["probe"]["python"]["executable"] = "other-python.exe"
                response.stdout = json.dumps(probe).encode()
                with self.assertRaisesRegex(ValueError, "RUNTIME_PROBE_MISMATCH"):
                    runtime.prepare_runtime(skill, tooling, 60)
                (venv / "Lib/site-packages/library.py").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "PREINSTALL_FILE_DRIFT"):
                    runtime.prepare_runtime(skill, tooling, 60)
                inventory.unlink()
                with self.assertRaisesRegex(ValueError, "PREINSTALL_INVENTORY_INVALID"):
                    runtime._preinstalled_runtime(probe["runtime_lock_sha256"], True)
                self.assertEqual(run.call_count, 3)
                install.assert_not_called()

    def test_legacy_windows_skill_uses_its_own_lock_and_matching_preinstalled_uv(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            skill, tooling, probe = self.fixture(root)
            installed = root / "preinstalled"
            uv = installed / "bootstrap/uv.exe"
            uv.parent.mkdir(parents=True)
            uv.write_bytes(b"pinned")
            marker = installed / "runtime/general-e2e-runtime.json"
            marker.parent.mkdir()
            marker.write_text(json.dumps({"runtime_lock_sha256": "a" * 64}))
            with patch.object(runtime, "os", SimpleNamespace(name="nt")), \
                    patch.object(runtime, "PREINSTALLED_ROOT", installed), \
                    patch.object(runtime, "UV_EXE_SHA256", runtime._sha256(uv)), \
                    patch.object(runtime, "uv_executable") as download, \
                    patch.object(runtime.subprocess, "run", side_effect=[
                        Mock(returncode=0, stdout=b"{}"),
                        Mock(returncode=0, stdout=json.dumps(probe).encode())]) as run:
                result = runtime.prepare_runtime(skill, tooling, 60)
            self.assertFalse(result["preinstalled"])
            self.assertEqual(result["bootstrap_count"], 1)
            self.assertIn(str(uv), run.call_args_list[0].args[0])
            self.assertIn(str(skill / "references/scoring-runtime-lock.json"), run.call_args.args[0])
            self.assertIn(probe["runtime_lock_sha256"][:16], result["python"])
            download.assert_not_called()

    def test_runtime_is_bootstrapped_and_probed_with_the_frozen_lock(self):
        with tempfile.TemporaryDirectory() as temp:
            skill, tooling, probe = self.fixture(Path(temp))
            responses = [Mock(returncode=0, stdout=b'{"status":"PASS"}'),
                         Mock(returncode=0, stdout=json.dumps(probe).encode())]
            with patch.object(runtime, "uv_executable", return_value=tooling / "uv.exe"), \
                    patch.object(runtime.subprocess, "run", side_effect=responses) as run:
                result = runtime.prepare_runtime(skill, tooling, 120)
            commands = [call.args[0] for call in run.call_args_list]
            self.assertIn("bootstrap-runtime", commands[0])
            self.assertIn("probe-runtime", commands[1])
            self.assertIn(str(skill / "references/scoring-runtime-lock.json"), commands[1])
            self.assertIn("playwright", commands[1])
            self.assertIn("openpyxl", commands[1])
            bootstrap_cwd = run.call_args_list[0].kwargs["cwd"]
            self.assertFalse(bootstrap_cwd.is_relative_to(tooling.parent))
            self.assertIn("pypi.tuna.tsinghua.edu.cn/simple", (bootstrap_cwd / "uv.toml").read_text())
            self.assertTrue(result["python"].endswith("runtime/Scripts/python.exe"))
            self.assertFalse(Path(result["python"]).is_relative_to(tooling.parent))
            self.assertEqual(json.loads((tooling / "general-runtime.json").read_text()), result)

    def test_text_rules_do_not_download_or_claim_a_browser_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            skill, tooling, probe = self.fixture(Path(temp))
            with patch.object(runtime, "requires_browser", return_value=False), \
                    patch.object(runtime, "uv_executable", return_value=tooling / "uv.exe"), \
                    patch.object(runtime.subprocess, "run", side_effect=[
                        Mock(returncode=0, stdout=b'{"status":"PASS"}'),
                        Mock(returncode=0, stdout=json.dumps(probe).encode())]) as run:
                result = runtime.prepare_runtime(skill, tooling, 120, contract={"automated_checks":"import json"})
            commands = [call.args[0] for call in run.call_args_list]
            self.assertIn("--skip-browser", commands[0])
            self.assertNotIn("--playwright-browsers-path", commands[1])
            self.assertNotIn("playwright", commands[1])
            self.assertIn("openpyxl", commands[1])
            self.assertFalse(result["browser_required"])

    def test_browser_scope_uses_the_frozen_core_and_is_conservative_when_unknown(self):
        with tempfile.TemporaryDirectory() as temp:
            skill = Path(temp)
            source = Path(__file__).resolve().parents[2] / "src/wildclawbench_grading_core"
            shutil.copytree(source, skill / "vendor/e2e-shared/wildclawbench_grading_core",
                            ignore=shutil.ignore_patterns("__pycache__"))
            self.assertFalse(runtime.requires_browser(skill, {"automated_checks":"import json, csv"}))
            self.assertTrue(runtime.requires_browser(skill, {"automated_checks":"from playwright.sync_api import sync_playwright"}))
            self.assertTrue(runtime.requires_browser(skill, {"automated_checks":"__import__('unknown')"}))

    def test_resume_verifies_existing_environment_and_preserves_failure_code(self):
        with tempfile.TemporaryDirectory() as temp:
            skill, tooling, _ = self.fixture(Path(temp))
            lock_sha = hashlib.sha256((skill / "references/scoring-runtime-lock.json").read_bytes()).hexdigest()
            (tooling.parent.parent / ".desktop-scoring-runtime" / lock_sha[:16] / "runtime").mkdir(parents=True)
            response = Mock(returncode=2, stdout=b"", stderr=json.dumps({
                "error": {"code": "RUNTIME_PYTHON_MISMATCH", "detail": "private-provider-secret"}}).encode())
            with patch.object(runtime, "uv_executable") as download, \
                    patch.object(runtime.subprocess, "run", return_value=response) as run:
                with self.assertRaisesRegex(ValueError, "RUNTIME_PYTHON_MISMATCH"):
                    runtime.prepare_runtime(skill, tooling, 120)
            download.assert_not_called()
            self.assertEqual(run.call_count, 1)
            self.assertIn("probe-runtime", run.call_args.args[0])
            self.assertFalse((tooling / "general-runtime.json").exists())
            self.assertNotIn("private-provider-secret", (tooling / "general-runtime-steps.jsonl").read_text())

    def test_download_failure_is_explicit_and_never_runs_the_system_python_as_rules(self):
        with tempfile.TemporaryDirectory() as temp:
            skill, tooling, _ = self.fixture(Path(temp))
            with patch.object(runtime, "uv_executable", side_effect=OSError("private-proxy-secret")), \
                    patch.object(runtime.subprocess, "run") as run:
                with self.assertRaisesRegex(ValueError, "DESKTOP_SCORING_UV_DOWNLOAD_FAILED"):
                    runtime.prepare_runtime(skill, tooling, 120)
            run.assert_not_called()
            log = (tooling / "general-runtime-steps.jsonl").read_text()
            self.assertIn("download-uv", log)
            self.assertNotIn("private-proxy-secret", log)

    def test_general_installation_publishes_verified_python_and_web_keeps_its_route(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            request = {"scene": "general", "name": "score-general-e2e", "version": "fixture",
                       "inventory_sha256": "b" * 64, "timeout_seconds": 120}
            verified = {"python": str(root / "runtime/Scripts/python.exe"), "status": "PASS"}
            with patch.object(guest, "prepare_general", return_value=(True, verified)) as general, patch("builtins.print"):
                guest.describe_installation(root, root, request, root, None, "installed")
            result = json.loads((root / "installation.json").read_text())
            self.assertEqual(general.call_args.args[-1], request)
            self.assertEqual(result["python"], verified["python"])
            self.assertTrue(result["rules_only"])
            with patch.object(guest, "prepare_runtime") as provision, patch.object(guest, "prepare_general") as general, \
                    patch("builtins.print"):
                guest.describe_installation(root, root, {**request, "scene": "web"}, root, "node", "installed")
            web = json.loads((root / "installation.json").read_text())
            provision.assert_not_called()
            general.assert_not_called()
            self.assertEqual(web["python"], sys.executable)

    def test_automated_rules_receive_the_verified_runtime_instead_of_system_python(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            attempt = work / "attempts/fixture"
            (attempt / "private").mkdir(parents=True)
            (attempt / "attempt-manifest.json").write_text('{}')
            (attempt / "private/contract.json").write_text('{"grading_type":"automated"}')
            runtime_python = work / "runtime/Scripts/python.exe"
            with patch.object(guest.subprocess, "run", return_value=Mock(returncode=0)) as run, \
                    patch.object(guest.shutil, "make_archive"), \
                    patch.object(guest, "prepare_runtime", return_value={"python":str(runtime_python)}):
                ready, _ = guest.prepare_general(work, work, work, {"attempt":"fixture", "timeout_seconds":60})
                self.assertTrue(ready)
            command = next(call.args[0] for call in run.call_args_list if "run-rules" in call.args[0])
            self.assertEqual(command[command.index("--runtime-python") + 1], str(runtime_python))
            actions = [call.args[0][4] for call in run.call_args_list]
            self.assertLess(actions.index("prepare-semantics"), actions.index("finalize"))


if __name__ == "__main__":
    unittest.main()
