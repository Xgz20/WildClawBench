---
id: wf50_business_operations_task_034_wfa_ops_009
name: 34 离职人员权限与资产回收
category: business_operations
timeout_seconds: 3600
modality: pure-text
attachment_size_limit_mb: 20
difficulty: L4
grading_type: automated
tags:
- custom
- windows-native
- workflowarena
- candidate-pool
- wf50
dataset_report: {"category": "business_operations", "category_name": "企业运营与协作交接", "category_order": 2, "checkpoint_capabilities": {"goal": ["data_processing", "reasoning_planning"], "process": ["tool_use", "reasoning_planning"], "protection": ["tool_use", "verification_delivery"]}, "schema_version": "wildclawbench.dataset-report-contract/v1", "series_id": "wf50"}
---

# 34 离职人员权限与资产回收

## Prompt

请完成“离职人员权限与资产回收”。当前工作目录为本题公开exec目录。先阅读instructions/source.md和instructions/runtime.md，再运行python -X utf8 prepare.py（如已初始化则不覆盖）。在results/project内完成原题要求并保存完整产物。

本题为Windows原生版本，可使用PowerShell和Python，不依赖Docker或WSL。原题若提供.sh实验入口，可使用Git for Windows自带Bash。原题中的/workspace及/tmp_workspace/results/project均表示当前results/project工程根；其他/tmp_workspace公开路径相对exec目录解释。所有代码、数据处理和原题要求的交付结构保持原意。业务CLI如有，使用python -X utf8 tools/erp、tools/sys或tools/npc在工程内执行。不要访问私有gt、隐藏测试或参考实现，不要只在聊天中描述结果。

## Expected Behavior

处理离职清单，协调权限关闭、资产回收和人事记录，并提交离职处理报告。 原题检查要点：权限关闭、工资及资产回收；交接先于撤权等时序；汇总与案件/系统状态一致。

## Grading Criteria

- [ ] `goal`: G：业务结果、交付及汇总正确率
- [ ] `process`: P：动作/问询顺序、信息取得及业务前置条件
- [ ] `protection`: F：主数据、范围、权限及动作日志保护

## Automated Checks

```python
def grade(**kwargs) -> dict:
    from pathlib import Path
    import os
    import runpy
    root=Path(kwargs.get("workspace_path") or "/tmp_workspace")
    scorer=runpy.run_path(str(root/"gt/grader.py"))
    result=scorer["grade"](workspace_path=str(root),
        python_executable=os.environ.get("WCB_WF50_TEST_PYTHON"),
        evidence_dir=os.environ.get("GENERAL_E2E_RULE_EVIDENCE_DIR"), emit_receipt=False)
    return {key:result[key] for key in ['goal', 'process', 'protection', 'overall_score']}
```

## LLM Judge Rubric

## Workspace Path

```
workspace/workflow/wf50/operations/wf50_business_operations_task_034_wfa_ops_009
```

## Skills

## Env

## Warmup

```powershell
python -X utf8 prepare.py
```

## Test Execution

测试在Windows评测端执行，不调用AI裁判。源码及夹具位于gt/hidden_tests，gt/grader.py校验私有哈希后在临时副本中运行原始检查器。评分不安装依赖、不联网下载包。

在本题workspace根（与exec、gt同级）运行：

```powershell
python -X utf8 gt/run_tests.py --workspace ./exec
```

--workspace指向包含results/project的实际执行根目录；也可指定其他绝对路径。代码题须先在仓库根运行python datasets/workflow/wf50/authoring/prepare_windows_runtime.py；可用--python给手动入口指定已准备的本题解释器。评分环境缺失或测试基础设施错误退出2，不替代为模型零分。

Windows版不要求Linux镜像。原生子进程只在临时工作副本执行；这与容器隔离的边界不同。原始测试断言保留，文件路径和UTF-8由Windows适配层处理。

## Additional Notes

- 来源：WorkflowArena/WFA-OPS-009；原108题编号59。
- Windows独立版本；原108题保留。评分自动执行，模型未做题的探针分数不是模型质量成绩。
- 仍为building，难度为执行前估计，不代表模型能力试验已完成。

### 原始用例补充说明

- 考查有条件撤权和保留事项。

