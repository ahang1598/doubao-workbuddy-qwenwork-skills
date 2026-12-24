"""Synthetic policy tables; none of these labels or values is a project rule."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from risk_decision import resolve


class RiskDecisionTests(unittest.TestCase):
    levels = ['C', 'B', 'A']  # deliberately reverse alphabetic order
    matrix = {'偶发': {'受伤': 'C', '严重': 'B'}, '频发': {'受伤': 'B', '严重': 'A'}}

    def call(self, l='偶发', c='严重', **kw):
        return resolve(self.levels, self.matrix, l, c, **kw)

    def test_cross_axes_not_lexical_order(self):
        self.assertEqual(self.call()['level'], 'B')
        self.assertEqual(self.call(l='频发')['level'], 'A')
        self.assertEqual(self.call(c='受伤')['level'], 'C')

    def test_floor_only_raises_when_applicable(self):
        self.assertEqual(self.call(floor='A'), {'status':'floor_applied','matrix_level':'B','floor':'A','level':'A'})
        self.assertEqual(self.call(floor='C')['level'], 'B')
        self.assertEqual(self.call(floor='B')['status'], 'matrix')

    def test_missing_axis_does_not_conjure_exact_grade(self):
        for l, c in [(None, '严重'), ('偶发', None), ('未核', '严重')]:
            self.assertEqual(self.call(l, c, floor='B'), {'status':'pending_matrix','matrix_level':None,'floor':'B','level':None})

    def test_sparse_matrix_no_interpolation(self):
        self.assertEqual(resolve(self.levels, {'偶发':{}}, '偶发', '严重')['status'], 'pending_matrix')

    def test_direct_is_not_a_computed_matrix_grade(self):
        self.assertEqual(resolve(self.levels, {}, direct='A'), {'status':'direct','matrix_level':None,'floor':None,'level':'A'})

    def test_contradictory_binding_rules_remain_unresolved(self):
        self.assertEqual(self.call(floor='A', direct='B')['status'], 'rule_conflict')
        self.assertIsNone(self.call(floor='A', direct='B')['level'])

    def test_unknown_grades_and_malformed_axes_rejected(self):
        for args in [([], {}), (['A','A'],{}), (self.levels,{'x':{'y':'X'}}), (self.levels,{'x':[]})]:
            with self.assertRaises(ValueError): resolve(*args)
        with self.assertRaises(ValueError): self.call(floor='X')
        with self.assertRaises(ValueError): self.call(l=[])
