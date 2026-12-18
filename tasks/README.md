# 评测任务目录

题面位于 tasks/<场景>/<数据集>/<分类>/<任务 ID>.md。逐题素材在 workspace/ 下使用相同的场景、数据集、分类和任务 ID。

- general/wildclawbench/en 为上游原版题面。cn 是阅读译本，共用 en 的素材。
- general/regression、general/work、general/challenge 分别维护基础回归、真实工作和挑战场景。
- web/artifactsbench、web/custom 和 ppt/custom 分别维护 ArtifactsBench、自建 Web 及 PPT 专项。

平台用例目录由 [case-library.yaml](../datasets/case-library.yaml) 注册场景、数据集和可运行方式。开源 WildClawBench 用中文译本展示，执行沿用原版。标记 `invalid` 的题目退出新任务范围，`draft` 题目可浏览，执行需显式纳入。

固定范围的批次按数据集冻结清单选题。目录和 CLI 的说明见[通用场景自建评测集说明](../docs/guides/general-e2e/通用场景自建评测集说明.md)。

新增题目请使用 [TASK_TEMPLATE_v2.md](TASK_TEMPLATE_v2.md)，在对应数据集登记来源和能力映射后做静态校验。已有编号（含停用任务）继续保留，无输入的题目可用 `exec/.gitkeep` 表示空工作区。

## 新题的跨平台路径规范

同一题在 Windows、Linux 和 macOS 上共用一份正文。新题以**当前题目的工作区根目录**为基准描述文件位置。题目只给出业务要求和交付位置，执行器负责打开工作区，Harness 决定使用哪种终端。

> 请读取当前工作区 `input/销售 明细.csv`，按产品汇总销售额，生成 `results/销售汇总.xlsx`。

| 位置 | 写法和含义 |
| --- | --- |
| `## Workspace Path` | 从仓库根目录定位素材，如 `workspace/general/regression/<分类>/<任务 ID>`。此字段仅供框架使用。 |
| 公开素材 | 将示例输入放在素材目录的 `exec/input/销售 明细.csv`。执行时 `exec/` 里的内容构成工作区，题面省去 `exec/`。私有 `gt/`、`eval/` 不向被测端公开。 |
| `## Prompt` 和公开附件 | 简单文件可写“当前工作区的说明文件 `说明.md`”。多层路径统一用 `/` 分隔，用反引号包住完整路径，保留空格、大小写和扩展名。 |
| 交付与评分 | 通用文件交付优先放在 `results/`。题面、评分标准、`judge_evidence` 和检查代码指向同一位置。规则从 `Path(workspace_path)` 拼接相对路径，不依赖评分进程的当前目录。 |

新题不写宿主机目录、盘符、`/workspace`、`/tmp_workspace` 或越出工作区的 `../`。不根据操作系统指定 PowerShell、Bash 等默认终端。Web 建站题可写“请在当前工作区根目录创建项目。启动时如遇端口冲突，请选择其他可用端口。”

提交前按 `exec/` 的目录结构检查输入能否定位，确认交付路径与评分读取路径一致。换一个工作区根目录后，普通任务的正文与检查逻辑都应直接适用。

新题验收时在仓库根运行以下命令，将末尾目录替换为实际选题范围。

```bash
python3 .agents/skills/validate-eval-dataset/scripts/validate_eval_dataset.py \
  --check-relative-paths --task-dir tasks/general/regression
```

该选项核对 `input/`、`fixtures/`、`attachments/` 等常见输入引用，并将可能依赖机器路径的写法列为 `PROMPT_PATH_REVIEW`。生成器也会在预检结果中给出 `path_review` 提醒。自然语言描述和特殊目录仍需人工核对。

若考点就是指定系统、命令、解释器或路径字面量，应保留原要求并说明适用环境。引文、代码、测试数据、安全载荷和要求逐字输出的字符串不得批量替换。历史冻结题继续使用原文和已有路径映射，迁移题面时另发版本。

## QwenWork macOS General 前置核验

真机执行前，使用仓库内的只读入口核对原始日志 metadata：

```bash
python3 tools/qwenwork_metadata_preflight.py /绝对/原始日志根
```

入口只读取指定文件或目录下的 `.json`/`.jsonl`，从日志对象显式字段提取
`sessionId` 和绝对 `cwd`，并统计每个 segment 的 `known`、`total`、`missing`、
`mismatched`。它不会启动 QwenWorkCN、申请 slot、读取历史 canary、读取 usage 或
terminal，也不会从目录名或其他日志推断绑定关系。`usage` 和 `terminal` 固定为
`null`，缺少真机原始日志时状态为 `blocked`。
