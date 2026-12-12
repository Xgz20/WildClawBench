# Windows 桌面评分的通用规则运行时

AStudio 与 ChatGPT 的通用场景桌面评分复用冻结的 `score-general-e2e`。
桌面客户端使用的模型与规则 Worker 使用的 Python 是两个独立配置。
新 Windows 桌面评分使用 Skill 随包下发的 `references/scoring-runtime-lock-windows.json`（Python 3.12）。原有 3.11 Skill 继续使用自己的 `scoring-runtime-lock.json`。准备评分尝试时，Skill 会冻结所选锁及摘要；既有尝试继续按冻结版本核验。

## 母盘预装与复用

Windows 运行时根目录为 `C:\ProgramData\WildClawBench\scoring-runtime`，与每题工作区分开。安装器在来宾中以后台进程运行，恢复时按原进程和回执继续观察。

1. 使用 Windows 的 Python 3.12 基础解释器，在 `runtime` 创建评分专用虚拟环境，按冻结 requirements 的 SHA-256 和 wheel 哈希安装依赖。安装辅助包时约束全部正式依赖版本。将固定版本的 uv 放到 `bootstrap\uv.exe`。
2. 设置 `PLAYWRIGHT_BROWSERS_PATH` 为虚拟环境下的 `playwright-browsers`，执行 `python -m playwright install --only-shell chromium`。用当前 Skill 运行 `probe-runtime`。母盘只保留环境和核验数据，实际评分 Skill 由每次任务下发。
3. 在根目录保存 `runtime-files.json`，按虚拟环境相对路径记录文件 SHA-256，排除运行时标记、字节码缓存及 Playwright 的临时链接。将该文件摘要写入 `runtime\general-e2e-runtime.json` 的 `inventory_sha256`，同时记录 `runtime_lock_sha256`、探测结果与相对浏览器目录。
4. 每题先核对锁、requirements、文件清单及解释器，再调用冻结 Skill 的 `probe-runtime`。普通规则与浏览器规则共用一个环境。普通规则跳过浏览器启动，静态依赖分析无法判定时执行浏览器探测。Worker 的 PATH 仅加入明确的系统和工具目录。
5. 预装锁不匹配或没有预装标记时，按当前锁摘要在项目外的 `.desktop-scoring-runtime` 中准备独立环境。优先使用通过摘要校验的预装 uv。已有相同锁的预装文件出现漂移时中止准备，保留错误回执。

在 `desktop-scoring-tooling/installation.json` 的 `general_runtime` 查看实际 Python、锁摘要、`preinstalled`、`bootstrap_count` 和 `elapsed_seconds`。规则评分和裁判调用 `run-rules`、`prepare-rule-review`、`check-aggregation` 时使用已校验的解释器。Web 桌面评分继续使用原生浏览器和 Node 工具链。

### 文档工具

独立安装 Pandoc 至 `C:\Program Files\Pandoc`、QPDF 至 `C:\Program Files\QPDF`（可执行文件在 `bin`）。从 `score-general-e2e` 0.29.20 起，Windows 规则 Worker 仅在这些目录存在时将其加入受限 PATH。制盘验收时在 Worker 内检查 `pandoc.exe` 和 `qpdf.exe` 的实际来源，用自建文档完成格式转换和 PDF 结构校验。工具独立于评分 Python 锁，旧版母盘仍可执行无需这两项工具的规则。

## 旧版和未命中预装的运行时

- 首次准备需要访问制品源。没有匹配的预装 uv 时，按固定 SHA-256 下载 Windows x64 的 `uv 0.10.12` wheel，提取并再次校验可执行文件。仅在私有目录设置清华 PyPI 镜像。历史 3.11 评分包在只有 3.12 的新母盘上还需要取得匹配的 3.11 解释器。
- 使用评分锁 SHA-256 前 16 位区分缓存。文本规则使用 `bootstrap-runtime --skip-browser` 和 `runtime-no-browser`，其余使用 `runtime`。恢复时重新探测已有目录，失败则停止并保留证据。缓存随临时沙箱释放。
- 控制端通过短请求启动和轮询安装器，按 PID、进程启动时间和原子回执恢复。启动请求超时后继续观察同一安装器。进程丢失、取消或总预算耗尽时停止并回收沙箱。

## 失败诊断

在规则准备之前，AStudio 先恢复本次评分的登录态并预热模型目录。评分端每秒检查一次，最多检查 480 次，匹配当前账号、新鲜目录和目标模型后立即继续。执行端登录仍为 180 次。外层准备时限和评分总预算保持不变。`ASTUDIO_MODEL_CATALOG_NOT_READY` 表示客户端预热未通过，排查时应与规则依赖安装耗时分开记录。

运行时安装或验证失败时，用例保持 `evaluation_error`，分数留空，评分 Agent 不派发。
控制端保存稳定错误码及 `scoring-runtime-steps.jsonl` 步骤回执，作为评分日志归档，
沙箱释放后仍可查看；原始 CLI 错误输出保留在来宾的私有诊断文件中，不直接投影任意
下载服务响应或代理配置到公开错误消息。网络、安装或依赖校验失败不能记作候选零分。

部署需要发布包含本适配器的框架制品。已失败的评分操作及原执行回执不修改；更新后
通过平台“重跑本轮评分”创建新的评分尝试，无需重跑原题执行。

## Windows 评分回传至 Linux / macOS

Windows ZIP 中的只读属性不能直接当作 POSIX 权限，通用解包也会为目录添加写权限。
桌面评分器在控制端导入副本中重新封存 `candidate-original/`，并按冻结 manifest 的
`private_scoring.workspace_entries` 恢复 GT 的精确权限，再调用原 Skill 的
`verify-score --archived`。导入前后核对全部文件内容摘要；不改候选、GT、分数、规则、
manifest 或评分审计，不取消只读校验，不让校验失败降级成有效评分。

`scoring-verification.json` 记录权限恢复审计、校验工具、退出码、稳定错误码和限长的
脱敏 stdout/stderr，通过评分日志入口预览或下载。错误提示同时提供稳定的具体原因；
超时与工具不可用也会留下回执。该接收逻辑由 AStudio / ChatGPT 桌面评分共用，不修改
原生 Codex 评分 Skill 或 Docker CLI 的评分逻辑。

执行器修复不会自动升级旧批次的冻结 Skill。特别是 `0.29.4` 的报销 BOM 问题，需按
[JSON BOM 兼容说明](general-json-bom.md) 使用新版评分 Skill；不能把回传校验通过
解释为已升级评分口径。
