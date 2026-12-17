---
name: generate-eval-feishu-report
description: 在本地 Codex 中从平台完整离线包 ZIP、通用或 Web 评测报告 JSON 制作飞书评测报告。沿用评测目标，比较模型、客户端、提示词、组件、版本及稳定性，先生成本地审阅稿，确认后使用本机 lark-cli 新建并核验文档。
---

# 飞书评测报告

## 获取同源数据

从平台「报告中心 → 统一报告 → 已生成的报告 → 完整离线包 ZIP」获取原包。平台生成领导版 Markdown、Excel 和标准报告 JSON。本地 Codex 根据读者和评测目标组织飞书报告，负责分析、制图、审阅和发布。全程无需 HaaS。不要触发新评测、重新判分或修改标准报告。

优先直接读取完整离线包，按包内回执核对 JSON、Markdown 和 Excel 摘要。数据不一致时停止，重新获取同一版原包。领导版 Markdown 提供标准结论，Excel 用于逐题复核。所有计算基于同源 JSON，保留全精度到最后一步。若只有 Markdown 和 Excel，先找同版 ZIP 或 JSON，不能从已舍入的表格反推差值。执行回传包和研发排查包仅作证据核查。

## 本地分析与审阅

下列命令从本 Skill 目录执行。`REPORT` 使用离线 ZIP 的绝对路径，也支持 `report.json`、`general_e2e_report_data.json`、`web_e2e_report_data.json` 或仅含其中一份的目录。配置和审阅稿放在本次报告的工作目录，使用绝对路径。离线分析与预览无需登录飞书。

1. 运行 `python3 scripts/feishu_report.py units --source REPORT --with-goal`，核对 `evaluation_goal`、`source_sha256`、单元名称、场景和配置。沿用报告中的目标，用户本次指定了新目标时仅调整本地配置。旧包缺少目标且用户未指定时使用综合对比。读取用户指定的参考文档时使用 lark-doc，嵌入电子表格使用 lark-sheets。仅参考结构和样式，不复制旧分数、链接或附件。
2. 由 Codex 根据评测目标选择专项、对照和结论，按[对比与发布配置](references/brief.md)在本地制作 `options.json`。不要要求用户在平台填写或下载发布配置。逐对确认基线、目标及固定条件，缺少控制项时明确标注组合差异。有专项时用 `python3 scripts/feishu_report.py compare --source REPORT --options OPTIONS` 核查共同有效题数、未舍入差值和逐题变化。原因判断需要额外轨迹证据。
3. 运行下方草稿命令。`OPTIONS` 为本地配置的路径，`REVIEW_DIR` 为新目录。无自定义配置时，草稿和发布命令均省略 `--options OPTIONS`。核对来源摘要、`preview.html` 的数字、标题、排序、图例、缺失提示、链接及结论。区分任务效果与用户体验，正文以可读单元名称为主，批次编号只用于追溯。
4. 先交付 `preview.html`、主要结论和草稿摘要 `sha256`。配置、来源或正文有变动时，在新目录重新生成并审阅。未获发布授权时到此结束。

```bash
python3 scripts/feishu_report.py draft --source REPORT --options OPTIONS --output REVIEW_DIR
```

## 本地发布

用户审阅并明确授权发布后，使用本机已登录的 `lark-cli` 用户身份新建文档。沿用同一输入、配置和审阅目录，`REVIEWED_SHA256` 使用已审阅草稿的 `sha256`，与来源文件摘要 `source_sha256` 区分。不要修改历史版本、主动通知、开放权限或自动上传原始证据。未确认外发范围的私有日志、内部地址、账号、提示词原文与判分依据不进正文。

```bash
python3 scripts/feishu_report.py publish --source REPORT --options OPTIONS --output REVIEW_DIR --approve-sha256 REVIEWED_SHA256
```

发布时脚本重建草稿并比对摘要，逐表和逐段回读。若出现中断或校验失败，查看 publication.json 和已创建文档，不自动重发。成功后提供新文档链接，说明覆盖范围及缺少的来源。归档文档通常按场景复用，每轮独立章节，优先使用该轮锚点。缺失时在获授权后新建归档，再把真实地址加入配置。附录链接在线明细和原始归档，不附整份评测表。
