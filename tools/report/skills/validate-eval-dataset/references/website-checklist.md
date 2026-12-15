# Web 站点评测静态校验清单

任务 frontmatter 的 `tags` 包含 `web-site-gen` 时自动应用以下规则。

1. frontmatter 的 `sub_category` 必须使用网站生成场景登记的二级场景，不能继续使用旧的统一值“自然语言页面构建”。
2. 任务 ID 必须能推导出 `task_<序号>_<slug>`，并存在 `eval/checks/website/tasks/task_<序号>_<slug>.py`。
3. 检查器必须能被 Python AST 解析；校验过程禁止导入或执行检查器。
4. 检查器必须静态声明字符串序列 `RUNTIME_KEYS` 和 `VISUAL_KEYS`。前者精确覆盖 Rubric 中所有非 `visual_layout` key，后者精确覆盖所有 `visual_layout` key，均不得重复。
5. 检查器必须声明 `async run(page, screenshot_dir)`；存在视觉 key 时必须声明 `async capture_visual(page, screenshot_dir)`。
6. 每个 Rubric Criterion 必须有连续编号、合法且唯一的 key、必填 primary/secondary、正权重，以及 `Score 1.0` 和 `Score 0.0`。primary 只允许 `content_structure`、`interaction_function`、`visual_layout`，所有权重总和允许千分之一以内的十进制舍入误差。
7. 新题 Prompt 写明“请在当前工作区根目录创建项目。启动时如遇端口冲突，请选择其他可用端口。”素材路径相对工作区。历史题保留 `/tmp_workspace` 写法。具体 npm 安装、构建和启动协议由评测框架统一处理。
8. Workspace 必须为 `workspace/extension/07_Website_Generation/task_<序号>_<slug>` 且包含 `exec/`。这是当前 `src/utils/website_checks.py` 实际复制评测素材的固定契约。
9. 检查器字符串常量引用 `/tmp_workspace_eval` 时，对应 Workspace 的 `eval/` 必须包含 `.gitkeep` 以外的评测素材。

`3D建模与交互` 场景使用桌面 Web E2E 评分，单题沿用原始 3D 题面的操作、三档分值和一至两个核心项。静态校验检查四个一级维度、十二个二级维度的归属、40/25/20/15 的一级权重和桌面工作目录。该场景无需旧容器入口的逐题 Playwright 检查器。

确定性缺失或不匹配均为 `FAIL`，对应问题码为：

- `WEBSITE_CHECKER_MISSING`
- `WEBSITE_CHECKER_SYNTAX_INVALID`
- `WEBSITE_CHECKER_ENTRYPOINT_MISSING`
- `WEBSITE_RUNTIME_KEYS_MISMATCH`
- `WEBSITE_VISUAL_KEYS_MISMATCH`
- `WEBSITE_RUBRIC_DIMENSION_INVALID`
- `WEBSITE_RUBRIC_FORMAT_INVALID`
- `WEBSITE_RUBRIC_WEIGHT_INVALID`
- `WEBSITE_SUB_CATEGORY_INVALID`
- `WEBSITE_STARTUP_CONTRACT_MISSING`
- `WEBSITE_WORKSPACE_LAYOUT_INVALID`
- `WEBSITE_EVAL_FIXTURE_MISSING`

本 Skill 不在宿主机启动 npm、站点、Chromium 或 Playwright。定位器稳定性、真实交互、截图质量和浏览器依赖只能通过评测容器中的运行时测试确认，静态 `PASS` 不表示 Playwright 端到端已经执行成功。

3D 用例分别位于 `tasks/web/3d-modeling/<category>/` 和 `tasks/web/3d-modeling-rsi/<category>/`，`Workspace Path` 对应 `workspace/web/<dataset>/<category>/<task_id>`，题面显式声明 `web-3d-modeling-v1`。
