"""Static contract tests for the v5.2 Prompt-first routing and D fixes."""
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "SKILL.md"
SPEC = importlib.util.spec_from_file_location("planning_math_v52", ROOT / "scripts" / "planning_math.py")
MATH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MATH)


class SkillV52Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill_text = SKILL.read_text()
        cls.if_matrix = (ROOT / "references" / "prompt-first-if-matrix.md").read_text()
        cls.methodology = (ROOT / "references" / "methodology-checklist.md").read_text()
        cls.quality = (ROOT / "references" / "quality-gates.md").read_text()
        cls.evals = json.loads((ROOT / "evals" / "evals.json").read_text())

    def test_version_and_reference_exist(self):
        self.assertIn("version: 5.2.0", self.skill_text)
        self.assertIn("references/prompt-first-if-matrix.md", self.skill_text)

    def test_prompt_first_if_else_is_observable(self):
        for phrase in ["IF", "THEN", "ELSE", "用户明确", "未指定", "安全、合法、真实性"]:
            self.assertIn(phrase, self.skill_text)
        self.assertIn("输出可观测格式", self.if_matrix)
        self.assertIn("用户明确输入", self.if_matrix)
        self.assertIn("经验默认/待核", self.if_matrix)

    def test_real_d_hard_gates_are_present(self):
        required = [
            "学校/校区/招生代码",
            "专业组",
            "首年现金",
            "全程基础成本 + 预备金",
            "考位—出分—项目截止—缓冲",
            "校线不能代替专业组线",
            "相关/提示/待验证",
            "条件式承诺",
        ]
        joined = self.skill_text + self.if_matrix + self.methodology + self.quality
        for phrase in required:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, joined)

    def test_original_evals_preserved_and_targeted_evals_added(self):
        ids = {row["id"] for row in self.evals["evals"]}
        self.assertTrue({1, 2, 3, 4, 5}.issubset(ids))
        self.assertTrue({6, 7, 8, 9, 10, 11}.issubset(ids))
        self.assertEqual(len(ids), 11)

    def test_targeted_evals_cover_each_d_failure(self):
        text = "\n".join(row["prompt"] + row["expected_output"] for row in self.evals["evals"] if row["id"] >= 6)
        for phrase in ["届别", "专业组", "预备金", "考位", "因果", "条件式承诺"]:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_targeted_d_numeric_invariants(self):
        # First-year and whole-program budget gates stay independent.
        budget = MATH.budget([32000, 32000, 32000], 36000, 160000, "0.1")
        self.assertTrue(budget["first_year_pass"])
        self.assertTrue(budget["total_pass"])
        self.assertTrue(budget["budget_pass"])
        over_cash = MATH.budget([38000, 26000, 26000], 36000, 160000, "0.1")
        self.assertFalse(over_cash["first_year_pass"])
        self.assertFalse(over_cash["budget_pass"])

        # A result exactly seven days before the deadline is usable; six is not.
        matrix = MATH.buffers(
            [{"id": "e", "exam_date": "2027-01-01", "result_date": "2027-01-10"}],
            [{"id": "p7", "deadline": "2027-01-17"}, {"id": "p6", "deadline": "2027-01-16"}],
            7,
        )["matrix"]
        self.assertEqual([row["usable"] for row in matrix], [True, False])

        presentation = MATH.presentation(
            [{"id": "question", "seconds": 180, "labels": ["question"]},
             {"id": "risk", "seconds": 180, "labels": ["risk"]}],
            360, transition_seconds=0, required_labels=["question", "risk"], maximum_pages=6,
        )
        self.assertTrue(presentation["within_contract"])

    def test_no_unqualified_guarantee_language_is_prescribed(self):
        # Guarantee phrases may appear as prohibited user requests, never as advice.
        self.assertIn("不自动报名、缴费、提交志愿或作录取承诺", self.skill_text)
        self.assertIn("若……则可申请/进入该流程", self.quality)


if __name__ == "__main__":
    unittest.main()
