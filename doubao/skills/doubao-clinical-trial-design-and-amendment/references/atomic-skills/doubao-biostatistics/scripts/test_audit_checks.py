import tempfile
import unittest
from pathlib import Path
from audit_checks import check, profile


class AuditTests(unittest.TestCase):
    def test_dropout_and_allocation(self):
        spec={'sample_size':dict(analyzable_per_arm=31, arms=3, dropout_fraction=.15, planned_total=108)}
        self.assertEqual(check(spec)['checks'][0]['expected']['minimum_total'],111)
        self.assertEqual(check(spec)['failed'],1)
        spec['sample_size']['planned_total']=111
        self.assertEqual(check(spec)['failed'],0)

    def test_exact_integer_not_rounded_up(self):
        self.assertEqual(check({'sample_size':dict(analyzable_per_arm=28,arms=2,dropout_fraction=.3,planned_total=80)})['failed'],0)

    def test_anova_definition(self):
        spec={'anova':dict(means=[72,60,48], common_sd=22, reported_f=.315)}
        self.assertEqual(check(spec)['failed'],1)
        spec['anova']['reported_f']=.44536
        self.assertEqual(check(spec)['failed'],0)

    def test_window_boundary(self):
        v=dict(interval_days=[179,180,729,730], minimum_days=730, claimed_indices=[0,3])
        self.assertEqual(check({'window':v})['failed'],1)
        v['claimed_indices']=[3]
        self.assertEqual(check({'window':v})['failed'],0)

    def test_missing_ci_and_margin_equality(self):
        v=dict(ci=None, margin=-.1, direction='lower_above', claim_established=True)
        self.assertEqual(check({'noninferiority':v})['failed'],1)
        v['ci']=[-.1,.2]
        self.assertEqual(check({'noninferiority':v})['failed'],1)
        v['ci']=[-.09,.2]
        self.assertEqual(check({'noninferiority':v})['failed'],0)
        v.update(ci=[.1,.9],margin=1,direction='upper_below')
        self.assertEqual(check({'noninferiority':v})['failed'],0)

    def test_duration(self):
        self.assertEqual(check({'pk_sampling':dict(half_life_days=28,claimed_minimum_multiples=5,sampling_days=60)})['failed'],1)

    def test_invalid_inputs(self):
        for spec in [{},{'unknown':{}},{'anova':dict(means=[1,2],common_sd=0,reported_f=1)},
                     {'sample_size':dict(analyzable_per_arm=31,arms=3,dropout_fraction=1,planned_total=108)}]:
            with self.assertRaises(ValueError):check(spec)

    def test_profile_no_values_and_no_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'synthetic.csv';content='id,region,region\nsecret-001,A,\nsecret-002,B,C,extra\n';p.write_text(content)
            result=profile(p,'utf-8')
            self.assertEqual(result['duplicate_headers'],['region'])
            self.assertEqual(result['malformed_rows'],1)
            self.assertEqual(result['blank_counts_by_column_index'],[0,0,1])
            self.assertNotIn('secret-001',str(result))
            self.assertEqual(p.read_text(),content)


if __name__=='__main__':unittest.main()
