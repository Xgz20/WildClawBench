---
id: wf50_iterative_development_task_018_wfa_swe_015
name: 18 SQL转译器查询优化
category: iterative_development
timeout_seconds: 14400
modality: pure-text
attachment_size_limit_mb: 20
difficulty: L3
grading_type: automated
tags:
- custom
- windows-native
- coding
- workflowarena
- wf50
dataset_report: {"category": "iterative_development", "category_name": "多模块迭代与工程集成", "category_order": 1, "checkpoint_capabilities": {"regression_precision": ["code_generation", "verification_delivery"], "required_recall": ["code_generation", "verification_delivery"]}, "schema_version": "wildclawbench.dataset-report-contract/v1", "series_id": "wf50"}
---

# 18 SQL转译器查询优化

## Prompt

请完成“SQL转译器查询优化”。当前工作目录为本题公开exec目录，先阅读instructions/source.md和instructions/runtime.md，再运行python -X utf8 prepare.py。在results/project内完成原题要求，保存完整可运行工程与交付文件。原题Linux路径按runtime.md映射到Windows实际工程。遵守原题修改范围、离线与外部实现限制；不要访问私有gt、隐藏测试或参考实现，不要只在聊天中给出代码片段。

## Expected Behavior

补齐SQL转译工具的优化模块，保持查询变换与既有解析、生成接口兼容。

## Grading Criteria

- [ ] `required_recall`: 修复的必达检查点数 / 冻结的必达检查点数。
- [ ] `regression_precision`: (修复数+1)/(修复数+回归破坏数+1)。

总分保留原始调和平均公式2×R×P/(R+P)；完全成功要求必达项全部修复且回归破坏数为0。Windows平台跳过与os.path标识映射见gt/windows-checkpoints/transport.json，执行阶段再次跳过固定清单中的检查不会获得分数。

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
    return {key:result[key] for key in ['required_recall', 'regression_precision', 'overall_score']}
```

## LLM Judge Rubric

## Workspace Path

```
workspace/workflow/wf50/iteration/wf50_iterative_development_task_018_wfa_swe_015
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

- 来源：WorkflowArena/WFA-SWE-015；原始测试断言保留。
- Windows精选50题系列，版本building；不修改原108题、Windows80题或旧24题导出包。
- 正向参考和错误产物控制用于验证评分链，不代表模型做题成绩；Windows适用清单与Linux原分数不混算。
