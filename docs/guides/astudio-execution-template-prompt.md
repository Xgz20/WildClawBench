# 制作评测平台首套 AStudio 专用执行模板

请使用 `integrate-windows-harness`，为 AStudio 评测平台制作第一套仅安装 AStudio 客户端的 Windows AgentCube **执行模板**。本次只处理执行模板，保留现有共享模板、评分模板、Coding 母盘、所有历史镜像和平台默认绑定。

## 核对基线

- 先读 `~/Tool/AStudioEval/context/source-map.md` 和 `docs/guides/agentcube-source-navigation.md`。按 Skill 检查母盘制作服务器和执行目录 `/data2/xgzhu6/astudio_eval_sandbox/execute`，使用独立的工作副本。核对存储、KVM、现有母盘摘要、依赖及登录状态。
- 控制器使用 WindowsAgentArena 的 `feature/astudio-eval-platform`，应包含 `891c096` 的 native 模式和两阶段归档。核对本地、构建机与远端分支的实际提交。台账使用 `waa-agentcube` 的 `master`，先通过 `git worktree list` 找到检出该分支的目录，确认写入脚本支持 `--owner`、`--purpose` 和平台专用目录。如有仅在本地的提交，可用经校验的 Git 归档将已提交源码送到独立构建目录，不覆盖其他工作区。
- 从已验证的执行模板和可用母盘中选择基线，可参考 `winarena-pc-20261212-c`。评分模板 `winarena-pc-20261212-score-d` 可参考单客户端精简方式。以实际清单、版本、摘要和登录情况决定是否可复用。先记录选型依据，不能把评分用账号或私有评分材料带进执行镜像。

## 制作与验收

1. 在副本中只保留 AStudio 作为被测客户端。核实并移除不需要的其他客户端及其残留服务、更新器、启动项、冗余安装包。保留 AStudio、ACode、wgui、系统共享组件和通用文件、Web、PPT 任务所需的办公软件、浏览器、字体及工具。按实测列出版本、工具路径和精简前后体积。
2. 复核登录、创建项目、完全访问、模型切换及推理强度。验证账号快照替换、ACode 和同级 libexec 目录的预处理。使用可用的测试连接核对三方模型和推理档位，按验证结果填写能力清单。不得把凭据、登录快照或测试账号写入 Git、回执或能力文件。
3. 校验 Linux Controller 和 Windows Guest 均来自同一 WAA 提交。检查 `wgui vm health` 包含 `task-run-native-v1`。用短任务实测 `--profile native`，验证单次提交、原生终态、退出前窗口截图、终稿和文件、原生轨迹及框架回放的 Token、工具调用、耗时。核对回执 `usage` 为空且不生成 ATIF。若要声明 `harbor` 输出模式，再单独验证默认命令的用量和 ATIF，不能据此宣称完整 Coding 场景已验收。
4. 名称按北京时间和空闲序号选择 `winarena-pc-YYYYMMDD-astudio-exec-a` 形式，检查 Namespace 内和全部台账目录无重名。固定 WAA 完整提交、母盘 SHA-256 和消费侧镜像 digest。先用 `--print-spec` 校验，核对调度、资源、网络策略和启动探针与目标执行场景一致。
5. 按专用会话授权范围发布独立镜像和新 AgentCube 模板。用新模板创建临时实例，确认运行状态、健康检查与代表性单题通过，结束后回查会话已回收。创建结果不明先查原请求。不要默认派发正式批量评测。
6. 台账来源填写 `owner=astudio-eval-platform`、`purpose=execution`、`waa_branch=feature/astudio-eval-platform`、`supported_harnesses=[astudio]`、`supported_frameworks=[astroncode-eval]`，`controller_profiles` 按实测填写。补齐 `message`、`environment`、`waa_commit` 和实际提交的完整 CR。将 `<模板名称>.yaml` 与 `<模板名称>-capabilities.json` 一起放入 `templates/platform/execution/`。能力清单使用 `wildclawbench.e2e-capabilities/v1`，仅含 `astronstudio`。核对模板名、Namespace、完整 WAA 提交、镜像摘要和真实能力。
7. 交付模板名、模板与镜像身份、软件清单、实机证据、体积变化、回收回执、台账文件和本地提交。仓库推送与外部通知遵循专用会话的授权。若台账已发布且平台已部署兼容版本，可同步并预览登记。未经明确要求，不确认平台登记、不启用或更换默认模板。
