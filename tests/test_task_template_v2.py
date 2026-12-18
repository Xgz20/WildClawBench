from __future__ import annotations

import hashlib
import unittest
from pathlib import Path

from eval_general_e2e.datasets.capability_audit import _task_audit
from src.utils.task_parser import parse_task_md
from src.wildclawbench_workspace import relative_prompt_paths
from tools.report.lib.eval_dataset.task_files import prompt_needs_path_review


REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = REPO_ROOT / "tasks" / "TASK_TEMPLATE_v2.md"


class TaskTemplateV2Test(unittest.TestCase):
    def test_example_paths_are_portable_from_prompt_to_grading(self) -> None:
        task = parse_task_md(TEMPLATE)
        self.assertEqual(relative_prompt_paths(task["prompt"]), ["input/sales_data.csv"])
        self.assertEqual(relative_prompt_paths(task["prompt"], outputs=True), ["results/top_products.md"])
        self.assertIn('workspace / "results" / "top_products.md"', task["automated_checks"])
        self.assertEqual(Path(task["workspace_path"]).name, task["task_id"])
        for template in (TEMPLATE, TEMPLATE.with_name("task0_template.md")):
            with self.subTest(template=template.name):
                prompt = template.read_text(encoding="utf-8").split("## Prompt\n", 1)[1].split("\n## ", 1)[0]
                self.assertFalse(prompt_needs_path_review(prompt))

    def test_relative_output_is_recognized_as_a_file_delivery(self) -> None:
        task = parse_task_md(TEMPLATE)
        record = {
            "task_id": task["task_id"],
            "source": {"task_path": "tasks/TASK_TEMPLATE_v2.md"},
            "digests": {
                "task_sha256": hashlib.sha256(TEMPLATE.read_bytes()).hexdigest(),
                "prompt_sha256": hashlib.sha256(task["prompt"].encode()).hexdigest(),
            },
        }
        audit = _task_audit(REPO_ROOT, record)["execution"]
        self.assertEqual(audit["delivery_mode"], "workspace_artifacts")
        self.assertIn("workspace.write", audit["required_tool_capabilities"])
        self.assertEqual(audit["declared_result_paths"], ["results/top_products.md"])

    def test_optional_executable_sections_require_an_empty_body_when_unused(self) -> None:
        content = TEMPLATE.read_text(encoding="utf-8")

        for section in ("Automated Checks", "Skills", "Env", "Warmup"):
            with self.subTest(section=section):
                self.assertIn(
                    f"`## {section}` 不涉及时必须保留标题并将正文置空",
                    content,
                )

        self.assertIn("禁止填写 `无`、`N/A`、说明文字、注释或空代码块", content)

    def test_grouped_rubric_dimensions_are_documented_as_optional_stable_keys(self) -> None:
        content = TEMPLATE.read_text(encoding="utf-8")

        self.assertIn("`primary`、`secondary`", content)
        self.assertIn(
            "(key: stable_key, primary: primary_key, secondary: secondary_key, weight: 0.X)",
            content,
        )
        self.assertIn("专项指标协议由 frontmatter `tags` 显式选择", content)
        self.assertIn("不会根据 `primary` 名称自动推断", content)


if __name__ == "__main__":
    unittest.main()
