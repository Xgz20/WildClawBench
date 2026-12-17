---
name: collect-general-e2e
description: 收集 General E2E 执行状态、终态 Workspace、原始轨迹和资源数据并形成正式执行回执；不用于导入评分回传包或决定分数。
---

`0.12.41` 支持 AgentCube QwenWork、DoubaoWork 的原生轨迹回放、发送归属和资源口径核验；DoubaoWork Token 保持不可用，推理档需原生菜单读回。

`0.12.40` 补齐 AgentCube 原生 client `tool_search` 调用、工具目录结果及相邻解析错误的独立回放；调用 ID、参数、结果和原始轨迹仍逐项核验，旧批次与评分材料不改。

`0.12.39` 补齐 AgentCube 原生 `list_mcp_resource_templates` 工具名回放，与 Python 执行器一致；调用参数、来源身份、原始轨迹及评分规则保持严格核验。

`0.12.38` 修正 Loomy 资源合同：完整指标仅写 value，known_subtotals 只保存部分统计；输入、输出、缓存和请求数数值与口径不变。

`0.12.37` Loomy 按绑定 OpenCode 会话子树统计 Token 与 step-finish 请求数，输入包含缓存、输出包含推理。缺少用量保留 partial/已知小计；负输出拆分只在 length 终态且合计与原生 total 一致时合并，推理分项不作完整值。支持只读历史资源补充层，不改原执行、评分、旧资源和封存。见 [Loomy 采集](drivers/loomy/README.md)。

`0.12.36` Loomy 的原生主模型明确返回 HTTP 402 积分不足时，冻结原生头与会话证据并阻断新派发；保留在途原请求，只能在人工恢复额度与明确授权后继续。

`0.12.35` Loomy 零发送恢复从原 attempt 的新鲜基线排除同目录历史会话。仍要求原未发送账本、全局原生活动核验、无新会话和无发送意图；保留同目录会话摘要与原 UI 证据。

`0.12.34` Loomy 0.9.39 完全访问会话回读安装包生成的固定原生权限提示。以逐字SHA、文本顺序、唯一原题和完全访问发送证明闭合，权限提示独立保留。旧版本及已发送原请求保持原件，只接续观察。

`0.12.33` Loomy 权限菜单切换时由原生 helper 在当前唯一控件上核验并执行已知授权操作，避免门户树重排造成路径失效。

`0.12.32` Loomy 逐目录通过公开 UI 准备完全访问。新发送在意图前及原生 AX 动作内选择精确目录并回读模型、权限和全文，保留可离线复验的原生证明；同目录历史会话只留作零发送基线，不读取旧候选正文。

`0.12.31` 同步 AStudio 共享 SQLite 快照诊断字段，记录主库及 WAL 大小和每次失败的阶段与耗时。正式采集仍依赖原生全局空闲门禁。

`0.12.30` Loomy离线核验支持新require-full-access配置，并检查其冻结权限确为完全访问。旧preserve-workspace-policy来源继续按原实际权限回放，不给旧默认权限记录追加全访问合规标签；新执行的发送门禁由Execute强制执行。

`0.12.29` macOS清理器显式保护Loomy应用、同父进程OpenCode共享服务及其依赖树。即使共享后端cwd命中某题workspace也不发送信号；共享树内归属不明进程继续阻断收口。只更新进程保护，不改候选、终态、Rubric、资源或已冻结执行。

`0.12.28` Loomy 对精确已完成的 MessageAbortedError 与 finish=other 保留失败、原候选及原生轨迹，跨同一安装的后端更换仍须先证明原会话全部结束。未答问题只接纳原生 aborted/error 完整回执，已答或待答问题不准入；无法确认的人工介入计数保留 null。沿原 Rubric 独立评分，不补答案、不重发、不统一零分；旧冻结发行和数值规则保持。

`0.12.27` Loomy 原生 `finish=length` 仅在消息完成、全部工具和子会话结束及同一后端空闲时保留为执行失败，独立复验原 Prompt、Spark/High、终态和来源 SHA 后交原 Rubric 评分。保留截断前轨迹、原候选与旧发行，不重发、不把缺失终稿视为成功或统一零分；问题工具待处理时停止新派发。

`0.12.26` 同步 Loomy 多后台的精确主进程连接归属与未选后台逐目录空闲核验，保留完整原生绑定及进程集合。旧发行、已冻结配置和历史记录不变；候选、Rubric及资源口径保持。

`0.12.25` AStudio 全局空闲审计事件保存快照摘要与会话数量，完整会话仍由正式收口回执留存。历史会话较多时继续严格执行原生空闲和共享进程保护。

`0.12.24` AStudio 轨迹 CLI 从冻结在线库归档前检查本单元终态、owner 锁和原生全局空闲。指定独立的离线数据库副本仍可复核历史证据。

`0.12.23` Loomy 仅在工作目录菜单项中匹配完整路径。侧栏的重复展示不影响唯一可点击项目，多个可点击项目仍阻断，采集按同一条件复验。

`0.12.22` Loomy 支持显式引用已归档的原生 HTTP 5xx 失败记录。核验采集回执、轨迹与终态后，按终态消息字节及工作目录逐次核对数据库。有未完成工具、活跃子会话或会话头变化时阻断。旧批次及原始证据保持原样。

`0.12.21` 独立复验 WorkBuddy 5.9.3 的原生单块用户消息中内联 AGENTS 题面连续换行压成单个换行的形态，核对对应的客户端包装及逐字一致性，保留原消息、冻结题面和换行计数。

`0.12.20` 独立保留SDK已完成后原生运行时再中断的证明：同回合完整终稿、较晚原生中断、停止运行时及仅用量尾账本须闭合；原FAILED/cancelled不改，不伪称SDK被取消或全文已在客户端展示。沿原检查点交独立评分，不生成策略零分。

0.12.19 离线复验独立的源码指纹约束发送前中止证明，保留原possibly-submitted账本、已受理原生失败及原始state/record。未知安装、进程时序、活动或来源漂移仍拒绝；沿用共享进程保护与全范围执行屏障，不决定检查点分数。

0.12.18 独立记录原生终稿仅为同消息SDK全文严格后缀的差异。完整核验同回合/Prompt/终态/消息ID，保留原短回复、SDK全文与来源SHA，轨迹仍为partial；不替换原答复、不自动准入评分。原前缀Profile及旧回执保持。

0.12.17 全局空闲门禁识别严格核验的结构化网关资源尾账本：所有请求逐一开始并完成、最后明确complete、无原生线程/会话/runtime/交互，且没有其它事件。关闭证明保留来源序号与SHA；未知形状仍阻断，不改变候选、原生数据库、共享进程保护或评分。

0.12.16 正式收口前及每次信号前核验整单元队列、锁和原生全局空闲；共享 ACode/app-server、应用及依赖链不归单题 cwd 清理。共享子树中的归属不明任务进程保留并阻断收口；框架信号先持久化意图，再写结果，诊断随正式证据校验封存。见[共享运行时安全与异常留证](vendor/e2e-shared/astronstudio-runtime/runtime-safety.md)。

`0.12.15` 对同次 AgentCube 原生完成后的控制器断连使用独立恢复来源，复验原始文件、清理证明、身份与唯一发送；原失败和旧发行保持，不能伪造 WGUI RunReport。

`0.12.14` 支持显式 AgentCube 原生资源补充层：独立重验原 Prompt、会话、MCP 调用、终态及清理证明，再按原 last/total 用量复算 Token 和请求数。原执行、资源字节与分数不改，缺失字段不补零；回传、导入和报告须使用支持该 Profile 的冻结发行。

`0.12.13` 独立复验 AStudio 新客户端按原始五段身份 SHA1 缩短到 64 字节的 ASCII connector 工具名；仍逐项核对 server、原工具、完整参数、call/result 和原轨迹，不接受未知缩写或哈希。历史取证与原始名称保持不变。

`0.12.11` Loomy HTTP 5xx 原生失败归档原始错误行、空终态消息和运行时谱系，独立复验后冻结失败证明与候选；已核验失败头可通过全单元清理屏障。

`0.12.10` Loomy 只读探针支持后端尚未运行：实际调用随包二进制 --version，冻结二进制摘要和数据库路径，PID、端口、所有权、health 保留为空或未观察；首次正常发送后按原生来源绑定同一安装，离线复验核对冷启动谱系。

`0.12.9` Loomy 离线回放按 execution-record 顶层 resource_metrics_path 读取资源文件；兼容已冻结的六题采集回执，不修改原始证据及旧发行。

`0.12.8` Loomy 对后端启动短暂元数据缺口有界重读，派发前等待原生活动投影稳定。零发送恢复仅清除与本 attempt 冻结 Prompt 完全相同的已留证草稿，保留旧 UI、状态和 journal 原字节并使用独立准备前缀；已 armed 请求仍只观察。


`0.12.7` Loomy 主进程由安装路径与唯一原生应用 WebArea 识别；冻结后按精确 PID、启动时间、可执行路径和命令摘要复核，避免 Electron-as-Node MCP 宿主被误当成 GUI 主程序。


`0.12.6` Loomy 支持已观察后端缺失时由正常首次发送启动后端；没有发送意图、没有 UI 准备动作的零发送失败可显式恢复并保留原状态/journal 字节。正式 finalize 要求全单元执行终态与原生采集屏障，避免中途清理共享后端。


`0.12.5` Loomy 对同一主进程、相同后端二进制/版本与数据库的后端更换保存独立谱系；已发送任务仅在原生完整结束后接续读取，不从新后端空闲推断旧请求停止。正式采集以终态原件界定执行范围，并新鲜核验该范围未改，额外后续会话独立归档。


`0.12.4` Loomy 修复清单在首次派发前登记 attempt、源码版本、时间和零发送边界；后续观察核验同一登记，不把已按该清单首次发送的任务误认为新增 armed 授权。发送计数与旧修复原件不变。


`0.12.3` Loomy 按原生 model.variant 核验 High，并保留已核验的客户端记忆前缀与唯一原题文本 part；原生用户消息落库短暂缺失只继续观察原发送。显式 source-repair-manifest 保留旧队列、状态及 journal 原字节，限定已 armed 任务只观察、未发送任务首次派发，原 Prompt/模型/Workspace/评分材料不改。


`0.12.2` Loomy 原生 AX 显式激活辅助功能呈现并识别模态子角色；队列保留首次错误与全部错误历史，不对零发送准备失败自动调用恢复。已知活动详情仅按完整原生结构关闭，原执行器版本由 journal 固定，采集升级不改写执行器身份。


`0.12.1` Loomy 状态接口按完整 Workspace 查询，发送前另以全库会话活动投影核验全部未结算会话；原始基线、目录作用域及运行时版本进入独立取证与离线回放。


`0.12.0` 新增 Loomy 的会话子树只读 SQLite 备份、trace-index v2、原始 part/message 行和正式 macOS cleanup。正式收口及 verify-only 独立重放原生身份、Prompt、模型/High、终稿、工具和资源来源；未准入的 Token/请求指标保持 null，不修改旧冻结回执。入口见 [Loomy 采集](drivers/loomy/README.md)。


`0.11.60` 接入 `agentcube-astudio-native/v1` 沙箱来源校验，绑定原生身份、Prompt、工作区、工具调用与返回、进程收口和备份；`verify-only` 可离线复放。按来源选择校验路径，本地桌面执行继续使用原生终态、中断、终稿分歧及近期采集修复，已有冻结包保持原版本和原件。

`0.11.59` 候选复制在macOS上逐项保留相对符号链接自身的权限，并以lstat复核；只操作新建链接，不跟随或更改目标。修复0777源链接被系统默认为0755后与冻结清单不符的问题。原Workspace、链接目标、内容、树摘要及评分合同不变；既有错误采集须先保留原件，再从同一原作答重新采集，不能改旧清单或伪造验证通过。

`0.11.58` 失败收口区分被测端未生成证据与评测侧采集失败。已受理后的原生错误/中断须交接原生失败证明、稳定候选及全部已有SDK前段/工具回执，不因缺SDK终态丢掉全部过程；缺失状态原样保留，不补成功或分数。采集器丢失/解析失败应先补采或修复；候选确未提供的产物/行为证明交原Rubric判分，不能只记“缺证”阻断。对无法区分的缺口逐项写明来源、原件路径/行号、核查结果及修复影响，交控制会话报告用户决策。

`0.11.57` 独立 AStudio 补测队列因冻结的失败停止策略而关闭时，可保留前段终态，另起精确未发送尾队列。终态尾队列收口显式传原关闭队列ID和SHA，逐项核验两段互斥、合计范围及实际选中attempt。详见[正式收口](references/astronstudio-finalization.md)。

`0.11.56` 对独立 AStudio 补测单元支持按明确终态原生队列发布采集回执。逐题 finalize 后用 `scripts/publish_astronstudio_queue_collection.mjs --unit-root ABS --queue-id ID` 核验队列和已选 attempt，再发布仅覆盖队列题目的回执。该回执用于独立补测和评分，完整单元回执仍要求原 manifest 的全部任务。详见[正式收口](references/astronstudio-finalization.md)。

`0.11.55` 严格对账无URL预览、折叠fetch卡、学术占位卡与原SDK调用/结果；精确投资提示保留为平台提示。缺图、缺调用/结果、未知块仍partial；历史回执不重写。

`0.11.53` 对已绑定www.stats.gov.cn的HTTPS web.fetch原SDK图片列表中RFC1918 IPv4引用，不请求内网、不改成推测的公网URL；封存原引用摘要及network_request_performed=false的独立缺失回执，图片unavailable、轨迹partial、HTTP状态null。公开图片照常逐项验证，离线回放同时重验原页面/SDK列表和缺失回执；不推断模型未看图，不扣分或重发。其它来源/地址形状仍拒绝，所有旧字节和旧失败保留。

`0.11.52` 对已绑定环球网web.fetch图片且原地址直接返回HTTP567、text/html和已知站点安全拦截正文时，封存响应正文、状态、来源摘要与时点，显式记图片unavailable及轨迹partial；HTML不冒充像素，不执行其脚本，不推断候选未看图或赋0。正式回放重验原SDK图片/页面/结果及拦截正文/传输证明，调用数仍按原SDK核验。其它状态/来源/未知正文继续拒绝；不绕过拦截、不重发题目，旧失败及采集原件保留。

`0.11.51` 支持原生web.fetch从环球网HTTPS页面返回的img.huanqiucdn.cn图片，严格绑定SDK原image_link_list、原调用页面、结果摘要和CDN目录，保留传输字段与正文分别承载图片/文字的事实；不要求图片URL出现在正文中，不从候选补图。未知来源、凭据/端口、重定向、MIME和字节门禁继续严格核验，旧采集及错误保留，新目录独立收口，不重发题目。

`0.11.50` 对金融搜索原生labis/image标识，只接受同一SDK结果中唯一匹配的受限HTTPS图片reference_id/uri，按原生属性amp转义还原后逐字核对，保留原标识、结果/图片块摘要和位置。图片仍按来源、重定向、MIME及字节门禁封存，离线重放核验对应证明；不合成URL、补图、改候选或重发任务。旧绝对URL证据原样重放，采集框架失败使用新输出目录保留旧错误。

`0.11.49` 同步原生目录辅助器的有界激活等待；采集及冻结契约不变。

`0.11.48` 同步豆包目录确认的原生门禁修复；不改变采集协议或历史冻结输入。

`0.11.47` 同步豆包原生目录选择组件的AXValue回读修复；采集和评分契约不变，不改变既有输入或历史证据。

`0.11.46` 将子SDK派生证明同时绑定到新采集状态与轨迹来源列表，保留原Native状态和全部原来源引用；明确标记collector-derived，不伪装成原生消息。通用收口契约的完整来源等值检查保持严格，修复仅以同一冻结执行的新输出重收集。

`0.11.45` 精确封存子SDK写入的local-agent session-meta行，核对子文件别名、完整已知字段和父时间范围；不将元数据计成模型消息或额外用户发送。生成式MCP输出文件须以真实工具返回里的完整原路径绑定，不按文件名时间猜配。原子事件继续按独立子session/request严格绑定，未知形状拒绝；旧43/44证明没有新字段时仍原样重放。

`0.11.44` 子SDK时间下界使用身份绑定的原生工具派发时点，单独保留可能稍晚的SDK记录时间；不增加时间容差，不改执行耗时。缺少原生派发字段时明确使用SDK来源；旧43证明仍按旧字段和旧时间Profile逐字重放，全部旧输入保留。

`0.11.43` 独立封存已绑定WorkBuddy原生子Agent的SDK日志。逐字核对父调用参数/子首条指令，验证父会话、root request、子独立session/request、cwd、时间范围及调用返回；正式收口和verify-only重放谱系。子原件保持独立身份，不拼成父消息，不从父摘要推断验收。主转录和原主会话资源口径保持，子用量未准入时全链路总量仍为未知。见[子Agent日志](references/workbuddy-child-logs.md)。

`0.11.42` 回放原生清理后的已声明空预热停止态，保留emptyPrewarm=true与原ready陈旧值；仍须明确stopRuntimeSession、完整无active/pending、停止晚于失败和原native错误accepted回执，不改原件或补资源。


`0.11.41` 回放同一空SDK线程在thread/started通知前到达的已绑定MCP初始化，要求不早于SDK原生创建时点且MCP起止严格有序；无模型turn/排队/未结算投递门禁不变，原件与partial覆盖保留。


`0.11.40` 冻结并离线回放明确原生停止的bootstrap连接：严格核验stopRuntimeSession、完整无活动载荷、停止晚于原生拒绝和全部not-submitted回执；原字段和资源缺失保留，不补造预热标志或把SDK文件缺失当无执行。


`0.11.39` 离线回放明确无模型turn的SDK空线程初始化及成对MCP准备事件，核验同目录/cursor/generation、原生idle与空turn列表。原失败、原字段与来源SHA保留，不把SDK线程创建当成模型执行，不补资源或分数。


`0.11.38` 独立idle-bootstrap Profile保留直接初始化运行时缺少emptyPrewarm标志的实际字段，核验完整已知cursor/payload、模型/目录/generation、空active turn与全部原生拒绝/投递/无待派发证明。原字段不补造、SDK缺失不当作空闲，业务失败和资源partial保持原样。

`0.11.37` 启动拒绝证明兼容同一已绑定空预热连接在acode_apps超时后恢复ready的原生setup事件，原/现事件按序封存；没有模型turn、原请求已rejected/not-submitted的门禁不变，不把后来连接就绪当作已执行或成功。

`0.11.36` 新增原生watchdog失败的SDK中断证明，保留candidate_error和原工具错误及滞后session字段；必须SDK唯一abort、SQL error/停止runtime与精确provider失败终态闭合，不把原失败改为cancelled或成功。

`0.11.35` 启动拒绝证明兼容明确provider.session.starting的空预热连接；仍要求原请求rejected/not-sent/not-submitted已结算，emptyPrewarm=true，activeTurnId/lastError/emptyPrewarmDispatch均null且无任何模型turn/待派发/交互。连接初始化状态不被误认成已执行模型任务；未知活动继续拒绝，不重发、取消或重启。

`0.11.34` 修复共享SDK回放模块在Node stdin或非文件启动器下导入时的入口检测；缺少真实argv文件不再触发主命令或抛lstat错误。轨迹解析、证明、资源数值及评分逻辑不变。

`0.11.33` 离线回放并封存空闲预热拒绝Profile，保留未启动模型的原生证据与空闲连接身份；活动turn、未知字段或未结算投递继续拒绝。

`0.11.32` 将已核验的原生未提交启动拒绝proof及全部原件纳入正式证据清单和不可变回放。保留FAILED/candidate_error、turn/session=null与verified=false；证据为partial，未知资源不补零，不据此赋分。原proof丢失、来源SHA漂移、另有活动或原生请求未结算均拒绝。

`0.11.31` 后台退出后缺少provider终态时，仅在同一只读SQL快照中存在精确restart-reconcile事件及accepted回执、对应原最新turn已runtime interrupted且无active/pending、原SDK唯一中断完全绑定时确认失败已停止。原部分provider行全部保留，终态序号null、证据partial；另为FAILED/cancelled且精确turn-interrupted错误、仅session字段滞留running的原state留独立证明，仍核验实际SQL/SDK终态。均不补造事件、不改原state或评分资格；未知/重复/拒绝回执及矛盾终态继续拒绝。见[后台重启中断证明](references/native-restart-interruption.md)。

`0.11.30` 完成态原生落盘终稿为同一消息SDK终稿严格非空前缀时，另存分歧原件/精确绑定证明并保持partial；原回复不补全、不替换，评分仍由原证据门禁决定，不能因SDK正文完整自动授分。

`0.11.29` 原生运行时中断另支持显式缺失生命周期投影Profile：同一只读SQL快照须证明0条事件/零字节原件，或全量仅有与SDK total/last用量逐项一致的资源镜像；SDK仍完整绑定原Prompt及中断，只确认失败已停止，缺证保持partial、终态序号null，不补造行、不改变评分资格。

`0.11.28` 原生运行时中断使用独立三方确认Profile：严格核对SQL运行时来源/终态、SDK中断和provider相同session/turn/duration；保留原state字节，只确认已停止，不推断人工取消、不改变可评分性。

`0.11.27` 消费豆包2.35.19独立原生MOA及SDK证明，调用/结果守恒、原文和来源SHA继续严格核验；2.35.15原件及规则保持。

`0.11.26` 按原生SDK同名调用/返回数量核验已结束GUI卡片；不从展示补造调用。仅对present_files的精确双字段原生空回执保留null/unknown，其他工具缺内容继续拒绝；不从空回执推断成功或失败。普通文本SDK证明保持向后兼容，旧冻结原件不覆盖。

`0.11.25` 增加2.35.15原生MOA SDK协议采集：独立assignment必须逐字匹配冻结Prompt及唯一main agent，SDK调用ID与返回逐项守恒；原JS观察器的零交付只描述旧路线，不替代SDK用量。搜索/阅读卡片仅按原调用输入多重集对账，原工具返回不改写。图片按原SDK链接、受限HTTPS来源及原系统loopback代理封存，保留重定向/字节SHA和离线复算；缺失、漂移、未知来源继续拒绝，不合成内容或补零。

`0.11.24` 将尚未创建的原生session目录记录为空目录清单；逐段拒绝符号链接/权限错误，仍须独立原生活动门禁，不把目录缺失当空闲。执行队列仅在明确session-root ENOENT、无journal、无attempt且零发送的准备失败上接受绑定原队列SHA的源码恢复。

`0.11.23` 同步DoubaoWork2.35.15 MOA派发/消费/上传账本的严格来源准入和新版本机epoch单调时钟。MOA原件必须保留worker、父浏览器、启动身份、命令SHA、Inspector目标及实时脚本SHA证明；未知来源、错会话、缺派发/回执或超时账本仍失败关闭。沿用原生事件数、评分含义和旧SSE验证；不以文件产物推断工具成功或把资源未知补零。

`0.11.22` 为QwenWork SDK子任务取消目录外清理增加独立审计Profile。仍要求本次直接用户决定、精确目标、原会话和Agent父调用、点击前SDK前缀及点击后的逐目标PATH_NOT_AUTHORIZED拒绝；只记录1次机械介入，不批准删除、不重发题目，不把SDK记录伪装成旧OpenCode SQL证据。旧Profile保持原门禁。

`0.11.21` 保护 Office 审计的 opaque .bin 副本，并提供严格锁定原执行 ZIP、保留变体的未评分轨迹副本维护入口；详见 [受控恢复](references/trace-office-canonical-recovery.md)。


`0.11.20` 对同请求被拒绝工具的中间说明，仅在原生API前置已完成工具、SDK同parent结果/用量/准入错误及后续SDK终稿精确绑定后，允许SDK未持久化该说明。标准轨迹保留原生说明，SDK原件不改，不伪造消息；真实终稿/来源漂移继续拒绝，缺口显式警告。

`0.11.19` 对同请求的model-usage原生行验证cwd、baggage会话/请求及原始用量；对明确orphan_pending_history取消项，只有同模型响应、相邻同parent的skipRun工具准入错误完整对账时才接收来源差异。原SDK、取消项和错误反馈全部保留，客户端准入错误不冒充模型撰写的答复；工具总量保留null/partial和实测小计，不造调用或成功结果。WorkBuddy共享editor_sdk持有可写句柄时，先保存逐题原生证据，全部执行终态后停止已核验的客户端及其共享进程，再做候选正式收口与完整复验，不能中途杀共享宿主或把原生快照当正式采集完成。参见[共享文档宿主收口](references/workbuddy-shared-writers.md)。

`0.11.18` 识别同一原生请求内、明确标记isCompactInternal/skipRun=false/agent=cli的压缩内部用户消息，保留原始JSONL和全文，不将其误判为第二次人工发送。仍须唯一原始Prompt及相同session/cwd/request；额外真实用户、冲突的新请求声明与跨请求标记继续拒绝。

`0.11.17` 对精确的camelCase全零rawUsage镜像保留原始JSONL与完整内容绑定；该形状没有provider原生Token计数证明，相关Token保持null/partial及已验证小计，不把镜像零值当实测零。原生snake_case实测零继续保留0，未知形状、冲突及身份/工具/终稿差异仍拒绝。已发布候选、回执和旧发行不改写。

`0.11.16` 在 macOS 冻结 Office 副本复制后、首次读取哈希前设置并核验 UF_IMMUTABLE，避免宿主属性写入破坏已发布候选；其他平台沿用原行为。失败只清理本次自建 staging 的标记，不解除已发布制品或源 Workspace 的保护。冻结字节发生变化仍拒绝；无可信原字节时保全坏证据，以获授权的新执行 attempt 重做受影响题，不改旧 SHA、不对同一 attempt 重发。

`0.11.15` 支持 [历史会话投影终态对账](references/astronstudio-terminal-projection.md)：仅在原 state 已按精确 turn 完成、终稿已绑定、原始 SDK 唯一完成事件与 Prompt/会话/终稿/完整标准轨迹一致时收口 running 投影差异。原 state 和 SDK 保留原字节，评分端重新校验证明。多题 unit 的 finalize 在全部题目完成前可返回 receipt_path=null；先收口全组，再按完整回执逐题 verify-only。

`0.11.14` 使用 general-resource-supplements 1.3.5：已绑定 turn 的原 SDK 助手正文紧邻显式 compaction（中间只允许 usage）时，冗余桌面镜像缺失按源记录邻接关系核验，持久化延迟超过一秒另记显式 Profile 和原延迟。完整 SDK 正文不删改；错 turn、缺 ID、非 compaction、内容冲突、逆序时间和插入工具/消息仍拒绝。旧一秒内 Profile 的派生审计保持原结构，冻结原件不重写。

`0.11.13` 支持千问 OpenCode 运行期间的原生工具目录补采。用 `drivers/qwenwork/native-tools.mjs --journal-file ABS --output-dir NEW_DIR` 只读查询属于已绑定应用/SDK进程、同一 cwd、原生 session 及 provider/model 的 GET 元数据，不调用工具、不读取认证配置。正式 collector 可显式传 `--native-tool-catalog-proof ABS/proof.json`，验证原冻结配置/探针、PID启动身份、会话、捕获时间及原响应 SHA，再将四份原件纳入 raw_trace。只声明实际 registry 响应的覆盖；其他 registry/MCP 接口未知时仍不补造定义或能力分。采集在执行期间完成，正式终态收口时校验，不改旧轨迹。


`0.11.12` 支持显式 bound-qwen-native-utf8-redecode/v1 传输补采：原记录、回执、原始快照与 SHA 均保留；原生身份、候选、执行时间、人工介入及资源值不变，只准许字节分块解码造成的 U+FFFD 替换恢复。新回执以显式 --execution-record task=path 选择，评分再次验证原/新闭包；不重发、不重判旧成绩、不修改题目或权重。

`0.11.11` 使用 desktop-runtime 1.0.1：进程 stdio 完整关闭后合并字节并统一解码 UTF-8，避免多字节中文跨 pipe chunk 时产生替换字符，也不在 exit 提前截断。历史原件保留，已冻结证据只能通过显式只读传输补采和原 SHA 绑定选择，不覆盖旧制品或重发题目。

`0.11.10` 为 QwenWork 原生目录外清理增加显式人工取消回执：--human-interaction-supplement 只接受已绑定 call/part/session、精确目标列表、直接用户决定、点击前原件及原生 PATH_NOT_AUTHORIZED 逐目标拒绝结果的完整闭包。正式回执记 human_assisted、1 次机械介入和 0 次语义介入，保留原执行 journal 与 SHA；不批准删除、不补用户答案、不重发 Prompt。默认不补人工记录，旧 Profile 不变。

`0.11.9` 按原生内容原子记录归一化守恒：终态工具含调用/结果两个原子，同消息多个文本片段无损合并并显式计数；原始 part 数另存，不把 part 行数误作事件数。

`0.11.8` 支持显式 qwenwork-opencode-sqlite-v1 证据 Profile：绑定宿主已受理用户消息、原始题目与 engineSessionBindingV1，读取一致只读 SQLite 快照中的精确原生会话子树，校验终稿和工具终态后导出原始范围行、标准轨迹与终稿。账号/凭据表不查询。新引擎 Token、请求语义及原生总耗时未经准入时保持 unavailable，不套用旧 SDK Profile；旧 JSONL 采集保持原契约。

`0.11.7` 提供显式的[源目录 Office 属性变体审计](references/source-office-metadata-variance.md)。冻结候选和原回执仍须逐字节通过原 SHA；仅在实时源目录与冻结副本具有完全相同的文件范围、差异全部为指定 CWM 自定义属性及其必要关系声明时，可用新补充包同时保留原/现字节并重新核验。此协议不改评分输入，不删除属性，不改旧摘要；业务内容、其他元数据、非 Office 文件及任何冻结候选漂移仍阻断。未显式指定补充包时继续严格核验原实时源目录摘要。

`0.11.6` 锁定旧版 request/trace 对账的完整兼容性：原始 traceId 绑定通过的历史快照逐字保留原资源结果，即使带有旧版次级 conversationRequestId。只有旧绑定不适用且新版显式 request.id 绑定全部通过时使用 v2 Profile；混合请求和未知 ID 仍拒绝。

`0.11.5` 同步 workbuddy-jsonl-metrics 0.2.2。新版快照显式提供 conversationRequestId 时，要求它等于已绑定的 request.id，再分别核对 JSONL 的 request ID 与可用的 distributed trace ID；不把不同类型 ID 混用。旧快照继续原 traceId 契约，所有原生会话、Workspace、唯一 Prompt、工具全集、终稿及 usage 对账不变。新 Profile 留在资源 warnings 审计中，不改历史回执或补零。

`0.10.0` 采集共用流程计时 Profile：Prompt 发送至本机确认终态，不混减客户端与服务端时钟。原生任务耗时单列；AstronStudio profile 2 继续使用 rollout 的终态 `payload.duration_ms`，缺失保留 unavailable。

# 采集 General E2E 证据

`0.11.4` 区分 unified exec 的单次输出等待耗时和进程退出观察器记录的进程耗时。二者不强制数值相等；仅当精确绑定的原生 `commandExecution` 完成项逐项证明 call ID、命令、cwd、输出、退出码、状态和原始 durationMs 时，接受这两种已知计时口径。差异写为带 SHA 的 `bindings/unified-exec-tool-timing.json`，保留双方原值及原始行引用，不合并、不补造计时。缺少原生证明、内容冲突和未知形状仍拒绝，bash 原有校验不变；既有回执和冻结发行不覆盖。

`0.11.3` 新增显式 `bound-terminal-final-recapture/v1`。只有本轮已授权该 profile、旧冻结回复精确匹配同 turn 唯一较早助手消息、原生 completed 消息/provider/SDK 终稿逐字一致且候选树未变时，才创建新的补采 state/回复。原 state、旧 execution record、旧回复、授权与三源证明全部进入 `binding_evidence`，不重发、不修改候选、不放宽原终稿一致性门禁。finalize 与 verify-only 重新计算补采证明和引用闭包；原 run-config、attempt、评分规则不改。已获得覆盖该严格 profile 的授权后，无需逐题重复询问；超出已授权范围仍暂停。详见 [终态回复补采](references/terminal-final-recapture.md)。

`0.11.2` 补齐资源采集回执的绑定来源闭包：独立校验全部 `binding_evidence` 的路径、字节 SHA 和大小，并将其纳入 `collection.sources`。新增原生日志→资源采集→真实 finalize→verify-only 的完整合成回归；缺失或篡改来源仍拒绝。旧制品和旧发行不改写。

`0.11.1` 新增显式 `--native-provider-log-manifest ABS` 来源入口，仅与 `--source-policy bound-native-sdk` 联用，且要求精确 turn 的 runtime 投影当前为 0 行、原执行已正常完成。它核验不可变原生通知日志、来源行号/字节摘要、执行状态 SHA、thread/turn/provider session、有效 lifecycle、唯一开始/完成边界及已知 item/method；原 SDK 解析器继续核验 Prompt、最终回复、未知 call ID 和调用返回覆盖。未知形状仍拒绝。

原始通知日志、确定性派生比较视图和 SDK 分别归档；通知行号不冒充数据库 sequence，索引不填造数据库事件范围。资源使用 SDK profile 2，HTTP 尝试与未知缓存继续保持 unavailable。正式 finalize、verify-only 都复核原通知与派生视图，并检查完整绑定引用闭包。此入口须在新的源码/发行身份中显式冻结，不自动回退，不改旧证据或评分政策；仅有“没有 provider 行”的声明不能准入。

`0.11.0` 解析原生 `tool_search_output.tools`，完整保留工具定义及原始行；非法、失败、歧义或真正缺失的结果不转成完整证据。成功 bind 的精确 acode_artifacts 投影采用与 publish 相同的逐项核验。AstronStudio v1 同样归档所有 `binding_evidence`，正式 `--verify-only` 检查索引引用闭包，避免采集通过后到评分时才发现遗漏文件。

新评测可在执行前明确选择 `archive_astronstudio_trace.mjs --source-policy bound-native-sdk`：绑定 SDK 为规范轨迹，provider 投影原件、差异和独立 `source_reconciliation` 审计保留。它改变跨来源评分准入依据，必须记录在本轮配置/身份审计中；不是“两个来源已完全等价”。默认 `provider-reconciled` 保持严格模式，不自动升级旧采集或改写历史回执。SDK 自身缺失仍为 partial；错会话、Prompt、最终回复和未知调用 ID 均失败关闭。选择来源策略不授权重跑或重评分。

`0.10.4` 严格对账 AstronStudio 已知投影：bash/exec_command 的显式 login=false 对应 -c，已声明 workdir 仅可为同一 Workspace 内规范绝对子目录；未声明仍要求根目录。只支持 acode_artifacts 的成功 publish 和失败 allocate 两种命名空间投影，必须逐项核对绑定原生行、call ID、参数、状态、唯一 inputText、错误及耗时；SDK 原文/unknown 工具状态保留，不把工具失败改成成功或整题能力失败。其他命名空间、结果或 cwd 继续拒绝。源码与脱仓 vendor 同步，旧冻结回执不改写。

同一正式采集 attempt 只运行一个控制器。自建轮询控制器须持有单例锁；替换前核对精确 PID/命令和存活子进程，在无修改型子进程的边界停旧控制器，再恢复同一 attempt，不能仅按 python/python3 名称判断已退出。收口等待可显式配置 --process-wait-ms（默认15000）；有原生进程仍在收尾时按真实证据调整预算，不能把收口失败变成能力零分或绕过候选稳定性门禁。

`0.9.14` 仅在新增原生 `consumer_witness` 与 dispatcher、uploaded 账本完整对账时承认本地工具协议覆盖；仍须通过远端工具覆盖、消息类型和跨来源顺序门禁，才可形成完整 General 轨迹。无入口证据的历史 dispatcher 快照继续 partial，失败/溢出后的子集不继承完整入口覆盖，不改写旧评分。

DoubaoWork 2.31.10 的已验证 dispatcher Profile 可采集队列留存的滚动原生轨迹。归档原件、身份与 SHA 继续严格核验；该 Profile 不继承旧 emitter 的同机时钟证明，合并仅使用原生顺序，无法证明的跨来源顺序保持 partial。未知 Profile 或源码 SHA 仍拒绝，Token 缺失不补零。

DoubaoWork General 收集拒绝 Web 等价终态标记；缺失的原生结束时间不得以采集时刻补齐。未带完整入口对账证据的新版 dispatcher 工具子集保持 `partial`，trace-index 必须明确列出缺失原因，并保留实际工具 Profile、原始 SHA 与已知小计。`native-tool-capture-incomplete` 表示已核实子集之外仍有采集缺口，采集成功不等于可评分；评分准入交给冻结 score Skill。已在客户端 TTL 内留存的结果保留首次观测时间，后续采样不刷新 TTL，也不将已验证结果因时间流逝自动降级。

`0.9.11` 增加 QwenWorkCN 1.2.5 的精确 Token Profile：SDK 1.0.46、runtime SHA 与已验证 1.2.0 相同；仍要求本次发送前 Token 开关证明、transcript 1.1.59 及逐响应/主 turn 对账。未知版本或源码变化不放行，历史回执不重写。

## AstronStudio rollout 统计

`0.9.10` 支持桌面 provider 投影缺失消息或边界时，从精确绑定的原生 SDK rollout 生成标准轨迹。Prompt、session/turn/cwd、终态和最终回复继续严格核验；每条消息、工具参数和返回都引用原始行。桌面原件同时归档，已存在的消息或工具内容与 rollout 冲突时拒绝。缺少工具返回、未知内容类型保留 partial，不从候选文件补齐。该轨迹使用 adapter `0.3.0`；`raw_event_range` 仍描述 provider 行，不混算两种来源的事件数，旧冻结证据保持原样。

归档 CLI 同时保存桌面 provider events 与绑定的 AstronCode rollout。可用 `--rollout-file ABS` 指定原件，或 `--rollout-root ABS` 指定 sessions 目录；默认检索 `~/.acode/acode/acode-home-overlay/sessions` 中唯一匹配 session ID 的文件。缺失或歧义拒绝新采集，不把其他会话补入当前 attempt。

工具名读取 rollout 的 `response_item.function_call/custom_tool_call.name`，保留 `bash`、`exec_command`、`read`、`write`、`edit` 及完整 MCP 名称。原生 `tool_search_call` 按协议工具 `tool_search` 计入。每个绑定 turn 内按 `call_id` 去重，返回事件不计，冲突拒绝；不按 Bash 的读写操作推断工具类别。

工具、请求数、Token、任务耗时均以绑定 rollout 为主来源。请求数按 `token_count` 累计值的有效推进计数，Token 累加与累计值对账后的 `last_token_usage`；缓存读取包含在输入内，推理包含在输出内，不能重复相加。重复快照排除，缺失/不一致保留 null 与小计。请求数表示可观测模型响应数，HTTP 尝试、未暴露重试和缓存写入仍为 unavailable。

任务耗时直接使用绑定 turn 的 `task_complete/turn_aborted.payload.duration_ms / 1000`，不从秒级时钟相减或用 provider 时间回填。缺失为 unavailable，负数或重复终态数值冲突拒绝。失败任务的 `task_complete` 只表示结束，不更改原执行状态。流程耗时继续采用执行器的起止时间，包含准备和观察等待。

新归档的 CLI 和编程入口均默认发现并要求 rollout；新资源采集入口缺少归档 rollout 时拒绝。`--legacy-provider-only` 仅用于旧冻结证据兼容，禁止用于新评测。新补充记录使用 `profile_version: 3`，旧 profile 1、2 回执按原口径验证。AStudio 同轮的空用量快照只有在紧邻后续流式重连提示、之后有有效用量增长且累计值对账一致时才跳过。跳过的尝试不补零，也不计为一次模型响应。

已冻结执行可用共享组件 `astronstudio-rollout.mjs create --execution-record ABS --state-file ABS --rollout-file ABS --output-dir NEW_ABS` 生成独立、可复算补充层；`verify` 重验绑定、SHA和统计。`--base-directory ABS` 可叠加既有资源补充层。补充层不改变执行、候选、评分或旧轨迹。

将一次执行 attempt 收口为冻结候选和可审计证据，阶段名固定为 `collect-evidence`，不与 `import-return` 混用。

## 能力门禁

`0.9.3` 补充：AstronStudio支持动态工具调用、失败turn资源统计、流式大轨迹归档及收口；已绑定的被评端原生失败保存独立失败证明。QwenWork保留经验证的UI模型选项和任务授权原件，并核对保护停止终态。DoubaoWork区分调用计数与参数/结果/顺序覆盖，按原生call ID或远端block ID去重；不补造工具内容。

评分完成后，AstronStudio/DoubaoWork可运行`scripts/supplement_resources.mjs create --unit-root ABS --execution-record ABS --state-file ABS --trace-index ABS`创建不可变补充层，再用`verify --unit-root ABS --execution-record ABS --task-id ID`独立复算。原执行、候选、评分、旧回执不改写。共享实现为`general-resource-supplements`，原有归档和指标CLI仍兼容。

先运行：

```bash
python -m eval_general_e2e skills --name collect-general-e2e --json
```

当前 `0.9.6/operational` 支持 AstronStudio、WorkBuddy 与 QwenWork macOS 采集；WorkBuddy 支持原生 session JSONL 的模型响应数、Token、缓存读取及运行时请求耗时。QwenWork 对用户/助手/附件等内容行继续要求显式 session/cwd 一致；1.2.0 的 `worktree-state` 与 `file-history-snapshot` 等已知系统 metadata 行可缺少行内 cwd，并保留覆盖与 withheld claim。QwenWorkCN 1.2.0 / SDK 1.0.46 / transcript 1.1.59 的新 Profile 只在冻结的发送前 probe 证明 Token 开关、精确 runtime SHA 匹配，且逐响应非零 usage 与主 turn 终值按 request ID 完整对账时发布输入、输出、总 Token 和 Cache Read；Cache Write、推理 Token、HTTP 尝试仍不可用，旧 masked 样本不回填。finalizer 按正式 `collection.coverage` 和字段状态接受已验证的 observed/partial/unavailable 指标，不再把历史 unavailable 当作固定门禁。不得从最终文件反推或补造工具记录、Token、请求次数及原生会话身份。

新增通用 [CB-B 收口接口](references/general-finalization.md) 接受 CB-A 状态与 trace-index v2，保留多个原始文件和 nullable 原生 ID。必须提供真实平台进程清理 hook；WorkBuddy 已有运行时采集和真实 macOS cleanup/finalizer canary，入口见 [WorkBuddy 收口入口](drivers/workbuddy/finalize.mjs)。QwenWorkCN 1.0.6 / macOS x86_64 已完成单题原生采集、真实 cleanup/finalizer、评分、回传和报告闭环；该证据不外推并发、Apple Silicon、Windows 或全量评测。

WorkBuddy macOS 的离线门禁还要求 `state.extensions.workbuddy.identity_mapping` 明确列出
conversation/session/cwd 与 terminal 状态的原生来源。`session.verified=true`、`phase=COMPLETED`
以及 `session.cwd == candidate_workspace` 只能在这些来源字段同时存在时把
`native_terminal`/`native_cwd` 标为 `verified`；从 `state.session`、phase 或候选 Workspace
反推来源会失败关闭并保持未验证。真机 WorkBuddy collect/cleanup 已完成 canary；完整数据集评分、报告与发行使用仍需分别验收。

真实新时段前可在脱仓的 General Skill 根目录运行 WorkBuddy 只读预检；它不启动客户端、不申请
slot、不读取历史 canary，只确认 `task-process-cleanup` 共享组件、WorkBuddy source gate 与 CB-B
输入入口仍在包内：

```bash
node execute-general-e2e/drivers/workbuddy/preflight.mjs --skill-root /absolute/general-e2e
```

输出 `status=PASS` 仅表示离线装配完整；仍需真机字段 `conversationId`、`requestId`、原生 `cwd`、
终态来源、原始 trace 文件、resource metrics 和 cleanup 前后进程快照，才能进入正式 collect。

QwenWork 正式采集还要求数据库终态、执行回执和绑定主 turn 的 `turn.finished.reason` 一致；取消必须有明确停止确认及原生 `abort`，未知或冲突原因拒绝。普通工具失败不能替代智能体最终错误，子代理结束不能替代主任务结束。

客户端中断可能没有落盘 `turn.finished`。`0.8.26` 只对 `FAILED / infrastructure_error / QWENWORK_INTERRUPTED` 增加专门的采集分支：collector 从冻结配置指定的数据库生成新鲜只读在线备份，独立核验完整 session/conversation/sub-chat/project/cwd、原生 `interrupted` 和空 stream，并归档选中原生行及快照来源摘要。仍须有唯一主 turn start 与原始 Prompt/轨迹绑定；不能把执行器的中断声明单独当作证据，也不补造原生结束事件。缺失主 turn 结束时，Token、模型请求数及工具数总量保持 null/partial，实际已验证数据放入 `known_subtotals`，智能体耗时为 null；发送至观察到中断的流程耗时包含恢复停机时间。此分支不放宽完成或取消的结束证据要求。

`0.8.27` 对 QwenWork 的 `tool.shell.started` 段落区分工具执行目录与 Workspace 根：唯一 `data.cwd` 落在已绑定 Workspace 内的子目录时，只记为未提供根路径的部分覆盖；根路径仍须由其他显式段落证明。越界、相对路径和冲突根路径仍阻断采集。

`0.9.3` 同步修正 QwenWork collector 的独立段落绑定门禁：仅 `tool.shell.started` 唯一 `data.cwd` 位于已绑定 Workspace 内的子目录时，不把工具执行目录误判为另一个工作区根。仍需其他段落给出精确根路径；外部、相对或冲突路径继续拒绝。

## 正式收口流程

`0.8.26` 提供 DoubaoWork macOS 开发接线：`drivers/doubaowork/collector.mjs --unit-root ABS --journal-file ABS --output-root ABS` 重新校验原生消息、Prompt/project/workspace、一次发送和完成事件，输出 General execution-state、trace-index v2 与资源记录。随后用 `drivers/doubaowork/finalize.mjs` 的 `--state-file / --trace-index / --resource-metrics / --python` 接入公共 finalizer；`--verify-only` 复核冻结材料。输出根必须位于 unit 的 `.general-e2e/collection/`，已存在的采集/正式证据不可覆盖。

2.31.3 原生 IM 消息提供业务终态、workspace、回复与任务完成时间；完整工具轨迹还要求发送前安装的原生 started/settled 回调与同 agent 的结果账本对账。已在原生 TTL 内观察并保存的 uploaded 账本可在客户端淘汰后验证；缺首次观测证明、过期后才采集、内容冲突或覆盖不全仍拒绝。旧快照继续采用原严格规则。

原生非成功终态已经独立核验、且账本仅混入未采样的 `uploadState=failed` 行时，collector 可严格核验已上传子集并记录丢弃行数；工具总量保持 null，已核验子集只作为 partial subtotal。成功终态及其他账本异常仍按完整账本规则拒绝。

2.31.3/2.31.6 的显式单题取消另行核对发送前身份、取消意图、停止点击回执、原生 `Broken/Broken` 和同请求前后台空闲证明；仅有 Broken 或点击返回均不能收口。取消可保留不完整内容块、缺少轨迹或最终回复，并明确标记 partial，不补造助手文本或原生结束时间。流程耗时为发送至观察到取消且空闲的时间，包含观察等待；缺失的原生智能体耗时、Token 和工具总量仍为 null。

原生轨迹文件刚创建但尚无内容时，只有已独立核验的非成功终态可按缺失证据保留 partial；成功任务缺 Prompt 轨迹、任何非空错误内容或实际 Prompt 不匹配仍拒绝。

2.31.6 的传输错误 Profile 限定 `status=4 / stage=1 / Error/Error / error_details.has_error=true / error_code=710020702`。还须独立核验同 request 的原生前台/后台空闲和原始快照摘要，才形成基础设施异常回执；工具错误、UI 错误文字或控制器连接失败不替代它。原生结束时间缺失时只保留观察到错误且空闲的流程时间，明确包含控制器观察等待，智能体耗时继续为 null。工具展示与真实派发之间被中断的缺口保留为 partial，不能补造工具调用。其它错误码、状态组合及未知版本仍拒绝，不外推全部错误类型。

collector 合并显式 session trajectory；相同工具 ID/内容的回放去重，不同内容冲突拒绝。只有单份完整原生模型轨迹覆盖全部已见调用/结果且逐项对账时，才使用其模型事件顺序；本地执行时点另存，不将并行工具的实际完成顺序强加到模型轨迹。其他跨来源时序无法证明时保留 partial，不能从最终文件补造事件。

观察到原生确认或原始消息保留文件授权历史时，因尚无可核验的人工介入回执，自动 collector 明确拒绝，不生成“人工操作0次”的正式结果。

恢复发送确认必须再次核对绑定的原生用户消息与原 dispatch 边界，归档恢复确认原件，并把 dispatch journal 纳入 trace-index 绑定证据。未知点击返回时间保持 null，无法对账时拒绝收口。

流程耗时只使用绑定到本次 request/query/reply/conversation 的本机 task_finish.receiveTimestamp；历史服务端完成时间不能与本机发送时间相减。任务耗时使用原生 elapsed 区间，均不是纯模型推理耗时。Token/模型请求次数不可观测时保留 null；context_window_usage 是窗口占用，commerce_usage_data_v1 的单位未验证，两者单独归档，不能换算为 Token 或金额。真实 cleanup 复用 DoubaoWork 的 PID/启动时间/命令/目录 inode 锁定实现，不接受外部填入的 success 占位结果。

WorkBuddy collector 默认在 `~/.workbuddy/projects` 查找唯一 `<sessionId>.jsonl`，可用 `--native-projects-root` 指定安装数据根。校验 session/cwd、运行时 trace ID、原始 Prompt（或客户端 user_query 包装）、工具调用集合和回复一致后，复用公共解析器按 `providerData.messageId` 去重。一个响应中的多个工具只算一次模型响应，usage 的 raw/归一化副本不重复相加。`request_count` 是已落盘模型响应数，HTTP 失败重试另为 unavailable；缓存读取是输入 Token 的子集。JSONL 缺失时模型响应数为 null，不能用顶层会话请求数代替；错会话、Prompt 或 usage 冲突失败关闭。

对已经冻结且评分完成的 unit，使用[WorkBuddy 指标补采](drivers/workbuddy/README.md)新增独立补充证据。它不覆盖 execution record、候选、评分或旧回执；将新增 evidence 随 `package-return` 交付，使用 report `>=0.3.0` 复算并生成新报告。

WorkBuddy 耗时来自已绑定的 runtime snapshot，不依赖 JSONL 或数据库更新时间：`agent_duration_seconds` 为 `request.startedAt`（缺失则 `timestamp`）至 `completedAt`（缺失则 `finishTimestamp`）；`duration_seconds` 为 `prompt.sent_at` 至同一原生完成点。前者包含工具与客户端处理，后者还包含发送/排队等待，均不是纯模型推理耗时。内部 `finishTimestamp` 略早于 `completedAt` 属正常；时间戳类型错误、倒序或结束字段顺序冲突失败关闭，缺失字段为 null，真实零耗时保留 0。题目 `timeout_seconds` 不参与耗时采集、执行限制或评分。

已有冻结批次运行 `drivers/workbuddy/supplement-timing.mjs --unit-root UNIT --execution-record FROZEN_RECORD`；仅使用归档证据，在 `evidence/timing-supplements/<task-id>/` 新增不可覆盖的补采，保留旧 Token 补采并绑定其 SHA（如有）。之后重新 package/import/select，使用 report `>=0.3.1` 生成新目录报告，不重跑 Harness 或评分。

先用下述两个子能力生成并校验 trace 与 resource metrics，再运行正式收口器：

```bash
node scripts/finalize_astronstudio_execution.mjs \
  --unit-root /absolute/unit-root \
  --state-file /absolute/unit-root/.general-e2e/execution/<task-id>/automation-state.json \
  --trace-index /absolute/unit-root/.general-e2e/execution/<task-id>/trace/trace-index.json \
  --resource-metrics /absolute/unit-root/.general-e2e/execution/<task-id>/trace/resource-metrics.json
```

收口器在发布候选前校验 package manifest、dataset、task/attempt、Prompt digest、一次发送、原生会话和终态；随后只终止与候选 Workspace 绝对路径或 cwd 精确绑定的 macOS 任务进程，等待零残留安静窗口，再确认 Workspace 静默并复制完整目录树。默认不排除 `.git`、`node_modules` 或 `__pycache__`；确需忽略或禁止目录时，必须通过 `--candidate-policy` 提供带理由的 basename 策略。

正式产物位于 `evidence/tasks/<task-id>/<attempt-id>/`，包括冻结候选、候选描述、执行状态快照、轨迹、资源指标、进程收口、证据清单和正式 `execution-record.json`。当 unit manifest 中所有任务都各有唯一 attempt 时，生成 `receipts/collect-evidence-receipt.json`。当前版本不替多 attempt 选择优胜 attempt；同一任务已有另一正式 attempt 时失败关闭。

正式 evidence 和 receipt 都不可覆盖。完成后必须运行不可变校验：

```bash
node scripts/finalize_astronstudio_execution.mjs \
  --verify-only \
  --unit-root /absolute/unit-root \
  --task-id <task-id>
```

校验同时重算冻结候选与原始 Workspace，验证 evidence manifest、receipt 哈希及候选/执行回执身份。任何漂移都必须阻断评分。完整参数、目录策略和失败边界见 [AstronStudio 正式收口](references/astronstudio-finalization.md)。

## AstronStudio 轨迹子能力

`0.9.6` 的轨迹归档与资源补采使用共用 `sqlite-snapshot 1.0.0`，在 macOS 优先原生 APFS 克隆，失败时回退到独占复制。原始数据库不修改，完整 quick_check、WAL/SHM、会话/目录/Prompt 和来源 SHA 校验不变；既有冻结证据不重写。

归档前必须确认 `automation-state.json` 已终态、Prompt 只发送一次，且 `thread_id / turn_id / session_id / cwd` 已验证。归档器仅读 SQLite/WAL 快照，不读“最近任务”：

```bash
node scripts/archive_astronstudio_trace.mjs \
  --state-file /absolute/unit/.general-e2e/execution/<task-id>/automation-state.json
```

只读查询不改写轨迹，范围、call ID、路径和文本过滤按 AND 组合：

```bash
node scripts/query_trace.mjs \
  --trace-index /absolute/trace/trace-index.json \
  --call-id <call-id> --page 1 --page-size 50
```

完整参数、产物和失败门禁见 [AstronStudio 轨迹归档与检索](references/astronstudio-trace.md)。

## AstronStudio 资源指标子能力

资源采集只消费已校验的执行状态和 G2-03 轨迹，不再次读取热写数据库：

```bash
node scripts/collect_astronstudio_resource_metrics.mjs \
  --state-file /absolute/automation-state.json \
  --trace-index /absolute/trace/trace-index.json
```

Token 使用逐次原生 `last*` 增量求和并与累计 `total*` 对账；工具数按唯一原生 call ID；流程耗时来自执行状态，智能体耗时来自原生 turn 边界。`request_count` 只表示已对账的 usage 推进次数并标记 `inferred`，不能解释为 HTTP 请求数；缓存写入和请求尝试数保持 `null/unavailable`。每个字段独立记录状态、依据、覆盖和证据引用，部分数据使用 `known_subtotals`，不把未知量补零。详见 [AstronStudio 资源指标采集](references/astronstudio-resource-metrics.md)。

## 责任边界

- 输入：执行状态、原生轨迹和终态 Workspace。
- 输出：冻结候选、原始/标准轨迹、资源指标、证据清单和执行回执。
- 校验 attempt 身份、Prompt digest、原生会话绑定及候选完整性。
- 未知指标保留 `null` 和来源状态；不能按零值填充。
- 支持 AstronStudio、WorkBuddy 和 QwenWork macOS 平台收口；其他平台必须明确失败，不得伪造进程清理成功。
- `completed` 必须提供 trace 和 resource metrics；非成功终态只归档实际存在的部分证据。
- `timeout/cancelled` 必须已有执行阶段确认的取消结果，避免后台任务继续写入候选。
- 不调度评分、不判定 criterion、不导入管理员侧回传包。

`0.10.1` 在命令、工作目录、输出、退出码和耗时均与绑定 rollout 一致时，接受 macOS 原生 `bash` 工具的 `/bin/zsh -lc` 投影及字面量双引号包装；未知包装和内容冲突仍拒绝归档。

`0.10.3` 支持完整 SDK 命令以 `&&` 连接、provider 仅将末尾字面量 `rg -c <query> <path>` 投影为 search 摘要的情况。静态分词核对摘要词序、query、完整路径或文件名及允许的引号展示，不执行命令、不写死题号。SDK 完整命令仍是标准轨迹来源；call ID、cwd、输出、退出码和耗时门禁保持不变。变量/命令展开、注释、管道、重定向、未知操作符、额外摘要或不一致内容仍拒绝。此版本及共享组件 1.2.8 独立发行，不覆盖旧冻结套件。
