# Dynamic Workflow Windows精选50题

版本wf50-windows-v3：用户指定代码25题＋筛选的其他场景25题，比例50%/50%。编号01–25为代码，26–50为其他场景。完整索引见[TASK_INDEX.md](TASK_INDEX.md)，其他题筛选依据见[SELECTION.md](SELECTION.md)，验证范围见[VALIDATION.md](VALIDATION.md)。

源代码25题压缩包实际有25份题目MD，但原索引、系列定义及总数仍标40。此包按实际25份MD确定保留范围，重新生成50题的定义、索引、来源登记与文件清单；原压缩包不修改。题目ID和目录使用wf50短命名空间，避免Windows压缩文件夹长路径问题；源题ID、旧题ID和旧编号保留在task-index.json。

| 场景 | 题数 |
|---|---:|
| 从需求构建代码仓库 | 18 |
| 多模块迭代与工程集成 | 7 |
| 企业运营与协作交接 | 12 |
| 财务分析与会计核验 | 6 |
| 法律条款与案卷分析 | 7 |

## 文件结构与操作目录

```text
包根目录/
  README.md / TASK_INDEX.md / SELECTION.md / VALIDATION.md
  tasks/workflow/wf50/{repo_build,iteration,operations,finance,legal}/题目ID.md
  workspace/workflow/wf50/{repo_build,iteration,operations,finance,legal}/题目ID/
    exec/                   只给AStudio；在这里操作
      instructions/         原题和Windows运行约定
      prepare.py            初始化results/project
      results/project/      模型完整产物保存在这里
    gt/                     仅在可信评测端保留
      hidden_tests/         单独的原始测试源码和夹具
      run_tests.py          自动评分入口
  datasets/workflow/wf50/     系列定义、来源、依赖准备、验证证据
```

repo_build=仓库构建，iteration=迭代开发，operations=企业运营，finance=财务会计，legal=法律分析。解压到D:\wf50等短路径；目录含tasks、workspace和datasets的位置就是包根目录。单元测试不内嵌MD，MD说明评分点和测试方法，测试源码放在每题gt/hidden_tests。

## 准备执行与评分环境

安装Windows、Python3.11+和Git for Windows。首次准备可联网安装依赖，任务运行和评分期间遵守原题离线限制。LoopsBench为Python模拟/实现实验，不需要安装真实gem5、Mininet等系统产品。

在包根目录执行：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-setup.txt
.\.venv\Scripts\python.exe -X utf8 datasets/workflow/wf50/authoring/prepare_windows_runtime.py
.\.venv\Scripts\python.exe -X utf8 datasets/workflow/wf50/authoring/prepare_windows_runtime.py --check-only
```

代码题使用锁定的独立评分环境：NL2Repo/LoopsBench为Python3.11.18，两道WorkflowArena代码题为Python3.12.7。其他场景的评分器使用标准库。准备脚本会校准代码题私有参考；这些校准结果不是模型质量分。

复制指定题exec到单独执行工作区，在包根目录为其准备公开执行环境：

```powershell
.\.venv\Scripts\python.exe -X utf8 datasets/workflow/wf50/authoring/prepare_windows_runtime.py --execution-only --task-id <完整题目ID> --execution-dir <实际exec目录>
```

将该exec设为AStudio工作目录，使用exec/.venv/Scripts/python.exe，把Scripts加入终端PATH，发送对应MD的Prompt。模型先读instructions，运行python -X utf8 prepare.py，在results/project保存完整产物。业务工具按runtime.md使用python tools/erp或python tools/sys等本地模拟CLI。只向模型下发exec，评分环境、gt、隐藏测试和参考实现留在评测端。

执行完成后，在可信评分端从包根目录运行：

```powershell
.\.venv\Scripts\python.exe -X utf8 <本题workspace路径>/gt/run_tests.py --workspace <实际exec目录> --evidence-dir <独立证据目录>
```

自动评分不调用AI，范围0–1。NL2Repo保留冻结的Windows适用测试身份与分母；第12—16题LoopsBench按模块权重及冻结测试通过率计算部分分，严格0/1仅作独立验收标记；WorkflowArena保留来源检查点；第39题质量分改为独立45/45/10相加，其他WorkflowArena题保留原公式。运行时跳过不缩小冻结分母。私有测试缺失、解释器缺失和评分故障作为评测异常记录，不直接记模型零分。

虚拟环境不随包分发。各题公开requirements-windows.txt及instructions/runtime.md说明执行依赖；原题原软件列表是原镜像记录。评分环境与模型执行环境分开。原生进程不提供容器隔离。

当前为building题库材料，未运行50题模型做题；源控制记录与本轮合并检查的区别见VALIDATION.md。合入已有仓库时合并本系列的catalog/case-library注册项及.gitignore.fragment规则。

## 评分修订

第12—16题已按用户要求改为模块加权质量分；每部分权重与固定测试数见[WEIGHTED_SCORING.md](WEIGHTED_SCORING.md)。其他45题评分不变。旧版ZIP保留，不与新版质量分混用。

## 第39题独立计分修订

第39题不再用一致性检查乘总分，改为明细45、汇总45、一致性10。详见[FIN39_SCORING.md](FIN39_SCORING.md)。其他49题相对v2未改。
