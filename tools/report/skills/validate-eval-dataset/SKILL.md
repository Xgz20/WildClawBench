---
name: validate-eval-dataset
description: 校验 WildClawBench 评测任务的 Markdown/frontmatter、评分契约、Workspace、Skills、Env、Warmup，以及 web-site-gen 的 Playwright 动态评分静态契约；当用户要求检查新增评测集、Web 站点评测用例、任务 ID、任务目录或评测框架兼容性时使用。
---

# Validate Eval Dataset

资源检查按执行时的exec覆盖层解析路径，保留中文和空格，并核对ZIP/XMind内部附件。
题内Python使用AST读取完整路径常量及可静态追踪的grade辅助函数，不执行任务代码。
设计中的缺失输入须通过 `expected_missing_inputs` 显式声明；若该负例文件意外出现则报错，
不能为消除告警补造缺失内容。

使用仓库内脚本做确定性静态校验。默认扫描 `<repo>/tasks`（包含 `tasks/extension`，排除仅供阅读的 `tasks/cn` 副本），也可重复指定 `--task-dir`、`--task-path`、`--task-id`；`--task-id @file` 按行读取 ID 清单。需要专门检查中文副本时显式加 `--include-doc-copies`。

新题验收加 `--check-relative-paths`，检查常见输入目录并将可能与操作系统绑定的路径标为 `PROMPT_PATH_REVIEW`。按[路径规范](../../../../tasks/README.md#新题的跨平台路径规范)逐项核对输入、交付和评分路径。明确考察的命令、路径字面量保留原文。历史集复核默认沿用原校验规则。

注册数据集用`--dataset-id general-challenge`（或系列ID加`--release-id`）按显式版本清单选题；缺题为FAIL，不能用空目录代替验收。可加`--repo-root`选择受控checkout。显式单题路径用于制作阶段，自动核验该系列的来源、标签、命名空间、Workspace分类层、真实GT、评分key与七维能力映射；不要求尚未制作的其它题齐全。仅整版选择额外校验配额和冻结锁一致性，仍不执行作者评分代码。

```bash
python3 .agents/skills/validate-eval-dataset/scripts/validate_eval_dataset.py
python3 .agents/skills/validate-eval-dataset/scripts/validate_eval_dataset.py \
  --task-dir tasks/extension --output-dir /tmp/wcb-static-validation
```

脚本只读取任务和仓库资源，不执行评分代码、Playwright 或宿主机 Warmup。它会检查 frontmatter/章节、`grade()` AST、rubric key/weight、Workspace 引用、`skills/<name>/SKILL.md`、Env 名称和当前环境中的存在性，以及非空 Warmup 命令的静态危险模式和引用文件。任务 `tags` 包含 `web-site-gen` 时，自动追加检查网站二级场景 `sub_category`、Playwright 模块、异步入口、Runtime/Visual keys、Web Rubric、Prompt 中的项目目录与端口冲突说明、workspace 布局和 eval 素材。按 `TASK_TEMPLATE_v2`，`Skills`、`Env`、`Warmup` 标题必须保留；空 Warmup 是合法 no-op，不会产生 `WARMUP_EMPTY`。只有显式 `--smoke` 才在一次性 Docker 容器中运行非空 Warmup；缺少镜像或 Docker 输出 `SMOKE_UNAVAILABLE`。

报告使用 `PASS`、`REVIEW`、`FAIL`：确定性契约/文件/变量问题为 `FAIL`，统计或 smoke 不可用为 `REVIEW`（可用 `--fail-on review` 升级门禁）。JSON 的 `summary.action_summary` 和 Markdown 的“结论摘要”会按 task ID 列出需要修改、需要人工审核和未发现问题的用例，并给出修复建议。默认写入 `<repo>/report-workspace/eval-dataset/static/<timestamp>_<scope-hash>/report.{json,md}`；Env 只输出变量名和 `present/missing`，不输出值。

通用规则见 [references/checklist.md](references/checklist.md)；检查 Web 任务或解释 `WEBSITE_*` 问题时读取 [references/website-checklist.md](references/website-checklist.md)。
