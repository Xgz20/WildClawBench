---
name: integrate-windows-harness
description: 为 AgentCube 或 WindowsAgentArena 制作执行或评分沙箱的 Windows 母盘与模板，或接入新的 Windows 桌面 Harness。支持单产品 AIO 登记、成对生成模板 YAML 与能力 JSON、补齐已有台账及冷启动验收。已有 Harness 的单题或批量运行使用 execute-sandbox-e2e。
---

# Windows Harness 母盘与 wgui 接入

以用户指定的客户端和沙箱用途为目标。交付覆盖其请求的母盘、wgui 代码和分层验收回执。用户只要求方案、母盘或驱动时，沿所需阶段实施。

## 确定输入和实际基线

- 先区分发布类型。遇到 `waa.release.v1`、产品差分盘或 `windows-YYYYMMDD-<product>`，按[单产品执行流程](references/agentcube-validation.md#单产品执行模板)在 `templates/execution/<product>/` 同时产出 YAML 和同名能力 JSON。新增普通单产品评分记录放 `templates/score/<product>/`。已有平台专用和历史模板保留原路径，不能根据客户端名把两类模板混用。
- 确认产品名、运行形态和模式，以及评测用的模型或档位。安装包、版本、支持的 Windows 架构和认证方式优先从已批准制品及产品资料中核实。目标客户端名称是开展调查的起点。
- 对接 AgentCube 或 wgui 时，先读本机 `~/Tool/AStudioEval/context/source-map.md`，再读评测框架的 `docs/guides/agentcube-source-navigation.md`。从用户指定的基线模板或当前维护方配置查到实际命名空间、镜像 digest、WAA 修订和构建主机。源码地图用于定位代码。
- 公司 AgentCube 默认内网入口为 `http://cyxh-agent-prod.maas.private`，用于核对基线、注册模板和拉起验证会话。用户指定其他环境时，以该环境的实际入口为准。
- 制作 AStudio 评测平台的母盘或模板时，先确定是用例执行还是沙箱评分，按用途选取[制作根目录](references/golden-image.md#astudio-评测沙箱制作环境)。平台自制模板按[专用模板命名规则](references/agentcube-validation.md#astudio-评测模板命名)使用客户端名和 `exec` 或 `score` 段，在 `waa-agentcube` 的 `master` 分支维护。新执行和评分模板统一从 WindowsAgentArena 的远程 `main` 冻结完整提交。个人迭代分支 `feature/astudio-eval-platform` 的变更先合入 `main`，发布前核对目标提交已到达远端。历史模板保留原分支、提交和镜像摘要。
- 平台新制执行模板按[执行模板调度与探针继承](references/agentcube-validation.md#执行模板调度与探针继承)核验完整 CR。默认沿用 `winarena-pc-20261212-c` 的 `onlytest=true` 节点强制亲和性、`NoSchedule` 容忍项和启动探针，逐项比较待提交配置和冷启动实例。AStudio 专用执行模板必须包含 `891c096` 的控制器能力，并在全新实例中验证已登录且能直接发题。
- **评分母盘只保留目标评分 Harness**。AStudio 和 ChatGPT 桌面端各用独立母盘和模板，共用评分工具清单。新制、派生或复用评分母盘时，按[评分母盘的客户端与工具](references/golden-image.md#评分母盘的客户端与工具)核验盘内安装和工具来源。平台新制执行母盘按单客户端拆分。复用已有共享模板时，保留原目录和已验证的多客户端能力。
- 根据目标找到官方或公司已批准的安装源、产品认证入口和一个可验证的最小任务。只有缺失信息会阻止当前阶段时才询问，例如无法读取基线、必须由用户操作 SSO，或尚无可用的运行时凭据配置。回复中使用脱敏证据。

## 选择实施阶段

制作含 AStudio 的产品盘时，按[封盘与换号验收](references/golden-image.md#astudio-封盘与换号验收)检查应用和数据库锁。登记后分别记录预置登录态和换号冷验结果。

1. **母盘可行性和制作**。从基线只读派生工作盘，在 Windows 交互用户下验证目标客户端。固化后以全新实例复验安装状态、启动行为和 wgui 健康。读取 [母盘制作](references/golden-image.md)。
2. **wgui 接入**。在 Windows 实机或验证 VM 观察产品 UI 和原生轨迹，沿已安装客户端实现可验证的配置、工作区绑定、发题、终态与采集。按目标 checkout 的契约接通正常命令入口。读取 [wgui 适配与实机验证](references/wgui-adapter.md)。
3. **镜像、模板和平台**。按用户授权的环境发布镜像和新模板。给 AStudio 评测平台制作执行或评分模板时，同步生成与模板 YAML 同级的 `<模板名称>-capabilities.json`，按[能力清单规则](references/agentcube-validation.md#随模板交付能力清单)核对。验收模板可用性时，用准确的模板名和命名空间创建会话，并查询同一会话确认沙箱状态为 `running`。若请求评测平台接入，另外验证平台的 Harness 能力、执行器、模板绑定、单题封存和回收。读取 [发布和验收](references/agentcube-validation.md)。批次执行可调用已提供的 `execute-sandbox-e2e`。

源码变更优先使用独立工作树和功能分支。历史批次按其冻结执行器和镜像身份读取。创建沙箱或发题结果不明时，先核对原批次、会话和远端作业的持久化记录，再判断是否能安全恢复。

## 交付

报告实际达到的阶段。列出基线与新母盘的标识、客户端版本、wgui 改动和测试证据。已发布时补充镜像 digest 和模板标识。已跑真实用例时附批次与会话身份、产物、原生证据、备份摘要和释放结果。注明恢复过的阶段、证据缺口，以及确实需要用户执行的操作和当前停点。
