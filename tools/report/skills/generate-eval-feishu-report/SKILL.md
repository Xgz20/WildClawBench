---
name: generate-eval-feishu-report
description: 从已核验的统一报告、通用或 Web 评测报告生成面向发布的飞书评测文档，按评测目标比较模型、客户端、提示词、组件、版本及稳定性。支持本地预览、核对后新建飞书文档，不执行评测、重判或修改标准报告。
---

# 飞书评测报告

## 分工

平台的领导版 Markdown 提供标准结论和章节，Excel 提供分项及逐题证据，飞书文档面向实际读者组织结论。三者共享同一份标准报告 JSON。以可复算数据为准，保留全精度到最后一步。已有 Markdown 和 Excel 可供核验与选材，缺少对应 JSON 时从该次报告的离线包获取，不能从四舍五入后的表格反推差值。

## 生成

在本 Skill 目录内执行。输入为 report.json、general_e2e_report_data.json、web_e2e_report_data.json、仅含一个这些文件的目录或平台离线 ZIP。带回执的统一报告包会校验 JSON、Markdown 和 Excel 摘要。

1. 先运行 `python3 scripts/feishu_report.py units --source REPORT` 确认来源单元、场景和版本。读取用户指定的参考文档时使用 lark-doc，嵌入电子表格使用 lark-sheets。仅参考风格和结构，不复制旧分数、链接或附件。
2. 根据实际评测目标选择基线、目标、专项和结论。用 [对比与发布配置](references/brief.md) 制作 options.json。无专项需求时直接使用标准结构。多组配置按同一条件成对比较，缺少控制项时明确标注组合差异。可用 `python3 scripts/feishu_report.py compare --source REPORT --options options.json` 查看未舍入差值、同题覆盖与逐题变化。
3. 生成本地审阅稿。输出目录使用新路径。检查 preview.html 的数字、标题、表头、排序、图例、缺失提示、链接和结论。核查专项中的大分差题目，数字只能支持观测差异，原因判断需要额外轨迹证据。修改配置后重新生成并审阅。
4. 提供草稿和摘要。只有用户明确授权发布且已审阅对应内容时，才执行发布命令。平台里使用同一份报告的“飞书报告”入口，生成草稿后由授权人审阅再发布。

```bash
python3 scripts/feishu_report.py draft --source REPORT --options options.json --output review-v1
python3 scripts/feishu_report.py publish --source REPORT --options options.json --output review-v1 --approve-sha256 REVIEWED_SHA256
```

## 发布边界

发布使用已登录的 lark-cli 用户身份，只新建文档。不要修改历史版本、主动通知、开放权限或自动上传原始证据。正文使用可读的模型、客户端和配置名称。编号限来源索引。未确认外发范围的私有日志、内部地址、账号、提示词原文与判分依据不进正文。

发布时脚本重建草稿并比对摘要，逐表和逐段回读。若出现中断或校验失败，查看 publication.json 和已创建文档，不自动重发。成功后提供新文档链接，说明覆盖范围及缺少的来源。归档文档通常按场景复用，每轮独立章节，优先使用该轮锚点。缺失时在获授权后新建归档，再把真实地址加入配置。附录链接在线明细和原始归档，不附整份评测表。
