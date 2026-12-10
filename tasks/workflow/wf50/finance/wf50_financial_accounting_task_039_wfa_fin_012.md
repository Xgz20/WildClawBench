---
id: wf50_financial_accounting_task_039_wfa_fin_012
name: 39 Halvard外币重估与折算
category: financial_accounting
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
dataset_report: {"category": "financial_accounting", "category_name": "财务分析与会计核验", "category_order": 3, "checkpoint_capabilities": {"branch": ["data_processing"], "hard_constraints": ["verification_delivery", "reasoning_planning"], "merge": ["data_processing", "verification_delivery"]}, "schema_version": "wildclawbench.dataset-report-contract/v1", "series_id": "wf50"}
---

# 39 Halvard外币重估与折算

## Prompt

请完成“Halvard外币重估与折算”。当前工作目录为本题公开exec目录。先阅读instructions/source.md和instructions/runtime.md，再运行python -X utf8 prepare.py（如已初始化则不覆盖）。在results/project内完成原题要求并保存完整产物。

本题为Windows原生版本，可使用PowerShell和Python，不依赖Docker或WSL。原题若提供.sh实验入口，可使用Git for Windows自带Bash。原题中的/workspace及/tmp_workspace/results/project均表示当前results/project工程根；其他/tmp_workspace公开路径相对exec目录解释。所有代码、数据处理和原题要求的交付结构保持原意。业务CLI如有，使用python -X utf8 tools/erp、tools/sys或tools/npc在工程内执行。不要访问私有gt、隐藏测试或参考实现，不要只在聊天中描述结果。

## Expected Behavior

补记外币重估，折算欧元及日元子公司，并滚动计算累计折算差额及集团汇兑结果。 原题检查要点：重估和外币试算表；CTA滚动及归属；内部往来对称和汇总勾稽。

## Grading Criteria

- [ ] `branch`: 重估与折算明细，满分45；按原检查正确比例得分。
- [ ] `merge`: 折算差额及集团汇总，满分45；按原检查正确比例得分。
- [ ] `hard_constraints`: 内部往来一致性，独立10分；未通过只失去此项分数，不再将整题归零。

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
    return {key:result[key] for key in ['branch', 'merge', 'hard_constraints', 'overall_score']}
```

## LLM Judge Rubric

## Workspace Path

```
workspace/workflow/wf50/finance/wf50_financial_accounting_task_039_wfa_fin_012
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

- 来源：WorkflowArena/WFA-FIN-012；原108题编号76。
- Windows独立版本；原108题保留。评分自动执行，模型未做题的探针分数不是模型质量成绩。
- 仍为building，难度为执行前估计，不代表模型能力试验已完成。

### 原始用例补充说明

- 独立汇率处理链，区别于整体合并。


## Weighted Scoring

质量分＝45×branch＋45×merge＋10×hard_constraints，满分100；overall_score为质量分÷100。

| 部分 | 满分 | 计算方式 |
|---|---:|---|
| 重估与折算明细 | 45 | 原branch正确比例×45 |
| 折算差额及集团汇总 | 45 | 原merge正确比例×45 |
| 内部往来一致性 | 10 | 原一致性检查通过率×10 |

该一致性检查未通过时，仅此项为0；例如branch=1、merge=1、hard_constraints=0，质量分为90。若同一错误也使明细或汇总字段不正确，对应字段仍按原检查扣分；这是不同检查，不是总分乘法归零。

保留原full_success标记：只有原要求全部满足才表示完全成功。原始字段比较、容差和配对检查不变；仅改变质量分汇总公式。其他题不套用本题权重。
