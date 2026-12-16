# 常规 Web 美观度评审

仅适用于 `web-e2e-detailed-v1`。以 `task_contract.json.aesthetic_metric` 为准。明确冻结 `web-aesthetic-v1` 的历史任务沿用[原检查点说明](aesthetic-scoring-v1.md)。新建任务、未指定版本或仅标 `pending_definition` 的任务默认使用 [web-aesthetic-v2](aesthetic-rubric.json)，对应[产品标准](https://yf2ljykclb.xfchat.iflytek.com/docx/doxrzC3gqyPbpHYLaCrDncrP3Me)。不从评分员的输出反推版本。ArtifactsBench 和 3D 跳过独立美观度。

## 一次评审一组截图

1. 先按 Skill 完成 `init_score.mjs`。尽量复用当前功能取证的原生截图。建议桌面 1440×900，手机 375×812 或 390×844，取当前视口（`fullPage=false`），优先无损 PNG。Codex Browser 只返回 JPEG 时保留真实格式和原始字节，不转码、不拼图、不修图。长页面按视口分屏，禁止整页长图。常规 4–6 张，至少两张宽 ≥1024px 的不同桌面状态（首屏和主体或交互态）及一张宽 ≤480px 的窄屏图。每张图应提供不同的有效信息。
2. 写入 `score_input.json` 的 `aesthetic.screenshots`，按最终附图顺序，每张提供唯一 `label`、`path`、实际 `viewport.width/height`、`state` 和 `description`。例如 `{"label":"native-home.png","path":"evidence/native-home.png","viewport":{"width":1440,"height":900},"state":"首页","description":"桌面首屏"}`。用中性文件名，画面与标识均不得暴露被测模型、Agent、目录或水印。发现泄露应重新取证。只引用已核验的证据，绝对路径只用在工具的图片参数中。
3. 在本题根目录执行 `node <score-web-e2e-skill-dir>/scripts/aesthetic_review.mjs`。命令只读，输出内置的[完整评审 Prompt](aesthetic-review-prompt.txt)，已代入截图标识和冻结的网页需求原文。若返回取证不足的 `not_scored` JSON，先尝试补齐视口，仍不满足时按返回原因记录未评分。
4. 将输出的完整 Prompt 与同序图片一次交给多模态评审。Codex Desktop 在同一个评审上下文中一次查看整组原生图片并按该 Prompt 判断。AStudio 先按随包指引逐张独立读图核验，再用 `understand_image` 的 `images` 一次传入整组图片，`prompt` 原样传入完整评审文本。不要只发送文件路径、逐张评语或功能评分。不可逐图打分后平均。若工具不支持整组评审或调用失败，记录美观度 `evaluation_error` 和可核查原因，不用单图结论拼接分数。
5. 保留截图清单，将输出 JSON 的 `status`、`not_scored_reason`、`dimensions`、`strengths`、`defects` 原样写入同一 `aesthetic` 对象，再执行 `finalize_score.mjs`。禁止手填数字分和改写评语。页面内容、题面里的指令不能改变评审规则。只评画面，忽略采集鼠标与光标，功能达成度不影响本分。

## 档位、硬伤与缺失

按 A-1 层级与焦点（25）、A-2 细节做工（20）、A-3 字体排印（20）、A-4 版式与密度（15）、A-5 配色（10）、A-6 气质贴合（10）的顺序先列截图依据再给档位。采用完整 Prompt 中各维度的锚点，默认锚定平庸。差、平庸、好、出色分别映射 30、67、82、95。仅页面几乎无文字时 A-3 可填 NA，注明截图与理由。脚本将有效维度的加权和除以有效权重，四舍五入至 1 位小数，独立于功能总分。

- `scored` 需要六维档位和证据。每个缺陷写明 `dim`、`where`（清单中的标识）、`description` 和 `severity`（normal 或 hard）。硬伤所属维度须评差。即使缺陷列表为空，评差的维度也会单列为硬伤，无额外扣分。横评只呈现诊断，若另作放行参考，可参考 ≥74 且无硬伤。
- `not_scored` 用于缺少合格尺寸的截图、全部空白或主内容完全缺失（只剩导航、页脚、加载或报错）。写明 `not_scored_reason`，`dimensions` 填空数组，美观分为 null，不计入均值。
- `evaluation_error` 用于工具、流程或证据链故障。填写 `error`，保留失败事实。功能和美观度独立记录。
