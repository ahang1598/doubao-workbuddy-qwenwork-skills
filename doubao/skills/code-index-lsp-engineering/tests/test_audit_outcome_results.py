import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "audit_outcome_results.py"
spec = importlib.util.spec_from_file_location("audit_outcome_results", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(module)
audit_results = module.audit_results


class OutcomeResultsTests(unittest.TestCase):
    def test_completed_grade_requires_evidence(self):
        suite = {"evals": [{"id": "E1", "assertions": ["version pin", "effective workspace"]}]}
        good = {"results": [{
            "eval_id": "E1", "run_id": "RUN-1", "model": "model", "version": "v1",
            "assertions": [
                {"text": "version pin", "passed": True, "evidence": "contract:version"},
                {"text": "effective workspace", "passed": True, "evidence": "test:overlay"}
            ], "overall_pass": True
        }]}
        self.assertEqual(audit_results(suite, good), [])
        good["results"][0]["assertions"][1]["evidence"] = ""
        self.assertTrue(audit_results(suite, good))


if __name__ == "__main__":
    unittest.main()
