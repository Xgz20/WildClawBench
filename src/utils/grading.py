from __future__ import annotations

import json
import logging
import os
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from dotenv import load_dotenv
from .judge_audit import write_attempt, write_summary
from .judge_shim import parse_json_candidate
from .scoring_deadline import limit_scoring_timeout, mark_scoring_stage, run_scoring_subprocess, scoring_deadline
from .ppt_evidence import build_ppt_evidence_code
from .website_evidence import build_website_evidence_code
from src.wildclawbench_grading_core.criterion_states import (
    PROFILE as EVIDENCE_STATUS_PROFILE, EvidenceAwareScores,
    validate_semantic_response, finalize_cli_score,
)
from src.wildclawbench_grading_core.original_policies import validate_original_work_order_policy
from src.wildclawbench_grading_core.compat import (
    align_legacy_rubric_scores,
    combine_legacy_v2_scores,
    parse_grade_stdout,
    validate_legacy_rubric_scores,
)

logger = logging.getLogger(__name__)

load_dotenv()
TMP_WORKSPACE = os.environ.get("TMP_WORKSPACE", "/tmp_workspace")
DEFAULT_GRADING_TIMEOUT_SECONDS = 600.0
DEFAULT_JUDGE_MAX_TOKENS = 1000
DEFAULT_JUDGE_TIMEOUT_SECONDS = 300.0
DEFAULT_JUDGE_TRANSCRIPT_MAX_CHARS = 80000
JUDGE_AUDIT_COPY_TIMEOUT_SECONDS = 30.0
WEBSITE_METRIC_PROFILE = "web-site-gen"
PPT_METRIC_PROFILE = "ppt"


def _grading_timeout_seconds() -> float:
    raw = os.environ.get("WILDCLAW_GRADING_TIMEOUT_SECONDS", "").strip()
    if not raw:
        return DEFAULT_GRADING_TIMEOUT_SECONDS
    try:
        value = float(raw)
    except ValueError:
        logger.warning(
            "Invalid WILDCLAW_GRADING_TIMEOUT_SECONDS=%r; using %.0fs",
            raw,
            DEFAULT_GRADING_TIMEOUT_SECONDS,
        )
        return DEFAULT_GRADING_TIMEOUT_SECONDS
    if value <= 0:
        logger.warning(
            "WILDCLAW_GRADING_TIMEOUT_SECONDS must be > 0, got %r; using %.0fs",
            raw,
            DEFAULT_GRADING_TIMEOUT_SECONDS,
        )
        return DEFAULT_GRADING_TIMEOUT_SECONDS
    return value


def _judge_max_tokens() -> int:
    raw = os.environ.get("JUDGE_MAX_TOKENS", "").strip()
    if not raw:
        return DEFAULT_JUDGE_MAX_TOKENS
    try:
        value = int(raw)
    except ValueError:
        logger.warning(
            "Invalid JUDGE_MAX_TOKENS=%r; using %d",
            raw,
            DEFAULT_JUDGE_MAX_TOKENS,
        )
        return DEFAULT_JUDGE_MAX_TOKENS
    if value <= 0:
        logger.warning(
            "JUDGE_MAX_TOKENS must be > 0, got %r; using %d",
            raw,
            DEFAULT_JUDGE_MAX_TOKENS,
        )
        return DEFAULT_JUDGE_MAX_TOKENS
    return value


def _judge_retries() -> int:
    raw = os.environ.get("WILDCLAW_JUDGE_RETRIES", "").strip()
    if not raw:
        return 2
    try:
        value = int(raw)
    except ValueError:
        logger.warning("Invalid WILDCLAW_JUDGE_RETRIES=%r; using 2", raw)
        return 2
    if value < 0:
        logger.warning("WILDCLAW_JUDGE_RETRIES must be >= 0, got %r; using 2", raw)
        return 2
    return value


def _judge_timeout_seconds() -> float:
    raw = os.environ.get("WILDCLAW_JUDGE_TIMEOUT_SECONDS", "").strip()
    if not raw:
        return DEFAULT_JUDGE_TIMEOUT_SECONDS
    try:
        value = float(raw)
    except ValueError:
        return DEFAULT_JUDGE_TIMEOUT_SECONDS
    return value if value > 0 else DEFAULT_JUDGE_TIMEOUT_SECONDS


def _judge_transcript_max_chars() -> int:
    raw = os.environ.get("WILDCLAW_JUDGE_TRANSCRIPT_MAX_CHARS", "").strip()
    if not raw:
        return DEFAULT_JUDGE_TRANSCRIPT_MAX_CHARS
    try:
        value = int(raw)
    except ValueError:
        logger.warning(
            "Invalid WILDCLAW_JUDGE_TRANSCRIPT_MAX_CHARS=%r; using %d",
            raw,
            DEFAULT_JUDGE_TRANSCRIPT_MAX_CHARS,
        )
        return DEFAULT_JUDGE_TRANSCRIPT_MAX_CHARS
    if value < 2000:
        logger.warning(
            "WILDCLAW_JUDGE_TRANSCRIPT_MAX_CHARS must be >= 2000, got %r; using %d",
            raw,
            DEFAULT_JUDGE_TRANSCRIPT_MAX_CHARS,
        )
        return DEFAULT_JUDGE_TRANSCRIPT_MAX_CHARS
    return value


def _write_score(output_dir: Path, task_id: str, scores: dict) -> None:
    score_path = output_dir / "score.json"
    score_path.parent.mkdir(parents=True, exist_ok=True)
    score_path.write_text(
        json.dumps(scores, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    logger.info("[%s] Grading results written to → %s", task_id, score_path)


def _error_score(output_dir: Path, task_id: str, message: str) -> dict:
    scores = {"overall_score": 0.0, "error": message}
    _write_score(output_dir, task_id, scores)
    return scores


def _grading_error(
    output_dir: Path,
    task_id: str,
    message: str,
    write_error_score: bool,
) -> dict:
    if write_error_score:
        return _error_score(output_dir, task_id, message)
    return {"error": message}


def write_error_score(output_dir: Path, task_id: str, message: str) -> dict:
    return _error_score(output_dir, task_id, message)


def _finalize_legacy_audit_failure(
    judge_dir: Path,
    error_message: str,
    *,
    error_type: str,
) -> None:
    attempt_dirs = sorted(path for path in judge_dir.glob("attempt-*") if path.is_dir())
    failed_attempts = 0
    for attempt_dir in attempt_dirs:
        try:
            request_data = json.loads(
                (attempt_dir / "request.json").read_text(encoding="utf-8")
            )
            response_data = json.loads(
                (attempt_dir / "response.json").read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            continue
        if response_data.get("status") == "in_progress":
            try:
                attempt = int(attempt_dir.name.rsplit("-", 1)[-1])
                write_attempt(
                    judge_dir,
                    attempt,
                    request_data,
                    {
                        "status": "failed",
                        "previous_status": "in_progress",
                        "model": "",
                        "returned_model": "",
                        "error_type": error_type,
                        "error": error_message,
                        "usage": {},
                    },
                    {
                        "schema_status": "not_available",
                        "error": error_message,
                    },
                )
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                logger.warning(
                    "Failed to finalize judge audit attempt %s: %s",
                    attempt_dir.name,
                    exc,
                )
            failed_attempts += 1
        elif response_data.get("status") == "failed":
            failed_attempts += 1

    write_summary(judge_dir, {
        "schema_version": 1,
        "mode": "legacy",
        "status": "failed",
        "attempt_count": len(attempt_dirs),
        "failed_attempt_count": failed_attempts,
        "error_type": error_type,
        "error": error_message,
    })


def _stop_timed_out_grading(task_id: str) -> str:
    command_tail = ["-f", "/tmp/_grade_runner.py"]
    try:
        terminate = subprocess.run(
            ["docker", "exec", task_id, "pkill", "-TERM", *command_tail],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"failed to terminate grading process: {exc}"
    if terminate.returncode == 1:
        return ""

    for _ in range(5):
        try:
            probe = subprocess.run(
                ["docker", "exec", task_id, "pgrep", *command_tail],
                capture_output=True,
                text=True,
                timeout=2,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return f"failed to confirm grading process exit: {exc}"
        if probe.returncode == 1:
            return ""
        if probe.returncode not in (0, 1):
            break
        time.sleep(0.1)

    try:
        force_kill = subprocess.run(
            ["docker", "exec", task_id, "pkill", "-KILL", *command_tail],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"failed to kill grading process: {exc}"
    if force_kill.returncode not in (0, 1):
        detail = force_kill.stderr.strip() or f"exit {force_kill.returncode}"
        return f"failed to kill grading process: {detail}"
    return ""


def run_grading(
    task_id: str,
    automated_checks: str,
    output_dir: Path,
    extra_env: str = "",
    lobster_env: list[str] | None = None,
    transcript_container_path: str = "",
    write_error_score: bool = False,
    *,
    llm_judge_rubric: str = "",
    rubric_criteria: list[dict] | None = None,
    grading_weights: dict | None = None,
    metric_profile: str = "",
    task_definition_id: str = "",
    judge_evidence: dict | None = None,
    rule_python: str = "python3",
    cli_evidence_pages: bool = False,
    missing_report_pair: tuple[str, ...] = (),
) -> dict:
    """Dispatch grading by task format.

    - v2 (has parsed rubric_criteria): run rule checks and the declarative LLM
      rubric separately, then weight-combine (see _grade_* helpers below).
    - legacy (no rubric section): exec the single grade() function verbatim.

    The presence of `rubric_criteria` is the only switch; existing tasks have
    none and therefore keep their exact prior behaviour.
    """
    from src.wildclawbench_web3d import METRIC_PROFILE
    if metric_profile == METRIC_PROFILE:
        raise ValueError("此 3D 题使用桌面 Web E2E 评分入口")
    if rubric_criteria:
        return _run_grading_v2(
            task_id=task_id,
            automated_checks=automated_checks,
            output_dir=output_dir,
            extra_env=extra_env,
            lobster_env=lobster_env,
            transcript_container_path=transcript_container_path,
            write_error_score=write_error_score,
            llm_judge_rubric=llm_judge_rubric,
            rubric_criteria=rubric_criteria,
            grading_weights=grading_weights or {},
            metric_profile=metric_profile,
            task_definition_id=task_definition_id,
            judge_evidence=judge_evidence or {},
            rule_python=rule_python,
            cli_evidence_pages=cli_evidence_pages,
            missing_report_pair=missing_report_pair,
        )
    return _run_grading_legacy(
        task_id,
        automated_checks,
        output_dir,
        extra_env=extra_env,
        lobster_env=lobster_env,
        transcript_container_path=transcript_container_path,
        write_error_score=write_error_score,
        rule_python=rule_python,
    )


def _run_grading_legacy(
    task_id: str,
    automated_checks: str,
    output_dir: Path,
    extra_env: str = "",
    lobster_env: list[str] | None = None,
    transcript_container_path: str = "",
    write_error_score: bool = False,
    *,
    rule_python: str = "python3",
) -> dict:
    """Legacy grading path: exec the task's single grade() function verbatim.

    Tasks with no `## LLM Judge Rubric` section route here (see run_grading
    dispatcher). Their task-defined judge response shapes and score semantics
    remain unchanged; the wrapper additionally records per-call judge audit
    artifacts.
    """
    logger.info("[%s] Starting in-container grading...", task_id)

    loader_src = Path(__file__).with_name("transcript_loader.py")
    if not loader_src.exists():
        logger.error("[%s] transcript loader module not found: %s", task_id, loader_src)
        return _grading_error(
            output_dir,
            task_id,
            f"transcript loader module not found: {loader_src}",
            write_error_score,
        )

    shim_src = Path(__file__).with_name("judge_shim.py")
    audit_src = Path(__file__).with_name("judge_audit.py")
    audit_container_dir = f"/tmp/wildclaw-judge-audit-{uuid.uuid4().hex}"

    runner_code = "\n".join([
        "import json",
        "import os",
        # Install for every legacy judge provider: Anthropic requests are
        # translated and OpenAI Chat requests are delegated after auditing.
        "import _judge_shim",
        "_judge_shim.install()",
        "from pathlib import Path as _Path",
        "from _judge_audit import write_summary as _write_judge_summary",
        f"_write_judge_summary(_Path({json.dumps(audit_container_dir)}), {{'schema_version': 1, 'mode': 'legacy', 'status': 'not_called', 'attempt_count': 0}})",
        "from _transcript_loader import load_transcript",
        f"_transcript = load_transcript({json.dumps(transcript_container_path)})",
        "",
        automated_checks,
        "",
        f'result = grade(transcript=_transcript, workspace_path="{TMP_WORKSPACE}")',
        "print(json.dumps(result))",
    ]) + "\n"

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(runner_code)
        runner_host = f.name

    try:
        r_loader = run_scoring_subprocess(
            ["docker", "cp", str(loader_src), f"{task_id}:/tmp/_transcript_loader.py"],
            capture_output=True, text=True,
        )
        if r_loader.returncode != 0:
            logger.error("[%s] docker cp transcript loader failed: %s", task_id, r_loader.stderr)
            return _grading_error(
                output_dir,
                task_id,
                f"docker cp transcript loader failed: {r_loader.stderr}",
                write_error_score,
            )

        if not shim_src.exists():
            return _grading_error(
                output_dir, task_id, f"judge shim module not found: {shim_src}",
                write_error_score,
            )
        r_shim = run_scoring_subprocess(
            ["docker", "cp", str(shim_src), f"{task_id}:/tmp/_judge_shim.py"],
            capture_output=True, text=True,
        )
        if r_shim.returncode != 0:
            return _grading_error(
                output_dir, task_id,
                f"docker cp judge shim failed: {r_shim.stderr}", write_error_score,
            )

        if not audit_src.exists():
            return _grading_error(
                output_dir, task_id, f"judge audit module not found: {audit_src}",
                write_error_score,
            )
        try:
            r_audit = run_scoring_subprocess(
                ["docker", "cp", str(audit_src), f"{task_id}:/tmp/_judge_audit.py"],
                capture_output=True,
                text=True,
                timeout=JUDGE_AUDIT_COPY_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return _grading_error(
                output_dir,
                task_id,
                "docker cp judge audit timed out after "
                f"{JUDGE_AUDIT_COPY_TIMEOUT_SECONDS:g} seconds",
                write_error_score,
            )
        if r_audit.returncode != 0:
            return _grading_error(
                output_dir, task_id,
                f"docker cp judge audit failed: {r_audit.stderr}", write_error_score,
            )

        r = run_scoring_subprocess(
            ["docker", "cp", runner_host, f"{task_id}:/tmp/_grade_runner.py"],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            logger.error("[%s] docker cp failed: %s", task_id, r.stderr)
            return _grading_error(
                output_dir,
                task_id,
                f"docker cp failed: {r.stderr}",
                write_error_score,
            )

        env_args: list[str] = []
        for line in extra_env.splitlines():
            key = line.strip()
            if not key or key.startswith("#"):
                continue
            value = os.environ.get(key, "")
            env_args += ["-e", f"{key}={value}"]
            masked = (value[:4] + "***") if value else "(empty)"
            logger.info("[%s] Injecting grading env: %s=%s", task_id, key, masked)

        for key in (lobster_env or []):
            value = os.environ.get(key, "")
            if not value:
                logger.warning("[%s] Grading lobster env key %s not found, skipping", task_id, key)
                continue
            env_args += ["-e", f"{key}={value}"]
            masked = value[:4] + "***"
            logger.info("[%s] Injecting grading lobster env: %s=%s", task_id, key, masked)

        # Judge routing: expose the Anthropic-format judge endpoint to the
        # in-container judge_shim (see src/utils/judge_shim.py). These are not
        # part of a task's `## Env` section, so inject them explicitly whenever
        # set on the host. JUDGE_MODEL is re-injected here as a safety net in
        # case a task omits it from its `## Env` list.
        for key in (
            "ANTHROPIC_API_KEY",
            "ANTHROPIC_BASE_URL",
            "ANTHROPIC_MODEL",
            "JUDGE_MODEL",
            "WILDCLAW_JUDGE_TIMEOUT_SECONDS",
        ):
            value = os.environ.get(key, "").strip()
            if not value:
                continue
            env_args += ["-e", f"{key}={value}"]
            masked = (value[:4] + "***") if key.endswith("KEY") else value
            logger.info("[%s] Injecting grading judge env: %s=%s", task_id, key, masked)

        env_args += ["-e", f"WILDCLAW_JUDGE_AUDIT_DIR={audit_container_dir}"]

        grading_timeout_error = ""
        judge_audit_error = ""
        grading_timeout_seconds = _grading_timeout_seconds()
        try:
            r = run_scoring_subprocess(
                ["docker", "exec", *env_args, task_id, rule_python, "/tmp/_grade_runner.py"],
                capture_output=True,
                text=True,
                timeout=grading_timeout_seconds,
            )
        except subprocess.TimeoutExpired:
            r = None
            grading_timeout_error = f"exceeded {grading_timeout_seconds:g} seconds"
            stop_error = _stop_timed_out_grading(task_id)
            if stop_error:
                logger.warning(
                    "[%s] %s",
                    task_id,
                    stop_error,
                )
                grading_timeout_error += f"; {stop_error}"
        finally:
            judge_dir = output_dir / "judge"
            judge_dir.mkdir(parents=True, exist_ok=True)
            audit_copy = None
            try:
                audit_copy = run_scoring_subprocess(
                    ["docker", "cp", f"{task_id}:{audit_container_dir}/.", str(judge_dir)],
                    capture_output=True,
                    text=True,
                    timeout=JUDGE_AUDIT_COPY_TIMEOUT_SECONDS,
                )
            except subprocess.TimeoutExpired:
                judge_audit_error = (
                    "judge audit copy timed out after "
                    f"{JUDGE_AUDIT_COPY_TIMEOUT_SECONDS:g} seconds"
                )
            if audit_copy is not None and audit_copy.returncode != 0:
                judge_audit_error = (
                    "judge audit copy failed: "
                    + (audit_copy.stderr.strip() or f"exit {audit_copy.returncode}")
                )
            if judge_audit_error:
                logger.error("[%s] %s", task_id, judge_audit_error)
            summary_path = judge_dir / "summary.json"
            if grading_timeout_error:
                _finalize_legacy_audit_failure(
                    judge_dir,
                    f"grading timeout: {grading_timeout_error}",
                    error_type="GradingTimeout",
                )
            elif judge_audit_error or not summary_path.exists():
                if not judge_audit_error:
                    judge_audit_error = "judge audit missing after grading"
                _finalize_legacy_audit_failure(
                    judge_dir,
                    judge_audit_error,
                    error_type="AuditCollectionError",
                )
        if grading_timeout_error:
            return _grading_error(
                output_dir, task_id,
                f"grading timed out: {grading_timeout_error}", write_error_score,
            )
        if judge_audit_error:
            return _grading_error(
                output_dir, task_id, judge_audit_error, write_error_score,
            )
        assert r is not None
        if r.returncode != 0:
            logger.error("[%s] Grading script execution failed: %s", task_id, r.stderr)
            return _grading_error(
                output_dir,
                task_id,
                f"grade script failed: {r.stderr}",
                write_error_score,
            )

        try:
            scores = json.loads(r.stdout.strip())
        except json.JSONDecodeError:
            scores = None
            for line in reversed(r.stdout.strip().splitlines()):
                line = line.strip()
                if line.startswith("{"):
                    try:
                        scores = json.loads(line)
                        break
                    except json.JSONDecodeError:
                        continue
            if scores is None:
                logger.error("[%s] Failed to parse grading result, no valid JSON found in stdout\nstdout: %s", task_id, r.stdout[:500])
                return _grading_error(
                    output_dir,
                    task_id,
                    "json parse failed: no valid JSON in stdout",
                    write_error_score,
                )

    finally:
        Path(runner_host).unlink(missing_ok=True)

    _write_score(output_dir, task_id, scores)
    return scores


# ===========================================================================
# v2 grading: separated rule checks + declarative LLM rubric
# ===========================================================================

def _exec_container_grade(
    task_id: str,
    automated_checks: str,
    extra_env: str,
    lobster_env: list[str] | None,
    transcript_container_path: str,
    *, output_dir: Path, rule_review_configuration: dict | None = None, rule_python: str = "python3",
    task_definition_id: str = "", cli_evidence_pages: bool = False,
) -> tuple[dict | None, str]:
    """Run a task's rule-only grade() inside its container.

    Returns (scores_dict, error_msg). On success error_msg is "". Reuses the
    same loader/shim/docker-exec machinery as the legacy path, but returns the
    parsed dict instead of writing score.json (the v2 combiner writes once).
    """
    from src.wildclawbench_grading_core import pdf_integrity
    from src.wildclawbench_grading_core.source_repairs import effective_source
    original_source = automated_checks
    automated_checks, source_repair = effective_source(None, automated_checks)
    if cli_evidence_pages:
        from . import cli_rule_repairs, declared_rule_review

        automated_checks, source_repair = cli_rule_repairs.effective_source(
            task_definition_id, original_source, automated_checks, source_repair)
        if rule_review_configuration is not None:
            automated_checks, source_repair = declared_rule_review.review_source(
                rule_review_configuration['profile'], original_source, automated_checks, source_repair)
    automated_checks, source_repair = pdf_integrity.effective_source(
        original_source, automated_checks, source_repair,
        frozen=pdf_integrity.marker(original_source), task_id=task_definition_id,
    )
    if source_repair is not None:
        from src.e2e.common import atomic_json

        logger.info("[%s] Exact-source grader repair: %s", task_id,
                    json.dumps(source_repair, ensure_ascii=False, sort_keys=True))
        correction_path = output_dir / 'rule-source-correction.json'
        try:
            atomic_json(correction_path, source_repair, create=True)
        except FileExistsError:
            try:
                matches = (not correction_path.is_symlink()
                           and json.loads(correction_path.read_text(encoding='utf-8')) == source_repair)
            except (OSError, ValueError):
                matches = False
            if not matches:
                return None, 'RULE_SOURCE_CORRECTION_DRIFT'
    loader_src = Path(__file__).with_name("transcript_loader.py")
    if not loader_src.exists():
        return None, f"transcript loader module not found: {loader_src}"
    shim_src = Path(__file__).with_name("judge_shim.py")
    path_aliases_src = Path(__file__).resolve().parents[1] / "wildclawbench_workspace/rules.py"
    path_aliases_copy = run_scoring_subprocess(
        ["docker", "cp", str(path_aliases_src), f"{task_id}:/tmp/_workspace_path_aliases.py"],
        capture_output=True, text=True,
    )
    if path_aliases_copy.returncode:
        return None, f"docker cp workspace path helper failed: {path_aliases_copy.stderr}"

    review_setup = []
    rule_workspace = [f"    _grade_workspace = {TMP_WORKSPACE!r}"]
    if rule_review_configuration is not None:
        review_setup = [
            'import hashlib as _rr_input_hashlib',
            f'_GENERAL_E2E_RULE_REVIEW = {rule_review_configuration!r}',
            'def _rr_input_snapshot():',
            '    root=_Path('+repr(TMP_WORKSPACE)+')',
            '    rows={}',
            '    for path in sorted(root.rglob("*")):',
            '        relative=path.relative_to(root)',
            '        if relative.parts[0] in {"evaluator_evidence",".grading"}:continue',
            '        if path.is_symlink():raise ValueError("RULE_REVIEW_INPUT_SYMLINK")',
            '        if path.is_file():',
            '            value=_rr_input_hashlib.sha256()',
            '            with path.open("rb") as handle:',
            '                for chunk in iter(lambda:handle.read(1048576),b""):value.update(chunk)',
            '            rows[relative.as_posix()]=value.hexdigest()',
            '    return rows',
            '_rr_inputs=_rr_input_snapshot()',
            'if _GENERAL_E2E_RULE_REVIEW.get("expected_input_snapshot",_rr_inputs)!=_rr_inputs:raise ValueError("RULE_REVIEW_INPUT_DRIFT")',
        ]
        if rule_review_configuration['mode'] == 'discover':
            rule_workspace += [
                "    from tempfile import TemporaryDirectory as _TemporaryDirectory",
                "    from shutil import copytree as _copytree",
                "    _discovery = _scope.enter_context(_TemporaryDirectory(prefix='rule-discovery-'))",
                "    _grade_workspace = str(_Path(_discovery) / 'workspace')",
                f"    _copytree({TMP_WORKSPACE!r}, _grade_workspace, symlinks=True)",
            ]
    runner_code = "\n".join([
        "import json",
        "import os",
        "from pathlib import Path as _Path",
        "try:",
        "    _judge_model = os.environ.get('JUDGE_MODEL', '')",
        "    if _judge_model.startswith('anthropic/'):",
        "        import _judge_shim; _judge_shim.install()",
        "except Exception as _shim_exc:",
        "    import sys as _sys; print('judge_shim install failed:', _shim_exc, file=_sys.stderr)",
        "from _transcript_loader import load_transcript",
        f"_transcript = load_transcript({json.dumps(transcript_container_path)})",
        "",
        *review_setup,
        automated_checks,
        "",
        "from contextlib import ExitStack as _ExitStack",
        "from _workspace_path_aliases import rule_path_aliases as _rule_path_aliases",
        "with _ExitStack() as _scope:",
        *rule_workspace,
        "    _path_alias_receipt = _scope.enter_context(_rule_path_aliases(_grade_workspace))",
        "    result = grade(transcript=_transcript, workspace_path=_grade_workspace)",
        "_Path('/tmp/workspace-path-aliases.json').write_text(json.dumps(dict(profile='wildclawbench.frozen-rule-path-aliases/v1',parsers=list(_path_alias_receipt.values())),ensure_ascii=False),encoding='utf-8')",
        *(["if _GENERAL_E2E_RULE_REVIEW['mode']=='discover':",
           "    result={'profile':_GENERAL_E2E_RULE_REVIEW['profile'],'contexts':_GENERAL_E2E_RULE_REVIEW.get('observations',{}),'input_snapshot':_rr_inputs,'provisional_scores_published':False}"] if rule_review_configuration is not None else []),
        "print(json.dumps(result))",
    ]) + "\n"

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(runner_code)
        runner_host = f.name

    try:
        r_loader = run_scoring_subprocess(
            ["docker", "cp", str(loader_src), f"{task_id}:/tmp/_transcript_loader.py"],
            capture_output=True, text=True,
        )
        if r_loader.returncode != 0:
            return None, f"docker cp transcript loader failed: {r_loader.stderr}"
        if shim_src.exists():
            run_scoring_subprocess(
                ["docker", "cp", str(shim_src), f"{task_id}:/tmp/_judge_shim.py"],
                capture_output=True, text=True,
            )
        r = run_scoring_subprocess(
            ["docker", "cp", runner_host, f"{task_id}:/tmp/_grade_runner.py"],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            return None, f"docker cp failed: {r.stderr}"

        env_args = _build_grading_env_args(task_id, extra_env, lobster_env)
        r = run_scoring_subprocess(
            ["docker", "exec", *env_args, task_id, rule_python, "/tmp/_grade_runner.py"],
            capture_output=True, text=True, timeout=_grading_timeout_seconds(),
        )
        if r.returncode != 0:
            return None, f"grade script failed: {r.stderr}"
        scores = _parse_grade_stdout(r.stdout)
        if scores is None:
            return None, "json parse failed: no valid JSON in stdout"
        return scores, ""
    finally:
        Path(runner_host).unlink(missing_ok=True)


def _build_grading_env_args(
    task_id: str, extra_env: str, lobster_env: list[str] | None
) -> list[str]:
    """Assemble `-e KEY=VALUE` docker args for grading (task env + judge routing)."""
    env_args: list[str] = []
    for line in extra_env.splitlines():
        key = line.strip()
        if not key or key.startswith("#"):
            continue
        value = os.environ.get(key, "")
        env_args += ["-e", f"{key}={value}"]
        masked = (value[:4] + "***") if value else "(empty)"
        logger.info("[%s] Injecting grading env: %s=%s", task_id, key, masked)
    for key in (lobster_env or []):
        value = os.environ.get(key, "")
        if not value:
            continue
        env_args += ["-e", f"{key}={value}"]
    for key in (
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_BASE_URL",
        "ANTHROPIC_MODEL",
        "JUDGE_MODEL",
        "OPENROUTER_API_KEY",
        "OPENROUTER_BASE_URL",
        "WILDCLAW_JUDGE_TIMEOUT_SECONDS",
        "WCB_JUDGE_CHANNEL",
    ):
        judge_key = "WCB_JUDGE_" + key if key.startswith("OPENROUTER_") else key
        value = os.environ.get(judge_key, os.environ.get(key, "")).strip()
        if key == "WILDCLAW_JUDGE_TIMEOUT_SECONDS" and scoring_deadline.get() is not None:
            value = str(limit_scoring_timeout(_judge_timeout_seconds()))
        if value:
            env_args += ["-e", f"{key}={value}"]
    return env_args


def _parse_grade_stdout(stdout: str) -> dict | None:
    """Extract the last valid JSON object from grade runner stdout."""
    return parse_grade_stdout(stdout)


def _combine_v2(
    auto_score: float | None,
    auto_breakdown: dict,
    llm_score: float,
    llm_breakdown: dict,
    llm_notes: str,
    grading_weights: dict,
    rubric_criteria: list[dict] | None = None,
    metric_profile: str = "",
) -> dict:
    """Weight-combine rule and LLM sub-scores into a v2 score.json dict.

    If a task has no rule part (auto_score is None), the LLM score is used
    directly (weight collapses to LLM-only). Breakdown keys are prefixed by
    source so the report tool and capability map can reference stable keys.
    """
    scores = combine_legacy_v2_scores(
        auto_score,
        auto_breakdown,
        llm_score,
        llm_breakdown,
        llm_notes,
        grading_weights,
    )
    dimensions = _aggregate_rubric_dimensions(
        rubric_criteria or [], llm_breakdown, metric_profile=metric_profile
    )
    if dimensions:
        scores["_dimensions"] = dimensions
    return scores


def _aggregate_rubric_dimensions(
    rubric_criteria: list[dict], llm_breakdown: dict, *, metric_profile: str = "",
    evidence_mode: str = "source_semantic",
) -> dict:
    """Aggregate canonical criterion scores within primary/secondary groups."""
    if metric_profile != WEBSITE_METRIC_PROFILE:
        return {}
    groups: dict[str, dict[str, dict]] = {"primary": {}, "secondary": {}}
    for criterion in rubric_criteria:
        key = criterion.get("key", "")
        score = llm_breakdown.get(key)
        weight = criterion.get("weight")
        if not isinstance(score, (int, float)) or not isinstance(weight, (int, float)):
            continue
        primary = str(criterion.get("primary", "")).strip()
        secondary = str(criterion.get("secondary", "")).strip()
        for level, dimension in (("primary", primary), ("secondary", secondary)):
            if not dimension:
                continue
            entry = groups[level].setdefault(
                dimension,
                {"weighted_score": 0.0, "weight": 0.0, "criterion_count": 0},
            )
            entry["weighted_score"] += float(score) * float(weight)
            entry["weight"] += float(weight)
            entry["criterion_count"] += 1
            if level == "secondary" and primary:
                entry.setdefault("primary", primary)

    result: dict = {
        "metric_profile": metric_profile,
        "evidence_mode": evidence_mode,
        "primary": {},
        "secondary": {},
    }
    for level, dimensions in groups.items():
        for key, raw in dimensions.items():
            weight = raw["weight"]
            item = {
                "score": round(raw["weighted_score"] / weight, 5) if weight > 0 else 0.0,
                "weight": round(weight, 5),
                "criterion_count": raw["criterion_count"],
            }
            if level == "secondary" and raw.get("primary"):
                item["primary"] = raw["primary"]
            result[level][key] = item
    return result


def _semantic_workspace_reader_code(workspace_path: str) -> str:
    """Build in-container source collection code for semantic website review."""
    return (
        "_ws = Path(%s)\n"
        "_files = []\n"
        "_max_source_chars = 80000\n"
        "_total_source_chars = 0\n"
        "_exts = ('.md','.txt','.json','.csv','.py','.yaml','.yml','.html',"
        "'.css','.js','.jsx','.ts','.tsx','.vue','.svelte')\n"
        "_excluded_dirs = {'node_modules','dist','build','coverage','.git','.next','.nuxt'}\n"
        "_excluded_files = {'package-lock.json','pnpm-lock.yaml','yarn.lock','bun.lockb'}\n"
        "if _ws.is_dir():\n"
        "    for _p in sorted(_ws.rglob('*')):\n"
        "        _rel = _p.relative_to(_ws)\n"
        "        if any(_part in _excluded_dirs for _part in _rel.parts):\n"
        "            continue\n"
        "        if _p.name in _excluded_files:\n"
        "            continue\n"
        "        if not (_p.is_file() and _p.suffix.lower() in _exts):\n"
        "            continue\n"
        "        if 'gt' in _rel.parts:\n"
        "            continue\n"
        "        try:\n"
        "            _remaining = _max_source_chars - _total_source_chars\n"
        "            if _remaining <= 0:\n"
        "                break\n"
        "            _c = _p.read_text(encoding='utf-8', errors='ignore')[:min(12000, _remaining)]\n"
        "        except Exception:\n"
        "            continue\n"
        "        _files.append('### ' + str(_rel) + '\\n' + _c)\n"
        "        _total_source_chars += len(_c)\n"
        "        if len(_files) >= 24:\n"
        "            break\n"
        "_ws_text = '\\n\\n'.join(_files)\n"
    ) % json.dumps(workspace_path)


def _legacy_workspace_reader_code(
    workspace_path: str, judge_evidence: dict | None = None,
) -> str:
    """Build prioritized, auditable workspace evidence for non-website tasks."""
    contract_json = json.dumps(judge_evidence or {})
    return (
        "import json\n"
        "from _grading_runtime import prepare_pdf_runtime\n"
        f"prepare_pdf_runtime({workspace_path!r})\n"
        "from _workspace_evidence import collect_workspace_evidence\n"
        f"_workspace_bundle = collect_workspace_evidence({workspace_path!r}, json.loads({contract_json!r}))\n"
        "_ws_text = _workspace_bundle['text']\n"
        "_workspace_evidence = _workspace_bundle['metadata']\n"
    )


def _exec_container_python(
    task_id: str, runner_code: str, transcript_container_path: str,
    audit_dir: Path | None = None,
) -> tuple[dict | None, str]:
    """Copy loader+shim+runner into the container, exec, return parsed JSON.

    Generic sibling of _exec_container_grade for judge runners (which read the
    transcript and call the judge shim). Returns (parsed_dict, error_msg).
    """
    loader_src = Path(__file__).with_name("transcript_loader.py")
    shim_src = Path(__file__).with_name("judge_shim.py")
    workspace_evidence_src = Path(__file__).with_name("workspace_evidence.py")
    cli_judge_evidence_src = Path(__file__).with_name("cli_judge_evidence.py")
    native_evidence_src = Path(__file__).resolve().parents[1] / "wildclawbench_grading_core/native_text.py"
    runtime_src = Path(__file__).with_name("grading_runtime.py")
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(runner_code)
        runner_host = f.name
    try:
        if not loader_src.exists():
            return None, f"transcript loader module not found: {loader_src}"
        r_loader = run_scoring_subprocess(
            ["docker", "cp", str(loader_src), f"{task_id}:/tmp/_transcript_loader.py"],
            capture_output=True, text=True,
        )
        if r_loader.returncode != 0:
            return None, f"docker cp transcript loader failed: {r_loader.stderr}"
        if not shim_src.exists():
            return None, f"judge shim module not found: {shim_src}"
        r_shim = run_scoring_subprocess(
            ["docker", "cp", str(shim_src), f"{task_id}:/tmp/_judge_shim.py"],
            capture_output=True, text=True,
        )
        if r_shim.returncode != 0:
            return None, f"docker cp judge shim failed: {r_shim.stderr}"
        if not workspace_evidence_src.exists():
            return None, f"workspace evidence module not found: {workspace_evidence_src}"
        r_workspace_evidence = run_scoring_subprocess(
            [
                "docker", "cp", str(workspace_evidence_src),
                f"{task_id}:/tmp/_workspace_evidence.py",
            ],
            capture_output=True, text=True,
        )
        if r_workspace_evidence.returncode != 0:
            return None, (
                "docker cp workspace evidence module failed: "
                f"{r_workspace_evidence.stderr}"
            )
        r_cli_evidence = run_scoring_subprocess(
            ["docker", "cp", str(cli_judge_evidence_src), f"{task_id}:/tmp/_cli_judge_evidence.py"],
            capture_output=True, text=True,
        )
        if r_cli_evidence.returncode != 0:
            return None, f"docker cp CLI evidence module failed: {r_cli_evidence.stderr}"
        if not native_evidence_src.is_file():
            return None, f"native evidence module not found: {native_evidence_src}"
        r_native = run_scoring_subprocess(
            ["docker", "cp", str(native_evidence_src), f"{task_id}:/tmp/_native_artifact_text.py"],
            capture_output=True, text=True,
        )
        if r_native.returncode != 0:
            return None, f"docker cp native evidence module failed: {r_native.stderr}"
        r_runtime = run_scoring_subprocess(
            ["docker", "cp", str(runtime_src), f"{task_id}:/tmp/_grading_runtime.py"],
            capture_output=True, text=True,
        )
        if r_runtime.returncode != 0:
            return None, f"docker cp grading runtime module failed: {r_runtime.stderr}"
        r = run_scoring_subprocess(
            ["docker", "cp", runner_host, f"{task_id}:/tmp/_judge_runner.py"],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            return None, f"docker cp judge runner failed: {r.stderr}"
        env_args = _build_grading_env_args(task_id, "", None)
        r = run_scoring_subprocess(
            ["docker", "exec", *env_args, task_id, "python3", "/tmp/_judge_runner.py"],
            capture_output=True, text=True, timeout=_grading_timeout_seconds(),
        )
        if audit_dir is not None:
            audit_dir.mkdir(parents=True, exist_ok=True)
            # Rendered PPT evidence is produced inside the container. Copy it
            # after every attempt so failed attempts remain inspectable too.
            run_scoring_subprocess(
                ["docker", "cp", f"{task_id}:{TMP_WORKSPACE}/.grading/judge/.", str(audit_dir)],
                capture_output=True, text=True,
            )
        if r.returncode != 0:
            return None, f"judge runner failed: {r.stderr}"
        parsed = _parse_grade_stdout(r.stdout)
        if parsed is None:
            return None, "judge returned no valid JSON"
        return parsed, ""
    finally:
        Path(runner_host).unlink(missing_ok=True)


def _validate_rubric_scores(
    raw: dict, rubric_criteria: list[dict],
) -> tuple[dict[str, float] | None, str]:
    """Validate and canonicalize judge scores against the rubric contract."""
    return validate_legacy_rubric_scores(raw, rubric_criteria)


def _align_rubric_scores(
    task_id: str, raw: dict, rubric_criteria: list[dict],
) -> tuple[float, dict, str]:
    """Compute the weighted result after strict rubric-contract validation."""
    return align_legacy_rubric_scores(raw, rubric_criteria)


def _build_rubric_judge_prompt(
    rubric_criteria: list[dict], rubric_text: str, *, metric_profile: str = "",
    evidence_mode: str = "source_semantic",
) -> str:
    """Judge prompt that forces scores under the author-defined canonical keys."""
    keys = [c["key"] for c in rubric_criteria]
    keys_json = ", ".join(f'"{k}": 0.0' for k in keys)
    source_semantic_scope = ""
    evidence_clause = "the agent transcript and workspace source files as evidence"
    if metric_profile == WEBSITE_METRIC_PROFILE:
        if evidence_mode == "browser_runtime+visual_llm":
            evidence_clause = "the supplied evaluation evidence"
            source_semantic_scope = (
                " This is a visual review of browser screenshots captured by a "
                "deterministic framework checker. Score only the visual criteria "
                "represented by the supplied screenshots. Do not infer unseen "
                "interaction, persistence, source-code quality, or runtime behavior."
            )
        else:
            source_semantic_scope = (
                " This is a source-semantic review only: the website is not started "
                "or rendered and no browser interaction is run. For visual and "
                "interaction criteria, score whether the submitted source provides "
                "complete, coherent implementation evidence. Never claim that "
                "rendering, layout, startup, clicking, persistence, or runtime behavior "
                "was actually verified."
            )
    elif metric_profile == PPT_METRIC_PROFILE:
        source_semantic_scope = (
            " This is a PPT visual review. Judge visible slide content only from "
            "the rendered slide images supplied below. Do not infer visual quality "
            "from source code or XML; automated checks cover file validity and "
            "machine-verifiable structure."
        )
    return (
        "You are a strict grading assistant. Score the agent's performance "
        f"against the rubric below, using {evidence_clause}."
        f"{source_semantic_scope}\n\n"
        "Return ONLY a JSON object, no prose, no code fences, in EXACTLY this shape:\n"
        f'{{"scores": {{{keys_json}}}, "notes": "<brief reason>"}}\n\n'
        f"CRITICAL: the \"scores\" object MUST contain EXACTLY these keys: {keys}\n"
        "Do NOT rename, translate, omit, or add keys. Each score is a float 0.0-1.0.\n"
        "Each score must exactly match one of the Score values listed under that "
        "criterion; do not interpolate.\n\n"
        "## Grading Rubric\n"
        f"{rubric_text}\n"
    )


def _finalize_judge_summary(
    judge_dir: Path,
    *,
    status: str,
    attempt_count: int,
    selected_attempt: int | None,
    error: str | None = None,
) -> None:
    """Persist final judge status while retaining per-attempt retry counts."""
    summary: dict = {}
    summary_path = judge_dir / "summary.json"
    try:
        value = json.loads(summary_path.read_text(encoding="utf-8"))
        if isinstance(value, dict):
            summary = value
    except (OSError, json.JSONDecodeError):
        pass
    parsed_attempts: list[dict] = []
    for attempt_dir in sorted(judge_dir.glob("attempt-*")):
        try:
            parsed = json.loads(
                (attempt_dir / "parsed.json").read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(parsed, dict):
            parsed_attempts.append(parsed)
    final_schema_status = (
        parsed_attempts[-1].get("schema_status") if parsed_attempts else None
    )
    summary.update({
        "status": status,
        "attempt_count": attempt_count,
        "selected_attempt": selected_attempt,
        "final_attempt_status": "success" if status == "success" else "failed",
        "final_schema_status": final_schema_status,
        "schema_mismatch_count": sum(
            item.get("schema_status") in {"mismatch", "parse_error"}
            for item in parsed_attempts
        ),
    })
    if error:
        summary["error"] = error
    write_summary(judge_dir, summary)


def _grade_llm_rubric(
    task_id: str,
    rubric_text: str,
    rubric_criteria: list[dict],
    transcript_container_path: str,
    metric_profile: str = "",
    *,
    output_dir: Path | None = None,
    evidence_mode: str = "source_semantic",
    judge_evidence: dict | None = None,
) -> tuple[float | None, dict, str]:
    """Run the declarative LLM rubric in-container and enforce its score contract.

    Returns (llm_score, breakdown_by_canonical_key, notes). llm_score is the
    weight-normalised mean of criterion scores. Invalid keys or score values are
    retried and never aligned positionally or silently clamped.
    """
    mark_scoring_stage("semantic_grading")
    dynamic_website_visual = (
        metric_profile == WEBSITE_METRIC_PROFILE
        and evidence_mode == "browser_runtime+visual_llm"
    )
    judge_rubric_text = rubric_text
    if dynamic_website_visual and rubric_criteria:
        criterion_rubrics = [
            str(criterion.get("rubric", "")).strip()
            for criterion in rubric_criteria
        ]
        if all(criterion_rubrics):
            judge_rubric_text = "\n\n".join(criterion_rubrics)

    prompt = _build_rubric_judge_prompt(
        rubric_criteria,
        judge_rubric_text,
        metric_profile=metric_profile,
        evidence_mode=evidence_mode,
    )
    evidence_aware = (judge_evidence or {}).get("semantic_status_profile") == EVIDENCE_STATUS_PROFILE
    claim_review_keys = (judge_evidence or {}).get("claim_review_keys", [])
    claim_review_shape = ""
    if evidence_aware:
        prompt += (
            "\n\n本题使用evidence-aware-v1，以下结构化状态约定优先于旧数字输出示例。"
            "返回JSON对象：scores（原criterion键到分值或null）、criterion_statuses"
            "（相同键到{status,reason}）、claim_reviews、notes。"
            "已判定状态为pass/partial/fail；缺证、参考不可访问或评测异常分别使用"
            "evidence_insufficient/evaluator_reference_unavailable/evaluator_error，分值必须null。"
            "不能把裁判拿不到全文等同于候选错误；准确摘要或相关段落足以支持的主张可判。"
            "已证实未交付可判fail/0。未知不得补零、自动给满分或删项归一。"
        )
        if claim_review_keys:
            claim_review_shape = ("claim_reviews 必须是 JSON 对象，键恰好为 "
                + json.dumps(claim_review_keys, ensure_ascii=False) + "，每个键的值为数组。")
            prompt += ("\n" + claim_review_shape +
                " 每项列出全部实质研究主张的两原固定单元台账，记录"
                "{unit:1或2,claim_id,claim,status,evidence_refs:[来源ID及原文位置]}。"
                "状态只能supported/contradicted/evaluator_reference_unavailable。"
                "每个单元有已证实反例则失败；否则仍有缺证则未知；否则通过。"
                "同一根因只归一个最直接单元；两个单元均确定时取均值，其他情况null。")
        else:
            claim_review_shape = '本题未声明主张复核键，必须返回 "claim_reviews": {}。数组和其他键均无效。'
            prompt += "\n" + claim_review_shape
    judge_model = os.environ.get("JUDGE_MODEL", "openai/gpt-5.4")
    judge_max_tokens = _judge_max_tokens()
    if evidence_aware and not os.environ.get("JUDGE_MAX_TOKENS", "").strip():
        judge_max_tokens = max(judge_max_tokens, 8192)
    judge_transcript_max_chars = _judge_transcript_max_chars()

    is_website_profile = metric_profile == WEBSITE_METRIC_PROFILE
    is_ppt_profile = metric_profile == PPT_METRIC_PROFILE
    ws_reader = (
        "_ws_text = ''\n"
        "_workspace_evidence = {'policy': 'not_used'}\n"
        if dynamic_website_visual
        else (
            _semantic_workspace_reader_code(TMP_WORKSPACE)
            + "_workspace_evidence = {'policy': 'website_source_semantic_v1'}\n"
            if is_website_profile
            else _legacy_workspace_reader_code(TMP_WORKSPACE, judge_evidence)
        )
    )
    transcript_reader = (
        "_summary = ''\n"
        "_transcript_evidence = {'policy': 'not_used', 'compacted': False}\n"
        if dynamic_website_visual
        else (
            "from _transcript_loader import build_judge_evidence, load_transcript\n"
            f"_t = load_transcript({json.dumps(transcript_container_path)})\n"
            "_evidence = ({'text': '', 'metadata': {'policy': 'local_paged_evidence',"
            " 'original_event_count': len(_t), 'inline_preview_sent': False}} if _use_paged_evidence else "
            f"build_judge_evidence(_t, max_chars={judge_transcript_max_chars}))\n"
            "_summary = _evidence['text']\n"
            "_transcript_evidence = _evidence['metadata']\n"
        )
    )
    message_builder = (
        "_msg_text = _prompt + '\\n\\n## Formal Website Screenshots\\n'\n"
        if dynamic_website_visual
        else (
            "_msg_text = _prompt + '\\n\\n## Agent Workspace Files\\n' + _ws_text"
            " + '\\n\\n## Agent Transcript (JSON)\\n' + _summary\n"
        )
    )
    full_evidence_code = (
        "if _use_paged_evidence:\n"
        "    from _cli_judge_evidence import export_evidence\n"
        f"    _page_index = export_evidence(_channel, {TMP_WORKSPACE!r}, _t, _workspace_evidence)\n"
        "    if _page_index['transcript']['status'] != 'complete':\n"
        "        raise RuntimeError('EVALUATOR_EVIDENCE_LIMIT: complete scoring transcript unavailable')\n"
        "    _transcript_evidence.update(_page_index['transcript'])\n"
        "    _workspace_evidence['inline_preview_sent'] = False\n"
        "    _msg_text = _prompt + '\\n\\n## 完整证据\\n证据索引和分页文件位于 evidence/。"
        "先读 evidence/index.json，再按原 Rubric 分页核对题目、轨迹和必需证据。"
        "证据只读，Windows 下按 UTF-8 读取文本页。"
        "原交付物位于 candidate/，其中 gt/ 只作为裁判参考。"
        "逐项核对支持证据和反例，声称未发生前应核对完整相关轨迹。"
        "实际缺失或不可用的源按证据不足处理，引用原事件号或证据文件及页码。"
        "评分端取证文件不代表候选实际做过相应检查。'\n"
        if not dynamic_website_visual else ""
    )
    ppt_evidence_code = build_ppt_evidence_code(TMP_WORKSPACE) if is_ppt_profile else "_ppt_evidence = {'blocks': [], 'manifest': []}\n"
    website_evidence_code = (
        build_website_evidence_code(TMP_WORKSPACE)
        if is_website_profile and evidence_mode == "browser_runtime+visual_llm"
        else "_website_evidence = {'blocks': [], 'manifest': []}\n"
    )

    runner_code = (
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "_channel = os.environ.get('WCB_JUDGE_CHANNEL')\n"
        "_use_paged_evidence = bool(_channel and (Path(_channel) / 'full-evidence-enabled').is_file())\n"
        "os.environ['WILDCLAW_JUDGE_SCHEMA'] = 'scores_notes'\n"
        "import _judge_shim\n"
        "_judge_shim.install()\n"
        + transcript_reader
        + ws_reader +
        ppt_evidence_code +
        website_evidence_code +
        "from openai import OpenAI\n"
        "client = OpenAI(api_key=os.environ.get('OPENROUTER_API_KEY',''),"
        " base_url=os.environ.get('OPENROUTER_BASE_URL',''))\n"
        f"_judge_model = {json.dumps(judge_model)}\n"
        "_effective_judge_model = ((os.environ.get('ANTHROPIC_MODEL', '').strip() or _judge_model.split('/', 1)[-1]) if _judge_model.startswith('anthropic/') else _judge_model)\n"
        f"_prompt = {json.dumps(prompt)}\n"
        + message_builder +
        full_evidence_code +
        "_visual_blocks = _ppt_evidence['blocks'] or _website_evidence['blocks']\n"
        "_msg = ([{'type': 'text', 'text': _msg_text}] + _visual_blocks) if _visual_blocks else _msg_text\n"
        "try:\n"
        f"    resp = client.chat.completions.create(model={json.dumps(judge_model)},"
        f" max_tokens={judge_max_tokens}, messages=[{{'role':'user','content':_msg}}],"
        " response_format={'type':'json_object'})\n"
        "    _choice = resp.choices[0]\n"
        "    _raw_response = getattr(resp, '_raw_response', None)\n"
        "    if _raw_response is None and callable(getattr(resp, 'model_dump', None)):\n"
        "        _raw_response = resp.model_dump()\n"
        "    if _raw_response is None:\n"
        "        _raw_response = {}\n"
        "    _audit_content = [{'type': 'text', 'text': _msg_text}]\n"
        "    _visual_manifest = _ppt_evidence.get('manifest', []) or _website_evidence.get('manifest', [])\n"
        "    _audit_content.extend({'type': 'image_ref', **_item} for _item in _visual_manifest)\n"
        "    _envelope = {'candidate_text': _choice.message.content,"
        " 'request': {'model': _judge_model, 'input_model': _judge_model, 'requested_model': _effective_judge_model, 'effective_requested_model': _effective_judge_model, 'max_tokens': " + str(judge_max_tokens) + ", 'timeout_seconds': " + repr(_judge_timeout_seconds()) + ", 'response_format': {'type': 'json_object'}, 'endpoint_type': ('anthropic_messages' if _judge_model.startswith('anthropic/') else 'openai_chat_completions'), 'messages': [{'role': 'user', 'content': _audit_content}], 'transcript_evidence': _transcript_evidence, 'workspace_evidence': _workspace_evidence, 'ppt_manifest': _ppt_evidence.get('manifest', []), 'website_manifest': _website_evidence.get('manifest', [])},"
        " 'response': {'raw': _raw_response, 'raw_text': _choice.message.content,"
        " 'model': getattr(resp, 'model', ''), 'returned_model': getattr(resp, 'model', ''),"
        " 'finish_reason': getattr(_choice, 'finish_reason', ''),"
        " 'usage': getattr(resp, 'usage', None).__dict__ if getattr(resp, 'usage', None) else {}}}\n"
        "    print(json.dumps(_envelope, ensure_ascii=False, default=str))\n"
        "except Exception as _e:\n"
        "    print(json.dumps({'judge_error': str(_e), 'candidate_text': '', 'request': {'model': " + json.dumps(judge_model) + ", 'transcript_evidence': _transcript_evidence, 'workspace_evidence': _workspace_evidence}, 'response': {}}))\n"
    )

    retries = _judge_retries()
    judge_dir = (output_dir / "judge") if output_dir else None
    last_error = "judge returned no valid JSON"
    repair_error = ""
    attempt_count = 0
    for attempt in range(1, retries + 2):
        attempt_count = attempt
        attempt_code = runner_code
        if attempt > 1:
            error_detail = (
                f" Validation errors: {repair_error[:2000]}"
                if repair_error
                else ""
            )
            repair = (
                "\n\nYour previous response was invalid."
                + error_detail
                + " Return ONLY one valid JSON object "
                + ("with keys scores, criterion_statuses, claim_reviews and notes. " if evidence_aware else "with keys scores and notes. ")
                + (claim_review_shape + " " if evidence_aware else "")
                + "Do not use Markdown, prose, or tool-call text."
            )
            attempt_code = runner_code.replace(
                "_prompt = " + json.dumps(prompt),
                "_prompt = " + json.dumps(prompt + repair),
            )
        if judge_dir is None:
            raw, err = _exec_container_python(
                task_id, attempt_code, transcript_container_path,
            )
        else:
            raw, err = _exec_container_python(
                task_id, attempt_code, transcript_container_path,
                audit_dir=judge_dir,
            )
        envelope = raw if isinstance(raw, dict) else {}
        candidate_text = envelope.get("candidate_text", "") if "candidate_text" in envelope else ""
        if not candidate_text and isinstance(envelope.get("scores"), dict):
            candidate_text = json.dumps(envelope, ensure_ascii=False)
        parsed = None
        parse_error = ""
        if candidate_text:
            try:
                parsed = parse_json_candidate(candidate_text)
            except (TypeError, ValueError) as exc:
                parse_error = str(exc)
        validated_scores = None
        validation_error = ""
        if isinstance(parsed, dict):
            if evidence_aware:
                try:
                    semantic_result = validate_semantic_response(parsed, rubric_criteria,
                        claim_review_keys=claim_review_keys)
                    validated_scores = semantic_result[1]
                except ValueError as exc:
                    validation_error = str(exc)
            else:
                validated_scores, validation_error = _validate_rubric_scores(parsed, rubric_criteria)
        attempt_error = (
            validation_error
            or err
            or envelope.get("judge_error")
            or parse_error
            or "judge returned no valid JSON"
        )
        if judge_dir:
            request_data = envelope.get("request", {}) if envelope else {}
            if not request_data:
                request_data = {
                    "model": judge_model,
                    "max_tokens": judge_max_tokens,
                    "metric_profile": metric_profile,
                }
            response_data = envelope.get("response", {}) if envelope else {}
            if err:
                response_data = {**response_data, "runner_error": err}
            if validated_scores is not None:
                parsed_data = {"schema_status": "valid", "value": parsed}
            elif isinstance(parsed, dict):
                parsed_data = {
                    "schema_status": "mismatch",
                    "schema_error": validation_error,
                    "value": parsed,
                }
            else:
                parsed_data = {
                    "schema_status": "parse_error",
                    "schema_error": attempt_error,
                    "candidate_text": candidate_text,
                }
            write_attempt(
                judge_dir, attempt, request_data, response_data, parsed_data,
            )
        if isinstance(parsed, dict) and validated_scores is not None:
            canonical = {**parsed, "scores": validated_scores}
            score, breakdown, notes = (semantic_result if evidence_aware else
                _align_rubric_scores(task_id, canonical, rubric_criteria))
            if judge_dir:
                _finalize_judge_summary(
                    judge_dir,
                    status="success",
                    attempt_count=attempt,
                    selected_attempt=attempt,
                )
            return score, breakdown, notes
        last_error = attempt_error
        repair_error = validation_error
        logger.warning("[%s] Judge attempt %d/%d invalid: %s", task_id, attempt, retries + 1, last_error)
        if "PPT_RENDER_FAILED" in last_error or "WEB_VISUAL_EVIDENCE_FAILED" in last_error:
            break
    if judge_dir:
        _finalize_judge_summary(
            judge_dir,
            status="failed",
            attempt_count=attempt_count,
            selected_attempt=None,
            error=last_error,
        )
    logger.error("[%s] LLM rubric judge failed: %s", task_id, last_error)
    if evidence_aware:
        return None, {}, f"judge failed: {last_error}"
    return 0.0, {c["key"]: 0.0 for c in rubric_criteria}, f"judge failed: {last_error}"


def _run_grading_v2(
    *,
    task_id: str,
    automated_checks: str,
    output_dir: Path,
    extra_env: str,
    lobster_env: list[str] | None,
    transcript_container_path: str,
    write_error_score: bool,
    llm_judge_rubric: str,
    rubric_criteria: list[dict],
    grading_weights: dict,
    metric_profile: str,
    task_definition_id: str = "",
    judge_evidence: dict | None = None,
    rule_python: str = "python3",
    cli_evidence_pages: bool = False,
    missing_report_pair: tuple[str, ...] = (),
) -> dict:
    """v2 path: rule checks + declarative LLM rubric, weight-combined.

    Produces a score.json where rule checkpoints are prefixed `automated.`
    and LLM criteria `llm_judge.` (canonical keys), plus a `_grading` block
    recording sub-scores and weights. For a valid run, overall_score is the
    weighted mean; an evaluator-invalid run keeps its partial weighted value
    in `_grading.partial_overall_score` but exposes overall_score=0 so the
    batch total includes the invalid outcome.
    """
    logger.info("[%s] Starting v2 grading (rules + rubric)...", task_id)

    # ---- website runtime part: deterministic browser evidence ----
    website_runtime: dict = {}
    website_runtime_error = ""
    if metric_profile == WEBSITE_METRIC_PROFILE:
        mark_scoring_stage("website_checks")
        from .website_checks import merge_website_evidence, run_website_checks

        website_runtime, website_runtime_error = run_website_checks(
            task_id,
            task_definition_id or task_id,
            output_dir,
            timeout_seconds=limit_scoring_timeout(_grading_timeout_seconds()),
        )
        if website_runtime is None:
            website_runtime = {}
        if (
            not website_runtime_error
            and website_runtime.get("status") in {"candidate_failed", "evaluator_failed"}
        ):
            website_runtime_error = str(website_runtime.get("error") or "")
        if website_runtime_error:
            logger.warning("[%s] Website runtime checks failed: %s", task_id, website_runtime_error)

    # ---- rule part (optional; may be empty for pure-LLM tasks) ----
    auto_score, auto_breakdown = 0.0, {}
    has_rules = bool(automated_checks.strip())
    if has_rules:
        mark_scoring_stage("rule_grading")
        from . import declared_rule_review
        from functools import partial
        definition_id = task_definition_id or task_id
        grade = partial(_exec_container_grade, output_dir=output_dir, rule_python=rule_python,
                        task_definition_id=definition_id, cli_evidence_pages=cli_evidence_pages)
        if declared_rule_review.profile_for(definition_id, automated_checks, cli_evidence_pages=cli_evidence_pages):
            raw, err = declared_rule_review.run(task_id,automated_checks,extra_env,lobster_env,
                transcript_container_path,task_definition_id=definition_id,output_dir=output_dir,grade=grade,
                judge=_exec_container_python,model=os.environ.get('JUDGE_MODEL','openai/gpt-5.4'),
                max_tokens=_judge_max_tokens() if os.environ.get('JUDGE_MAX_TOKENS','').strip() else 8192,
                cli_evidence_pages=cli_evidence_pages)
        else:
            raw, err = grade(
                task_id, automated_checks, extra_env, lobster_env,
                transcript_container_path,
            )
        if err:
            logger.error("[%s] v2 rule grading failed: %s", task_id, err)
            if (judge_evidence or {}).get("semantic_status_profile") == EVIDENCE_STATUS_PROFILE:
                scores = finalize_cli_score(None, {}, {}, grading_weights, error="RULE_EVALUATOR_ERROR: " + err)
                _write_score(output_dir, task_id, scores)
                return scores
            return _grading_error(output_dir, task_id, err, write_error_score)
        auto_breakdown = {k: v for k, v in raw.items()
                          if isinstance(v, (int, float)) and k != "overall_score"}
        auto_score = raw.get("overall_score")
        if not isinstance(auto_score, (int, float)):
            auto_score = (sum(auto_breakdown.values()) / len(auto_breakdown)
                          if auto_breakdown else 0.0)

    # ---- LLM rubric part ----
    if metric_profile == WEBSITE_METRIC_PROFILE:
        visual_criteria = [
            criterion for criterion in rubric_criteria
            if criterion.get("primary") == "visual_layout"
        ]
        visual_breakdown: dict = {}
        llm_notes = ""
        runtime_succeeded = (
            website_runtime.get("status") in {"success", "evaluator_failed"}
            and website_runtime.get("status") != "candidate_failed"
        )
        if visual_criteria and runtime_succeeded:
            _, visual_breakdown, llm_notes = _grade_llm_rubric(
                task_id, llm_judge_rubric, visual_criteria, transcript_container_path,
                metric_profile,
                output_dir=output_dir,
                evidence_mode="browser_runtime+visual_llm",
            )
        scores = merge_website_evidence(
            rubric_criteria,
            (website_runtime or {}).get("checks", {}),
            visual_breakdown,
            llm_notes=llm_notes,
            runtime_status=str((website_runtime or {}).get("status") or "evaluator_failed"),
            runtime_error=website_runtime_error,
        )
        if website_runtime_error:
            scores["_grading"]["website_runtime_error"] = website_runtime_error
        _write_score(output_dir, task_id, scores)
        return scores

    llm_score, llm_breakdown, llm_notes = _grade_llm_rubric(
        task_id, llm_judge_rubric, rubric_criteria, transcript_container_path,
        metric_profile,
        output_dir=output_dir,
        judge_evidence=judge_evidence,
    )

    # ---- combine ----
    if (judge_evidence or {}).get("semantic_status_profile") == EVIDENCE_STATUS_PROFILE:
        # Both editions are missing from a verified execution snapshot. The
        # locked rubric assigns zero for unavailable core sections.
        if (missing_report_pair and auto_breakdown.get("c1_files") == 0
                and isinstance(llm_breakdown, EvidenceAwareScores)
                and "c6_readability" in llm_breakdown and llm_breakdown["c6_readability"] is None):
            llm_breakdown["c6_readability"] = 0.0
            llm_breakdown.statuses["c6_readability"] = {"status": "fail",
                "reason": "已核对冻结执行清单，Word 与 PDF 两份候选交付均缺失，核心内容不可用。"}
        scores = finalize_cli_score(auto_score if has_rules else None, auto_breakdown,
            llm_breakdown, grading_weights,
            error=llm_notes if not isinstance(llm_breakdown, EvidenceAwareScores) else None)
        scores["_grading"]["llm_notes"] = llm_notes
        if has_rules and '_score_policy' in raw:
            try:
                policy=validate_original_work_order_policy(raw['_score_policy'])
            except ValueError as exc:
                scores=finalize_cli_score(auto_score,auto_breakdown,llm_breakdown,grading_weights,error=str(exc))
            else:
                scores['_grading']['final_total_policy']=policy
                if scores['overall_score'] is not None:
                    scores['overall_score']=min(scores['overall_score'],policy['upper_bound'])
        _write_score(output_dir, task_id, scores)
        return scores
    scores = _combine_v2(
        auto_score if has_rules else None, auto_breakdown,
        llm_score, llm_breakdown, llm_notes, grading_weights, rubric_criteria,
        metric_profile,
    )
    _write_score(output_dir, task_id, scores)
    return scores


def format_scores(task_id: str, scores: dict) -> str:
    if "error" in scores and not any(
        isinstance(v, (int, float)) for v in scores.values()
    ):
        return f"[{task_id}] Grading error: {scores['error']}"
    lines = [f"\n{'='*60}", f"  {task_id}", f"{'='*60}"]

    for k, v in scores.items():
        if isinstance(v, (int, float)):
            bar = "█" * int(v * 10) + "░" * (10 - int(v * 10))
            lines.append(f"  {bar} {v:.2f}  {k}")

    lines.append("=" * 60)
    return "\n".join(lines)

def print_summary(results: list[dict], category: str, output_dir: Path, model_name: str) -> None:
    print(f"\n{'#'*60}")
    print(f"  Summary Report — {category}")
    print(f"{'#'*60}")

    all_scores: dict[str, float] = {}
    for r in results:
        task_id = r["task_id"]
        scores = r['scores']
        if not scores:
            if r.get("error"):
                print(f"  ✗ {task_id}: {r['error']}")
            elif r.get("scoring_status") == "pending":
                print(f"  - {task_id}: 等待独立评分（执行已结束）")
            else:
                print(f"  - {task_id}: No scores")
            continue
        if scores.get("_grading", {}).get("mode") == EVIDENCE_STATUS_PROFILE and scores.get("overall_score") is None:
            print(f"  ! {task_id}: 评测证据不足或评测异常，分数保留空值")
            continue
        numeric_dict = {k: v for k, v in scores.items() if isinstance(v, (int, float))}
        
        if not numeric_dict:
            if "error" in scores:
                print(f"  ✗ {task_id}: Grading error {scores['error']}")
            else:
                print(f"  - {task_id}: No valid numeric scores")
            continue

        avg = sum(numeric_dict.values()) / len(numeric_dict)
        status = "!" if r.get("error") or scores.get("error") else "✓"
        note = ""
        if r.get("error"):
            note = f" agent_error={r['error']}"
        elif scores.get("error"):
            note = f" grading_error={scores['error']}"
        print(f"  {status} {task_id}: avg {avg:.2f}  ({len(numeric_dict)} items){note}")

        final_score_val = numeric_dict.get('overall_score', avg)
        all_scores[task_id] = final_score_val

    if all_scores:
        print(f"\n  Final scores per task:")
        for k, score in sorted(all_scores.items()):
            bar = "█" * int(score * 10) + "░" * (10 - int(score * 10))
            print(f"    {bar} {score:.2f}  {k}")

    print(f"\n  Token usage and cost per task:")
    print(f"    {'Task ID':<55} {'Output Tokens':>12} {'Cost(USD)':>22}")
    print(f"    {'-'*55} {'-'*12} {'-'*22}")
    total_output_tokens = 0
    total_cost_usd = 0.0
    cost_statuses: set[str] = set()
    for r in sorted(results, key=lambda x: x["task_id"]):
        usage = r.get("usage", {})
        out_tok = usage.get("output_tokens", 0)
        cost = usage.get("cost_usd", 0.0)
        total_output_tokens += out_tok
        status = str(usage.get("cost_status") or "reported")
        cost_statuses.add(status)
        if status == "unavailable":
            cost_display = "unavailable"
        elif status == "not_applicable":
            cost_display = "not_applicable"
        else:
            total_cost_usd += cost
            cost_display = f"{cost:.4f}$"
            if status != "reported":
                cost_display += f" ({status})"
        print(f"    {r['task_id']:<55} {out_tok:>12} {cost_display:>22}")
    if "unavailable" in cost_statuses:
        total_cost_display = "unavailable"
    elif cost_statuses and cost_statuses <= {"not_applicable"}:
        total_cost_display = "not_applicable"
    else:
        total_cost_display = f"{total_cost_usd:.4f}$"
        if "estimated" in cost_statuses:
            total_cost_display += " (estimated)"
    print(f"    {'Total':<55} {total_output_tokens:>12} {total_cost_display:>22}")

    summary_path = output_dir / category / f"summary_{model_name}.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    print(f"\n  Summary written to → {summary_path}")
    print("#" * 60)

def extract_usage_from_jsonl(jsonl_path: Path) -> dict:
    totals = {
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
        "cache_write_tokens": 0,
        "total_tokens": 0,
        "cost_usd": 0.0,
        "request_count": 0,
    }
    if not jsonl_path.exists():
        return totals
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if entry.get("type") != "message":
            continue
        msg = entry.get("message", {})
        if msg.get("role") != "assistant":
            continue
        totals["request_count"] += 1
        usage = msg.get("usage", {})
        totals["input_tokens"]       += usage.get("input",       0)
        totals["output_tokens"]      += usage.get("output",      0)
        totals["cache_read_tokens"]  += usage.get("cacheRead",   0)
        totals["cache_write_tokens"] += usage.get("cacheWrite",  0)
        totals["total_tokens"]       += usage.get("totalTokens", 0)
        cost = usage.get("cost", {})
        totals["cost_usd"] += cost.get("total", 0.0)
    totals["cost_usd"] = round(totals["cost_usd"], 6)
    return totals

def print_global_summary(
    results: list[dict],
    output_dir: Path,
    model_name: str,
    timing: dict | None = None,
    pass_threshold: float | None = None,
) -> dict:
    from src.utils.multirun_stats import DEFAULT_PASS_THRESHOLD, aggregate_runs

    effective_pass_threshold = (
        DEFAULT_PASS_THRESHOLD if pass_threshold is None else pass_threshold
    )

    print(f"\n{'#'*60}")
    print(f"  Global Summary Report — ALL CATEGORIES")
    print(f"{'#'*60}")

    # 按 task_id_ori 分组（多轮下同一任务有多个 result）
    grouped: dict[str, list[dict]] = {}
    for r in results:
        tid_ori = r.get("task_id_ori", r["task_id"])  # 兼容旧 result 无 task_id_ori
        grouped.setdefault(tid_ori, []).append(r)

    total_tasks = len(grouped)
    scored_tasks = 0
    missing_score_tasks = 0
    total_score = 0.0
    valid_total_score = 0.0
    valid_scored_tasks = 0
    validity_failure_runs = 0
    validity_failure_tasks: set[str] = set()
    unresolved_score_tasks: set[str] = set()
    pending_score_tasks: set[str] = set()
    pending_unscored_tasks: set[str] = set()

    # 多轮统计（runs > 1 时）
    per_task_stats: dict[str, dict] = {}
    runs_per_task = max((len(runs) for runs in grouped.values()), default=1)

    for tid_ori, runs in grouped.items():
        if any(r.get("scoring_status") == "pending" or (r.get("anomalies") or {}).get("scoring_status") == "pending" for r in runs):
            pending_score_tasks.add(tid_ori)
        # 收集可解析的 overall_score；validity 失败分数仍保留在总平均中。
        scores_list = []
        valid_scores_list = []
        for r in runs:
            scores = r.get("scores", {})
            if scores.get("_grading", {}).get("mode") == EVIDENCE_STATUS_PROFILE and scores.get("overall_score") is None:
                continue
            numeric = {
                k: v
                for k, v in scores.items()
                if isinstance(v, (int, float))
            } if scores else {}
            if not numeric:
                continue
            # 提取 overall_score
            final = numeric.get("overall_score", sum(numeric.values()) / len(numeric) if numeric else 0)
            scores_list.append(final)
            anomalies = r.get("anomalies")
            is_valid = True
            if isinstance(anomalies, dict):
                if "validity_verdict" in anomalies:
                    is_valid = str(anomalies.get("validity_verdict")).upper() == "PASS"
                else:
                    is_valid = not bool(
                        anomalies.get("has_validity_failure")
                        or anomalies.get("needs_review")
                    )
            if is_valid:
                valid_scores_list.append(final)
            else:
                validity_failure_runs += 1
                validity_failure_tasks.add(tid_ori)

        if not scores_list:
            if tid_ori in pending_score_tasks:
                pending_unscored_tasks.add(tid_ori)
            else:
                missing_score_tasks += 1
            if any((r.get('scores') or {}).get('_grading',{}).get('mode') == EVIDENCE_STATUS_PROFILE
                   and (r.get('scores') or {}).get('overall_score') is None for r in runs):
                unresolved_score_tasks.add(tid_ori)
            continue

        # 单轮/多轮分支
        if runs_per_task > 1:
            stats = aggregate_runs(scores_list, effective_pass_threshold)
            per_task_stats[tid_ori] = stats
            total_score += stats["mean"]
            scored_tasks += 1
            if valid_scores_list:
                valid_stats = aggregate_runs(valid_scores_list, effective_pass_threshold)
                valid_total_score += valid_stats["mean"]
                valid_scored_tasks += 1
        else:
            # 单轮：直接取值（保持现有逻辑）
            total_score += scores_list[0]
            scored_tasks += 1
            if valid_scores_list:
                valid_total_score += valid_scores_list[0]
                valid_scored_tasks += 1

    global_denominator = total_tasks - len(unresolved_score_tasks | pending_unscored_tasks)
    global_avg = total_score / global_denominator if global_denominator else None
    if global_avg is not None:
        bar = "█" * int(global_avg * 10) + "░" * (10 - int(global_avg * 10))
        print(f"\n  Completed tasks: {scored_tasks} / {total_tasks}")
        print(f"  Tasks without a valid score.json: {missing_score_tasks}")
        if missing_score_tasks > 0:
            print("  Possible causes: task execution failed, such as OOM, or grading failed.")
        print(f"  Global average (all tasks, validity failures included): {bar} {global_avg:.4f}")
        valid_global_avg = (
            valid_total_score / valid_scored_tasks if valid_scored_tasks else None
        )
        if valid_global_avg is None:
            print("  Valid-result average (PASS only): unavailable")
        else:
            print(f"  Valid-result average (PASS only): {valid_global_avg:.4f}")
        print(
            "  Validity failures included in total: "
            f"{validity_failure_runs} runs / {len(validity_failure_tasks)} tasks"
        )
        if runs_per_task > 1:
            print(f"  Runs per task: {runs_per_task}")
    elif total_tasks and pending_score_tasks:
        print(f"  Completed tasks: {scored_tasks} / {total_tasks}")
        print("  Global average: unavailable (waiting for independent scoring)")
    else:
        print("  No tasks found")
    if pending_score_tasks:
        print(f"  等待独立评分: {len(pending_score_tasks)} tasks; 执行阶段不补零、不判为评分失败")

    total_out_tok = sum(r.get("usage", {}).get("output_tokens", 0) for r in results)
    usage_statuses = {
        str(r.get("usage", {}).get("cost_status") or "reported")
        for r in results
    }
    if "unavailable" in usage_statuses:
        total_cost_display = "unavailable"
    elif usage_statuses and usage_statuses <= {"not_applicable"}:
        total_cost_display = "not_applicable"
    else:
        total_cost = sum(
            r.get("usage", {}).get("cost_usd", 0.0)
            for r in results
            if str(r.get("usage", {}).get("cost_status") or "reported")
            != "unavailable"
        )
        total_cost_display = f"${total_cost:.4f}"
        if "estimated" in usage_statuses:
            total_cost_display += " (estimated)"
    print(f"  Total output tokens: {total_out_tok}   Total cost: {total_cost_display}")

    # 构建 summary JSON
    summary_data = {
        "global_avg": global_avg if total_tasks else None,
        "valid_global_avg": (
            valid_total_score / valid_scored_tasks if valid_scored_tasks else None
        ),
        "task_count": total_tasks,
        "scored_task_count": scored_tasks,
        "missing_score_task_count": missing_score_tasks,
        "pending_scoring_task_count": len(pending_score_tasks),
        "unresolved_score_task_count": len(unresolved_score_tasks),
        "global_avg_denominator": global_denominator,
        "valid_scored_task_count": valid_scored_tasks,
        "validity_failure_run_count": validity_failure_runs,
        "validity_failure_task_count": len(validity_failure_tasks),
        "invalid_scores_included_in_global_avg": True,
        "results": results,
    }

    # 计时段（跑批总耗时 vs 用例执行总耗时；由 run_batch 传入，缺省不写）
    if timing:
        summary_data["timing"] = timing

    # 多轮时追加 multirun 段
    if runs_per_task > 1 and per_task_stats:
        # 宏观统计：mean_of_means / mean_pass_at_k / mean_pass_hat_k
        mean_pass_at_k = sum(s["pass_at_k"] for s in per_task_stats.values()) / len(per_task_stats)
        mean_pass_hat_k = sum(s["pass_hat_k"] for s in per_task_stats.values()) / len(per_task_stats)
        summary_data["multirun"] = {
            "runs_per_task": runs_per_task,
            "pass_threshold": effective_pass_threshold,
            "per_task": per_task_stats,
            "macro": {
                "mean_of_means": global_avg,  # 已经是跨 task 的 mean
                "mean_pass_at_k": mean_pass_at_k,
                "mean_pass_hat_k": mean_pass_hat_k,
            }
        }

    summary_path = output_dir / f"summary_all_{model_name}.json"
    summary_path.write_text(
        json.dumps(summary_data, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    print(f"\n  Global summary written to → {summary_path}")
    print("#" * 60)
    return summary_data
