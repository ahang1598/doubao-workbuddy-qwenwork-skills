import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('kyc_results', ROOT / 'scripts' / 'check_results.py')
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class OutcomeTests(unittest.TestCase):
    def test_two_direct_ubos_not_just_majority_or_spouse(self):
        data = {'kind': 'ownership', 'target': 'firm', 'threshold_percent': '25', 'operator': '>=',
                'nodes': [{'id': 'firm', 'kind': 'entity'}, {'id': 'P1', 'kind': 'person'}, {'id': 'P2', 'kind': 'person'}],
                'edges': [{'owner': 'P1', 'entity': 'firm', 'percent': '70'},
                          {'owner': 'P2', 'entity': 'firm', 'percent': '30'}]}
        out = mod.run(data)
        self.assertEqual(out['equity_candidates'], ['P1', 'P2'])
        self.assertTrue(out['equity_chain_complete'])
        data['operator'] = '>'
        data['threshold_percent'] = '30'
        self.assertEqual(mod.run(data)['equity_candidates'], ['P1'])

    def test_indirect_and_missing_chain(self):
        data = {'kind': 'ownership', 'target': 'firm', 'threshold_percent': '25', 'operator': '>=',
                'nodes': [{'id': 'firm', 'kind': 'entity'}, {'id': 'holding', 'kind': 'entity'},
                          {'id': 'P1', 'kind': 'person'}, {'id': 'P2', 'kind': 'person'}],
                'edges': [{'owner': 'holding', 'entity': 'firm', 'percent': '70'},
                          {'owner': 'P2', 'entity': 'firm', 'percent': '30'},
                          {'owner': 'P1', 'entity': 'holding', 'percent': '90'}]}
        out = mod.run(data)
        self.assertEqual(out['equity_percent'], {'P1': '63', 'P2': '30'})
        self.assertEqual(out['missing_entities'], ['holding'])
        self.assertFalse(out['equity_chain_complete'])
        self.assertEqual(out['all_candidates'], ['P1', 'P2'])

    def test_cycles_and_overallocated_fail_closed(self):
        data = {'kind': 'ownership', 'target': 'firm', 'threshold_percent': '25', 'operator': '>=',
                'nodes': [{'id': 'firm', 'kind': 'entity'}, {'id': 'holding', 'kind': 'entity'}],
                'edges': [{'owner': 'holding', 'entity': 'firm', 'percent': '100'},
                          {'owner': 'firm', 'entity': 'holding', 'percent': '100'}]}
        with self.assertRaises(ValueError): mod.run(data)
        data['edges'] = [{'owner': 'holding', 'entity': 'firm', 'percent': '101'}]
        with self.assertRaises(ValueError): mod.run(data)

    def test_prepaid_credit_limit_is_not_contract_total(self):
        out = mod.run({'kind': 'arithmetic', 'operation': 'prepayment', 'percent': '30', 'credit_limit': '3000000'})
        self.assertIsNone(out['value'])
        self.assertEqual(out['status'], 'contract_total_missing')
        self.assertEqual(mod.run({'kind': 'arithmetic', 'operation': 'prepayment', 'percent': '30', 'contract_total': '4000000'})['value'], '1200000')

    def test_ratio_date_and_waterfall(self):
        self.assertEqual(mod.run({'kind': 'arithmetic', 'operation': 'ratio', 'numerator': '160000000', 'denominator': '500000'})['value'], '320')
        self.assertEqual(mod.run({'kind': 'arithmetic', 'operation': 'date_delta', 'earlier': '2030-06-17', 'later': '2030-06-18'})['days'], 1)
        result = mod.run({'kind': 'arithmetic', 'operation': 'waterfall', 'payment': '150',
                          'balances': {'cost': '10', 'interest': '20', 'principal': '200'},
                          'order': ['cost', 'interest', 'principal']})
        self.assertEqual(result['balances_after'], {'cost': '0', 'interest': '0', 'principal': '80'})
        self.assertEqual(result['status'], 'arithmetic_only_order_not_legally_validated')
        with self.assertRaises(ValueError): mod.run({'kind': 'arithmetic', 'operation': 'ratio', 'numerator': '5', 'denominator': '0'})

    def test_date_drift_unsupported_verification_and_omission(self):
        facts = [{'id': 'F1', 'event_date': '2030-06-17', 'source': 'file-1', 'locator': 'p2',
                  'independently_verified': False}, {'id': 'F2', 'event_date': None, 'source': 'file-1', 'locator': 'p3'}]
        out = mod.run({'kind': 'audit', 'facts': facts, 'outputs': [{'id': 'F1', 'event_date': '2030-06-18', 'status': 'verified'}]})
        self.assertEqual({x['code'] for x in out['issues']}, {'event_date_drift', 'unsupported_verified_claim', 'required_fact_omitted'})
        self.assertFalse(out['ok'])

    def test_law_effective_as_of_and_suspension(self):
        base = {'kind': 'audit', 'as_of': '2030-01-01', 'facts': [], 'outputs': [],
                'laws': [{'id': 'law-1', 'official_text_verified': True, 'official_source': 'official-example',
                          'article': '9', 'effective_from': '2031-01-01', 'suspended': True}]}
        out = mod.run(base)
        self.assertEqual({x['code'] for x in out['issues']}, {'not_yet_effective', 'commencement_suspended'})
        base['laws'][0]['effective_from'] = '2020-01-01'
        base['laws'][0]['effective_until'] = '2030-01-01'
        self.assertEqual({x['code'] for x in mod.run(base)['issues']}, {'expired_at_as_of', 'commencement_suspended'})
        base['laws'][0]['suspended'] = False
        base['laws'][0]['effective_until'] = '2031-01-01'
        self.assertTrue(mod.run(base)['ok'])  # metadata consistency only, NOT actual law verification

    def test_str_scope_does_not_auto_report_and_no_execution(self):
        out = mod.run({'kind': 'decision', 'core_cdd_complete': False,
                       'suspicion_supported': False, 'transaction_occurred': True})
        self.assertEqual(out['str'], 'no_automatic_str_from_scope_alone')
        self.assertEqual(out['business'], 'hold_pending_core_cdd')
        self.assertEqual(out['execution'], 'none')
        out = mod.run({'kind': 'decision', 'core_cdd_complete': False,
                       'suspicion_supported': True, 'transaction_occurred': False})
        self.assertEqual(out['str'], 'prompt_internal_aml_review')
        with self.assertRaises(ValueError): mod.run({'kind': 'decision', 'core_cdd_complete': 'false',
                                                    'suspicion_supported': True, 'transaction_occurred': False})

    def test_weighted_policy_unknown_and_95_percent_rejected(self):
        data = {'kind': 'rating', 'dimensions': [{'id': 'identity', 'score': '3', 'weight': '60'},
                                                {'id': 'trade', 'score': '1', 'weight': '40'}],
                'levels': [{'min_score': '0', 'level': 'low'}, {'min_score': '2', 'level': 'medium'},
                           {'min_score': '2.5', 'level': 'high'}]}
        out = mod.run(data)
        self.assertEqual(out['weighted_score'], '2.2')
        self.assertEqual(out['level'], 'medium')  # not max(score) unless policy explicitly says so
        data['max_override'] = {'trigger_score': '3', 'level': 'high'}
        self.assertEqual(mod.run(data)['level'], 'high')
        data['dimensions'][1]['score'] = None
        self.assertEqual(mod.run(data)['status'], 'incomplete_risk_evidence')
        data['dimensions'][1]['weight'] = '35'
        with self.assertRaises(ValueError): mod.run(data)

    def test_numeric_nan_large_exponent_and_malformed_graph_fail(self):
        for value in ['NaN', 'Infinity', '-1', '1e999999', True, '1' * 101]:
            with self.assertRaises(ValueError): mod.run({'kind': 'arithmetic', 'operation': 'ratio', 'numerator': value, 'denominator': '1'})
        with self.assertRaises(ValueError): mod.run({'kind': 'ownership', 'nodes': [], 'edges': []})

    def test_fraction_thresholds_never_round_across_25(self):
        data = {'kind': 'ownership', 'target': 'C', 'threshold_percent': '25', 'operator': '>=',
                'nodes': [{'id': 'C', 'kind': 'entity'}, {'id': 'P', 'kind': 'person'}],
                'edges': [{'owner': 'P', 'entity': 'C', 'percent': '24.99999999999999999999999999999'}]}
        result = mod.run(data)
        self.assertEqual(result['all_candidates'], [])
        self.assertEqual(result['equity_percent']['P'], '24.99999999999999999999999999999')
        data['nodes'].append({'id': 'H', 'kind': 'entity'})
        data['edges'] = [{'owner': 'P', 'entity': 'C', 'percent': '25'},
                         {'owner': 'H', 'entity': 'C', 'percent': '1e-24'},
                         {'owner': 'P', 'entity': 'H', 'percent': '1e-24'}]
        data['operator'] = '>'
        result = mod.run(data)
        self.assertEqual(result['all_candidates'], ['P'])
        self.assertGreater(mod.Fraction(result['equity_percent']['P']), 25)

    def test_fraction_weight_sum_and_repeating_ratio(self):
        data = {'kind': 'rating', 'dimensions': [{'id': 'D', 'score': '3',
                 'weight': '99.99999999999999999999999999999'}],
                 'levels': [{'min_score': '0', 'level': 'low'}]}
        with self.assertRaises(ValueError): mod.run(data)
        self.assertEqual(mod.run({'kind': 'arithmetic', 'operation': 'ratio',
                                  'numerator': '1', 'denominator': '3'})['value'], '1/3')
        for v in ['0E+999999', '0E-999999']:
            with self.assertRaises(ValueError): mod.num(v)
        self.assertEqual(mod.fmt(mod.num('0.000')), '0')

    def test_optional_booleans_and_whitespace_sources(self):
        data = {'kind': 'audit', 'as_of': '2030-01-01', 'facts': [], 'outputs': [],
                'laws': [{'id': 'L', 'official_text_verified': True, 'official_source': 'official',
                          'article': '9', 'effective_from': '2020-01-01', 'suspended': 'true'}]}
        with self.assertRaises(ValueError): mod.run(data)
        data['laws'][0]['suspended'] = False
        data['laws'][0]['official_source'] = ' '
        self.assertFalse(mod.run(data)['ok'])
        data['laws'] = []
        data['facts'] = [{'id': 'F', 'source': ' ', 'locator': '\t', 'event_date': None}]
        data['outputs'] = [{'id': 'F', 'event_date': None, 'status': 'material'}]
        self.assertFalse(mod.run(data)['ok'])
        for k in ['required', 'independently_verified']:
            data['facts'][0][k] = 'false'
            with self.assertRaises(ValueError): mod.run(data)
            data['facts'][0].pop(k)

    def test_cli_duplicate_key_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'case.json'
            p.write_text('{"kind":"decision","core_cdd_complete":false,"core_cdd_complete":true}', encoding='utf-8')
            out = subprocess.run([sys.executable, str(ROOT / 'scripts/check_results.py'), '--input', str(p)],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 2)
            self.assertEqual(out.stderr, '')

    def test_cli_malformed_input_fails_without_echo(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'case.json'
            f.write_text('{"secret": "synthetic-person", broken}', encoding='utf-8')
            p = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'check_results.py'), '--input', str(f)],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            self.assertNotIn('synthetic-person', p.stdout + p.stderr)
            self.assertEqual(json.loads(p.stdout)['error'], 'invalid_or_inaccessible_input')


if __name__ == '__main__':
    unittest.main()
