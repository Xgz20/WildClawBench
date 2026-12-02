---
name: score-web-e2e
description: 在桌面评分智能体中对单个自建或 ArtifactsBench Web 用例独立评分；按 task contract 选择详细指标或原始 0–10 轻量 Profile，驱动浏览器操作取证并用 Node.js 生成标准 JSON，不调用 WildClawBench 评分流程或固定 Playwright checker。
---

# Web E2E 单题评分

`4.5.6` 修复 Linux 容器回收评分服务时，进程在存活探测与 `ps` 读取之间退出的竞态。只有再次确认 PID 不存在才视为已停止，其他身份读取错误仍保留。评分口径与已有批次的冻结 Skill 不变。

`4.5.5` 补充 Codex Desktop 原生确认框的公开 API 时序：触发点击与有界 `getJsDialog()` 观察并行，取得句柄后取消/确认并回读页面，避免等待点击完成后才处理弹窗。评分口径、候选保护和裁判身份不变；既有冻结评分 Skill 与 Prompt 不改写。

每个评分会话必须且只能评分一个 `task_id`。测试人员把以下目录选为评分智能体工作空间：

```text
<harness-package-root>/score/tasks/<task_id>/
```

当前根必须同时存在：

```text
workspace/
private-scoring/task_contract.json
private-scoring/candidate_artifact.json
.web-e2e-scoring-ready
```

`score-web-e2e` 必须由评分智能体的 Skill 管理功能独立安装并启用，不从当前题目目录加载。管理员通常分发 `score-web-e2e-skill-v<version>.zip`；同一版本每台评分客户端只安装一次，升级时替换独立 Skill 即可。

Skill 根目录的 `skill-metadata.json` 是自动编排读取的机器契约，声明当前版本、支持的 `metric_profile` 和输出 schema；人工调用不需要额外操作。

不得访问工作空间父目录或其他用例。新会话只隔离对话上下文；单题工作空间用于隔离文件索引和评分结果。`workspace/` 是被评 Harness 执行结束后冻结的候选产物，只能读取和服务，评分 Agent 严禁在其中编辑、格式化、安装依赖、构建、生成缓存或删除文件。即使发生端口冲突，execution/score 两份候选原件也不得修改；唯一允许的源码调整是对 `private-scoring/runtime-workspace/` 中的运行时副本做受控端口替换。`init_score.mjs`、`finalize_score.mjs` 和编排门禁都会复核候选 SHA-256；发生漂移时必须停止并保留审计事实，不能自行恢复或接受新哈希。评分辅助脚本在受管任务中只允许写固定的 `private-scoring/score_input.json`、`private-scoring/task_score.json`、受管运行时状态/日志/端口审计文件和 Harness 根 `submission.json`，即使传错输出参数也不能写进候选目录。

先读取 `task_contract.json.metric_profile`：缺失时按旧包兼容为 `web-e2e-detailed-v1`。

- `web-e2e-detailed-v1`：Criterion 使用归一化 `score`（0–1），生成功能一级/二级维度和独立美观度结果。
- `artifactsbench-web-v1`：严格按 Rubric 的原始 0–10 整数锚点填写 `raw_score`；脚本确定性生成 `score=raw_score/10`。不填写独立美观度，不生成一级/二级维度。Rubric 中声明截图采证的 Criterion 仍必须引用截图，这只是原始 Criterion 证据，不是额外美观度指标。
- `web-3d-modeling-v1`：Criterion 使用 0、0.5、1，生成题意与核心体验、视觉表现、空间结构、运行与操作四个一级维度和所属二级维度。视觉表现与空间结构的检查点必须引用实际浏览器截图。按题面执行环绕、缩放或交互，采集关键状态前后和实际视角证据，避免仅凭源码或单帧截图断言动态行为。此 Profile 不填写独立美观度。

`web-3d-modeling-v1` 在 `scoring.core_zero_cap.keys` 中列出出题时标记的核心项。逐项按原题的 0、0.5、1 三档及观察方法取证；需要动态观察的项须实际操作和比较状态。评分脚本按权重求和，任一核心项得 0 时总分最高为 59，分项和分类维度保留实际得分。评分员不得增删核心项。环境故障或证据无法核实按已有的评测异常流程处理。

## 评分流程

1. 读取 `private-scoring/task_contract.json`、`private-scoring/candidate_artifact.json` 和 `.web-e2e-scoring-ready`，校验批次、题目、Harness、模型选择模式、实际回读模型和冻结哈希。`mode=current` 允许请求模型为空，但实际回读模型仍必须非空；受管评分的模型身份来自 `candidate_artifact.json.model`，不能由评分 Agent 猜测或留空。`execution_record.json` 默认不存在，存在时再读取并校验执行状态和资源字段。
2. 不预设候选站点的前端框架、包管理器、构建工具或启动命令。先只读检查 `workspace/` 中的 README、`package.json`、`packageManager`、锁文件、scripts、框架配置、`index.html` 和已有构建目录，再按实际产物选择启动方式：

   - Node 工程：优先遵循项目自己的启动说明；根据 `packageManager` 和锁文件选择 npm、pnpm、yarn 或 bun，不混用包管理器。任何依赖安装、build、运行时缓存或可能写文件的启动都必须先用 `managed_runtime.mjs prepare --task-root .` 创建 `private-scoring/runtime-workspace/`，随后只在该副本内操作。启动前读取 scripts 的真实内容，不得默认项目一定存在 `build`、`start`，也不得把 Vite 参数盲目传给其他服务器。
   - 原生 HTML/CSS/JavaScript 或已有静态构建产物：不得为了适配评分流程而创建 `package.json` 或安装前端依赖。使用评分 Skill 内置的零依赖静态服务器，例如：

     ```bash
     node <score-web-e2e-skill-dir>/scripts/managed_runtime.mjs \
       start-static --task-root . --port 4173
     ```

     单页应用需要 history fallback 时增加 `--spa-fallback`。若入口位于 `workspace/dist/`、`workspace/build/` 等目录，增加 `--root dist` 或 `--root build`；该参数始终以候选 `workspace/` 为基准，只接受其中已有的普通相对目录，绝对路径、`..`、符号链接、缺失目录和越界路径都会被拒绝。省略时服务整个 `workspace/`。
   - 其他技术栈：遵循仓库内可验证的启动说明和配置；不要改写候选源码或脚本来迎合固定命令。无法确定安全、可重复的启动方式时记录 `evaluation_error`，不要猜测。

     需要在运行时副本中启动项目命令时使用：

     ```bash
     node <score-web-e2e-skill-dir>/scripts/managed_runtime.mjs \
       start --task-root . --url http://127.0.0.1:4173/ -- <项目实际启动命令及参数>
     ```

   无论采用哪种方式，都只监听 `127.0.0.1`；启动后先访问实际 URL，确认页面和静态资源可加载，再开始评分，并把实际 URL 写入 `score_input.json.site_url`。不得使用真实凭证。每题开始前清理相同 Origin 的浏览器存储。

   若端口冲突，先通过启动参数或环境变量选择新端口，这种方式不修改任何源码。只有项目把端口硬编码在源码/脚本中、无法外部覆盖，并且受管 `start` 已失败、`private-scoring/runtime-logs/site.stderr.log` 明确包含原端口和 `EADDRINUSE`/`address already in use` 等冲突证据时，才可执行：

   ```bash
   node <score-web-e2e-skill-dir>/scripts/managed_runtime.mjs \
     port-override --task-root . --file server.js \
     --from-port 9099 --to-port 9100 \
     --evidence private-scoring/runtime-logs/site.stderr.log
   ```

   `--file` 只能指向运行时副本内的普通 UTF-8 文件；旧端口必须且只能匹配一次，前后值必须是不同的合法数字端口。脚本拒绝候选原件路径、多处匹配、非端口修改、无冲突证据和服务仍存活的情况，并生成 `private-scoring/runtime-port-override.json`，记录冲突 URL/命令、证据快照、修改文件、原/新端口及前后文件 SHA-256。除这一个已证实的场景外，运行时副本中的候选源码也不得修改；安装依赖、build 和缓存生成属于机械运行时操作，不得回写候选。

   评分完成或异常退出前使用 `managed_runtime.mjs stop --task-root .` 精确停止本题记录的 PID/进程组（Windows 为带唯一 service ID 的受管 Node 根进程及其进程树），再使用 `managed_runtime.mjs clean --task-root .` 删除运行时副本；禁止使用 `pkill node`、`taskkill /IM node.exe`、按端口批量杀进程或终止未被本题状态文件记录的服务。Windows 使用 Node wrapper 承载原始站点命令，以创建时间、完整命令、service ID 和 PID 共同校验身份；`.cmd`/`.bat` 启动命令只在该受管 wrapper 内调用系统 shell。

   受管站点与截图接收器的 Windows 进程树实现已在目标 Windows 机器完成站点启动、Browser 访问、截图回传、并发补位和进程树清理的真机生产验证。更换 Codex Desktop 大版本或进程启动实现后必须重新回归这些环节。
3. 开始浏览器评分前读取 [浏览器交互评分与误判防护](references/browser-interaction-scoring.md)。每个 criterion 先恢复其“预设状态”，再实际点击、输入、切换、刷新、改变视口或上传文件；不得携带前序检查点的污染状态，也不得只看源码、静态 DOM 或截图推断交互成功。
4. 首次操作未生效时，不得立即记 0。日期/时间、清空输入、取色器、滑块、HTML5 拖放、原生对话框、下载和瞬时状态必须使用参考文档中的适配方式复核，并回读操作前、提交前和提交后的公开状态。源码只用于识别控件和事件模型，不能替代页面验证。
5. 逐 criterion 记录动作、观察、理由和证据。视觉检查点必须有视口截图；交互检查点必须写明动作前后状态。截图二进制必须通过 Skill 内置 `screenshot_receiver.mjs` 写入 `private-scoring/evidence/`：每张图启动一个一次性回环接收器，上传成功后自动退出。不得在题目目录临时编写接收器，不得通过剪贴板或手工 Base64 分片传输截图。文件扩展名、`Content-Type` 和实际 PNG/JPEG 签名必须一致；完整命令与 Browser 上传方式见交互参考。原生对话框、下载事件、瞬时状态等无法由截图完整表达的事实可保存为 `private-scoring/evidence/` 下的 Markdown 或 JSON 观察记录并引用。
6. 在填写完成后审计所有 0 分理由。如果理由实质是“评分工具无法输入、拖动、捕获或验证”，或评分员主动跳过删除、清空等 Rubric 指定操作，必须先按交互指引复核；仍因工具限制无法判定时使用 `evaluation_status=evaluation_error`，不能伪装成候选功能失败。
7. 仅 `web-e2e-detailed-v1` 读取 [美观度评分标准](references/aesthetic-scoring.md) 和 [结构化定义](references/aesthetic-rubric.json)。复用功能评分截图，常规选择 4–6 张不重复的代表性截图，覆盖桌面主状态、桌面交互状态、适用的空/错误/加载/选中/禁用状态，以及窄屏主状态和窄屏交互状态。简单页面允许只提供最低 2 张桌面图和 1 张不大于 480px 的窄屏图；复杂页面按实际状态增加。对带标签的截图集合做一次统一判定，不得逐图给总分后平均，也不得用重复截图改变分数。ArtifactsBench Profile 跳过本步骤。
8. 使用评分智能体必有的 Node.js 执行确定性辅助脚本，测试人员不手工运行命令。先从当前已安装 Skill 的实际位置解析 `<score-web-e2e-skill-dir>`，不能假设题目内存在 `.agents/skills/`：

   ```bash
   node <score-web-e2e-skill-dir>/scripts/init_score.mjs \
     --task-contract private-scoring/task_contract.json \
     --output private-scoring/score_input.json

   node <score-web-e2e-skill-dir>/scripts/finalize_score.mjs \
     --task-contract private-scoring/task_contract.json \
     --score-input private-scoring/score_input.json \
     --output private-scoring/task_score.json
   ```

`finalize_score.mjs` 会在当前评分题根自动发现并读取可选的 `execution_record.json`；不存在时才记录为 `not_recorded`。旧调用可继续显式传入 `--execution-record execution_record.json`，但该参数只允许指向当前题根的同名普通文件，不能越界或跟随符号链接。旧包也可继续同时传入 `--manifest task_manifest.json`，但新包不生成该文件。

脚本只校验字段和计算分数，不替 Agent 判断。详细 Profile 的 criterion 为归一化 0–1，页面美观度是独立 0–100 指标，`included_in_total=false`。ArtifactsBench Profile 的输入是 `raw_score` 0–10 整数，输出同时保存原始分与归一化分；总分按归一化 Criterion 加权后转为百分制。

详细 Profile 中，评分 Agent 填写 32 个美观度检查点状态和证据，以及 6 个一级维度的理由和证据，不填写一级维度分数。脚本将 `MET/PARTIAL/UNMET/NA` 固化为 `100/50/0/null`；每个一级维度按所属适用护栏项与加分项等权平均，再按 `15/25/20/15/10/15` 加权计算唯一美观度总分。`NA` 排除分子和分母，某个一级维度全部为 `NA` 时拒绝出分。

美观度标准内置于独立评分 Skill。旧评分包中的 `aesthetic_metric.status=pending_definition` 不影响使用新版 Skill，但旧的单一 `aesthetic_score` 输入不再有效，必须按当前结构重新填写。美观度取证自身失败时使用 `aesthetic.status=evaluation_error` 并填写错误；它不改变功能总分。

证据不足、浏览器不可用、站点无法启动或评分异常时，使用 `evaluation_status=evaluation_error` 并保留错误事实，不伪造成功。

## 回传准备

全部单题完成后，可在一个不参与评分的管理会话中选择 Harness 根目录并运行：

```bash
node <score-web-e2e-skill-dir>/scripts/build_submission.mjs \
  --package-root . \
  --output submission.json
```

运行前确认每题 `managed_runtime.mjs status` 不再显示存活服务，已用 `clean` 删除 `private-scoring/runtime-workspace/`，且 `screenshot_receiver.mjs status --task-root .` 已进入可信终态。管理 Agent 不得删除或改写 `execution/tasks/*/workspace/`、`score/tasks/*/workspace/` 中的任何内容。新执行回执声明运行时目录策略时，execution 原件可保留被评 Harness 生成的 `.cache`、`.vite`、`node_modules`，但评分副本必须已在交接时过滤；`.git`、敏感文件、评分副本中新生成的运行时目录或任何候选漂移仍判为不合规。不能通过清理候选来让 submission 通过。

脚本会再次核对 execution、score 两份 workspace、执行回执文件 SHA、运行时目录策略与冻结 SHA，校验全部 `task_score.json`、证据路径、Harness 与实际模型身份、受管服务终态、截图接收器终态与最近一次成功截图、端口替换审计、运行时副本残留、禁止目录和敏感文件；任何不一致或空 `model.id` 都拒绝生成根目录 `submission.json`。随后由 `run-web-e2e export-return` 生成回传 ZIP：过滤 execution 原件中的可忽略运行时目录，同时保留并校验其他候选与评分证据。

详细字段见 [评分 JSON 契约](references/scoring-contract.md)。
