# AIO 发布、模板绑定和验收

## 单产品执行模板

遇到单产品盘时，按 WAA 冻结提交中的 `src/win-arena-container/vm/scripts/product-aio.md` 操作。使用 `scripts/waa-image` 构建、验证候选，核对产品盘、基础盘、硬件配置、Guest、完整控制器提交和双仓镜像。以验证后的 `release.json` 作为登记输入。

1. 在 `waa-agentcube` 的 `master` 阅读 `templates/README.md`。从 `templates/execution/<product>/template.json` 读取规格来源。用 `python createWindowsCR_private_auth_a.py --print-spec --product "$PRODUCT" --release "$RELEASE_JSON" --waa-root "$WAA_ROOT" --name auto --namespace "$NAMESPACE"` 预览。产品 ID 使用台账规范值。按北京时间生成 `windows-YYYYMMDD-<product>`，同名不同制品不得覆盖。
2. 获准后使用预览返回的具体名称和相同输入进行 `--register-only`。在同级目录检查 `<模板名>.yaml` 及 `<模板名>-capabilities.json` 并成对提交。已有 YAML 缺少能力文件时，用 `--generate-capabilities --product "$PRODUCT" --name "$TEMPLATE" --namespace "$NAMESPACE" --waa-root "$WAA_ROOT"` 离线补齐，无需重新登记。中断后按原名称和确认回执恢复。
3. 校验能力文件的 `binding` 与 YAML 一致，`astudio` 对应 `astronstudio`。控制器预设只代表候选。有本次实际模型目录时按台账说明用 `--observed-models` 取交集。未适配或缺证据时保留空 `profiles` 和待适配或待核验状态，禁止复制其他模板的模型、版本或驱动摘要。
4. 以独立本地、云端会话做 v2 任务和原生采集，查询同一 sessionId 为 running 并确认回收。按 `answer_output=none` 从原生证据核对终答。仅凭 `registered` 或存在能力清单不能判为业务验收通过。使用 WAA 的 `aio accept` 和台账的 `--record-acceptance` 登记真实验收结果。平台同步时核对客户端和用途，未获授权不切换默认。

普通单客户端评分登记时显式传 `--purpose scoring --supported-harnesses <product>`，使用评分镜像和独立评分能力清单。保留 `templates/platform/`、原 `templates/score/` 及已有绑定，不迁移现存评分记录。

## AStudio 评测模板命名

平台自制模板统一登记到 `waa-agentcube` 的 `master`。先用 `git worktree list` 定位实际 checkout，核对本地和远程提交，避免覆盖未发布的本地改动。新发布的执行与评分模板使用 WindowsAgentArena 的 `origin/main`。先获取远程分支，再用 `git rev-parse origin/main` 锁定完整 WAA_COMMIT，核对所需修复均已合入。Linux 端和 Windows 端按同一提交构建。历史模板沿用原有来源记录。

| 用途 | 平台专用模板命名规则 | 示例 | 台账目录 |
| --- | --- | --- | --- |
| 用例执行 | `winarena-pc-YYYYMMDD-<客户端>-exec-<递增字母>` | `winarena-pc-20261213-astudio-exec-a` | `templates/platform/execution/` |
| 沙箱评分 | `winarena-pc-YYYYMMDD-<客户端>-score-<递增字母>` | `winarena-pc-20261213-astudio-score-a` | `templates/platform/score/` |

日期使用北京时间。客户端短名采用 `astudio`、`workbuddy`、`qwenwork`、`doubaowork` 等标识。按日期、客户端和用途从 `a` 起递增。在目标 Namespace、所有台账目录及在途预约中核对名称唯一。复用共享模板或更新旧记录时沿用原名称和目录，旧执行目录为 `templates/`，旧评分目录为 `templates/score/`。不要为同一模板复制第二条记录。

注册前核对 AgentCube 派生出的完整实例名符合 63 字符限制。当前控制器追加一个连字符和 8 个随机字符，模板名最多 54 字符。通过 `--name` 指定模板名。

### 注册平台模板的来源参数

使用 `createWindowsCR_private_auth_a.py` 的 `--print-spec` 先检查来源及 CR。把这些参数带到正式注册命令。平台执行示例参数为 `--owner astudio-eval-platform --purpose execution --waa-branch main --waa-commit "$WAA_COMMIT" --supported-harnesses astudio --supported-frameworks astroncode-eval --controller-profiles native`。评分使用 `--purpose scoring`。各列表按实测填写，多个值用空格分开。通过完整 CR 发布时，使用相同字段调用 `template_record.prepare_record` 预检，成功后再调用 `write_record`，并核对实际提交的完整 CR。

核对当前实际代码是否包含上述台账写入逻辑，不能只根据远端分支名推断。普通模板脚本不支持新目录时，先取得对应版本再注册。受支持的框架和控制器输出模式分开记录。用冷启动实例的 `wgui vm health` 检查 `task-run-native-v1`，并实际验证 `--profile native` 任务产出、原生轨迹及框架用量回放。新控制器仅支持 `native`。核对未指定模式的调用同样导出原始证据、`usage=null`，不会生成 ATIF 或占位轨迹。旧模板历史记录保留实际支持的模式。

## 执行模板调度与探针继承

平台自制执行模板默认以 `waa-agentcube` 的 `master` 上 `templates/winarena-pc-20261212-c.yaml` 为注册配置基线。母盘的选择独立于注册配置。用户明确指定其他基线或变更项时按指定范围调整，记录差异。历史共享模板与评分模板不因本规则变更。

1. 只读加载基线并深拷贝完整 `cr`。保留 `agentcube-windows` 命名空间。默认只改 `metadata.name`、`spec.template.labels.app`、`spec.template.labels["runtime.agentcube.io/template-name"]` 和 `spec.template.image`。两处名称标签均使用新模板名，镜像使用消费侧的完整 `tag@sha256:digest`。不得直接提交旧 CR。
2. 原样继承 `cr.spec.template.affinity.nodeAffinity.requiredDuringSchedulingIgnoredDuringExecution`。同一个 `nodeSelectorTerms` 条目的 `matchExpressions` 同时约束 `kubernetes.io/os In ["linux"]`、`kubernetes.io/arch In ["amd64"]`、`onlytest In ["true"]`。保留 `tolerations` 中的 `key=onlytest, operator=Equal, value="true", effect=NoSchedule`。不要将三项拆到不同的候选条件，也不能用 Pod 标签代替节点选择。
3. 保留完整 `startupProbe`，包括命令 `/opt/wgui-venv/bin/python -m controller.cli.main vm health --timeout 5`。核对下面四项及台账顶层 `environment.client_startup_budget_seconds=1800`。命令参数 5 与探针超时 30 各自保留。

| startupProbe 字段 | 基线值 | 含义 |
| --- | ---: | --- |
| initialDelaySeconds | 30 | 首次探测延迟秒数 |
| periodSeconds | 30 | 探测间隔秒数 |
| timeoutSeconds | 30 | 单次探测超时秒数 |
| failureThreshold | 60 | 连续失败次数 |

4. 保留完整 `readinessProbe`、资源规格、网络策略、`sessionTimeout`、`maxSessionDuration`、`terminationGracePeriodSeconds` 和 `SHUTDOWN_GRACE_SEC`。将待提交 CR 与基线逐字段比对，核对值和类型。列出所有差异，若存在未经指定的额外变化，先修正再注册。不要将旧镜像摘要、旧母盘摘要或旧 WAA 提交写到新模板中。
5. `--print-spec` 只用于预览。若脚本默认配置缺少 onlytest 或启动探针参数不符，不能直接用默认 `--register-only` 重建 CR。按上文的来源参数调用 `template_record.prepare_record` 预检，在授权范围内用 `apply_template_cr(cfg, cr)` 提交已核对的对象。收到成功回执后用 `write_record` 记录同一份 `cr["spec"]` 和来源参数，核对台账中的 `cr` 与实际提交值一致。
6. 通过新模板创建全新实例，按会话 ID 关联实际 Pod，回读节点选择条件、容忍项、启动及就绪探针和实际节点的 `onlytest=true` 标签。将提交配置、注册回执及实际生效证据分别记录。无法读取 Pod 或节点时标明具体未核验项，不用注册成功或 `running` 代替调度验收。

## 发布镜像与 AgentCube 模板

公司 CICD 的 AIO 发布仓库为 `artifacts.iflytek.com/docker-private/aiaas/astroneval-bench/winarena-aio`。通过 [CICD 私有镜像仓库](http://console.devops.iflytek.com/ipackage/packageRepo/packageRepo?repo=docker-private%2Faiaas%2Fastroneval-bench%2Fwinarena-aio) 核对镜像标签与 digest，并按目标 AgentCube 环境确认消费侧镜像引用。

1. 依照目标 WAA 的 `docs/Aio-Image-Guide.md` 构建。先验证本地镜像的启动、wgui 代码、母盘与元数据，再向用户指定或项目已配置的仓库发布新标签。若同一镜像已发布，校验已知 digest 并复用制品。
2. 在 `waa-agentcube` 查 `README.md`、`templates/README.md`、`createWindowsCR_private_auth_a.py` 和基线模板记录。确认 AgentCube 节点能拉取的镜像引用，固定 `tag@sha256:digest`。公司内库与消费仓库通过同步分发时，核验消费侧 digest 或实际模板拉起和内容证据。使用当前脚本支持的 `--print-spec` 预览并核对名称、命名空间、资源和镜像。AIO 省略宿主盘挂载参数；挂载式镜像依托实际宿主存储。
3. 按授权向目标命名空间用新名称注册，记录 API 回执、模板 YAML、WAA 完整提交和镜像 digest。平台执行模板先按[执行模板调度与探针继承](#执行模板调度与探针继承)检查最终 CR。仅当脚本输出与已核对的配置一致时才直接用 `--register-only`，已有模板可用 `--skip-register` 验收。若同名模板已存在，核对其绑定和回执。已知绑定一致时直接复用，版本变化走新模板并保留历史绑定。
4. 在目标 AgentCube 环境，用准确的模板名和命名空间创建新会话。按返回的 `sessionId` 查询同一会话，核对模板身份并确认沙箱状态为 `running`。随后核对运行中的镜像或 WGUI 文件摘要、Windows 客户端版本和端到端通道，并回收该会话、确认释放。保存会话 ID、`running` 状态的查询回执和释放结果。

   以上验收完成后才记录模板可用。创建失败、超时或无法确认 `running` 时，记录最近状态、错误和回收结果。母盘重启、本地 AIO 冒烟、模板注册成功和 AgentCube 会话可用分别记录。

对包含 AStudio 的新模板，按[封盘与换号验收](golden-image.md#astudio-封盘与换号验收)补做独立冷启动换号验证。将预置登录态、换号和真实任务验收分开记录。

## 补齐模板台账

在[对应台账目录](#astudio-评测模板命名)的 `<模板名>.yaml` 中参照已有正式模板整理两个顶层字段。

- `message` 说明使用了哪份基线母盘、此次制作或更新的主要内容，以及模板用于用例执行还是沙箱评分。
- `environment` 下的 `software` 和 `harness` 分别列出镜像内的软件和评测客户端。每项填写 `name`，版本和安装路径经核实后填写 `version` 和 `install_dir`。复用母盘时沿用已核实且适用于该镜像的清单，并更新实际发生变更的条目。已知母盘文件摘要时记录 `environment.golden_sha256`，供平台识别同一母盘。

新建或更新模板的 YAML 生成后，复核这两个字段和 `owner`、`purpose`、`waa_branch`、`waa_commit`、`supported_harnesses`、`supported_frameworks`、`controller_profiles`。台账中的 `cr` 原样记录 API 实际提交的注册参数，其中 `cr.spec.template.environment` 记录沙箱运行时环境变量。

## 随模板交付能力清单

为 AStudio 评测平台新增或更新执行、评分模板时，在同一次交付中生成 `<模板名称>.yaml` 和 `<模板名称>-capabilities.json`。两者放在 `waa-agentcube` 的同一目录，平台同步台账时按此命名自动查找。

评分模板的 YAML `environment.harness` 和 JSON `profiles` 各只列一项，均须对应[实际验收的唯一评分客户端](golden-image.md#评分母盘的客户端与工具)。独立评分工具记入 `environment.software`。如果基线包含其他客户端，先精简工作副本并复验，不能仅删减清单条目。新制平台执行模板只列目标客户端。对于历史共享执行模板，每个已验收客户端分别登记能力。台账中的 `astudio` 对应能力清单的 `astronstudio`。

| 用途 | 能力文件示例 |
| --- | --- |
| 用例执行 | `templates/platform/execution/winarena-pc-20261213-astudio-exec-a-capabilities.json` |
| 沙箱评分 | `templates/platform/score/winarena-pc-20261213-astudio-score-a-capabilities.json` |

- 使用 `wildclawbench.e2e-capabilities/v1`，同一文件的 `profiles` 为每个已核验的 Harness 各记录一条。每条填写与 YAML 一致的 `template`、`template_namespace`、完整 WAA `controller_revision` 和 `image_digest`。镜像摘要取自 `cr.spec.template.image` 固定的 `@sha256:`，母盘摘要另存于 `environment.golden_sha256`。
- 记录实际支持的模型、推理档及场景。有桌面评分能力时核对评分场景与适用的登录方式。凭证、登录快照和 API Key 通过运行配置提供。
- 同一母盘的已发布配置可作为参考。镜像或 WAA 版本有变动时，更新目标身份，并根据变更核对受影响的模型与推理配置、权限和 `desktop_runtime`。需要绑定驱动文件摘要时，从目标镜像或已核对的对应源码计算。能力缺少证据时说明具体缺口，仅登记已核验的条目。
- 交付前按目标平台格式校验每个 Harness，并逐项核对模板身份。发布台账的范围已获授权时，将 YAML 和 JSON 一起提交。最终交付附上能力文件及核验结果，便于管理员通过台账同步预览或手动导入。

## 连接实际评测环境

按用户指定的本地、测试或生产入口核对能力接口、执行器修订和当前模板状态。若已有 ChatGPT 或其他目标 Harness 的驱动能力，发布对应能力条目和独立模板绑定，加载运行时网关配置及认证。缺少驱动或平台接口时，按相应仓库的正式发布入口处理，并核对活动作业和冻结发行路径。平台新批次可用的 Harness 能力、AgentCube 会话模板和仓库镜像分别验证。

通过实际评测入口提交一个有清楚输出的冻结用例，预检时锁定 Harness、namespace、模板、digest、模型、档位和执行器修订。记录批次、attempt、会话和远端 job，沿原批次观察。至少验收以下结果：

- 真实客户端接收正确的任务并生成预期文件，原生会话和终态与本次任务相符。
- 运行后进程完成收口，工作区及轨迹封存，原始备份通过摘要校验。
- AgentCube 确认释放同一会话。若范围含平台导出或对象存储归档，下载平台产生的 ZIP，并核对归档对象、下载件和包内原始备份的摘要。
- 发生故障时区分发题、执行、采集、回收、导出和归档。原任务已经完成时沿原执行恢复。导出读取器需修复时，用冻结原件回放，保留原执行器身份及失败记录，并通过受支持的恢复入口重做导出。

只在需要平台验收时提交用例。最终给出已完成哪一层、对应回执和用户需要操作的实际环节。一个通过的样本可验证链路；并发和全数据集覆盖按相应请求另外验收。
