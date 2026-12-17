from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from eval_general_e2e.layout import inspect_repository_layout
from eval_general_e2e.stages import GENERAL_E2E_SKILLS, get_skill_spec


REPO_ROOT = Path(__file__).resolve().parents[2]
EXPECTED_NAMES = (
    "prepare-general-e2e-workspaces",
    "execute-general-e2e",
    "collect-general-e2e",
    "orchestrate-general-e2e",
    "score-general-e2e",
    "report-general-e2e",
    "run-general-e2e",
)


class GeneralE2ESkillLayoutTests(unittest.TestCase):
    def test_live_score_and_report_resource_verifiers_have_their_import_dependencies(self) -> None:
        for name in ('score-general-e2e', 'report-general-e2e'):
            entry = REPO_ROOT / 'tools/report/skills/general-e2e' / name / 'vendor/e2e-shared/general-resource-supplements/index.mjs'
            run = subprocess.run(['node', '--input-type=module', '-e', 'await import(' + json.dumps(entry.as_uri()) + ')'],
                                 capture_output=True, text=True, timeout=30)
            self.assertEqual(run.returncode, 0, run.stderr)

    def test_live_checkout_vendor_mirrors_match_changed_canonical_components(self) -> None:
        root=REPO_ROOT/'tools/report'
        for component,scopes in [
            ('desktop-gui',[('general-e2e','execute-general-e2e'),('general-e2e','collect-general-e2e'),('web-e2e','execute-web-e2e')]),
            ('doubaowork',[('general-e2e','execute-general-e2e'),('general-e2e','collect-general-e2e'),('web-e2e','execute-web-e2e')]),
            ('loomy',[('general-e2e','execute-general-e2e'),('general-e2e','collect-general-e2e'),('general-e2e','score-general-e2e'),('general-e2e','report-general-e2e')]),
        ]:
            source=root/'e2e-shared'/component
            for p in source.rglob('*'):
                rel=p.relative_to(source)
                if not p.is_file() or any(x in rel.parts for x in ['__pycache__','node_modules']) or p.name=='.DS_Store':continue
                for scene,skill in scopes:
                    mirror=root/'skills'/scene/skill/'vendor/e2e-shared'/component/rel
                    with self.subTest(component=component,scene=scene,file=str(rel)):
                        self.assertEqual(mirror.read_bytes(),p.read_bytes())

    def test_doubaowork_runtime_and_distribution_version_agree(self) -> None:
        catalog = json.loads((REPO_ROOT / "tools/report/e2e-shared/components.json").read_text())
        component = next(row for row in catalog["components"] if row["name"] == "doubaowork")
        source = REPO_ROOT / component["source_root"] / "lib.mjs"
        version = re.search(r'export const DRIVER_VERSION = "([^"]+)";', source.read_text())
        self.assertIsNotNone(version)
        self.assertEqual(version.group(1), component["version"])
        for scene, skill in [("general-e2e", "execute-general-e2e"),
                            ("general-e2e", "collect-general-e2e"),
                            ("web-e2e", "execute-web-e2e")]:
            vendored = REPO_ROOT / "tools/report/skills" / scene / skill / component["vendor_root"] / "lib.mjs"
            self.assertEqual(vendored.read_bytes(), source.read_bytes())

    def test_locked_registry_has_seven_unique_public_names(self) -> None:
        names = tuple(spec.name for spec in GENERAL_E2E_SKILLS)
        self.assertEqual(names, EXPECTED_NAMES)
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(
            get_skill_spec("collect-general-e2e").stages,
            ("collect-evidence",),
        )
        self.assertIn("import-return", get_skill_spec("run-general-e2e").stages)
        self.assertEqual(
            (
                get_skill_spec("prepare-general-e2e-workspaces").version,
                get_skill_spec("prepare-general-e2e-workspaces").implementation_status,
            ),
            ("0.3.8", "operational"),
        )
        self.assertEqual(
            (
                get_skill_spec("execute-general-e2e").version,
                get_skill_spec("execute-general-e2e").implementation_status,
            ),
            ("0.15.31", "operational"),
        )
        self.assertEqual(
            (
                get_skill_spec("collect-general-e2e").version,
                get_skill_spec("collect-general-e2e").implementation_status,
            ),
            ("0.12.51", "operational"),
        )
        self.assertEqual(
            (
                get_skill_spec("orchestrate-general-e2e").version,
                get_skill_spec("orchestrate-general-e2e").implementation_status,
            ),
            ("0.11.101", "operational"),
        )
        self.assertEqual(
            (
                get_skill_spec("score-general-e2e").version,
                get_skill_spec("score-general-e2e").implementation_status,
            ),
            ("0.29.30", "operational"),
        )
        self.assertEqual(
            (
                get_skill_spec("run-general-e2e").version,
                get_skill_spec("run-general-e2e").implementation_status,
            ),
            ("0.7.37", "operational"),
        )
        self.assertEqual(
            (
                get_skill_spec("report-general-e2e").version,
                get_skill_spec("report-general-e2e").implementation_status,
            ),
            ("0.11.5", "operational"),
        )
        self.assertTrue(
            all(
                spec.implementation_status == "operational"
                for spec in GENERAL_E2E_SKILLS
            )
        )

    def test_canonical_metadata_discovery_and_legacy_layout_pass(self) -> None:
        report = inspect_repository_layout(REPO_ROOT)
        self.assertEqual(report["status"], "PASS", report["errors"])
        self.assertEqual(report["expected_skill_count"], 7)
        self.assertTrue(report["legacy_eval_e2e"]["preserved"])
        self.assertEqual(report["shared_components"]["status"], "PASS")
        self.assertEqual(len(report["shared_components"]["components"]), 23)
        self.assertTrue(all(item["valid"] for item in report["skills"]))

    def test_cli_exposes_machine_readable_registry(self) -> None:
        completed = subprocess.run(
            [sys.executable, "-m", "eval_general_e2e", "skills", "--json"],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["skill_count"], 7)
        self.assertEqual(
            [item["name"] for item in payload["skills"]],
            list(EXPECTED_NAMES),
        )

    def test_cli_layout_check_is_the_formal_repository_gate(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "eval_general_e2e",
                "check-layout",
                "--repo-root",
                str(REPO_ROOT),
                "--json",
            ],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["errors"], [])

    def test_layout_gate_fails_closed_for_an_empty_root(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            report = inspect_repository_layout(temp_dir)
        self.assertEqual(report["status"], "FAIL")
        codes = {item["code"] for item in report["errors"]}
        self.assertIn("SKILL_SET_MISMATCH", codes)
        self.assertIn("SKILL_LAYOUT_INVALID", codes)
        self.assertIn("LEGACY_EVAL_E2E_MISSING", codes)

    def test_legacy_eval_e2e_public_modules_still_import(self) -> None:
        import eval_e2e.collect_runs  # noqa: F401
        import eval_e2e.e2e_manifest  # noqa: F401
        import eval_e2e.grade_runs  # noqa: F401
        import eval_e2e.prepare_workspaces  # noqa: F401


if __name__ == "__main__":
    unittest.main()
