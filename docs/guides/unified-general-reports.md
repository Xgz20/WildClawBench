# CLI / 端到端统一报告

公开入口 `eval/run_unified_report.py` 只读冻结材料，不执行候选、不调用裁判、不覆盖原分数。
平台可以混合选择 CLI 执行与评分组、AgentCube 通用执行的配置单元与评分记录，并显式选择轮次。
支持已登记用例库中的通用场景和 Web 场景；两种场景分开选源及生成，原报告入口保留。

## 来源和兼容性

- CLI：原执行 `scoring-input/task.json`、输入清单、`provenance.json`，以及所选评分组最终版本的原 `result.json`。
  若评分使用经原生轨迹恢复的独立输入，平台传入该评分作业冻结的输入清单，并同时保存原清单和
  恢复绑定回执；原题面及轨迹格式以外的素材必须一致，不能拿另一版本的清单替代评分实际输入。
- 端到端：原 `batch.json`、冻结原题面、原执行素材、私有评分素材和绑定最终执行尝试的标准评分。
  素材清单已声明的工作区内相对符号链接按链接字节大小及 SHA 校验，清单包含原目标时也核对目标。
  兼容旧清单只记录链接大小和 SHA 的形式；不跟随链接读取内容。未声明、越界或已变化的链接，
  以及作为题面/回执来源的符号链接仍拒绝，原材料和清单保持不变。
- 对齐已选来源的用例 ID、原始题面 SHA、解析后的 Prompt/Rubric/权重/声明以及原执行/私有评分材料指纹。
  题面相同但素材不同也会拒绝；不读取当前仓库题目补写历史。旧产物材料不全时说明原因，可继续使用原报告。
- 数据集 `digest` 是所选冻结题面、契约和素材的比较指纹，`identity_mode` 显式说明其范围；
  各来源的原用例库/发行/完整数据集摘要单独保留，不冒充原数据集发行摘要。
- 规范快照独立采用 `wildclawbench.unified-report-snapshot/v1`，不伪造 General E2E submission 或 return package。
  原回传包的正式验收继续由 `report-general-e2e` 及原契约执行。

## 通用真实工作集 v6 与 v7 合并

此兼容范围仅包含 `general-work` 的两个已核验发行版。70 题的提示词、执行契约和公开材料相同。
检索 004《鲁迅留日思想与五四杂文的史料检索及比较》的私有参考和评分规则有更新。

1. 部署配套的平台、执行器、评分读取器及统一报告读取器。评分 Skill 从 `0.29.25` 起支持本次升级。
   保留 v6、v7 的冻结发行制品和历史评分目录。
2. 在每个已有有效评分的 v6 来源内，进入要用于比较的 CLI 评分组或端到端评分记录，
   点击「按 v7 重评检索 004」。确认所选轮次和裁判环境后提交。单轮批次仅派发一题，多轮批次只更新尚未升级的对应轮次。
   不重跑被测执行，不重建评分组。尚未评分的 v6 批次使用当前框架的单题会话评分即可。
3. 等待评分有效并显示「检索 004 已按 v7 评分」，再在统一报告选用原评分组或记录和 v7 来源。
   原有 69 题成绩保持，历史版本仍可查。未升级的纯 v6 评分仍能单独出原版报告。

执行回执和原数据集身份保持 v6。仅在本次评分工作目录中构建私有评分包。
`attempt-manifest.json` 中的 `source.scoring_revision` 保存两版发行身份和检索 004 的摘要。
预检核对评分尝试、执行标识、验分材料、私有规则和参考文件。缺少 v7 评分或摘要不匹配时拒绝混合生成。
报告按 v7 计算比较指纹，在「评分配置」和 JSON 来源中保留各自的原始发行版本。

## 口径

复用报告 Skill 的 `score_summary` / `grouped_score`，以及既有 `aggregate_case` 多轮算法：
每题先对有效轮次求均分，再对有效用例等权平均；有效零分保留，异常/未评分不补零。
比较对象独立计算成绩，不把不同模型、Harness 或裁判协议混成全局均分。
裁判配置与实际记录的协议分别披露，协议不同或缺失时提示为组合对照。

JSON、Markdown、HTML、XLSX 共用同一组 `presentation.tables`。
得分表先按单元的总平均分降序排列，再据此生成单元行块及用例对比列；分类、难度或单题分
不单独改变单元排名。效率表沿用正式样例：Token 表按总 Token 升序，任务耗时表按总任务耗时升序，
缺失值置末；部分已知小计保留覆盖标记。真实零分排在无有效均分之前，同分按单元 ID 稳定排序。
该顺序属于派生报告，不重排来源快照或修改冻结评分。
资源只读取已验证原执行中的显式字段；没有接入公共口径的资源或细分能力保持未知，不从总分或流程耗时推算。

## 领导版主表契约（v2）

页面及 JSON / Markdown / HTML / Excel 使用 `wildclawbench.leadership-presentation/v2`，
统一读取 `render_blocks` 中的全部主表、覆盖表和子表，不再将工作簿压缩成单张摘要。

- 通用：总览、分类、Agent 能力、难度、模态、效率资源、工具调用七章；沿用正式报告器的
  五维真实工作任务映射和七维通用回归映射。逐题对比、分轮版本、评分配置、覆盖及来源索引作附录。
- Web：独立的站点评测指标、效率对比、难度对比、用例对比明细四 Sheet。详细 Profile 保留功能
  一级/二级、美观度一级/32 个检查项及交叉对比；ArtifactsBench 轻量 Profile 只展示原有总分/难度，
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
