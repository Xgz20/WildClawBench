# QwenWork / DoubaoWork Windows 沙箱执行

两个客户端接入端到端**执行**阶段，支持通用真实工作与自建 Web 场景。评分仍使用原有 API、Harness CLI 或已适配的桌面评分客户端；Web 评分继续遵循已有的桌面评分限制。

## 配置与账号

| 客户端 | Harness / wgui product | 当前模板 | 已开放模型选项 | 推理选项 |
| --- | --- | --- | --- | --- |
| QwenWork | `qwenwork` | 按执行模板发布 | 以模板能力清单为准 | 逐模型声明，支持产品默认、low、auto、high |
| DoubaoWork | `doubaowork` | `winarena-pc-20261211-d`（仅串行） | 自动、豆包 2.1 Lite、豆包 2.1 Pro | 保持默认、low、medium、high |

模型选项来自模板控制器的原生菜单契约。账号订阅、积分及实际菜单可用性在运行中核验；不会把不可用选项回退为其它模型。

执行器按所选模型的 `reasoning_efforts` 预检。新任务省略推理档时，使用已发布的 `default_effort`，旧清单未指定默认值时采用该模型的首项。QwenWork 和 DoubaoWork 的 `none` 保留客户端设置。其他档位经 `product_config.ui.reasoning` 发给 wgui，执行器核对产品回执及诊断中的模型、实际读回档位和验证状态。QwenWork 需要 `qwenwork-reasoning-v1` 支持，显式 `auto` 对应菜单的“自动”。控制器使用本地化菜单时需有对应的回读映射，无法核实的档位会被拒绝。

WorkBuddy、QwenWork 和 DoubaoWork 的框架执行默认均为 `agentcube-windows/winarena-pc-20261211-d`。AStudio 使用[独立的执行默认模板](agentcube-builtin-harnesses.md#客户端适配)。这些模板登记在 `http://cyxh-agent-prod.maas.private`。AStudio 评分模板通过平台的「评分默认」独立发布。已有批次和评分组继续使用各自冻结的模板。

该模板的 WorkBuddy 5.12.2 使用「日常办公」编辑器和客户端默认会话设置。AStudio 3.7.1 使用模板登录态。应用新 AStudio 模板时，确认执行和评分连接配置没有保留旧版本的安装覆盖。

默认能力清单位于 `src/e2e/builtin_execution_default.json`，可用于模板能力导入。历史 QwenWork 和 DoubaoWork 能力记录位于 `src/e2e/builtin_windows_office.json`。部署使用外部 `WCB_E2E_CAPABILITIES_FILE` 时，按实际发布范围合并相应的 profile。

登录态来自母盘。执行器不会读取或注入 Mac 上的 QwenWork / DoubaoWork 登录文件，也不会运行 AStudio 专用的账号或安装替换。新沙箱必须已经登录并具备执行权限；仅安装客户端不代表登录可用。

### 实机验证与未完成项（2026-11-30）

QwenWork 已在本地平台完成通用真实工作3题与Web3题执行（各三并发），原生轨迹、Token、任务耗时和执行导出已核验，六个执行沙箱均查询确认回收。通用三题均有有效评分，平台报告已验证资源指标。Web三题的AStudio评分因原生截图取证契约未满足而异常，未计能力分，完整Web评分验收仍未完成。按用户要求不使用ChatGPT沙箱评分，相关复核组已取消并确认回收。详见[逐题验收记录](../validation/qwenwork-integration-20261130.md)。

QwenWork 的 `20261130-a` 能力绑定 `WindowsAgentArena@3154a9119c022c7e0a050e2234df91b59d2229e3`。`20261203-a` 的实机驱动摘要仍为 `142430d9f7e0eb7c50a837e3d5659f93337005bd9ad606b0546151cc220da8d0`，新模板通过 `高级` 和完全访问读回。两个旧模板能力条目继续保留。

## DoubaoWork 串行执行（2026-12-03）

当时的执行模板 `agentcube-windows/winarena-pc-20261203-a` 登记的 WAA 修订为 `8c95967827643dbf332c63f0164d2de309a04cf9`，消费镜像摘要为 `sha256:933e4dadf8672d4df02374d9c970ad9660d1d25a22a3983821353117763c1ac9`。两轮单沙箱合成任务验证了原生工作区绑定、工具调用归属与文件交付。该模板继承了 DoubaoWork 2.36.15 的旧设备标识。

接入实测串行运行了报销审核与番茄钟网站各一题。两题均读回「自动／高」、通过完整题面回读，并生成可校验的产物和评分材料。报销用例原生耗时 66 秒，番茄钟用例 638 秒。两批次的沙箱创建和释放回执确认无重叠。评分材料已导出，本次未运行裁判评分。

DoubaoWork 在同一调度范围内每次只创建一个沙箱。跨批次、配置单元和租户共用槽位，原沙箱的回收未确认时继续排队。评测框架仅在当前尝试持有槽位时接受已知的母盘设备标识，设备注册缺失仍会阻止发题。之前出现串线的批次保留为异常证据。

平台将槽位保存在执行输出根目录的 `.doubaowork-serial` 下。分开部署但使用同一个母盘设备的进程，需将 `WCB_DOUBAOWORK_SERIAL_ROOT` 指向同一个持久化目录，并保证它们可以读取各批次的持久化执行状态。独立 CLI 默认使用本机用户的 `~/.local/state/wildclawbench/doubaowork`，与平台共用设备时应显式使用同一目录。创建结果未知或资源回收待核验时，通过原批次恢复、回收或 AgentCube 核验处理，保留槽位记录。

设备独立注册、实例间工具隔离与并发验收留作后续优化。具体见[设备分析](doubao-clone-device-analysis.md)。

逻辑工作区仍为 `/tmp_workspace`，Windows 映射由现有工作区层负责，输入包不包含私有 GT。

## 当前母盘的兼容层

`src/e2e/doubao_runtime.py` 为本次实测的控制器版本提供固定摘要的兼容适配，只修改当前评测沙箱中的共享 guest 源码副本，不修改外部源码 checkout 或母盘：

- 显式设置推理档，并重新展开原生子菜单读回；再次核对模型未被菜单操作切换。
- 保持冻结 Prompt，移除旧驱动无条件附加的“不要生成文档文件”。
- 保留新版驱动的分段粘贴，在完整题面复制回读通过后恢复剪贴板，并记录发送和回读摘要。
- 从原生文档 URL 捕获本次发送对应的会话 ID，排除其它同步会话。
- 用当前会话的原生完成计时及静默后的原生终态确认收口，避免历史后台任务的 UI 状态阻塞已完成回复。
- 轨迹索引按原生事件计数，支持一行发出多项工具事件。旧封存索引只在评分副本中重建，并记录封存索引摘要。

适配前核验原始驱动和 UI 文件 SHA；未知版本会在发题前明确失败。原始文件、适配后文件及摘要回执保存在执行元数据中。控制器升级后应更新对应契约与回归，不能仅沿用旧模板名称。

## 轨迹、资源与导出

`src/e2e/product_driver.py` 负责按当前控制器绑定的会话采集原生文件；`agentcube-product-binding.mjs` 负责执行时与冻结评分材料中的相同回放校验。采集只进入浏览器 profile 的 `.sessions`，不会递归读取更新目录或 Python 运行时缓存。失败时无法确认会话身份则不导出其它会话的原始内容。

| 数据 | QwenWork | DoubaoWork |
| --- | --- | --- |
| 原始轨迹 | 绑定活跃分支和完整用户输入 | 绑定原生页面会话及对应 SDK 轨迹 |
| 工具调用 | 唯一调用 ID 与结果配对 | 同左 |
| Token | 请求 ID 绑定 session segments，并与 `turn.finished` 对账 | 不可用，保存为 `null / unavailable` |
| Agent 耗时 | 原生用户输入至终态时间戳 | 捕获成功时使用当前会话原生完成计时 |
| 流程耗时 | 沿用框架流程观测 | 控制器同钟 accepted/finished 与框架流程观测 |

不使用合成 ATIF 时间戳计算真实耗时，不从积分、字数或轨迹长度估算 Token。缺失值不会补零。计时来源保存在每个指标的 `basis` 中。

正常执行沿用已有的不可变封存、备份、恢复、评分上下文、版本历史、导出和报告流程。主要文件包括：

- `metadata/run-request.json`、`metadata/controller-capabilities.json`、`metadata/installed-client.json`
- `metadata/doubaowork-runtime.json` 及兼容层文件
- `metadata/native-binding.json`、`trace/trace-index.json`、`trace/transcript.jsonl`、`trace/raw/`
- `resource-metrics.json`、`final-response.md` 与执行原件备份

## 回归

核心用例位于 `tests/e2e/test_windows_office_products.py`，覆盖会话隔离、题面完整回读、推理档读回、Token 对账、缺失值、原生时间口径，以及 General/Web 冻结评分材料交接。平台对应回归位于 `tests/test_e2e_capabilities.py`，确认两个客户端只开放执行能力，未增加桌面评分后端。

实机验收记录与批次结果另行保存；模拟回放通过不能替代登录后的真实发题、采集、评分和报告验收。

## 千问办公的执行证据和历史备份恢复

执行时先检查配置单元要求的模型、工作区和完全访问权限。控制器优先使用当前会话的原生 JSONL。如果客户端仅在本地引擎中留下终稿，支持新版回执的控制器会导出本轮的消息和工具记录，并附带发送时间、会话更新时间和文件摘要。框架复核题面、会话、消息父子关系、工具结果和结束标记。此路径不导出整个数据库，不推算缺失的用量，也不把窗口文本当作终稿。

控制器将持续出现的澄清卡片记为 `clarification_required`，将明确的积分耗尽提示记为 `credits_exhausted`。两者均需人工处理。若界面已经出现回复，宽限期内仍无可核验的原生终态，则记录 `native_terminal_missing`。核验时先看这轮的 `metadata/report.json`、`failure-quiesced-collect/evidence/diagnostics.json` 和客户窗口截图。

当旧版本执行已正常提交并完成，只有轨迹归属校验失败，且原沙箱已释放时，可以用下列命令重新校验该执行版本。参数来自同一轮次的当前记录与 `backups/backup-receipt.json`。

```bash
python eval/run_e2e.py --api-version 1 recover-execution-backup \
  --workspace-root "$WORKSPACE_ROOT" --batch-id "$BATCH_KEY" \
  --execution-key "$EXECUTION_KEY" --expected-attempt-id "$ATTEMPT_ID" \
  --expected-backup-sha256 "$ARCHIVE_SHA256"
```

该命令会更新所指定批次的执行状态并生成可评分材料。离线验证时应使用独立副本和独立状态库。工具会拒绝其他执行版本、仍占用资源的轮次、已有评分记录、未完成报告、缺失或发生变化的原生记录，以及与终稿不一致的采集结果。校验通过后保留原失败备份，在同一执行版本下另存恢复结果。对同一份备份再次执行时仅核验已有结果。平台托管批次还需同步执行快照。
