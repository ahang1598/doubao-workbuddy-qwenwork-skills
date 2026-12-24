import json
import unittest
from pathlib import Path


class OutcomeEvalInventoryTests(unittest.TestCase):
    def test_v51_suite_has_six_result_level_cases(self):
        path = Path(__file__).parents[1] / "evals" / "v51_gsb_regression.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["skill_name"], "code-index-lsp-engineering")
        self.assertEqual(len(data["evals"]), 6)
        self.assertEqual(len({item["id"] for item in data["evals"]}), 6)
        for item in data["evals"]:
            self.assertTrue(item["prompt"].strip())
            self.assertGreaterEqual(len(item["assertions"]), 3)
            self.assertTrue(all(isinstance(x, str) and x.strip() for x in item["assertions"]))


if __name__ == "__main__":
    unittest.main()
