"""Immutable batch/subset distribution with optional standalone scoring inputs."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import tempfile
import uuid
import zipfile

from .artifacts import _members, _protect, extract_zip, freeze_metadata_files, import_execution, inventory, quarantine_local_metadata, remove_temporary_tree, verify_backup, verify_execution, write_zip_member
from .common import E2EError, atomic_json, digest, file_sha256, inside, load_script, read_json, utc_now
from .compatibility import verify_installed
from .engine import load_batch
from .handoff import export_scoring_context
from .preparation import _revision
from .store import BatchStore
from .export_support import ExportProgress, PACKAGE_MEMBERS, PACKAGE_BYTES, project_web_execution, verify_projection


PACKAGE_SCHEMA = "wildclawbench.sandbox-result-package/v1"
COMPACT_PACKAGE_SCHEMA = "wildclawbench.sandbox-result-package/v2"
PACKAGE_SCHEMAS = {PACKAGE_SCHEMA, COMPACT_PACKAGE_SCHEMA}


def _protect_scoring_contexts(root: Path, index: dict):
    for entry in index["exported"]:
        context = entry.get("scoring_context")
        if not context:
            continue
        context_root = inside(root, context["context_root"])
        unit = context_root / "unit"
        candidates = [context_root / "execution-source", *unit.glob("*/tasks/*/workspace"),
                      *unit.glob("evidence/tasks/*/*/candidate/workspace")]
        for path in candidates:
            if path.is_dir():
                _protect(path, allow_symlinks=True)


def _local_report_inputs(batch: Path, stage: Path, manifest: dict, exported: list[dict]) -> list[dict]:
    """Freeze report inputs using the same preparation code as local Skills."""
    reports = []
    for entry in exported:
        context = entry.get("scoring_context")
        if not context:
            continue
        root = inside(stage, context["context_root"])
        installed = inside(stage, context["installed_skills"])
        if context["scene"] == "general":
            config = read_json(root / "report-config.json")
            assets = manifest["compatibility"]["general"]
            prepare = load_script(installed / "prepare-general-e2e-workspaces/scripts/prepare_general_e2e_workspaces.py", "sandbox_export_report_prepare")
            input_config = {"schema_id": prepare.CONFIG_SCHEMA_ID, "schema_version": 1,
                            "contract_version": prepare.CONTRACT_VERSION, "bundle_protocol": prepare.BUNDLE_PROTOCOL,
                            "batch_id": config["batch_id"], "task_ids": config["units"][0]["task_ids"],
                            "units": config["units"], "judge": config["judge"], "report": config["report"]}
            path = root / "report-input.json"
            atomic_json(path, input_config)
            result = prepare.prepare_batch(inside(batch, assets["dataset_bundle"]),
                                           inside(batch, assets["release_suite"]), path, root / "reports")
            location = Path(result["batch_root"])
        else:
            prepare = load_script(installed / "prepare-web-e2e-workspaces/scripts/prepare_web_e2e_workspaces.py", "sandbox_export_web_report_prepare")
            unit = read_json(root / "unit/manifest.json")
            record = read_json(root / context["score_task_root"] / "execution_record.json")
            harness = unit["harness"]["id"]
            config = prepare.build_report_config(unit["batch_id"], unit["metric_profile"], [harness],
                                                 record["model"]["id"], {}, record.get("reasoning_effort") or "none", {})
            location = root / "report-config.yaml"
            prepare.write_report_config(location, config)
        reports.append({"execution_key": entry["execution"]["key"], "scene": context["scene"],
                        "task_ids": [entry["execution"]["task_id"]],
                        "path": location.relative_to(stage).as_posix()})
    return reports


def _parent_general_report_inputs(batch: Path, stage: Path, manifest: dict, rows: list[dict], exported: list[dict]) -> list[dict]:
    assets = manifest.get("compatibility", {}).get("general")
    if not assets:
        return []
    verify_installed(batch, "general", assets)
    installed = inside(batch, assets["installed_skills"])
    prepare = load_script(installed / "prepare-general-e2e-workspaces/scripts/prepare_general_e2e_workspaces.py", "sandbox_parent_report_prepare")
    configs = {}
    for entry in exported:
        context = entry.get("scoring_context")
        if context and context["scene"] == "general":
            config = read_json(inside(stage, context["context_root"]) / "report-config.json")
            configs.setdefault(entry["execution"]["unit_id"], config["units"][0])
    units = []
    for unit in manifest["units"]:
        if unit["scene"] != "general":
            continue
        public = configs.get(unit["unit_id"]) or {
            "unit_id": unit["unit_id"], "harness": {"id": unit["harness"], "platform": "windows-x86_64", "version": None},
            "model": {"requested_id": unit["model"], "reasoning_effort": unit.get("reasoning_effort")}, "execution_mode": "automatic"}
        units.append({**public, "task_ids": unit["task_ids"]})
    task_ids = [task["task_id"] for task in manifest["tasks"] if task["scene"] == "general"]
    result = []
    unit_ids = {unit["unit_id"] for unit in units}
    for run in sorted({row["run_index"] for row in rows if row["unit_id"] in unit_ids}):
        config = {"schema_id": prepare.CONFIG_SCHEMA_ID, "schema_version": 1,
                  "contract_version": prepare.CONTRACT_VERSION, "bundle_protocol": prepare.BUNDLE_PROTOCOL,
                  "batch_id": batch.name + f"-r{run:04d}", "task_ids": task_ids, "units": units,
                  "judge": dict(prepare.DEFAULT_CODEX_JUDGE), "report": {"title": "General E2E 沙箱执行评测"}}
        parent = stage / "parent-reports/general" / f"run-{run:04d}"
        parent.mkdir(parents=True)
        path = parent / "prepare-plan.json"
        atomic_json(path, config)
        prepared = prepare.prepare_batch(inside(batch, assets["dataset_bundle"]), inside(batch, assets["release_suite"]), path, parent)
        root = Path(prepared["batch_root"])
        # Preserve the verified manifest's historical artifact locks. Report-only
        # consumers use explicit return packages, keeping subset exports scoped.
        shutil.rmtree(root / "packages")
        expected = [row["key"] for row in rows if row["unit_id"] in unit_ids and row["run_index"] == run]
        materialized = [entry["execution"]["key"] for entry in exported if entry.get("scoring_context", {}).get("scene") == "general"
                        and entry["execution"]["run_index"] == run]
        result.append({"scene": "general", "run_index": run, "path": root.relative_to(stage).as_posix(),
                       "task_ids": task_ids, "unit_ids": [unit["unit_id"] for unit in units], "report_only": True,
                       "expected_execution_keys": expected, "materialized_execution_keys": materialized,
                       "coverage_status": "complete" if set(expected) == set(materialized) else "partial"})
    return result


def export_package(batch: Path, output: Path, *, keys: list[str] | None = None, purpose="results", include_unsealed=False,
                   verification_skill: Path | None = None, include_history=False) -> dict:
    if output.exists() or output.with_suffix(output.suffix + ".json").exists():
        raise E2EError("EXPORT_DESTINATION_EXISTS")
    progress = ExportProgress(output)
    progress.update("validate", force=True)
    try:
        result = _export_package(batch, output, keys=keys, purpose=purpose, include_unsealed=include_unsealed,
                                 verification_skill=verification_skill, include_history=include_history, progress=progress)
        progress.update("completed", force=True, status="completed", completed=1, total=1,
                        archive_bytes=output.stat().st_size)
        return result
    except BaseException as error:
        progress.update("failed", force=True, status="failed", error=str(error)[:1000])
        raise


def _export_package(batch: Path, output: Path, *, keys=None, purpose="results", include_unsealed=False,
                    verification_skill=None, include_history=False, progress) -> dict:
    manifest = load_batch(batch)
    if purpose not in {"results", "scoring"}:
        raise E2EError("EXPORT_PURPOSE_INVALID")
    if verification_skill is not None and purpose != "scoring":
        raise E2EError("SUPPLEMENTAL_COLLECTOR_REQUIRES_SCORING_CONTEXT")
    store = BatchStore(batch)
    rows = store.rows()
    if keys and set(keys) - {row["key"] for row in rows}:
        raise E2EError("EXPORT_EXECUTION_SELECTION_UNKNOWN")
    selected = [{**row, "is_final": True, "execution_version": row.get("execution_version", 1)}
                for row in rows if not keys or row["key"] in keys]
    selected_scope = [row["key"] for row in selected]
    current_attempts = {row["key"]: row["attempt_id"] for row in selected}
    if include_history:
        selected = [row for row in store.versions() if row["key"] in current_attempts]
    web_tasks = {task["task_id"] for task in manifest["tasks"] if task.get("scene") == "web"}
    compact = any(row["task_id"] in web_tasks for row in selected)
    schema = COMPACT_PACKAGE_SCHEMA if compact else PACKAGE_SCHEMA
    if output.exists() or output.with_suffix(output.suffix + ".json").exists():
        raise E2EError("EXPORT_DESTINATION_EXISTS")
    output.parent.mkdir(parents=True, exist_ok=True)
    directory = tempfile.mkdtemp(prefix=".sandbox-export-", dir=output.parent)
    scratch_paths = []
    try:
        stage = Path(directory).resolve()
        rows_exported = []
        skill_roots = {}
        task_inputs = []
        if compact:
            progress.update("prepare", total=len(selected))
            verify_installed(batch, "web", manifest["compatibility"]["web"])
        progress.update("prepare", force=True, completed=0, total=len(selected), omitted_entries=0, omitted_bytes=0)
        selected_ids = {row["task_id"] for row in selected}
        for task in manifest["tasks"]:
            if task["task_id"] in selected_ids and task.get("input_root"):
                source = inside(batch, task["input_root"])
                target = stage / "task-inputs" / task["task_id"]
                shutil.copytree(source, target)
                task_inputs.append({"task_id": task["task_id"], "path": target.relative_to(stage).as_posix()})
        for position, row in enumerate(selected, 1):
            progress.update(task_id=row["task_id"], force=True)
            execution = inside(batch, row["execution_root"])
            if not (execution / "backups/backup-receipt.json").exists():
                if keys and not include_unsealed:
                    raise E2EError("SELECTED_EXECUTION_NOT_SEALED")
                continue
            projected = row["task_id"] in web_tasks
            receipt = read_json(execution / "backups/backup-receipt.json") if projected else verify_backup(execution)[0]
            capsule_id = digest(receipt["identity"])
            capsule = stage / "capsules" / capsule_id
            scratch = None
            verified_source = None
            if projected:
                scratch = Path(tempfile.mkdtemp(prefix=".export-source-", dir=output.parent))
                scratch_paths.append(scratch)
                original, projection = project_web_execution(execution, capsule, scratch / "original", progress)
                verified_source = (scratch / "original", original)
                progress.update(omitted_entries=progress.value["omitted_entries"] + projection["omitted_entries"],
                                omitted_bytes=progress.value["omitted_bytes"] + projection["omitted_bytes"])
            else:
                capsule.mkdir(parents=True)
                shutil.copyfile(inside(execution, receipt["archive"]), capsule / "execution-original.zip")
                exported_receipt = {**receipt, "archive": "execution-original.zip"}
                atomic_json(capsule / "receipt.json", exported_receipt)
            entry = {"execution": row, "capsule": capsule.relative_to(stage).as_posix(), "identity": receipt["identity"]}
            if projected:
                entry["projection"] = "projection.json"
            supplements = []
            for relative in row.get("supplemental_executions", []):
                source = inside(batch, relative)
                supplemental = read_json(source / "backups/backup-receipt.json") if projected else verify_backup(source)[0]
                if any(supplemental["identity"].get(key) != value for key, value in receipt["identity"].items()):
                    raise E2EError("SUPPLEMENTAL_EXECUTION_IDENTITY_MISMATCH")
                target = capsule / "supplements" / digest(supplemental["identity"])
                if projected:
                    with tempfile.TemporaryDirectory(prefix=".export-supplement-", dir=output.parent) as tmp:
                        try:
                            _, extra = project_web_execution(source, target, Path(tmp) / "original", progress)
                        finally:
                            remove_temporary_tree(Path(tmp))
                    supplements.append({"capsule": target.relative_to(stage).as_posix(), "identity": supplemental["identity"],
                                        "projection": "projection.json"})
                else:
                    target.mkdir(parents=True)
                    shutil.copyfile(inside(source, supplemental["archive"]), target / "execution-original.zip")
                    atomic_json(target / "receipt.json", {**supplemental, "archive": "execution-original.zip"})
                    supplements.append({"capsule": target.relative_to(stage).as_posix(), "identity": supplemental["identity"]})
            entry["supplements"] = supplements
            if purpose == "scoring" and (execution / "execution-ready.json").exists():
                context_root = stage / "contexts" / capsule_id
                context = export_scoring_context(batch, row["key"], context_root, verification_skill=verification_skill,
                                                 attempt_id=row["attempt_id"], verified_source=verified_source,
                                                 installed_verified=projected)
                skill_source = Path(context["installed_skills"])
                scene = context["scene"]
                if scene not in skill_roots:
                    target = stage / "skills" / scene
                    shutil.copytree(skill_source, target, ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
                    skill_roots[scene] = target.relative_to(stage).as_posix()
                entry["scoring_context"] = {**context, "context_root": context_root.relative_to(stage).as_posix(),
                                             "installed_skills": skill_roots[scene]}
                # Export-derived paths are relative; original execution bytes stay intact.
                local_handoff = {**read_json(context_root / "handoff.json"), "installed_skills": skill_roots[scene]}
                atomic_json(context_root / "handoff.json", local_handoff)
            elif purpose == "scoring":
                entry["scoring_unavailable_reason"] = "EXECUTION_NOT_READY_FOR_SCORING"
            rows_exported.append(entry)
            if scratch:
                remove_temporary_tree(scratch)
            progress.update(completed=position, force=True)
        if not rows_exported and not include_unsealed:
            raise E2EError("NO_SEALED_EXECUTIONS_TO_EXPORT")
        atomic_json(stage / "parent-batch.json", manifest)
        index = {"schema": schema, "parent_batch_id": batch.name, "parent_batch_sha256": digest(manifest),
                 "purpose": purpose, "created_at": utc_now(), "parent_scope": [row["key"] for row in rows],
                 "selected_scope": selected_scope, "task_inputs": task_inputs,
                 "version_policy": "all" if include_history else "final-only", "current_attempts": current_attempts,
                 "exported": rows_exported,
                 "unavailable_executions": [{"execution": row, "reason": "EXECUTION_NOT_SEALED" if row["key"] in selected_scope else "NOT_SELECTED"} for row in rows
                                            if (row["key"], row["attempt_id"]) not in {(entry["execution"]["key"], entry["execution"]["attempt_id"]) for entry in rows_exported}],
                 "not_exported": [row["key"] for row in rows if (row["key"], row["attempt_id"]) not in {(entry["execution"]["key"], entry["execution"]["attempt_id"]) for entry in rows_exported}]}
        final_exported = [entry for entry in rows_exported if entry["execution"].get("is_final", True)]
        index["local_reports"] = _local_report_inputs(batch, stage, manifest, final_exported) if purpose == "scoring" else []
        index["parent_reports"] = _parent_general_report_inputs(batch, stage, manifest, rows, final_exported) if purpose == "scoring" else []
        index["exporter_revision"] = _revision(Path(__file__).resolve().parents[2])
        if compact:
            index["workspace_export_policy"] = {"profile": "skill-runtime-filtered-v1",
                "omitted_entries": progress.value["omitted_entries"], "omitted_bytes": progress.value["omitted_bytes"],
                "original_backups": "retained-on-server", "source_provenance": "capsule/source-receipt.json and source-seal.json"}
        atomic_json(stage / "package-index.json", index)
        (stage / "LOCAL_START.md").write_text(
            "# 本地评分与报告接续\n\n"
            "本包保留完整父范围、原生文本与轨迹、产物和回执。Web下载副本按已验收Skill策略排除node_modules、.cache、.vite；"
            "完整备份保留在服务器，包内source-receipt、source-seal和projection记录来源及剔除范围，不冒充逐字完整原件。\n\n"
            "在本地 WildClawBench 环境使用 eval/run_e2e.py import --workspace-root <本地工作根> "
            "--archive <本ZIP> 完成成员校验、恢复和路径映射。也可通过 --receipt 提供外部校验回执。\n\n"
            "读取生成的 import-receipt.json 中 scoring_contexts。每项 context_root 是本题标准材料，"
            "installed_skills 是包内冻结 Skill 的本机路径。按相应 orchestrate-general-e2e 或 "
            "orchestrate-web-e2e Skill 建立独立单题评分项目，再由 report-general-e2e 或 report-web-e2e "
            "使用 import-receipt.json 的 local_reports 对应输入。General 的 path 是标准单题 batch-root，"
            "评分后使用 run-general-e2e 的 package-return / import-return / select-import，再交 report-general-e2e。"
            "Web 的 path 是报告 YAML，将单题完整 submission.json 所在目录交 report-web-e2e 并显式传 --config。\n\n"
            "各 context 的 unit_root、scoring_package、execution_record 等路径相对 context_root。"
            "context_root 和 installed_skills 已映射为本机绝对路径。原包及评分输入保留只读，"
            "评分运行目录、回传包和报告应放在本地工作根的新目录。\n\n"
            "local_reports 按单题接续，保持原 batch/unit/run/attempt 身份。整批比较需按 parent-batch.json、"
            "parent_scope 和 not_exported 检查覆盖。General 多个单题来源使用 report-general-e2e 的"
            " selected_report.py 显式选择来源包，Web 分单元、run 与 Profile 生成报告。"
            "成功题与未封存题的覆盖分别记录，不将缺失材料补作有效分数。\n\n"
            "parent_reports 提供按 run 分组的完整父 General 范围报告元数据。"
            "将单题标准回传导入为显式来源后，使用其 path 作为 selected_report.py 的 batch-root，"
            "按 task_ids 和 expected_execution_keys 检查完整范围。report_only 元数据保留历史输入制品锁，"
            "各单题的完整评分输入位于 scoring_contexts。\n\n"
            "purpose=results 只提供原始执行资料。purpose=scoring 另提供成功题的标准评分输入和冻结 Skill。"
            "失败题的 scoring_unavailable_reason、部分轨迹和原始失败资料随包保留。\n",
            encoding="utf-8")
        progress.update("inventory", force=True, task_id=None)
        descriptor = os.open(stage / "package-integrity.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
        with os.fdopen(descriptor, "w", encoding="utf-8") as integrity:
            freeze_metadata_files(stage)
            _protect(stage, allow_symlinks=True)
            files = [row for row in inventory(stage, allow_symlinks=True,
                on_entry=lambda row, count: progress.update(completed=count)) if row["path"] != "package-integrity.json"]
            if len(files) + 1 > PACKAGE_MEMBERS or sum(row.get("size", 0) for row in files) > PACKAGE_BYTES:
                raise E2EError("RESULT_PACKAGE_LIMIT_EXCEEDED_BEFORE_COMPRESSION")
            json.dump({"schema": schema, "entries": files}, integrity, ensure_ascii=False, separators=(",", ":"))
            integrity.flush()
            os.fsync(integrity.fileno())
        temporary = output.with_name("." + output.name + "." + uuid.uuid4().hex + ".tmp")
        files.append({"path": "package-integrity.json", "kind": "file",
                      "size": (stage / "package-integrity.json").stat().st_size})
        total_bytes = sum(row.get("size", 0) for row in files)
        if total_bytes > PACKAGE_BYTES:
            raise E2EError("RESULT_PACKAGE_LIMIT_EXCEEDED_BEFORE_COMPRESSION")
        progress.update("compress", force=True, total=total_bytes, completed=0, unit="bytes")
        try:
            completed = 0
            with zipfile.ZipFile(temporary, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as archive:
                for row in files:
                    if row["kind"] in {"directory", "symlink"}:
                        write_zip_member(archive, stage, row)
                        completed += row.get("size", 0)
                    else:
                        path = inside(stage, row["path"])
                        info = zipfile.ZipInfo.from_file(path, row["path"])
                        info.compress_type = zipfile.ZIP_STORED if path.suffix.lower() in {".zip", ".png", ".jpg", ".jpeg", ".woff2", ".mp4"} else zipfile.ZIP_DEFLATED
                        info._compresslevel = 1
                        with path.open("rb") as source, archive.open(info, "w", force_zip64=True) as target:
                            while chunk := source.read(1024 * 1024):
                                target.write(chunk); completed += len(chunk)
                                progress.update(completed=completed, archive_bytes=temporary.stat().st_size)
                    progress.update(completed=completed, archive_bytes=temporary.stat().st_size)
            progress.update("verify", force=True, total=total_bytes, completed=0, unit="bytes")
            _verify_package(temporary, progress=progress)
            temporary.rename(output)
        finally:
            temporary.unlink(missing_ok=True)
    finally:
        progress.update("cleanup", force=True)
        for scratch in scratch_paths:
            if scratch.exists():
                remove_temporary_tree(scratch)
        try:
            remove_temporary_tree(Path(directory))
        except OSError as error:
            atomic_json(output.parent / (Path(directory).name + "-cleanup.json"), {
                "schema": "wildclawbench.temporary-cleanup-deferred/v1", "retained_path": directory,
                "error": str(error), "created_at": utc_now()})
    receipt = {"schema": schema, "archive": output.name, "archive_sha256": file_sha256(output),
               "purpose": purpose, "parent_batch_id": batch.name, "execution_count": len(rows_exported)}
    atomic_json(output.with_suffix(output.suffix + ".json"), receipt, create=True)
    return receipt


def _verify_package(path: Path, *, progress=None) -> dict:
    import hashlib
    with zipfile.ZipFile(path) as archive:
        members = _members(archive, allow_symlinks=True, max_members=PACKAGE_MEMBERS, max_bytes=PACKAGE_BYTES)
        document = json.loads(archive.read("package-integrity.json"))
        if document.get("schema") not in PACKAGE_SCHEMAS:
            raise E2EError("RESULT_PACKAGE_SCHEMA_UNSUPPORTED")
        entries = document["entries"]
        if len({row["path"] for row in entries}) != len(entries):
            raise E2EError("RESULT_PACKAGE_DUPLICATE_ENTRY")
        if set(members) != {row["path"] for row in entries} | {"package-integrity.json"}:
            raise E2EError("RESULT_PACKAGE_MEMBER_SET_MISMATCH")
        completed = 0
        for row in entries:
            info = members[row["path"]]
            if info.is_dir() != (row["kind"] == "directory"):
                raise E2EError("RESULT_PACKAGE_MEMBER_TYPE_MISMATCH")
            link = (info.external_attr >> 16) & 0o170000 == 0o120000
            if link != (row.get('kind') == 'symlink') or row.get('kind') not in {'file', 'directory', 'symlink'}:
                raise E2EError('RESULT_PACKAGE_MEMBER_TYPE_MISMATCH')
            if link and archive.read(info).decode('utf-8') != row.get('target'):
                raise E2EError('RESULT_PACKAGE_LINK_TARGET_MISMATCH')
            if row["kind"] in {'file', 'symlink'}:
                if info.file_size != row["size"]:
                    raise E2EError("RESULT_PACKAGE_MEMBER_SIZE_MISMATCH")
                h = hashlib.sha256()
                with archive.open(info) as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        h.update(chunk)
                        completed += len(chunk)
                        if progress:
                            progress.update(completed=completed)
                if h.hexdigest() != row["sha256"]:
                    raise E2EError("RESULT_PACKAGE_MEMBER_DRIFT: " + row["path"])
        index = json.loads(archive.read("package-index.json"))
        parent = json.loads(archive.read("parent-batch.json"))
        if index.get("schema") != document["schema"] or digest(parent) != index.get("parent_batch_sha256"):
            raise E2EError("RESULT_PACKAGE_PARENT_BINDING_INVALID")
        return index


def import_package(archive: Path, receipt_path: Path | None, workspace: Path) -> dict:
    index = _verify_package(archive)
    receipt = read_json(receipt_path) if receipt_path else {
        "schema": index["schema"], "archive": archive.name, "archive_sha256": file_sha256(archive),
        "purpose": index["purpose"], "parent_batch_id": index["parent_batch_id"]}
    if receipt.get("schema") != index["schema"] or file_sha256(archive) != receipt.get("archive_sha256"):
        raise E2EError("RESULT_PACKAGE_ARCHIVE_INVALID")
    imports = workspace / "imports"
    imports.mkdir(parents=True, exist_ok=True)
    destination = imports / receipt["archive_sha256"]
    local_receipt = destination / "import-receipt.json"
    if local_receipt.exists():
        previous = read_json(local_receipt)
        if previous.get("archive_sha256") != receipt["archive_sha256"]:
            raise E2EError("IMPORT_DESTINATION_CONFLICT")
        with zipfile.ZipFile(archive) as source:
            entries = json.loads(source.read("package-integrity.json"))["entries"]
        observed_links = {row['path']: row for row in inventory(destination, allow_symlinks=True) if row['kind'] == 'symlink'}
        for entry in entries:
            if entry['kind'] == 'symlink' and observed_links.get(entry['path']) != entry:
                raise E2EError('IMPORTED_PACKAGE_INPUT_DRIFT')
            if entry["kind"] == "file":
                path = inside(destination, entry["path"])
                if not path.is_file() or path.stat().st_size != entry["size"] or file_sha256(path) != entry["sha256"]:
                    raise E2EError("IMPORTED_PACKAGE_INPUT_DRIFT")
        for entry in index["exported"]:
            for capsule_entry in [entry, *entry.get("supplements", [])]:
                capsule = inside(destination, capsule_entry["capsule"])
                if capsule_entry.get("projection"):
                    verify_projection(capsule)
                expected_archive = "execution-export.zip" if capsule_entry.get("projection") else "execution-original.zip"
                capsule_receipt = read_json(capsule / "receipt.json")
                if capsule_receipt["archive"] != expected_archive:
                    raise E2EError("IMPORTED_CAPSULE_ARCHIVE_PATH_INVALID")
                execution = capsule / "execution"
                imported_receipt = verify_execution(execution)
                if imported_receipt["identity"] != capsule_entry["identity"] or imported_receipt["archive_sha256"] != capsule_receipt["archive_sha256"]:
                    raise E2EError("IMPORTED_CAPSULE_BINDING_DRIFT")
        _protect_scoring_contexts(destination, index)
        return {**previous, "status": "already_imported"}
    temporary = imports / (".import-" + uuid.uuid4().hex)
    try:
        extract_zip(archive, temporary, readonly_data=True, allow_symlinks=True,
                    max_members=PACKAGE_MEMBERS, max_bytes=PACKAGE_BYTES)
        _protect_scoring_contexts(temporary, index)
        with zipfile.ZipFile(archive) as source:
            expected = json.loads(source.read("package-integrity.json"))["entries"]
        expected_files = {row["path"] for row in expected if row["kind"] == "file"} | {"package-integrity.json"}
        quarantine_local_metadata(temporary, expected_files, imports / ".local-metadata" / uuid.uuid4().hex, allow_symlinks=True)
        for row in expected:
            if row["kind"] == "file" and file_sha256(inside(temporary, row["path"])) != row["sha256"]:
                raise E2EError("EXTRACTED_RESULT_PACKAGE_DRIFT: " + row["path"])
        contexts = []
        for entry in index["exported"]:
            for capsule_entry in [entry, *entry.get("supplements", [])]:
                capsule = inside(temporary, capsule_entry["capsule"])
                capsule_receipt = read_json(capsule / "receipt.json")
                if capsule_receipt["identity"] != capsule_entry["identity"]:
                    raise E2EError("IMPORTED_CAPSULE_IDENTITY_MISMATCH")
                expected_archive = "execution-export.zip" if capsule_entry.get("projection") else "execution-original.zip"
                if capsule_receipt["archive"] != expected_archive:
                    raise E2EError("IMPORTED_CAPSULE_ARCHIVE_PATH_INVALID")
                if capsule_entry.get("projection"):
                    verify_projection(capsule)
                import_execution(capsule / expected_archive, capsule / "receipt.json", capsule / "execution")
            if entry.get("scoring_context"):
                context = entry["scoring_context"]
                contexts.append({**context, "context_root": str(inside(destination, context["context_root"])),
                                 "installed_skills": str(inside(destination, context["installed_skills"]))})
        local = {"schema": index["schema"], "status": "imported", "archive_sha256": receipt["archive_sha256"],
                 "parent_batch_id": index["parent_batch_id"], "purpose": index["purpose"],
                 "execution_count": len(index["exported"]), "scoring_contexts": contexts,
                 "local_reports": [{**row, "path": str(inside(destination, row["path"]))} for row in index.get("local_reports", [])],
                 "parent_reports": [{**row, "path": str(inside(destination, row["path"]))} for row in index.get("parent_reports", [])],
                 "imported_at": utc_now()}
        atomic_json(temporary / "import-receipt.json", local)
        temporary.rename(destination)
    finally:
        if temporary.exists():
            remove_temporary_tree(temporary)
    return local
