# DoubaoWork 克隆实例设备注册分析（2026-11-30）

本次只同步并分析 MaaS 源码，没有修改外部业务代码、母盘或共享镜像。详尽实机原件由本地集成验收控制目录保存；下列源码版本不代表 AgentCube 服务端部署版本。

| 仓库 | 分析基线 |
| --- | --- |
| AgentCube / feature_ifly | `3cadd8e0dc1531a5cbf035f8239de4086673987f` |
| WindowsAgentArena / main | `3154a9119c022c7e0a050e2234df91b59d2229e3` |
| waa-agentcube / master | `e6a8c1b7a67fafa5b54d2c4f8bef46d3b6e43146` |

## 已证实的现象

- 20261130 模板重新登录了 QwenWork，DoubaoWork 仍为 2.36.15，原生设备缓存与旧模板相同。
- 两个独立实例 `/storage/windows.mac` 的 SHA256 相同：`c6ad623e01b4c6968857b96967a42e8db516b731221b242f56251740e6dfbd02`。这是种子文件的直接实证；尚未直接读取两个 guest 最终网卡 MAC，不能排除未观测的运行参数覆盖。
- 保留账号、仅清除派生探针中的设备缓存后，原生 DeviceRegisterSDK 返回 `success: 0` 和空设备编号。简单清缓存不足以解决注册。
- AgentCube 端点、共享盘及 Windows 文件系统独立，但之前真实题目出现工具结果或产物归属异常；这些旧批次已作废，不能用来评分或报告能力。

## 问题分层

WAA 的实际 AIO 启动链为 `entry_trial.sh → trial_supervisor → start_vm.sh → Dockur /run/entry.sh`。在上述 WAA 修订中：

- `src/win-arena-container/wgui/controller/vm/trial_supervisor.py` 的 `META_FILES` 与 `prepare_storage()` 原样复制母盘的 `windows.mac`。
- `src/win-arena-container/fix_az_network.sh` 优先读取已有 MAC 文件，仅在文件不存在且没有环境覆盖时按 hostname 生成。
- `Dockerfile-WinArena-Aio` 同时打包黄金盘和元数据；创建 overlay 只隔离后续写入，不会自动重建盘内 Windows 或客户端设备身份。
- waa-agentcube 模板把 Pod UID 注入 `TRIAL_ID`，但现有初始化没有将它用于产品设备身份。

AgentCube 的 `pkg/workloadmanager/workload_builder.go::resolveSessionID()` 已为会话生成独立 ID。平台会话 ID、Pod UID 和产品服务端登记的 device_id 是不同身份；重复 MAC 本身也不能证明跨 Pod 网络碰撞。

Doubao SDK 的 `aha/components/device_service/device_service.cc` 不在上述三个源码仓库中。当前没有 SDK 请求域名、HTTP/TLS 结果或业务错误码，因此不能断言 MAC 重复就是注册失败的唯一原因，也不能归因为某个 AgentCube 路由实现。

## 建议修复与验收

1. 在 WAA VM 首次启动前按 `TRIAL_ID` 生成并持久化独立 MAC，检查实际 Dockur 路径的 VM UUID/磁盘序列号；不同实例不同，同实例重启稳定。
2. 通过客户端支持的原生初始化流程取得非空、实例间互异的服务端设备编号，保留登录资料与加密密钥。不要任意伪造编号，不对已登录母盘进行全量 SID/DPAPI/Profile 重置。
3. 捕获一次干净注册的 DNS、TCP/TLS、代理和业务错误，确定网络限制、设备约束或 SDK 失败的具体原因。必要时由客户端维护方确认注册契约。
4. 构建新版本镜像/模板，完成三实例随机标记工具任务，验证轨迹、工具结果和产物均归属正确后，再开放真实评测。串行可用不能替代三并发验收。

评测框架保留 `DOUBAOWORK_TEMPLATE_DEVICE_CLONED` 与 `DOUBAOWORK_DEVICE_REGISTRATION_MISSING` 发题保护；未知摘要也不代表隔离通过。平台默认不开放 DoubaoWork，显式管理员策略仍可控制诊断入口，历史冻结配置不改写。

与设备注册分开，AgentCube 当前源码允许客户端预先提供 sessionId。后续可先持久化 ID 再创建，改善创建响应超时后的追踪；需核对实际部署及重复请求语义，不能直接当作幂等保证。此前没有返回 ID 的创建超时仍需平台侧核对，不能依据 TTL 宣称资源已释放。
