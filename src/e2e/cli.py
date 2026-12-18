"""Public CLI for the gated AgentCube integration."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import uuid

from .io_limits import scheduler
from .common import E2EError, atomic_json, identifier, inside, read_json


def _workspace(parser):
    parser.add_argument("--workspace-root", required=True, type=Path)


def _batch(parser):
    _workspace(parser)
    parser.add_argument("--batch-id", required=True)


def _agentcube(parser):
    parser.add_argument("--agentcube-config", type=Path)


def _batch_root(args):
    return args.workspace_root.expanduser().resolve() / "batches" / identifier(args.batch_id, "batch_id")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="WildClawBench 沙箱端到端执行入口")
    parser.add_argument("--api-version", type=int, choices=(1,))
    commands = parser.add_subparsers(dest="command", required=True)
    describe = commands.add_parser("describe", help="查询执行器协议与能力")
    describe.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    catalog = commands.add_parser("catalog", help="查询数据集与任务目录")
    catalog.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    catalog.add_argument("--scenario", choices=("general", "legal", "workflow", "web", "all"), default="general")
    catalog.add_argument("--dataset")
    catalog.add_argument("--library-dataset")
    preflight = commands.add_parser("preflight", help="检查执行计划，返回实际任务范围")
    preflight.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    preflight.add_argument("--plan", type=Path, required=True)
    preflight.add_argument("--check-runtime", action="store_true", help="额外检查运行凭据、TTL 和沙箱平台域名解析，不创建沙箱")
    _agentcube(preflight)
    asset = commands.add_parser("inspect-preprocess-asset", help="校验端到端环境预处理附件")
    asset.add_argument("--file", type=Path, required=True)
    asset.add_argument("--name", required=True)
    asset.add_argument("--kind", required=True)
    validation = commands.add_parser("validate-preprocess", help="在专用 Windows 沙箱中验证预处理方案")
    validation.add_argument("--request", required=True, type=Path)
    validation.add_argument("--workspace-root", required=True, type=Path)
    _agentcube(validation)
    events = commands.add_parser("events", help="按游标只读查询执行事件")
    _batch(events)
    events.add_argument("--after-cursor", type=int, default=0)
    artifacts = commands.add_parser("artifacts", help="查询公开产物清单或读取文本")
    _batch(artifacts)
    artifacts.add_argument("--path", default="")
    artifacts.add_argument("--content", action="store_true")
    poc = commands.add_parser("poc", help="复现显式参考 BVT，记录严格 POC 证据")
    poc.add_argument("--workspace-root", required=True, type=Path)
    poc.add_argument("--reference-script", required=True, type=Path, help="受信任的 astudio-bvt.py 绝对路径")
    poc.add_argument("--agentcube-config", type=Path)
    poc.add_argument("--template")
    poc.add_argument("--batch-id")
    poc.add_argument("--keep-on-failure", action="store_true")
    poc.add_argument("--trust-env", action="store_true", help="显式继承系统代理；默认直连内网平台")
    status = commands.add_parser("status", help="只读查看批次或 POC 状态")
    status.add_argument("--workspace-root", required=True, type=Path)
    status.add_argument("--batch-id", required=True)
    run = commands.add_parser("run", help="准备并执行 General/Web 沙箱批次")
    _workspace(run)
    _agentcube(run)
    run.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    run.add_argument("--batch-id")
    run.add_argument("--plan", type=Path)
    run.add_argument("--scenario", choices=("general", "legal", "workflow", "web", "all"))
    run.add_argument("--dataset")
    selection = run.add_mutually_exclusive_group()
    selection.add_argument("--task", type=Path)
    selection.add_argument("--task-id", action="append", default=[])
    selection.add_argument("--category", action="append", default=[])
    run.add_argument("--tag", action="append", default=[])
    run.add_argument("--exclude-tag", action="append", default=[])
    run.add_argument("--modality", choices=("pure-text", "multimodal"))
    run.add_argument("--harness")
    run.add_argument("--model")
    run.add_argument("--reasoning-effort", type=str.lower, help="Use a reasoning tier published for the selected model")
    run.add_argument("--template")
    run.add_argument("--workbuddy-full-access", action=argparse.BooleanOptionalAction, default=None,
                     help="为 WorkBuddy 明确启用或关闭完全访问权限")
    run.add_argument("--concurrency", "--parallel", type=int, help="批次沙箱并发，默认 3")
    run.add_argument("--runs", type=int, help="每题独立 run 数，默认 1")
    run.add_argument("--timeout-override", type=int, help="统一覆盖 wgui 运行预算（秒），默认 10800")
    run.add_argument("--failure-retention-seconds", type=int, help="异常沙箱保留秒数；平台新批次默认1800，旧计划缺省为0")
    run.add_argument("--scoring-mode", choices=("streaming", "batch"))
    run.add_argument("--scoring-concurrency", type=int, help="评分槽位，默认 3")
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--expected-selection-sha256")
    run.add_argument("--preprocess-asset-dir", type=Path)
    run.add_argument("--expected-preprocessing-sha256")
    run.add_argument("--jsonl", action="store_true", help="逐行输出持久化事件与最终回执")
    resume = commands.add_parser("resume", help="按冻结批次恢复原任务与远端 job")
    _batch(resume)
    _agentcube(resume)
    resume.add_argument("--unit-id", action="append", default=[])
    resume.add_argument('--task-id', action='append', default=[], help='显式仅恢复所选题；未选资源继续计入全局占用')
    resume.add_argument("--jsonl", action="store_true")
    resume.add_argument("--recovery-receipt", type=Path, help="按已确认的原批次状态登记执行器恢复升级")
    recovery_check = commands.add_parser("recovery-check", help="只读预检原批次的执行器恢复升级")
    _batch(recovery_check)
    recovery_check.add_argument('--complete-unfinished', action='store_true', help='预检安全可补跑的异常及取消轮次，保留成功结果')
    rerun = commands.add_parser("rerun-case", help="仅为一个用例的所选轮次创建新执行版本")
    _batch(rerun)
    _agentcube(rerun)
    rerun.add_argument("--unit-id", required=True)
    rerun.add_argument("--task-id", required=True)
    rerun.add_argument("--run-index", type=int, action="append", default=[])
    rerun.add_argument("--request-id", required=True)
    rerun.add_argument("--expected-attempts", type=Path)
    rerun.add_argument("--cancel-before-dispatch", action="store_true", help="保留本次新版本但取消派发")
    rerun.add_argument("--jsonl", action="store_true")
    selected_rerun = commands.add_parser("rerun-selected", help="为明确选中的多个用例轮次统一创建新执行版本")
    _batch(selected_rerun)
    _agentcube(selected_rerun)
    selected_rerun.add_argument("--execution-key", action="append", required=True)
    selected_rerun.add_argument("--request-id", required=True)
    selected_rerun.add_argument("--expected-attempts", type=Path)
    selected_rerun.add_argument("--rerun-concurrency", type=int)
    selected_rerun.add_argument("--rerun-timeout", type=int)
    selected_rerun.add_argument("--schedule", action="store_true")
    selected_rerun.add_argument("--start-selected-only", action="store_true")
    selected_rerun.add_argument("--repeat-completed", action="store_true")
    selected_rerun.add_argument("--confirmed-completed", type=Path)
    drain = commands.add_parser("drain-rerun")
    _batch(drain)
    _agentcube(drain)
    drain.add_argument("--request-id", required=True)
    drain.add_argument("--jsonl", action="store_true")
    interrupted = commands.add_parser("close-interrupted-execution", help="收口失去观察器的执行，不重新派发")
    _batch(interrupted)
    interrupted.add_argument("--interruption-id", required=True)
    interrupted.add_argument("--request-id")
    rerun_registration = commands.add_parser("rerun-registration-status", help="只读检查重跑计划是否已登记")
    _batch(rerun_registration)
    rerun_registration.add_argument("--request-id", required=True)
    selected_rerun.add_argument("--cancel-before-dispatch", action="store_true")
    template_choice = selected_rerun.add_mutually_exclusive_group()
    template_choice.add_argument("--workbuddy-repair-template", action="store_true")
    template_choice.add_argument("--template-overrides", type=Path)
    selected_rerun.add_argument("--jsonl", action="store_true")
    history = commands.add_parser("execution-history", help="只读查询用例轮次的历史版本，可重复指定执行键")
    _batch(history)
    history.add_argument("--execution-key", required=True, action="append")
    recovery = commands.add_parser("recover-native-terminal", help="从同次原生完成证据恢复采集；不重发题目或生成 WGUI 回执")
    _batch(recovery)
    recovery.add_argument("--execution-key", required=True)
    recovery.add_argument("--capsule", type=Path, required=True)
    recovery.add_argument("--post-cleanup", type=Path, required=True)
    recovery.add_argument("--expected-capsule-sha256", required=True)
    for command in ("recover-execution-backup", "recover-workbuddy-backup", "recover-qwenwork-backup"):
        backup_recovery = commands.add_parser(command, help="按原执行版本和备份摘要恢复取证")
        _batch(backup_recovery)
        backup_recovery.add_argument("--execution-key", required=True)
        backup_recovery.add_argument("--expected-attempt-id", required=True)
        backup_recovery.add_argument("--expected-backup-sha256", required=True)
    preview = commands.add_parser("preview-execution-backups", help="只读列出可尝试恢复的备份")
    _batch(preview)
    cleanup = commands.add_parser("cleanup", help="回收本批次登记的沙箱")
    _batch(cleanup)
    _agentcube(cleanup)
    cleanup.add_argument("--cancel", action="store_true", help="显式允许取消仍活动的本批次任务")
    retention = commands.add_parser("retention-reap", help="回收已到期的异常现场；可按执行尝试提前回收")
    _batch(retention)
    _agentcube(retention)
    retention.add_argument("--attempt-id")
    retention.add_argument("--force", action="store_true")
    retention.add_argument("--watch", action="store_true", help="独立观察直到所选保留实例全部确认回收；中断后可再次启动")
    reconcile = commands.add_parser("reconcile-absent-creation", help="依据操作员观测及平台精确查无回执收口派发前创建超时")
    _batch(reconcile)
    _agentcube(reconcile)
    reconcile.add_argument("--execution-key", required=True)
    reconcile.add_argument("--platform-proof", type=Path, required=True)
    reconcile.add_argument("--expected-proof-sha256", required=True)
    attention = commands.add_parser('reconcile-attention', help='核验单轮原沙箱，或显式终止原任务后放开新版本重跑；不派题')
    _batch(attention)
    _agentcube(attention)
    attention.add_argument('--execution-key', required=True)
    attention.add_argument('--expected-attempt-id', required=True)
    attention.add_argument('--expected-session-id', required=True)
    attention.add_argument('--request-id', required=True)
    attention.add_argument('--cancel-original', action='store_true')
    attention_batch = commands.add_parser('reconcile-attention-batch', help='批量核验原沙箱，保留各轮回执')
    _batch(attention_batch)
    _agentcube(attention_batch)
    attention_batch.add_argument('--targets', type=Path, required=True)
    attention_batch.add_argument('--request-id', required=True)
    restore = commands.add_parser("restore", help="从原始备份生成新的本地工作副本")
    _batch(restore)
    restore.add_argument("--execution-key", required=True)
    restore.add_argument("--destination", type=Path)
    export = commands.add_parser("export", help="导出可校验的原始执行结果压缩包")
    _batch(export)
    export.add_argument("--execution-key", action="append", default=[])
    export.add_argument("--unit-id", action="append", default=[])
    export.add_argument("--run-index", type=int)
    export.add_argument("--purpose", choices=("results", "scoring"), default="results")
    export.add_argument("--include-history", action="store_true", help="附带历史执行版本；报告入口仍只选择最终版本")
    export.add_argument("--verification-skill-dir", type=Path,
                        help="显式补充 General 采集校验器，保留原批次与评分材料绑定")
    export.add_argument("--output", type=Path, required=True)
    environment = commands.add_parser("environment-status", help="只读配置/DNS/健康探测，不创建沙箱")
    _agentcube(environment)
    environment.add_argument("--probe", action="store_true")
    score = commands.add_parser("headless-score", help="使用独立 Harness CLI 沙箱评分，不重跑被测端")
    _batch(score)
    score.add_argument("--scorer-config", type=Path, required=True)
    score.add_argument("--output-root", type=Path, required=True)
    score.add_argument("--execution-key", action="append", default=[])
    desktop = commands.add_parser("desktop-score", help="使用 AgentCube 桌面裁判评分")
    _batch(desktop)
    _agentcube(desktop)
    desktop.add_argument("--scorer-config", type=Path, required=True)
    desktop.add_argument("--output-root", type=Path, required=True)
    desktop.add_argument("--execution-key", action="append", default=[])
    reimport = commands.add_parser("reimport-desktop-score", help="离线重新验收因目录缺失或评分路径不匹配而未入库的桌面评分")
    reimport.add_argument("--job-root", type=Path, required=True)
    reimport.add_argument("--output-root", type=Path, required=True)
    report = commands.add_parser("general-report", help="从已验证的无头评分生成同源通用报告")
    report.add_argument("--source-manifest", type=Path, required=True)
    report.add_argument("--output-root", type=Path, required=True)
    imported = commands.add_parser("import", help="导入原始执行结果并核验完整性")
    _workspace(imported)
    imported.add_argument("--archive", type=Path, required=True)
    imported.add_argument("--receipt", type=Path)
    pipeline = commands.add_parser("pipeline", help="逐题或整批评分交接与现有编排器接续")
    _batch(pipeline)
    pipeline.add_argument("action", choices=("next-actions", "prepare-context", "init-orchestration", "poll", "record-submission", "compose", "takeover"))
    pipeline.add_argument("--owner", default="codex-control")
    pipeline.add_argument("--execution-key")
    pipeline.add_argument("--claim-id")
    pipeline.add_argument("--after-cursor", type=int, default=0)
    pipeline.add_argument("--wait-seconds", type=float, default=0)
    pipeline.add_argument("--previous-owner")
    pipeline.add_argument("--reason")
    pipeline.add_argument("--verification-skill-dir", type=Path,
                          help="显式冻结补充 General 收集校验器，保留批次原有 Skill 和评分材料")
    pipeline.add_argument("--score-python", type=Path,
                          help="首次初始化 General 评分编排使用的专用解释器；不改变已有编排")
    pipeline.add_argument('--score-skill-dir', type=Path, help='首次初始化时显式冻结补充 General 评分 Skill')
    pipeline.add_argument("--orchestrator-reader-dir", type=Path,
                          help="显式绑定旧 General 编排的补充读取器，原脚本保持不变")
    return parser


def _run(args):
    from .agentcube import AgentCubeConfig
    from .engine import run_batch
    from .preparation import prepare_batch
    from .store import BatchStore
    if args.plan:
        raw = read_json(args.plan)
        inline_selection = (args.scenario, args.dataset, args.task, args.task_id, args.category, args.tag,
                            args.exclude_tag, args.modality, args.harness, args.model, args.reasoning_effort, args.template)
        if any(inline_selection) or args.workbuddy_full_access is not None:
            raise E2EError("PLAN_AND_INLINE_UNIT_SELECTION_CONFLICT")
    else:
        unit = {"harness": args.harness or "astronstudio", "model": args.model,
                "reasoning_effort": args.reasoning_effort}
        if args.template:
            unit["template"] = args.template
        if args.workbuddy_full_access is not None:
            unit["workbuddy_full_access"] = args.workbuddy_full_access
        raw = {"selection": {"scenario": args.scenario, "dataset": args.dataset,
                             "task": str(args.task.resolve()) if args.task else None, "task_ids": args.task_id,
                             "categories": args.category, "tags": args.tag, "exclude_tags": args.exclude_tag,
                             "modality": args.modality}, "units": [unit]}
    for name in ("batch_id", "runs", "execution_concurrency", "scoring_mode", "scoring_concurrency", "timeout_override", "failure_retention_seconds"):
        value = getattr(args, "concurrency" if name == "execution_concurrency" else name)
        if value is not None:
            raw[name] = value
    if args.timeout_override is not None:
        if not isinstance(raw.get("units"), list) or any(not isinstance(unit, dict) for unit in raw["units"]):
            raise E2EError("HARNESS_UNITS_MUST_BE_OBJECT_LIST")
        raw["units"] = [{**unit, "timeout_override": args.timeout_override} for unit in raw["units"]]
    config = None if args.dry_run else AgentCubeConfig.load(args.agentcube_config, for_execution=True)
    if args.jsonl and not args.api_version:
        print(json.dumps({"type": "BATCH_PREPARING", "batch_id": raw.get("batch_id")}, ensure_ascii=False), flush=True)
    batch = prepare_batch(args.repo_root, args.workspace_root, raw,
                          expected_selection_sha256=args.expected_selection_sha256,
                          preprocess_asset_dir=args.preprocess_asset_dir,
                          expected_preprocessing_sha256=args.expected_preprocessing_sha256)
    if args.jsonl and not args.api_version:
        print(json.dumps({"type": "BATCH_PREPARED", "batch_id": batch.name, "batch_root": str(batch)}, ensure_ascii=False), flush=True)
    if args.dry_run:
        manifest = read_json(batch / "batch.json")
        return {"dry_run": True, "batch_root": str(batch), "plan": manifest["plan"],
                "unit_count": len(manifest["units"]), "selected_task_count": len(manifest["tasks"]),
                "planned_execution_count": len(BatchStore(batch).rows())}
    progress = (lambda event: _print_event(args, batch.name, event)) if args.jsonl else None
    return run_batch(batch, config, progress=progress)


def _status(args):
    from .engine import load_batch
    from .store import BatchStore
    root = _batch_root(args)
    if (root / "poc-state.json").exists():
        return read_json(root / "poc-state.json")
    load_batch(root)
    return BatchStore(root).summary()


def _recover_native_terminal(args):
    from .native_recovery import recover_native_terminal
    return recover_native_terminal(_batch_root(args), execution_key=args.execution_key,
        capsule=args.capsule.resolve(), post_cleanup=args.post_cleanup.resolve(),
        expected_sha256=args.expected_capsule_sha256)


def _resume(args):
    from .agentcube import AgentCubeConfig
    from .engine import run_batch
    progress = (lambda event: _print_event(args, args.batch_id, event)) if args.jsonl else None
    return run_batch(_batch_root(args), AgentCubeConfig.load(args.agentcube_config, for_execution=True), unit_ids=args.unit_id,
                     task_ids=args.task_id, progress=progress,
                     recovery=read_json(args.recovery_receipt) if args.recovery_receipt else None)


def _preview_execution_backups(args):
    from .backup_recovery import preview_execution_backups
    return preview_execution_backups(_batch_root(args))


def _recover_execution_backup(args):
    from .backup_recovery import recover_execution_backup
    ready = recover_execution_backup(_batch_root(args), args.execution_key, args.expected_attempt_id,
                                     args.expected_backup_sha256)
    return {**ready, "execution_key": args.execution_key, "source_backup_sha256": args.expected_backup_sha256}


def _recover_qwenwork_backup(args):
    from .qwenwork_backup_recovery import recover_qwenwork_backup
    return recover_qwenwork_backup(_batch_root(args), args.execution_key, args.expected_attempt_id,
                                   args.expected_backup_sha256)


def _recover_workbuddy_backup(args):
    from .workbuddy_backup_recovery import recover_workbuddy_backup
    return recover_workbuddy_backup(_batch_root(args), args.execution_key, args.expected_attempt_id,
                                    args.expected_backup_sha256)


def _rerun_case(args):
    from .agentcube import AgentCubeConfig
    from .engine import run_batch
    from .preparation import _revision
    request = {"unit_id": args.unit_id, "task_id": args.task_id, "run_indices": args.run_index,
               "request_id": args.request_id, "executor_revision": _revision(Path(__file__).resolve().parents[2]),
               "expected_attempts": read_json(args.expected_attempts) if args.expected_attempts else {}}
    progress = (lambda event: _print_event(args, args.batch_id, event)) if args.jsonl else None
    return run_batch(_batch_root(args), AgentCubeConfig.load(args.agentcube_config, for_execution=True),
                     unit_ids=[args.unit_id], task_ids=[args.task_id], progress=progress, rerun_case=request,
                     cancel_before_dispatch=args.cancel_before_dispatch)


def _execution_history(args):
    from .protocol import execution_histories, execution_history
    if len(args.execution_key) == 1:
        return execution_history(_batch_root(args), args.execution_key[0])
    return execution_histories(_batch_root(args), args.execution_key)


def _confirmed_execution_keys(path):
    if path.is_symlink() or not path.is_file():
        raise E2EError("RERUN_CONFIRMED_COMPLETED_INVALID")
    try:
        keys = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeError) as exc:
        raise E2EError("RERUN_CONFIRMED_COMPLETED_INVALID") from exc
    if (not isinstance(keys, list) or any(not isinstance(key, str) or not key for key in keys)
            or len(set(keys)) != len(keys)):
        raise E2EError("RERUN_CONFIRMED_COMPLETED_INVALID")
    return keys


def _rerun_selected(args):
    from .agentcube import AgentCubeConfig
    from .engine import run_batch
    from .preparation import _revision
    request = {"execution_keys": args.execution_key, "request_id": args.request_id,
               "executor_revision": _revision(Path(__file__).resolve().parents[2]),
               "expected_attempts": read_json(args.expected_attempts) if args.expected_attempts else {}}
    progress = (lambda event: _print_event(args, args.batch_id, event)) if args.jsonl else None
    if args.workbuddy_repair_template:
        request["workbuddy_repair_template"] = True
    runtime = {key: value for key, value in (("concurrency", args.rerun_concurrency),
                                             ("timeout_seconds", args.rerun_timeout)) if value is not None}
    if runtime:
        request["run_options"] = runtime
    if args.template_overrides:
        request["template_overrides"] = read_json(args.template_overrides)
    if args.schedule:
        from src import dispatch_control
        from . import rerun_intents
        from .store import BatchStore
        from .engine import load_batch
        root = _batch_root(args)
        request.update(start_selected_only=args.start_selected_only, only_unsuccessful=not args.repeat_completed)
        if args.confirmed_completed:
            request["confirmed_completed"] = _confirmed_execution_keys(args.confirmed_completed)
        store = BatchStore(root)
        with dispatch_control.gate(root):
            rerun_intents.register(store, load_batch(root), request, dispatch_control.read(root),
                                  AgentCubeConfig.load(args.agentcube_config, for_execution=True))
        return {"rounds": rerun_intents.status(store, args.request_id)}
    return run_batch(_batch_root(args), AgentCubeConfig.load(args.agentcube_config, for_execution=True), progress=progress,
                     rerun_selection=request, cancel_before_dispatch=args.cancel_before_dispatch)


def _rerun_registration_status(args):
    from .rerun_intents import registration_status
    return registration_status(_batch_root(args), args.request_id)


def _drain_rerun(args):
    from .engine import run_batch
    from .agentcube import AgentCubeConfig
    from .rerun_intents import status
    from .store import BatchStore
    root = _batch_root(args)
    run_batch(root, AgentCubeConfig.load(args.agentcube_config, for_execution=True), drain_request=args.request_id)
    return {"rounds": status(BatchStore(root), args.request_id)}


def _close_interrupted_execution(args):
    from .interruption import close_interrupted
    return close_interrupted(_batch_root(args), args.interruption_id, request_id=args.request_id)


def _cleanup(args):
    from .agentcube import AgentCubeConfig
    from .engine import cleanup_batch
    root = _batch_root(args)
    from .store import BatchStore
    local_only = args.cancel and all(not row.get("creation_intent_at") and not row.get("session_id") for row in BatchStore(root).rows())
    config = AgentCubeConfig() if local_only else AgentCubeConfig.load(args.agentcube_config, for_execution=True)
    return cleanup_batch(root, config, cancel=args.cancel)


def _reconcile_absent_creation(args):
    from .agentcube import AgentCubeConfig
    from .creation_recovery import reconcile_absent_creation
    return reconcile_absent_creation(_batch_root(args), args.execution_key, args.platform_proof.resolve(),
                                     args.expected_proof_sha256, AgentCubeConfig.load(args.agentcube_config, for_execution=True))


def _reconcile_attention(args):
    from .agentcube import AgentCubeConfig
    from .attention import reconcile_attention
    return reconcile_attention(_batch_root(args), args.execution_key, args.expected_attempt_id,
        args.expected_session_id, args.request_id, AgentCubeConfig.load(args.agentcube_config, for_execution=True),
        cancel_original=args.cancel_original)


def _reconcile_attention_batch(args):
    from .agentcube import AgentCubeConfig
    from .attention import inspect_attention_batch
    request = read_json(args.targets)
    if set(request) != {"rounds"}:
        raise E2EError("ATTENTION_BATCH_INVALID_TARGETS")
    return inspect_attention_batch(_batch_root(args), request["rounds"], args.request_id,
                                   AgentCubeConfig.load(args.agentcube_config, for_execution=True))


def _retention_reap(args):
    import time
    from .agentcube import AgentCubeConfig
    from .retention import reap
    from .store import BatchStore
    if args.force and args.watch:
        raise E2EError("RETENTION_FORCE_AND_WATCH_CONFLICT")
    root = _batch_root(args)
    config = AgentCubeConfig.load(args.agentcube_config, for_execution=True)
    while True:
        result = reap(root, config, attempt_id=args.attempt_id, force=args.force)
        if not args.watch or not any(value["status"] != "released" and
                (not args.attempt_id or value["attempt_id"] == args.attempt_id) for value in BatchStore(root).retentions()):
            return result
        time.sleep(10)


def _restore(args):
    from .artifacts import restore_execution
    from .engine import load_batch
    from .store import BatchStore, controller_lock
    from .common import digest
    root = _batch_root(args)
    load_batch(root)
    store = BatchStore(root)
    item = store.get(args.execution_key)
    # A sealed completed case is stable while unrelated cases are executing.
    # Active same-case grading still forbids changing its source pointer.
    lock_name = 'restore-' + digest(item['key'])[:16] if item['phase'] == 'COMPLETED' else 'execution'
    with controller_lock(root, lock_name), controller_lock(root, "scoring-queue"):
        if any(row["key"] == item["key"] and row["phase"] in {"CLAIMED", "RUNNING", "NEEDS_ATTENTION"}
               and (row.get('orchestration') or row['phase'] != 'CLAIMED')
               for row in store.scoring_rows()):
            raise E2EError("SCORING_ACTIVE_RESTORE_REQUIRES_QUIESCENT_ATTEMPT")
        parent = inside(root, item["execution_root"]).parent.parent / "restores"
        if item.get("execution_version", 1) > 1:
            parent = parent / item["attempt_id"]
        destination = args.destination.resolve() if args.destination else parent / ("generation-" + uuid.uuid4().hex)
        if not destination.is_relative_to(parent.resolve()):
            raise E2EError("RESTORE_DESTINATION_OUTSIDE_RESTORES")
        result = restore_execution(inside(root, item["execution_root"]), destination)
        atomic_json(parent / "current.json", result)
        return result


def _export(args):
    from .engine import load_batch
    from .packages import export_package
    from .store import BatchStore
    root = _batch_root(args)
    load_batch(root)
    keys = args.execution_key or None
    if args.unit_id or args.run_index is not None:
        rows = BatchStore(root).rows()
        if set(args.unit_id) - {row["unit_id"] for row in rows}:
            raise E2EError("EXPORT_UNIT_UNKNOWN")
        keys = [row["key"] for row in rows if (not keys or row["key"] in keys)
                and (not args.unit_id or row["unit_id"] in args.unit_id)
                and (args.run_index is None or row["run_index"] == args.run_index)]
        if not keys:
            raise E2EError("EXPORT_SELECTION_EMPTY")
    include_unsealed = False
    if args.api_version:
        from .protocol import snapshot
        include_unsealed = snapshot(root)["terminal"]
    return export_package(root, args.output.resolve(), keys=keys, purpose=args.purpose, include_unsealed=include_unsealed,
                          verification_skill=args.verification_skill_dir, include_history=args.include_history)


def _headless_score(args):
    from src.managed_cases.scoring import is_managed_batch,score_batch
    if is_managed_batch(_batch_root(args)) or read_json(args.scorer_config).get('judge_instructions'):
        return score_batch(_batch_root(args),args.output_root.resolve(),read_json(args.scorer_config),keys=args.execution_key or None)
    from .headless import run_headless_score
    return run_headless_score(_batch_root(args), args.output_root.resolve(), read_json(args.scorer_config),
                              keys=args.execution_key or None)


def _desktop_score(args):
    from src.managed_cases.scoring import is_managed_batch,score_batch
    if is_managed_batch(_batch_root(args)) or read_json(args.scorer_config).get('judge_instructions'):
        from .agentcube import AgentCubeConfig
        return score_batch(_batch_root(args),args.output_root.resolve(),read_json(args.scorer_config),AgentCubeConfig.load(args.agentcube_config),keys=args.execution_key or None)
    from .agentcube import AgentCubeConfig
    from .desktop_scoring import run_desktop_score
    return run_desktop_score(_batch_root(args), args.output_root.resolve(), read_json(args.scorer_config),
                             AgentCubeConfig.load(args.agentcube_config), keys=args.execution_key or None)


def _reimport_desktop_score(args):
    from .desktop_scoring import reimport_general_score
    return reimport_general_score(args.job_root, args.output_root)


def _general_report(args):
    from .general_reports import generate_report
    return generate_report(read_json(args.source_manifest), args.output_root.resolve())


def _import(args):
    from .artifacts import import_execution
    from .common import digest
    receipt = read_json(args.receipt) if args.receipt else {}
    from .packages import PACKAGE_SCHEMA, import_package
    if not receipt or receipt.get("schema") == PACKAGE_SCHEMA:
        return import_package(args.archive.resolve(), args.receipt.resolve() if args.receipt else None, args.workspace_root.expanduser().resolve())
    destination = args.workspace_root.expanduser().resolve() / "imports" / digest(receipt["identity"])
    return import_execution(args.archive.resolve(), args.receipt.resolve(), destination)


def _pipeline(args):
    from .handoff import prepare_scoring_context
    from .pipeline import init_orchestration, next_actions, poll_orchestration, record_submission
    root = _batch_root(args)
    if args.score_python is not None and args.action != 'init-orchestration':
        raise E2EError('SCORE_PYTHON_REQUIRES_INIT_ORCHESTRATION')
    if args.score_skill_dir is not None and args.action != 'init-orchestration':
        raise E2EError('SCORE_SKILL_REQUIRES_INIT_ORCHESTRATION')
    if args.orchestrator_reader_dir is not None and args.action not in {'poll', 'record-submission'}:
        raise E2EError('ORCHESTRATOR_READER_REQUIRES_POLL_OR_SUBMISSION')
    if args.action == "takeover":
        from .engine import load_batch
        from .store import BatchStore
        load_batch(root)
        if not args.previous_owner or not args.reason:
            raise E2EError("PIPELINE_PREVIOUS_OWNER_AND_REASON_REQUIRED")
        BatchStore(root).transfer_pipeline_owner(args.previous_owner, args.owner, args.reason)
        return {"status": "owner_transferred", "owner": args.owner}
    if args.action == "next-actions":
        return next_actions(root, owner=args.owner, after=args.after_cursor, wait_seconds=args.wait_seconds)
    if args.action == "compose":
        from .selection import compose_results
        return compose_results(root)
    if not args.execution_key or not args.claim_id:
        raise E2EError("PIPELINE_EXECUTION_KEY_AND_CLAIM_REQUIRED")
    from .store import BatchStore
    store = BatchStore(root)
    store.check_claim_owner(args.execution_key, args.claim_id, args.owner)
    store.pipeline_owner(args.owner)
    if args.action == "prepare-context":
        return prepare_scoring_context(root, args.execution_key, args.claim_id,
                                       verification_skill=args.verification_skill_dir)
    if args.action == "init-orchestration":
        return init_orchestration(root, args.execution_key, args.claim_id,
                                  score_python=args.score_python, score_skill_dir=args.score_skill_dir)
    if args.action in {"poll", "record-submission"}:
        handler = poll_orchestration if args.action == "poll" else record_submission
        return handler(root, args.execution_key, args.claim_id,
                       reader_dir=args.orchestrator_reader_dir, reason=args.reason)
    handlers = {"prepare-context": prepare_scoring_context, "init-orchestration": init_orchestration,
                "poll": poll_orchestration, "record-submission": record_submission}
    return handlers[args.action](root, args.execution_key, args.claim_id)


def _print_event(args, batch_id, event):
    from .protocol import envelope, public_event
    value = envelope("event", public_event(event, batch_id)) if args.api_version else event
    print(json.dumps(value, ensure_ascii=False), flush=True)


def _validate_preprocess(args):
    import signal
    from threading import Event
    from .preprocess_validation import run_validation

    stop = Event()
    previous = signal.signal(signal.SIGTERM, lambda *_: stop.set())
    try:
        return run_validation(args.workspace_root, read_json(args.request), args.agentcube_config, stop=stop)
    finally:
        signal.signal(signal.SIGTERM, previous)


def _public_command(args):
    from . import protocol
    if args.command == "inspect-preprocess-asset":
        from .preprocessing import inspect_asset
        return inspect_asset(args.file, args.kind, args.name)
    if args.command == "describe":
        return protocol.describe(args.repo_root)
    if args.command == "recovery-check":
        from .recovery import inspect_recovery
        return inspect_recovery(_batch_root(args), complete_unfinished=args.complete_unfinished)
    if args.command == "catalog":
        return protocol.catalog(args.repo_root, args.scenario, args.dataset, args.library_dataset)
    if args.command == "environment-status":
        from .environment import runtime_status
        return runtime_status(args.agentcube_config,probe=args.probe)
    if args.command == "preflight":
        return protocol.preflight(args.repo_root, read_json(args.plan), args.agentcube_config,
                                  check_runtime=args.check_runtime)
    if args.command == "events":
        return protocol.events(_batch_root(args), args.after_cursor)
    return protocol.artifacts(_batch_root(args), args.path, args.content)


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "poc":
        from .poc import run_poc
        try:
            return run_poc(args)
        except (ValueError, FileExistsError, FileNotFoundError, ModuleNotFoundError) as error:
            print(json.dumps({"type": "POC_INPUT_ERROR", "error": str(error)}, ensure_ascii=False))
            return 2
    handlers = {"run": _run, "resume": _resume, "rerun-case": _rerun_case, "rerun-selected": _rerun_selected, "drain-rerun": _drain_rerun, "rerun-registration-status": _rerun_registration_status, "execution-history": _execution_history,
                "recover-native-terminal": _recover_native_terminal, "status": _status, "cleanup": _cleanup,
                "preview-execution-backups": _preview_execution_backups,
                "recover-execution-backup": _recover_execution_backup,
                "close-interrupted-execution": _close_interrupted_execution, "retention-reap": _retention_reap,
                "recover-workbuddy-backup": _recover_workbuddy_backup,
                "recover-qwenwork-backup": _recover_qwenwork_backup,
                "reconcile-absent-creation": _reconcile_absent_creation, "reconcile-attention": _reconcile_attention, "reconcile-attention-batch": _reconcile_attention_batch,
                "validate-preprocess": _validate_preprocess,
                "restore": _restore, "export": _export, "import": _import, "pipeline": _pipeline, "headless-score": _headless_score,
                "desktop-score": _desktop_score, "reimport-desktop-score": _reimport_desktop_score, "general-report": _general_report,
                **{name: _public_command for name in ("describe", "catalog", "preflight", "events", "artifacts", "environment-status", "inspect-preprocess-asset", "recovery-check")}}
    io = None
    try:
        io = scheduler()
        result = handlers[args.command](args)
        if args.api_version:
            from .protocol import envelope, snapshot
            if (args.command in {"status", "resume", "rerun-case", "rerun-selected", "cleanup", "reconcile-absent-creation"} and not getattr(args, "schedule", False)) or (args.command == "run" and not args.dry_run):
                result = snapshot(_batch_root(args) if args.command != "run" else args.workspace_root.expanduser().resolve() / "batches" / result["batch_id"])
            print(json.dumps(envelope("result", result), ensure_ascii=False), flush=True)
        elif getattr(args, "jsonl", False):
            print(json.dumps({"type": "BATCH_FINISHED", "result": result}, ensure_ascii=False), flush=True)
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        if result.get("interrupted"):
            return 130
        if result.get("status") == "NEEDS_ATTENTION" or result.get("state") == "needs_attention":
            return 3
        failed = result.get("status") == "FAILED" or result.get("state") in {"failed", "partial"}
        if args.command == "validate-preprocess":
            failed = result.get("status") != "passed"
        return 1 if failed else 0
    except KeyboardInterrupt:
        return 130
    except (E2EError, OSError, KeyError, ValueError) as error:
        value = {"type": "E2E_ERROR", "error": str(error)}
        if args.api_version:
            from .protocol import envelope
            value = envelope("error", {"code": type(error).__name__, "message": str(error)})
        print(json.dumps(value, ensure_ascii=False))
        return 2
    finally:
        if io is not None:
            io.report(final=True)
