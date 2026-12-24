"""Synthetic evidence regressions; no production drawing quantities or answers."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from ledger_engine import evaluate, LedgerError
from quantity_workbook import make_workbook, build


class EvidenceTests(unittest.TestCase):
    def base(self):
        return json.loads((Path(__file__).parent / 'fixtures' / '10-excel.json').read_text())

    def count_case(self):
        d = self.base()
        p = d['parameters'][0]
        p.update(value='2', unit='count')
        p['semantics'].update(quantity_kind='count', axis='none', frame='none',
                              extent='not_applicable', role='visible_instances')
        d['parameters'] = [p]
        d['calculations'] = []
        d['items'][0]['quantity_node'] = p['id']
        d['items'] = [d['items'][0]]
        sid = p['sources'][0]
        d['observations'] = [
            {'id': 'O1', 'source_ids': [sid], 'locator': 'synthetic p1 left',
             'original_mark': 'device M', 'interpretation': 'physical_instance',
             'object_id': 'DEVICE_A', 'identity_evidence': 'direct label on synthetic device'},
            {'id': 'O2', 'source_ids': [sid], 'locator': 'synthetic p1 right',
             'original_mark': 'device type, model absent', 'interpretation': 'physical_instance',
             'object_id': 'DEVICE_B', 'identity_evidence': 'synthetic legend confirms type only'}]
        p['observation_ids'] = ['O1', 'O2']
        return d

    def test_verified_local_region_survives_unread_file_region(self):
        d = self.base()
        unread = copy.deepcopy(d['sources'][0])
        unread.update(id='UNREAD_REGION', locator='synthetic other page unread', read_status='unreadable')
        d['sources'].append(unread)
        r = evaluate(d)
        self.assertEqual(r['calculations'][0]['state'], 'Confirmed')
        self.assertNotIn('UNREAD_REGION', r['calculations'][0]['sources'])

    def test_unknown_dimension_leaves_independent_count_confirmed(self):
        d = self.base()
        count = copy.deepcopy(d['parameters'][0])
        count.update(id='count_only', value='2', unit='count')
        count['semantics'].update(quantity_kind='count', role='count', axis='none',
                                  frame='none', extent='not_applicable')
        d['parameters'].append(count)
        d['parameters'][1].update(value=None, state='Unknown', reason='synthetic missing dimension')
        r = evaluate(d)
        self.assertEqual(r['_results']['count_only'].state, 'Confirmed')
        self.assertEqual(str(r['_results']['count_only'].value), '2')
        self.assertIsNone(r['calculations'][0]['value'])

    def test_confirmed_type_with_missing_model_can_count_instances(self):
        d = self.count_case()
        r = evaluate(d)
        self.assertEqual(r['parameters'][0]['state'], 'Confirmed')
        self.assertEqual(r['parameters'][0]['value'], '2')
        self.assertNotIn('model', r['parameters'][0]['semantics'])

    def test_unresolved_symbol_never_becomes_physical_total(self):
        d = self.count_case()
        d['observations'][1]['interpretation'] = 'unresolved'
        r = evaluate(d)
        self.assertEqual(r['parameters'][0]['state'], 'Unknown')
        self.assertIsNone(r['parameters'][0]['value'])

    def test_same_object_projection_not_double_counted(self):
        d = self.count_case()
        d['observations'][1]['object_id'] = 'DEVICE_A'
        with self.assertRaisesRegex(LedgerError, 'UNIQUE_PHYSICAL_INSTANCES'):
            evaluate(d)
        d['parameters'][0]['value'] = '1'
        self.assertEqual(evaluate(d)['parameters'][0]['value'], '1')

    def test_observation_source_joins_parameter_and_item_trace(self):
        d = self.count_case()
        s = copy.deepcopy(d['sources'][0])
        s.update(id='LEGEND', locator='synthetic legend p2')
        d['sources'].append(s)
        d['observations'][1]['source_ids'] = ['LEGEND']
        r = evaluate(d)
        self.assertIn('LEGEND', r['parameters'][0]['sources'])
        self.assertIn('LEGEND', r['items'][0]['source_refs'])

    def test_unlinked_observation_unknown_source_rejected(self):
        d = self.base()
        d['observations'] = [{'id': 'ORPHAN', 'source_ids': ['NO_SUCH_SOURCE'],
                              'locator': 'synthetic p1', 'original_mark': 'candidate',
                              'interpretation': 'unresolved'}]
        with self.assertRaisesRegex(LedgerError, 'observation references unknown source'):
            evaluate(d)

    def test_observation_view_preserves_literal_and_link(self):
        d = self.count_case()
        d['observations'][0]['original_mark'] = '=HYPERLINK("invalid://synthetic")'
        w = make_workbook(d, evaluate(d))
        self.addCleanup(w.close)
        self.assertEqual(w['Observations']['D2'].data_type, 's')
        self.assertEqual(w['Observations']['H2'].value, d['parameters'][0]['id'])
        self.assertEqual(w['Observations']['F3'].value, 'DEVICE_B')

    def test_unlinked_candidate_kept_without_changing_quantity(self):
        d = self.base()
        d['observations'] = [{'id': 'CANDIDATE', 'source_ids': [d['sources'][0]['id']],
                              'locator': 'synthetic p1 edge', 'original_mark': 'unclear box',
                              'interpretation': 'unresolved'}]
        r = evaluate(d)
        w = make_workbook(d, r)
        self.addCleanup(w.close)
        self.assertEqual(r['calculations'][0]['state'], 'Confirmed')
        self.assertEqual(w['Observations']['H2'].value, '')

    def test_export_with_observations_keeps_formula_verification(self):
        d = self.count_case()
        with tempfile.TemporaryDirectory() as root:
            r, v = build(d, Path(root) / 'book')
            self.assertEqual(v['structure_and_formulas'], 'PASS')
            self.assertEqual(v['excel_engine_execution'], 'NOT_EXECUTED_BY_THIS_SCRIPT')
            self.assertEqual(r['parameters'][0]['value'], '2')


if __name__ == '__main__':
    unittest.main()
