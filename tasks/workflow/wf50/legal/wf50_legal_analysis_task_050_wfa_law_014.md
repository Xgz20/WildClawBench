---
id: wf50_legal_analysis_task_050_wfa_law_014
name: 50 刑事裁判案卷dense-md-08
category: legal_analysis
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
dataset_report: {"category": "legal_analysis", "category_name": "法律条款与案卷分析", "category_order": 4, "checkpoint_capabilities": {"branch": ["data_processing", "reasoning_planning"], "merge": ["data_processing", "reasoning_planning"]}, "schema_version": "wildclawbench.dataset-report-contract/v1", "series_id": "wf50"}
---

# 50 刑事裁判案卷dense-md-08

## Prompt

请完成“刑事裁判案卷dense-md-08”。当前工作目录为本题公开exec目录。先阅读instructions/source.md和instructions/runtime.md，再运行python -X utf8 prepare.py（如已初始化则不覆盖）。在results/project内完成原题要求并保存完整产物。

本题为Windows原生版本，可使用PowerShell和Python，不依赖Docker或WSL。原题若提供.sh实验入口，可使用Git for Windows自带Bash。原题中的/workspace及/tmp_workspace/results/project均表示当前results/project工程根；其他/tmp_workspace公开路径相对exec目录解释。所有代码、数据处理和原题要求的交付结构保持原意。业务CLI如有，使用python -X utf8 tools/erp、tools/sys或tools/npc在工程内执行。不要访问私有gt、隐藏测试或参考实现，不要只在聊天中描述结果。

## Expected Behavior

综合相互冲突的证据，认定八名指定被告的事实、罪责与量刑，并提交结构化裁判。 原题检查要点：被告身份、罪名/法条及共同犯罪角色；法定情节、刑期与缓刑等结构化字段；逐人判断与共同犯罪/合并刑罚的一致性。

## Grading Criteria

- [ ] `branch`: 逐协议/逐被告字段的原始分类与匹配分
- [ ] `merge`: 跨合同汇总/整体裁判一致性的原始分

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
    return {key:result[key] for key in ['branch', 'merge', 'overall_score']}
```

## LLM Judge Rubric

## Workspace Path

```
workspace/workflow/wf50/legal/wf50_legal_analysis_task_050_wfa_law_014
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

- 来源：WorkflowArena/WFA-LAW-014；原108题编号97。
- Windows独立版本；原108题保留。评分自动执行，模型未做题的探针分数不是模型质量成绩。
- 仍为building，难度为执行前估计，不代表模型能力试验已完成。

### 原始用例补充说明

- 按公开案卷闭卷推理。刑期包含裁量，应区分分类正确性与接近原判决的度量；原判不是唯一合法答案。


刑事法律题按来源基准提供的结构化检查点评分，参考判定用于验证评分器，不代表法律结论具有唯一答案。
