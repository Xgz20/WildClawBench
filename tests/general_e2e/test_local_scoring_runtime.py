from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import warnings
import zipfile


REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))
SCRIPT_PATH = (
    REPO_ROOT
    / "tools/report/skills/general-e2e/score-general-e2e/scripts"
    / "score_general_e2e.py"
)
LOCK_PATH = (
    REPO_ROOT
    / "tools/report/skills/general-e2e/score-general-e2e/references"
    / "scoring-runtime-lock.json"
)
REQUIREMENTS_PATH = LOCK_PATH.with_name("scoring-runtime-requirements.txt")


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


RUNTIME = load_module("wildclawbench_local_scoring_runtime_test", SCRIPT_PATH)


def test_windows_rule_worker_finds_system_powershell_with_restricted_path():
    def get_system_directory(buffer, size):
        buffer.value = r"C:\Windows\System32"
        return len(buffer.value)

    windows_os = SimpleNamespace(name="nt", pathsep=";", environ={
        "PATH": r"C:\untrusted-tools", "SYSTEMROOT": r"C:\Windows",
        "PATHEXT": ".COM;.EXE", "AGENTCUBE_AUTH_TOKEN": "test-credential",
    })
    kernel32 = SimpleNamespace(GetSystemDirectoryW=get_system_directory)
    with patch.object(RUNTIME, "os", windows_os), patch.object(Path, "is_dir", return_value=True), patch.object(
        RUNTIME.ctypes, "windll", SimpleNamespace(kernel32=kernel32), create=True,
    ):
        env = RUNTIME._sanitized_environment(PureWindowsPath(r"C:\scorer\venv\python.exe"))

    assert env["PATH"].split(";") == [
        r"C:\scorer\venv", r"C:\Windows\System32", r"C:\Windows\System32\WindowsPowerShell\v1.0",
        r"C:\Program Files\LibreOffice\program",
        r"C:\ProgramData\WildClawBench\scoring-runtime\tools\poppler\Library\bin",
        r"C:\Program Files\Pandoc", r"C:\Program Files\QPDF\bin",
        r"C:\ffmpeg\bin", r"C:\Program Files\PowerShell\7",
    ]
    assert "AGENTCUBE_AUTH_TOKEN" not in env

    # Older images may lack one or both tools. Never inherit a client-private
    # fallback from the interactive user's PATH.
    windows_os.environ["PATH"] = r"C:\Users\Docker\.zcode\preinstalled-tools\production\bin"
    with patch.object(RUNTIME, "os", windows_os), patch.object(
        RUNTIME.ctypes, "windll", SimpleNamespace(kernel32=kernel32), create=True
    ), patch.object(Path, "is_dir", return_value=False):
        legacy = RUNTIME._sanitized_environment(PureWindowsPath(r"C:\scorer\venv\python.exe"))
    assert legacy["PATH"].split(";") == env["PATH"].split(";")[:3]


class WindowsBootstrapTests(unittest.TestCase):
    def test_retry_rename_but_never_replace_an_existing_runtime(self):
        error = PermissionError()
        error.winerror = 5
        with tempfile.TemporaryDirectory() as directory:
            staging = Path(directory) / "staging"
            destination = Path(directory) / "runtime"
            with patch.object(RUNTIME, "os", SimpleNamespace(name="nt", replace=os.replace)), \
                    patch.object(RUNTIME.os, "replace", side_effect=[error, None, error]) as rename, \
                    patch.object(RUNTIME.time, "sleep") as sleep:
                RUNTIME._publish_runtime(staging, destination)
                destination.mkdir()
                with self.assertRaises(PermissionError):
                    RUNTIME._publish_runtime(staging, destination)
                self.assertEqual(rename.call_count, 3)
                sleep.assert_called_once_with(0.1)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical_sha256(value: object) -> str:
    return sha256_bytes(
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    )


def zip_info(name: str, kind: str = "file", mode: int = 0o644) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.compress_type = zipfile.ZIP_STORED
    file_type = {
        "file": stat.S_IFREG,
        "directory": stat.S_IFDIR,
        "symlink": stat.S_IFLNK,
    }[kind]
    info.external_attr = (file_type | mode) << 16
    return info


SUCCESS_RULE = """
def grade(transcript, workspace_path):
    import json
    import os
    from pathlib import Path
    root = Path(workspace_path)
    expected = json.loads((root / "gt/expected.json").read_text(encoding="utf-8"))
    delivered = (root / "answer.txt").read_text(encoding="utf-8")
    clean = "HOME" not in os.environ and "AWS_ACCESS_KEY_ID" not in os.environ
    trace_ok = transcript == [{"event_id": "event-0001", "kind": "assistant"}]
    score = float(delivered == expected["answer"] and clean and trace_ok)
    return {"fixture": score, "overall_score": score}
""".strip()

MAPPED_RESULTS_RULE = """
def grade(transcript, workspace_path):
    import json
    from pathlib import Path
    root = Path(workspace_path)
    expected = json.loads((root / "gt/expected.json").read_text(encoding="utf-8"))
    delivered = (root / "results/answer.txt").read_text(encoding="utf-8")
    score = float(delivered == expected["answer"])
    return {"fixture": score, "overall_score": score}
""".strip()


TIMEOUT_RULE = """
def grade(transcript, workspace_path):
    import subprocess
    import sys
    import time
    from pathlib import Path
    root = Path(workspace_path)
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    (root / "child.pid").write_text(str(child.pid), encoding="utf-8")
    while True:
        time.sleep(0.05)
""".strip()


class Fixture:
    def __init__(
        self,
        root: Path,
        *,
        rule: str = SUCCESS_RULE,
        gt_collision: bool = False,
        grading_type: str = "automated",
        grading_weights: dict | None = None,
        llm_judge_rubric: str = "",
        mapped_nested_results: bool = False,
        dual_results: bool = False,
        contract_overrides: dict | None = None,
        office_reference: bool = False,
        office_candidate: bool = False,
        candidate_text: str = "ready\n",
        task_id: str = 'task-fixture',
        candidate_files: dict[str, bytes] | None = None,
        scoring_runtime: dict | None = None,
        extra_gt_files: dict[str, bytes] | None = None,
    ):
        self.root = root
        self.grading_type = grading_type
        self.batch_id = "batch-fixture"
        self.unit_id = "unit-fixture"
        self.task_id = task_id
        self.identity = {
            "batch_id": self.batch_id,
            "unit_id": self.unit_id,
            "task_id": self.task_id,
            "attempt_id": "execution-attempt",
        }
        self.dataset = {"id": "dataset-fixture", "digest": "d" * 64}
        self.release = {"release_id": "release-fixture", "digest": "e" * 64}
        self.unit_root = root / "unit"
        self.candidate = self.unit_root / "evidence/candidate/workspace"
        self.candidate.mkdir(parents=True)
        (self.candidate / "answer.txt").write_text(candidate_text, encoding="utf-8")
        for relative, content in (candidate_files or {}).items():
            target = self.candidate / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        if office_candidate:
            (self.candidate / "candidate.xlsx").write_bytes(b"frozen candidate Office bytes")
        if mapped_nested_results:
            nested_results = self.candidate / "workspace/results"
            nested_results.mkdir(parents=True)
            (nested_results / "answer.txt").write_text("ready\n", encoding="utf-8")
            if dual_results:
                root_results = self.candidate / "results"
                root_results.mkdir()
                (root_results / "answer.txt").write_text("ready\n", encoding="utf-8")
        if gt_collision:
            (self.candidate / "gt").mkdir()
        entries, candidate_sha = RUNTIME._inventory_tree(self.candidate)
        artifact = {
            "schema_version": RUNTIME.CANDIDATE_SCHEMA,
            "identity": self.identity,
            "hash_algorithm": RUNTIME.TREE_HASH_ALGORITHM,
            "expected_sha256": candidate_sha,
            "entries": entries,
        }
        artifact_path = self.candidate.parent / "candidate-artifact.json"
        artifact_path.write_text(json.dumps(artifact), encoding="utf-8")

        transcript = self.unit_root / "evidence/transcript.jsonl"
        transcript.write_text(
            json.dumps({"event_id": "event-0001", "kind": "assistant"}) + "\n",
            encoding="utf-8",
        )
        self.execution_record = self.unit_root / "evidence/execution-record.json"
        execution = {
            "identity": self.identity,
            "dataset": self.dataset,
            "phase": "COMPLETED",
            "execution": {"business_status": "completed"},
            "evidence": {
                "completeness": "complete",
                "transcript_path": "evidence/transcript.jsonl",
            },
            "candidate": {
                "path": "evidence/candidate/workspace",
                "frozen_sha256": candidate_sha,
                "drift_status": "stable",
            },
        }
        prompt_metadata = None
        if mapped_nested_results:
            prompt_bytes = b"Write ./workspace/results/answer.txt\n"
            prompt_path = f"execution/tasks/{self.task_id}/PROMPT.md"
            target = self.unit_root / prompt_path
            target.parent.mkdir(parents=True)
            target.write_bytes(prompt_bytes)
            prompt_sha = sha256_bytes(prompt_bytes)
            execution["prompt"] = {"sha256": prompt_sha}
            prompt_metadata = {
                "task_id": self.task_id,
                "prompt": {
                    "path": prompt_path,
                    "sent_sha256": prompt_sha,
                    "mapping": [{"from": "/tmp_workspace", "to": "./workspace"}],
                },
            }
        self.execution_record.write_text(json.dumps(execution), encoding="utf-8")
        unit_manifest = {
            "batch_id": self.batch_id,
            "unit_id": self.unit_id,
            "task_ids": [self.task_id],
            "dataset": self.dataset,
            "release": self.release,
        }
        if prompt_metadata is not None:
            unit_manifest["tasks"] = [prompt_metadata]
        (self.unit_root / "manifest.json").write_text(
            json.dumps(unit_manifest), encoding="utf-8"
        )

        contract = {
            "task_id": self.task_id,
            "automated_checks": rule,
            "grading_type": grading_type,
            "grading_weights": grading_weights or {},
            "llm_judge_rubric": llm_judge_rubric,
        }
        contract.update(contract_overrides or {})
        if scoring_runtime is not None:
            contract["scoring_runtime"] = scoring_runtime
        contract_bytes = json.dumps(contract).encode("utf-8")
        task_bytes = b"# Fixture task\n"
        gt_bytes = b'{"answer":"ready\\n"}\n'
        gt_entry = {
            "kind": "file",
            "path": "expected.json",
            "mode": "0644",
            "size": len(gt_bytes),
            "sha256": sha256_bytes(gt_bytes),
        }
        extra_gt_files = extra_gt_files or {}
        gt_entries = [gt_entry, *[{"kind": "file", "path": name, "mode": "0644", "size": len(content),
                                  "sha256": sha256_bytes(content)} for name, content in sorted(extra_gt_files.items())]]
        office_bytes = b"opaque frozen Office reference bytes"
        if office_reference:
            gt_entries.append({"kind": "file", "path": "reference.xlsx", "mode": "0644",
                               "size": len(office_bytes), "sha256": sha256_bytes(office_bytes)})
        private_tree = {
            "algorithm": RUNTIME.DATASET_TREE_HASH_ALGORITHM,
            "entries": gt_entries,
        }
        package_root = f"{self.batch_id}__{self.unit_id}"
        private_root = f"score/tasks/{self.task_id}/private-scoring"
        package_manifest = {
            "schema_id": RUNTIME.PACKAGE_SCHEMA,
            "manifest_kind": "scoring",
            "batch_id": self.batch_id,
            "unit_id": self.unit_id,
            "dataset": self.dataset,
            "release": self.release,
            "tasks": [
                {
                    "task_id": self.task_id,
                    "grading_type": grading_type,
                    "grading_weights": grading_weights or {},
                    "contract": {
                        "path": f"{private_root}/contract.json",
                        "sha256": sha256_bytes(contract_bytes),
                    },
                    "task": {
                        "path": f"{private_root}/task.md",
                        "sha256": sha256_bytes(task_bytes),
                    },
                    "private_scoring": {
                        "path": f"{private_root}/gt",
                        "tree_sha256": canonical_sha256(private_tree),
                        "entries": gt_entries,
                    },
                }
            ],
        }
        self.scoring_package = root / "scoring.zip"
        with zipfile.ZipFile(self.scoring_package, "w") as archive:
            archive.writestr(
                zip_info(
                    f"{package_root}/.general-e2e/scoring-package-manifest.json"
                ),
                json.dumps(package_manifest).encode("utf-8"),
            )
            archive.writestr(
                zip_info(f"{package_root}/{private_root}/contract.json"),
                contract_bytes,
            )
            archive.writestr(
                zip_info(f"{package_root}/{private_root}/task.md"), task_bytes
            )
            archive.writestr(
                zip_info(f"{package_root}/{private_root}/gt/expected.json"),
                gt_bytes,
            )
            if office_reference:
                archive.writestr(zip_info(f"{package_root}/{private_root}/gt/reference.xlsx"), office_bytes)
            for name, content in extra_gt_files.items():
                archive.writestr(zip_info(f"{package_root}/{private_root}/gt/{name}"), content)
        self.output_root = root / "attempts"

    def prepare(
        self, attempt_id: str = "score-attempt", *, runtime_lock_path: Path = LOCK_PATH,
        protect_runtime_office_inputs: bool = False,
    ) -> Path:
        semantic = self.grading_type != "automated"
        result = RUNTIME.prepare_attempt(
            unit_root=self.unit_root,
            execution_record_path=self.execution_record,
            scoring_package=self.scoring_package,
            task_id=self.task_id,
            scoring_attempt_id=attempt_id,
            output_root=self.output_root,
            runtime_lock_path=runtime_lock_path,
            judge_protocol="codex-agent-judge-v1" if semantic else None,
            judge_model="gpt-fixture" if semantic else None,
            judge_reasoning_effort="high" if semantic else None,
            judge_attempt_id=attempt_id if semantic else None,
            protect_runtime_office_inputs=protect_runtime_office_inputs,
        )
        return Path(result["attempt_root"])


class JudgeConfigDefaultsTests(unittest.TestCase):
    def test_new_codex_defaults_keep_explicit_overrides_and_require_attempt_identity(self) -> None:
        values = dict(judge_protocol="codex-agent-judge-v1", judge_model=None,
                      judge_reasoning_effort=None, judge_attempt_id="default-judge", api_runtime_config_path=None)
        frozen = RUNTIME._freeze_judge_config(**values)
        self.assertEqual((frozen["model"], frozen["reasoning_effort"]), ("gpt-6.1-sol", "high"))
        explicit = RUNTIME._freeze_judge_config(**{**values, "judge_model": "gpt-6-sol", "judge_reasoning_effort": "xhigh"})
        self.assertEqual((explicit["model"], explicit["reasoning_effort"]), ("gpt-6-sol", "xhigh"))
        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "JUDGE_CONFIG_INCOMPLETE"):
            RUNTIME._freeze_judge_config(**{**values, "judge_attempt_id": None})

    def test_legacy_no_judge_and_api_paths_never_receive_codex_defaults(self) -> None:
        values = dict(judge_protocol=None, judge_model=None, judge_reasoning_effort=None,
                      judge_attempt_id=None, api_runtime_config_path=None)
        self.assertIsNone(RUNTIME._freeze_judge_config(**values))
        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "JUDGE_CONFIG_INCOMPLETE"):
            RUNTIME._freeze_judge_config(**{**values, "judge_protocol": "api-judge-v1", "judge_attempt_id": "api-attempt"})


class LocalScoringRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.venv_temp = tempfile.TemporaryDirectory(
            prefix="general-e2e-rule-test-venv-"
        )
        cls.venv_root = Path(cls.venv_temp.name) / "venv"
        uv = shutil.which("uv")
        command = ([uv, "venv", "--python", sys.executable, str(cls.venv_root)] if uv else
                   [sys.executable, "-m", "venv", "--without-pip", str(cls.venv_root)])
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
        )
        cls.runtime_python = cls.venv_root / (
            "Scripts/python.exe" if os.name == "nt" else "bin/python"
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.venv_temp.cleanup()

    def test_new_rule_worker_binds_shared_pdf_check_and_verifies_its_receipt(self):
        source = """
PDF_INTEGRITY_PROFILE = "pdf-content-integrity/v1"

def grade(transcript, workspace_path):
    pages = (("reference", (0, 0, 1, 1), (), (1, 1, "identical-render")),)
    result = compare_pdf_integrity(None, None, pages, pages)
    score = float(result["status"] == "equivalent")
    return {"fixture": score, "overall_score": score}
"""
        attempt = Fixture(self.root / "pdf-integrity", rule=source).prepare()
        manifest = json.loads((attempt / "attempt-manifest.json").read_text())
        self.assertEqual(manifest["runtime"]["pdf_content_integrity"]["mode"], "explicit")
        result = RUNTIME.run_rules_attempt(
            attempt_root=attempt, runtime_python=self.runtime_python, timeout_seconds=30,
        )
        self.assertEqual(result["rule_component"]["score"], 1.0)
        receipt = json.loads((attempt / "rule-source-correction.json").read_text())
        self.assertEqual(receipt["correction_id"], "pdf-content-integrity/v1")
        self.assertEqual(receipt["contract_sha256"], manifest["digests"]["contract_sha256"])
        RUNTIME._verify_rule_source_correction(attempt, manifest)

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="general-e2e-rule-test-")
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        RUNTIME._remove_tree(self.root)
        self.temp.cleanup()

    def test_prepare_verify_and_run_rules_use_private_managed_attempt(self) -> None:
        fixture = Fixture(self.root)
        attempt = fixture.prepare()
        verified = RUNTIME.verify_attempt(attempt)
        self.assertEqual(verified["status"], "PASS")
        original = attempt / "candidate-original/workspace/answer.txt"
        runtime_file = attempt / "runtime/workspace/answer.txt"
        self.assertFalse(original.stat().st_mode & 0o222)
        self.assertTrue(runtime_file.stat().st_mode & stat.S_IWUSR)
        self.assertTrue((attempt / "runtime/workspace/gt/expected.json").is_file())
        private_gt = attempt / "private/gt/expected.json"
        runtime_gt = attempt / "runtime/workspace/gt/expected.json"
        self.assertFalse(private_gt.stat().st_mode & 0o222)
        self.assertFalse(private_gt.parent.stat().st_mode & 0o222)
        self.assertEqual(private_gt.read_bytes(), runtime_gt.read_bytes())
        self.assertTrue(runtime_gt.stat().st_mode & stat.S_IWUSR)
        frozen_manifest = json.loads((attempt / "attempt-manifest.json").read_text())
        self.assertEqual(frozen_manifest["private_scoring"]["workspace_entries"][0]["mode"], "0444")

        result = RUNTIME.run_rules_attempt(
            attempt_root=attempt,
            runtime_python=self.runtime_python,
            timeout_seconds=10,
        )
        self.assertEqual(result["rule_component"]["score"], 1.0)

        component = result["rule_component"]
        self.assertEqual(
            component["schema_version"],
            "wildclawbench.general-e2e-rule-component/v2",
        )
        self.assertEqual(component["reason_language"], "zh-CN")
        self.assertEqual(
            component["evidence_policy"],
            "per-criterion-rule-source-and-worker-result/v1",
        )
        criterion = component["criteria"][0]
        self.assertIn("达到满分", criterion["reason"])
        evidence_by_type = {row["type"]: row for row in criterion["evidence"]}
        self.assertEqual(
            set(evidence_by_type),
            {"rule_source", "candidate_artifact", "transcript", "rule_worker_result"},
        )
        self.assertEqual(evidence_by_type["rule_source"]["path"], "private/contract.json")
        self.assertEqual(evidence_by_type["rule_source"]["json_pointer"], "/automated_checks")
        self.assertEqual(
            evidence_by_type["candidate_artifact"]["path"],
            "candidate-original/candidate-artifact.json",
        )
        self.assertEqual(evidence_by_type["transcript"]["path"], "private/transcript.jsonl")
        self.assertEqual(evidence_by_type["rule_worker_result"]["path"], "worker/result.json")
        self.assertEqual(evidence_by_type["rule_worker_result"]["result_key"], "fixture")
        self.assertEqual(evidence_by_type["rule_worker_result"]["json_pointer"], "/result/fixture")
        worker_result = json.loads((attempt / "worker/result.json").read_text())
        self.assertEqual(worker_result["result"]["fixture"], criterion["score"])
        self.assertFalse(result["audit"]["docker_used"])
        self.assertEqual(
            result["audit"]["worker"]["environment_keys"],
            sorted([*RUNTIME._sanitized_environment(self.runtime_python), "GENERAL_E2E_RULE_EVIDENCE_DIR"]),
        )
        self.assertFalse(result["audit"]["runtime_workspace"]["drifted"])
        self.assertTrue(result["audit"]["criterion_evidence"]["complete"])

        semantic = RUNTIME.prepare_semantics_attempt(attempt_root=attempt)
        self.assertEqual(semantic["semantic_status"], "not_required")
        score = RUNTIME.finalize_score_attempt(attempt_root=attempt)["score"]
        automated = score["evaluation"]["criteria"][0]
        self.assertIn("fixture=1（满分，规则判定全部满足）", automated["reason"])
        self.assertEqual(
            {row["type"] for row in automated["evidence"]},
            {"rule_result", "rule_worker_result", "rule_source"},
        )
        self.assertTrue(RUNTIME.verify_score_attempt(attempt)["score_valid"])

    def test_office_gt_is_sealed_portably_and_restored_only_in_disposable_runtime(self) -> None:
        fixture = Fixture(self.root, office_reference=True)
        attempt = fixture.prepare()
        manifest = json.loads((attempt / "attempt-manifest.json").read_text())
        private = manifest["private_scoring"]
        row = private["storage"]["files"][0]
        self.assertEqual(private["storage"]["profile"], RUNTIME.GT_OFFICE_STORAGE_PROFILE)
        self.assertEqual(row["logical_path"], "reference.xlsx")
        self.assertFalse((attempt / "private/gt/reference.xlsx").exists())
        container = attempt / "private/gt" / row["stored_path"]
        original = (attempt / "runtime/workspace/gt/reference.xlsx").read_bytes()
        with zipfile.ZipFile(container) as archive:
            self.assertEqual(archive.namelist(), ["reference.xlsx"])
            self.assertEqual(archive.read("reference.xlsx"), original)
        self.assertEqual(sha256_bytes(original), row["content_sha256"])
        self.assertEqual(RUNTIME.verify_attempt(attempt)["status"], "PASS")
        refs, _ = RUNTIME._semantic_reference_inputs(attempt, manifest, [])
        reference_paths = {r["path"] for r in refs if r["type"] == "private_reference"}
        self.assertIn("private/gt/" + row["stored_path"], reference_paths)
        self.assertIn("attempt-manifest.json", reference_paths)
        restored = self.root / "restored-runtime-gt"
        RUNTIME.shutil.copytree(attempt / "private/gt", restored)
        RUNTIME._restore_runtime_gt(restored, private)
        self.assertEqual((restored / "reference.xlsx").read_bytes(), original)
        self.assertTrue((restored / "reference.xlsx").stat().st_mode & stat.S_IWUSR)
        self.assertFalse((restored / row["stored_path"]).exists())
        changed = json.loads(json.dumps(private))
        changed["storage"]["files"][0]["logical_path"] = "unbound.xlsx"
        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "GT_REFERENCE_STORAGE_INVALID"):
            RUNTIME._validate_gt_storage(attempt / "private/gt", changed)
        RUNTIME.run_rules_attempt(attempt_root=attempt, runtime_python=self.runtime_python, timeout_seconds=10)
        RUNTIME.prepare_semantics_attempt(attempt_root=attempt)
        RUNTIME.finalize_score_attempt(attempt_root=attempt)
        replacement = RUNTIME.prepare_rescore_attempt(source_attempt_root=attempt,
            scoring_attempt_id="office-rescore", output_root=self.root / "rescores")
        replacement_root = Path(replacement["attempt_root"])
        self.assertEqual((replacement_root / "runtime/workspace/gt/reference.xlsx").read_bytes(), original)
        self.assertEqual(RUNTIME.verify_attempt(replacement_root)["status"], "PASS")
        RUNTIME._remove_tree(attempt / "runtime")
        self.assertTrue(RUNTIME.verify_score_attempt(attempt, archived=True)["score_valid"])
        container.chmod(0o644)
        with container.open("ab") as handle:
            handle.write(b"unbound bytes")
        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "ATTEMPT_PRIVATE_MATERIAL_DRIFT"):
            RUNTIME.verify_attempt(attempt)

    def test_candidate_office_original_is_guarded_and_runtime_remains_writable_by_default(self) -> None:
        fixture=Fixture(self.root,office_candidate=True)
        attempt=fixture.prepare();manifest=json.loads((attempt/"attempt-manifest.json").read_text())
        canonical=attempt/"candidate-original/workspace/candidate.xlsx"
        runtime=attempt/"runtime/workspace/candidate.xlsx"
        self.assertEqual(canonical.read_bytes(),runtime.read_bytes())
        self.assertEqual(manifest["runtime"]["canonical_office_guard"]["files"][0]["sha256"],sha256_bytes(canonical.read_bytes()))
        self.assertNotIn("candidate_office_input_guard",manifest["runtime"])
        if sys.platform=="darwin":
            self.assertTrue(canonical.stat().st_flags & stat.UF_IMMUTABLE)
            self.assertFalse(runtime.stat().st_flags & stat.UF_IMMUTABLE)
        runtime.write_bytes(b"legitimate writable runtime copy")
        self.assertEqual(canonical.read_bytes(),b"frozen candidate Office bytes")

    @unittest.skipUnless(sys.platform=="darwin","explicit native immutable input profile is macOS only")
    def test_explicit_readonly_runtime_office_inputs_preserve_bytes_through_rules_and_rescore(self) -> None:
        fixture=Fixture(self.root,office_candidate=True)
        attempt=fixture.prepare(protect_runtime_office_inputs=True)
        runtime=attempt/"runtime/workspace/candidate.xlsx"
        self.assertTrue(runtime.stat().st_flags & stat.UF_IMMUTABLE)
        with self.assertRaises(PermissionError):runtime.write_bytes(b"attempted host metadata append")
        RUNTIME.run_rules_attempt(attempt_root=attempt,runtime_python=self.runtime_python,timeout_seconds=10)
        RUNTIME.prepare_semantics_attempt(attempt_root=attempt);RUNTIME.finalize_score_attempt(attempt_root=attempt)
        self.assertTrue(RUNTIME.verify_score_attempt(attempt)["score_valid"])
        replacement=RUNTIME.prepare_rescore_attempt(source_attempt_root=attempt,scoring_attempt_id="guarded-rescore",
            output_root=self.root/"rescores",protect_runtime_office_inputs=True)
        target=Path(replacement["attempt_root"])/"runtime/workspace/candidate.xlsx"
        self.assertTrue(target.stat().st_flags & stat.UF_IMMUTABLE)
        self.assertEqual(target.read_bytes(),b"frozen candidate Office bytes")
        RUNTIME._remove_tree(attempt/"runtime")
        self.assertTrue(RUNTIME.verify_score_attempt(attempt,archived=True)["score_valid"])

    def test_rescore_seals_legacy_loose_office_reference_without_rewriting_source(self) -> None:
        fixture = Fixture(self.root, office_reference=True)
        with patch.object(RUNTIME, "_seal_office_gt", return_value=None):
            attempt = fixture.prepare()
        original = (attempt / "private/gt/reference.xlsx").read_bytes()
        source_manifest = (attempt / "attempt-manifest.json").read_bytes()
        RUNTIME.run_rules_attempt(attempt_root=attempt, runtime_python=self.runtime_python, timeout_seconds=10)
        RUNTIME.prepare_semantics_attempt(attempt_root=attempt)
        RUNTIME.finalize_score_attempt(attempt_root=attempt)
        replacement = RUNTIME.prepare_rescore_attempt(source_attempt_root=attempt,
            scoring_attempt_id="legacy-office-rescore", output_root=self.root / "rescores")
        target = Path(replacement["attempt_root"])
        manifest = json.loads((target / "attempt-manifest.json").read_text())
        self.assertEqual(manifest["private_scoring"]["storage"]["profile"], RUNTIME.GT_OFFICE_STORAGE_PROFILE)
        self.assertEqual((target / "runtime/workspace/gt/reference.xlsx").read_bytes(), original)
        self.assertEqual((attempt / "private/gt/reference.xlsx").read_bytes(), original)
        self.assertEqual((attempt / "attempt-manifest.json").read_bytes(), source_manifest)
        self.assertEqual(RUNTIME.verify_attempt(target)["status"], "PASS")

    def test_mapped_nested_results_use_frozen_prompt_path_without_mutating_candidate(self) -> None:
        fixture = Fixture(self.root, rule=MAPPED_RESULTS_RULE, mapped_nested_results=True)
        attempt = fixture.prepare()
        manifest = json.loads((attempt / "attempt-manifest.json").read_text())
        resolution = manifest["runtime"]["path_resolution"]
        self.assertEqual(resolution["mode"], "mapped-nested")
        self.assertEqual(manifest["runtime"]["workspace_argument"], "runtime/workspace/workspace")
        self.assertTrue((attempt / "candidate-original/workspace/workspace/results/answer.txt").is_file())
        self.assertFalse((attempt / "candidate-original/workspace/results").exists())
        self.assertTrue((attempt / "runtime/workspace/workspace/gt/expected.json").is_file())
        self.assertEqual(RUNTIME.verify_attempt(attempt)["status"], "PASS")
        result = RUNTIME.run_rules_attempt(
            attempt_root=attempt,
            runtime_python=self.runtime_python,
            timeout_seconds=10,
        )
        self.assertEqual(result["rule_component"]["score"], 1.0)
        audit = json.loads((attempt / "rule-audit.json").read_text())
        self.assertEqual(audit["path_resolution"]["mode"], "mapped-nested")
        semantic = RUNTIME.prepare_semantics_attempt(attempt_root=attempt)
        self.assertEqual(semantic["semantic_status"], "not_required")
        score = RUNTIME.finalize_score_attempt(attempt_root=attempt)["score"]
        self.assertEqual(score["result"]["total_score"], 1.0)
        self.assertTrue(RUNTIME.verify_score_attempt(attempt)["score_valid"])

    def test_mapped_and_root_results_together_fail_closed(self) -> None:
        fixture = Fixture(
            self.root, rule=MAPPED_RESULTS_RULE,
            mapped_nested_results=True, dual_results=True,
        )
        with self.assertRaisesRegex(Exception, "WORKSPACE_RESULTS_AMBIGUOUS"):
            fixture.prepare()

    def test_attempt_is_not_overwritten_and_candidate_drift_fails_closed(self) -> None:
        fixture = Fixture(self.root)
        attempt = fixture.prepare()
        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "SCORING_ATTEMPT_EXISTS"):
            fixture.prepare()

        execution_record = attempt / "private/execution-record.json"
        execution_record.write_text("{}\n", encoding="utf-8")
        with self.assertRaisesRegex(
            RUNTIME.ScoringRuntimeError, "ATTEMPT_PRIVATE_MATERIAL_DRIFT"
        ):
            RUNTIME.verify_attempt(attempt)

        drifted = Fixture(self.root / "drifted")
        (drifted.candidate / "answer.txt").write_text("changed\n", encoding="utf-8")
        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "CANDIDATE_DIGEST_MISMATCH"):
            drifted.prepare()

    def test_gt_collision_and_runtime_drift_fail_closed(self) -> None:
        collision = Fixture(self.root / "collision", gt_collision=True)
        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "RUNTIME_GT_COLLISION"):
            collision.prepare()

        artifact_fixture = Fixture(self.root / "artifact-drift")
        artifact_attempt = artifact_fixture.prepare()
        artifact = artifact_attempt / "candidate-original/candidate-artifact.json"
        artifact.chmod(artifact.stat().st_mode | stat.S_IWUSR)
        artifact.write_text("{}\n", encoding="utf-8")
        artifact.chmod(artifact.stat().st_mode & ~0o222)
        with self.assertRaisesRegex(
            RUNTIME.ScoringRuntimeError, "CANDIDATE_ARTIFACT_DRIFT"
        ):
            RUNTIME.verify_attempt(artifact_attempt)

        fixture = Fixture(self.root / "runtime-drift")
        attempt = fixture.prepare()
        (attempt / "runtime/workspace/answer.txt").write_text(
            "tampered\n", encoding="utf-8"
        )
        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "RUNTIME_WORKSPACE_DRIFT"):
            RUNTIME.run_rules_attempt(
                attempt_root=attempt,
                runtime_python=self.runtime_python,
                timeout_seconds=10,
            )

    @unittest.skipIf(os.name == "nt", "Windows process-tree cleanup requires target-machine validation")
    def test_timeout_terminates_worker_process_group_and_child(self) -> None:
        fixture = Fixture(self.root, rule=TIMEOUT_RULE)
        attempt = fixture.prepare()
        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "RULE_WORKER_TIMEOUT"):
            RUNTIME.run_rules_attempt(
                attempt_root=attempt,
                runtime_python=self.runtime_python,
                # A busy evaluation host can spend >200ms starting Python.
                # Let the fixture create its child before testing tree cleanup.
                timeout_seconds=2,
            )
        child_pid = int(
            (attempt / "runtime/workspace/child.pid").read_text(encoding="utf-8")
        )
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            try:
                os.kill(child_pid, 0)
            except ProcessLookupError:
                break
            time.sleep(0.05)
        else:
            self.fail(f"worker child process remained alive: {child_pid}")
        audit = json.loads((attempt / "rule-audit.json").read_text(encoding="utf-8"))
        self.assertTrue(audit["worker"]["timed_out"])
        self.assertIn("SIGTERM", audit["worker"]["process_tree_cleanup"]["actions"])
        self.assertFalse(audit["worker"]["process_tree_cleanup"]["remaining"])

    def test_runtime_lock_and_requirements_are_exact(self) -> None:
        lock, _ = RUNTIME._load_runtime_lock(LOCK_PATH)
        self.assertEqual(lock["python"], {"major": 3, "minor": 11})
        versions = {
            item["distribution"]: item["version"]
            for item in lock["dependencies"]
        }
        self.assertEqual(versions["PyYAML"], "6.0.3")
        self.assertEqual(versions["playwright"], "1.55.0")
        self.assertEqual(versions["pillow"], "12.0.0")
        self.assertEqual(versions["pypdf"], "6.2.0")
        self.assertNotIn("pdfplumber", versions)
        browser = next(
            asset
            for item in lock["dependencies"]
            for asset in item["runtime_assets"]
            if asset["name"] == "chromium"
        )
        self.assertEqual(
            browser,
            {
                "name": "chromium",
                "revision": "1187",
                "version": "140.0.7339.16",
            },
        )
        self.assertEqual(
            sha256_bytes(REQUIREMENTS_PATH.read_bytes()),
            lock["requirements"]["sha256"],
        )
        with self.assertRaisesRegex(
            RUNTIME.ScoringRuntimeError, "RUNTIME_BROWSER_PATH_REQUIRED"
        ):
            RUNTIME.probe_runtime(
                runtime_python=self.runtime_python,
                runtime_lock_path=LOCK_PATH,
                required_import_roots=["playwright"],
            )

    def test_pillow_runtime_failures_remain_evaluation_errors(self) -> None:
        rule = "from PIL import Image\ndef grade(**kwargs): return {'fixture': 1.0, 'overall_score': 1.0}"
        for declared, code in (
            (False, "RUNTIME_DEPENDENCY_UNDECLARED"),
            (True, "RUNTIME_PROBE_FAILED"),
        ):
            with self.subTest(declared=declared):
                case_root = self.root / code
                case_root.mkdir()
                lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
                lock["python"] = {"major": sys.version_info.major, "minor": sys.version_info.minor}
                lock["dependencies"] = ([{
                    "distribution": "pillow", "version": "12.3.0",
                    "import_roots": ["PIL"], "runtime_assets": [],
                }] if declared else [])
                lock_path = case_root / "runtime-lock.json"
                lock_path.write_text(json.dumps(lock), encoding="utf-8")
                fixture = Fixture(case_root, rule=rule)
                attempt = fixture.prepare(runtime_lock_path=lock_path)
                with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, code):
                    RUNTIME.run_rules_attempt(
                        attempt_root=attempt, runtime_python=self.runtime_python,
                        timeout_seconds=10,
                    )
                audit = json.loads((attempt / "rule-audit.json").read_text(encoding="utf-8"))
                self.assertEqual(audit["error"]["code"], code)
                self.assertFalse((attempt / "rule-component.json").exists())
                RUNTIME.prepare_semantics_attempt(attempt_root=attempt)
                score = RUNTIME.finalize_score_attempt(attempt_root=attempt)["score"]
                self.assertEqual(score["evaluation"]["status"], "evaluation_error")
                self.assertIsNone(score["result"]["total_score"])
                self.assertFalse(score["result"]["valid"])

    def test_package_paths_duplicates_and_symlink_escape_are_rejected(self) -> None:
        traversal = self.root / "traversal.zip"
        with zipfile.ZipFile(traversal, "w") as archive:
            archive.writestr(zip_info("root/../escape"), b"x")
        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "SCORING_PACKAGE_PATH_INVALID"):
            RUNTIME._read_scoring_package(traversal)

        duplicate = self.root / "duplicate.zip"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(duplicate, "w") as archive:
                archive.writestr(zip_info("root/file"), b"a")
                archive.writestr(zip_info("root/file"), b"b")
        with self.assertRaisesRegex(
            RUNTIME.ScoringRuntimeError, "SCORING_PACKAGE_MEMBER_DUPLICATE"
        ):
            RUNTIME._read_scoring_package(duplicate)

        with self.assertRaisesRegex(RUNTIME.ScoringRuntimeError, "SYMLINK_TARGET_ESCAPE"):
            RUNTIME._safe_symlink_target(PurePosixPath("link"), "../escape")


if __name__ == "__main__":
    unittest.main()
