# QwenWork / DoubaoWork Windows 沙箱执行

两个客户端接入端到端**执行**阶段，支持通用真实工作与自建 Web 场景。评分仍使用原有 API、Harness CLI 或已适配的桌面评分客户端；Web 评分继续遵循已有的桌面评分限制。

## 配置与账号

| 客户端 | Harness / wgui product | 当前模板 | 已开放模型选项 | 推理选项 |
| --- | --- | --- | --- | --- |
| QwenWork | `qwenwork` | `winarena-pc-20261130-a` | 标准、高级、Qwen3.8-Max | 使用产品档位，独立推理选项不适用 |
| DoubaoWork | `doubaowork` | `winarena-pc-20261125-a`（暂禁用） | 自动、豆包 2.1 Lite、豆包 2.1 Pro | 保持默认、low、medium、high |

模型选项来自模板控制器的原生菜单契约。账号订阅、积分及实际菜单可用性在运行中核验；不会把不可用选项回退为其它模型。

默认能力清单位于 `src/e2e/builtin_windows_office.json`，可用于模板能力导入。部署使用外部 `WCB_E2E_CAPABILITIES_FILE` 时，需要将两个 profile 合并到现有清单。模板可以继续通过平台的「镜像与模板 → AgentCube 模板」管理。

登录态来自母盘。执行器不会读取或注入 Mac 上的 QwenWork / DoubaoWork 登录文件，也不会运行 AStudio 专用的账号或安装替换。新沙箱必须已经登录并具备执行权限；仅安装客户端不代表登录可用。

### 实机验证与未完成项（2026-11-30）

QwenWork 已在本地平台完成通用真实工作3题与Web3题执行（各三并发），原生轨迹、Token、任务耗时和执行导出已核验，六个执行沙箱均查询确认回收。通用三题均有有效评分，平台报告已验证资源指标。Web三题的AStudio评分因原生截图取证契约未满足而异常，未计能力分，完整Web评分验收仍未完成。按用户要求不使用ChatGPT沙箱评分，相关复核组已取消并确认回收。详见[逐题验收记录](../validation/qwenwork-integration-20261130.md)。

QwenWork 的新模板能力绑定 `WindowsAgentArena@3154a9119c022c7e0a050e2234df91b59d2229e3`。实机共享 guest 与该修订的驱动摘要相同：`142430d9f7e0eb7c50a837e3d5659f93337005bd9ad606b0546151cc220da8d0`。旧 `qwenwork-winarena-pc-20261125-a` 能力条目继续保留；显式指定旧模板的冻结配置不会被默认模板更新改写。

DoubaoWork 2.36.15 的多个独立 Windows 实例继承了相同的原生设备标识。隔离探针确认 AgentCube 端点、共享盘及 Windows 本地文件系统彼此独立，但真实评测观察到工具结果和产物串线。重复设备标识是当前重点嫌疑，仍需独立注册后的对照验证，不能仅凭本地文件系统隔离宣称并发可用。

无题面探针在保留账号资料的情况下尝试独立设备初始化，客户端原生日志返回 `DeviceRegisterSDK failed`，新设备编号为空。此探索仅发生在可销毁探针中，没有修改母盘或随代码自动执行。需要由客户端/模板侧解决每个克隆实例的原生设备注册后，再进行三并发工具隔离探针和全新真实批次验收。

`src/e2e/doubao_device.py` 在发题前保存脱敏设备摘要，拒绝已确认重复的母盘标识（`DOUBAOWORK_TEMPLATE_DEVICE_CLONED`）或缺失的原生注册（`DOUBAOWORK_DEVICE_REGISTRATION_MISSING`）。未知摘要不等于已证明隔离；新模板仍须实测多实例独立注册和工具路由。不会通过写入任意设备编号绕过注册，也不会导出包含密钥的 `Local State`。平台在没有管理员显式策略时默认关闭 DoubaoWork；本地开关也已关闭，既有验证批次标记作废，不用于评分或正式报告。MaaS源码同步基线、已证实的MAC/设备缓存复用以及原生注册失败的边界见[设备分析](doubao-clone-device-analysis.md)。

逻辑工作区仍为 `/tmp_workspace`，Windows 映射由现有工作区层负责，输入包不包含私有 GT。

## 当前母盘的兼容层

`src/e2e/doubao_runtime.py` 为本次实测的控制器版本提供固定摘要的兼容适配，只修改当前评测沙箱中的共享 guest 源码副本，不修改外部源码 checkout 或母盘：

- 显式设置推理档，并重新展开原生子菜单读回；再次核对模型未被菜单操作切换。
- 保持冻结 Prompt，移除旧驱动无条件附加的“不要生成文档文件”。
- 在编辑器完整复制回读通过后恢复剪贴板，保留发送内容和回读摘要。
- 从原生文档 URL 捕获本次发送对应的会话 ID，排除其它同步会话。
- 用当前会话的原生完成计时及静默后的原生终态确认收口，避免历史后台任务的 UI 状态阻塞已完成回复。

适配前核验原始驱动和 UI 文件 SHA；未知版本会在发题前明确失败。原始文件、适配后文件及摘要回执保存在执行元数据中。控制器升级后应更新对应契约与回归，不能仅沿用旧模板名称。

## 轨迹、资源与导出

`src/e2e/product_driver.py` 负责按当前控制器绑定的会话采集原生文件；`agentcube-product-binding.mjs` 负责执行时与冻结评分材料中的相同回放校验。采集只进入浏览器 profile 的 `.sessions`，不会递归读取更新目录或 Python 运行时缓存。失败时无法确认会话身份则不导出其它会话的原始内容。

| 数据 | QwenWork | DoubaoWork |
| --- | --- | --- |
| 原始轨迹 | 绑定活跃分支和完整用户输入 | 绑定原生页面会话及对应 SDK 轨迹 |
| 工具调用 | 唯一调用 ID 与结果配对 | 同左 |
| Token | 请求 ID 绑定 session segments，并与 `turn.finished` 对账 | 不可用，保存为 `null / unavailable` |
| Agent 耗时 | 原生用户输入至终态时间戳 | 捕获成功时使用当前会话原生完成计时 |
| 流程耗时 | 沿用框架流程观测 | 控制器同钟 accepted/finished 与框架流程观测 |

不使用合成 ATIF 时间戳计算真实耗时，不从积分、字数或轨迹长度估算 Token。缺失值不会补零。计时来源保存在每个指标的 `basis` 中。

正常执行沿用已有的不可变封存、备份、恢复、评分上下文、版本历史、导出和报告流程。主要文件包括：

- `metadata/run-request.json`、`metadata/controller-capabilities.json`、`metadata/installed-client.json`
- `metadata/doubaowork-runtime.json` 及兼容层文件
- `metadata/native-binding.json`、`trace/trace-index.json`、`trace/transcript.jsonl`、`trace/raw/`
- `resource-metrics.json`、`final-response.md` 与执行原件备份

## 回归

核心用例位于 `tests/e2e/test_windows_office_products.py`，覆盖会话隔离、题面完整回读、推理档读回、Token 对账、缺失值、原生时间口径，以及 General/Web 冻结评分材料交接。平台对应回归位于 `tests/test_e2e_capabilities.py`，确认两个客户端只开放执行能力，未增加桌面评分后端。

实机验收记录与批次结果另行保存；模拟回放通过不能替代登录后的真实发题、采集、评分和报告验收。
