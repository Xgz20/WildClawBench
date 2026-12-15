---
name: score-general-e2e
description: 对一个冻结的 General E2E 任务运行自动规则与指定语义裁判，生成证据可追溯的标准评分；不负责批量调度、执行 Harness 或报告汇总。
---

`0.29.27` 采购对账按明细方向核验带符号的小计。汇总说明中未定义的名称公式记录在 `annotation_formula_errors`，复核时检查其对交付质量的影响。运输报价识别交付总价、订单确认后交期和运价有效期的明确英文表头。历史尝试按原绑定复验。

对 DSH 历史执行，若轨迹包中有 `wildclawbench.cli-dsh-transcript-replay/v1` 回执，按本次标准轨迹的事件 ID 和调用 ID 查询恢复后的工具正文和终稿。原转录和回放转录记录同一次执行，工具调用只计一次。依据实际回执区分调用成功、工具报错和证据缺失。

`0.29.26` 默认沿用执行时冻结的评分材料。用户在重评时选定同一评测集的其他冻结版后，核对 `attempt-manifest.json` 中 `source.scoring_revision` 记录的执行和评分版本。按本次评分包中的规则、参考与权重评分，保留原执行记录和轨迹。

`0.29.24` 合同托管对账支持核验按批次标明的结算来源。仅从候选来源索引和未变更的公开结算表定位行号。单独的银行文件名不提供银行行号。差异表的“结算批次”按对象类型识别，金额是否表达待确认仍需逐项复核。旧尝试按原版本复验。

`0.29.23` 新评分尝试支持按列核验采购汇总表、无损压缩引用证据的 JSON 排版，并只读核算销售图表中的直接引用和双文本条件 SUMIFS。图表公式求值记录仅用于核验交付，不能作为候选主动验收的证据。旧尝试按原绑定复验。

`0.29.22` 采购对账规则可核对少入库、多入库、两侧金额差额及未匹配数量合计。按明细采用的差额方向计算小计。历史评分尝试仍按各自冻结的提取版本复验。

`0.29.21` 为新评分尝试登记说明页公式文本和采购汇总表头的读取修复。Windows 规则报告 `render_required=true` 且启用 `submission_render` 时，从 `worker/derived/presentation` 查询评分端渲染的每页 PNG、字体与源文件回执。涉及图形或可读性的判定须实际查看并引用页面。提交前先对同一份草稿运行 `check-semantics`。

`0.29.20` 的 Windows 规则 Worker 可调用独立安装的 Pandoc 和 QPDF。只在固定安装目录存在时加入受限 PATH，保留原有评分锁和评分规则。

`0.29.19` 在 Windows 使用 Python 3.12 规则锁和匹配的 Chromium Headless Shell。评分尝试按冻结的锁校验解释器、依赖和浏览器。

`0.29.17` 兼容旧版 PPTX 规则的 WPS 编辑探测。只允许评分端 WPS 另存副本中的空图表 OLE 关系，保留包结构、内部关系、页数和渲染文本检查。原始候选和参考继续接受完整的外部依赖校验。新尝试冻结适配版本及规则摘要，旧回执按原实现复验。

`0.29.16` 在规则 Worker 中支持 PDF 完整性判定。已确认候选 PDF 的参考字节被置零且原有内容页变为空白时，规则可按该文件交付不通过继续计算。等价检查先行，证据不足的版本继续沿用原门禁。新评分尝试冻结判定实现及规则摘要，诊断包含候选和参考文件摘要、差异计数与页码。

新自动规则可声明 `PDF_INTEGRITY_PROFILE = "pdf-content-integrity/v1"` 并调用 `compare_pdf_integrity(candidate, reference, candidate_pages, reference_pages)`。按顺序提供每页的规范化文本、页面坐标、图像签名和不透明 RGB 渲染的宽高及 SHA-256。规则依据 `equivalent`、`corrupt` 或 `undetermined` 计算本题检查点。

`0.29.12` 为库存汇总题登记精确源码修复 Profile，支持有界字符串清理和内置类型检查；原题、候选、GT、权重及旧分保持。已识别的评分器不支持操作返回 `RULE_EVALUATOR_UNSUPPORTED`，不把未运行的业务用例计零。新尝试冻结共享修复版本，旧尝试仍按原 manifest 回放。

`0.29.11` 增加只读 `check-semantics --attempt-root <attempt> --response <新草稿文件>`，重放正式导入的全部校验且不写终态或分数。必须先通过预检再正式导入；草稿使用 attempt 根目录的新文件 `judge-response-input.json`，不能写入保留的 `semantic/response.json`。引用使用查询实际返回的 ID，不按命令次数推算。预检通过后正式导入仍重新校验；旧终态保持不可重置，原 Rubric、权重和候选材料不改。

`0.29.10` 为 CLI 视频评分增加离线 MP4/H.264/MPEG4 运行时探针。模型启动前核验合成视频的实际解码像素，能力不足时明确报告环境异常，不调用裁判，不将其计为候选零分。CLI 明确接续 Worker 已完成的准备阶段，禁止删除终态响应来重置评分；旧评分与媒体原件保持不变。

`0.29.9` 补齐 AgentCube 原生 client `tool_search` 调用、工具目录结果及相邻解析错误的独立回放；调用 ID、参数、结果和原始轨迹仍逐项核验，旧批次与评分材料不改。

`0.29.7` 支持 Windows 工作区内的相对符号链接：清单统一路径分隔符和链接权限表示，规则 Worker 只对候选工作区内的 readlink 结果做相同规范化；链接类型、实际目标和文件内容仍严格核验。原始规则、检查点和权重不变。

`0.29.6` 补齐 AgentCube 原生 `list_mcp_resource_templates` 工具名回放，与 Python 执行器一致；调用参数、来源身份、原始轨迹及评分规则保持严格核验。

`0.29.5` 为报销政策题的精确规则源码登记 UTF-8 BOM 读取兼容 Profile。新评分尝试冻结 Profile 与原始/有效源码摘要，只改变候选 JSON 的文本解码；原候选、输入文件摘要、业务判定、容差和权重保持。历史未启用的尝试按原源码回放；本地桌面、沙箱桌面与 CLI 沿用同一共享修复。

`0.29.4` 同步 Loomy 资源合同修复依赖，Rubric、权重和分数不变。

`0.29.3` 分发 Loomy 原生资源补充层的离线核验依赖，原 Rubric、评分与旧发行保持。补充资源不能改变得分或补造用量。

`0.29.2` Loomy 完全访问执行失败的独立回放逐字核验客户端固定权限提示、已冻结模式与唯一原题。保留历史失败、既定 Rubric 和评分规则。

`0.29.1` 集成两条评分协议演进：保留主线独立业务/能力有效性、typed 诊断、原始证据预算、API Judge、版本化重评分和私有参考保护，同时纳入 Office/HTML 原生运行时、图片证据、独立公开来源及显式受信 HTTP CONNECT 传输。新协议按冻结 contract、runtime lock 与 attempt 标识启用；旧 attempt 继续按原冻结描述校验，不修改候选、题面、GT、权重或历史分数。

`0.10.127` 为v6学习激活留存题精确注册独立业务表域Profile，唯一完整表与图表辅助区分离；原数字函数、缺口、分档和权重保持，Data011旧Profile字节不变。

`0.10.126` 新总交期Profile v2仅增加明确Est. delivery incl. lead time表头，原总交期函数/金额/限分和60/40保持；v1原字节复验保持。

`0.10.125` 独立Profile读取明确分类小计/元金额及原生只读公式内存视图；原候选、公式、Rubric和全部数值函数保持，完整求值原件封存。

`0.10.124` v6 iPad题原生产者在无PPT分支只生成状态与参考，不生成候选页。严格回验原状态/Worker/空候选后显式留存条件缺失，不补候选或页文件、不改原数值规则。旧失败仅供新只读验证器留证，语义准备必须新attempt冻结Profile。

`0.10.123` 新缺答复Profile v2明确保留event_index=null，避免证据导出KeyError；旧v1字节重放保持。原作答、终态、Rubric及分值规则不变。

`0.10.122` Loomy 对精确已完成的 MessageAbortedError 与 finish=other 保留失败、原候选及原生轨迹，跨同一安装的后端更换仍须先证明原会话全部结束。未答问题只接纳原生 aborted/error 完整回执，已答或待答问题不准入；无法确认的人工介入计数保留 null。沿原 Rubric 独立评分，不补答案、不重发、不统一零分；旧冻结发行和数值规则保持。

`0.10.121` Loomy 原生 `finish=length` 仅在消息完成、全部工具和子会话结束及同一后端空闲时保留为执行失败，独立复验原 Prompt、Spark/High、终态和来源 SHA 后交原 Rubric 评分。保留截断前轨迹、原候选与旧发行，不重发、不把缺失终稿视为成功或统一零分；问题工具待处理时停止新派发。

`0.10.120` 为 General v6 采购对账增加精确汇总表读取，按原分组和容差比较原单元格的计数及带方向的差额。新 Codex 评分回包经身份、裁判与证据锁校验后允许补齐省略的协议版本字段，审计保留原回包与归一化摘要。

`0.10.119` Data011 v6 同名辅助图表区与业务汇总分离。仅在冻结契约和原规则匹配、必需表头重复且空列分隔的业务表唯一时采用该表，不放宽数据值和评分条件。

`0.10.118` 精确v6报价Profile读取Estimated arrival time及由原EXW与明确recommended模式运费引用组成的可见汇总原公式结果；不补算其他方式总价。原算术、封顶、分母、60/40及旧Manifest有效源码保持，另建独立评分。

`0.10.117` 新闻等价表头在其精确共享源码修复完成后再接入，完整入口重算须与独立适配的有效源码逐字一致。不放宽原SHA门禁；保留未启动Worker的失败准备空间，同一执行另建新评分，不改候选或旧评分。

`0.10.116` v6工单表新增精确等价表头Profile，读取原分摊值、异常布尔列、核对状态与备注。可分摊总量与工单实际值不按数值择优，分摊状态作为字面注释保全；真实0、待确认、跨表矛盾及原数字/异常/封顶规则保持。旧Manifest按原源码回放，新独立评分才启用。

`0.10.115` v6采购取证可显式冻结已通过合成自测的原生Calc只读观察：只把明确核对说明列中、相邻数值为字面量且被原生确认错误的公式作为完整原式/错误证据保全，不改候选或把错误当有效计算。其它未解析公式仍阻断；明确数量差额合计沿原提交记录完整性和原汇总算法比较。出现`diagnostics.native_formula_annotations`时，裁判必须复核原式、原生错误和位置；这是评分端事后观察，不证明候选已验收，取证status=ok不代表公式或产物质量通过。原C6/C7及所有Rubric/权重保持。

`0.10.114` 将已审核的发布来源LF/CRLF身份及报价横向布局Profile接入精确v6 digest，既有contract/source、原字节、数值公式、分母和权重不变。只在新评分Manifest冻结marker，旧未启用的attempt保持原回放，不原地重跑或补分。

`0.10.113` general-custom70-v6新闻工作簿新增两项明确等价表头的独立Profile：精确绑定原contract/source与既有提取器SHA，保留完整单元格、原数值函数、分母和权重，重复字段拒绝。旧Manifest没有新marker时按原字节回放；修复只供同一执行的新独立评分attempt使用。

`0.10.112` 独立保留SDK已完成后原生运行时再中断的证明：同回合完整终稿、较晚原生中断、停止运行时及仅用量尾账本须闭合；原FAILED/cancelled不改，不伪称SDK被取消或全文已在客户端展示。沿原检查点交独立评分，不生成策略零分。

`0.10.111` 对已正式冻结的AStudio原生启动拒绝，离线重放完整受理/失败及源指纹证明后，按既有evidence-accountability/v1交原检查点评分。turn/SDK身份仍为null、session.verified仍为false，不伪造模型执行、交付或自动分数。未知、额度及在途状态继续拒绝，原契约、权重和运行时锁不变。

`0.10.110` 精确SDK终稿授权同时识别独立的原生严格后缀残缺证明。原短回复、partial和SDK全文均保留；授权逐题绑定执行、原契约、索引与证明SHA，仍使用独立裁判及原Rubric，不能把SDK内容当作已验证的客户端展示或另有交付。无授权或其它缺口继续拒绝，运行时锁不变。

`0.10.109` 为 general-custom70-v6 精确登记四题已审核的取证文件名模式；完整核对原契约、规则源码和数据集 SHA，沿用原检查点、原权重和匹配算法。旧 v5 及其余历史目录不改；旧未评分失败留证后从同一执行另建独立评分。

`0.10.108` 独立核验 Loomy 主模型 HTTP 5xx 的失败证明、一次发送、原 Prompt/High、空结束消息、全部工具终态和原生日志；沿用原 Rubric、权重与独立裁判，不把失败统一计零。

`0.10.107` 修复候选与私有输入的符号链接复制权限：严格按冻结清单设置新链接自身模式，不跟随目标；私有目录在子成员写入后再恢复只读权限。未启用中断答复交接Profile时直接保留原规则与已有修正，不要求该Profile的身份字段；显式启用时继续严格核验。原题、GT、Rubric、权重、规则Worker、聚合、语义裁判和运行时锁不变；不改已有候选或评分，新增attempt使用新发行与原执行。

`0.10.106` 新评分attempt对精确Info001规则源启用论文索引等价表头兼容Profile，完整列名“正式标题”等同于既有“正式题名/论文标题”。不使用子串猜测，不放宽重复或跨字段歧义、论文身份、分类或完整题名匹配，不改分母、公式及权重；旧attempt未登记Profile时保持原规则。已受影响的原作答须另建独立评分，不覆盖旧分。

`0.10.105` 新登记的Office参考补证副本在macOS上使用与候选及GT相同的user-immutable字节保护，防止宿主追加custom.xml元数据导致冻结补证漂移。复制前后仍精确核验SHA；旧漂移原件不恢复、不剥离属性、不放宽验分，另存现场并从相同原执行独立重评。

`0.10.104` 对原任务明示允许参考复核后更新的Info001，按精确注册的原合同、57条修正参考及独立复核摘要冻结`reference_revision_policy`。只更新当前参考集合参数Q，沿用原25分预算、公式、锚点和其他权重；响应须提交57条范围内的唯一匹配台账，机械复算C3a。新数据集`general-custom70-v6`固化同一修正，旧版本及执行原件保留。空分决策说明的`evidence_checked`支持非空文字列表，避免仅因可审计的列表表示锁定协议失败。见[参考修正交接](references/reference-revision.md)。

`0.10.103` 独立rescore保留原证据准入类型、审核回执及全部绑定原件，并在新目录重新核验；包括同回合SDK终稿、原生中断、失败证明和媒体准入。修复新attempt丢失准入载体后误用普通终稿检查或丢失行为证明的问题。原执行、旧Prompt/分数、授权范围、Rubric和权重不改。

`0.10.102` 已受理失败回合可在语义证据冻结前通过`register-execution-supplement`登记同回合原始SDK前段。按原执行/候选SHA、session/cwd、唯一turn和原Prompt字节核验；以原始行为证据纳入raw_trace，不冒充GT、完整轨迹、成功回执或候选交付。缺终态及无返回调用原样保留，原执行记录和Rubric不改。见[SDK前段交接](references/native-execution-supplement.md)。

`0.10.101` 新attempt统一冻结`evidence-accountability/v1`。先区分评测框架/题源问题与已受理后的Harness异常；后者按原检查点评分，被测端未提供交付或行为证明的项不得分，已证实工作保留部分分。失败准入按原生证明核验，不按题号白名单；真实通信失败不再要求完整SDK终态。所有空分须有可操作的逐检查点决策说明。失败评分前读取[统一边界](references/execution-failure-policy.md)，本政策解释后文历史版本中的缺证条款；旧冻结attempt仍按原Profile复放。

`0.10.100` 对已授权、精确绑定契约且完整验证的原生中断回合，交接“正式答复未交付”的事实。零权重取证Worker可导出明确缺失状态及原过程，独立裁判按原Rubric判分。日志末段缺失的通信错误继续保留未判。旧attempt按原冻结Profile重放。

`0.10.99` 新独立裁判入口支持逐条明示授权且精确绑定原执行、原Rubric、原SDK及候选摘要的 AStudio 原生中断。回合、过程与缺失终稿原样保留，证据不足仍留空。入口只接受完整对账的本轮原生回合，无 SDK 终态的通信错误不准入。历史成绩和默认准入不变。

`0.10.98` 仅对显式授权且绑定原执行和原契约的豆包 Info015/018 复验原生轨迹、终稿、全部调用及媒体缺失回执，允许从原工具正文判分。裁判先查询 private/evidence-admission.json，逐项按原 Rubric 区分实际取得的正文、摘要和原图缺失。拦截 HTML 或私网缺失凭据不属于图片内容，不可视为候选观察；若发现原图片内容是必要证据，保留对应项 unresolved，并记录具体依赖。原执行/轨迹 partial、题面、权重和候选保持。

`0.10.97` 对托管对账公开结算表接受已核实的单一 WorkBuddy 自定义属性版本。只接受其完整 SHA，原冻结文件仍可用，旧来源索引配置保持原校验。

`0.10.96` 为采购对账识别带明确备注的匹配订单行和可定位的汇总区段字面合计，沿用原笔数/金额评分组。合同托管对账的省略定位仅从原作答来源索引中标为纳入的记录展开，须用冻结公开结算表的行号、流水号、账户/批次/渠道/币种逐项核对，校验明确省略数量。重复及范围外记录保持原候选声明，无法唯一关联仍拒绝，原候选、原参考和权重保持。

`0.10.95` 支持 `--sdk-final-authorization` 的精确授权评分。仅当唯一缺口为 AStudio 原生回复短于同一回合 SDK 终稿、且原消息/完成事件/标准轨迹通过哈希和身份绑定时，使用标准轨迹中的 SDK 终稿判分。原短回复、执行记录、原轨迹和 partial 标记保留。裁判须先查询 `private/evidence-admission.json`，用其绑定的 transcript 终稿事件作为内容证据。原生短回复用来记录差异，SDK 长回复不证明屏幕实际展示或另有候选交付。原工具过程、候选文件、Rubric 和权重按通常入口评判。

`0.10.94` 登记通用70题v5的冻结身份，延续v4已审核的取证兼容。Info002及Info004使用独立新版私有参考。

`0.10.93` 对精确冻结的 Office025 评分源码识别规范字段名与已知等价展示标签构成的换行表头。原单元格、位置和重复列检查沿用，自动规则与语义裁判从新 attempt 读取完整候选行。沿用原题目、评分权重和风险上限。

`0.10.92` 对独立完整分类汇总之外的明确十列差异汇总保留为补充视图，不当额外对象或核心表替代。原值、行号和未缓存公式检查保持；独立裁判必须完整核对补充内容，截断时回读原件，见 [补充视图](references/cross-currency-supplemental-view.md)。此前修复及历史源码保持，数值算法与权重不变。

`0.10.86` 精确绑定Office015及原v4提取器，仅识别“无单入库”和明确的数量/金额差异订单笔数等同义名称。只读取原单元格，不补值、不改数字规则；“匹配成功”“合计”等含义未定汇总仍走原未决门禁。旧attempt不改，从同执行独立验证修复范围。

`0.10.85` 对精确冻结的Office013另存完整取证Profile，仅扩充UTF8总资源到16MiB；原17000字符分页、单记录保护、实际返回字符数、业务字段及评分算法不变。旧失败不得原地重跑，使用相同执行的新独立评分并按修复范围选择。

`0.10.84` 仅对精确冻结的Office012新增完整取证资源Profile，原JSON字节和全部字段保留，存储上限为单文件1MiB、合计16MiB UTF8字节，超过仍异常；原报告长度门禁、取证路径/分页、安全检查、数值算法和70/30权重不变。旧容量失败保留，从相同执行独立重评，不计能力0。

`0.10.83` 新原生Writer Profile v3精确绑定已发布的60秒冷启动Java源码，修正旧实现指纹未同步导致的准备拒绝；仍要求完整实际编辑保存重开验证。旧v1/v2各自保持原源码指纹与桥接，正文/表格检查、数值算法、语义标准和权重不变。

`0.10.82` 状态映射前按原对象类型/业务编号发现规范化后可达的标记义务，闭合发现/应用上下文；不判定状态或补候选事实，原行、原数值、权重、10000上限及旧v1-v5保持。


`0.10.81` 按精确托管对账源码接纳第N行这一公开等价定位语法，并补齐原规则声明的非数值未知/不适用用语复核；文件/工作表/行号、存在性、相关性及原数值规则保持，旧Profile和失败不追改。


`0.10.80` HR原生time的ISO策略同时覆盖取证导出与规则返回诊断，原数值计算和评分不变；旧v1源码及回执SHA继续复现。


`0.10.79` 动态问题类别改为按对象完整原始行独立复核，固定语义字段保持原v3分组；保留10000上下文上限、原值、原数值比较及全部历史Profile，不替裁判决定等价。


`0.10.78` 修复冻结HR原生时间取证、事件归档等价表头与显式全期汇总，并精确登记v4发布输入LF/CRLF身份；旧Profile和原数值、权重、未知边界保留。


`0.10.77` 原采购汇总的明确未匹配两侧金额加法采用独立计数/金额取证，旧v3及历史评分仍复现原SHA；原数值规则、权重及未知口径失败门禁保持。


`0.10.76` 原生Writer合成自测在冷启动时按单调时钟等待UNO连接最多60秒，继续受Python整体探针时限及精确进程清理保护。修复已实测15.6秒后才开放监听时旧10秒窗口误报环境失败的问题；任务执行时限、候选、规则和语义标准不变，旧失败证据保留。

`0.10.75` 原生SDK助手全文视图增加2.35.19独立协议，严格绑定trace声明及原始SHA；保留2.35.15既有视图字节，冲突Profile拒绝，不改数值规则或语义标准。

`0.10.74` 按精确原源码修复Office010的显式合计行和业务列角色：有行数括注、无业务组合的合计不造空索赔；已追偿（已入账）按已入账金额读取；计入暴露维修成本优先于原始成本。缺编号真实业务行不排除，原金额、重大错误、分母和权重不变。旧修正Profile经SHA锁定历史目录精确复放，新attempt使用最新Profile。有效旧分须独立重评分，不覆盖或择优。

`0.10.73` 保持分段提取的唯一原grade入口，在原入口绑定只读输入根，避免附加包装产生第二个grade定义。新增正式入口校验回归；原规则/权重和历史失败不改。

`0.10.72` 在新attempt中补齐Office010合法COUNTA（零、false、空串公式计非空，物理空白不计）；Office015按明确表头和分段统计域抽取全量、分类、状态子集、优先级及校验值，按原数值/可见性/分母/重大错误规则比较。不把P1子列当全量、不忽略未知数字；状态按冻结公开输入精确筛选，优先级从候选实际明细复算，缺失上游保留不可核验。题源和CLI同步，旧Profile与失败原件不改。

`0.10.71` 将三处题源修复以精确原grader SHA同步到原冻结评分：需结构修复且未通过原等价比较的PDF仅视为候选交付未通过，完整未知版仍须版本复核；Office010支持有预算约束的整列条件聚合并保留1048576行隐式空白；采购证据分片与既有最终JSON采用相同日期策略。与标准CLI共用源码修正，原题面、参考、检查点、分值及历史冻结结果不改写。

`0.10.70` 为原生MOA SDK协议发布逐字保留全部assistant行的独立评分视图及来源SHA/行号审计，供Codex通过catalog/file完整分页核验与tool_calls同条的过程说明。只对已冻结SDK Profile生效；原执行、候选、标准轨迹、规则分、检查点和权重不改写。视图漂移拒绝，旧60题及既有评分attempt保持原行为。

`0.10.69` 支持完整70题参考发行general-custom70-v4，按精确dataset/contract/source延续原69题的读取与适配配置。Info004完整PDF和分页全文由私有GT分发；不改变公开题面、数值规则、权重或能力映射。旧数据锁、目录及历史评分继续使用原身份。

`0.10.68` 固定v3的实际题源修订号并同步最终契约目录。采购双金额矩阵必须有明确订单金额及入库金额列，单金额混合汇总继续走原通用声明读取；两端原冻结工作簿的完整汇总规则已对照验证。此前未用于生产的v3候选发行保留，不覆盖旧60、116-v1或70-v2。

`0.10.67` 支持题源修订集general-custom70-v3：8道Office题的已验证实现修复直接随题源和CLI分发，不重复应用历史运行时替换。Office010沿用同一发现、独立原因复核、原数值规则流程；原生E2E按精确新契约与源码登记，CLI使用配置的独立API裁判，未知/缺证不补零。旧60、116-v1、70-v2源码及manifest保持原摘要；历史评分与原件不重写。

`0.10.66` 初次准备与prepare-rescore统一读取正式rule_review.profile_for注册，避免新定性复核Profile只在部分入口漏挂。新Office010必须同时冻结行级取证和原因复核两项Profile；旧漏挂且Worker/裁判未启动的attempt保留，新attempt重新准备，不能修改旧manifest。

`0.10.65` 采购汇总v3在合计行结束当前矩阵表域，后续口径说明仍交原普通声明读取，避免被误认成重复数值类别。原v1/v2冻结实现不改，不忽略数值声明，不修改业务ID、金额、可见性、分母、限分及80/20。

`0.10.64` 采购对账的新v2取证适配识别“类别／笔数／订单金额合计／入库金额合计”矩阵及“完全匹配”，合计单元格的明确双计数分别交原计数校验。原业务ID不补后缀、不改值，原金额、对象、可见性、限分与80/20不变；v1冻结源码和回执保持原样。

`0.10.63` 新attempt在规则完整结束后保护Office运行副本，避免宿主在取证后追加元数据导致无关调度阻断。历史临时副本仅可由 `scripts/runtime_office_guard.py recover` 严格CWM审计、保留变体并重建精确原post-rule全树哈希后恢复；原候选、组件、回执与成绩字节不改。未知差异或不能重建原哈希时拒绝，不以此跳过漂移门禁。

`0.10.62` 为修订70题Office029/030登记精确绑定的完整取证16MiB总资源Profile，保留原单文件分页、格式安全和全部业务标准。只在新独立attempt启用；旧55000/74000失败与原分页锁定保留，不截断、不替候选补材料、不更改判分权重。

`0.10.61` 对修订70题Office024的新独立attempt识别运输时效、预计总交期、运价有效期的明确表头；显式目的国字段逐个读取横向或下方值，不由运输端点覆盖，也不按国家值正确与否择优。原金额、时间、有效期判断、严重事件限分及60/40保持，原草稿不复用为新评分。

`0.10.60` 对修订70题Office026的新独立attempt明确区分工单分摊值、同表展示的日总量和非生产事件。只有存在明确分摊列才重识别可分摊总量，保留单独旧列行为；日投影不带工单数值或质量异常，事件原行完整交接。原工时/质量公式、业务对象、异常阈值、分母、原封顶和90/10不变，不按数值择优、不改候选。

`0.10.59` 对修订70题Office019的新独立attempt登记完整PRD材料16MiB UTF-8总资源上限，保留原分块、文件安全、全部业务标准及4/96权重。旧72000字符失败和全部原始材料不改；不截断、不过早创建缺证裁判。

`0.10.58` 为修订70题Office018的新独立attempt登记完整业务取证资源Profile：总量上限16MiB UTF-8，保留原18000字符单文件上限、确定性分页、格式安全界限及全部业务判分；超限继续失败，不截断。旧74000字符失败、原件及审计保留，不在旧attempt原地扩大预算。适配审计继续独立侧车，不算候选行为。

`0.10.57` 对修订70题采购对账的精确契约识别“无对应订单入库”类别的明确合并编号表头。编号单元格不拆分、不补值，不泛化到其他类别；原对象、金额、差额、汇总、可见性、分母与80/20不变。旧失败保留，按同一冻结执行新建独立评分。

`0.10.56` 为修订70题Office010的新独立attempt冻结行级取证v2：识别明确等价表头，完整交接原行值和表头；只有候选明示不发起且金额0才按逻辑不发起行处理，0金额本身不通过。原6个不发起组合的原因类别由独立裁判按实际行及明确共享说明复核布尔值，发现阶段不发布临时分；原金额公式、对象、分母、重大错误封顶、87/13及两项语义Rubric不改。旧v1和已冻结结果保持原实现。

`0.10.55` 为修订70题显式登记4题原契约的取证文件通配符，绑定新dataset及contract SHA、相同原规则源码；旧116/v1目录及全部旧SHA不改，不扩大模式、不允许零匹配。

`0.10.54` 新Office001原生Writer v2只在编辑保存重开证据先完成、输入未改、唯一绑定SIGTERM且无残留时接受受管收尾；保留v1和未知退出失败关闭，旧attempt不改。

`0.10.53` 评分交接保护 Office 及 opaque .bin 审计副本，避免宿主水印写入；轨迹漂移诊断包含具体路径，原 SHA 与正常验证门禁不变。


`0.10.52` 支持题源修订集 `general-custom70-v2` 的结构化缺证及逐主张台账。
Info004按照原两个固定单元核对支持、反证与裁判侧不可核定状态；缺证必须null，
只有原文证据能证明的错误才扣内容分。相关段落或准确摘要足够时不强制获取全文。
参考索引、短引文与审核概括均为裁判资料，不计候选检索或核验行为。
新题源已内置等价表达及唯一grade入口修复；历史冻结Profile继续验证v1，不重复改写v2源码。

`0.10.51` 为新Codex评分冻结native-query-reference-transport/v1：只对正式review.query_ids中完全相同的查询引用保序去重，原裁判响应字节、分数、理由、证据和审核布尔值不改。语义audit绑定原响应SHA、有效视图SHA及每处去重数，归档重验重放；未知ID、错类型、未查询证据及缺反例覆盖仍按原门禁拒绝。旧attempt未冻结该Profile时保持原行为，已终态的协议错误必须另建独立rescore，不原地改响应或补分。

`0.10.50` 的Office012表关联v2补齐“记录量：说明＝50条／工单量：说明＝19件”这类明确数量声明的读取。仅接受候选自身的标题数量，不从GT或表行数倒填；未来/目标/预测声明不准入。冻结v1源码和回执仍逐字节重建，新attempt才启用v2，保留原70/30和实际业务错误。

`0.10.49` 为新attempt修复精确冻结来源的评分传输误扣：Office010等价表头与分摊成本优先、Office012主明细/跟进表区分及显式事件附录关联、Office002列表式当前指标与明确预算标签；Data008/011/012/014–016按字段接受已审核的凭证、日期、公开步骤名与归因状态等价表达。Info007按可信完成回合保留完整公开交付，不让后置完成摘要抹去答复；`semantic/request.json.answer_delivery_policy`必须核对，进度/假设/工具结果不算正式交付，后续纠错与未撤回矛盾仍按原Rubric判断。所有变更绑定task/contract/source/dataset，新Profile随manifest冻结并归档复核；不修改原执行、候选、GT、旧attempt、原数值/分母/权重或风险限分。详见[评分传输修复与审计](references/score-fairness-repairs.md)。

`0.10.48` 修复参考补证校验对正式目录evidence_index.entries层级的读取，保留原语义目录和补证格式；新增真实prepare-semantics→query-evidence→record-semantics→finalize→移除runtime→verify-score --archived回归。0.10.47已停止且无正式成绩的失败attempt保留，不改其冻结代码或Prompt；从相同原执行和原score谱系建立新rescore。

`0.10.47` 新增`register-reference-supplement`：仅对获授权的新rescore、在语义请求生成前登记独立参考补证层，绑定原score SHA、任务/执行身份、来源URL/获取时间及全部文件SHA。原题/参考/候选/轨迹/权重不改；补证只供裁判核实事实，不能算作Agent检索、阅读或自验行为。补证清单与文件进入正式证据目录及请求锁，晚补、冲突、链接越界与归档漂移失败关闭；未登记补证的旧attempt保持原行为。

`0.10.46` 的行内距离兼容v2保留原唯一同步grade入口，在原证据导出后将完整适配审计挂入原diagnostics；不创建第二个grade，也不占用原业务证据预算。v1未通过规则入口准入的attempt保留失败原件，使用相同冻结执行建立新评分。

`0.10.45` 仅对精确Office022原契约的新attempt修复Writer行内图片缺省距离导入：在原render函数自行创建的临时副本中补齐缺失distL/distR=0，避免额外0.319cm间距导致五个标志换行。原件、已有显式值、图片尺寸、页边距、字体、正文、一页基准、原编辑检查和34/66权重不变；逐次变化及SHA完整保存在Worker原诊断。旧attempt不启用，其他任务不扩大适配。

`0.10.44` 的语义合分归档校验只重放已冻结响应、输入锁、原函数源码和受管Worker回执，不依赖已剔除的一次性runtime，也不重启Worker。创建新的合分检查仍要求真实runtime；归档中响应/候选/GT/查询或Worker字节漂移继续拒绝。原分数、权重与已冻结回执不改。

`0.10.43` 为新状态复核启用v3侧表索引与选项缓存，不向原候选行插入内部字段，保留原词时逐行返回自身原值；旧v1/v2源码和receipt按冻结Profile原样重建。工单封顶仍仅作用业务总分，前置规则失败且没有Worker结果时可形成原始错误的invalid/null终态，有效分仍强制原policy。原评分、权重和已冻结发行不修改。

`0.10.42` 仅对精确Office024契约的新attempt增加三项明确英文表头的原字段回退：Est. Total incl. goods (USD)、Estimated Delivery (from order)、Rate Validity。原PATTERNS优先，未知/模糊表头不扩大匹配；原公式求值、时间数值、可见性、分母、60/40和既有真实限分全部不变，独立裁判仍重新判断实际决策问题。旧attempt不原地启用。

`0.10.41` 仅对新Office018精确Profile将适配器新增的公开输入兼容审计移到独立受管sidecar，原业务证据74000总字符、18000单文件及原分页保持不变。sidecar作为显式评分端材料完整冻结、可查询、归档重验，冻结contract不修改，不计候选行为。旧v1快照Profile和旧失败字节保持原行为。

`0.10.40` 为精确Office018/029原契约的新attempt修复公开输入快照比较：只接受原版本化数据集已证明的51份LF/CRLF文本身份及7份Office严格CWM属性变体。原件、实际SHA、业务OPC部件、GT、题目、数值函数及原权重不改，独立兼容审计不得计作候选行为。旧attempt与旧Profile仍按原字节验证。

`0.10.39` 在精确原契约的新attempt保留Office026原final_total_cap，按原0.9/0.1合分后仅对业务总分执行一次min封顶，原规则分、语义分与能力项不改，归档验分独立重推。Data014–016原details对象完整保存在raw_result，数值接口只分离已注册布尔诊断。Data010状态复核v2按同表/字段/原词去重并保留全部位置，原10000问题上限不提高、歧义不猜测。Office007只接受原数据集8份受保护公开文本的精确LF/CRLF身份，其他变更仍拒绝。原题、GT、权重及旧冻结attempt保持不变。

`0.10.38` 还为精确登记的原业务+取证双grade结构消歧、errors诊断list分离、公开文本LF/CRLF完整性和工单完整分页资源预算提供新attempt兼容。合同托管原规则声明的逐行状态等价性由独立布尔复核后运行原比较，未知不猜测、不同原词不修成GT事实。仅对精确采购核对原contract/source的新attempt补入“已匹配订单”这一等价汇总标签，原括号限定解析和matched口径、数值、可见性、原分母、金额义务及80/20不变；未知标签/公式继续失败关闭。旧v2抽取实现及已冻结attempt不修改。

`0.10.37` 同时为Office003新attempt冻结公开允许的等价中文表头、显式双日期合计布局和唯一相对来源文件名，并在原六份材料中保全全部单元格/原列/位置/公式与缓存；原数据、比较、分母和权重不改。完整取证采用显式4MiB/16MiB资源上限，不截断。按精确task/contract/source/dataset注册四题声明的取证文件名通配符。仅在evaluator_evidence内展开固定父目录的文件名，收齐全部匹配项；零匹配、原候选预存匹配文件、目录及链接越界仍拒绝。已冻结旧规则产物可用新只读Reader核对原声明，原输入、规则、权重和已有成绩不改；快照、分页查询及archived验分沿用全部真实文件，不造占位材料。

`0.10.36` 为Office001精确原契约冻结原Rubric明确声明的四项连续[0,1]语义分；仍保留C1/C4离散锚点、原权重、引用与反例门禁，record/archived均从原契约重算，旧attempt不改。另按原提交、版本化manifest和冻结ZIP注册三题原文本校验常量纠正：仅已确认的私有参考旧校验值及Office014逐字节LF/CRLF文本身份，原参考、候选、业务值和计分函数不重写，其他漂移继续拒绝。

`0.10.35` 对精确Office001原contract/source SHA绑定的新Codex attempt，先在受管隔离副本发现原规则明确无法抽取的逐任务数值，再由独立裁判逐项查证、填写布尔复核和具体位置。原字段全集、已确定比较、重复一致性、分母、公共数值接口及60/40权重不变；不改用六态重归一/扣分成绩。未知仍阻断数值发布，旧attempt/HR路径保持原字节。

`0.10.34` 对新 trace 中 bound-sdk-completed-turn-projection-status/v1 证明独立重算原 state SHA、唯一原生 SDK 完成事件、会话/turn/Prompt/终稿及标准轨迹绑定，冻结到 trace handoff 并支持 archived 验证。原 running 投影不改写；证明不完整、取消、内容冲突或来源漂移仍拒绝，不将证明当作能力得分。

`0.10.33` 对齐Office001原探针的候选打开失败分支：只有同一原生应用已打开已知好控制文件、却不能把候选打开为原生文档时，才返回原C5的fail/0；连接、控制文件、后续检查、导出、保存重开、超时或收尾故障仍评测异常。上游结构损坏判定不代替该实际打开检查，旧attempt不重写。

`0.10.32` 为Office001新macOS attempt提供显式已验证的原生Writer API编辑探针。先按[本地运行时](references/local-rule-runtime.md)配置独立JDK/固定UNO JAR并真实跑合成文档编辑、保存、重开；只有精确原contract/source和实测runtime marker匹配才启用。原C5正文位置、段落、两份必需表格及逐表单元格编辑条件沿用，原grade数值函数/权重不变；Windows原WPS COM和旧attempt不改。评分端原生PDF、两版全页图、编辑副本及进程回执独立冻结，不冒充候选交付或主动验收。未知原生错误仍评测异常，不补零。新建grader-evidence里的Office副本也做只读字节保护；旧快照不原地修改。

`0.10.31` 为精确契约/规则SHA绑定的四象限PPT、XMind转PPT及库存分析002–004新attempt冻结公开Office输入兼容v2。仅当业务OPC部件与原公开材料逐字节一致、差异限于CWM属性及必要登记时，原哈希判据接受该有审计变体；原权重、分母、公式、候选和原件不改。模板未修改识别同样只在注册的交付路径检查等价模板，不把属性变体当作实际改稿。旧attempt没有新marker时沿用原有效源码，包括旧分页/跨月协议；不原地启用、不改旧分数。完整规则见[本地受管规则运行时](references/local-rule-runtime.md)。

`0.10.30` 提供显式原生 Office 运行环境配置脚本，适用于尚未开始评分的 macOS 专用 runtime。启动器在 Worker 的最小 PATH 下使用绝对 Python/Office 路径，每次调用独立配置字体目录、可写字体缓存和缺省用户配置；保留规则显式提供的 UserInstallation。配置不等于实际渲染验收，须用合成 Office 文件在同一隔离环境执行渲染、编辑重开及中文页面截图验证，详见[本地受管规则运行时](references/local-rule-runtime.md)。不替代原规则明确要求的 Windows WPS COM，不修改旧 runtime 或评分标准。

`0.10.29` 精确注册15道新检索题的独立业务/能力协议v2，保留每题原业务权重、能力m、诊断依赖及原聚合函数。独立裁判完整填写每项证据状态、单独能力分与原函数辅助参数后，先运行 check-aggregation --attempt-root ABS --response NEW_JSON --runtime-python FROZEN_PYTHON；只有受管Worker原函数校验PASS才record-semantics。预检只做结构和算术，结果与原响应SHA绑定、未知保持null；不得普通Python exec grader、代判事实或用数值占位发布分数。旧SPY v1、旧attempt、API及旧60/七维路径保持原契约。


`0.10.28` 对精确 HR 原源码绑定的新 Codex attempt，显式冻结等价来源行定位 Profile：接受“文件.xlsx#工作表!行N”这一公开允许的物理行引用，沿用原存在性、来源相关性、排班必须具体单元格和78/22计分。修复不修改候选，不扩大10,000复核资源上限；仍无法确定的字段/来源继续独立裁判复核。旧 attempt 未启用该 Profile 时有效源码和已锁定复核保持原样。


`0.10.27` 对精确原源码绑定的新采购题 attempt，支持有明确标题的横向汇总、订单总额字段和字面条件 SUMIF/COUNTIF/COUNTIFS。保留原单元格定位、可见性、原差额方向、候选总体因果口径及80/20公式；未知列/条件、重复矩阵类别继续失败关闭。旧 attempt 沿用原 Profile。


`0.10.26` 对原源码及 contract SHA 精确绑定的 SPY/VOO 新 Codex attempt，按题目原有协议分开发布业务与能力有效性。全部6个语义 key 仍须判定并保存在原始组件；响应还须完整填写模板中的 run_validity 和5项 capability_evidence_statuses，均以实际 query_ids、证据和中文理由说明。运行有效性为valid须已无过滤覆盖完整标准轨迹。业务仍按core_accuracy 85、source_binding 15合分；零业务权重能力项缺证不会阻断已有效的业务分。能力缺证保留null、预算45不删项重归一，运行污染/隔离缺证则两类都禁发。原始组件不改写，独立 capability-evaluation.json 保留全部检查点、状态、m预算及来源SHA；标准score.json发布业务视图并引用该文件，verify-score重新推导校验。旧 attempt、其他任务和API路径保持原行为。

启用独立有效性Profile时，以CLI返回的business_semantic_status及最终score.json判断业务有效性；原始semantic-component.json可能因某项能力unresolved而保留evaluation_error。不得修改原始组件或把未知能力补零。所有运行有效性/能力证据查询须在record-semantics前完成，之后只合分和验分，避免漂移已锁定的query-log。

`0.10.25` 为精确绑定原源码的人事工时题加入独立语义复核交接。`prepare-rule-review` 仅在隔离副本收集原规则明确无法决定的字段/来源问题，抑制发现阶段所有临时数值，移除自身临时 runtime，原评分 runtime 保持未执行状态。独立裁判用 `query-rule-review` 分页查询全部问题，按冻结候选/参考判断 passed 布尔值及中文理由，写新的 UTF-8 JSON 并 `record-rule-review`。该命令核对身份、Judge、输入锁、精确范围和实际查询，不接受数值占位或控制器代判。随后裁判用 request.json 中冻结的 runtime_python 运行原数值规则，再完成正常语义评分、合分和 verify-score。原确定性判定、公式、分母和78/22权重不改，未知问题继续失败关闭；回传保留完整复核及 Worker 谱系。旧 attempt 和 API 路径沿用原行为。

复核响应须复制 `rule-review/response-template.json` 的身份、Judge 和 locks。可判定项填写 status=judged、passed（仅 true/false）；证据不足时保留 status=unresolved、passed=null并解释具体缺口。每项都填写中文 reason 和实际返回的 query_ids，不得覆盖模板。不可判定复核会留证 NEEDS_ATTENTION 并阻止数值评分，不能猜测或补零。发现阶段的 Worker result 是空对象，不能作为规则分；其产物不得替代候选或正式评分端证据。完成全部复核后才允许 run-rules，后续证据目录由 prepare-semantics 正式冻结。

`0.10.24` 为精确绑定原源码的采购核对题补充等价的“单号”、订单/入库笔数、匹配笔数、净额等字段名称，并完整分页导出取证；原总体、数值、汇总计分函数、80/20权重及分值锚点不变。未识别的数字主张和未求值公式仍不能补零或跳过。

`0.10.23` 将跨月销售原规则明确返回的 evidence_status 文本按注册的原源码 SHA 分离为诊断元数据，避免把说明文字当数值检查点。Worker 保留完整 raw_result；有效适配策略与原冻结契约分别存证并复核。仅显式声明的 evidence_status 字符串可分离，数值、对象或其他未知字段继续拒绝；规则数值和原总分不改变。

`0.10.22` 的新 AStudio completion 冻结回执显式记录文档追加 LF 的传输 Profile：仅当正式采集文档恰为绑定原生终稿全文加一个 LF 时，规则输入采用原生正文，并记录文档 SHA、原生正文 SHA 和移除的文档后缀。旧回执沿用原行为；其他 Harness、正文/前后空格/CRLF 差异仍拒绝，不修改任何原件。

`0.10.21` 为跨月销售规则提供精确源码绑定的公开 Office 输入兼容：评分包内携带原公开输入字节与 SHA，仅当全部业务 OPC 成员逐字节相同、差异限于 CWM 自定义属性及其登记时接受。原候选、旧 SHA、题面、GT 和权重不改写；变体审计写入评分证据。业务、公式、样式、其他属性或登记变化继续触发原 ReviewRequired。

`0.10.20` 对精确绑定原源码 SHA 的四象限 PPT 和整改溯源评分器启用完整分页取证：每文件 4 MiB、合计 16 MiB 的资源上限替代过小的内置字符门槛。所有正文完整落盘，沿用 query-evidence 分页接口，禁止截断后判分。规则修正回执保留新旧源码 SHA、资源策略及原冻结契约；只对新评分 attempt 生效，旧题面、权重、检查点、分值锚点和评分记录不改写。

对长行 JSON 使用 `query-evidence --mode file --evidence-id ID --file-char-offset 0 --max-chars 16384`；按返回的 `next_file_char_offset` 继续，直到 `has_more=false`。此 offset 按 Unicode 字符计数，保留中文、emoji 和原换行；不得与行级 `--offset` 混用。每页 query_id 都保留在复核引用中，全部契约要求的取证正文读取完整后才能记录语义判定。原有行分页继续兼容。

`0.10.19` 支持显式 bound-qwen-native-utf8-redecode/v1 传输补采：原记录、回执、原始快照与 SHA 均保留；原生身份、候选、执行时间、人工介入及资源值不变，只准许字节分块解码造成的 U+FFFD 替换恢复。新回执以显式 --execution-record task=path 选择，评分再次验证原/新闭包；不重发、不重判旧成绩、不修改题目或权重。

`0.10.18` 为新 attempt 冻结正式采集的终稿、完成回执和证据清单。只有已验证原生终态、原执行记录与证据清单受到采集回执 SHA 绑定、终稿受到证据清单绑定，且终稿与标准转录中最后的助手正文完全一致时，才在规则输入视图追加有来源的 task_complete 收据；原标准转录保持原字节，不合成候选内容。rule-input-completion.json、Worker 请求和规则审计均重新核验，完成收据可按 rule_audit 分页查询；移除 runtime 后仍可验分。旧 attempt 没有该冻结描述时保持原行为，不猜测最后一段计划是终稿，不重评已完成语义分。

`0.10.17` 在 macOS 为新建的评分原件 Office 副本设置用户不可变标志并再次验证原 SHA，保护已冻结的输入字节。新增 `prepare/prepare-rescore --protect-runtime-office-inputs`：仅在审查原规则不会改写这些候选 Office 文件后显式使用，对一次性 runtime 中的候选 Office 输入也设置同一保护；规则生成的取证目录继续可写。运行时副本默认保持原可写行为，非 macOS 不接受该显式保护选项。manifest 分别记录原件和显式 runtime 的保护 Profile；旧 attempt、原规则、权重和宿主变体不修改，清理受管临时目录仍解除自身保护标志。

`0.10.16` 为 WorkBuddy 原生 user-query 包装增加公开上下文交接：仅当归档 runtime binding 与 execution 的 session/request/cwd、Prompt SHA 和唯一问题一致，原生 user 行明确 startsNewUserRequest、绑定同一 request，且目标 AGENTS.md 路径及全文出现在唯一 user_query 之前，才生成可复核的规则输入视图。助手引用、缺少送达记录、错误目录或其他请求不能替代。原始标准转录、执行证据和候选原件不改写；rule-input-context.json 同时绑定 runtime 原件和 JSONL 行 SHA。

`0.10.15` 在 macOS 准备评分时，对从规范容器恢复的运行时 Office GT 副本设置用户不可变标志，避免宿主追加属性使规则完成后的摘要漂移；只保护评分参考副本，不修改候选或原始 GT。运行时不进入回传包；清理受管临时目录时会解除自身设置的标志。其他平台仍按原有容器与权限保护口径，不据此声明 Windows 真机验收。

`0.10.14` 为新 attempt 冻结 `declared-evidence-and-native-context/v1` 规则输入 Profile。标准转录保持原字节；规则视图仅为已验证的终稿增加兼容的 final/end_turn 标记，并可从同 session/turn/cwd 的原生 SDK user 指令消息补入实际送达的公开 AGENTS 上下文。必须同时核验原生加载目录、完整上下文、唯一任务/问题边界及问题前送达记录，不能以文件存在、助手引用或事后消息冒充送达。`rule-input-context.json` 和 Worker 请求随评分保留并重新核验，裁判可查询其规则审计证据。

新 Profile 还冻结契约声明在 `evaluator_evidence/` 下的全部评分端材料，保留原契约的具体 role；候选的 `results/` 交付物不属于该生成范围。参考、候选终稿抽取、公开上下文和诊断属于裁判输入，不能据此奖励候选创建这些文件或完成自检。

零权重且明确声明 `evidence_preparation_only` 的空规则组件可生成说明文字，不增加业务分。已经完成独立语义判定、仅因该理由生成错误而合分失败时，可用 `repair-zero-weight-finalization --source-attempt-root ABS --output-root NEW` 从原冻结组件产生独立、可归档验证的合分修复制品；原 attempt、失败审计与语义决定保持不变，不重跑规则或调用 Judge。

`0.10.13` 将新准备的 Office GT 封装为单成员 `*.gtref.zip` 参考容器，防止宿主把松散参考文件当作生成制品追加属性。`attempt-manifest.json` 的 `private_scoring.storage.files` 明确记录原始 `logical_path`、容器 `stored_path`、原始字节 SHA/大小及容器 SHA/大小。规则运行时仍获得原文件名和原始字节；重评分恢复同一逻辑输入。旧 attempt、原候选、评分 ZIP 和宿主变体均不改写。

语义裁判须先通过 `query-evidence --mode catalog` 查询对应 `private_reference` 容器证据 ID，通过 `--mode file` 查询清单 JSON，再用 `zipfile.ZipFile` 读取唯一的原始成员；二进制 ZIP 不使用 UTF-8 文本查询。Office 解析器使用成员字节的 `io.BytesIO`，或读取已校验的 `runtime/workspace/gt/<logical_path>`。参考容器属于评分材料，不改变候选的原定文件格式或交付位置要求；GT 不能计作候选产物，也不向私有原件目录解压 Office 文件。归档会保留容器和映射，移除 runtime 后仍可严格验分。

`0.10.12` 在记录摘要前将私有 GT 副本设为只读。只读位限制普通文件写入，但不能单独阻止宿主生成新变体；已漂移的旧副本保留，使用新的评分 attempt，不删除宿主属性或修改旧摘要。

`0.10.11` 按冻结契约的 `judge_evidence.required` 收集评分端取证材料。受管 Worker 成功后校验 runtime 的完整 SHA，再把声明目录复制为不可变 `grader-evidence/` 快照，记录原路径、文件 SHA、contract 和 rule audit SHA，并以 `grader_generated_evidence` 类型加入可查询证据索引。它们属于评分端材料，不能计作候选产物或候选自检。缺失、路径越界、链接、候选预占目录和生成后漂移均阻断准入；回传排除一次性 runtime 后仍可 `verify-score --archived`。旧无此声明的契约保持原行为。


`0.10.10` 兼容新旧数据集。旧 Rubric 继续要求组内权重和为 1；新冻结契约以 `semantic_weight_scale` 显式声明分值预算，转换后仍乘原组权重，原 Rubric 不改写。新规则的 `rule_result_adapter` 仅分离声明的诊断对象，Worker 同时保存原始 `raw_result` 和适配后的 `result`。零规则权重的证据准备不产生候选能力分，缺证和运行环境失败继续返回评测异常。Office 第 1 题仅按其已声明的公共数字接口计算规则等权均值。依赖按更新后的 runtime lock 和带哈希 requirements 安装；旧已冻结轮次的运行时不自动替换。

`0.28.0`新增显式受信loopback HTTP CONNECT传输：`collect-research-sources --trusted-http-connect-proxy http://127.0.0.1:7897`。仅支持private policy v1；不带开关的v1/v2仍走原直连实现，v2加开关明确拒绝。每跳校验全部DNS公网结果，以选定IP作为CONNECT目标，保留原URL hostname的Host/SNI及默认TLS校验；`proxy_peer`只表示本地代理，不能称为已观测到源站IP。新bundle/lock/receipt及collector身份与旧direct分离，旧v1封存来源按完整验证后可复用且原GET回执字节/时间不变。不得从系统/环境/候选ledger自动启用代理。见[独立公开来源取证](references/research-sources.md)。


以下为合入分支的历史发行说明；当前默认依赖以 `0.29.0` 的冻结锁为准。

`0.27.1`装配core `0.15.3`，规则依赖目录增加可选`pillow`/`PIL`，允许直接静态导入`from PIL import Image`。实际受管Worker的冻结锁仍须声明`PIL`与安装版本，并通过版本和导入探测；缺包、缺声明或版本不符均为评测异常，不计能力零分。默认安装Profile与requirements不增加Pillow，旧任务和冻结材料不自动改写。详见[本地受管规则运行时](references/local-rule-runtime.md)。

`0.27.0`装配不变的core `0.15.2`。所有受管规则均获得独立的`GENERAL_E2E_RULE_EVIDENCE_DIR`；派生文件按路径、SHA和大小完整保管，进入verify及语义目录/查询，不能借Office/HTML声明才能保存普通规则证据。这份回执只证明保管事实，不证明业务成功。旧版无派生文件索引的普通审计和0.26 Office证据继续兼容，未索引文件、越界或符号链接会失败关闭。

可信private policy v2继续保留DOCX/XLSX原件、part/节点或sheet/cell、公式文本和存储缓存。短引复用可在明确DOCX段落/表行/单元格或XLSX单元格范围内组合冻结原记录，不整文无界拼接。0.26 v2 collector以原字节静态封存，只用于验证其已知SHA绑定的历史来源；当前采集和复用资格使用新实现。v1 collector保持原字节，旧policy、GT和冻结来源包不改。不调用Office、不执行宏/外链、不重算来源公式；旧OLE、宏包、损坏/超限和类型欺骗明确报错。具体字段与边界见[独立公开来源取证](references/research-sources.md)。

`0.25.0`新增显式可重复的`--reuse-sources-from`。仅按精确requested URL复用已完整验证的成功来源attempt；新receipt标明`verified_snapshot_reuse`，原GET时刻和原件/提取回执保持原字节。自包含来源证明胶囊保留旧输入、GT和来源锁，归档不依赖旧绝对路径；胶囊仅用于验证来源谱系，不进入新题语义事实目录。默认继续独立fresh GET，fresh/reuse计数分别输出。

`0.24.0`装配core `0.15.2`，增加显式`scoring_runtime: {research_sources: true}`与`collect-research-sources`。prepare后由可信评分侧独立获取候选实际阅读/引用的公开URL，封存原件、文本投影、HTTP/提取回执和独立补充锁；不修改候选、GT或原attempt manifest。规则通过专用环境路径读同包，语义目录实际纳入来源，正常/归档与rescore保留同一来源链。缺独立供证、获取或提取失败不补零；历史发布身份和正文语义仍须单独核验，不以参考URL池排除合法来源。使用前读[独立公开来源取证](references/research-sources.md)。

`0.23.2`装配core `0.15.2`，数值输入扰动兼容原生ISO日期单元格（OOXML `t=d`）。调用方按工作簿日期系统和业务口径给定新Excel序列值；变体保留样式，使用等价原生数值编码，回执保存原ISO词法值及新值。原文件、公式和其它部件不改；像日期的普通文本仍拒绝。旧冻结helper和历史回执不自动改写。

`0.23.1`装配core `0.15.1`，修复HTML回执跨Python/系统MIME表复核：冻结请求继续绑定实际使用的content_type，源资源清单按路径、大小及SHA比较，不用回放机器的MIME推断改写历史HTTP上下文。实际3.12 Worker与3.11校验的Markdown资源可正常归档；文件增删/字节或请求上下文漂移仍拒绝。

`0.23.0`装配core `0.15.0`，增加显式`scoring_runtime: {html_render: true}`和`bootstrap-html`。受管Worker可用锁定的Node、Playwright core及Chromium，对原HTML和有界公共素材作离线DOM、SVG、Canvas2D及像素观测。派生截图、请求、脚本、回执和运行时身份进入证据与正常/归档核验；旧任务不自动获得浏览器依赖。观测不直接给业务分；未覆盖的合法图形表达保留异常，不能判能力零分。详见[HTML运行时观测](references/html-observation.md)。

`0.22.0`装配core `0.14.0`，增加独立的`prepare_xlsx_numeric_intervention()`/`verify_xlsx_numeric_intervention()`。它可在副本中对普通标量公式或数值中间量做声明式有限数值干预，保留原单元格公式、缓存、类型的完整记录，并纳入连续来源重放。只证明下游依赖，原值及业务角色须先独立核验。原普通字面数值接口和0/1标记接口保持各自限制；共享/数组/元数据形态仍明确报告不支持。详见[标量数值中间量干预](references/office-recalculation.md#标量数值中间量干预)。

`0.21.0`增加扎根于冻结候选/私有GT的连续XLSX变体验证和独立二进制标记干预Profile。归档校验按依赖重放每一层，只有已核验变体可成为后续父源，制品索引顺序不影响合法链。`prepare_xlsx_marker_intervention()`在副本中干预声明的0/1中间标记，保留原公式、缓存与类型的完整单元格记录；原基线和允许干预的业务对象须由任务规则先行核验。普通数值输入API的非公式限制保持。共享/数组/元数据型标记明确报告暂不支持，不自动当作候选零分。详见[连续变体与标记干预](references/office-recalculation.md#连续变体与二进制标记干预)。

`0.20.0`增加显式Word/PPTX双格式渲染锁：`bootstrap-office-render --document-format both`冻结v2锁，共享一个引擎和一份字体清单，两类PDF分别保留原格式的固定导出选项、来源和回执，并共同绑定完整v2锁SHA。新helper的`office_render_lock_formats()`给出实际授权格式；正常与归档核验逐份核对Word结构及PPTX页/内嵌表声明。默认仍为原PPTX v1锁，`docx`仍为原Word v1锁，不自动扩大旧锁或旧私有helper的能力。详见[双格式渲染](references/office-rendering.md#word与pptx共同渲染)。

`0.19.0`增加可归档的XLSX数值输入扰动链：`prepare_xlsx_counterfactual()`只在一次性副本修改已存在的数值输入，保留公式和其余部件；随后由原锁定Office清缓存重算。回执记录冻结源、实际输入单元格/原值/新值、变体与重算产物。正常及归档核验重新对照源包，拒绝未声明的公式/缓存/其它部件变更；归档不要求Office仍存在。任务作者仍须独立计算扰动后的业务真值，不能把“有公式”或导出成功当成模型正确。详见[数值输入扰动](references/office-recalculation.md#数值输入扰动)。

`0.18.0`增加独立DOCX可信渲染Profile：`bootstrap-office-render --document-format docx`冻结Word字体锁，`render_docx_pdf()`在受管Worker内对原字节副本执行Writer PDF导出。回执绑定原Word、声明结构摘要、PDF、引擎、字体和固定选项；正常与归档核验按冻结候选/私有参考重新检查来源。PPTX默认Profile及旧helper保持兼容；两种渲染锁不能混用。Word宏、嵌入对象、外部素材及主动字段超出此离线Profile，明确报错；环境和转换失败不补能力零分。详见[可信Office渲染](references/office-rendering.md)。

`0.17.0`补齐DOCX结构证据：保留原段落/物理单元格定位，增加声明网格、合并区间、重复表头与正文/单元格到脚注和尾注的实际关系链。引用绑定部件SHA和内容定位，缺关系、缺部件、缺注释及外部关系分别标记；不访问外部资源。结构声明不能证明渲染、可编辑性或显示编号，嵌套表拓扑尚不展开。新DOCX引擎为`wildclawbench.docx-text/v1`，旧attempt继续使用冻结入口。详见[原生文件文本证据](references/native-text-evidence.md)。

`0.16.0`增加冻结静态图片证据：完整解码PNG/JPEG/WebP/单帧GIF，保留原始字节与SHA，不做OCR、裁剪或重编码。Codex裁判用`query-evidence --mode image`取得核验后的实际图片路径，再用看图工具检查像素；catalog或路径元数据不能证明已看图。API配置可显式增加冻结`image_input`，三种transport发送带evidence ID的原字节内容块，图片预算与文本字符预算分开。缺图/省略不能充当视觉依据，缺依赖与来源漂移保留异常。归档复核附件原字节及保存的provider请求，不要求解码器存在。使用前读[冻结图片证据](references/image-evidence.md)。

`0.15.0`增加PPTX内嵌XLSX的可归档重算链：提取回执绑定冻结PPTX、部件名及原始工作簿SHA，随后清缓存重算的输入可追溯到该部件；原始副本、派生文件与两层回执都保留。归档复核重新比对包内原字节，不要求引擎存在。规则依赖目录新增可选pdfplumber/pypdf，实际Worker锁必须声明并通过版本/导入探测；默认3.11安装Profile不因此自动包含它们。详见[内嵌表格重算](references/office-recalculation.md#内嵌表格重算)。

`0.14.0`增加PPTX可信PDF渲染：任务声明`scoring_runtime: {office: true, office_render: true}`，通过`bootstrap-office-render`冻结独立的Office/字体锁，含明确字体文件及目录成员。Worker在一次性副本上运行固定PDF导出，保留源PPTX、PDF、字体清单与导出选项的绑定；语义证据和归档校验接收派生PDF及回执。缺锁、字体漂移或引擎失败保持评测异常；缺交付由原任务规则判断。PDF转换本身不证明字号、遮挡、图表语义或目标应用可编辑性。使用前读[可信PPTX渲染](references/office-rendering.md)。

`0.13.0`增加PPTX原生文本证据：按presentation关系顺序读取幻灯片、分组文本、原生表格、独立标记的备注、图表存储缓存及嵌入XLSX单元格。图表缓存和嵌入表格保留各自值、定位和SHA，不假定二者一致；外部数据关系不跟随。独立裁判查询、API输入及legacy Workspace证据共用该离线提取器。显式字号只作为原始结构记录，不证明继承后的字号、文字溢出或可编辑应用行为。使用前读[原生文件文本证据](references/native-text-evidence.md)；PPTX版式及图像仍需单独渲染/视觉证据。

`0.12.0`增加显式Office评分运行时：任务声明`scoring_runtime: {office: true}`时，先冻结可信LibreOffice的绝对路径、版本与可执行文件SHA，再由受管Worker重算一次性XLSX副本。所有公式缓存先清空，原件保持不变，派生文件与回执进入语义证据及归档核验。缺引擎、漂移或重算失败不补候选零分；漏交文件仍按任务契约计分。使用前读[可信Office重算](references/office-recalculation.md)。文本投影本身仍不计算公式。

`0.11.0`增加DOCX、XLSX、文本PDF的冻结文本证据投影。`query-evidence --mode file`对这些文件按原生记录分页，保留段落、表格单元格、工作表地址或PDF页定位，并记录原文件SHA、投影SHA及提取边界；API Judge同样接收正文/单元格内容。该能力不解释图片/图表、不重算公式，也不证明原生应用可用性。PDF须在评分CLI解释器环境具备pypdf，缺依赖会显式阻断，不按候选零分处理。使用前读[原生文件文本证据](references/native-text-evidence.md)。历史attempt继续使用原冻结入口，不用新投影改写旧证据。

`0.10.9` 随Skill分发[离线页面观察脚本与协议](references/offline-browser-validation.md)。新版编排在HTML候选评分前验证公共浏览器runtime并冻结judge-environment.json；独立裁判使用禁网字节观察及真实截图验证原Rubric，不依赖被URL策略拒绝的file导航，不绕过安全策略，不把环境故障变成候选能力分。评分core、Worker、原规则及证据政策未改变。

正式语义评分使用独立项目中的独立单题聊天，不能用控制会话或协作子代理替代。纯 automated 任务继续由受管规则 Worker 评分。

新编排的 v6 Prompt 冻结 Python 绝对路径、版本与制品 SHA，并给出 `score_cli_argv_prefix` 和 `skill-metadata.json` 的绝对路径及 SHA。实际命令必须使用该 argv 前缀（含 `-X utf8`），不依赖 python/python3 别名。独立分发包直接核验这份元数据的 name/version/implementation_status，无需导入仓库模块；下面的模块能力命令仅用于仓库开发环境。

语义响应使用文件编辑工具写为新的 UTF-8 JSON 文件。临时 Python 脚本须先保存为 UTF-8 文件并声明 `# coding: utf-8`，使用冻结解释器运行；不得直接执行含中文源码的 stdin/heredoc。所有文本读写显式指定 UTF-8，CLI 的 JSON 标准输出和错误输出也固定 UTF-8。旧冻结 attempt 和 Prompt 按原版本复核，不改写历史结果。

已按精确冻结契约审核同事请假私信、品牌命名方向两题的纯回复评分输入，见 `references/reviewed-fast-output-evidence-audit.json`。这些 Profile 可使用已绑定最终回复和候选保留可选工具轨迹 partial；安全安装脚本题需要完整执行轨迹证明未发生行为，未加入该例外。

新轮次的 prepare 必须将该题完整 trace 包复制到评分 attempt 的 trace/，包括标准 transcript、trace-index、原始日志与绑定证据。attempt-manifest.trace_bundle 锁定 SHA，verify 每次核验；private/transcript.jsonl 必须与交接的标准轨迹一致。新 CLI 缺少 trace-index 时拒绝，只有旧冻结证据显式 --legacy-transcript-only 或经审核的失败产物契约可按旧口径处理。

语义证据目录包含 raw_trace 与 trace_index，按 catalog/file 分页核验原始会话。不要仅以桌面投影缺少某条工具事件断言没有调用。后补轨迹不得冒充旧裁判已经读取；重评分创建新 attempt，复制并复核完整 trace 包。

完成后归档不需要保留 runtime。`verify-score --archived` 仍校验冻结候选、评分、原件和回执 SHA，并按当前规则复核审核证据内容；历史策略标识保持原回执值。正常评分继续强制 runtime 与当前策略版本。

在独立评分工作空间中完成单题规则分、语义分、合分和评分审计。

新 Codex 评分 attempt 默认模型和推理档位为 `gpt-6.1-sol/high`，显式配置优先；已有 attempt 和 API Judge 的冻结身份保持原样。

## 当前能力门禁

先运行：

```bash
python3 -m eval_general_e2e skills --name score-general-e2e --json
```

当前 `0.10.8/operational` 已提供不依赖 Docker 的私有评分目录、本地受管规则 Worker、`codex-agent-judge-v1` 证据查询，以及 `api-judge-v1` 的 Anthropic Messages、OpenAI Chat Completions、OpenAI Responses 三种 transport、重试与独立审计；两类语义结果均经过结构化校验、中文理由门禁、合分审计和 `verify-score`。自动规则组件会为每个检查点记录中文分值解释，并绑定冻结规则源码、候选清单、轨迹与 Worker 原始返回键值。终态评分可复用冻结候选创建独立重评分 attempt；题目 `timeout_seconds` 与控制线程 deadline 不进入能力评分 Rubric。G4-03 已完成固定 `gpt-6-astra/high` 的三题真实 Codex 语义评分并纳入五题闭环；该生产状态不表示 Windows 或其他 Harness 已验收。

评分 Prompt 必须冻结并显式给出本 Skill 根、入口、版本和入口 SHA；不得从项目或仓库中的同名 Skill 猜测入口。普通生产运行的 manifest 不含 validation 标记；显式验收运行仍要求 Prompt 的 acceptance ID 与 `attempt-manifest.json` 完全相同。两种模式都不得省略证据查询、反例检查、合分或 `verify-score`。

## 责任边界

`0.10.8` 在契约评分准入前核验 AstronStudio HTTP 402 `astron_points_exhausted` 的原生失败证明、原记录/状态/候选/Prompt SHA、完整会话身份及错误绑定。核验通过返回独立阻断错误 `EXECUTION_EXTERNAL_QUOTA_EXHAUSTED`，停止评测等待人工恢复和明确恢复指令；不得进入普通 `EXECUTION_NOT_SCORABLE → UNSCORED` 继续路径，不记能力零分、不创建 Judge、不自动重发。证明损坏继续返回 `EXTERNAL_QUOTA_EVIDENCE_INVALID` 并停止。其他原生失败仍走原审核契约；历史候选、评分、回执和冻结发行保持不变。

展示映射派生准入通过 scripts/moa_presentation_admission.py 重算；只允许 unmapped-native-message-block 与可选资源覆盖缺口，完整核验原SDK/媒体及全部未知块。原partial不改为complete，任何其它缺口继续使用原有严格准入。

partial 执行证据必须显式列出缺失项，空列表不得按 standard 准入。`native-tool-capture-incomplete` 仅能由已经验证的 Workspace-only automated 规则按 `automated-workspace-only/v1` 使用；不得因此放行 hybrid、llm_judge 或消费轨迹的自动规则。身份、候选稳定性、原始文件和 SHA 门禁保持有效；旧冻结评分 attempt 不重写。

`0.10.1` 支持两类显式证据政策。`references/reviewed-evidence-policy.json`按冻结契约SHA审核输出型任务所需证据，允许非必需工具轨迹缺口，仍核验原生会话、Prompt、原始trajectory、最终回复及候选。`references/reviewed-failure-evidence-policy.json`只为已审核的输出契约准入有原生失败证明的`candidate_error`；证明绑定原记录、状态、候选、Prompt和文件SHA，不写死某次运行ID。采集器不决定分数，缺产物仍由原规则和Judge判断。保护确认阻断、未知发送和基础设施错误不进入这个原生失败评分准入分支。

原有自动规则准入仍保留：纯 automated 规则的 `grade(**kwargs)` 仅以常量键 `workspace_path` 读取输入、无动态/转交参数、无轨迹或回复引用时，可接受带绑定原始证据的 partial 工具轨迹。候选及原始/标准轨迹SHA必须有效，回执不改成complete。除此推断分支外，hybrid/llm_judge只有命中上述审核政策且通过独立证据核验时才准入。读取缺失轨迹的规则、未知参数形式和缺身份/候选仍拒绝。

`0.8.4` 对冻结 Prompt 明确映射 `/tmp_workspace → ./workspace`、且候选仅在嵌套 `workspace/results/` 产出文件的任务，按已核验的 Prompt SHA 将该目录作为规则 Worker 的逻辑 `/tmp_workspace`。候选原件不改动；attempt manifest、规则审计和语义请求均记录实际路径。若根目录与嵌套目录同时有结果，直接拒绝路径歧义。语义裁判须按 [Codex 语义评分协议](references/codex-agent-judge.md)引用原始路径并评价内容，不因已证明的映射多出一层目录而扣交付位置分。

`0.10.1` 仅对第 58 题已冻结且 SHA 精确匹配的旧规则应用经审核的缺失 `recipient_id` 修正。Worker 请求使用修正源码，原 contract 保持不可变；独立修正记录、规则审计、检查点证据和标准评分均绑定原始与实际执行源码 SHA，`verify-score` 逐项复核。其他任务或源码 SHA 不匹配时不应用修正。

- 输入：单题评分工作空间、冻结候选/轨迹和裁判配置。
- 输出：自动规则分、语义分、证据引用、评分审计和标准 `score.json`。
- 保持任务原规则、rubric、权重和分值锚点。按`evidence-accountability/v1`区分被测端未证明满足检查点与评测侧缺证；只有评测侧/题源问题或确实无法归属的缺口保留未判定，并附详细决策请求。
- 语义判断必须引用可定位证据，长轨迹可分页回查，不能只用截断摘要替代原文；每个 Rubric 检查点的理由必须用中文说明为何采用当前分值锚点，满分、零分、部分分和未判定都不能省略。
- 不创建下一题任务，不重跑被测 Harness，不聚合跨题结果。

候选没有生成预期产物、产物为空或内容错误时，按冻结rubric和可定位证据逐项给零分或部分分；不能只因被测端没有交付、行为证明或轨迹而整题留空。评测侧或题源问题按统一边界先修复，确实无法决定时列明逐检查点问题交用户决策。不得补造产物、修改候选、让控制器代判或重跑Harness。若出现`Selected model is at capacity. Please try a different model.`，保留当前评分task；Codex自身在同一任务内最多重试5次，外层不得创建替代会话或切换模型。

## timeout_seconds 与评分边界

任务或执行配置中的 `timeout_seconds` 是运行时/编排参数，不是评分 Rubric。除非任务 Rubric 明确把时长作为可观察产出，否则不得因为超过该时长直接扣分、补零或把能力分改成 `0.0`；评分只依据冻结候选、轨迹和 Rubric 证据。执行确实超时且无法确认终态、候选或必要证据时，按评测异常/未评分处理，仍不能冒充能力零分。

评分控制器的 thread deadline 同样属于运行安全边界，与题目评分标准分离。若线程最终已确认 `COMPLETED` 且冻结 `score.json` 通过 `verify-score`，控制任务可在保留迟到审计的前提下显式执行 late-completion recovery；未知终态、证据缺失或 `verify-score` 失败时禁止恢复。

## 已交付能力与边界

需要开发、校验或接入评分core时，读取[评分core接口](references/grading-core.md)。四个主要评分API及原生文本提取辅助API用于确定性契约验证和受管backend接入；`run_rules()`不会自行执行不可信规则，`evaluate_semantics()`也不会自行调用模型。

需要准备、复核或执行本地规则时，读取[本地受管规则运行时](references/local-rule-runtime.md)，使用 `scripts/score_general_e2e.py`。该入口强制候选原件只读、一次性 runtime 副本、GT 后置、真实本机 workspace 路径、冻结 transcript、专用虚拟环境、环境白名单、超时、独立进程组和进程树清理；不得要求 Docker。规则 v2 逐项理由是确定性分值锚点解释，业务判定依据来自随项落盘的可复算证据，不得调用模型替自动规则补写或改判。

在控制 Harness 的独立评分会话中执行默认语义协议时，读取[Codex 语义评分协议](references/codex-agent-judge.md)。必须先生成冻结证据目录，再通过 `query-evidence` 分页回查；逐项结果只能引用已查询的 evidence ID，并声明已检查支持证据和反例。声称“未发生”时必须用无过滤分页覆盖完整 transcript。缺证据保留 `unresolved`；导入后由 core 校验分值锚点、引用、Judge 身份和请求锁，再合成标准 `score.json`。`verify-score` 会重新校验来源锁并从冻结组件重算标准分，不只比对结果文件自带的哈希。

显式选择 API 后端时，读取 [API Judge 评分协议](references/api-judge.md)。使用 `prepare --api-runtime-config ...` 冻结 provider、endpoint、模型、输入/输出预算、timeout、重试与凭据环境变量名；凭据值只能由运行环境注入。`run-api-score` 可恢复地完成规则、语义请求、合分和校验，API 最终失败形成合法 `evaluation_error / total_score=null`，不会补零、切换模型或回退到 Codex。

需要对有效分或合法评测异常重新评分时，读取[独立重评分 attempt](references/rescore.md)。重评分只复制冻结候选与评分输入，重建干净 runtime，并显式冻结新的 Judge 配置；不得复用 attempt ID 或修改源评分目录。

G4-03 的五题验收与 G3-05 的真实 API Judge smoke 已完成双后端准入。后续 Windows、60 题全量和裁判校准仍按各自验收项独立留证，不能由本状态自动推导。
