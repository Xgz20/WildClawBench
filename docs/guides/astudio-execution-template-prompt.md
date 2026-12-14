# 制作评测平台首套 AStudio 专用执行模板

请使用 `integrate-windows-harness`，为 AStudio 评测平台制作一套 Windows AgentCube 执行模板。被测客户端只保留已登录的 AStudio，新建沙箱无需人工登录即可发题。保留现有共享模板、评分模板、Coding 母盘、历史镜像和平台默认绑定。

## 1. 构建基线

- 先读 `~/Tool/AStudioEval/context/source-map.md` 和框架的 `docs/guides/agentcube-source-navigation.md`。按 Skill 在制作服务器的 `/data2/xgzhu6/astudio_eval_sandbox/execute` 下创建独立工作副本，核对 KVM、空间、母盘摘要和软件依赖。
- 控制器使用 WindowsAgentArena 的 `origin/main` 冻结提交，包含 `891c096` 的 native 模式和两阶段归档，以及 `9573827` 的原生轮次归属逻辑。核对本地、远端和构建机版本，确认 Linux Controller 与 Windows Guest 来自同一完整提交。
- 在 `waa-agentcube` 的 `master` 读取 `templates/winarena-pc-20261212-c.yaml`，以其中的完整 `cr` 为注册基线。优先复用其执行母盘，若选用其他母盘须记录理由。评分模板只供参考，不带入评分账号或私有评分材料。

## 2. 单客户端、数据清理与登录

- 以下清理要求仅适用于本次 AStudio 专用执行模板。只在独立工作副本中操作，保留原始母盘和历史共享模板。
- 卸载前按机器和各 Windows 用户盘点已安装的被测客户端、专属数据路径和工具依赖。除 AStudio 外，卸载 WorkBuddy、QwenWork（千问办公）、DoubaoWork（豆包工作）、ChatGPT、ZCode、Loomy、讯飞晓法等所有其他被测客户端，移除其专属服务、计划任务、更新器、启动项、版本备份和冗余安装包。
- 卸载后逐个清理非目标客户端残留的安装目录和数据目录。检查各用户的 `AppData\Local`、`AppData\LocalLow`、`AppData\Roaming`、用户主目录下的隐藏目录、`ProgramData` 和自定义存储位置，清除其专属配置、登录状态、历史会话、工作区缓存、日志和临时文件。仅删除已核实归属的内容，不整目录清空共享路径，不沿目录联接或符号链接删除目标。
- 保留 AStudio 及其执行账号登录状态、ACode、libexec、wgui、共享运行库，以及通用文件、Web、PPT 任务所需的办公软件、浏览器、字体和工具。若工具依赖待卸载客户端，先独立安装并验证再移除原客户端。归属不明的路径单独列出，核实后再处理。
- 固化前重启工作副本，并在新模板的全新实例上再次核对安装清单、进程、服务、启动项及上述目录，确认其他客户端未恢复、专属数据目录未重建。交付脱敏的清理前后清单、残留检查结果及占用变化。仍有非目标客户端或其专属数据残留时，先修复再通过验收。
- 固化前和全新沙箱冷启动后，均须在不注入替换账号的情况下确认 AStudio 已登录、可选模并能实际调用模型。若进入登录页，记录阻塞，不标记为可用。不得把凭据或登录快照写入 Git、日志、回执或能力清单。

## 3. 调度与启动探针

- 使用 `agentcube-windows` 命名空间。按北京时间和空闲序号选择新名称 `winarena-pc-YYYYMMDD-astudio-exec-a`，核对无重名。复制基线 CR，只替换 `metadata.name`、`spec.template.labels` 的 `app` 和 `runtime.agentcube.io/template-name`，以及 `spec.template.image`。镜像使用消费侧完整的 `tag@sha256:digest`。
- 完整继承节点强制亲和性。在同一组 `matchExpressions` 内同时要求 `kubernetes.io/os In ["linux"]`、`kubernetes.io/arch In ["amd64"]`、`onlytest In ["true"]`。保留容忍项 `key=onlytest, operator=Equal, value="true", effect=NoSchedule`。只给 Pod 添加标签不满足要求。
- 完整继承 startupProbe，健康命令保留 `/opt/wgui-venv/bin/python -m controller.cli.main vm health --timeout 5`。initialDelaySeconds=30、periodSeconds=30、timeoutSeconds=30、failureThreshold=60，前三项单位为秒，最后一项为连续失败次数。台账保留 `environment.client_startup_budget_seconds=1800`。
- 保留 readinessProbe、资源规格、网络策略、会话超时及关机宽限时间。先用 `--print-spec` 预览，再对最终 CR 做结构化差异检查。脚本默认值与基线不符时，调用 `template_record.prepare_record` 预检，用 `apply_template_cr` 提交已核对的完整 CR，成功后用 `write_record` 记录同一份 spec。不得覆盖原模板或用默认参数重新生成待提交的配置。

## 4. 实机验收与交付

- 按专用会话授权范围发布独立镜像和新模板。创建全新临时实例，按同一 sessionId 确认 running，核对实际镜像、Pod 调度条件、节点的 onlytest 标签和生效的探针。无法读取的项目标为未核验，不得据此宣称调度验收通过。创建结果不明时先核对原请求，结束后回查实例已释放。
- 验证创建项目、完全访问、模型和推理强度。确认 `wgui vm health` 包含 `task-run-native-v1`，用 `--profile native` 完成单题写文件，核对单次提交、原生终态、退出前截图、终稿、产物与轨迹。确认回执 usage 为空、未生成 ATIF，框架可回放 Token、工具调用和耗时。
- 另行验证账号快照替换、ACode 与同级 libexec 预处理、三方模型和推理档位。若声明 harbor 模式，显式传入 `--profile harbor` 验证用量与 ATIF，并单独核对无参数时的默认行为。仅记录实测能力，不发起正式批量评测。
- 台账填写 `owner=astudio-eval-platform`、`purpose=execution`、`waa_branch=main`、`supported_harnesses=[astudio]`、`supported_frameworks=[astroncode-eval]`，按实测填写 controller_profiles。补齐 message、environment、完整 waa_commit 和实际提交的 CR。
- 将 `<模板名>.yaml` 和 `<模板名>-capabilities.json` 一起放入 `templates/platform/execution/`。能力清单使用 `wildclawbench.e2e-capabilities/v1`，仅含 `astronstudio`，核对模板名、Namespace、WAA 提交和镜像摘要。
- 交付模板身份、版本和体积对比、CR 差异、实机与回收证据、台账文件、提交号及未核验项。仓库推送和外部通知遵循专用会话授权。可同步并预览台账，未经明确要求不确认平台登记、不启用或更换默认模板。
