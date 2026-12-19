# 端到端执行器机器协议 v1

平台、Python 脚本与执行 Skill 共用 eval/run_e2e.py。平台在子命令前传入 --api-version 1。响应包含 schema、api_version、type 和 data，type 为 result、event 或 error。

执行器与平台的同机磁盘并发控制采用[共享文件锁](shared-io.md)。限流及统计均由部署环境配置，保持 v1 消息、批次清单和评分契约不变。

支持 `runtime-preflight` 能力的发行可使用 `preflight --plan PLAN --check-runtime`，额外验证执行进程的 AgentCube Token、User-ID、TTL 和端点域名解析。失败返回 `valid=false` 及具体 issues，不创建沙箱。默认 preflight 仍可离线检查选题和参数；带 `--agentcube-config` 的原调用规则保持兼容。该检查不验证远端账号权限或 VM 可用性，实际执行仍需可访问的公司网络。

`--agentcube-config` 指向非密钥 JSON 配置；平台通过 `WCB_E2E_AGENTCUBE_CONFIG` 引用同一文件。`namespace` 未填写时为 `agentcube-windows`，同时用于会话创建请求和 PicoD/Windows 路由。以下为相关字段示例，其余身份、地址和运行时字段按部署配置保留：

```json
{
  "namespace": "agentcube-windows",
  "template": "winarena-pc-20261118-a",
  "create_timeout_seconds": 1800
}
```

`create_timeout_seconds` 为创建会话的 HTTP 读取等待上限，必须为正整数，默认沿用 900 秒。它独立于单题执行预算；增加创建等待时间会相应增加预检要求的 expire TTL 余量。模板选项仍来自能力目录，修改模板时同步核对该目录。新配置用于新批次，保留旧配置文件供既有冻结批次恢复。创建超时且未得到 session ID 时保持 `NEEDS_ATTENTION`，须先核对原平台请求，不自动重复创建。

操作员在控制台将唯一实例与原请求核对、确认已销毁后，可用 `reconcile-absent-creation --workspace-root ROOT --batch-id ID --execution-key KEY --platform-proof JSON --expected-proof-sha256 SHA --agentcube-config CONFIG` 收口派发前的创建超时。观测 JSON 使用 `wildclawbench.agentcube-creation-observation/v1`，包含原 `identity`、`creation_intent_at`、精确 `session_id`、`app_id`、`user_id`、`namespace`、`template`、带时区的 `created_at/destroyed_at/observed_at`、`source_url`、`observed_state: destroyed` 和 `matching_session_count: 1`。这份文件是操作员核对记录，不能替代线上检查；命令还会用冻结身份对精确 session ID 执行只读查询，只接受平台明确的同 ID `not found` 回执。已派发任务、身份/时间不匹配、存活或无法确认的会话均拒绝释放本地占位。原错误、观测与查询回执先封存备份，再追加创建失败状态；不改批次清单或执行器绑定，不生成可评分结果，不创建或删除远端会话。

```bash
python eval/run_e2e.py --api-version 1 describe
python eval/run_e2e.py --api-version 1 catalog --scenario general --dataset general-custom70-v4
python eval/run_e2e.py --api-version 1 preflight --plan /absolute/plan.json
python eval/run_e2e.py --api-version 1 run --workspace-root /absolute/results --plan /absolute/plan.json --agentcube-config /absolute/identity.json --jsonl
python eval/run_e2e.py --api-version 1 status --workspace-root /absolute/results --batch-id example
python eval/run_e2e.py --api-version 1 events --workspace-root /absolute/results --batch-id example --after-cursor 0
python eval/run_e2e.py --api-version 1 artifacts --workspace-root /absolute/results --batch-id example
python eval/run_e2e.py --api-version 1 export --workspace-root /absolute/results --batch-id example --purpose scoring --output /absolute/download.zip
python eval/run_e2e.py import --workspace-root /absolute/local --archive /absolute/download.zip
```

describe 返回 Git revision、能力、场景、模板、模型和参数元数据。模板目录可由执行器 WCB_E2E_CAPABILITIES_FILE 配置，未注册驱动的条目为 enabled=false。

### 执行驱动注册

支持 `execution-harness-registry-v1` 的执行器还会返回 `execution_harnesses` 数组。
每一项都对应 `src/e2e/backend.py` 的 `DRIVERS` 中可派发的 AgentCube 驱动。

```json
{"backend":"agentcube","harness":"example-client","product":"example-office","display_name":"Example Office"}
```

新增驱动时在驱动类上定义 `product` 和 `harness_display_name`，并将驱动类绑定到
`DRIVERS[("agentcube", "example-client")]`。省略的名称和产品目录标识使用 Harness ID。
Harness ID 与产品目录标识各自唯一，使用 1 至 32 个小写字母、数字、点、短横线或下划线，
首字符为字母或数字。产品目录不能占用 `execution`、`score`、`platform`。

驱动注册只表达执行器已适配该客户端，允许暂时没有内置模板。登记首个模板并发布后，
平台把生效配置作为独立的 `profiles` 传给执行器。模板声明不能注册驱动。
执行器在准备、派发和恢复时按同一注册表查找驱动，批次单元保存 `harness_display_name`。
客户端适配仍需实现权限、模型和推理强度验证、运行、原生证据、恢复与资源回收。
桌面评分和专用预处理使用各自的能力检查。

### 用例目录和预检

catalog 复用数据集锁和 Web parser，preflight 与 prepare 共享范围解析器。预检返回 selection_sha256、实际题目和执行数量，并检查已声明运行要求。传入身份配置时还检查配置及 TTL。预检只读取材料。

run --jsonl 的持久化事件与 events 的 data 结构相同。cursor 是本批次递增序号，消费者按批次和 cursor 去重。恢复继续读取原批次游标。status 将内部状态投影为 state、terminal、资源、采集及备份字段，平台按事实判断可用操作。

schemas/e2e-api-v1 提供计划、状态、事件、产物和结果包的 Draft-07 Schema。同协议版本允许增加可选字段，破坏性变化使用新主版本。产物按清单 path 定位，执行器检查路径和链接。

purpose=scoring 整理成功题的本地 Skill 标准输入。结果包保留父范围、失败现场和实际覆盖缺口。LOCAL_START.md 描述路径恢复和 Skill 接续。外部 receipt 用于核对整包 SHA，单 ZIP 导入同样验证包内完整清单、成员摘要与父批次锁。

退出码 0 表示命令成功返回，1 表示执行范围含失败，2 表示输入或协议错误，3 表示待处理，130 表示观察中断。业务终态以公开快照与回执判断。

## 多题、多轮次执行重跑

发布 `execution-selection-rerun-v1` 能力的发行支持 `rerun-selected`。重复传入
`--execution-key` 选定明确的 `(unit_id, task_id, run_index)`，可同时覆盖多个题目和
配置单元；不传空范围，不把空选择解释为整批重跑。示例：

```bash
python eval/run_e2e.py --api-version 1 rerun-selected \
  --workspace-root /absolute/results --batch-id example \
  --execution-key unit-a/run-0001/task-1 \
  --execution-key unit-a/run-0002/task-2 \
  --request-id rerun-errors-001 \
  --expected-attempts /absolute/expected-attempts.json \
  --agentcube-config /absolute/identity.json --jsonl
```

`expected-attempts.json` 是执行身份到旧 attempt ID 的映射。控制器在同一个事务中
验证全部范围、资源状态和期望版本，再创建选中轮次的新版本；任一未知或过期身份
使整个选择失败，不部分重置。相同请求 ID 和相同范围可幂等续接，不重复派题；
请求范围改变或已被后续执行替代时拒绝复用。

选中轮次共用原批次的并发调度器，不由平台逐题启动互相竞争的控制器。未选中
轮次、旧原件、备份与评分历史保持原绑定。新执行版本需要重新评分。
`--cancel-before-dispatch` 仍创建可审计的新版本，但取消其派发。
原 `rerun-case`、单轮重跑、执行历史和版本化导出接口保持兼容。

执行器发布 `execution-version-history-batch-v1` 能力后，`execution-history`
支持重复传入 `--execution-key`。单键仍返回 `execution_key` 与 `versions`。
多键时 `histories` 按执行键映射到版本数组，各数组按版本号降序排列。
请求包含重复或未知的执行键时，整次查询失败。此命令仅查询，不重跑或提交标注。

支持 `execution-rerun-select-template-v1` 的执行器接受可选的 `--template-overrides`。
该 JSON 由平台按选中的实际执行单元生成，以 `unit_id` 为键，值包含模板登记 ID、客户端、
模板名、Namespace、镜像摘要、控制器修订、能力 profile ID 和策略版本。已发布的桌面运行能力随模板一并冻结。
只有已收口的异常轮次可更换模板。提交需要全部选中轮次的期望 attempt ID。
重跑保存到新 attempt，接续和重试以该 attempt 的模板绑定为准。

支持 `agentcube-desktop-runtime-profile-v1` 的执行器接受能力清单提供的 `desktop_runtime`。
该字段可声明三方模型推理档位、WorkBuddy 日常办公输入模式、已核验的权限适配文件摘要。
平台将其写入冻结模板绑定。权限适配在运行时比对沙箱文件摘要。

## 单轮异常资源核验

发布 `execution-attention-reconcile-v1` 的发行支持 `reconcile-attention`：

```bash
python eval/run_e2e.py --api-version 1 reconcile-attention \
  --workspace-root /absolute/results --batch-id example \
  --execution-key unit-a/run-0001/task-1 \
  --expected-attempt-id exec-original --expected-session-id original-session \
  --request-id inspect-original-001 --agentcube-config /absolute/identity.json
```

原观察器须退出、执行控制锁须空闲。命令只处理身份匹配的 `NEEDS_ATTENTION`
轮次，使用原账号、端点与 session 核验。默认仅查询；只有平台明确返回该精确
session 不存在，才释放本地资源占位。存活、超时、鉴权错误和泛化 404 均不视为证明。
显式添加 `--cancel-original` 才请求回收该轮原沙箱；异步回收仍须核验消失。
这会结束原任务，尚未采集的沙箱内资料可能无法保留，操作前应确认放弃原任务。

结果采用 `wildclawbench.execution-attention-reconciliation/v1`，`can_rerun`
仅表示资源已确认收口。原阶段、错误、attempt、已采集材料和其他轮次不改变；
处理回执另存于旧执行目录的 `control/`。不创建任务、不发送 Prompt、不生成评分
交接。随后由用户单独请求重跑，旧记录保留为历史，新版本需要重新评分。

发布 `execution-attention-reconcile-creation-v1` 后，`reconcile-attention-batch`
的 `--targets` JSON 可在 `rounds` 中显式提交 `expected_session_id: null`。
执行器核对原 attempt、运行身份和发题记录。创建前已保存 session ID 时，按该 ID 精确查询。
旧记录既无 session ID 又无发题证据时，须等冻结配置的创建等待和沙箱到期窗口结束。
通过核验的轮次返回 `not_dispatched`。其中 `sandbox_disposition: unknown` 表示
原沙箱状态未知，只有调度占位获准清除。核验回执不会派发新轮次。

## 批量核验执行结果

平台在端到端执行明细中提供「批量核验执行结果」。平台先核验仍占用资源的原沙箱。原沙箱已释放的轮次如果有可恢复的证据，可在同一入口离线核验。确认窗口按两种方式分别计数。核验不会创建新沙箱、重新发题或自动重跑。「从备份恢复副本」仍用于单独提取备份副本。

发布 `execution-backup-recovery-v1` 的框架提供两条命令。

```bash
python eval/run_e2e.py --api-version 1 preview-execution-backups \
  --workspace-root "$WORKSPACE_ROOT" --batch-id "$BATCH_KEY"
python eval/run_e2e.py --api-version 1 recover-execution-backup \
  --workspace-root "$WORKSPACE_ROOT" --batch-id "$BATCH_KEY" \
  --execution-key "$EXECUTION_KEY" --expected-attempt-id "$ATTEMPT_ID" \
  --expected-backup-sha256 "$ARCHIVE_SHA256"
```

预检核对当前执行记录、备份回执和可用的原始材料，返回 `wildclawbench.execution-backup-preview/v1`。每个候选项包含执行键、预期执行版本、预期沙箱 ID 和源备份 SHA-256。预检通过仍须完整核验。恢复命令从冻结的配置单元识别客户端，使用对应适配器核对身份、归档、原生终态、轨迹和评分条件。通过后在原执行版本下保存独立的可评分结果及来源摘要。已有成功结果、正在占用资源或已有评分的失败轮次不进入候选。原备份保持不变。

当前提供 QwenWork、WorkBuddy 适配器。旧命令 `recover-qwenwork-backup` 和 `recover-workbuddy-backup` 兼容原脚本，并继续校验客户端类型。新增适配器在 `src/e2e/backup_recovery.py` 注册，复用通用命令、批量接口和页面。

### WorkBuddy 原始结果恢复

- 原沙箱核验后，快照用 `reconciled_dispatch` 区分未发题（`not_sent`）、已有完成回执（`completed`）和证据不足（`unknown`）。释放沙箱不会自动改成执行成功。
- 有完成回执且取证中断时，预检用执行版本、沙箱 ID 和暂存文件清单计算来源摘要。恢复时核对发题与采集回执、进程清理、冻结输入、模型、时限、交付物和原生终态。只有全部通过才发布同一版本的可评分副本。原暂存目录保留。缺少清理后清单的情况会在恢复记录中注明。
- 原任务超时或控制器报告工具回执缺失时，若有明确的终稿和限时内同一请求的 `end_turn`，且缺失项仅为跨上下文压缩的 `ToolSearch` 回执，可提取原始交付供人工核验。回执为 `wildclawbench.workbuddy-delivery-review/v1`，快照带 `delivery_review`。执行仍为 `FAILED`，不生成可评分记录。未确认的写入、后台任务或其他缺口不得按此路径恢复。
- 可通过 `diagnostic_response`、`delivery_receipt` 和 `failure_workspace` 查看未核验终稿、核验清单与原工作区。请按实际执行版本核验，避免重复发题。

### Windows 执行准备

执行前先以 15 秒超时探测命令通道，再以 120 秒超时校验工作区。每个步骤只在超时后重试，最多两次，分别等待 2 秒和 4 秒。重试复用原沙箱，不重发题目。评分继续使用原有的短超时和剩余时限。首次准备和上传后复检的耗时与错误码分别写入 `metadata/workspace-preparation.json` 和 `metadata/workspace-recheck.json`。

执行工作区只投递冻结的公开输入。WGUI 在生成上传清单时按解压后的文件总大小和文件数检查容量，因此执行器在压缩前选择投递方式。目录和单独安装的链接不计入文件限额。

- 输入不超过 64 MiB 且不超过 10,000 个文件时，沿用普通工作区上传。ZIP 超过 8 MiB 时在 Linux 控制容器中按 8 MiB 分片接收，合并并核验整包 SHA-256 后解压，再交给 WGUI。
- 任一限额超出时，执行器按冻结清单核验输入，将 ZIP 拆成每片最多 8 MiB、每组最多 4 片的压缩包分组。WGUI 逐组投递到当前执行独立的临时目录。Windows 端使用模板内的 Python 核对整包 SHA-256，校验路径后解压到原工作区，回读每个文件。文件相对路径、字节数和 SHA-256 的汇总摘要必须匹配冻结清单，之后才安装链接、准备环境和发题。此路径覆盖单个大文件及高压缩比输入，不修改系统长路径策略。

分片传输记录在 `metadata/workspace-transfer.json`。其中 `transport=wgui-archive` 表示分组投递，`input_bytes` 为原始字节数，`archive_bytes` 为 ZIP 字节数，`parts` 和 `groups` 分别为分片数和数据组数。上传超时只允许原位重传一次当前分片。分组作业明确失败时至多重试一次，状态不明时不重新提交。缺片、损坏和回执不匹配均在发题前停止。

## 本地接续与覆盖

结果包的 `selected_scope` 是本次导出范围，`parent_scope` 保留父批次全部执行身份。`not_exported` 与 `unavailable_executions` 区分未选择和未封存条目。选中题目的 `task-inputs/` 同时保留题目定义、发送 Prompt、依赖和私有评分材料。

`purpose=scoring` 会为可评分执行生成单题标准输入。导入回执的 `scoring_contexts` 提供本机 context 和冻结 Skill 路径，其余路径相对 context_root。`local_reports` 为每个成功题提供 General 标准 batch-root 或 Web 报告 YAML。先对独立单题评分，再使用相应 run/report Skill 收口回传和报告。按父范围检查多配置、多 run 和失败题覆盖，General 多来源汇总沿用 report-general-e2e 的显式逐题来源选择。

产物清单的 `source` 说明来源。`final_response` 来自绑定原生完成轨迹。`completeness=present` 表示当前文件可读取，其 SHA 供传输对账，执行完整性和备份校验以快照、原始 seal 及 backup receipt 为依据。失败原生轨迹明确标为 partial 或 missing。原始包导入会重新验证整包成员集合、成员摘要及 capsule 绑定。

Windows 沙箱回收 `modality=pure-text` 的被测用例时，如果工作区内有 `node_modules` 目录，执行器会在沙箱内生成过滤后的快照，交给 `wgui task collect` 打包。正常回收和失败现场回收都会跳过任意层级的这个目录，匹配时忽略大小写。快照保留源码、包清单、锁文件、构建产物和同名普通文件，`metadata/workspace-links-snapshot.json` 的 `excluded_directories` 记录跳过的相对目录。已提交的回收作业按原回执续接。

取消沿原身份停止派发，采集并封存已派发任务后释放沙箱。采集或进程清理尚未核验时保留 NEEDS_ATTENTION。Windows 清理回执在进程变更前落盘，恢复复用已观察的 PID、创建时间和路径，补充收口已记录的工作区服务。观察中断与取消分别记录，`resume` 接续原远端 job。

执行器发行使用只读版本目录部署。批次保存 root、Python、Git revision、api_version 和冻结参数。该路径在批次生命周期内需保留原发行，平台默认发行的更新仅影响新批次。

端到端被测端执行、重跑和环境预处理验证使用所选执行模板里的客户端。执行器忽略旧执行连接文件里的 `astudio_runtime`，所选模板和实际观测到的客户端版本随执行记录保留。历史轮次在派发后仍可沿原任务恢复取证。旧版执行器若已启动安装但尚未派发，需要让原轮次收口后重跑，以使用模板原装客户端。

#### 单轮做题时限

批次、配置单元和执行重跑的 `timeout_override` 均按秒传递给 WGUI。采用提交计时的桌面驱动从首次点击发送或按回车提交开始计时，直到本轮任务结束。等待发送确认、模型生成、工具调用和同一轮内的重试共享这段时间。重连不会重置计时。

排队、沙箱创建、环境预处理、工作区投递、客户端启动、选目录和选模型均不占用做题时限。新控制器为桌面准备单独预留 900 秒，另为收尾预留 120 秒。准备阶段超时不得继续发题。最终截图、轨迹采集、归档和回收单独执行。因此从平台派发到收口的流程耗时可能超过做题时限。原有沙箱 TTL、传输和回收保护仍然适用。

可在 `collect/evidence/diagnostics.json` 中核对 `task_timing.scope=submission_to_terminal`、`submitted_at`、`preparation_ms` 和 `timeout_sec`。没有实际提交时 `submitted_at` 为空。旧模板可能从控制器接收任务时开始计时，不能用新口径回算历史超时或用进程开始时间填补缺失的提交时间。更换控制器需要更新沙箱模板。

#### AStudio 取证

客户端身份探针对执行前后分别采样。每个阶段只启动一次后台哈希计算，短请求轮询同一份原子回执。探针受独立时限约束，元数据文件 `client-identity-{before,after}-timing.json` 记录请求往返、轮询次数和来宾端各步骤耗时。请求时间包含等待，不能与来宾端哈希耗时相加。未取得成对证据时保留告警，不用模板登记信息替代二进制观测。

新控制器的 `runtime_signals` 只记录该次启动后可读取的模型目录和网关事件摘要。重点对照目录来源、缓存命中、模型数、后台刷新及网关不可用事件。日志缺失或轮转不能推断客户端正常。仅出现 Auto 时先在原菜单等待，仍需按目标模型和推理强度回读确认。不得为加速选模而改写客户端缓存。只在已绑定的前台轮次持续静止、界面出现新的网关错误和明确任务失败信号时提前结束等待，不能据此自动判零或重发。

AStudio 桌面评分直接运行所选评分模板预装的客户端。支持 `windows-astudio-scoring-environment-v1` 的发行允许专用 AgentCube 评分连接在 `astudio_runtime` 中设置 `session_file` 和 `sync_clock`。旧评分配置中的安装包字段会被忽略。登录快照须来自用户授权的账号，文件权限为 0600，保存在评分输入包、日志和导出之外。AgentCube Token 仍经环境注入。

配置评分准备后，执行器记录模板客户端的实际版本，按配置校准时钟，并用当前评分账号预热模型目录，然后将客户端交给控制器。启动回执不明时继续观察已有准备任务。Windows 执行工作区单独准备 `C:\tmp_workspace` Junction，以保留原题 `/tmp_workspace` 语义。

AStudio 执行和预处理验证只在生效方案含 `astudio_login` 时预热模型目录。沿用模板账号、仅替换 ACode 或 libexec 的执行不触发预热。AStudio 桌面评分配置了 `astudio_runtime` 时也会预热，即使未提供登录快照。

预热前、预热重试前及交给控制器前，执行器连续检查客户端进程和 `state.sqlite.lifecycle-lock`。每次退出等待默认最多 60 秒，可在执行器进程环境中用 `WCB_ASTUDIO_WARMUP_EXIT_TIMEOUT_SECONDS` 设置 5–999 的整数秒数。等待受原准备时限约束，预留最后 5 秒写回状态，不延长单题预算。预热后需连续空闲 3 秒，中途进程重新出现或锁代际变化会重新计时。进程已退出，或同一 PID 对应的进程启动时间晚于锁创建时间超过 2 秒时，判定为残留锁。连续检查必须指向同一代锁，且确认 AStudio 已退出，才允许继续。保留锁目录供 AStudio 自行回收。仍被占用、时间无效或进程身份无法核实时停止派题。执行换号和桌面评分均遵守此规则。

排查时查看 `metadata/astudio-runtime-failure.json` 的 `phase`、`databaseLockState`、`lockOwnerPid`、`lockCreatedUtc`、`lockProcessStartedUtc`、`lockProcessFamily`、`lockReason` 和 `idleWaitMs`。仅在得到相应证据时记录这些字段。`quiescing` 表示尚未覆盖客户端账号文件，`stopping-warmup` 表示正在等待预热进程退出。成功时在 `metadata/astudio-runtime.json` 的 `details.initialIdle` 查看切换前的判断。不要手工删除数据库、WAL 或锁目录。

`exitBudgetMs` 记录该次允许等待的时长。`shutdownStatus` 和 `shutdownExitCode` 说明退出请求是否返回。可用时，`shutdownTargets` 和 `remainingProcesses` 记录 PID、父 PID 与进程启动时间。退出请求返回后仍需重新验证进程和锁。

执行换号的预热退出阶段，首次退出命令已返回但客户端持续存活超过 30 秒时，仅在剩余退出预算超过 5 秒、没有活跃或不明锁、存活进程的 PID 和创建时间仍匹配初次观测时，允许再请求一次正常退出。两次请求共用同一截止时间。首轮切换前的清场和桌面评分不追加退出请求。`shutdownRequests` 记录次数，`firstShutdownExitCode` 记录重试前的退出码。该步骤不会再次写入账号、强杀进程或派发题目。

控制器任务进程非零退出或回执不可用时，先看 `metadata/task-run-process.json` 和错误中的 `controller_failure`。新控制器可区分初始化、运行、原生文件导出三个阶段。旧版只有 `guest connection failed` 时，阶段和提交状态均按未知处理。即使有 `run_returned` 也要核实原生终态，禁止据此自动重发或计分。

AStudio 收尾时仅对身份未变的原进程等待最多 15 秒，退出后仍须观察 5 秒稳定期。发现新进程或 PID 复用时不放宽验证。清理请求超时后只读同一执行版本的回执。若无法证明清理完成，执行器在原沙箱可访问时，尝试只读保存新增或变化的轨迹与 results 文件。可从该轮的 `unverified_snapshot` 引用或 `staging/failure-unverified/<快照 ID>/snapshot.json` 排查。每次最多尝试 64 个文件，总量 64 MiB，单文件 32 MiB。抽取有时间限制，可能没有取到文件。快照只用于排查，不作为正式工作区或可评分结果。

新版 AStudio 的长粘贴可能在原生 user_message 中保存为单个 `<pasted_text>` JSON 块。绑定仅允许一个仅含 `text` 字段的条目，解码正文必须完整匹配冻结 PROMPT；额外正文、多附件或未知字段均拒绝。原始消息不改写，绑定证据同时记录传输类型及原文、解码正文 SHA-256。恢复继续复用原 session 和 task-run job，不重复发送题目。

历史批次的冻结采集器不识别新原生格式时，`export --purpose scoring --verification-skill-dir <新版collect-general-e2e目录>` 可显式补充独立采集校验器。包内保存其完整副本和 inventory 摘要，原批次、数据集、评分 Skill 与题目绑定不变；已有评分交接绑定拒绝冲突覆盖。该选项只准备可供离线评分的材料，不启动评分。

新批次默认使用 `winarena-pc-20261118-a`。模板和内置模型候选可由能力文件发布，运行时以部署的控制器、客户端和原生回读为准。

WorkBuddy 新批次默认开启完全访问，执行单元冻结 `workbuddy_full_access: true`。执行器通过 WGUI `product_config.ui.permission` 传递 `full access`。当前模板的 WorkBuddy 驱动也会在发送题目前通过原生流程切换并确认完全访问。API 和 CLI 显式请求默认权限时，执行器要求驱动支持该权限参数。

scoring-purpose 导出另提供 parent_reports，按 run 保存完整父 General 范围的 report-only manifest 与 report-config，保留原输入制品锁。接收方将独立单题标准回传导入为显式来源后，可直接将其 path 交给 selected_report.py 的 --batch-root，按 expected_execution_keys 检查全范围。coverage_status 区分完整与部分材料，单题快速评分仍使用 scoring_contexts。包索引记录 exporter_revision，执行发行仍由 parent-batch 的原快照保存。新版只读导出器可在协议 v1 下整理旧批次的封存原件。

## 环境预处理

`describe` 发布 `windows-environment-preprocessing` 能力。配置单元可提供 `preprocessing`，其中 `default` 为冻结方案或 null，`overrides` 按用例 ID 覆盖，同样允许 null 表示不应用该方案的环境修改及 Prompt 引用。方案包含 `version_id`、`version`、`name` 和有序 `steps`。环境修改步骤指定 `kind`、`timeout`、附件摘要 `asset`，以及该动作的专用字段。

发布 `preprocess-prompt-plugin-step-v1` 的执行器另外支持 AStudio 方案中的
`{"kind":"prompt_plugin","plugin_mentions":["sites-skills"]}`。每个方案最多一个此类
步骤，可以只有此步骤；无需附件或自定义超时。它固定在环境修改步骤之后，工作区
投递完毕、派题之前，沿用既有插件检查器验证安装、启用状态、版本、来源和文件摘要。
失败即停止派发，步骤回执与插件核验详情归档；成功后沿用生效 Prompt 的摘要与恢复
绑定，执行后继续核对插件漂移。沙箱生命周期预算包含前后核验与检查器投递时间。

插件名属于方案版本，按单元默认与逐题方案覆盖生效；默认不选方案时原 Prompt 字节
保持不变。旧的 `prompt_directives` 仍可读取和执行，新方案步骤与非空旧执行级引用
不能同时使用，防止两套引用规则互相覆盖。新增步骤不改变原冻结批次和既有四种动作。

`inspect-preprocess-asset --kind ... --name ... --file ...` 校验上传件并返回类型、大小、SHA-256、可选 Skill 名称或插件/内核版本。预检返回 `preprocessing_sha256` 和按单元展开的生效范围。创建预处理批次时，`run` 接收 `--expected-preprocessing-sha256` 和按 SHA-256 命名的 `--preprocess-asset-dir`。执行器验证并冻结为私有控制文件，续接沿用同一版本。公开回执包含版本号、步骤结果与摘要。

每个 `asset` 固定 `kind`、`name`、`size` 和 `sha256`。`skill` 指定 `target` 和 `source`，来源为 `auto`、`user`、`astudio` 或 `runtime`。`plugin` 指定已安装插件的 `target` 和本地或远程 `marketplace`。`acode` 从 ZIP 中读取内核及配套清单。`powershell` 可在 `attachments` 中绑定 `kind=file` 的附件，并通过 `$env:WCB_PREPROCESS_ATTACHMENTS` 读取。预检为每步预留最多 300 秒的投递预算及运行预算。

发布 `preprocess-upload-files-v1` 的执行器支持 AStudio 方案中的 `upload_files`。
附件为 `file` 时保留原文件名并原样写入，为 `upload_zip` 时按 ZIP 内的相对路径解压。
`destination_base=acode_bin` 以沙箱实际的 ACode EXE 所在目录为根，`target_directory`
可为空或指定子目录。`destination_base=absolute` 要求 `target_directory` 为带盘符的
Windows 绝对目录。缺失目录自动创建，同名文件覆盖，其他文件保留。
回执包含实际核验的文件数 `file_count` 和目标文件摘要 `after_sha256`。
例如，将含有顶层 `libexec/` 的 ZIP 上传到 `acode_bin`，并在方案中将此步骤放在
`acode` 之前，使更换内核时的启动核验可以使用新依赖。

远程市场插件通过已安装的缓存身份绑定目标。试验包替换本次沙箱内原缓存目录的内容，保留远程身份记录和原缓存目录版本。回执分别标明试验包版本与远程缓存版本。独立验证记录缓存摘要及可取得的运行时回读。正式执行在发题前和任务返回后检查缓存身份、目录及摘要，发生变化时拒绝发布该次执行就绪回执。

投递先压缩并切块，每次 WGUI 工作区上传最多 32 MiB，以兼容单次 64 MiB 限制。Windows 端核验完整包和成员摘要后才执行。回执在同一个 Windows 会话中回读，文件未发布时继续等待，发布后核对本次步骤身份。

支持 `windows-preprocess-validation` 的执行器可用 `validate-preprocess --request REQUEST --workspace-root DIRECTORY` 在临时沙箱独立执行已冻结的方案。请求包含 `profile_id`、`model` 和 `recipe`，附件放在验证目录的 `preprocess-assets/<sha256>`。结果持续写入 `validation.json`，包含阶段、逐步结果、失败码与资源释放确认。该流程使用正常的 AgentCube 身份与模板配置，只执行预处理。PowerShell 使用非零退出码或未处理异常报告失败，返回结构化错误类别、错误标识及可定位的行号。需要验证具体副作用时可编写断言，也可用 `Write-Error -ErrorId PREPROCESS_ASSERTION_FAILED` 标明失败原因。

## 端到端批次状态存储

独立运行 Python CLI 时默认使用 SQLite。平台新建批次默认使用 MySQL 8 的 InnoDB 表。可用
`WCB_E2E_STATE_BACKEND=sqlite` 或 `mysql` 选择**新批次**的存储。执行器从进程环境读取
`MYSQL_HOST`、`MYSQL_PORT`、`MYSQL_DATABASE`、`MYSQL_USER`、`MYSQL_PASSWORD`。
请通过部署环境提供凭据，禁止写入执行计划。MySQL 模式依赖 requirements.txt 中的 PyMySQL。

- 旧批次继续读取 `control/state.sqlite`。MySQL 批次的 `control/state-store.json` 保存随机批次标识及存储版本，重启、核验、重跑、评分和导出沿用该绑定。连接失败时终止操作，不切换到空库。两种存储同时存在会报绑定冲突。
- 在新建批次的准备阶段，执行器会创建共享表 `wcb_e2e_state_*`。这些表保存执行、事件、评分交接、历史版本、保留沙箱及元数据，按随机批次标识隔离。调度控制文件和取证包仍位于批次目录。备份与恢复必须同时覆盖数据库和批次目录。
- 同批写入先在批次目录排队，事件在事务提交前统一领取连续序号。执行观察器在工作线程收尾期间持续更新心跳。短暂数据库故障后重新读取持久化状态；结果不确定的远端作业按原 attempt 核验。
- `control/events.jsonl` 是增量导出，游标文件与导出文件配套使用。进程中断后根据游标丢弃未确认的尾部并从数据库补写。事件中的 `job_changes` 只含变化的作业标识、提交状态、时间和退出码。完整作业回执留在批次存储中。
- 平台部署应先更新框架，再更新后端和前端。将新批次默认值切回 SQLite 不会迁移现有批次。保留能读取 MySQL 批次的框架发行，并确保恢复操作能访问原数据库。

## AStudio 替换包与原任务补收

ZIP 校验仍覆盖全部条目，打包时忽略 `__MACOSX` 目录、`.DS_Store` 和 `._*` 文件。仅在上传命令已返回退出码 11 时对相同载荷重试一次。Windows 步骤已发出但未收到回执时只观察原调用，不重复启动脚本。

使用替换包时，执行器在发题前启动沙箱内观察进程，记录本轮新启动且属于 AStudio 进程树的 ACode app-server。框架可在进程退出后读取签名回执，复核沙箱、执行版本、派发时间、原作业标识与二进制摘要。旧批次兼容实时进程核验。无法取得运行证明时，完成采集的产物仍会封存，状态为 `NEEDS_ATTENTION`，不生成评分交接文件。仅有磁盘文件摘要无法证明本轮使用了该版本。

单轮及批量核验原沙箱时，只有原执行身份匹配、原 task-run 退出码为 0 且控制器报告完成才尝试补收。补收沿用原任务，保留已有评分和其他轮次。核验返回 `identity_unverified` 表示产物已封存但版本证据不足，仍不具备评分资格。启用失败现场保留时，普通 AStudio 执行还会尝试在启动阶段截取一帧，仅在失败时下载供排查。自定义模型和登录预处理场景不做此截取。

ACode 取证诊断保存在执行版本的 `metadata/acode-observation.json`（封存后位于 `original/metadata`）。诊断按观察进程启动、签名文件读取和实时探测记录。可查看候选进程、app-server、归属 AStudio 的进程数及读取超时次数。文件是否存在以最近一次成功读取的时间为准；读取失败时状态仍可能未知。只有签名回执或实际运行进程的摘要校验通过，才能生成 ACode 运行证明。

## 桌面客户端运行选项

执行器在 describe 中发布 `desktop-execution-options-v1`。平台把运行选项放进与模板、镜像摘要和控制器修订绑定的 `desktop_runtime`。首跑和换模板重跑都校验该绑定。历史记录沿用该轮的实际请求和回执，不能把新版默认值补写成历史实测值。

| 字段 | 行为 |
| --- | --- |
| `execution_mode` | 客户端明确支持且需要选择的模式。普通千问和豆包任务省略。豆包没有模式菜单，拒绝配置该字段。ChatGPT 桌面适配器只支持 Codex Local。 |
| `workbuddy_regular_composer` | 兼容已有模板。显式 true 表示日常办公，false 表示代码开发。未知模板缺失字段时由客户端决定，不强制选择代码开发或更改计划和问答开关。 |
| `custom_model_api_formats` | 模板已验证的协议。范围受客户端适配器限制，AStudio 支持 openai_response，WorkBuddy 支持 openai_chat。 |
| `custom_model_default_effort` | 模板三方模型默认推理档位，须属于同一清单的 `custom_model_reasoning_efforts`。优先使用用户的显式选择。 |

千问任务只在模板明确指定模式时才操作模式控件。新版回执没有旧版指令摘要时，校验提交时间、模型和原生用户消息。豆包先检查实际共享目录的驱动协议。原生选模协议 v1 不修改或重启 Guest，必须核对实际目录、权限、模型、推理档位、会话与原始轨迹。主轨迹缺用户行时需要控制器归档的当轮 assignment 和题面原文。只有界面计时、没有原生终稿时不能判成功。旧版补丁仅限已审核的源码组合。

升级时先部署执行器，再更新平台和模板能力。保留旧版本的执行和回放文件。验证普通任务、显式模式、错误回读、错误题面和未闭合工具调用。千问先验证独立实例登录，确认账号可复用后再小并发试跑。豆包保持串行。
