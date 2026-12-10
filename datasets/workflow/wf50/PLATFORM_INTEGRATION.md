# WF50 平台接入与验收

## 题库和目录

从产品分支 `dynamic-workflow` 的 `e729ef6ea7bc` 提取 WF50。平台场景为 `workflow`，题库 ID 为 `wf50`，建议执行时选择冻结版本 `wf50-platform-v1`。题面、工作区和发布定义分别位于 `tasks/workflow/wf50`、`workspace/workflow/wf50` 和 `datasets/workflow/wf50`。分类短目录采用可读名称，题目 ID 和分类键继续用于历史对照。

| 子目录 | 分类 | 题数 |
| --- | --- | ---: |
| `repo_build` | 仓库构建 | 18 |
| `iteration` | 迭代开发 | 7 |
| `operations` | 企业运营 | 12 |
| `finance` | 财务会计 | 6 |
| `legal` | 法律分析 | 7 |

50 题通过格式、素材和评分契约静态检查。定义使用标准 Markdown 题面与 `exec/`、`gt/` 分区。运行适配重点是发题前在做题环境运行 `exec/prepare.py`，生成可写的 `results/project`，以及评分时加载原有的 Windows 专用测试环境。执行包只包含题面和公开素材。

## Windows 规则评分

两条执行链路共用题目冻结的测试。端到端复用通用评分 Skill 的验分流程，CLI 将候选产物和私有测试交给同一种独立 Windows 评分沙箱。平台选择 AStudio 沙箱及 DeepSeek-V4.1-Flash，规则测试完成即收口，模型不参与质量分。其他场景继续走各自的评分入口。

部署时，先按 [题库说明](README.md) 在评分模板准备题目锁定的 Python 与依赖，确认 `%LOCALAPPDATA%\AStudioEval\windows-runtime-registry.json` 或 `ASTUDIO_WINDOWS_RUNTIME_REGISTRY` 指定的注册表在评分账户下可读。NL2Repo 和 LoopsBench 要求 Python 3.11.18，WorkflowArena 的两道代码题要求 3.12.7。业务题使用沙箱已有的 Python 标准库。评分时逐题核对已安装的版本。依赖缺失、校验失败、超时和测试驱动异常记为评分异常。

固定测试和分母随题库冻结。第 12–16 题按模块测试通过率加权并记录原始验收，第 39 题沿用明细 45 分、汇总 45 分、一致性 10 分。

## 报告

在统一报告中选择相同冻结版本、相同题目范围的 CLI 和端到端单元。报告额外展示 Workflow 指标、分类、逐题三个表，输出 JSON、Markdown、HTML 和 Excel。质量均分以有效题目为分母，满分率为有效题目中取得 100 分的比例。样本覆盖与题库覆盖（有效题数 / 50）分列。耗时使用原生执行证据，P90 取最近秩。

ClaudeCode 的 WF50 执行启用原生 Workflow，并让主会话和子 Agent 的默认模型统一为执行单元选定的模型。ClaudeCode 2.1.330 通过 Anthropic Messages 接入 Spark-X2.6 的最小验证已确认原生 Workflow 和子 Agent 均可运行。框架从 ClaudeCode 的原生执行结果或 `stream-json` 事件按 `runId` 去重，并用 `workflow_agent` 节点核对计数。AStudio 从主会话递归归并 `parent_thread_id`，统计独立启动的子会话。Token 仅合计可验证地覆盖全部会话的用量，原生证据不足时标为「未核实」。

[WF50 指标与计分方案](https://yf2ljykclb.xfchat.iflytek.com/docx/doxrzdiWtACdEPSf8OvaXQN1Zye?from=from_copylink)

## 本地验收样本

每个执行单元选第 25 题（仓库构建）、第 26 题（企业运营）、第 39 题（财务加权），各一轮，共六轮。已通过静态预检与端到端执行包准备，覆盖 CLI 规则评分协议与两类单元的合成报告导出。

本地 AStudio 默认模板 `winarena-pc-20261203-a` 的控制器目前只确认「日常」模式。ClaudeCode 使用本地含同版 CLI 的容器试跑，正式 Harness 镜像仍需在平台验证。首轮快速试跑的三题均达到 900 秒调试上限，第 25、26 题的原生 Workflow 调用已观察到。

第 26 题按题目原有 3600 秒预算复跑成功，Windows 规则评分得到 81.97 分并生成抽样报告。本次采用的执行未调用 Workflow。第 39 题的参考产物在同一 Windows 模板测得 100 分，这是规则评分控制结果。该模板的实机探针未找到 WF50 代码题运行时注册表，代码题评分需先按上文准备依赖。
