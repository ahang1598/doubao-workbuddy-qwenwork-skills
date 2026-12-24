import copy,hashlib,json,sys,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from source_index import index_source,sha256
from audit_engine import audit,normalized
from render_reports import render,verify_outputs,docx_write,read_docx
from openpyxl import load_workbook

def fixture(root):
 texts={'body':'depth = 4.6 m\nsupport spacing = 900 mm\nmonitoring alarm = 18 mm\n','expert':'Correct excavation depth and cross-reference.\n','supervisor':'Include the monitoring alarm in the scheme.\n','reply':'We promise to revise depth and monitoring.\n','rule':'Synthetic standard clause R.7 requires project-specific monitoring.\n'}
 sources=[]
 for sid,text in texts.items():
  p=root/(sid+'.txt');p.write_text(text);sources.append({'id':sid,'path':p.name,'sha256':sha256(p),'role':{'body':'scheme','rule':'standard'}.get(sid,sid),'version':'R9','current':True,'available_at':'2024-04-05T09:00:00+08:00'})
 loc=lambda sid,n,q:{'source_id':sid,'block_id':f'text.line.{n}','quote':q}
 d={'project_label':'Independent synthetic support audit','discipline':'excavation','as_of':'2024-04-06T12:00:00+08:00','sources':sources,'parameters':[{'id':'PD','key':'excavation_depth','scope':'sector-Z','condition':'stage-beta','meaning':'net excavation depth','value':'4.6','unit':'m','locator':loc('body',1,'depth = 4.6 m')}], 'expected_opinions':['EX-K7','SV-M8'],'expected_opinion_groups':{'EX-K7':'expert','SV-M8':'supervisor'},'opinions':[{'id':'EX-K7','group':'expert','text':texts['expert'].strip(),'locator':loc('expert',1,texts['expert'].strip()),'requirements':['depth correction'],'parameter_ids':['PD']},{'id':'SV-M8','group':'supervisor','text':texts['supervisor'].strip(),'locator':loc('supervisor',1,texts['supervisor'].strip()),'requirements':['monitoring alarm']}], 'reviews':[{'opinion_id':'EX-K7','promise':texts['reply'].strip(),'promise_locator':loc('reply',1,texts['reply'].strip()),'checks':[{'criterion':'depth correction','meets':True,'reason':'Synthetic reviewer sees the requested depth in the current body.','evidence':[loc('body',1,'depth = 4.6 m')]}],'recommendation':'Recheck all related stage calculations.'},{'opinion_id':'SV-M8','checks':[{'criterion':'monitoring alarm','meets':True,'reason':'Alarm explicitly appears in current body.','evidence':[loc('body',3,'monitoring alarm = 18 mm')]}]}], 'standards':[{'id':'R-SYN','name':'Synthetic rule','identifier':'SYN-R','version':'2024','clause':'R.7','jurisdiction':'synthetic jurisdiction','scope_reason':'Synthetic test only','official_source_url':'https://standards.example.invalid/synthetic','official_source_verified':True,'scope_applicability_verified':True,'effective_from':'2024-01-01T00:00:00+08:00','locator':loc('rule',1,texts['rule'].strip())}],'checklist':[{'id':'C-M','topic':'monitoring','scope':'sector-Z','condition':'stage-beta','author_assessment':'SUPPORTED','reason':'Text and synthetic rule supplied for deterministic testing, not a real approval.','evidence':[loc('body',3,'monitoring alarm = 18 mm')],'standard_ids':['R-SYN'],'parameter_ids':['PD']}]}
 return d

class AuditTests(unittest.TestCase):
 def setUp(self):self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.d=fixture(self.root)
 def tearDown(self):self.temp.cleanup()
 def run_audit(self):return audit(self.d,self.root)
 def change_body(self,text):
  p=self.root/'body.txt';p.write_text(text);self.d['sources'][0]['sha256']=sha256(p)
 def test_real_closure_requires_body_for_each_criterion(self):
  r=self.run_audit();self.assertEqual(r['summary']['modified'],2);self.assertTrue(r['summary']['advisory_only'])
 def test_promise_alone_not_closed(self):
  self.d['reviews'][0]['checks']=[];r=self.run_audit();self.assertEqual(r['opinions'][0]['status'],'UNVERIFIED');self.assertTrue(r['opinions'][0]['promise_verified'])
 def test_reply_cannot_be_body_evidence(self):
  self.d['reviews'][0]['checks'][0]['evidence']=[self.d['reviews'][0]['promise_locator']];self.assertEqual(self.run_audit()['opinions'][0]['status'],'UNVERIFIED')
 def test_missing_opinion_stays_in_group_report(self):
  self.d['opinions'].pop();self.d['reviews'].pop();r=self.run_audit();self.assertEqual(r['opinion_inventory_missing'],['SV-M8']);self.assertEqual(r['opinions'][-1]['group'],'supervisor');m=render(r,self.root/'out');p,t=read_docx(self.root/'out/监理意见回复.docx');self.assertIn('SV-M8',str(t));self.assertIn('无法核实',str(t))
 def test_duplicate_opinion_id_rejected(self):
  self.d['opinions'].append(copy.deepcopy(self.d['opinions'][0]));self.assertRaises(ValueError,self.run_audit)
 def test_orphan_review_rejected(self):
  self.d['reviews'][0]['opinion_id']='not-in-inventory';self.assertRaises(ValueError,self.run_audit)
 def test_old_version_body_does_not_close(self):
  self.d['sources'][0]['current']=False;self.assertEqual(self.run_audit()['summary']['modified'],0)
 def test_postcutoff_body_does_not_close(self):
  self.d['sources'][0]['available_at']='2024-04-08T00:00:00+08:00';self.assertEqual(self.run_audit()['summary']['modified'],0)
 def test_source_hash_drift_fail_closed(self):
  (self.root/'body.txt').write_text('edited without updating known source hash');r=self.run_audit();self.assertEqual(r['summary']['modified'],0);self.assertFalse(r['sources'][0]['hash_ok'])
 def test_equal_units_do_not_conflict(self):
  self.change_body('depth = 4.6 m\ndepth repeated = 4600 mm\nmonitoring alarm = 18 mm\n');b=copy.deepcopy(self.d['parameters'][0]);b.update(id='PD2',value='4600',unit='mm',locator={'source_id':'body','block_id':'text.line.2','quote':'depth repeated = 4600 mm'});self.d['parameters'].append(b);self.assertEqual(self.run_audit()['parameter_conflicts'],[])
 def test_parameter_conflict_blocks_related_opinion(self):
  self.change_body('depth = 4.6 m\ndepth repeated = 4700 mm\nmonitoring alarm = 18 mm\n');b=copy.deepcopy(self.d['parameters'][0]);b.update(id='PD2',value='4700',unit='mm',locator={'source_id':'body','block_id':'text.line.2','quote':'depth repeated = 4700 mm'});self.d['parameters'].append(b);r=self.run_audit();self.assertEqual(len(r['parameter_conflicts']),1);self.assertEqual(r['opinions'][0]['status'],'UNVERIFIED')
 def test_different_condition_not_false_conflict(self):
  self.change_body('depth = 4.6 m\nother stage depth = 2.3 m\nmonitoring alarm = 18 mm\n');b=copy.deepcopy(self.d['parameters'][0]);b.update(id='PD2',value='2.3',condition='other-stage',locator={'source_id':'body','block_id':'text.line.2','quote':'other stage depth = 2.3 m'});self.d['parameters'].append(b);self.assertEqual(self.run_audit()['parameter_conflicts'],[])
 def test_unknown_not_zero_and_remains_issue(self):
  self.d['parameters'][0]['value']=None;r=self.run_audit();self.assertIsNone(r['parameters'][0]['normalized_value']);self.assertTrue(any(i['kind']=='PARAMETER_UNKNOWN' for i in r['issues']))
 def test_fake_numeric_transcription_detected(self):
  self.d['parameters'][0]['value']='9.9';self.assertEqual(self.run_audit()['parameters'][0]['status'],'UNVERIFIED')
 def test_fake_source_quote_detected(self):
  self.d['reviews'][0]['checks'][0]['evidence'][0]['quote']='Not actually in source';self.assertEqual(self.run_audit()['opinions'][0]['status'],'UNVERIFIED')
 def test_text_locator_cannot_claim_word_page(self):
  self.d['reviews'][0]['checks'][0]['evidence'][0]['page']=17;self.assertEqual(self.run_audit()['opinions'][0]['status'],'UNVERIFIED')
 def test_unverified_law_never_claimed_effective(self):
  self.d['standards'][0]['official_source_verified']=False;r=self.run_audit();self.assertEqual(r['standards'][0]['status'],'PENDING_BASIS');self.assertEqual(r['checklist'][0]['status'],'PENDING')
 def test_future_standard_not_effective_at_cutoff(self):
  self.d['standards'][0]['effective_from']='2025-01-01T00:00:00+08:00';self.assertEqual(self.run_audit()['standards'][0]['status'],'PENDING_BASIS')
 def test_partial_material_does_not_block_other_valid_work(self):
  p=self.root/'legacy.doc';p.write_bytes(b'unsupported binary');self.d['sources'].append({'id':'legacy','path':p.name,'sha256':sha256(p),'role':'calculation','version':'B','current':True,'available_at':'2024-04-05T00:00:00+08:00'});r=self.run_audit();self.assertEqual(r['summary']['modified'],2);self.assertEqual(r['sources'][-1]['read_status'],'UNSUPPORTED');self.assertTrue(r['issues'])
 def test_explicit_no_change_needs_complete_current_body(self):
  self.d['reviews'][0].update(checks=[],observed_no_change=True,searched_scheme_sources=['body'],no_change_reason='Synthetic full source reviewed, no corrected body found.');self.assertEqual(self.run_audit()['opinions'][0]['status'],'UNMODIFIED');self.d['reviews'][0]['searched_scheme_sources']=[];self.assertEqual(self.run_audit()['opinions'][0]['status'],'UNVERIFIED')
 def test_24_hours_equal_one_day(self):
  self.assertEqual(normalized('24','h'),normalized('1','d'))
 def test_low_decimal_context_cannot_change_exact_conversion(self):
  from decimal import localcontext
  with localcontext() as ctx:
   ctx.prec=5;self.assertEqual(str(normalized('123456789.123456789','mm')[1]),'123456.789123456789')
 def test_blank_pdf_remains_partial(self):
  import fitz
  p=self.root/'blank.pdf';d=fitz.open();d.new_page();d.save(p);d.close();self.assertEqual(index_source(p)['read_status'],'PARTIAL')
 def test_docx_external_header_indexed_without_page_claim(self):
  p=self.root/'header.docx';docx_write(p,'Test',['Body'],[])
  with zipfile.ZipFile(p,'a') as z:z.writestr('word/header1.xml','<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>Header proof</w:t></w:r></w:p></w:hdr>')
  idx=index_source(p);self.assertTrue(any(b['text']=='Header proof' for b in idx['blocks']));self.assertTrue(all(b['page'] is None for b in idx['blocks']))
 def test_negative_noninteger_count_rejected(self):
  for value in ('-2','2.5','NaN'):
   with self.assertRaises(ValueError):normalized(value,'count')
 def test_real_pdf_physical_page_and_quote(self):
  import fitz
  p=self.root/'body.pdf';d=fitz.open();page=d.new_page();page.insert_text((40,60),'depth = 4.6 m');d.save(p);d.close();idx=index_source(p);self.assertEqual(idx['page_count'],1);self.assertEqual(idx['blocks'][0]['page'],1);self.d['sources'][0].update(path=p.name,sha256=sha256(p));self.d['parameters'][0]['locator'].update(block_id='pdf.page.1',page=1);self.d['reviews'][0]['checks'][0]['evidence'][0].update(block_id='pdf.page.1',page=1);self.assertEqual(self.run_audit()['opinions'][0]['status'],'MODIFIED')
 def test_real_docx_is_indexed_without_invented_pages(self):
  p=self.root/'source.docx';docx_write(p,'Test',['paragraph evidence'],[('table',[['column'],['cell evidence']])]);idx=index_source(p);self.assertTrue(any(b['text']=='cell evidence' for b in idx['blocks']));self.assertTrue(all(b['page'] is None for b in idx['blocks']))
 def test_real_reports_all_cells_roundtrip(self):
  r=self.run_audit();m=render(r,self.root/'out');self.assertEqual(len(m['files']),5);self.assertEqual(verify_outputs(self.root/'out',r,m)['docx_count'],4);self.assertIn('NOT_RUN',m['verification']['office_rendering'])
 def test_workbook_tamper_detected(self):
  r=self.run_audit();m=render(r,self.root/'out');p=self.root/'out/核查工作簿.xlsx';w=load_workbook(p);w['意见闭环']['F2']='伪造完成';w.save(p);self.assertRaises(ValueError,verify_outputs,self.root/'out',r,m)
 def test_docx_tamper_detected(self):
  r=self.run_audit();m=render(r,self.root/'out');p=self.root/'out/专家意见回复.docx';p.write_bytes(b'not a word file');self.assertRaises(zipfile.BadZipFile,verify_outputs,self.root/'out',r,m)
 def test_formula_injection_remains_text(self):
  self.d['project_label']='=HYPERLINK("bad")';self.d['checklist'][0]['reason']='=1+1';r=self.run_audit();m=render(r,self.root/'out');w=load_workbook(self.root/'out/核查工作簿.xlsx');self.assertEqual(w['核查清单']['G2'].data_type,'s');verify_outputs(self.root/'out',r,m)
 def test_output_existing_not_overwritten(self):
  r=self.run_audit();m=render(r,self.root/'out');p=self.root/'out/复核报告.docx';old=sha256(p);self.assertRaises(FileExistsError,render,r,self.root/'out');self.assertEqual(sha256(p),old)

 def enable_v2(self):
  self.d['schema_version']='scheme-audit-ledger.v2'
  s=self.d['standards'][0];s['official_checked_at']='2024-04-05T11:00:00+08:00';s['official_evidence']=[copy.deepcopy(s['locator'])];s['scope_locator']={'source_id':'body','block_id':'text.line.1','quote':'depth = 4.6 m'}

 def test_v2_verified_sum_can_support_closure(self):
  self.enable_v2();self.change_body('depth = 4.6 m\npart a = 2 count\npart b = 3 count\ntotal = 5 count\nmonitoring alarm = 18 mm\n')
  self.d['parameters']=[
   {'id':'A','key':'support_part','scope':'sector-Z','condition':'stage-beta','meaning':'support count part A','value':'2','unit':'count','locator':{'source_id':'body','block_id':'text.line.2','quote':'part a = 2 count'}},
   {'id':'B','key':'support_part','scope':'sector-Z','condition':'stage-beta','meaning':'support count part B','value':'3','unit':'count','locator':{'source_id':'body','block_id':'text.line.3','quote':'part b = 3 count'}}]
  self.d['calculations']=[{'id':'SUM1','operator':'sum','parameter_ids':['A','B'],'expected':'5','unit':'count','evidence':[{'source_id':'body','block_id':'text.line.4','quote':'total = 5 count'}]}]
  self.d['opinions'][0]['parameter_ids']=[];self.d['opinions'][0]['calculation_ids']=['SUM1'];self.d['checklist'][0]['parameter_ids']=[];self.d['checklist'][0]['calculation_ids']=['SUM1']
  r=self.run_audit();self.assertEqual(r['calculations'][0]['status'],'VERIFIED');self.assertEqual(r['summary']['arithmetic_conflicts'],0)

 def test_v2_wrong_sum_blocks_opinion_and_checklist(self):
  self.enable_v2();self.change_body('depth = 4.6 m\npart a = 15 count\npart b = 64 count\npart c = 20 count\npart d = 15 count\ntotal = 112 count\nmonitoring alarm = 18 mm\n')
  self.d['parameters']=[]
  for i,(v,line) in enumerate([('15',2),('64',3),('20',4),('15',5)],1):self.d['parameters'].append({'id':f'A{i}','key':'panel_part','scope':'sector-Z','condition':'stage-beta','meaning':f'panel count part {i}','value':v,'unit':'count','locator':{'source_id':'body','block_id':f'text.line.{line}','quote':f"part {'abcd'[i-1]} = {v} count"}})
  self.d['calculations']=[{'id':'SUMBAD','operator':'sum','parameter_ids':['A1','A2','A3','A4'],'expected':'112','unit':'count','evidence':[{'source_id':'body','block_id':'text.line.6','quote':'total = 112 count'}]}]
  self.d['opinions'][0]['parameter_ids']=[];self.d['opinions'][0]['calculation_ids']=['SUMBAD'];self.d['checklist'][0]['parameter_ids']=[];self.d['checklist'][0]['calculation_ids']=['SUMBAD']
  r=self.run_audit();self.assertEqual(r['calculations'][0]['status'],'CONFLICT');self.assertEqual(r['opinions'][0]['status'],'UNVERIFIED');self.assertEqual(r['checklist'][0]['status'],'PENDING');self.assertTrue(any(x['kind']=='ARITHMETIC' for x in r['issues']))

 def test_v2_standard_requires_per_claim_official_and_scope_evidence(self):
  self.enable_v2();self.assertEqual(self.run_audit()['standards'][0]['status'],'VERIFIED_BASIS')
  del self.d['standards'][0]['official_evidence'];self.assertEqual(self.run_audit()['standards'][0]['status'],'PENDING_BASIS')

 def test_v2_conversion_provenance_is_explicit(self):
  self.enable_v2();p=self.root/'converted.txt';p.write_text('converted supervisor text');self.d['sources'].append({'id':'derived','path':p.name,'sha256':sha256(p),'role':'supervisor','version':'R9','current':True,'available_at':'2024-04-05T09:00:00+08:00','derived_from_source_id':'supervisor','conversion_method':'DOC to DOCX trusted conversion','presented_as_original':False})
  r=self.run_audit();x=next(x for x in r['sources'] if x['id']=='derived');self.assertEqual(x['identity_class'],'DERIVED');self.assertEqual(x['derived_from_source_id'],'supervisor')
  self.d['sources'][-1]['presented_as_original']=True;self.assertRaises(ValueError,self.run_audit)

 def test_v2_render_includes_arithmetic_and_provenance_sheets(self):
  self.enable_v2();r=self.run_audit();m=render(r,self.root/'out');w=load_workbook(self.root/'out/核查工作簿.xlsx',data_only=False);self.assertIn('算术校核',w.sheetnames);self.assertIn('身份类别',[c.value for c in w['来源清单'][1]]);verify_outputs(self.root/'out',r,m)

if __name__=='__main__':unittest.main(verbosity=2)
