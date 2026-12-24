"""Synthetic arithmetic regression for the bundled score_mean CLI."""
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'score_mean.py'


class ScoreMeanTest(unittest.TestCase):
    def run_case(self, args, exit_code, *fragments):
        result = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=8)
        self.assertEqual(result.returncode, exit_code, result.stdout + result.stderr)
        self.assertNotIn('Traceback', result.stdout + result.stderr)
        for fragment in fragments:
            self.assertIn(fragment, result.stdout + result.stderr)

    def test_equal_weight_na(self):
        self.run_case(['--scores', '3,NA,2,1', '--names', '开场,挖需,产品,异议'], 0, '实算舍入均值=2.0', '剔除 NA 维度 1')

    def test_weighted_exact_mean(self):
        self.run_case(['--scores', '3,NA,2', '--weights', '2,1', '--names', '开场,挖需,产品', '--decimals', '2'], 0, '精确均值=8/3', '实算舍入均值=2.67')

    def test_rounding(self):
        for score, expected in [('2.45', '2.5'), ('0.05', '0.1'), ('2.15', '2.2')]:
            with self.subTest(score=score):
                self.run_case(['--scores', score], 0, f'实算舍入均值={expected}')

    def test_reported(self):
        self.run_case(['--scores', '4,2', '--reported', '3'], 0, '比对通过')
        self.run_case(['--scores', '1.5,1,2,1.5,1,1', '--reported', '1.4'], 3, '比对不一致')

    def test_bad_weights(self):
        for args in [['--weights', ''], ['--weights', '0,0'], ['--weights=-1,2'], ['--weights', '1']]:
            with self.subTest(args=args):
                self.run_case(['--scores', '3,1', *args], 2)

    def test_bad_names(self):
        for name in ['', ' , ', 'a', 'a,\x1bb', 'a,' + 'b'*129, 'a,\nb', 'a,b\t', 'a,\u0085b', 'a,b\u009b']:
            with self.subTest(name=name):
                self.run_case(['--scores', '3,1', '--names', name], 2)

    def test_invalid_scores(self):
        for scores in ['', '1,,2', 'NA,N/A', 'NaN', 'Infinity', '-1', '1e101', '1'*65]:
            with self.subTest(scores=scores[:15]):
                self.run_case(['--scores', scores], 2)

    def test_resource_bound(self):
        self.run_case(['--scores', ','.join(['1']*257)], 2, '分项数量超过')
        self.run_case(['--scores', '1', '--names', 'a'*32769], 2, '总长度超过')

    def test_negative_reported_display(self):
        self.run_case(['--scores', '0', '--reported=-0.5'], 3, '正文总分 -0.5')

    def test_decimals_and_reported_empty(self):
        self.run_case(['--scores', '1', '--decimals', '11'], 2)
        self.run_case(['--scores', '1', '--reported', ''], 2)

    def test_na_is_not_zero(self):
        self.run_case(['--scores', '0,NA,2'], 0, '有效维度 n=2', '实算舍入均值=1.0')


if __name__ == '__main__':
    unittest.main()
