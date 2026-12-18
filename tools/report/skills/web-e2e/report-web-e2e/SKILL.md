---
name: report-web-e2e
description: 汇总多个独立 Web E2E 评分回传包，校验批次、Profile 与用例范围，按自建详细指标或 ArtifactsBench 总分/难度 Profile 生成领导版 Markdown、报告 JSON 和四 Sheet Excel；不调用 WildClawBench 既有评分流程。
---

# 汇总 Web E2E 报告

`1.6.0` 新增常规 Web 六维档位和硬伤诊断，继续读取旧版检查点评分。

`1.4.2` 的效率 Sheet 耗时表改为原生任务耗时（`agent_duration_seconds`）总量、平均值、P50、P90，不再使用流程耗时。平均值以冻结用例数为分母，部分小计标为下限；分位数只在逐题计时完整覆盖时按线性插值计算。流程耗时原值保留在总览、明细和审计，缺失任务耗时不从流程耗时倒推。

`1.4.1` 优化 Excel 的结果与效率视图：站点评测指标和难度表按总平均分降序；结果表和用例明细将任务耗时置于流程耗时前。效率 Sheet 分为按总 Token 升序的 Token 表、按任务耗时升序的耗时表，覆盖情况集中在耗时表下方。各表缺失排序值置末，排序不改输入、分数和原生资源记录。

本 Skill 处理 `score-web-e2e` 生成的 `submission.json`，或测试人员用 ZIP 工具压缩的完整 Harness 根目录。ZIP 内必须恰好存在一个 `submission.json`。默认要求全部回传包具有相同 `batch_id`、`source_revision` 和完整一致的 `task_ids`；不一致时停止，不能静默混算。

全部回传包和报告配置还必须具有相同 `metric_profile`，一个批次不能混合：

- `web-e2e-detailed-v1`：输出现有功能一级/二级维度和美观度指标。
- `web-3d-modeling-v1`：总览、难度等级、四个一级维度、二级维度及适用题数。显示核心项封顶明细；总任务耗时使用被测 Harness 的原生主任务耗时。评测异常与未评分单列。
- `artifactsbench-web-v1`：只输出总分、执行概况和难度等级；不展示功能维度、美观度总分或美观度维度。原始 Criterion 分只保留在单题评分产物中供审计。

模型、Harness 友好名称和推理强度映射只从显式报告配置读取，不进入 execution/scoring ZIP。准备工作空间 Skill 默认在批次根生成 `<batch_id>__report-config.yaml`；WildClawBench 工程内的 `tools/report/config/web-e2e/<batch_id>.yaml` 仅是省略 `--config` 时的兼容默认位置。回传保留 `harness_id`；原始 `model_id` 可留空，由本批次唯一的 Harness 映射补全。配置格式与完整性门禁见 [references/report-config.md](references/report-config.md)。

## 产物

领导版 Markdown 和 Excel 保持各自 Profile 规定的标准结构。需要飞书报告时，在本地 Codex 使用 `generate-eval-feishu-report`。平台统一报告直接传入「完整离线包 ZIP」，本地 Web 评测传入同版 `web_e2e_report_data.json`。不要把评分回传 ZIP 当成报告离线包。沿用评测目标和当前 Profile 的维度，先交付本地审阅稿，确认后再发布。没有实际体验统计时不能用效果分代填，未提供的维度不从其他 Profile 推断。

- `web_e2e_report_data.json`：可复算的统一数据源；
- `Web站点端到端评测领导版.md`：详细 Profile 含“结论、总览、难度等级、一级维度、二级维度”；ArtifactsBench Profile 只含前三节；
- `Web站点端到端评测报告_<YYYYMMDD_HHMMSS>.xlsx`：包含 `站点评测指标`、`效率对比`、`难度对比`、`用例对比明细`。Excel 文件名必须带本版报告生成时间；自定义报告标题也保留该时间后缀，交付清单、回执及成员 SHA 清单使用最终文件名。

以下功能与美观度规则仅适用于 `web-e2e-detailed-v1`。页面美观度与总分并列展示，但永远不参与总分、得分率或满分率。`站点评测指标` 的结果与效率表在得分率、满分率之后展示“美观度总分”，并在功能维度表后展示美观度统计。

Excel 结果与效率表在完成率后依次展示总请求数、工具调用数、总tokens、总成本、任务耗时、流程耗时，不重复列平均耗时、耗时分位数、平均成本或 Token 明细。效率 Sheet 的 Token 表包含总 Token、平均 Token、输入 Token（含缓存）、普通输入 Token、缓存命中输入 Token、缓存写入输入 Token、输出 Token、缓存命中率；耗时表包含任务耗时、平均任务耗时、任务耗时P50、任务耗时P90。

已通过原资源校验的已知 Token 小计可用于填充 Excel 展示值，用浅黄色标识，并在两表旁说明完整总量仍未知。部分数据的平均 Token 为已知小计/冻结用例数，同样标识；正式 JSON 的 total 保持 null，不能把小计写成完整总量。覆盖表同时提供完整总量、小计、完整覆盖及部分记录数。全缺失仍显示“-”。普通输入和缓存命中率必须按同题、同源的输入及缓存指标配对计算，未知 Cache Write 不能按0扣减，不能用来自不同题目的边际小计计算比率。

站点评测二级维度汇总和旧版美观度二级维度汇总均使用两层表头：上层按一级维度连续合并分组，下层展示二级指标；不同一级维度使用不同且稳定的表头颜色，固定身份列纵向合并，不改变数据和评分口径。

新版 `web-aesthetic-v2` 仅汇总 `scored` 样本。展示各维均分、逐题六维档位、硬伤明细和未评分原因。缺图或空白的 `not_scored` 不补零，A-3 为 NA 时不进入该维均分。硬伤不额外扣分。新旧口径不可合并统计，需分别出报告。

旧版 `web-aesthetic-v1` 每题的美观度一级维度由所属二级检查点确定性计算：`MET=100`、`PARTIAL=50`、`UNMET=0`，`NA` 排除分子和分母；护栏项与加分项等权进入所属一级维度。跨题汇总时，六个一级维度和 32 个二级检查点分别按适用题目等权平均。报告数据 JSON 必须保留每项平均分、得分合计及四种状态计数。领导版 Markdown 在原有“一级维度、二级维度”章节下增加对应的美观度子表。

## 运行

安装独立 ZIP 后，先确定客户端中的 `report-web-e2e` Skill 实际目录并填写绝对路径。使用批次根配置显式生成统一数据和 Markdown：

```bash
REPORT_SKILL_DIR="/absolute/path/to/report-web-e2e"
python3 "$REPORT_SKILL_DIR/scripts/aggregate_web_e2e_results.py" \
  --input /path/a.zip --input /path/b.tar.gz \
  --config /path/<batch_id>/<batch_id>__report-config.yaml \
  --output-dir /absolute/report-output
```

独立使用时必须显式传 `--config`，聚合脚本本身不导入 WildClawBench 模块。在 WildClawBench 工程根目录运行时可省略 `--config`，脚本才会按回传包的 `batch_id` 读取兼容默认路径。

再使用当前 Codex 工作区提供的 Node.js 和 `@oai/artifact-tool` 生成 Excel。必须先按 `spreadsheets` Skill 要求加载工作区依赖、创建临时 `node_modules` 链接，并执行一次 artifact operation 标记；不得改用系统 `openpyxl`。

```bash
REPORT_TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
node "$REPORT_SKILL_DIR/scripts/build_web_e2e_workbook.mjs" \
  --input /absolute/report-output/web_e2e_report_data.json \
  --output "/absolute/report-output/Web站点端到端评测报告_${REPORT_TIMESTAMP}.xlsx" \
  --preview-dir /tmp/web-e2e-report-preview
```

若 Windows 上 `artifact-tool` 的 `workbook.render()` 发生原生进程崩溃，可在已复现最小用例后追加 `--skip-preview true` 仅跳过内置预览。此时构建结果会明确返回 `preview_status=EXTERNAL_REQUIRED`，必须再用可用的独立只读渲染器逐表生成并检查四张预览；不得把跳过渲染本身当作视觉验收通过。

生成后检查四张 Sheet 名称和顺序，逐表渲染预览，扫描公式错误，并核对 Excel 总平均分、完成率、用例数和效率指标与 JSON/Markdown 一致。

## 统计边界

- 总平均分：全部声明用例等权平均；执行错误、超时和评测异常按标准 task score 的 0 分纳入。
- 正常完成：评测状态为 `completed`，且执行状态为 `completed` 或默认的 `not_recorded`；后者只表示未采集 Token、耗时等执行记录。
- 执行错误数与超时数：只统计显式 `execution_record.json` 中的状态；存在 `not_recorded` 时必须在结论中说明未采集范围，不能把 0 解读为已验证没有错误。
- 完成率：正常完成数 / 用例数。
- 资源总量：每指标独立判断完整覆盖，只有该 unit 所有题目均有有效 observed / inferred（或兼容 legacy）值时才提供完整总和；null、partial、masked、unverified、unavailable 均不计作完整值。负数、非有限值、非整数计数无效。Excel 总览保留任务耗时，Token明细移入效率 Sheet；资源覆盖表位于效率 Sheet 的耗时表下方，Markdown继续披露覆盖。浅黄色 Token 小计仅是展示补充，不升级正式 total。全缺失时小计也为空，不能补零。用例明细保留来源状态与警告。
- 资源口径：输入含缓存，推理输出是输出子集，均不重复加总；新执行的流程耗时统一为 Prompt 发送至本机确认终态，排除发送前准备及评分、报告阶段；原生任务耗时单列。历史不同边界不得静默混算，须生成带原件 SHA 的独立补充审计。请求数为各 Harness 原生请求/响应事件或经对账的推导值，不等于 HTTP 尝试次数。主任务以外的后台与未关联子智能体消耗不纳入主任务总计。不得以模型估算补齐指标；历史缺 collection 的有效字段按 legacy 读取。
- 格式准确率：优先按工具调用数加权；缺调用数但全部题目都有准确率时取题目等权平均。
- 一级、二级维度：仅详细 Profile 生成，按题目等权平均；异常题目的维度分为 0。
- 美观度总分：仅详细 Profile 生成；按版本分别对新版 `scored` 或旧版 `completed` 的用例等权平均，独立于功能总分；美观度取证异常保留为空并计入样本数说明。
- 旧版美观度一级维度：单题内按所属适用二级检查点的百分制分数等权平均，加分项同样增加分子和分母；再对有正式美观度结果的题目等权平均。
- 旧版美观度二级维度：按检查点汇总 `MET/PARTIAL/UNMET/NA`，`平均分=(MET×100+PARTIAL×50+UNMET×0)/(MET+PARTIAL+UNMET)`，`NA` 排除分母。
