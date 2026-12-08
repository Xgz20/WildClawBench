import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
ASTRONCODE_DIR = REPO_ROOT / "docker" / "astroncode"
CLAUDECODE_DIR = REPO_ROOT / "docker" / "claudecode"
CODEX_DIR = REPO_ROOT / "docker" / "codex"
DEEPSEEK_HARNESS_DIR = REPO_ROOT / "docker" / "deepseek-harness"
MINIMAX_CODE_DIR = REPO_ROOT / "docker" / "minimax-code"
ZCODE_DIR = REPO_ROOT / "docker" / "zcode"
MIMOCODE_DIR = REPO_ROOT / "docker" / "mimocode"
OPENCODE_DIR = REPO_ROOT / "docker" / "opencode"
ASTRONCODE_BUILD = ASTRONCODE_DIR / "build.sh"
CLAUDECODE_BUILD = CLAUDECODE_DIR / "build.sh"
CODEX_BUILD = CODEX_DIR / "build.sh"
DEEPSEEK_HARNESS_BUILD = DEEPSEEK_HARNESS_DIR / "build.sh"
MINIMAX_CODE_BUILD = MINIMAX_CODE_DIR / "build.sh"
ZCODE_BUILD = ZCODE_DIR / "build.sh"
MIMOCODE_BUILD = MIMOCODE_DIR / "build.sh"
OPENCODE_BUILD = OPENCODE_DIR / "build.sh"
ASTRONCODE_MANIFEST = ASTRONCODE_DIR / "versions.json"
CLAUDECODE_MANIFEST = CLAUDECODE_DIR / "versions.json"
CODEX_MANIFEST = CODEX_DIR / "versions.json"
DEEPSEEK_HARNESS_MANIFEST = DEEPSEEK_HARNESS_DIR / "versions.json"
MINIMAX_CODE_MANIFEST = MINIMAX_CODE_DIR / "versions.json"
ZCODE_MANIFEST = ZCODE_DIR / "versions.json"
MIMOCODE_MANIFEST = MIMOCODE_DIR / "versions.json"
ASTRONCODE_WRAPPER = REPO_ROOT / "script" / "build-astroncode-image.sh"
CODEX_WRAPPER = REPO_ROOT / "script" / "build-codex-image.sh"

BUILD_ENV_NAMES = (
    "ASTRONCODE_DOCKER_VARIANT",
    "ASTRON_CODE_VERSION",
    "ASTRON_CODE_DEV_VERSION",
    "CLAUDE_CODE_VERSION",
    "NODEJS_VERSION",
    "SEARCH_UPDATER_VERSION",
    "CODEX_VERSION",
    "DSH_VERSION",
    "MCODE_VERSION",
    "ZCODE_VERSION",
    "MIMOCODE_VERSION",
    "OPENCODE_VERSION",
    "ZCODE_SOURCE_COMMIT",
    "ZCODE_REPOSITORY",
    "EVAL_BASE_IMAGE",
    "NODE_RUNTIME_IMAGE",
    "NODE_BUILDER_IMAGE",
    "IMAGE_TAG",
    "NPM_REGISTRY",
    "HTTP_PROXY_INNER",
    "HTTPS_PROXY_INNER",
    "NO_PROXY_INNER",
    "SKIP_SAVE",
    "WCB_LEGACY_BUILD_WRAPPER",
)


class ImageVersionManifestTest(unittest.TestCase):
    def test_astroncode_manifest_binds_official_tags_to_version_contexts(self):
        manifest = self._load_manifest(ASTRONCODE_MANIFEST)
        self.assertEqual("v0.6", manifest["default"])
        expected_contexts = {
            "v0.1-test.8": "v1",
            "v0.2": "v2",
            "v0.3": "v3",
            "v0.4-ppt": "v4",
            "v0.5": "v5",
            "v0.6": "v6",
            "v0.7": "v7",
            "v0.5-dev": "v5-dev",
        }
        expected_args = {
            "v0.1-test.8": {"ASTRON_CODE_VERSION": "0.0.5-test.8"},
            "v0.2": {"ASTRON_CODE_VERSION": "0.0.6"},
            "v0.3": {"ASTRON_CODE_VERSION": "0.0.13"},
            "v0.4-ppt": {
                "ASTRON_CODE_VERSION": "0.0.13",
                "SEARCH_UPDATER_VERSION": "0.1.17",
            },
            "v0.5": {
                "ASTRON_CODE_VERSION": "0.0.34",
                "NODEJS_VERSION": "22.23.2-1nodesource1",
                "SEARCH_UPDATER_VERSION": "0.1.17",
            },
            "v0.6": {
                "ASTRON_CODE_VERSION": "0.0.42",
                "NODEJS_VERSION": "22.23.2-1nodesource1",
                "SEARCH_UPDATER_VERSION": "0.1.17",
            },
            "v0.7": {
                "ASTRON_CODE_VERSION": "0.0.42",
                "NODEJS_VERSION": "22.23.2-1nodesource1",
            },
            "v0.5-dev": {
                "ASTRON_CODE_DEV_VERSION": "0.0.35",
            },
        }
        self.assertEqual(set(expected_args), set(manifest["versions"]))

        for version, build_args in expected_args.items():
            with self.subTest(version=version):
                entry = manifest["versions"][version]
                self.assertEqual(
                    f"wildclawbench-astroncode-ubuntu:{version}",
                    entry["image"],
                )
                context = expected_contexts[version]
                self.assertEqual(context, entry["context"])
                self.assertEqual(f"{context}/Dockerfile", entry["dockerfile"])
                self.assertEqual(build_args, entry["build_args"])
                self.assertEqual(
                    "astron-code-dev" if version == "v0.5-dev" else "astron-code",
                    entry.get("cli_command", "astron-code"),
                )
                if version == "v0.7":
                    self.assertEqual("linux/amd64", entry.get("platform"))
                self.assertTrue((ASTRONCODE_DIR / entry["dockerfile"]).is_file())

    def test_codex_manifest_defaults_to_v02_and_preserves_v01(self):
        manifest = self._load_manifest(CODEX_MANIFEST)
        self.assertEqual("v0.2", manifest["default"])
        self.assertEqual({"v0.1", "v0.2"}, set(manifest["versions"]))
        entry = manifest["versions"]["v0.2"]
        self.assertEqual("wildclawbench-codex-ubuntu:v0.2", entry["image"])
        self.assertEqual("v2", entry["context"])
        self.assertEqual("v2/Dockerfile", entry["dockerfile"])
        self.assertEqual(
            {
                "CODEX_VERSION": "0.171.0",
                "EVAL_BASE_IMAGE": "wildclawbench-codex-ubuntu:v0.0",
            },
            entry["build_args"],
        )
        self.assertTrue((CODEX_DIR / entry["dockerfile"]).is_file())
        self.assertEqual("0.146.0", manifest["versions"]["v0.1"]["build_args"]["CODEX_VERSION"])

    def test_claudecode_manifest_defaults_to_v04_and_preserves_v03(self):
        manifest = self._load_manifest(CLAUDECODE_MANIFEST)
        self.assertEqual("v0.4", manifest["default"])
        self.assertEqual({"v0.3", "v0.4"}, set(manifest["versions"]))
        entry = manifest["versions"]["v0.4"]
        self.assertEqual("wildclawbench-claudecode-ubuntu:v0.4", entry["image"])
        self.assertEqual("v4", entry["context"])
        self.assertEqual("v4/Dockerfile", entry["dockerfile"])
        self.assertEqual(
            {
                "CLAUDE_CODE_VERSION": "2.1.330",
                "EVAL_BASE_IMAGE": "wildclawbench-codex-ubuntu:v0.0",
                "NODE_RUNTIME_IMAGE": "node:24-bookworm-slim",
            },
            entry["build_args"],
        )
        legacy = manifest["legacy_versions"]["v0.2-patched"]
        self.assertEqual("2.1.88", legacy["claude_code_version"])
        self.assertFalse(legacy["buildable"])
        self.assertTrue((CLAUDECODE_DIR / entry["dockerfile"]).is_file())
        self.assertEqual("2.1.250", manifest["versions"]["v0.3"]["build_args"]["CLAUDE_CODE_VERSION"])

    def test_deepseek_harness_manifest_preserves_history_and_defaults_to_v4(self):
        manifest = self._load_manifest(DEEPSEEK_HARNESS_MANIFEST)
        self.assertEqual("v0.3", manifest["default"])
        expected = {
            "v0.0": ("v1", "0.1.0-rc.6"),
            "v0.1": ("v2", "0.1.1-rc.2"),
            "v0.2": ("v3", "0.1.2-rc.1"),
            "v0.3": ("v4", "0.2.2-rc.5"),
            "v0.4": ("v5", "0.2.2-rc.5"),
        }
        self.assertEqual(set(expected), set(manifest["versions"]))
        for version, (context, dsh_version) in expected.items():
            with self.subTest(version=version):
                entry = manifest["versions"][version]
                self.assertEqual(
                    f"wildclawbench-deepseek-harness-ubuntu:{version}",
                    entry["image"],
                )
                self.assertEqual(context, entry["context"])
                self.assertEqual(f"{context}/Dockerfile", entry["dockerfile"])
                self.assertEqual(dsh_version, entry["build_args"]["DSH_VERSION"])
                self.assertEqual(
                    "wildclawbench-deepseek-harness-ubuntu:v0.3" if version == "v0.4" else
                    "wildclawbench-codex-ubuntu:v0.0",
                    entry["build_args"]["EVAL_BASE_IMAGE"],
                )
                self.assertEqual(
                    "node:24-bookworm-slim",
                    entry["build_args"]["NODE_RUNTIME_IMAGE"],
                )
                self.assertTrue(
                    (DEEPSEEK_HARNESS_DIR / entry["dockerfile"]).is_file()
                )

    def test_minimax_code_manifest_binds_v00_to_pinned_cli_and_base(self):
        manifest = self._load_manifest(MINIMAX_CODE_MANIFEST)
        self.assertEqual("v0.0", manifest["default"])
        self.assertEqual({"v0.0"}, set(manifest["versions"]))
        entry = manifest["versions"]["v0.0"]
        self.assertEqual("wildclawbench-minimax-code-ubuntu:v0.0", entry["image"])
        self.assertEqual("v1", entry["context"])
        self.assertEqual("v1/Dockerfile", entry["dockerfile"])
        self.assertEqual(
            {
                "MCODE_VERSION": "0.4.12",
                "EVAL_BASE_IMAGE": "wildclawbench-codex-ubuntu:v0.0",
                "NODE_RUNTIME_IMAGE": "node:24-bookworm-slim",
            },
            entry["build_args"],
        )
        self.assertTrue((MINIMAX_CODE_DIR / entry["dockerfile"]).is_file())

    def test_zcode_manifest_binds_v00_to_pinned_source_and_base(self):
        manifest = self._load_manifest(ZCODE_MANIFEST)
        self.assertEqual("v0.0", manifest["default"])
        self.assertEqual({"v0.0"}, set(manifest["versions"]))
        entry = manifest["versions"]["v0.0"]
        self.assertEqual("wildclawbench-zcode-ubuntu:v0.0", entry["image"])
        self.assertEqual("v1", entry["context"])
        self.assertEqual("v1/Dockerfile", entry["dockerfile"])
        self.assertEqual("0.16.9", entry["build_args"]["ZCODE_VERSION"])
        self.assertEqual(
            "872ad960de7ec172591f7e1952f7849229f94521",
            entry["build_args"]["ZCODE_SOURCE_COMMIT"],
        )
        self.assertEqual(
            "wildclawbench-codex-ubuntu:v0.0",
            entry["build_args"]["EVAL_BASE_IMAGE"],
        )
        self.assertTrue((ZCODE_DIR / entry["dockerfile"]).is_file())

    def test_mimocode_manifest_defaults_to_v01_and_preserves_v00(self):
        manifest = self._load_manifest(MIMOCODE_MANIFEST)
        self.assertEqual("v0.1", manifest["default"])
        self.assertEqual({"v0.0", "v0.1"}, set(manifest["versions"]))
        entry = manifest["versions"]["v0.1"]
        self.assertEqual("wildclawbench-mimocode-ubuntu:v0.1", entry["image"])
        self.assertEqual("0.1.15", entry["build_args"]["MIMOCODE_VERSION"])
        self.assertEqual("wildclawbench-codex-ubuntu:v0.0", entry["build_args"]["EVAL_BASE_IMAGE"])
        self.assertEqual("v2/Dockerfile", entry["dockerfile"])
        self.assertTrue((MIMOCODE_DIR / entry["dockerfile"]).is_file())
        self.assertEqual("0.1.14", manifest["versions"]["v0.0"]["build_args"]["MIMOCODE_VERSION"])
        self.assertFalse(manifest["versions"]["v0.0"]["buildable"])

    def test_harness_directories_do_not_duplicate_version_contexts_under_releases(self):
        self.assertFalse((ASTRONCODE_DIR / "releases").exists())
        self.assertFalse((CLAUDECODE_DIR / "releases").exists())
        self.assertFalse((CODEX_DIR / "releases").exists())
        self.assertFalse((DEEPSEEK_HARNESS_DIR / "releases").exists())
        self.assertFalse((MINIMAX_CODE_DIR / "releases").exists())
        self.assertFalse((ZCODE_DIR / "releases").exists())
        self.assertFalse((MIMOCODE_DIR / "releases").exists())
        self.assertFalse((OPENCODE_DIR / "releases").exists())

    def test_canonical_builders_are_executable_and_export_capable(self):
        for build_script in (
            ASTRONCODE_BUILD,
            CLAUDECODE_BUILD,
            CODEX_BUILD,
            DEEPSEEK_HARNESS_BUILD,
            MINIMAX_CODE_BUILD,
            ZCODE_BUILD,
            MIMOCODE_BUILD,
            OPENCODE_BUILD,
        ):
            with self.subTest(build_script=build_script):
                self.assertTrue(build_script.is_file())
                self.assertTrue(os.access(build_script, os.X_OK))
                source = build_script.read_text(encoding="utf-8")
                self.assertIn("versions.json", source)
                self.assertIn("docker save", source)
                self.assertIn("SKIP_SAVE", source)

    def test_legacy_scripts_only_mark_compatibility_and_exec_canonical_builder(self):
        expected = {
            ASTRONCODE_WRAPPER: "docker/astroncode/build.sh",
            CODEX_WRAPPER: "docker/codex/build.sh",
        }
        for wrapper, canonical_path in expected.items():
            with self.subTest(wrapper=wrapper):
                source = wrapper.read_text(encoding="utf-8")
                self.assertIn('WCB_LEGACY_BUILD_WRAPPER="1"', source)
                self.assertIn(canonical_path, source)
                self.assertRegex(source, r'exec\s+"\$\{REPO_ROOT\}/docker/.+/build\.sh"\s+"\$@"')
                self.assertNotIn("docker build", source)
                self.assertNotIn("docker save", source)

    def _load_manifest(self, path):
        self.assertTrue(path.is_file(), f"missing {path}")
        return json.loads(path.read_text(encoding="utf-8"))


class CanonicalBuildCliTest(unittest.TestCase):
    def test_astroncode_default_build_uses_v6_context_and_pinned_versions(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(ASTRONCODE_BUILD)],
            {"SKIP_SAVE": "1"},
        )
        self.assertEqual(0, result.returncode, result.stderr)
        build = self._event(events, "build")
        context = ASTRONCODE_DIR / "v6"
        self.assertEqual(str(context / "Dockerfile"), build[build.index("-f") + 1])
        self.assertEqual(
            "wildclawbench-astroncode-ubuntu:v0.6",
            build[build.index("-t") + 1],
        )
        self.assertIn("ASTRON_CODE_VERSION=0.0.42", build)
        self.assertIn("NODEJS_VERSION=22.23.2-1nodesource1", build)
        self.assertIn("SEARCH_UPDATER_VERSION=0.1.17", build)
        self.assertEqual(str(context), build[-1])
        self.assertNotIn("save", [event[0] for event in events])

    def test_astroncode_known_historical_version_has_fixed_tag(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(ASTRONCODE_BUILD), "--version", "v0.3"],
            {"SKIP_SAVE": "1"},
        )
        self.assertEqual(0, result.returncode, result.stderr)
        build = self._event(events, "build")
        self.assertEqual(
            "wildclawbench-astroncode-ubuntu:v0.3",
            build[build.index("-t") + 1],
        )
        self.assertIn("ASTRON_CODE_VERSION=0.0.13", build)

    def test_astroncode_v07_uses_external_web_fetch_build_context(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            web_fetch_context = Path(temp_dir) / "web-fetch"
            for relative_path in (
                "start-mcp.sh",
                "check-system-deps.sh",
                "python/bin/python3",
                "SHA256SUMS",
            ):
                path = web_fetch_context / relative_path
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            canonical_web_fetch_context = web_fetch_context.resolve()

            result, events = self._run_with_docker_stub(
                [
                    "bash",
                    str(ASTRONCODE_BUILD),
                    "--version",
                    "v0.7",
                    "--web-fetch-context",
                    str(web_fetch_context),
                    "--skip-save",
                ],
            )

        self.assertEqual(0, result.returncode, result.stderr)
        build = self._event(events, "build")
        context = ASTRONCODE_DIR / "v7"
        self.assertEqual(str(context / "Dockerfile"), build[build.index("-f") + 1])
        self.assertEqual(
            "wildclawbench-astroncode-ubuntu:v0.7",
            build[build.index("-t") + 1],
        )
        self.assertEqual("linux/amd64", build[build.index("--platform") + 1])
        self.assertEqual(
            f"web_fetch={canonical_web_fetch_context}",
            build[build.index("--build-context") + 1],
        )
        self.assertIn("ASTRON_CODE_VERSION=0.0.42", build)
        self.assertIn("NODEJS_VERSION=22.23.2-1nodesource1", build)
        self.assertNotIn("SEARCH_UPDATER_VERSION=", build)
        self.assertEqual(str(context), build[-1])
        run = self._event(events, "run")
        self.assertEqual("linux/amd64", run[run.index("--platform") + 1])

    def test_astroncode_v07_requires_web_fetch_build_context(self):
        result, events = self._run_with_docker_stub(
            [
                "bash",
                str(ASTRONCODE_BUILD),
                "--version",
                "v0.7",
                "--skip-save",
            ],
        )

        self.assertNotEqual(0, result.returncode)
        self.assertIn("requires --web-fetch-context", result.stderr)
        self.assertEqual([], events)

    def test_web_fetch_build_context_is_rejected_for_historical_images(self):
        result, events = self._run_with_docker_stub(
            [
                "bash",
                str(ASTRONCODE_BUILD),
                "--version",
                "v0.6",
                "--web-fetch-context",
                "/tmp/not-used",
                "--skip-save",
            ],
        )

        self.assertNotEqual(0, result.returncode)
        self.assertIn("only supported for AstronCode v0.7", result.stderr)
        self.assertEqual([], events)

    def test_astroncode_dev_build_uses_pinned_package_and_dev_cli(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(ASTRONCODE_BUILD), "--version", "v0.5-dev"],
            {"SKIP_SAVE": "1"},
        )
        self.assertEqual(0, result.returncode, result.stderr)
        build = self._event(events, "build")
        context = ASTRONCODE_DIR / "v5-dev"
        self.assertEqual(str(context / "Dockerfile"), build[build.index("-f") + 1])
        self.assertEqual(
            "wildclawbench-astroncode-ubuntu:v0.5-dev",
            build[build.index("-t") + 1],
        )
        self.assertIn("ASTRON_CODE_DEV_VERSION=0.0.35", build)
        self.assertNotIn("ASTRON_CODE_VERSION=", build)
        self.assertEqual(str(context), build[-1])
        run = self._event(events, "run")
        self.assertEqual("astron-code-dev", run[run.index("--entrypoint") + 1])
        self.assertIn(
            "export ASTRONCODE_CLI_COMMAND='astron-code-dev'",
            result.stdout,
        )

    def test_unknown_version_fails_before_docker(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(ASTRONCODE_BUILD), "--version", "v4/../v3"],
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("Unknown AstronCode image version", result.stderr)
        self.assertEqual([], events)

    def test_legacy_astroncode_mismatched_variant_and_tag_are_rejected(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(ASTRONCODE_WRAPPER)],
            {
                "ASTRONCODE_DOCKER_VARIANT": "v4",
                "IMAGE_TAG": "v0.4",
                "SKIP_SAVE": "1",
            },
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("Unsupported legacy AstronCode build mapping", result.stderr)
        self.assertEqual([], events)

    def test_legacy_astroncode_valid_mapping_reaches_canonical_builder(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(ASTRONCODE_WRAPPER)],
            {
                "ASTRONCODE_DOCKER_VARIANT": "v3",
                "IMAGE_TAG": "v0.3",
                "SKIP_SAVE": "1",
            },
        )
        self.assertEqual(0, result.returncode, result.stderr)
        build = self._event(events, "build")
        self.assertEqual(
            "wildclawbench-astroncode-ubuntu:v0.3",
            build[build.index("-t") + 1],
        )

    def test_pinned_astroncode_version_cannot_be_overridden(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(ASTRONCODE_BUILD), "--version", "v0.3"],
            {"ASTRON_CODE_VERSION": "0.0.99", "SKIP_SAVE": "1"},
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("ASTRON_CODE_VERSION must be 0.0.13", result.stderr)
        self.assertEqual([], events)

    def test_pinned_astroncode_node_version_cannot_be_overridden(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(ASTRONCODE_BUILD), "--version", "v0.5"],
            {"NODEJS_VERSION": "22.0.0", "SKIP_SAVE": "1"},
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn(
            "NODEJS_VERSION must be 22.23.2-1nodesource1",
            result.stderr,
        )
        self.assertEqual([], events)

    def test_pinned_astroncode_dev_version_cannot_be_overridden(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(ASTRONCODE_BUILD), "--version", "v0.5-dev"],
            {"ASTRON_CODE_DEV_VERSION": "0.0.99", "SKIP_SAVE": "1"},
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn(
            "ASTRON_CODE_DEV_VERSION must be 0.0.35",
            result.stderr,
        )
        self.assertEqual([], events)

    def test_codex_default_build_uses_latest_context_and_cli(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(CODEX_BUILD)],
            {"SKIP_SAVE": "1"},
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("image", events[0][0])
        build = self._event(events, "build")
        context = CODEX_DIR / "v2"
        self.assertEqual(str(context / "Dockerfile"), build[build.index("-f") + 1])
        self.assertEqual(
            "wildclawbench-codex-ubuntu:v0.2",
            build[build.index("-t") + 1],
        )
        self.assertIn("CODEX_VERSION=0.171.0", build)
        self.assertIn("EVAL_BASE_IMAGE=wildclawbench-codex-ubuntu:v0.0", build)
        self.assertEqual(str(context), build[-1])
        self.assertNotIn("save", [event[0] for event in events])

    def test_deepseek_harness_default_build_uses_v4_and_pinned_dsh(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(DEEPSEEK_HARNESS_BUILD)],
            {"SKIP_SAVE": "1"},
        )
        self.assertEqual(0, result.returncode, result.stderr)
        build = self._event(events, "build")
        context = DEEPSEEK_HARNESS_DIR / "v4"
        self.assertEqual(str(context / "Dockerfile"), build[build.index("-f") + 1])
        self.assertEqual(
            "wildclawbench-deepseek-harness-ubuntu:v0.3",
            build[build.index("-t") + 1],
        )
        self.assertIn("DSH_VERSION=0.2.2-rc.5", build)
        self.assertEqual(str(context), build[-1])
        self.assertNotIn("save", [event[0] for event in events])

    def test_claudecode_default_build_uses_v4_and_pinned_cli(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(CLAUDECODE_BUILD)],
            {"SKIP_SAVE": "1"},
        )
        self.assertEqual(0, result.returncode, result.stderr)
        build = self._event(events, "build")
        context = CLAUDECODE_DIR / "v4"
        self.assertEqual(str(context / "Dockerfile"), build[build.index("-f") + 1])
        self.assertEqual(
            "wildclawbench-claudecode-ubuntu:v0.4",
            build[build.index("-t") + 1],
        )
        self.assertIn("CLAUDE_CODE_VERSION=2.1.330", build)
        self.assertIn("EVAL_BASE_IMAGE=wildclawbench-codex-ubuntu:v0.0", build)
        self.assertIn("NODE_RUNTIME_IMAGE=node:24-bookworm-slim", build)
        self.assertEqual(str(context), build[-1])
        self.assertNotIn("save", [event[0] for event in events])

    def test_pinned_claudecode_version_cannot_be_overridden(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(CLAUDECODE_BUILD)],
            {"CLAUDE_CODE_VERSION": "2.1.236", "SKIP_SAVE": "1"},
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("CLAUDE_CODE_VERSION must be 2.1.330", result.stderr)
        self.assertEqual([], events)

    def test_deepseek_harness_historical_build_uses_v1(self):
        result, events = self._run_with_docker_stub(
            [
                "bash",
                str(DEEPSEEK_HARNESS_BUILD),
                "--version",
                "v0.0",
                "--skip-save",
            ],
        )
        self.assertEqual(0, result.returncode, result.stderr)
        build = self._event(events, "build")
        context = DEEPSEEK_HARNESS_DIR / "v1"
        self.assertEqual(str(context / "Dockerfile"), build[build.index("-f") + 1])
        self.assertEqual(
            "wildclawbench-deepseek-harness-ubuntu:v0.0",
            build[build.index("-t") + 1],
        )
        self.assertIn("DSH_VERSION=0.1.0-rc.6", build)

    def test_pinned_deepseek_harness_version_cannot_be_overridden(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(DEEPSEEK_HARNESS_BUILD)],
            {"DSH_VERSION": "0.1.0-rc.6", "SKIP_SAVE": "1"},
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("DSH_VERSION must be 0.2.2-rc.5", result.stderr)
        self.assertEqual([], events)

    def test_pinned_codex_base_cannot_be_overridden(self):
        result, events = self._run_with_docker_stub(
            ["bash", str(CODEX_BUILD)],
            {
                "EVAL_BASE_IMAGE": "wildclawbench-codex-ubuntu:custom",
                "SKIP_SAVE": "1",
            },
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn(
            "EVAL_BASE_IMAGE must be wildclawbench-codex-ubuntu:v0.0",
            result.stderr,
        )
        self.assertEqual([], events)

    def test_failed_save_does_not_replace_existing_archive(self):
        cases = (
            (
                "astroncode",
                "v0.4-ppt",
                "wildclawbench-astroncode-ubuntu_v0.4-ppt.tar.gz",
            ),
            (
                "codex",
                "v0.1",
                "wildclawbench-codex-ubuntu_v0.1.tar.gz",
            ),
            (
                "claudecode",
                "v0.3",
                "wildclawbench-claudecode-ubuntu_v0.3.tar.gz",
            ),
        )
        for harness, version, archive_name in cases:
            with self.subTest(harness=harness), tempfile.TemporaryDirectory() as temp_dir:
                repo_root = Path(temp_dir) / "repo"
                harness_dir = repo_root / "docker" / harness
                shutil.copytree(REPO_ROOT / "docker" / harness, harness_dir)
                images_dir = repo_root / "Images"
                images_dir.mkdir()
                archive = images_dir / archive_name
                archive.write_bytes(b"known-good-archive")

                bin_dir = Path(temp_dir) / "bin"
                bin_dir.mkdir()
                docker_stub = bin_dir / "docker"
                docker_stub.write_text(
                    "#!/usr/bin/env bash\n"
                    "set -euo pipefail\n"
                    'case "${1:-}" in\n'
                    "  image|build) exit 0 ;;\n"
                    '  run) printf "version-ok\\n"; exit 0 ;;\n'
                    '  save) printf "partial"; exit 42 ;;\n'
                    "  *) exit 64 ;;\n"
                    "esac\n",
                    encoding="utf-8",
                )
                docker_stub.chmod(0o755)

                environment = os.environ.copy()
                for name in BUILD_ENV_NAMES:
                    environment.pop(name, None)
                environment["PATH"] = f"{bin_dir}{os.pathsep}{environment['PATH']}"
                result = subprocess.run(
                    ["bash", str(harness_dir / "build.sh"), "--version", version],
                    cwd=repo_root,
                    env=environment,
                    capture_output=True,
                    text=True,
                    check=False,
                )

                self.assertNotEqual(0, result.returncode)
                self.assertEqual(b"known-good-archive", archive.read_bytes())
                self.assertEqual([], list(images_dir.glob(f"{archive_name}.tmp.*")))

    def _run_with_docker_stub(self, command, overrides=None):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            bin_dir = temp_path / "bin"
            bin_dir.mkdir()
            event_log = temp_path / "docker-events.bin"
            docker_stub = bin_dir / "docker"
            docker_stub.write_text(
                "#!/usr/bin/env bash\n"
                "set -euo pipefail\n"
                '{ printf "%s\\000" "$#"; printf "%s\\000" "$@"; } '
                '>> "${DOCKER_EVENT_LOG:?}"\n'
                'case "${1:-}" in\n'
                "  image|build) exit 0 ;;\n"
                '  run) printf "codex-cli 0.171.0\\n"; exit 0 ;;\n'
                '  save) printf "fake image: %s\\n" "${2:-}"; exit 0 ;;\n'
                "  *) exit 64 ;;\n"
                "esac\n",
                encoding="utf-8",
            )
            docker_stub.chmod(0o755)

            environment = os.environ.copy()
            for name in BUILD_ENV_NAMES:
                environment.pop(name, None)
            environment.update(overrides or {})
            environment.update(
                {
                    "DOCKER_EVENT_LOG": str(event_log),
                    "PATH": f"{bin_dir}{os.pathsep}{environment['PATH']}",
                }
            )
            result = subprocess.run(
                command,
                cwd=REPO_ROOT,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
            events = self._read_events(event_log) if event_log.exists() else []
            return result, events

    def _event(self, events, command):
        return next(event for event in events if event[0] == command)

    def _read_events(self, event_log):
        fields = event_log.read_bytes().split(b"\0")
        self.assertEqual(b"", fields.pop())
        events = []
        offset = 0
        while offset < len(fields):
            argument_count = int(fields[offset].decode("ascii"))
            event_end = offset + argument_count + 1
            events.append(
                [
                    argument.decode("utf-8")
                    for argument in fields[offset + 1 : event_end]
                ]
            )
            offset = event_end
        return events


if __name__ == "__main__":
    unittest.main()
