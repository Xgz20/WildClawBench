from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

from src import wildclawbench_web3d as web3d
from src.utils.task_parser import parse_task_md


REPO_ROOT = Path(__file__).resolve().parents[1]
CATEGORY = "07_Website_Generation"
TASKS_DIR = REPO_ROOT / "tasks" / "web" / "custom" / CATEGORY
TASKS_3D_DIR = REPO_ROOT / "tasks" / "web" / "3d-modeling" / CATEGORY
TASKS_3D_RSI_DIR = REPO_ROOT / "tasks" / "web" / "3d-modeling-rsi" / CATEGORY


def web_task_paths():
    return sorted([*TASKS_DIR.glob("*.md"), *TASKS_3D_DIR.glob("*.md"), *TASKS_3D_RSI_DIR.glob("*.md")])


def relative_workspace(path, task_id):
    return f"workspace/web/{path.parent.parent.name}/{CATEGORY}/{task_id}"

EXPECTED_TASKS = {
    "task_001_daymark_product_website": {
        "task_type": "企业／产品官网",
        "difficulty": "L1",
        "criterion_count": 12,
    },
    "task_002_focus_pomodoro_clock": {
        "task_type": "效率工具／番茄钟",
        "difficulty": "L1",
        "criterion_count": 13,
    },
    "task_003_chengnan_weekend_activity_discovery": {
        "task_type": "生活服务／活动发现",
        "difficulty": "L1",
        "criterion_count": 12,
    },
    "task_004_orchard_memory_game": {
        "task_type": "休闲娱乐／翻牌配对游戏",
        "difficulty": "L1",
        "criterion_count": 12,
    },
    "task_005_xiaoman_ledger_dashboard": {
        "task_type": "个人财务／本地记账仪表盘",
        "difficulty": "L2",
        "criterion_count": 16,
    },
    "task_006_xingji_travel_planner": {
        "task_type": "旅行行程规划器",
        "difficulty": "L2",
        "criterion_count": 21,
    },
    "task_007_neon_snake_game": {
        "task_type": "双人街机小游戏",
        "difficulty": "L2",
        "criterion_count": 15,
    },
    "task_008_shiguang_personal_blog": {
        "task_type": "个人博客",
        "difficulty": "L2",
        "criterion_count": 23,
    },
    "task_009_smart_teaching_dashboard": {
        "task_type": "数据分析看板",
        "difficulty": "L2",
        "criterion_count": 27,
    },
    "task_010_paperwork_pdf_tool": {
        "task_type": "本地文档处理工具",
        "difficulty": "L2",
        "criterion_count": 17,
    },
    "task_011_love_anniversary_site": {
        "task_type": "恋爱纪念与生活记录网站",
        "difficulty": "L2",
        "criterion_count": 26,
    },
    "task_012_interactive3d_paper_site": {
        "task_type": "交互式学术项目主页",
        "difficulty": "L2",
        "criterion_count": 20,
    },
    "task_013_ai_literacy_course_page": {
        "task_type": "课程介绍页",
        "difficulty": "L2",
        "criterion_count": 18,
    },
    "task_014_abbreviation_eval_dashboard": {
        "task_type": "论文评测结果看板",
        "difficulty": "L2",
        "criterion_count": 18,
    },
    "task_015_glove_v_method_page": {
        "task_type": "论文方法讲解页",
        "difficulty": "L2",
        "criterion_count": 18,
    },
    "task_016_commentator_tool_page": {
        "task_type": "开发者工具产品介绍页",
        "difficulty": "L2",
        "criterion_count": 15,
    },
    "task_017_travel_expense_assistant": {
        "task_type": "行政办公／差旅报销核算工具",
        "difficulty": "L2",
        "criterion_count": 20,
    },
    "task_018_english_textbook_wordbook": {
        "task_type": "英语单词记忆与自测工具",
        "difficulty": "L2",
        "criterion_count": 24,
    },
    "task_019_meal_lottery_wheel": {
        "task_type": "生活决策／抽签转盘",
        "difficulty": "L1",
        "criterion_count": 7,
    },
    "task_020_chips_minesweeper_duel": {
        "task_type": "双人回合制聚会小游戏",
        "difficulty": "L2",
        "criterion_count": 13,
    },
    "task_021_dorm_duty_roster": {
        "task_type": "按周轮换的值日排班表",
        "difficulty": "L1",
        "criterion_count": 8,
    },
    "task_022_trip_aa_split": {
        "task_type": "多人费用分摊结算工具",
        "difficulty": "L1",
        "criterion_count": 12,
    },
    "task_023_important_day_countdown": {
        "task_type": "纪念日倒数提醒页",
        "difficulty": "L1",
        "criterion_count": 11,
    },
    "task_024_kyrgyzstan_wage_gap_brief": {
        "task_type": "研究成果简报页",
        "difficulty": "L2",
        "criterion_count": 15,
    },
    "task_025_aeo2022_energy_scenarios": {
        "task_type": "能源展望情景对比页",
        "difficulty": "L2",
        "criterion_count": 17,
    },
    "task_026_uk_census_commuting_explorer": {
        "task_type": "通勤调查数据浏览页",
        "difficulty": "L2",
        "criterion_count": 19,
    },
    "task_027_team_project_workbench": {
        "task_type": "团队协作／项目需求任务三层管理工具",
        "difficulty": "L2",
        "criterion_count": 21,
    },
    "task_028_job_application_tracker": {
        "task_type": "求职管理／投递跟进工具",
        "difficulty": "L2",
        "criterion_count": 17,
    },
    "task_029_anime_moe_tournament": {
        "task_type": "休闲娱乐／角色人气淘汰赛工具",
        "difficulty": "L1",
        "criterion_count": 12,
    },
    "task_030_waste_sorting_guardian": {
        "task_type": "儿童科普／垃圾分类拖放游戏",
        "difficulty": "L1",
        "criterion_count": 10,
    },
    "task_031_linzhiyuan_photo_portfolio": {
        "task_type": "个人作品集／摄影图集",
        "difficulty": "L1",
        "criterion_count": 12,
    },
    "task_032_drink_log_notebook": {
        "task_type": "健康记录／饮酒记录与酒精摄入统计",
        "difficulty": "L2",
        "criterion_count": 26,
    },
    "task_033_daily_weight_tracker": {
        "task_type": "健康记录／体重追踪",
        "difficulty": "L1",
        "criterion_count": 13,
    },
    "task_034_iphone17pro_product_page": {
        "task_type": "电商商品详情页",
        "difficulty": "L1",
        "criterion_count": 12,
    },
    "task_035_today_and_all_todos": {
        "task_type": "待办清单／任务管理工具",
        "difficulty": "L1",
        "criterion_count": 12,
    },
    "task_036_local_photo_collage_tool": {
        "task_type": "本地照片拼图工具",
        "difficulty": "L1",
        "criterion_count": 11,
    },
    "task_037_pixel_typing_speed_test": {
        "task_type": "打字速度测试",
        "difficulty": "L1",
        "criterion_count": 10,
    },
    "task_038_blood_drop_text_adventure": {
        "task_type": "文字冒险游戏／分支叙事",
        "difficulty": "L1",
        "criterion_count": 12,
    },
    "task_039_indie_musician_shenyu_homepage": {
        "task_type": "个人主页／独立音乐人官网",
        "difficulty": "L1",
        "criterion_count": 12,
    },
    "task_040_city_climate_radar_compare": {
        "task_type": "旅行决策／城市气候对比图表页",
        "difficulty": "L1",
        "criterion_count": 13,
    },
}

EXPECTED_SUB_CATEGORIES = {
    "task_001_daymark_product_website": "营销、品牌与商业展示",
    "task_002_focus_pomodoro_clock": "健康与身心",
    "task_003_chengnan_weekend_activity_discovery": "营销、品牌与商业展示",
    "task_004_orchard_memory_game": "创意与娱乐",
    "task_005_xiaoman_ledger_dashboard": "日常管理与家庭事务",
    "task_006_xingji_travel_planner": "旅行与消费决策",
    "task_007_neon_snake_game": "创意与娱乐",
    "task_008_shiguang_personal_blog": "个人表达与生涯",
    "task_009_smart_teaching_dashboard": "数据分析与决策",
    "task_010_paperwork_pdf_tool": "行政与人员服务",
    "task_011_love_anniversary_site": "关系与纪念",
    "task_012_interactive3d_paper_site": "内容与知识生产",
    "task_013_ai_literacy_course_page": "内容与知识生产",
    "task_014_abbreviation_eval_dashboard": "数据分析与决策",
    "task_015_glove_v_method_page": "内容与知识生产",
    "task_016_commentator_tool_page": "营销、品牌与商业展示",
    "task_017_travel_expense_assistant": "行政与人员服务",
    "task_018_english_textbook_wordbook": "学习与知识",
    "task_019_meal_lottery_wheel": "日常管理与家庭事务",
    "task_020_chips_minesweeper_duel": "创意与娱乐",
    "task_021_dorm_duty_roster": "日常管理与家庭事务",
    "task_022_trip_aa_split": "日常管理与家庭事务",
    "task_023_important_day_countdown": "关系与纪念",
    "task_024_kyrgyzstan_wage_gap_brief": "内容与知识生产",
    "task_025_aeo2022_energy_scenarios": "数据分析与决策",
    "task_026_uk_census_commuting_explorer": "数据分析与决策",
    "task_027_team_project_workbench": "任务与项目协作",
    "task_028_job_application_tracker": "个人表达与生涯",
    "task_029_anime_moe_tournament": "创意与娱乐",
    "task_030_waste_sorting_guardian": "学习与知识",
    "task_031_linzhiyuan_photo_portfolio": "个人表达与生涯",
    "task_032_drink_log_notebook": "健康与身心",
    "task_033_daily_weight_tracker": "健康与身心",
    "task_034_iphone17pro_product_page": "营销、品牌与商业展示",
    "task_035_today_and_all_todos": "日常管理与家庭事务",
    "task_036_local_photo_collage_tool": "创意与娱乐",
    "task_037_pixel_typing_speed_test": "学习与知识",
    "task_038_blood_drop_text_adventure": "创意与娱乐",
    "task_039_indie_musician_shenyu_homepage": "个人表达与生涯",
    "task_040_city_climate_radar_compare": "旅行与消费决策",
}

EXPECTED_FRONTMATTER_KEYS = {
    "id",
    "name",
    "category",
    "sub_category",
    "task_type",
    "timeout_seconds",
    "modality",
    "difficulty",
    "grading_type",
    "tags",
}


def load_frontmatter(path: Path) -> dict:
    content = path.read_text(encoding="utf-8")
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
    if not match:
        raise AssertionError(f"YAML frontmatter not found: {path}")
    metadata = yaml.safe_load(match.group(1))
    if not isinstance(metadata, dict):
        raise AssertionError(f"YAML frontmatter must be a mapping: {path}")
    return metadata


def load_sections(path: Path) -> dict[str, str]:
    content = path.read_text(encoding="utf-8")
    body = re.split(r"^---\s*$", content, maxsplit=2, flags=re.MULTILINE)[2]
    sections: dict[str, str] = {}
    current: str | None = None
    lines: list[str] = []
    for line in body.splitlines():
        heading = re.match(r"^##\s+(.+)$", line)
        if heading:
            if current is not None:
                sections[current] = "\n".join(lines).strip()
            current = heading.group(1)
            lines = []
        else:
            lines.append(line)
    if current is not None:
        sections[current] = "\n".join(lines).strip()
    return sections


class WebsiteGenerationTaskContractTest(unittest.TestCase):
    def test_web_task_frontmatter_matches_the_website_metadata_contract(self) -> None:
        task_files = web_task_paths()
        self.assertEqual(len(list(TASKS_DIR.glob("*.md"))), len(EXPECTED_TASKS))
        self.assertEqual(len(list(TASKS_3D_DIR.glob("*.md"))), 50)
        self.assertEqual(len(list(TASKS_3D_RSI_DIR.glob("*.md"))), 50)
        new_numbers = set()

        for path in task_files:
            metadata = load_frontmatter(path)
            task_id = str(metadata["id"])
            short_id = task_id.removeprefix(f"{CATEGORY}_")
            number = int(short_id.split("_")[1])
            if short_id in EXPECTED_TASKS:
                expected = EXPECTED_TASKS[short_id]
                self.assertEqual(metadata["task_type"], expected["task_type"])
                difficulty = expected["difficulty"]
                sub_category = EXPECTED_SUB_CATEGORIES[short_id]
            else:
                new_numbers.add(number)
                self.assertRegex(metadata["task_type"], r"^[^／]+／[^／]+$")
                difficulty = "L3"
                sub_category = web3d.SUB_CATEGORY

            with self.subTest(task_id=task_id):
                expected_keys = set(EXPECTED_FRONTMATTER_KEYS)
                if path.parent in {TASKS_3D_DIR, TASKS_3D_RSI_DIR}:
                    expected_keys.add("metric_profile")
                    self.assertEqual(metadata["metric_profile"], web3d.METRIC_PROFILE)
                self.assertEqual(set(metadata), expected_keys)
                self.assertEqual(metadata["category"], CATEGORY)
                self.assertEqual(
                    metadata["sub_category"], sub_category
                )
                self.assertEqual(metadata["difficulty"], difficulty)
                self.assertEqual(metadata["grading_type"], "llm_judge")
                self.assertEqual(metadata["tags"], ["custom", "web-site-gen"])
                self.assertNotIn("sub_scene", metadata)
                self.assertNotIn("application_type", metadata)
                self.assertNotIn("acceptance_tests", metadata)

        self.assertEqual(new_numbers, set(range(1, 101)))

    def test_web_task_workspace_paths_resolve_to_extension_workspaces(self) -> None:
        for path in web_task_paths():
            task = parse_task_md(path)
            short_id = task["task_id"].removeprefix(f"{CATEGORY}_")
            expected_workspace = (REPO_ROOT / relative_workspace(path, task["task_id"])).resolve()

            with self.subTest(task_id=task["task_id"]):
                self.assertEqual(Path(task["workspace_path"]), expected_workspace)
                self.assertTrue((expected_workspace / "exec").is_dir())
                self.assertFalse((expected_workspace / "gt").exists())

    def test_web_tasks_declare_workspace_and_port_conflict_guidance(self) -> None:
        required_fragments = (
            "/tmp_workspace",
            "端口冲突",
            "其他可用端口",
        )
        for path in web_task_paths():
            task = parse_task_md(path)

            with self.subTest(task_id=task["task_id"]):
                for fragment in required_fragments:
                    self.assertIn(fragment, task["prompt"])

    def test_web_tasks_leave_unused_execution_sections_empty(self) -> None:
        for path in web_task_paths():
            task = parse_task_md(path)
            sections = load_sections(path)

            with self.subTest(task_id=task["task_id"]):
                self.assertEqual(task["automated_checks"], "")
                self.assertEqual(task["env"], "")
                self.assertEqual(task["warmup"], "")
                self.assertEqual(task["skills"], "")
                for section in ("Automated Checks", "Skills", "Env", "Warmup"):
                    self.assertEqual(sections.get(section), "")

    def test_web_task_workspace_section_contains_only_the_workspace_path(self) -> None:
        for path in web_task_paths():
            task = parse_task_md(path)
            short_id = task["task_id"].removeprefix(f"{CATEGORY}_")

            with self.subTest(task_id=task["task_id"]):
                self.assertEqual(
                    load_sections(path).get("Workspace Path"),
                    relative_workspace(path, task["task_id"]),
                )

    def test_web_task_rubrics_expose_stable_metric_dimensions(self) -> None:
        allowed_primary = {
            "content_structure",
            "interaction_function",
            "visual_layout",
        }

        for path in web_task_paths():
            task = parse_task_md(path)
            short_id = task["task_id"].removeprefix(f"{CATEGORY}_")
            criteria = task["rubric_criteria"]

            with self.subTest(task_id=task["task_id"]):
                if short_id in EXPECTED_TASKS:
                    self.assertEqual(task["metric_profile"], "web-site-gen")
                    self.assertEqual(len(criteria), EXPECTED_TASKS[short_id]["criterion_count"])
                    dimensions = allowed_primary
                else:
                    self.assertEqual(task["metric_profile"], web3d.METRIC_PROFILE)
                    web3d.scoring_policy(criteria)
                    dimensions = web3d.PRIMARY_LABELS
                keys = [criterion["key"] for criterion in criteria]
                self.assertEqual(len(keys), len(set(keys)))
                self.assertTrue(
                    all(re.fullmatch(r"[a-z][a-z0-9_]*", key) for key in keys)
                )
                self.assertTrue(
                    all(criterion["primary"] in dimensions for criterion in criteria)
                )
                self.assertTrue(all(criterion["secondary"] for criterion in criteria))
                self.assertTrue(all(criterion["weight"] > 0 for criterion in criteria))
                self.assertAlmostEqual(
                    sum(criterion["weight"] for criterion in criteria), 1.0, places=3
                )
                self.assertEqual(
                    [
                        int(number)
                        for number in re.findall(
                            r"^###\s+Criterion\s+(\d+)\s*[:：]",
                            task["llm_judge_rubric"],
                            re.MULTILINE,
                        )
                    ],
                    list(range(1, len(criteria) + 1)),
                )
                for criterion in criteria:
                    self.assertIn("Score 1.0:", criterion["rubric"])
                    self.assertIn("Score 0.0:", criterion["rubric"])
                self.assertNotIn(
                    "Judge 只根据实际页面和操作结果判断",
                    task["llm_judge_rubric"],
                )


if __name__ == "__main__":
    unittest.main()
