# AStudio 原生浏览器取证适配

本指引随受管评分工作区分发。评分口径、候选目录保护和标准结果仍遵循冻结的 `score-web-e2e`。在 AStudio 中，按本指引完成浏览器操作、截图传输和原生读图。Codex Desktop 继续使用 Skill 自带的内置 Browser 流程。

1. 读取实际公开的 AStudio 原生浏览器工具能力。使用原生浏览器访问当前评分工作区的回环 URL。控件操作以浏览器可见状态为依据。按检查点执行实际动作，并记录操作前后状态、理由和证据引用。
2. 发布客户端用 `astron_browser_tab` 的 `open` 和 `resize` 打开候选页并设置尺寸。以同一标签页回执的 `observed` 为准，按 `deviceScaleFactor` 将视口换算成实际像素。每次切换尺寸后重新观察页面并确认检查点状态。窄屏检查要在实际宽度满足冻结评分要求的视口内执行。
3. 截图前用 `astron_browser_tab` 的 `list` 确认候选页的会话标签页 ID 与回环 URL。用 `astron_browser_inspect` 的 `screenshot` 保存视口 PNG，传入该 `tabId`、`fullPage: false` 和形如 `private-scoring/browser-captures/native-home.png` 的唯一 `path`。客户端回执含绝对路径、MIME 与字节数。按下方命令读取并回传该文件。

   ```bash
   node desktop-scoring-tooling/desktop_web_screenshot.mjs native-home.png --viewport 1440x900
   ```

   将示例中的尺寸换成当次截图前回读的实际像素。脚本在回传前比对 PNG 文件头，失败时返回期望及实际尺寸。遇到尺寸不符，重新核对同一标签页的视口、回到该检查点状态，并用**新文件名**截图重试。保留原始失败截图，勿缩放、裁剪或将宽屏图填作窄屏。

   提供 `astron_browser_save_screenshot` 的测试客户端可使用该工具，并把回执中的 `filename` 和 `sha256` 一并传给脚本，仍需设置 `--viewport`。回传后，使用脚本返回的绝对 `path` 在 AStudio 中调用独立读图工具。优先调用 `acode_apps` 的 `understand_image`，将该路径放入仅含这一项的 `images`，并在 `prompt` 中说明需观察的内容。读取 `finish_reason=stop` 返回的 `content`。只提供旧版 `image_understanding` 时，将同一路径传给 `image`，用 `question` 提问并读取返回的 `text`。

   每张图取得自己的读图回执后再处理下一张。评分的 `criteria[].evidence` 或 `aesthetic.screenshots` 只能引用完成这条证据链的视口 PNG。纯交互观察按契约可引用记录动作和页面变化的文本或 JSON。使用 `evidence` 字段写截图引用，使用回传脚本的 `viewport` 记录已核对的实际像素尺寸。保留原生截图和接收回执。
4. 仅常规 Web 新版美观度评审在逐图核验后追加一次整组评审。先写好 `aesthetic.screenshots`，运行 `node desktop-scoring-tooling/score-web-e2e/scripts/aesthetic_review.mjs`。将完整输出原样作为 `understand_image` 的 `prompt`，将同序全部接收器回执中的截图绝对路径放入一个 `images` 数组。保留整组调用返回 JSON 的五个字段及原截图清单。预检会核对完整评审文本、截图及顺序、成功回执和返回内容。`DESKTOP_SCORING_AESTHETIC_JOINT_REVIEW_MISSING` 时检查调用，必要时重新整组评审。只有单图工具或整组调用失败时按美观度工具错误记录，禁止自行拼凑档位。若脚本输出取证不足的 `not_scored` JSON，优先补齐视口，仍缺少则按该原因留空。
5. 按冻结任务的指标 Profile 写好 `private-scoring/score_input.json` 后，保持站点和浏览器标签页打开，在当前评分工作区根目录执行 PowerShell 命令。

   ```powershell
   $python = (Get-Content -Raw desktop-scoring-tooling/installation.json | ConvertFrom-Json).python
   & $python -E -B -X utf8 desktop-scoring-tooling/astudio-web/desktop_web_preflight.py
   ```

   预检读取本次评分的原生轨迹，逐张核对引用的截图。`repair_required` 会给出文件路径和错误码。缺独立读图回执时，对该张已回传图片单独读图。截图、回执或尺寸不符时，在原检查点重新取证并更新相关引用。完成后重新运行预检，见到 `passed` 再运行 `finalize_score`。确实无法补证时，在评分输入中用 `evaluation_error` 保存相关文件及错误码。保留 `score_input.json` 和 `task_score.json`，停止受管服务并清理运行时副本。执行器在收口后仍会校验原生轨迹和证据。
