# AgentCube 内置产品适配

## wgui 运行模式协商

Windows 执行和桌面评分共用控制器探测。每次新派发先读取该会话的 `wgui vm health`。仅当能力列表包含 `task-run-native-v1` 时，框架向 `task run` 传递 `--profile native`。新版控制器省略参数时也使用 native。旧版 v2 模板继续使用原命令，保留历史回执和模板绑定。

- native 模式回执中的 `usage` 为空。用量、工具调用和耗时由框架根据本轮原始证据计算，证据不足时保持缺失。仍校验轨迹摘要、会话、模型、指令及终态。
- 原批次恢复依据执行记录中的 `wgui_profile` 还原派发命令。已派发且没有该字段的历史记录使用旧命令。提交结果不明时只核对原作业，禁止改用另一模式重新发题。
- 排查时可查看 `metadata/health.json`、`metadata/report.json` 和成功采集后的 `metadata/controller-runtime.json`。后者的 `wgui_profile` 记录本次采用的模式。

### AStudio 题面与原生回执

执行和桌面评分共用框架校验。发送前冻结包含环境说明、插件引用等内容的生效题面。采集时核对工作目录、原生会话、轮次和终态，再比对 `event_msg.user_message`。新控制器给出 `native-turn-v1` 时，框架还会复核其会话和轮次。旧模板仍可能在控制器内部因题面匹配失败而提前终止。

| 结果 | 处理 |
| --- | --- |
| `exact` | 原生消息与生效题面逐字一致 |
| `equivalent` | 只接受换行格式和首尾换行差异、单段纯文本 `<pasted_text>` 包装、独立 `github.com/owner/repo` 补全 HTTPS。采集、评分和报告用冻结内容独立复核 |
| `NATIVE_PROMPT_MISMATCH` | 正文、路径、插件指令等发生变化，或折叠结构不符合约定 |
| `NATIVE_PROMPT_UNVERIFIED` | 缺少可读消息或含无法还原的对象占位符 |

后两类不能用于评分或记为被测对象零分。先查本轮 `metadata/prompt-verification.json` 的摘要、状态和原因，再对照原始轨迹与生效题面。存在多份无法排除的原生会话时应先排查归属。禁止因核验失败自动重复发题。留存的异常回复仅供诊断。

## 客户端适配

执行产品与内置模型候选来自 WindowsAgentArena 控制层。更新默认候选后可用 `tools/e2e-build/publish_controller_capabilities.py --controller-root /path/to/WindowsAgentArena --output /new/path/capabilities.json --template <template>` 发布新的只含非敏感元数据的能力文件，再配置 `WCB_E2E_CAPABILITIES_FILE`；输出文件已存在时拒绝覆盖。

框架按被测客户端选择执行模板。AStudio 默认使用 `agentcube-windows/winarena-pc-20261213-astudio-exec-a`，WorkBuddy、QwenWork 和 DoubaoWork 继续使用 `agentcube-windows/winarena-pc-20261211-d`。ChatGPT 使用独立模板。显式选择旧模板时按客户端和模板名匹配原能力清单，保留对应的控制器提交、镜像摘要与运行参数。评分默认模板独立配置。

AStudio 专用模板沿用原执行模板的通用和 Web 能力。11 个内置候选含 Auto，推理档为 `none`、`high`、`max`。独立执行时，AStudio 和 WorkBuddy 可传入菜单中的其他内置模型标识。平台托管模板以管理员发布的模型列表为准。执行时仍需核对菜单和原生轨迹。第三方模型由平台模型管理提供，AStudio 使用 OpenAI Responses 协议，支持配置 `low`、`medium`、`high`、`xhigh`、`max`。发布候选与实机验收分开记录。该专用模板在云端已验证 Spark-X2.6 High，第三方模型的菜单选择曾失败，需核对实际运行回执。

WorkBuddy 单元使用 `max_mode: true|false`，与 AStudio `reasoning_effort: none|high|max` 分开；框架先检查已部署控制层的请求字段，再下发开关。WorkBuddy 复用模板登录，AStudio 的运行时与登录注入只作用于 AStudio 驱动。

WorkBuddy 原件保留未裁剪项目 JSONL、控制层报告、诊断、终态 Workspace 和进程收口证明。新规范化器核对唯一原生会话/请求、Workspace、Prompt、原生模型、Max 配置、原生终态、调用配对，并基于 provider 原始 usage 对账；不可核验的用量不补零。评分材料复用标准 General Skill，通过独立归档重放验证。多个无法关联的新增原生会话保留原件并拒绝猜测或拼接。

`environment-status` 是公开 v1 只读命令。`--probe` 仅探测 DNS 与已发布健康端点，不创建沙箱、不调用模型；凭据配置通过不等于鉴权有效。AgentCube 当前的公开工作负载 API 没有模板内模型列表或实时配额接口，因此能力来源与实际部署、配置上限与云配额分别标记。

历史发行和既有批次不原地升级。先测试新发行，再将新建批次默认执行器指向新的不可变 checkout；旧批次与旧评分记录沿用原读取器。

## 能力文件的加载方式

`WCB_E2E_CAPABILITIES_FILE` 可指定部署侧能力文件的绝对路径。文件使用 JSON，顶层包含
`schema: "wildclawbench.e2e-capabilities/v1"` 和 `profiles` 数组。

当前 `src/e2e/protocol.py::profiles()` 的行为如下。

| 环境变量 | 执行器读取来源 |
|---|---|
| 未设置或空字符串 | `default_profiles()` 优先发布 `src/e2e/builtin_execution_default.json` 的四个执行客户端，并加载 ChatGPT 和历史模板能力 |
| 指向 JSON 文件 | 使用文件中的整个 `profiles` 数组 |
| 指定的文件不存在或解析失败 | 返回错误 |

外部 `profiles` 是完整集合。文件只包含 ChatGPT 时，本次执行器发布的候选也只有
ChatGPT。profile 内的 `models` 数组同样按文件原样读取。该加载逻辑没有按 Harness、
profile ID 或模型 ID 合并默认项的步骤。修改该环境变量只选择执行器能力元数据的来源，
平台数据库中的模型服务连接、沙箱模板记录和服务器凭据由各自配置维护。

ChatGPT 的执行驱动及桌面评分流程已实现。默认 ChatGPT profile 保存在
`src/e2e/builtin_chatgpt_desktop.json`，独立绑定
`winarena-pc-20261122-193046-chatgpt-pro-37fa332a-v5`、控制器
`37fa332a3a2c360406e7b830c5b0036582346ed7`、客户端 `26.1117.4957.0`。
该快照发布 10 个模型、`low/high` 推理档、`general/web` 执行与评分、
`full access` 权限及 Pro 订阅评分。新建 ChatGPT 计划省略模板时采用该独立模板，
默认权限为 `full access`。显式保存的模板和权限继续使用输入值。

外部能力文件继续使用全量替换语义。部署新的默认能力后，留空
`WCB_E2E_CAPABILITIES_FILE` 即可使用内置默认能力。若配置了旧的外部文件，则仍由
该文件决定可见客户端。发布其他 ChatGPT 模板的能力时，使用
`chatgpt_desktop_profile()` 和发布工具的 `--chatgpt-desktop-template` 参数。
工具携带该参数时输出包含三个客户端的完整文件，省略时输出 AStudio、WorkBuddy。

## 完整配置示例

参考 [e2e-capabilities.example.json](../examples/e2e-capabilities.example.json)。示例包含
AStudio 的 11 个模型、WorkBuddy 的 20 个模型和 ChatGPT 的 10 个模型。

| profile 字段 | 用途 |
|---|---|
| `id` | profile 标识，批次模板绑定和执行预检使用该标识 |
| `harness` | 客户端标识，分别为 `astronstudio`、`workbuddy`、`chatgpt-desktop` |
| `backend` | 沙箱后端，当前示例为 `agentcube` |
| `template` / `template_namespace` | 已注册的沙箱模板及其命名空间 |
| `models` | 模型候选，每项包含 `id`、`display_name`、`kind`，可单独指定 `reasoning_efforts` |
| `reasoning_efforts` | profile 允许的推理档位，模型没有单独配置时沿用该数组 |
| `scenarios` | 允许执行的场景，`general`、`web` |
| `desktop_scoring_scenarios` | ChatGPT 允许评分的场景，缺失时使用 `general` |
| `default_permission` | ChatGPT 评分要求 `full access` |
| `chatgpt_scoring_auth` | ChatGPT 评分鉴权方式，`subscription` 或 `gateway`，缺失时使用 `gateway` |
| `controller_revision` | 模板对应的 WindowsAgentArena 源码修订，ChatGPT 评分会与平台模板绑定核对 |
| `enabled` | 是否发布该 profile，执行器还会检查对应驱动是否已注册 |

示例的 AStudio、WorkBuddy 部分展示共享模板的配置格式。ChatGPT 部分由模板台账
`winarena-pc-20261122-193046-chatgpt-pro-37fa332a-v5` 对应的 WindowsAgentArena
`37fa332a3a2c360406e7b830c5b0036582346ed7` 的客户端驱动生成，并明确发布
`subscription` 评分及 `general`、`web` 场景。该台账记录了 Pro 订阅模板的 Web 评分与截图验收。
复制示例用于其他模板时，按该模板实际控制器修订、模型菜单、评分验收和登录方式更新这些字段。

ChatGPT 执行使用网关地址和 `WCB_CHATGPT_API_KEY`。`chatgpt_scoring_auth=subscription`
选择桌面评分的 Pro 订阅方式，执行认证配置继续由执行驱动读取。

部署后端 `.env` 中指定发布文件。

```dotenv
WCB_E2E_CAPABILITIES_FILE=/etc/wcb/e2e-capabilities.json
```

由 CICD 将该文件以相同绝对路径挂载到后端容器。通过执行器只读 `describe` 命令验证返回的 `profiles` 包含所需客户端。

### 在已有部署切换默认执行模板

平台优先使用数据库中该客户端已启用的执行默认绑定。升级框架或重启服务会保留管理员选择。管理员在「镜像与模板」同步模板台账，预览目标执行模板的客户端、镜像、模型和场景，再登记并勾选 AStudio 执行默认。若此前已保存过该模板的能力快照，需核对并重新发布最新能力。独立 OpenAPI 使用单独的模板快照和数据库，需另行同步。保留旧模板身份及评分绑定，避免影响冻结批次。

修改或新增能力时可以使用现有发布工具，控制器路径应对应目标沙箱镜像的源码修订。

```bash
python3 tools/e2e-build/publish_controller_capabilities.py \
  --controller-root /absolute/path/to/matching-WindowsAgentArena \
  --template winarena-pc-20261118-a \
  --chatgpt-desktop-template winarena-pc-20261122-193046-chatgpt-pro-37fa332a-v5 \
  --chatgpt-desktop-template-namespace agentcube-windows \
  --chatgpt-desktop-scoring-auth subscription \
  --output /absolute/path/to/new-e2e-capabilities.json
```

上例使用共享模板，发布工具会生成三个客户端的完整 `profiles`。省略 `--template` 时，AStudio、WorkBuddy 分别采用各自的内置执行快照。显式传入 AStudio 专用模板时仅发布对应的 AStudio 配置。当前工具不自动写入
`desktop_scoring_scenarios`，需要在所生成的 ChatGPT profile 中依据验收结果设置该字段。
ChatGPT 的 Web 评分要求 `scenarios` 和 `desktop_scoring_scenarios` 都包含 `web`。

客户端版本绑定、增量配置和管理员界面的后续方案见
[客户端能力配置与管理员可视化评估](../design/e2e-client-capability-management.md)。

## ChatGPT 桌面端试点

ChatGPT Desktop profile 绑定独立 AgentCube 模板。通过控制器能力发布工具的
`--chatgpt-desktop-template` 参数从该模板对应的控制器修订发布 Codex Local 的模型、推理档、场景和权限。旧控制器继续发布原来的单模型目录。批次预检使用当前模板的能力目录，原生轨迹必须回读到所选模型和推理档。

执行器的 AgentCube 配置通过 `chatgpt_gateway_url` 指定网关 HTTPS 基地址。评测服务进程
通过环境变量 `WCB_CHATGPT_API_KEY` 接收相应凭据。控制层只在一次性 Windows 运行副本中
准备客户端登录与网关设置。能力目录、模板、镜像和批次的请求只记录非敏感配置。

原生 rollout 用客户端来源、Windows 项目路径、Prompt、会话和轮次标识做绑定。原件随
标准执行备份封存。

AStudio 和 ChatGPT 桌面评分在「镜像与模板」中分别设置评分默认模板。自动评分和新建评分任务根据该模板列出内置模型及推理档，发起后冻结评分模型和模板。ChatGPT 在独立沙箱读取冻结评分 Skill，通用场景复用规则校验，Web 场景使用 Codex Desktop Browser 和 Skill 的截图接收器。ChatGPT 模板默认开放通用评分。验证该模板的 Browser 控制和截图回传后，可在 profile 的 `desktop_scoring_scenarios` 加入 `web`。浏览器或证据链失败时保留原生轨迹和错误，评分状态为评测异常。


发布 ChatGPT Pro 订阅评分能力时，在控制器能力发布工具中指定 `--chatgpt-desktop-template`、`--chatgpt-desktop-template-namespace` 以及 `--chatgpt-desktop-scoring-auth subscription`。生成的 profile 会用模板名、命名空间和 `chatgpt_scoring_auth` 绑定该评分方式。平台冻结该鉴权方式后，执行器在 Windows 实例就绪后读取客户端当前账号的订阅类型，确认 Pro 才发题。订阅评分沿用实例已经授权的登录态，评分任务、镜像和模板描述均通过非敏感字段绑定身份。未指定该字段的 profile 沿用网关方式。该设置只用于桌面评分。
