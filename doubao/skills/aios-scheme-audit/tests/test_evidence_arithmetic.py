"""Independent synthetic regressions; no blind-assessment project answers."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit_engine import audit
from source_index import index_source, sha256
from openpyxl import Workbook

class EvidenceArithmeticTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        text = 'force = 75 kN\narea = 2500 cm2\nlength = 120 cm\nlength2 = 300 mm\nmoment = 0.75 kN*m\nmodulus = 5000 mm3\ncapacity = 30 kN\nratio = 1 ratio\nformula describes the stated local comparison\n'
        (self.root / 'body.txt').write_text(text, encoding='utf-8')
        self.lines = text.splitlines()
        self.ledger = {'project_label':'Synthetic arithmetic only', 'as_of':'2024-06-01T12:00:00+08:00',
                       'sources':[{'id':'SRC','path':'body.txt','sha256':sha256(self.root / 'body.txt'),
                       'role':'scheme','version':'Synthetic','current':True,'available_at':'2024-05-30T12:00:00+08:00'}],
                       'expected_opinions':[], 'expected_opinion_groups':{}, 'parameters':[], 'calculations':[]}
    def tearDown(self):
        self.temp.cleanup()
    def loc(self, n):
        return {'source_id':'SRC','block_id':f'text.line.{n}','quote':self.lines[n-1]}
    def param(self, name, value, unit, n, **extra):
        p={'id':name,'key':name,'scope':'synthetic-sector','condition':'synthetic-state',
           'meaning':name,'value':value,'unit':unit,'locator':self.loc(n),**extra}
        self.ledger['parameters'].append(p)
        return p
    def calc(self, name, op, refs, unit, expected=None):
        c={'id':name,'operator':op,'operands':refs,'unit':unit,'expected':expected,'evidence':[self.loc(9)]}
        self.ledger['calculations'].append(c)
        return c
    def run_result(self):
        return audit(self.ledger,self.root)
    def test_pressure_converts_area_and_keeps_output_unit(self):
        self.param('F','75','kN',1);self.param('A','2500','cm2',2)
        self.calc('P','divide',[{'parameter_id':'F'},{'parameter_id':'A'}],'kPa','300')
        r=self.run_result()['calculations'][0]
        self.assertEqual(r['status'],'VERIFIED');self.assertEqual(float(r['computed_value']),300)
    def test_moment_modulus_chain_respects_force_length_dimensions(self):
        self.param('M','0.75','kN*m',5);self.param('W','5000','mm3',6)
        self.calc('S','divide',[{'parameter_id':'M'},{'parameter_id':'W'}],'MPa','150')
        self.param('R','1','ratio',8)
        self.calc('SC','multiply',[{'calculation_id':'S'},{'parameter_id':'R'}],'kPa','150000')
        r=self.run_result()['calculations']
        self.assertEqual(r[0]['status'],'VERIFIED');self.assertEqual(float(r[0]['computed_value']),150)
        self.assertEqual(r[1]['status'],'VERIFIED');self.assertEqual(float(r[1]['computed_value']),150000)
    def test_subtract_uses_common_units(self):
        self.param('L','120','cm',3);self.param('L2','300','mm',4)
        self.calc('DELTA','subtract',[{'parameter_id':'L'},{'parameter_id':'L2'}],'mm','900')
        r=self.run_result()['calculations'][0]
        self.assertEqual(r['status'],'VERIFIED');self.assertEqual(float(r['computed_value']),900)
    def test_square_sqrt_chain(self):
        self.param('L','120','cm',3)
        self.calc('A','square',[{'parameter_id':'L'}],'m2','1.44')
        self.calc('L2','sqrt',[{'calculation_id':'A'}],'cm','120')
        r=self.run_result()['calculations'];self.assertTrue(all(x['status']=='VERIFIED' for x in r))
    def test_wrong_recorded_value_is_conflict_not_missing_data(self):
        self.param('F','75','kN',1);self.param('A','2500','cm2',2)
        self.calc('P','divide',[{'parameter_id':'F'},{'parameter_id':'A'}],'kPa','30')
        self.assertEqual(self.run_result()['calculations'][0]['status'],'CONFLICT')
    def test_unproven_capacity_propagates_conditional(self):
        self.param('F','75','kN',1)
        self.param('C','30','kN',7,usage='capacity',applicability_verified=False,applicability_reason='Synthetic certificate identity differs')
        self.calc('UTIL','divide',[{'parameter_id':'F'},{'parameter_id':'C'}],'ratio')
        r=self.run_result()
        self.assertEqual(r['parameters'][1]['status'],'CONDITIONAL')
        self.assertEqual(r['calculations'][0]['status'],'CONDITIONAL')
        self.assertIsNone(r['calculations'][0]['actual_value'])
        self.assertEqual(float(r['calculations'][0]['computed_value']),2.5)
    def test_claimed_capacity_applicability_requires_evidence(self):
        p=self.param('C','30','kN',7,usage='capacity',applicability_verified=True)
        self.assertEqual(self.run_result()['parameters'][0]['status'],'CONDITIONAL')
        p.update(applicability_reason='Synthetic matched identity reviewed',applicability_evidence=[self.loc(7)])
        self.assertEqual(self.run_result()['parameters'][0]['status'],'VERIFIED')
    def test_dimension_error_does_not_produce_verified_result(self):
        self.param('F','75','kN',1);self.param('L','120','cm',3)
        self.calc('BAD','sum',[{'parameter_id':'F'},{'parameter_id':'L'}],'kN')
        r=self.run_result()['calculations'][0]
        self.assertEqual(r['status'],'PENDING');self.assertIsNone(r['actual_value'])
    def test_unknown_dependency_is_not_silently_zero(self):
        self.param('F','75','kN',1)
        self.calc('BAD','divide',[{'parameter_id':'F'},{'parameter_id':'missing'}],'ratio')
        r=self.run_result()['calculations'][0]
        self.assertEqual(r['status'],'PENDING');self.assertIsNone(r['computed_value'])
    def test_division_by_zero_preserves_other_results(self):
        p=self.root/'zero.txt';p.write_text('zero = 0 ratio',encoding='utf-8')
        self.ledger['sources'].append({'id':'ZERO','path':p.name,'sha256':sha256(p),'role':'record','version':'Synthetic','current':True,'available_at':'2024-05-30T12:00:00+08:00'})
        self.param('F','75','kN',1)
        self.ledger['parameters'].append({'id':'Z','key':'Z','scope':'x','condition':'x','meaning':'zero denominator','value':'0','unit':'ratio','locator':{'source_id':'ZERO','block_id':'text.line.1','quote':'zero = 0 ratio'}})
        self.calc('BAD','divide',[{'parameter_id':'F'},{'parameter_id':'Z'}],'kN')
        self.assertEqual(self.run_result()['calculations'][0]['status'],'PENDING')
    def test_arbitrary_operator_is_rejected(self):
        self.calc('BAD','execute',[{'parameter_id':'X'}],'ratio')
        self.assertRaises(ValueError,self.run_result)
    def test_xlsx_preserves_physical_locator_and_unit_header(self):
        p=self.root/'source.xlsx';w=Workbook();s=w.active;s.title='批次甲';s.append(['值 (kN)']);s.append([75]);s.append([None]);s.append([30]);w.save(p)
        idx=index_source(p);self.assertEqual(idx['read_status'],'TEXT_EXTRACTED')
        self.assertTrue(any(b['id']=='xlsx.sheet.1.cell.A4' for b in idx['blocks']))
        self.ledger['sources'][0].update(path=p.name,sha256=sha256(p),role='record')
        self.ledger['parameters']=[{'id':'F','key':'F','scope':'x','condition':'x','meaning':'force','value':'75','unit':'kN',
          'locator':{'source_id':'SRC','block_id':'xlsx.sheet.1.cell.A2','quote':'75'},
          'unit_locator':{'source_id':'SRC','block_id':'xlsx.sheet.1.cell.A1','quote':'值 (kN)'}}]
        self.assertEqual(self.run_result()['parameters'][0]['status'],'VERIFIED')
    def test_xlsx_formula_not_mistaken_for_cached_number(self):
        p=self.root/'formula.xlsx';w=Workbook();s=w.active;s['A1']='=75+1';s['A2']='kN';w.save(p)
        idx=index_source(p);self.assertEqual(idx['read_status'],'PARTIAL')
        self.ledger['sources'][0].update(path=p.name,sha256=sha256(p))
        self.ledger['parameters']=[{'id':'F','key':'F','scope':'x','condition':'x','meaning':'force','value':'75','unit':'kN',
          'locator':{'source_id':'SRC','block_id':'xlsx.sheet.1.cell.A1','quote':'=75+1'},
          'unit_locator':{'source_id':'SRC','block_id':'xlsx.sheet.1.cell.A2','quote':'kN'}}]
        self.assertEqual(self.run_result()['parameters'][0]['status'],'UNVERIFIED')
    def test_opinion_explicit_source_roles_and_substates(self):
        text='Synthetic instruction to match the field record.';p=self.root/'expert.txt';p.write_text(text,encoding='utf-8')
        self.ledger['sources'].append({'id':'EXP','path':p.name,'sha256':sha256(p),'role':'expert','version':'Synthetic','current':True,'available_at':'2024-05-30T12:00:00+08:00'})
        self.ledger['sources'][0]['role']='record'
        self.ledger.update(expected_opinions=['Q'],expected_opinion_groups={'Q':'expert'},
          opinions=[{'id':'Q','group':'expert','text':text,'locator':{'source_id':'EXP','block_id':'text.line.1','quote':text},'requirements':['field condition','another fact']}],
          reviews=[{'opinion_id':'Q','checks':[{'criterion':'field condition','target_roles':['record'],'meets':True,'assessment':'SATISFIED','reason':'Synthetic record matches criterion','evidence':[self.loc(1)]},
          {'criterion':'another fact','target_roles':['record'],'meets':False,'assessment':'CONTRADICTED','reason':'Synthetic counterevidence','evidence':[self.loc(2)]}]}])
        r=self.run_result()['opinions'][0]
        self.assertEqual(r['status'],'UNVERIFIED');self.assertEqual(r['evidence_summary'],{'satisfied':1,'contradicted':1,'insufficient':0})
        del self.ledger['reviews'][0]['checks'][0]['target_roles']
        self.assertEqual(self.run_result()['opinions'][0]['body_evidence'][0]['assessment'],'INSUFFICIENT')
    def test_numeric_cells_remain_numeric_and_quotes_remain_text(self):
        from render_reports import render, quantity
        from openpyxl import load_workbook
        self.param('F','75','kN',1);self.param('A','2500','cm2',2)
        self.calc('P','divide',[{'parameter_id':'F'},{'parameter_id':'A'}],'kPa','300')
        self.ledger['project_label']='=not-a-formula'
        result=self.run_result();render(result,self.root/'out',['audit','checklist'])
        w=load_workbook(self.root/'out'/'核查工作簿.xlsx')
        self.assertEqual(w['参数核查']['E2'].data_type,'n')
        self.assertEqual(w['算术校核']['F2'].value,300)
        self.assertIsInstance(quantity('0.1234567890123456789'),str)
        w.close()
    def test_empty_deliverables_does_not_generate_unrequested_reports(self):
        from render_reports import render
        self.assertRaises(ValueError,render,self.run_result(),self.root/'out',[])
        self.assertEqual(list((self.root/'out').iterdir()),[])
    def test_legacy_duplicate_operands_still_rejected(self):
        self.param('F','75','kN',1)
        self.ledger['calculations']=[{'id':'BAD','operator':'sum','parameter_ids':['F','F'],'unit':'kN','expected':'150','evidence':[self.loc(9)]}]
        self.assertRaises(ValueError,self.run_result)
    def test_missing_criterion_retains_explicit_insufficient_row(self):
        from test_scheme_audit import fixture
        self.ledger=fixture(self.root)
        self.ledger['reviews'][0]['checks']=[]
        r=self.run_result()['opinions'][0]
        self.assertEqual(r['body_evidence'][0]['assessment'],'INSUFFICIENT')
        self.assertEqual(r['evidence_summary']['insufficient'],1)
    def test_conditional_dependency_cannot_close_opinion(self):
        from test_scheme_audit import fixture
        self.ledger=fixture(self.root)
        p=self.ledger['parameters'][0]
        p.update(usage='capacity',applicability_verified=False,applicability_reason='Synthetic identity not established')
        r=self.run_result()
        self.assertEqual(r['opinions'][0]['status'],'UNVERIFIED')
        self.assertEqual(r['checklist'][0]['status'],'PENDING')
    def test_reply_cannot_become_verification_by_role_override(self):
        from test_scheme_audit import fixture
        self.ledger=fixture(self.root)
        self.ledger['reviews'][0]['checks'][0]['target_roles']=['reply']
        self.assertRaises(ValueError,self.run_result)

if __name__=='__main__':
    unittest.main(verbosity=2)
