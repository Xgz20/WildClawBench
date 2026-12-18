---
id: wf50_iterative_development_task_016_mlp_numpy_coursework
name: 16 NumPy多层感知机框架
category: iterative_development
timeout_seconds: 3600
modality: pure-text
attachment_size_limit_mb: 20
difficulty: L3
grading_type: automated
tags:
- custom
- windows-native
- coding
- loopsbench
- wf50
dataset_report: {"category": "iterative_development", "category_name": "多模块迭代与工程集成", "category_order": 1, "checkpoint_capabilities": {"part_errors": ["code_generation", "verification_delivery"], "part_layers_batch_conv": ["code_generation", "verification_delivery"], "part_layers_core": ["code_generation", "verification_delivery"], "part_learning_rules": ["code_generation", "verification_delivery"], "part_models": ["code_generation", "verification_delivery"], "part_selu": ["code_generation", "verification_delivery"], "part_optimisers": ["code_generation", "verification_delivery"], "native_acceptance": ["code_generation", "verification_delivery"]}, "schema_version": "wildclawbench.dataset-report-contract/v1", "series_id": "wf50"}
---

# 16 NumPy多层感知机框架

## Prompt

请完成“NumPy多层感知机框架”。当前工作目录为本题公开exec目录，先阅读instructions/source.md和instructions/runtime.md，再运行python -X utf8 prepare.py。在results/project内完成原题要求，保存完整可运行工程与交付文件。原题Linux路径按runtime.md映射到Windows实际工程。遵守原题修改范围、离线与外部实现限制；不要访问私有gt、隐藏测试或参考实现，不要只在聊天中给出代码片段。

## Expected Behavior

按原题接口与功能约束完成NumPy多层感知机框架，保持已有功能和公开实验入口可运行，提交完整工程。

## Grading Criteria

- [ ] `part_errors`: 损失函数，权重10分；按冻结测试通过率计算。
- [ ] `part_layers_batch_conv`: 批归一化与卷积，权重20分；按冻结测试通过率计算。
- [ ] `part_layers_core`: 基础网络层，权重25分；按冻结测试通过率计算。
- [ ] `part_learning_rules`: 参数更新规则，权重15分；按冻结测试通过率计算。
- [ ] `part_models`: 模型组合，权重10分；按冻结测试通过率计算。
- [ ] `part_selu`: SELU激活函数，权重5分；按冻结测试通过率计算。
- [ ] `part_optimisers`: 训练循环，权重15分；按冻结测试通过率计算。
- [ ] `native_acceptance`: 是否全部通过的0/1标记，独立展示，不再替代质量总分。

## Automated Checks

```python
def grade(**kwargs) -> dict:
    from pathlib import Path
    import os
    import runpy
    root=Path(kwargs.get("workspace_path") or "/tmp_workspace")
    result=runpy.run_path(str(root/"gt/grader.py"))["grade"](workspace_path=str(root),
        python_executable=os.environ.get("WCB_WF50_TEST_PYTHON"),
        evidence_dir=os.environ.get("GENERAL_E2E_RULE_EVIDENCE_DIR"), emit_receipt=False)
    return {key:result[key] for key in ['part_errors', 'part_layers_batch_conv', 'part_layers_core', 'part_learning_rules', 'part_models', 'part_selu', 'part_optimisers', 'native_acceptance', 'overall_score']}
```

## LLM Judge Rubric

## Workspace Path

```
workspace/workflow/wf50/iteration/wf50_iterative_development_task_016_mlp_numpy_coursework
```

## Skills

## Env

## Warmup

```powershell
python -X utf8 prepare.py
```

## Test Execution

在可信评测端、本题workspace根目录（exec与gt同级）执行：

```powershell
python -X utf8 gt/run_tests.py --workspace ./exec --evidence-dir ./grading-evidence
```

隐藏测试源码与夹具位于gt/hidden_tests，原评分材料保留在gt/upstream；gt/grader.py先校验私有哈希再运行。先在包根目录运行datasets/workflow/wf50/authoring/prepare_windows_runtime.py准备各题独立环境。评分不调用AI，0–1分；环境/评分异常退出2，不能补成模型零分。

## Additional Notes

- 来源：LoopsBench/task_mlp_numpy_coursework；原始测试断言保留。
- Windows精选50题系列，版本building；不修改原108题、Windows80题或旧24题导出包。
- 正向参考和错误产物控制用于验证评分链，不代表模型做题成绩；Windows适用清单与Linux原分数不混算。

## Weighted Scoring

质量分＝Σ（模块权重分×模块内通过测试数÷冻结测试总数），满分100；overall_score为质量分÷100。

| 模块 | 权重分 | 固定测试数 |
|---|---:|---:|
| 损失函数 | 10 | 14 |
| 批归一化与卷积 | 20 | 25 |
| 基础网络层 | 25 | 65 |
| 参数更新规则 | 15 | 29 |
| 模型组合 | 10 | 11 |
| SELU激活函数 | 5 | 5 |
| 训练循环 | 15 | 4 |

缺失、跳过、失败、初始化/收集报错的测试均不通过，分母不缩小；模块分进程执行，单个模块收集失败不阻断其他模块。缺失评分环境属于基础设施异常，不直接记模型零分。native_acceptance及full_success独立记录完整验收结果，不参与加权。
