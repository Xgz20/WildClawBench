# 静态校验清单

1. frontmatter 必须存在、是 YAML mapping、没有重复 key；`id`、`category`、`difficulty`、`modality`、`timeout_seconds` 和 `grading_type` 类型可被框架消费。
2. 声明的 category 要与任务父目录一致；ID 不得在选择范围内多义，文件名通常应包含声明 ID。
3. `Prompt`、`Workspace Path` 和与评分类型对应的 `Automated Checks`/`LLM Judge Rubric` 章节必须可解析。`grade()` 只用 Python AST 检查，禁止导入或执行任务作者代码。
4. `Workspace Path` 从仓库根定位素材目录。新题的 Prompt 从当前工作区定位文件，分隔符用 `/`。例如 `input/销售 明细.csv` 应来自 `exec/input/销售 明细.csv`。核对 `results/` 交付物与规则、证据声明一致，不要求产物预先存在。检查普通题目是否误写了绝对路径或默认终端，保留明确考察的命令和字面量。历史题的 `Workspace Path` 为 `/tmp_workspace` 且宿主机不存在该目录时仍记为 `REVIEW`。
5. Skills 中每个名称必须对应 `<repo>/skills/<name>/SKILL.md`（或任务 `Skills Path`/绝对 `skills_path` 下的同名目录），缺失或不可读是 `FAIL`。
6. Env 每行只解析变量名，检查 POSIX 名称、重复声明和当前进程存在性；报告永远只包含 `present/missing`。
7. Warmup 章节必须存在；不需要预热时保留标题并置空正文，表示合法 no-op，不产生问题。只有非空 Warmup 才检查 shell 语法、引用文件和危险模式；不可解析脚本和宿主机删除/提权/网络/daemon 命令须显式报告。`--smoke` 的运行边界见脚本与 `smoke.py`。
8. `tasks/extension/task_sources.yaml` 存在时校验 YAML 可读和 `tasks` 映射；缺失或任务 ID 无法追溯为 `FAIL`。
9. `tags` 包含 `web-site-gen` 时自动启用 Web 专项静态协议；检查网站二级场景 `sub_category`、Playwright 模块、Rubric 与 key 对齐、Prompt 中的项目目录与端口冲突说明，以及 workspace/eval 素材，详细规则见 [website-checklist.md](website-checklist.md)。
10. catalog注册数据集使用独立分类、来源表、能力映射和Workspace根；ID必须带系列命名空间，Workspace需含分类层和完整task_id，exec/gt隔离，GT不能只有占位文件。静态规则扫描整个Automated Checks的网络/LLM导入，不执行代码。整版`--dataset-id`选择检查显式清单、全部预期统计/配额；已冻结版还必须与原锁完全一致。
11. 注册题面的`dataset_report`单行JSON必须与系列分类中文名、顺序和能力映射一致；它是评分侧冻结报告依据，不是被测端输入。

报告解读：`summary.action_summary.tasks_to_fix` 是确定性问题清单，应修复后重跑；`tasks_for_review` 是需要人工确认的边界问题；`tasks_pass` 只表示当前规则下未发现问题，不等于质量已被统计证明。
