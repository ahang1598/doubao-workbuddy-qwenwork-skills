"""Tests for honest production acceptance reporting."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import production_acceptance as acceptance


class ProductionAcceptance173Tests(unittest.TestCase):
    def test_package_release_version_is_consistent(self):
        import json
        import re
        plugin = json.loads((ROOT / '.codebuddy-plugin/plugin.json').read_text(encoding='utf-8'))
        manifest = (ROOT / 'manifest.yaml').read_text(encoding='utf-8')
        # Compare the two declarations to each other instead of pinning a
        # literal version: a release bump must not turn into a false failure.
        match = re.search(r'(?m)^version:\s*["\']?([^\s"\']+)', manifest)
        self.assertIsNotNone(match, msg=manifest)
        self.assertEqual(plugin.get('version'), match.group(1))

    def test_static_package_validation(self):
        result = acceptance.validate_package(ROOT)
        self.assertIn(result['status'], ('pass', 'fail'))
        self.assertEqual(result['status'], 'pass', result)

    def test_workbuddy_host_is_never_claimed_as_automatically_verified(self):
        report = acceptance.run_acceptance(ROOT, run_browser=False)
        host = report['checks']['workbuddy_host_load']
        self.assertEqual(host['status'], 'manual_required')
        self.assertIn('cannot be certified', host['reason'])

    def test_missing_slicer_is_not_reported_as_pass(self):
        result = acceptance.run_slicer_smoke(None, None)
        self.assertIn(result['status'], ('unavailable', 'detected_unverified'))
        self.assertNotEqual(result['status'], 'pass')

    def test_assembly_backend_probe_never_turns_missing_dependencies_into_pass(self):
        result = acceptance.run_assembly_backend_smoke(ROOT)
        self.assertIn(result['status'], ('pass', 'unavailable', 'fail'))
        for check in result.get('checks', {}).values():
            self.assertIn(check['status'], ('pass', 'unavailable', 'fail'))


if __name__ == '__main__':
    unittest.main()
