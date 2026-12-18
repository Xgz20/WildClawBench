from __future__ import annotations

import json
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from src.agents.codex.runner import CodexAgent


class CodexMaasTests(unittest.TestCase):
    def test_model_catalog_sets_both_windows_independently_of_output_override(self):
        agent = CodexAgent(openrouter_base_url="https://maas-api.cn-huabei-1.xf-yun.com/v1")
        with tempfile.TemporaryDirectory() as temp, patch.dict("os.environ", {
            "CODEX_CONTEXT_WINDOWS": '{"spark-x2.6":1000000}',
            "WILDCLAW_MAAS_MAX_TOKENS_ENABLED": "false",
        }), patch("src.agents.codex.runner.subprocess.run",
                  return_value=subprocess.CompletedProcess([], 0, "", "")) as docker:
            output = Path(temp)
            agent._write_codex_config("test", "openrouter/spark-x2.6", "high", None, output, observed_version="0.171.0")
            config = tomllib.loads((output / "config.toml").read_text())
            model, = json.loads((output / "codex-model-catalog.json").read_text())["models"]
            self.assertEqual(config["model_catalog_json"], "/root/.codex/wcb-model-catalog.json")
            self.assertEqual(config["model_reasoning_effort"], "high")
            self.assertEqual(model["slug"], "spark-x2.6")
            self.assertEqual(model["context_window"], 1_000_000)
            self.assertEqual(model["max_context_window"], 1_000_000)
            self.assertIn(config["model_catalog_json"], docker.call_args.args[0][-1])

    def test_unknown_image_preserves_native_prompt_and_explicit_context(self):
        agent = CodexAgent(openrouter_base_url="https://example.invalid/v1")
        with tempfile.TemporaryDirectory() as temp, patch.dict("os.environ", {
            "CODEX_CONTEXT_WINDOWS": '{"test-model":64000}',
        }), patch("src.agents.codex.runner.subprocess.run",
                  return_value=subprocess.CompletedProcess([], 0, "", "")):
            for version in ("", "999.0.1"):
                output = Path(temp)
                agent._write_codex_config("test", "openrouter/test-model", None, None, output, version)
                config = tomllib.loads((output / "config.toml").read_text())
                self.assertNotIn("model_catalog_json", config)
                self.assertEqual(config["model_context_window"], 64000)
                self.assertFalse((output / "codex-model-catalog.json").exists())

    def test_proxy_base_url_is_written_for_maas_candidate(self) -> None:
        agent = CodexAgent(
            openrouter_api_key="test-key",
            openrouter_base_url="https://maas-api.example/v1",
        )
        config = tomllib.loads(
            agent._render_codex_config(
                model="openrouter/xopglm52",
                reasoning_effort="high",
                wire_api=None,
                request_base_url="http://127.0.0.1:18080",
            )
        )

        self.assertEqual(
            config["model_providers"]["openrouter"]["base_url"],
            "http://127.0.0.1:18080",
        )
        self.assertNotIn("model_max_output_tokens", config)

    def test_write_config_starts_proxy_with_common_limit(self) -> None:
        agent = CodexAgent(
            openrouter_api_key="test-key",
            openrouter_base_url="https://maas-api.example/v1",
        )
        completed = subprocess.CompletedProcess([], 0, "", "")
        with tempfile.TemporaryDirectory() as temp_dir, patch.dict(
            "os.environ",
            {
                "WILDCLAW_MAAS_MAX_TOKENS_ENABLED": "true",
                "MAAS_MAX_TOKENS": "3072",
            },
            clear=False,
        ), patch(
            "src.agents.codex.runner.start_maas_request_proxy",
            return_value="http://127.0.0.1:18080",
        ) as start_proxy, patch(
            "src.agents.codex.runner.subprocess.run", return_value=completed
        ):
            output_dir = Path(temp_dir)
            agent._write_codex_config(
                task_id="codex-maas",
                model="openrouter/xopglm52",
                reasoning_effort="high",
                wire_api=None,
                output_dir=output_dir,
            )
            config = tomllib.loads(
                (output_dir / "config.toml").read_text(encoding="utf-8")
            )

        start_proxy.assert_called_once_with(
            "codex-maas",
            upstream_base_url="https://maas-api.example/v1",
            max_tokens=3072,
        )
        self.assertEqual(
            config["model_providers"]["openrouter"]["base_url"],
            "http://127.0.0.1:18080",
        )


if __name__ == "__main__":
    unittest.main()
