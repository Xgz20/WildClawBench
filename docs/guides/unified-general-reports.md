# CLI / 端到端统一报告

公开入口 `eval/run_unified_report.py` 只读冻结材料，不执行候选、不调用裁判、不覆盖原分数。
平台可以混合选择 CLI 执行与评分组、AgentCube 通用执行的配置单元与评分记录，并显式选择轮次。
支持已登记用例库中的通用场景和 Web 场景；两种场景分开选源及生成，原报告入口保留。

## 来源和兼容性

- 平台按批次保存顺序传入报告单元后缀，排除「正式」「调试」「废弃」及包含 `round` 的标签（不区分大小写）。统一报告和端到端独立报告使用 `unit_display.tags`，CLI 独立报告从临时单元目录的 `.wcb-unit-display.json` 读取 `tags`。显示标签不改变模型、Harness、原始单元 ID 或评分来源。
- CLI：原执行 `scoring-input/task.json`、输入清单、`provenance.json`，以及所选评分组最终版本的原 `result.json`。
  若评分使用经原生轨迹恢复的独立输入，平台传入该评分作业冻结的输入清单，并同时保存原清单和
  恢复绑定回执；原题面及轨迹格式以外的素材必须一致，不能拿另一版本的清单替代评分实际输入。
- 端到端：原 `batch.json`、冻结原题面、原执行素材、私有评分素材和绑定最终执行尝试的标准评分。
  素材清单已声明的工作区内相对符号链接按链接字节大小及 SHA 校验，清单包含原目标时也核对目标。
  兼容旧清单只记录链接大小和 SHA 的形式；不跟随链接读取内容。未声明、越界或已变化的链接，
  以及作为题面/回执来源的符号链接仍拒绝，原材料和清单保持不变。
- 同一评测集可混选不同冻结版本。预检按用例 ID 比较提示词、执行条件、规则、评分标准、权重、题面和材料指纹。
  差异只作提示。用户可直接生成报告，也可自行选择重跑或重评后重新预检。两步都不会自动创建任务或替换成绩。
- 比较范围取各来源用例的并集。未选或缺席的用例留空，各对象按自己的有效成绩计算均分。
  “比较条件”列出各来源的执行用例版本、实际评分用例版本和差异项。不同来源可以有差异，每份回执仍须和自己的原执行、评分材料相符。
- 预检只读取所选来源保存的材料。旧产物材料不全时说明原因，可继续使用原报告。
- 数据集 `digest` 是所选冻结题面、契约和素材的比较指纹，`identity_mode` 显式说明其范围；
  各来源的原用例库/发行/完整数据集摘要单独保留，不冒充原数据集发行摘要。
- 规范快照独立采用 `wildclawbench.unified-report-snapshot/v1`，不伪造 General E2E submission 或 return package。
  原回传包的正式验收继续由 `report-general-e2e` 及原契约执行。

## 口径

复用报告 Skill 的 `score_summary` / `grouped_score`，以及既有 `aggregate_case` 多轮算法：
每题先对有效轮次求均分，再对有效用例等权平均；有效零分保留，异常/未评分不补零。
比较对象独立计算成绩，不把不同模型、Harness 或裁判协议混成全局均分。
裁判配置与实际记录的协议分别披露，协议不同或缺失时提示为组合对照。

JSON、Markdown、HTML、XLSX 共用同一组 `presentation.tables`。
得分表先按单元的总平均分降序排列，再据此生成单元行块及用例对比列；分类、难度或单题分
不单独改变单元排名。效率表先按完整的总 Token 或总任务耗时升序排列，随后列出部分统计和无记录的单元。
部分小计不参与完整数据排名。真实零分排在无有效均分之前，同分按单元 ID 稳定排序。
该顺序属于派生报告，不重排来源快照或修改冻结评分。
资源只读取已验证原执行中的显式字段；没有接入公共口径的资源或细分能力保持未知，不从总分或流程耗时推算。

## 执行资源的证据与覆盖

执行版本和尝试 ID 决定资源来源。端到端读取对应的执行封存清单、资源文件和工具轨迹，核对身份和摘要。
CLI 读取定稿轮次的原生计时、用量回执和调用 ID。改变评分组、评分失败或未评分不应移除原执行资源。
缺少封存材料的旧记录只能使用经验证的历史回执。历史报告保持冻结，要使用新口径需从原执行重新预检生成。

总量只有在覆盖完整时才成立。部分覆盖显示已知小计，平均值、中位数和 P90 各自只使用该指标完整的样本。
例如 3 题分别消耗 100、0、未知，已知小计是 100，平均值为 50，覆盖 2/3。部分回执提供的
小计可累加，但该题不能进入样本均值。多轮模式仍沿用各表所示的按题或按原轮次口径。

- AStudio 和 Codex 的模型请求可由原生用量更新推算。ClaudeCode 优先读取原生请求事件，缺少时按消息推算。
  覆盖和推算来源独立记录，推算样本可有完整计数。所有请求数均受限于客户端可观测事件。
- WorkBuddy 的任务耗时取绑定用户消息至原生终态。旧版只有明确标记此时钟来源时才允许投影到任务耗时。
  可验证的子会话按会话、消息和调用 ID 去重，主任务耗时不叠加并行子任务时间。
- OpenCode 和 DeepSeek Harness 含任务归档中的子会话。QwenWork 按已绑定的完成响应统计。
  无法关联的子会话不计入。DoubaoWork 未提供可靠 Token 和请求数时保留空值。
- 独立 CLI 汇总对每轮只取选定的尝试，区分原生任务耗时和执行器流程耗时。工具计数包含已发起但缺少结果的调用。

## 领导版主表契约（v2）

页面及 JSON / Markdown / HTML / Excel 使用 `wildclawbench.leadership-presentation/v2`，
统一读取 `render_blocks` 中的全部主表、覆盖表和子表，不再将工作簿压缩成单张摘要。

- 通用：总览、分类、Agent 能力、难度、模态、效率资源、工具调用七章；沿用正式报告器的
  五维真实工作任务映射和七维通用回归映射。逐题对比、分轮版本、评分配置、覆盖及来源索引作附录。
- Web：独立的站点评测指标、效率对比、难度对比、用例对比明细四 Sheet。详细 Profile 保留功能
  一级/二级和交叉对比。新版美观度展示六维档位、硬伤和未评分原因，旧版单独汇总原 32 个检查项。
  ArtifactsBench 轻量 Profile 只展示原有总分/难度，
  不虚构功能维度或美观度。功能分与美观度分独立，美观度不加入功能总分。
- 页面、HTML、Excel 保留多级表头、行列合并、数值格式、分数底色及部分统计标记；Markdown 使用
  GFM 表格，合并表头展开为“一级 / 二级”，数据列及统计口径对应工作簿。章节前不生成模型总结。
- CLI 从绑定的原生轨迹补读任务耗时及工具调用，General 端到端从原执行回执/资源/轨迹索引读取，
  Web 从绑定最终执行的原生评分回执读取执行观测值。冻结材料摘要进入快照及读取器指纹；评分 Agent 用量不混入。
- Web 评分必须绑定原结果集的执行 key、attempt 与 SHA，存在题面/工作区来源摘要时严格核对；
  `MET/PARTIAL/UNMET/NA` 保留原值及计数，NA 不补零。多 run 先题内平均再题间等权，原轮次计数独立披露。

主表参照的正式样例：[通用回归60题](https://yf2ljykclb.xfchat.iflytek.com/docx/doxrz8iPqnQispcPCkdIrIKbCqu)、
[真实工作70题](https://yf2ljykclb.xfchat.iflytek.com/docx/doxrzGDnOLJbOsXOtZzggYL5Cah)、
[Web站点](https://yf2ljykclb.xfchat.iflytek.com/wiki/IaExwad6oibivPkISNOrgKArz8d)。
可机器核对的章节和表头记录见 `docs/report-layouts/formal-leadership-samples.json`；样例中的特定历史轮次
复测附表不作为所有数据集固定列，不复制其历史分数或模型总结。

原 `source-snapshot/v1` 继续兼容；已生成报告及其下载 SHA 不变。平台可沿原选源预检并生成新版报告，
无需执行或重新评分。需同步发布框架读取器及平台前后端，无新增环境变量或数据库迁移。

## 命令

```bash
python eval/run_unified_report.py --describe
python eval/run_unified_report.py --spec source-spec.json --prepare-only --output source-snapshot.json
python eval/run_unified_report.py --snapshot source-snapshot.json --validate-only
python eval/run_unified_report.py --snapshot source-snapshot.json --output /new/report-directory
```

输出：`report.json`、`report.md`、`report.html`、`report.xlsx`、`source-snapshot.json`、`report-manifest.json`。
原子发布新目录，来源快照或产物漂移时失败关闭。同一目录同一来源可幂等回读。
离线复算读取已校验快照，不再次读取失去访问权的原始材料；它不替代对原始证据的重新验收。

`--validate-only` 复用正式统计、领导版 Markdown/HTML 和 Excel 渲染器，在临时目录验证后清理，
不发布报告。读取器以 `preflight_schema=wildclawbench.unified-report-preflight/v1` 声明能力，平台据此
将统计及导出纳入预检。平台保存请求时应以 JSON 文本封存原始快照，避免数据库 JSON 浮点格式化
改变权重字面值及快照摘要；不能通过四舍五入权重或忽略校验绕过漂移。

资源来源可带 `resource_basis/resource_status` 记录精确换算依据。例如部分 CLI 的原输入不含缓存，
平台在三项完整时相加换算含缓存输入；Codex 原输入已含缓存，不再次相加。派生统计标记 `inferred`，
原执行用量及评分文件保持不变。
