import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'audit_metrics.py'
SPEC = importlib.util.spec_from_file_location('metrics_audit', SCRIPT)
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


class MetricsAuditTests(unittest.TestCase):
    def calc(self, **kwargs):
        return M.calculate({'id': 'm', **kwargs})

    def test_mib_exact(self):
        row = self.calc(op='bytes_to_mib', value='159928320', claimed='152.52')
        self.assertEqual(row['value'], '152.51953125')
        self.assertEqual(row['claim_status'], 'MATCH')

    def test_mib_incorrect_claim(self):
        row = self.calc(op='bytes_to_mib', value='159928320', claimed='152.54')
        self.assertEqual(row['claim_status'], 'MISMATCH')

    def test_excess_not_multiple(self):
        row = self.calc(op='excess_percent', actual='1.2', threshold='0.06', claimed='1900')
        self.assertEqual(row['claim_status'], 'MATCH')

    def test_zero_denominator(self):
        row = self.calc(op='ratio_percent', numerator='0', denominator='0')
        self.assertEqual(row['status'], 'UNDEFINED')
        self.assertIsNone(row['display_value'])

    def test_unknown_input(self):
        row = self.calc(op='ratio_percent', numerator='3', denominator=None)
        self.assertEqual(row['status'], 'UNKNOWN')

    def test_unknown_cannot_claim_zero(self):
        row = self.calc(op='ratio_percent', numerator='3', denominator=None, claimed='0')
        self.assertEqual(row['claim_status'], 'MISMATCH')

    def test_unknown_is_explicit_not_full_pass(self):
        result = M.audit({'metrics': [{'id': 'x', 'op': 'ratio_percent', 'numerator': '1'}]})
        self.assertTrue(result['checks_passed'])
        self.assertFalse(result['all_values_computed'])

    def test_rounding_modes(self):
        self.assertEqual(self.calc(op='difference', actual='1.005', baseline='0')['display_value'], '1.01')
        self.assertEqual(self.calc(op='difference', actual='1.005', baseline='0', rounding='ROUND_HALF_EVEN')['display_value'], '1.00')

    def test_negative_difference(self):
        self.assertEqual(self.calc(op='difference', actual='1', baseline='2')['display_value'], '-1.00')

    def test_ratio(self):
        self.assertEqual(self.calc(op='ratio_percent', numerator='3', denominator='10', places=1)['display_value'], '30.0')

    def test_duplicate_id(self):
        item = {'id': 'x', 'op': 'bytes_to_mib', 'value': '1'}
        self.assertFalse(M.audit({'metrics': [item, item]})['checks_passed'])

    def test_bad_inputs(self):
        for value in [True, 'NaN', 'Infinity', '1e999', 'not-a-number']:
            with self.subTest(value=value):
                result = M.audit({'metrics': [{'id': 'x', 'op': 'bytes_to_mib', 'value': value}]})
                self.assertFalse(result['checks_passed'])

    def test_invalid_operand_not_masked_by_unknown(self):
        result = M.audit({'metrics': [{'id': 'x', 'op': 'ratio_percent',
                                      'numerator': None, 'denominator': 'not-a-number',
                                      'claimed': None}]})
        self.assertFalse(result['checks_passed'])
        self.assertEqual(result['metrics'][0]['status'], 'ERROR')

    def test_empty_input(self):
        with self.assertRaises(ValueError):
            M.audit({'metrics': []})

    def test_cli_mismatch_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input.json'
            path.write_text(json.dumps({'metrics': [{'id': 'x', 'op': 'bytes_to_mib', 'value': '1048576', 'claimed': '2'}]}))
            proc = subprocess.run([sys.executable, str(SCRIPT), '--input', str(path)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertFalse(json.loads(proc.stdout)['checks_passed'])


if __name__ == '__main__':
    unittest.main()
