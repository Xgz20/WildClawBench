# 对比与发布配置

用 `units --with-goal` 读取冻结的评测目标及单元清单。Codex 在本地为本次报告编写 `options.json`，所有字段可选。默认沿用 `evaluation_goal`，无需重复填写。用户另有要求时用 `goal` 覆盖本次报告的目标，不改动原包。`title` 为对外标题，`takeaway` 为已核实的补充结论。

`focus` 可选 benchmark、configuration、prompt、components、version、model、harness、stability。`focus` 决定专项标题和展示重点，具体配对由 `pairs` 指定。`aliases` 使用真实来源 ID 作键，值填完整、唯一的可读名称。`details_url` 和 `archive_url` 分别填写读者有权限查看的在线明细及归档章节，使用 HTTPS。`reference_url` 仅留作审阅参考，不进入正文。

```json
{
  "title": "通用评测 · 客户端配置对比",
  "goal": "在同一模型下比较提示词和组件的效果与执行效率",
  "focus": "configuration",
  "pairs": [
    {"axis":"components","label":"原提示词下换组件","baseline":"original-stock","target":"original-replaced"},
    {"axis":"components","label":"新提示词下换组件","baseline":"new-stock","target":"new-replaced"},
    {"axis":"prompt","label":"预装组件下换提示词","baseline":"original-stock","target":"new-stock"},
    {"axis":"prompt","label":"替换组件下换提示词","baseline":"original-replaced","target":"new-replaced"}
  ]
}
```

将示例 ID 换成 units 输出的真实 ID。每个 pair 仅要求 baseline 与 target，axis 可取除 benchmark 以外的任一主题，默认 configuration。label 描述固定条件和对比方向。两个版本只需一个 pair，多个同类参照可共用基线。不要仅凭标签缺失推断使用原版配置。

## 选材

- 先说明对象、范围、主要发现。总览并列任务效果和用户体验，出现体验损失时分表排序。两项一致可合并。未提供历史核验数据时保持体验未知。任务执行失败、人工确认计零和模型重连分别统计。
- 根据目标选择专项。比较客户端时关注相同模型和同题集合，版本回归关注退化题，比较提示词和组件时保持其他条件尽可能相同，稳定性关注失败题数、恢复、体验降幅。总分不替代分类、能力或证据，最终得分不覆盖历史中断。
- 配对仅取双方都有效的同一任务。资源只比较双方都有完整可核对数值的同题，另列覆盖。百分比按目标均值除以基线均值减一，基线为零时不推算。多轮每题先求均值。不得把未上报 Token 当作零、把工具次数当成功率或把总 Token 降幅直接换算为成本。
- 分类、能力、难度使用标准报告表及冻结口径。单一模态简写，Web 按实际指标保留适用维度和缺测。深蓝为表头，浅色隔行，绿色表示该列最优；图示比例与数字对应，正文解释缺失。若数据不足则限制结论范围，不能使用外部报告补数据。
- 审阅时核对目标、对比方向、每组样本数、分母及缺测、可读名称、在线链接和归档人群。通过审核的草稿不可静默替换。
