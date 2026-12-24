import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from ledger_engine import evaluate
class ScopeTests(unittest.TestCase):
 def base(self):return json.loads((Path(__file__).parent/'fixtures'/'10-excel.json').read_text(encoding='utf-8'))
 def test_floor_label_not_counted_as_equipment(self):
  d=self.base();p=d['parameters'][0];d['observations']=[{'id':'O','source_ids':p['sources'],'locator':'synthetic region','original_mark':'(7F)','interpretation':'floor_label'}];p['observation_ids']=['O'];r=evaluate(d);self.assertEqual(r['parameters'][0]['state'],'Unknown');self.assertIsNone(r['parameters'][0]['value'])
 def test_scope_mismatch_cannot_be_subtracted(self):
  d=self.base();ids=[p['id'] for p in d['parameters']];s={'object_set':['X'],'floor_set':['F1'],'activity':'install','measure_rule':'count','revision':'R'}
  d['comparisons']=[{'id':'CMP','measured_node':ids[0],'declared_node':ids[0],'measured_scope':s,'declared_scope':{**s,'floor_set':['F1','F2']}}];self.assertIsNone(evaluate(d)['comparisons'][0]['difference'])
 def test_equal_scope_allows_zero_difference(self):
  d=self.base();i=d['parameters'][0]['id'];s={'object_set':['X'],'floor_set':['F1'],'activity':'install','measure_rule':'count','revision':'R'};d['comparisons']=[{'id':'CMP','measured_node':i,'declared_node':i,'measured_scope':s,'declared_scope':s}];self.assertEqual(evaluate(d)['comparisons'][0]['difference'],'0')
 def test_difference_formula_guards_scope_after_values_are_entered(self):
  from quantity_workbook import make_workbook,formula_cache_expectations
  d=self.base();i=d['parameters'][0]['id'];s={'object_set':['X'],'floor_set':['F1'],'activity':'install','measure_rule':'count','revision':'R'};d['comparisons']=[{'id':'CMP','measured_node':i,'declared_node':i,'measured_scope':s,'declared_scope':{**s,'floor_set':['F2']}}];r=evaluate(d);w=make_workbook(d,r);self.assertIn('F2=TRUE',w['Comparisons']['I2'].value);self.assertIn('D2=E2',w['Comparisons']['I2'].value);self.assertIsNone(formula_cache_expectations(d,r,w)[('Comparisons','I2')]);w.close()
 def test_continuous_object_cannot_be_multiplied_into_instances(self):
  d=self.base();n=d['calculations'][0];deps=list(n['requires']);n.update(repeat_factor_id=deps[0],repeat_basis='continuous_object',repeat_evidence='Synthetic record shows the same object through several levels');r=evaluate(d);self.assertEqual(r['calculations'][0]['state'],'Conflict');self.assertIsNone(r['calculations'][0]['value'])
 def test_unknown_symbol_value_not_exported_as_number(self):
  from quantity_workbook import make_workbook
  d=self.base();p=d['parameters'][0];d['observations']=[{'id':'O','source_ids':p['sources'],'locator':'synthetic region','original_mark':'unknown marker','interpretation':'unresolved'}];p['observation_ids']=['O'];r=evaluate(d);w=make_workbook(d,r);self.assertIsNone(w['Parameters']['B2'].value);w.close()
if __name__=='__main__':unittest.main()
