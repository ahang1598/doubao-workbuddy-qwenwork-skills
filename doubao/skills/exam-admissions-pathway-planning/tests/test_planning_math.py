"""Result-level synthetic regression; never imports customer records."""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("planning_math", ROOT / "scripts" / "planning_math.py")
math = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(math)


class OutcomeFixtures(unittest.TestCase):
    def test_nine_synthetic_result_fixtures(self):
        cases = json.loads((ROOT / "evals" / "numeric-fixtures.json").read_text())["cases"]
        self.assertGreaterEqual(len(cases), 9)
        for case in cases:
            with self.subTest(name=case["name"]):
                actual = math.run(case["input"])
                for key, expected in case["expected"].items():
                    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
                        self.assertEqual(actual[key], math.Decimal(str(expected)))
                    else:
                        self.assertEqual(actual[key], expected)

    def test_buffer_matrix_including_exact_boundary(self):
        out = math.run({"operation": "buffers", "exams": [
            {"id": "early", "exam_date": "2026-10-25", "result_date": "2026-11-04"},
            {"id": "middle", "exam_date": "2026-11-29", "result_date": "2026-12-09"},
            {"id": "late", "exam_date": "2027-01-03", "result_date": "2027-01-13"}],
            "projects": [{"id": "A", "deadline": "2026-12-15"},
                         {"id": "B", "deadline": "2027-01-15"},
                         {"id": "C", "deadline": "2027-02-01"}], "buffer_days": 7})
        matrix = out["matrix"]
        self.assertEqual(len(matrix), 9)
        self.assertEqual([(x["days_to_deadline"], x["usable"]) for x in matrix],
                         [(41, True), (72, True), (89, True),
                          (6, False), (37, True), (54, True),
                          (-29, False), (2, False), (19, True)])
        exact = math.run({"operation": "buffers", "exams": [
            {"id": "e", "exam_date": "2027-01-01", "result_date": "2027-01-10"}],
            "projects": [{"id": "p", "deadline": "2027-01-17"}], "buffer_days": 7})
        self.assertTrue(exact["matrix"][0]["usable"])
        self.assertEqual(exact["matrix"][0]["latest_result_date"], "2027-01-10")

    def test_budget_weight_and_repeat_year(self):
        paths = {"A": [45000] * 3, "B": [32000] * 3, "C": [26000] + [38000] * 3}
        results = {k: math.budget(v, 36000, 160000, "0.1") for k, v in paths.items()}
        self.assertEqual([results[k]["with_reserve"] for k in paths], [148500, 105600, 154000])
        self.assertEqual([results[k]["budget_pass"] for k in paths], [False, True, True])
        self.assertEqual(math.weighted([3, 5, 3, 5], [".35", ".30", ".20", ".15"], True)["weighted_score"],
                         math.Decimal("3.90"))
        self.assertEqual(math.weighted([4, 2, 4, 3], [".35", ".30", ".20", ".15"], True)["weighted_score"],
                         math.Decimal("3.25"))
        self.assertFalse(math.budget([26000, 26000, 38000, 38000, 38000], 36000, 160000, ".1")["budget_pass"])

    def test_language_joint_gate_and_eligibility(self):
        self.assertEqual(math.language([6, 6.5, 5.5, 6], 6.5, 6)["total_gap"], 2)
        self.assertFalse(math.language([6, 6.5, 6, 6.5], 6.5, 6)["meets_requirement"])
        self.assertTrue(math.language([6.5, 6.5, 6, 7], 6.5, 6)["meets_requirement"])
        self.assertFalse(math.eligibility(32, {"math": 4}, 29, {"math": 5})["meets_requirement"])

    def test_historical_proportions_not_probabilities(self):
        self.assertEqual(math.proportions(22, 320)["percent"], math.Decimal("6.875"))
        self.assertAlmostEqual(math.proportions(28, 230)["percent"], math.Decimal("12.17391304347826086956521739"), places=24)
        self.assertIn("not individual", math.proportions(28, 230)["interpretation"])

    def test_rank_monotonic_and_scope_separation(self):
        base = dict(year=2025, region="demo", track="physics", batch="ordinary",
                    bonus_basis="raw", rank_kind="cumulative")
        bad = [{**base, "score": 599, "rank": 27133}, {**base, "score": 593, "rank": 27085}]
        self.assertFalse(math.rank_consistency(bad)["consistent"])
        bad[1]["year"] = 2024
        self.assertTrue(math.rank_consistency(bad)["consistent"])
        with self.assertRaises(ValueError):
            math.rank_consistency([{**base, "rank_kind": "actual_person", "score": 599, "rank": 30000}])

    def test_equal_cumulative_rank_can_represent_zero_count_score_band(self):
        base = dict(year=2027, region="demo", track="physics", batch="ordinary",
                    bonus_basis="raw", rank_kind="cumulative")
        rows = [{**base, "score": 600, "rank": 20000},
                {**base, "score": 599, "rank": 20000}]
        self.assertTrue(math.rank_consistency(rows)["consistent"])
        rows[1]["rank"] = 19999
        self.assertFalse(math.rank_consistency(rows)["consistent"])

    def test_contiguous_inclusive_dates_and_defense(self):
        period = math.segments("2026-10-21", "2027-06-06", [
            ["2026-10-21", "2027-01-31"], ["2027-02-01", "2027-04-15"],
            ["2027-04-16", "2027-06-06"]])
        self.assertEqual(period["total_days"], 229)
        self.assertEqual(sum(period["segment_days"]), 229)
        with self.assertRaises(ValueError):
            math.segments("2026-10-21", "2027-06-06", [["2026-10-21", "2027-01-31"],
                                                        ["2027-02-02", "2027-06-06"]])
        self.assertFalse(math.presentation([{"id": "1", "seconds": 401, "labels": ["question"]}], 420,
                                           20, ["question", "risk"])["within_contract"])

    def test_fail_closed_bad_inputs(self):
        invalid = [
            {"operation": "language", "scores": [6, 7, 8], "mean_required": 7, "minimum_required": 6},
            {"operation": "language", "scores": [True, 6, 6, 6], "mean_required": 6, "minimum_required": 6},
            {"operation": "budget", "annual_costs": [26000], "first_year_limit": 36000, "total_limit": 160000,
             "reserve_rate": "NaN"},
            {"operation": "weighted", "scores": [3, 5], "weights": [.3, .3], "eligible": True},
            {"operation": "weighted", "scores": [3, 5], "weights": [.5, .5], "eligible": False},
            {"operation": "weekly", "weeks": [{"week": 1, "items": {"study": 9}, "declared_total": 14}], "limit": 16},
            {"operation": "weekly", "weeks": [{"week": 1, "items": {"study": 8}},
                                            {"week": 3, "items": {"study": 8}}], "limit": 16},
            {"operation": "buffers", "exams": [{"id": "E", "exam_date": "2027-02-30", "result_date": "2027-03-01"}],
             "projects": [{"id": "P", "deadline": "2027-04-01"}], "buffer_days": 7},
            {"operation": "eligibility", "total": 33, "subjects": {"english": 6}, "total_minimum": 30,
             "subject_minima": {"math": 5}},
            {"operation": "unknown"}]
        for payload in invalid:
            with self.subTest(payload=payload.get("operation")):
                with self.assertRaises(ValueError):
                    math.run(payload)

    def test_presentation_page_limit_and_required_content(self):
        pages = [{"id": str(i), "seconds": 20, "labels": ["question", "risk"]} for i in range(7)]
        self.assertFalse(math.presentation(pages, 360, maximum_pages=6)["within_contract"])
        self.assertTrue(math.presentation(pages[:6], 360, maximum_pages=6)["within_contract"])
        self.assertFalse(math.presentation(pages[:6], 360, required_labels=["comparison"])["within_contract"])

    def test_budget_exact_threshold_and_reserve_headroom(self):
        result = math.budget([26000, 38000, 38000, 38000], 36000, 160000, ".1")
        self.assertLess(result["base_headroom"], 6000)
        self.assertEqual(result["total_headroom"], 6000)
        self.assertTrue(math.budget([100, 100], 100, 220, ".1")["budget_pass"])
        self.assertFalse(math.budget(["100.01", 100], 100, 220, ".1")["budget_pass"])

    def test_missing_or_overlapping_weeks_fail(self):
        for weeks in [[], [{"week": 2, "items": {"a": 3}}],
                      [{"week": 1, "items": {"a": 3}}, {"week": 1, "items": {"b": 3}}]]:
            with self.subTest(weeks=weeks), self.assertRaises(ValueError):
                math.weekly(weeks, 10)
        with self.assertRaises(ValueError):
            math.weekly([{"week": 1, "items": {"study": 8}}], 10, 9)

    def test_precision_attack_inputs_rejected_before_calculation(self):
        invalid = [
            {"operation": "weighted", "scores": [3], "weights": ["0.99999999999999999999999999999"], "eligible": True},
            {"operation": "budget", "annual_costs": ["50", "50.00000000000000000000000000001"],
             "first_year_limit": "50", "total_limit": "100", "reserve_rate": "0"},
            {"operation": "language", "scores": ["6.49999999999999999999999999999", "6.5", "6.5", "6.5"],
             "mean_required": "6.5", "minimum_required": "6"},
            {"operation": "budget", "annual_costs": ["0E+999999"],
             "first_year_limit": 50, "total_limit": 100, "reserve_rate": 0}]
        for payload in invalid:
            with self.subTest(operation=payload["operation"]), self.assertRaises(ValueError):
                math.run(payload)
        for value in ["0E+19", "1E-19", "1.000000000000000000"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                math.number(value)

    def test_supported_precision_near_threshold_and_context_isolation(self):
        from decimal import getcontext, localcontext
        previous = getcontext().prec
        with localcontext() as ctx:
            ctx.prec = 6
            self.assertFalse(math.language(["6.49999999999999999", "6.5", "6.5", "6.5"], 6.5, 6)["meets_requirement"])
            self.assertFalse(math.budget(["50", "50.0000000000000001"], 50, 100, 0)["budget_pass"])
            with self.assertRaises(ValueError):
                math.weighted([3], ["0.999999999999999999"], True)
            self.assertEqual(ctx.prec, 6)
        self.assertEqual(getcontext().prec, previous)

    def test_numeric_rejection(self):
        for value in [True, None, [], {}, -1, "NaN", "Infinity", "-Infinity", "1e1000"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                math.number(value)
        for a, e in [(1, 0), (2, 1), (-1, 1), (1.5, 3)]:
            with self.subTest(a=a, e=e), self.assertRaises(ValueError):
                math.proportions(a, e)

    def test_invalid_json_and_duplicate_keys(self):
        for raw in ["", "[]", "{}", "{bad", '{"operation":"language","operation":"budget"}',
                    '{"operation":"language","scores":[NaN,6,6,6]}', " " * 1000001]:
            with self.subTest(length=len(raw)):
                p = subprocess.run([sys.executable, str(ROOT / "scripts" / "planning_math.py")],
                                   input=raw, capture_output=True, text=True, check=False)
                self.assertEqual(p.returncode, 2)
                self.assertFalse(json.loads(p.stdout)["ok"])
                self.assertEqual(p.stderr, "")

    def test_cli_success(self):
        p = subprocess.run([sys.executable, str(ROOT / "scripts" / "planning_math.py")],
                           input=json.dumps({"operation": "language", "scores": [6.5, 6.5, 6, 6],
                                             "mean_required": 6.5, "minimum_required": 6}),
                           capture_output=True, text=True, check=False)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["result"]["mean"], 6.25)
        self.assertFalse(json.loads(p.stdout)["result"]["meets_requirement"])

    def test_cli_does_not_echo_sensitive_input(self):
        p = subprocess.run([sys.executable, str(ROOT / "scripts" / "planning_math.py")],
                           input='{"operation":"language","scores":[true,6,6,6],"personal":"secret-example"}',
                           capture_output=True, text=True, check=False)
        self.assertEqual(p.returncode, 2)
        self.assertNotIn("secret-example", p.stdout + p.stderr)
        self.assertEqual(json.loads(p.stdout)["ok"], False)


if __name__ == "__main__":
    unittest.main()
