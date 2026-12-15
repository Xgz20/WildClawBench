# 通用场景 v2 契约

## 任务与目录

以下路径为旧扩展集默认值。注册数据集以`datasets/catalog.yaml`和系列`dataset.yaml`为准，例如挑战集使用`<编号分类>_task_<NNN>_<slug>`，题面在`tasks/general/challenge/<编号分类>/<task_id>.md`，素材在`workspace/general/challenge/<编号分类>/<task_id>/{exec,gt}`。题面的`category`使用系列定义的逻辑分类键。

- task ID：`<Category>_task_<NNN>_<slug>`；`NNN` 为分类内三位编号，已存在、已登记或 invalid 保留编号都不可复用。
- 本仓库的基础回归任务写入 `tasks/general/regression/<Category>/<task_id>.md`，素材写入 `workspace/general/regression/<Category>/<task_id>/{exec,gt}`。
- `exec/` 的内容直接放入被测工作区，`gt/` 仅提供给评分器。无输入时保留目录并提交 `.gitkeep`。注册数据集必须有非空真实 GT。
- 新题在各系统共用同一份 Prompt。以当前工作区为根，简单文件可用自然语言说明位置，多层路径用 `/` 分隔并以反引号包住完整路径。例如读取 `input/销售 明细.csv`，写入 `results/汇总.xlsx`。交付物和证据路径须与评分代码一致。
- 不把素材来源、`exec/`、容器或宿主机绝对目录写成被测端文件位置，不指定默认终端。题目明确考察的系统、命令、解释器和必须原样保留的路径字符串按原要求处理。

## Frontmatter 与章节

必需 frontmatter：`id`、`name`、`category`、`timeout_seconds`、`modality`、`attachment_size_limit_mb`、`difficulty`、`grading_type`、`tags`。`hybrid` 还必须有和为 1 的 `grading_weights`。

注册数据集另由生成器写入`dataset_report`单行JSON（有效的YAML flow值）：系列、分类中文名/顺序及能力映射须与系列定义一致。它只随完整题面进入私有评分包，被题面SHA锁定；脱仓报告不读取当前源码，也不需要增加PyYAML依赖。不要手填一份与系列映射不同的报告快照。

必需章节按以下顺序生成：

1. `Prompt`
2. `Expected Behavior`
3. `Grading Criteria`
4. `Automated Checks`
5. `LLM Judge Rubric`
6. `Workspace Path`
7. `Skills`
8. `Env`
9. `Warmup`
10. `Additional Notes`

无内容的可选执行章节保留标题并让正文完全为空；不要写 `N/A`、`无`、说明文字、注释或空代码块。

## 评分选择

- `automated`：交付物和正确性可由确定性代码充分判断。提供 `grade()`，Rubric 为空。
- `llm_judge`：核心质量只能由语义判断。Automated Checks 为空，提供结构化 Rubric。
- `hybrid`：确定性正确性与主观质量都重要。两部分都提供，并显式给出 `grading_weights`。

Automated Checks 约束：

- `def grade(**kwargs) -> dict`，从 `Path(kwargs["workspace_path"])` 拼接题目约定的相对路径，例如 `root / "results" / "汇总.xlsx"`。
- 不调用 LLM 或外部服务；每个 checkpoint 独立返回 `0~1`，并显式返回 `overall_score`。
- 只读取 Agent 交付、输入和 `gt/`；不得修改结果。候选漏交或业务错误按契约返回分数；缺GT、缺依赖、规则自身崩溃须保留评测异常，不能用通用异常捕获补成能力零分。
- 对合理的等价表示做必要归一化，避免把实现风格当成业务正确性。

通用 Rubric 约束：

- 标题固定为 `### Criterion N: 名称 (key: stable_key, weight: 0.X)`，不要添加专项 `primary/secondary`。
- key 唯一，权重之和为 1；每项至少包含明确可判的 `1.0` 和 `0.0`，建议使用 `1.0/0.75/0.5/0.25/0.0`。
- 不用“基本正确”“质量较好”等无法复核的循环描述。

能力映射使用评分结果中的真实 key：

- `automated` 单独评分沿用 legacy 执行路径，映射未加前缀的自动评分 key。
- `llm_judge` 映射 `llm_judge.<key>`。
- `hybrid` 映射 `automated.<key>` 和 `llm_judge.<key>`。
- `overall_score` 不与组成项重复映射；仅真正的单分制任务才单独映射它。

## 前置条件

- `Skills` 只声明仓库中真实存在且可读的 `skills/<name>/SKILL.md`。
- `Env` 只写合法变量名，不写值；生成时当前环境必须已注入。
- `Warmup` 只写必要、可静态检查、可直接成功的命令。没有 Warmup 就让章节为空。
- Prompt 的输入路径对应 `workspace.exec` 中的 `target`。例如 `input/销售 明细.csv` 对应 `exec/input/销售 明细.csv`。评分真值来自 `workspace.gt`，不得在 Prompt 暴露。
- 每个附件默认不超过 5 MiB，确有必要可提高到 20 MiB，不能超过仓库约定上限。

## 专项协议边界

- `07_Website_Generation`、`web-site-gen`、Playwright checker。
- `ppt` tag、PPT/图片专项 `primary/secondary` 指标或专项evidence pipeline；普通办公交付或视觉输入按通用业务契约另行取证，不因文件格式自动判为专项。
- 把公开网页来源误当作运行时依赖。只有任务执行时必须访问的稳定信源才进入 `runtime_sources`。
