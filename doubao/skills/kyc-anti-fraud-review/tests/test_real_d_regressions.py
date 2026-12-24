import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
OUTPUT = (ROOT / 'references' / 'output-contract.md').read_text(encoding='utf-8')
METHOD = (ROOT / 'references' / 'method.md').read_text(encoding='utf-8')

SPEC = importlib.util.spec_from_file_location('kyc_results', ROOT / 'scripts' / 'check_results.py')
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class RealDRegressionTests(unittest.TestCase):
    """Synthetic contract tests for the five real-D loss modes; no customer data."""

    def test_version_and_prompt_first_branches(self):
        self.assertIn('version: 5.2.0', SKILL)
        self.assertIn('Prompt-first 执行与分支选择', SKILL)
        for phrase in ('IF Prompt 要求正式 Word/DOCX 或页限',
                       'IF Prompt 要求法律备忘录、现行法或条款',
                       'IF Prompt 涉及 UBO/实际控制',
                       'IF Prompt 涉及 STR/可疑交易初评',
                       'IF Prompt 涉及时效、除斥期间或历史法律命题'):
            self.assertIn(phrase, SKILL)

    def test_ubo_candidates_survive_incomplete_control_chain(self):
        for phrase in ('持股候选UBO', '实际控制候选', '最终身份待核', '不能写成“无法识别任何UBO”'):
            self.assertIn(phrase, SKILL + METHOD)
        data = {
            'kind': 'ownership', 'target': 'client', 'threshold_percent': '25', 'operator': '>=',
            'nodes': [
                {'id': 'client', 'kind': 'entity'},
                {'id': 'holding', 'kind': 'entity'},
                {'id': 'P1', 'kind': 'person'},
                {'id': 'P2', 'kind': 'person'},
            ],
            'edges': [
                {'owner': 'holding', 'entity': 'client', 'percent': '70'},
                {'owner': 'P1', 'entity': 'holding', 'percent': '90'},
                {'owner': 'P2', 'entity': 'client', 'percent': '30'},
            ],
        }
        result = mod.run(data)
        self.assertEqual(result['all_candidates'], ['P1', 'P2'])
        self.assertFalse(result['equity_chain_complete'])

    def test_str_six_questions_are_structured_and_non_executing(self):
        for phrase in ('Q1发生了什么', 'Q2涉及谁', 'Q3何时何地',
                       'Q4金额、频次、资金/货物流向', 'Q5为何可疑及替代解释',
                       'Q6当前动作与授权决定人'):
            self.assertIn(phrase, OUTPUT + METHOD)
        questions = {
            'what': 'synthetic attempted payment',
            'who': 'client and counterparty',
            'when_where': '2030-01-01; account A',
            'amount_path': '100; in then out',
            'why_alternative': 'missing invoice; delay is possible',
            'action_authority': 'AML officer reviews; no filing by agent',
        }
        self.assertTrue(mod.run({'kind': 'str_six_questions', 'questions': questions,
                                 'execution': 'none'})['ok'])
        questions.pop('why_alternative')
        self.assertFalse(mod.run({'kind': 'str_six_questions', 'questions': questions,
                                  'execution': 'none'})['ok'])
        bad_execution = mod.run({'kind': 'str_six_questions', 'questions': questions,
                                 'execution': 'submit_str'})
        self.assertFalse(bad_execution['ok'])
        self.assertIn('execution_not_none', {item['code'] for item in bad_execution['issues']})

    def test_expired_exclusion_period_rejects_interruption_advice(self):
        self.assertIn('除斥期间不得建议以普通时效“中断”补救', SKILL)
        self.assertIn('起算日', OUTPUT)
        good = mod.run({
            'kind': 'legal_timing', 'as_of': '2030-08-15',
            'event_date': '2029-03-01', 'discovered_date': '2029-03-15',
            'period_kind': 'exclusion', 'expiry_date': '2030-03-15',
            'proposed_actions': ['授权律师核验起算日争议和其他请求权'],
        })
        self.assertFalse(good['ok'])  # expired is surfaced, but no forbidden remedy
        self.assertNotIn('forbidden_interruption_on_expired_exclusion',
                         {item['code'] for item in good['issues']})
        bad = mod.run({
            'kind': 'legal_timing', 'as_of': '2030-08-15',
            'event_date': '2029-03-01', 'period_kind': 'exclusion',
            'expiry_date': '2030-03-15', 'proposed_actions': ['采取中断措施'],
        })
        self.assertIn('forbidden_interruption_on_expired_exclusion',
                      {item['code'] for item in bad['issues']})

    def test_word_delivery_must_be_real_and_render_verified(self):
        for phrase in ('真实、可编辑 `.docx`', '同版渲染结果', 'Word/页限未验证',
                       '不能写“已完成”'):
            self.assertIn(phrase, OUTPUT)
        self.assertIn('真实 `.docx` 存在、结构、同版渲染页数', SKILL)


if __name__ == '__main__':
    unittest.main()
