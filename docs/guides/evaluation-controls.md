# 持久化评测派发控制

执行和评分各自持有一个控制根，`src/dispatch_control.py` 是框架及平台共用的标准库协议实现。
平台集成说明位于评测平台仓库的 `docs/evaluation-controls.md`。

## 操作语义

| 操作 | 队列与在途任务 | 版本 |
| --- | --- | --- |
| pause | 不再派发，已准入任务正常完成 | 保留 |
| continue | 处理原剩余队列，跳过有效结果 | 保留 |
| cancel | 不再派发，原生取消并核验所属资源关闭 | 原作业结束 |
| recover | 核验原进程、任务和证据后接续；未知任务待核验 | 原作业保留 |
| rerun | 显式选择已收口轮次重新执行或评分 | 新版本 |

软暂停不冻结客户端进程，也不强制中断单题。框架退出不代表暂停确认；平台根据剩余队列和租约显示暂停中、已暂停或待核验。
取消保留已有效完成结果；异常和取消不补能力零分。已封存的调查现场按独立保留策略释放，不被取消整批提前清除。

## 协议

`control/dispatch.json` 使用 `wildclawbench.dispatch-control/v1`，记录 `desired`（running / paused / cancelled）、单调 `generation`、请求 ID、操作者和时间。
`dispatch.lock` 将控制请求与准入串行化；`run_queue()` 只在空闲槽提交任务，不预先提交全部 futures。暂停后已准入工作排空，未准入工作没有新尝试。
`control/dispatch-events.jsonl` 记录控制变更；重复意图不增加代次。取消不能用普通 continue 撤回，显式新版本工作才可使用 `new_work=True`。

框架 `describe` 声明 `dispatch-controls-v1`。平台加载对应读取器的模块，不能仅因后端已更新就宣称旧冻结读取器支持控制。

CLI 原生执行从 `WCB_CONTROL_ROOT` 读取控制根；平台记录每个派发子进程和所涉版本。
四种当前 CLI Harness 的容器通过 `WCB_EXECUTION_OWNER` 携带随机归属标签。取消按原 Docker daemon、归属标签与容器 ID 校验，禁止按共享镜像全局删除。
评分取消使用 `eval/cancel_cli_scoring.py` 的清理专用入口，不加载评分任务、不调用裁判。AgentCube 按原 runtime 身份和精确 session ID 确认资源释放。

平台管理的 E2E 子进程设置 `WCB_DISPATCH_MANAGED=1`：新版本的控制代次已在接受计划时登记，晚启动的子进程不能覆盖随后接受的暂停或取消。
独立脚本的显式重跑仅能在读取时的代次未变时激活新工作，避免启动竞态覆盖用户控制。

## 验证

- `tests/test_dispatch_control.py`：并发排空、不预取、重启意图、版本保持、晚启动控制竞态、评分有效结果跳过及资源归属。
- `tests/e2e/test_failure_retention.py`：已封存现场与取消派发相互独立。
- `tests/test_cli_scoring_docker_integration.py`：离线 Docker 输入隔离、真实同镜像容器精确取消；不调用真实模型。

框架、后端与前端需要配套发布，并同步实际使用的 WCB_ROOT / 读取器。生产批次及真实 Windows / 模型控制由用户手动验收。
