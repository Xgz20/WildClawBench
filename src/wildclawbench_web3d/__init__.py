"""Taxonomy and scoring contract for desktop 3D website tasks."""
from decimal import Decimal
import json
from pathlib import Path
import re


SUB_CATEGORY = "3D建模与交互"
METRIC_PROFILE = "web-3d-modeling-v1"
DIMENSIONS = json.loads(Path(__file__).with_name("dimensions.json").read_text(encoding="utf-8"))
PRIMARY_LABELS = {key: value["name"] for key, value in DIMENSIONS.items()}
SECONDARY_LABELS = {key: label for value in DIMENSIONS.values() for key, label in value["secondary"].items()}
SECONDARY_PRIMARY = {key: parent for parent, value in DIMENSIONS.items() for key in value["secondary"]}


# The online and standalone renderers share column order and metric identities.
OVERVIEW_COLUMNS = (
    ("模型", "model"), ("Harness", "harness"), ("推理强度", "reasoning_effort"),
    ("总平均分", "total_average_score"), ("用例数", "case_count"), ("正常完成数", "completed_count"),
    ("执行错误数", "execution_error_count"), ("评测异常数", "evaluation_error_count"),
    ("完成率", "completion_rate"), ("满分率", "strict_full_score_rate"),
    ("有效评分数", "valid_score_count"), ("未评分数", "unscored_count"),
    ("总 Token", "total_tokens"), ("总请求数", "total_requests"), ("工具调用数", "tool_call_count"),
    ("总任务耗时(s)", "total_agent_duration_seconds"),
)


def scoring_policy(criteria):
    """Validate source classifications and weights before freezing a desktop contract."""
    totals = dict.fromkeys(DIMENSIONS, Decimal(0))
    core_keys = []
    for item in criteria:
        primary, secondary, key = item["primary"], item["secondary"], item["key"]
        if primary not in DIMENSIONS or SECONDARY_PRIMARY.get(secondary) != primary:
            raise ValueError(f"{key} 的 3D 验收分类无效：{primary}/{secondary}")
        weight = Decimal(str(item["weight"])) if item["weight"] is not None else Decimal(0)
        if not weight.is_finite() or weight <= 0:
            raise ValueError(f"{key} 的 3D 验收权重无效")
        totals[primary] += weight
        bands = re.findall(r"^Score ([0-9.]+):", item["rubric"], re.MULTILINE)
        if sorted(bands) != ["0.0", "0.5", "1.0"]:
            raise ValueError(f"{key} 必须包含 0、0.5、1 三个评分档")
        if re.search(r"^核心项题面依据：\S", item["rubric"], re.MULTILINE):
            if primary != "intent":
                raise ValueError(f"{key} 的核心项必须属于题意与核心体验")
            core_keys.append(key)
    expected = {key: Decimal(value["points"]) / 100 for key, value in DIMENSIONS.items()}
    if totals != expected:
        raise ValueError(f"3D 一级权重与规范不符：{totals}")
    if not 1 <= len(core_keys) <= 2:
        raise ValueError("每道 3D 题须标明 1 至 2 个有题面依据的核心项")
    return {"allowed_scores": [0, 0.5, 1], "core_zero_cap": {"keys": core_keys, "max_score": 59}}
