"""Versioned execution contracts shared by scripts, Skills and platform adapters."""

from __future__ import annotations

from . import attention, custom_models, doubao_serial, execution_templates, interruption, preprocessing

from collections import Counter
from datetime import datetime
import json
import os
from pathlib import Path
import socket
from urllib.parse import urlsplit

from .common import E2EError, digest, file_sha256, inside, read_json
from .scenarios import workflow_warmup
from .screenshots import screenshots
from .preparation import (
    canonical_script,
    normalize_plan,
    general_workspace_links,
    _general_catalog,
    _current_general,
    _web_catalog,
    _select,
    _revision,
)

API_VERSION = 1
TERMINAL_PHASES = {"COMPLETED", "FAILED", "CANCELLED", "NEEDS_ATTENTION"}


def envelope(kind: str, data: dict) -> dict:
    return {
        "schema": "wildclawbench.e2e-api/v1",
        "api_version": API_VERSION,
        "type": kind,
        "data": data,
    }


def profiles() -> list[dict]:
    """Operators may publish template/model metadata with the executor release."""
    source = os.environ.get("WCB_E2E_CAPABILITIES_FILE")
    from .controller_catalog import default_profiles, validate_model_options
    values = read_json(Path(source))["profiles"] if source else default_profiles()
    from .backend import execution_harnesses
    registered = {entry["harness"] for entry in execution_harnesses()}

    result = []
    for value in values:
        row = dict(value)
        validate_model_options(row)
        if "desktop_runtime" in row:
            custom_models.validate_desktop_runtime(row["desktop_runtime"], row.get("harness"))
        if not all(
            row.get(key)
            for key in (
                "id",
                "harness",
                "template",
                "models",
                "reasoning_efforts",
                "scenarios",
            )
        ):
            raise E2EError("EXECUTOR_PROFILE_INVALID")
        if "chatgpt_scoring_auth" in row and (
            row["harness"] != "chatgpt-desktop"
            or row["chatgpt_scoring_auth"] not in ("gateway", "subscription")
        ):
            raise E2EError("CHATGPT_SCORING_AUTH_PROFILE_INVALID")
        row["enabled"] = bool(
            row.get("enabled", True)
            and row.get("backend", "agentcube") == "agentcube" and row["harness"] in registered
        )
        result.append(row)
    return result


def describe(repo: Path) -> dict:
    from .backend import execution_harnesses
    from .legal_policy import snapshot as legal_policy
    from .backup_recovery import CAPABILITY as backup_capability
    return {
        "legal_acceptance_policy": legal_policy(),
        "supported_api_versions": [API_VERSION],
        "engine_revision": _revision(repo),
        "execution_harnesses": execution_harnesses(),
        "capabilities": [
            "execution-harness-registry-v1",
            "catalog",
            "legal-business-acceptance-v1",
            "case-library-v1",
            "managed-case-source-v1",
            "managed-judge-templates-v1",
            "managed-agentcube-templates-v1",
            "preflight",
            "runtime-preflight",
            "relative-workspace-symlinks-v1",
            "environment-context-v2",
            "observed-windows-client-v1",
            "workbuddy-permission",
            "environment-status",
            "windows-astudio-scoring-environment-v1",
            preprocessing.CAPABILITY,
            preprocessing.PROMPT_CAPABILITY,
            preprocessing.INDEPENDENT_PROMPT_CAPABILITY,
            preprocessing.PROMPT_STEP_CAPABILITY,
            preprocessing.PREFIX_CAPABILITY,
            preprocessing.ACODE_LABEL_CAPABILITY,
            preprocessing.UPLOAD_STEP_CAPABILITY,
            preprocessing.LOGIN_CAPABILITY,
            "windows-preprocess-validation",
            "managed-preprocess-validation-template-v1",
            "execution",
            "qwenwork-reasoning-v1",
            doubao_serial.CAPABILITY,
            custom_models.CAPABILITY,
            custom_models.REASONING_CAPABILITY,
            custom_models.RUNTIME_PROFILE_CAPABILITY,
            custom_models.RUNTIME_OPTIONS_CAPABILITY,
            "case-round-rerun-v1",
            "execution-selection-rerun-v1",
            custom_models.WORKBUDDY_REPAIR_CAPABILITY,
            execution_templates.RERUN_CAPABILITY,
            "execution-rerun-runtime-v1",
            "execution-rerun-independent-concurrency-v1",
            "execution-round-intent-v1",
            "execution-rerun-registration-status-v1",
            "scoring-round-withdrawal-v1",
            "case-attention-isolation-v1",
            interruption.CAPABILITY,
            attention.CAPABILITY,
            attention.BATCH_CAPABILITY,
            attention.CREATION_CAPABILITY,
            "execution-recovery-upgrade-v1",
            "execution-recovery-completion-v1",
            "dispatch-controls-v1",
            "failed-sandbox-retention-v1",
            "execution-version-history-v1",
            "execution-version-history-batch-v1",
            backup_capability,
            "versioned-result-export-v1",
            "events",
            "artifacts",
            "resume",
            "creation-reconciliation",
            "cancel",
            "restore",
            "offline-export",
            "compact-web-export-v1",
            "export-progress-v1",
            "offline-parent-report-inputs",
            "headless-general-scoring",
            "agentcube-desktop-scoring-v1",
            "desktop-general-scoring-skill-binding-v1",
            "explicit-scoring-release-v1",
            "desktop-scoring-unlimited-concurrency-v1",
            "agentcube-desktop-scoring-effort-v1",
            "agentcube-desktop-scoring-models-v1",
            "agentcube-chatgpt-desktop-scoring-v1",
            "agentcube-chatgpt-subscription-scoring-v1",
            "canonical-general-reports",
            "canonical-general-round-reports",
            "confirmed-candidate-failure-zero-v1",
            "candidate-retry-report-v1", "candidate-retry-report-v2",
        ],
        "scenarios": [
            {"id": "general", "display_name": "通用场景", "dataset_required": True},
            {"id": "legal", "display_name": "晓法法律", "dataset_required": True, "runtime_scene": "general"},
            {"id": "workflow", "display_name": "Workflow", "dataset_required": True, "runtime_scene": "general"},
            {"id": "web", "display_name": "Web站点", "dataset_required": False},
            {"id": "all", "display_name": "通用与Web", "dataset_required": True},
        ],
        "profiles": profiles(),
        "parameters": [
            {
                "key": "failure_retention_seconds",
                "display_name": "异常沙箱保留时间（秒，0为立即回收）",
                "value_type": "integer",
                "default": 1800,
                "minimum": 0,
                "maximum": 86400,
            },
            {
                "key": "execution_concurrency",
                "display_name": "执行并发",
                "value_type": "integer",
                "default": 3,
                "minimum": 1,
            },
            {
                "key": "runs",
                "display_name": "每题run数",
                "value_type": "integer",
                "default": 1,
                "minimum": 1,
            },
            {
                "key": "timeout_override",
                "display_name": "执行预算（秒）",
                "value_type": "integer",
                "default": 10800,
                "minimum": 1,
            },
        ],
        "contracts": {
            name: f"schemas/e2e-api-v1/{name}.schema.json"
            for name in ("plan", "snapshot", "event", "artifact", "package")
        },
    }


def catalog(repo: Path, scenario: str = "general", dataset: str | None = None,
            library_dataset: str | None = None) -> dict:
    if library_dataset:
        from src.case_catalog import index
        group = index(repo, library_dataset, dataset)["datasets"][0]
        if group["scene"] != scenario or "e2e" not in group["modes"]:
            raise E2EError("CASE_LIBRARY_MODE_UNSUPPORTED")
        categories = Counter(row["category"] for row in group["cases"])
        return {"datasets": group["releases"], "cases": group["cases"],
                "categories": [{"id": key, "count": value} for key, value in categories.items()],
                "profiles": profiles()}

    from .dataset_assets import maintained_releases
    datasets = []
    for dataset_id, manifest in maintained_releases(repo, scenario="general" if scenario == "all" else scenario).items():
        datasets.append(
            {
                "id": dataset_id,
                "digest": manifest["dataset_digest"],
                "task_count": manifest["task_count"],
            }
        )
    tasks = []
    if scenario in {"general", "legal", "workflow", "all"} and dataset:
        from eval_general_e2e.datasets.catalog import load_registered_dataset
        release = load_registered_dataset(repo, dataset).definition.dataset_id
        if release not in {row["id"] for row in datasets}:
            raise E2EError("CASE_LIBRARY_SCENARIO_MISMATCH")
        tasks.extend(_general_catalog(repo, dataset)[0])
    if scenario in {"web", "all"}:
        web = canonical_script(
            repo,
            "web-e2e",
            "prepare-web-e2e-workspaces",
            "prepare_web_e2e_workspaces.py",
        )
        tasks.extend(_web_catalog(repo, web))
    cases = [
        {
            key: task.get(key)
            for key in (
                "task_id",
                "name",
                "scene",
                "category",
                "difficulty",
                "modality",
                "tags",
                "dataset",
                "metric_profile",
            )
        }
        for task in tasks
    ]
    categories = Counter(task["category"] for task in tasks)
    return {
        "datasets": datasets,
        "cases": cases,
        "categories": [
            {"id": key, "count": value} for key, value in categories.items()
        ],
        "profiles": profiles(),
    }


def resolve(
    repo: Path, raw: dict
) -> tuple[dict, list[dict], dict, dict | None, object]:
    from src.case_catalog import dataset_entry, releases, runnable
    plan = normalize_plan(raw)
    selection = plan['selection']
    if source := selection.get('case_source'):
        if selection['scenario'] != 'general' or selection.get('library_dataset') or selection.get('dataset'):
            raise E2EError('MANAGED_CASE_SOURCE_SELECTION_CONFLICT')
        from src.managed_cases.bundle import e2e_tasks
        if set(source) != {'path', 'sha256'}:
            raise E2EError('MANAGED_CASE_SOURCE_INVALID')
        path = Path(source['path']).resolve(strict=True)
        selected, members, manifest = e2e_tasks(path, source['sha256'], path.parent / ('compiled-' + source['sha256']))
        requested = selection.get('task_ids') or []
        if requested:
            if set(requested) - {row['task_id'] for row in selected}: raise E2EError('TASK_SELECTION_UNKNOWN_IDS')
            selected = [row for row in selected if row['task_id'] in requested]
        web = canonical_script(repo, 'web-e2e', 'prepare-web-e2e-workspaces', 'prepare_web_e2e_workspaces.py')
        return plan, selected, members, manifest, web
    selection = plan["selection"]
    library_dataset = selection.get("library_dataset")
    if library_dataset:
        entry = dataset_entry(repo, library_dataset)
        if entry["scene"] != selection["scenario"] or "e2e" not in entry["modes"]:
            raise E2EError("CASE_LIBRARY_MODE_UNSUPPORTED")
        if selection.get("dataset") and selection["dataset"] not in {item["id"] for item in releases(repo, entry)}:
            raise E2EError("CASE_LIBRARY_RELEASE_UNKNOWN")
        if entry.get("web_release"):
            selection = plan["selection"] = {**selection, "dataset": entry["web_release"]["id"]}
    web = canonical_script(
        repo, "web-e2e", "prepare-web-e2e-workspaces", "prepare_web_e2e_workspaces.py"
    )
    tasks, members, manifest = [], {}, None
    from .scenarios import runtime_scene
    scene = runtime_scene(plan["selection"]["scenario"])
    if scene in {"general", "all"}:
        if library_dataset and not selection.get("dataset"):
            general, members, manifest = _current_general(repo, library_dataset, selection, web)
        else:
            general, members, manifest = _general_catalog(repo, selection["dataset"])
            from .dataset_assets import maintained_releases
            source_scene = "general" if selection["scenario"] == "all" else selection["scenario"]
            if manifest["dataset_id"] not in maintained_releases(repo, scenario=source_scene):
                raise E2EError("CASE_LIBRARY_SCENARIO_MISMATCH")
        tasks.extend(general)
    if scene in {"web", "all"}:
        tasks.extend(_web_catalog(repo, web, library_dataset))
    eligible = [task for task in tasks if runnable(task.get("tags") or [], selection.get("include_drafts", False))]
    selected = eligible if library_dataset and scene == "general" and not selection.get("dataset") else _select(eligible, selection, repo, web)
    for task in selected:
        if task["scene"] == "web":
            source = task["source"]
            if "workspace_lock_sha256" in source:
                from src.wildclawbench_web3d.releases import verify_files
                verify_files(repo, task["task_id"], source)
            parsed = web.parse_task(repo, task["task_id"])
            if (parsed["task_source"] != source["task_path"] or parsed["task_sha256"] != source["task_sha256"]
                    or parsed["metric_profile"] != task["metric_profile"]
                    or ("workspace_path" in source and parsed["workspace"] != (repo / source["workspace_path"]).resolve())):
                raise E2EError("WEB_SOURCE_CHANGED_DURING_PREPARATION")
            source["workspace_sha256"] = parsed["workspace_sha256"]
    if len({task["task_id"] for task in selected}) != len(selected):
        raise E2EError("CROSS_SCENE_TASK_ID_AMBIGUOUS")
    return plan, selected, members, manifest, web


def check_unit_profiles(units, tasks):
    from .controller_catalog import matching_profiles, model_options
    issues = []
    warnings = []
    published = profiles()
    for unit in units:
        binding = unit.get("template_binding")
        matches = matching_profiles(published, unit)
        if len(matches) != 1:
            issues.append(
                {"code": "EXECUTOR_PROFILE_UNAVAILABLE", "unit_id": unit["unit_id"]}
            )
            continue
        profile = matches[0]
        if profile.get("template_binding") and (
                binding != profile["template_binding"] or profile["template"] != unit["template"]):
            issues.append({"code": "EXECUTOR_TEMPLATE_RUNTIME_BINDING_MISMATCH", "unit_id": unit["unit_id"]})
            continue
        if binding and "desktop_runtime" in binding and (
            profile["template"] != unit["template"]
            or profile.get("template_namespace") != binding["namespace"]
            or profile.get("controller_revision") != binding["waa_revision"]
            or profile.get("image_digest") != binding["image_digest"]
            or profile.get("desktop_runtime") != binding["desktop_runtime"]
        ):
            issues.append({"code": "EXECUTOR_TEMPLATE_RUNTIME_BINDING_MISMATCH", "unit_id": unit["unit_id"]})
            continue
        if unit["harness"] == "chatgpt-desktop" and unit.get("chatgpt_permission", "ask for approval") != profile.get("default_permission", "ask for approval"):
            issues.append({"code": "CHATGPT_DESKTOP_PERMISSION_NOT_PUBLISHED", "unit_id": unit["unit_id"]})
        if unit.get("custom_model"):
            if not custom_models.supported(profile):
                issues.append({"code": "CUSTOM_MODEL_TEMPLATE_UNSUPPORTED", "unit_id": unit["unit_id"]})
        elif unit["model"].casefold().startswith(("custom/","third-party/")) or "://" in unit["model"]:
            issues.append({"code":"CUSTOM_TESTED_MODELS_NOT_SUPPORTED","unit_id":unit["unit_id"]})
        elif unit["model"] not in {model["id"] for model in profile["models"]}:
            if profile.get("allow_unlisted_builtin_models"):
                warnings.append({"code":"BUILTIN_MODEL_REQUIRES_NATIVE_MENU_READBACK","unit_id":unit["unit_id"]})
            else: issues.append({"code": "MODEL_NOT_PUBLISHED", "unit_id": unit["unit_id"]})
        if unit.get("custom_model"):
            allowed_efforts = custom_models.allowed_efforts(unit)
        else:
            allowed_efforts, _ = model_options(profile, unit["model"])
        if unit.get("max_mode") and not profile.get("max_mode_supported",False):
            issues.append({"code":"WORKBUDDY_MAX_MODE_NOT_PUBLISHED","unit_id":unit["unit_id"]})
        effort = unit.get("reasoning_effort")
        if not unit.get("custom_model") and effort is None:
            effort = "none"
        if effort is not None and effort not in allowed_efforts:
            issues.append(
                {"code": "REASONING_NOT_PUBLISHED", "unit_id": unit["unit_id"]}
            )
        selected_scenarios = {task["scene"] for task in tasks}
        if not selected_scenarios.issubset(profile["scenarios"]):
            issues.append(
                {"code": "SCENARIO_NOT_PUBLISHED", "unit_id": unit["unit_id"]}
            )
    return issues, warnings


def preflight(repo: Path, raw: dict, config_path: Path | None = None, *, check_runtime: bool = False) -> dict:
    plan, tasks, members, _, _ = resolve(repo, raw)
    preprocess_selection = preprocessing.selection(plan["units"], tasks)
    issues, warnings = check_unit_profiles(plan["units"], tasks)
    for task in tasks:
        if task["scene"] == "general":
            try:
                general_workspace_links(task, members)
            except E2EError as error:
                issues.append({'task_id': task['task_id'], 'code': str(error).split(':', 1)[0], 'message': str(error)})
            contract = json.loads(
                members[task["bundle"]["execution_contract_path"]].data
            )
            for key in ("env", "skills", "warmup"):
                value = str(contract.get(key, "")).strip()
                if key == "warmup" and workflow_warmup(task, value):
                    path = "tasks/" + task["task_id"] + "/execution/exec/prepare.py"
                    if path not in members or members[path].kind != "file":
                        issues.append({"task_id": task["task_id"], "code": "WF50_WARMUP_FILE_MISSING"})
                    continue
                if value.casefold() not in {
                    "",
                    "none",
                    "null",
                    "n/a",
                    "无",
                    "{}",
                    "[]",
                }:
                    issues.append(
                        {
                            "task_id": task["task_id"],
                            "code": "TASK_RUNTIME_REQUIREMENT_NEEDS_ADAPTER",
                            "requirement": key,
                        }
                    )
    runtime_checks = {"credentials": "not_checked", "dns": "not_checked"}
    config = None
    if config_path or check_runtime:
        from .agentcube import AgentCubeConfig

        try:
            config = AgentCubeConfig.load(config_path, for_execution=True)
            runtime_checks["credentials"] = "passed"
        except E2EError as exc:
            if not check_runtime:
                raise
            runtime_checks["credentials"] = "failed"
            issues.append({"code": "AGENTCUBE_RUNTIME_CONFIG_INVALID", "message": str(exc)})
    if config:
        if any(unit["harness"] == "chatgpt-desktop" for unit in plan["units"]):
            if not config.chatgpt_gateway_url:
                issues.append({"code": "CHATGPT_GATEWAY_URL_REQUIRED"})
            if not os.environ.get("WCB_CHATGPT_API_KEY", "").strip():
                issues.append({"code": "WCB_CHATGPT_API_KEY_REQUIRED"})
        if any(
            config.required_expire_ttl(unit["timeout_override"], preprocessing.budget(unit), plan.get("failure_retention_seconds", 0)) > config.expire_ttl
            for unit in plan["units"]
        ):
            issues.append({"code": "PLATFORM_TTL_TOO_SHORT_FOR_TIMEOUT"})
        if check_runtime:
            runtime_checks["dns"] = "passed"
            checked = set()
            for field in ("workload_manager_url", "router_url"):
                try:
                    endpoint = urlsplit(getattr(config, field))
                    host = endpoint.hostname
                    if host in checked:
                        continue
                    checked.add(host)
                    if not host:
                        raise OSError("endpoint has no hostname")
                    socket.getaddrinfo(host, endpoint.port or (443 if endpoint.scheme == "https" else 80),
                                       type=socket.SOCK_STREAM)
                except (OSError, ValueError):
                    runtime_checks["dns"] = "failed"
                    issues.append({"code": "AGENTCUBE_ENDPOINT_UNRESOLVABLE", "field": field,
                                   "message": "沙箱平台地址无法解析，请检查地址及公司内网或 VPN 连接"})
    if check_runtime and plan["selection"].get("library_dataset") == "wf50":
        from . import workflow_bundle
        if workflow_bundle.enabled():
            files = {}
            public = read_json(workflow_bundle.PUBLIC_LOCK)
            try:
                for task in tasks:
                    task_id = task["task_id"]
                    if task_id in public:
                        path = f"tasks/{task_id}/execution/exec/requirements-windows.txt"
                        if path not in members or members[path].kind != "file":
                            raise E2EError("WF50_PUBLIC_REQUIREMENTS_MISSING")
                        files.update(workflow_bundle.public_spec(task_id, members[path].data)["files"])
                workflow_bundle.check_files(files)
                runtime_checks["workflow_execution"] = "passed" if files else "stdlib"
            except E2EError as error:
                runtime_checks["workflow_execution"] = "failed"
                issues.append({"code": str(error).split(":")[0],
                               "message": "Workflow 公开执行环境校验失败，请检查离线依赖包和题库版本"})
    groups = {(task["scene"], task["metric_profile"]) for task in tasks}
    return {
        "valid": not issues,
        "runtime_checks": runtime_checks,
        "warnings": warnings,
        "issues": issues,
        "plan": preprocessing.public_plan(plan),
        "plan_sha256": digest(preprocessing.public_plan(plan)),
        "selection_sha256": digest(tasks),
        "selected_task_count": len(tasks),
        "draft_task_count": sum("draft" in (task.get("tags") or []) for task in tasks),
        "unit_count": len(plan["units"]) * len(groups),
        "planned_execution_count": len(tasks) * len(plan["units"]) * plan["runs"],
        **preprocess_selection,
        "cases": [
            {
                key: task.get(key)
                for key in (
                    "task_id",
                    "name",
                    "scene",
                    "category",
                    "dataset",
                    "metric_profile",
                )
            }
            for task in tasks
        ],
    }


def public_event(row: dict, batch_id: str) -> dict:
    return {
        "api_version": API_VERSION,
        "batch_id": batch_id,
        "cursor": row["sequence"],
        "at": row["at"],
        "event_type": row["type"],
        "execution_key": row.get("key"),
        "payload": row.get("details", {}),
    }


def events(batch: Path, after: int) -> dict:
    from .engine import load_batch
    from .store import BatchStore

    load_batch(batch)
    rows = [public_event(row, batch.name) for row in BatchStore(batch).events(after)]
    return {
        "batch_id": batch.name,
        "events": rows,
        "cursor": rows[-1]["cursor"] if rows else after,
    }


def snapshot(batch: Path, *, execution_rows=None) -> dict:
    from .attention import reconciled_dispatch
    from .diagnostic_snapshot import public_folder
    from .engine import load_batch
    from .store import BatchStore
    from .retention import retained

    manifest = load_batch(batch)
    raw = BatchStore(batch).summary()
    units = {unit["unit_id"]: unit for unit in manifest["units"]}
    tasks = {task["task_id"]: task for task in manifest["tasks"]}
    executions = []
    history = BatchStore(batch).history_summary()
    for row in raw["executions"] if execution_rows is None else execution_rows:
        execution = inside(batch, row["execution_root"])
        source = execution / "original"
        pointer = execution.parent.parent / "restores" / row["attempt_id"] / "current.json"
        legacy_pointer = execution.parent.parent / "restores/current.json"
        if not pointer.exists() and legacy_pointer.exists():
            legacy = read_json(legacy_pointer)
            if row.get("execution_version", 1) == 1 or legacy.get("identity", {}).get("attempt_id") == row["attempt_id"]:
                pointer = legacy_pointer
        if pointer.exists():
            restoration = read_json(pointer)
            receipt = read_json(execution / "backups/backup-receipt.json")
            restored = Path(restoration["destination"]).resolve()
            if (
                restoration["identity"] != receipt["identity"]
                or restoration["source_archive_sha256"] != receipt["archive_sha256"]
                or not restored.is_relative_to(
                    (execution.parent.parent / "restores").resolve()
                )
                or file_sha256(restored / ".execution-seal.json")
                != receipt["seal_sha256"]
            ):
                raise E2EError("RESTORED_ARTIFACT_SOURCE_INVALID")
            source = restored
        ready_path = execution / "execution-ready.json"
        ready = read_json(ready_path) if ready_path.exists() else {}
        backup = execution / "backups/backup-receipt.json"
        final = source / "final-response.md"
        binding_path = source / "metadata/native-binding.json"
        binding = read_json(binding_path) if binding_path.exists() else {}
        error = row.get("error")
        prompt_check = error.get("prompt_verification") if isinstance(error, dict) else None
        prompt_check = prompt_check or binding.get("prompt_transport")
        for collected in ("collect", "failure-quiesced-collect"):
            diagnostics = source / collected / "evidence/diagnostics.json"
            if diagnostics.is_file():
                detail = read_json(diagnostics)
                failure = detail.get("failure")
                if failure:
                    if isinstance(failure, dict) and failure.get("stage") == "wait_task_completion":
                        pending = detail.get("background_pending_count")
                        if type(pending) is int and pending >= 0:
                            failure = {**failure, "background_pending_count": pending,
                                       "awaiting_parent_final": detail.get("awaiting_parent_final") is True}
                    error = {**(error or {}), "product_failure": failure}
        trace_status = ready.get("trace_status")
        if not trace_status:
            if any((source / "native").glob("*/*.jsonl")):
                trace_status = "partial"
            else:
                trace_status = "missing" if source.exists() else "unavailable"
        references = []
        diagnostic = public_folder(execution, row)
        if diagnostic is not None:
            references.append({"kind": "unverified_snapshot",
                               "path": diagnostic.relative_to(batch).as_posix(), "is_dir": True})
        dispatch = reconciled_dispatch(execution, row)
        review = row.get("delivery_review")
        if review and row["phase"] == "FAILED":
            review_path = inside(batch, review["review_root"])
            if review_path.parent != execution.parent or not review_path.name.startswith(row["attempt_id"] + "-review-"):
                raise E2EError("WORKBUDDY_DELIVERY_DRIFT")
            for kind, name in (("diagnostic_response", "final-response.md"), ("delivery_receipt", "review.json")):
                path = inside(review_path, name)
                if path.is_file():
                    references.append({"kind": kind, "path": path.relative_to(batch).as_posix(), "is_dir": False})
        for kind, path in (
            *screenshots(source).items(),
            ("original_backup", execution / "backups/execution-original.zip"),
            ("backup_receipt", backup),
            ("final_response", final),
            ("diagnostic_response", source / "failure-quiesced-collect/evidence/final.txt"),
            ("trace", source / "trace"),
            ("trace", source / "native/failure-quiesced"),
            ("workspace", source / "collect/workspace"),
            ("failure_workspace", source / "failure-quiesced-collect/workspace"),
        ):
            if path.exists():
                references.append(
                    {
                        "kind": kind,
                        "path": path.relative_to(batch).as_posix(),
                        "is_dir": path.is_dir(),
                    }
                )
        start, finish = row.get("dispatch_armed_at"), row.get("finished_at")
        duration = None
        try:
            if start and finish:
                seconds = (datetime.fromisoformat(finish) - datetime.fromisoformat(start)).total_seconds()
                if seconds >= 0:
                    duration = seconds
        except (TypeError, ValueError):
            pass
        history_count, first_completed = history.get(row["key"], (0, None))
        version = row.get("execution_version", 1)
        if first_completed is not None and first_completed > version:
            first_completed = None
        executions.append(
            {
                "execution_key": row["key"],
                "task_id": row["task_id"],
                "name": tasks[row["task_id"]].get("name") or row["task_id"],
                "unit_id": row["unit_id"],
                "run_index": row["run_index"],
                "attempt_id": row["attempt_id"],
                "execution_version": row.get("execution_version", 1),
                "history_count": history_count,
                "first_completed_version": first_completed or (version if row["phase"] == "COMPLETED" else None),
                "is_final": row.get("is_final", True),
                "executor_revision": row.get("executor_revision") or manifest.get("source_revision"),
                **({"collector_revision": row["collector_revision"], "recovery_id": row["recovery_id"]}
                   if row.get("recovery_id") else {}),
                **({"run_options": row["run_options"]} if row.get("run_options") else {}),
                **({"sandbox_template_override": row["sandbox_template_override"]}
                   if row.get("sandbox_template_override") else {}),
                "previous_attempt_id": row.get("previous_attempt_id"),
                "started_at": start, "finished_at": finish, "duration_seconds": duration,
                "stage": row["phase"],
                **({"dispatch_wait_reason": row["dispatch_wait_reason"]}
                   if row["phase"] == "PENDING" and row.get("dispatch_wait_reason") else {}),
                "terminal": row["phase"] in TERMINAL_PHASES
                and (row["phase"] == "NEEDS_ATTENTION" or not row["resource_held"] or retained(row)),
                "resource_held": row["resource_held"],
                **({"sandbox_retention": row["sandbox_retention"]} if row.get("sandbox_retention") else {}),
                "session_id": row.get("session_id"),
                **({"attention_reconciliation": {
                    key: row["attention_reconciliation"][key]
                    for key in ("status", "sandbox_disposition", "checked_at")
                }} if (row.get("attention_reconciliation") or {}).get("status") == "not_dispatched" else {}),
                "error": error,
                **({"reconciled_dispatch": dispatch} if dispatch else {}),
                **({"preprocessing": row["preprocess_receipt"]} if row.get("preprocess_receipt") else {}),
                **({"prompt_verification": {key: prompt_check[key] for key in (
                    "status", "reason", "transforms", "native_message_sha256",
                    "effective_prompt_sha256", "decoded_text_sha256"
                ) if key in prompt_check}} if isinstance(prompt_check, dict)
                    and prompt_check.get("profile") == "astudio-effective-prompt/v1" else {}),
                **({"prompt_plugins": row["prompt_plugin_witness"]} if row.get("prompt_plugin_witness") else {}),
                **({'client_identity':{key:row['client_identity'].get(key) for key in
                    ('profile','product_version','executable_sha256','running_path_verified','observed_at','status','stage','reason')}}
                   if row.get('client_identity') else {}),
                **({"prompt": {key: value for key, value in row["prompt"].items()
                               if key in {"changed", "plugin_mentions", "prefix", "base_prompt_sha256", "effective_prompt_sha256"}}}
                   if row.get("prompt") else {}),
                "harness": units[row["unit_id"]]["harness"],
                "requested_model": units[row["unit_id"]]["model"],
                **({"custom_model": custom_models.report_binding(units[row["unit_id"]]["custom_model"])}
                   if units[row["unit_id"]].get("custom_model") else {}),
                "actual_model": ready.get("actual_model")
                or binding.get("actual_model"),
                "reasoning_effort": units[row["unit_id"]].get("reasoning_effort"),
                "max_mode": units[row["unit_id"]].get("max_mode"),
                **({"workbuddy_full_access": units[row["unit_id"]]["workbuddy_full_access"]}
                   if "workbuddy_full_access" in units[row["unit_id"]] else {}),
                "scene": tasks[row["task_id"]].get("scene", "general"),
                "trace_completeness": trace_status,
                "backup_status": "verified" if backup.exists() else "pending",
                **({"delivery_review": row["delivery_review"]} if row.get("delivery_review") else {}),
                **({"recovered_from_backup_sha256": row["backup_recovery"]["archive_sha256"],
                    "backup_sha256": ready.get("backup_sha256")}
                   if row.get("backup_recovery") and row["phase"] == "COMPLETED" else {}),
                "exportable": backup.exists(),
                "artifact_root": str(source.relative_to(batch))
                if source.exists()
                else str(execution.relative_to(batch)),
                "final_response": str(final.relative_to(batch))
                if final.is_file()
                else None,
                "artifacts": references,
            }
        )
    counts = Counter(row["stage"] for row in executions)
    terminal = all(row["terminal"] for row in executions)
    held = sum(row["resource_held"] for row in executions)
    execution_held = raw.get("execution_resources_held", held)
    lease = raw.get("controllers", {}).get("execution") or {}
    interrupted = lease.get("lease_status") != "fresh" and any(
        row["stage"] in {"PENDING", "NEEDS_ATTENTION"}
        and not row.get("attention_reconciliation")
        and (row.get("error") or {}).get("code") == interruption.ERROR for row in executions
    )
    unverified = any(row["stage"] == "NEEDS_ATTENTION" and not row.get("attention_reconciliation") for row in executions)
    state = "running"
    if interrupted or (unverified and (terminal or lease.get('lease_status') != 'fresh')) or (
        execution_held and all(row["stage"] in TERMINAL_PHASES for row in executions)
    ):
        state = "needs_attention"
    elif terminal:
        if counts.get("COMPLETED") == len(executions):
            state = "completed"
        elif counts.get("CANCELLED") == len(executions):
            state = "cancelled"
        else:
            state = "partial" if counts.get("COMPLETED") else "failed"
    elif counts.get("PENDING") == len(executions):
        state = "prepared"
    from src.dispatch_control import read as dispatch_intent
    intent = dispatch_intent(batch)
    if terminal and intent['desired']=='cancelled' and not counts.get('NEEDS_ATTENTION'):
        state='cancelled'
    if not terminal and intent['desired'] == 'paused':
        state = 'pausing' if lease.get('lease_status') == 'fresh' else 'paused'
    actions = (
        ["export"] if terminal or any(row["exportable"] for row in executions) else []
    )
    if lease.get("lease_status") != "fresh":
        if not terminal and not interrupted:
            actions.append("resume")
        if held:
            actions.append("cleanup")
        if any(row["exportable"] for row in executions):
            actions.append("restore")
    if not terminal:
        actions.append("cancel")
    return {
        "batch_id": batch.name,
        "state": state,
        "terminal": terminal,
        "observed_at": raw["observed_at"],
        "engine": manifest.get("engine")
        or {"revision": manifest.get("source_revision")},
        "plan_sha256": digest(manifest["plan"]),
        "plan": {
            key: value
            for key, value in manifest["plan"].items()
            if not key.startswith("scoring_")
        },
        "units": manifest["units"],
        "executions": executions,
        "counts": dict(counts),
        "total": len(executions),
        "finished": sum(row["terminal"] for row in executions),
        "resource_held": raw["resource_held"],
        "execution_resources_held": execution_held,
        "attention_resources_held": raw.get('attention_resources_held', 0),
        "retained_sandboxes_held": raw.get("retained_sandboxes_held", 0),
        "retained_sandboxes": raw.get("retained_sandboxes", []),
        "allowed_actions": actions,
        "controllers": raw.get("controllers", {}),
    }


def execution_history(batch: Path, execution_key: str) -> dict:
    from .store import BatchStore
    versions = BatchStore(batch).versions(execution_key)
    return {"execution_key": execution_key,
            "versions": sorted(snapshot(batch, execution_rows=versions)["executions"],
                               key=lambda row: row["execution_version"], reverse=True)}


def execution_histories(batch: Path, execution_keys: list[str]) -> dict:
    """Project several immutable version chains from one execution-store read."""
    from .store import BatchStore
    grouped = {key: [] for key in execution_keys}
    if not grouped or len(grouped) != len(execution_keys):
        raise E2EError("EXECUTION_KEYS_INVALID")
    rows = [row for row in BatchStore(batch).versions() if row["key"] in grouped]
    if {r["key"] for r in rows if r["is_final"]} != grouped.keys():
        raise E2EError("EXECUTION_KEY_UNKNOWN")
    for entry in snapshot(batch, execution_rows=rows)["executions"]:
        grouped[entry["execution_key"]].append(entry)
    return {"histories": {key: sorted(entries, key=lambda row: row["execution_version"], reverse=True)
                          for key, entries in grouped.items()}}


def artifacts(batch: Path, path: str = "", content: bool = False) -> dict:
    allowed = {"units", "inputs", "batch.json", "selection.json", "exports"}
    if path and Path(path).parts[0] not in allowed:
        raise E2EError("ARTIFACT_OUTSIDE_PUBLIC_ROOT")
    target = inside(batch, path) if path else batch
    if target.is_symlink():
        raise E2EError("ARTIFACT_SYMLINK_UNSUPPORTED")
    if content:
        if not target.is_file() or target.stat().st_size > 1024 * 1024:
            raise E2EError("ARTIFACT_TEXT_TOO_LARGE_OR_MISSING")
        return {
            "path": path,
            "content": target.read_text(encoding="utf-8"),
            "size": target.stat().st_size,
        }
    paths = sorted(target.iterdir()) if target.is_dir() else [target]
    result = []
    for item in paths:
        if (
            item.name.startswith(".")
            or item.is_symlink()
            or (not path and item.name not in allowed)
        ):
            continue
        kind = "file"
        if item.name == "final-response.md":
            kind = "final_response"
        elif item.name.startswith("rollout-") or item.name in {
            "transcript.jsonl",
            "trace-index.json",
        }:
            kind = "trace"
        elif item.suffix == ".zip":
            kind = "backup"
        result.append(
            {
                "path": item.relative_to(batch).as_posix(),
                "name": item.name,
                "kind": kind,
                "is_dir": item.is_dir(),
                "size": item.stat().st_size if item.is_file() else None,
                "sha256": file_sha256(item)
                if item.is_file() and not item.is_symlink()
                else None,
                "source": "native_rollout" if kind == "final_response" else "executor",
                "completeness": "directory" if item.is_dir() else "present",
            }
        )
    return {"batch_id": batch.name, "path": path, "artifacts": result}
