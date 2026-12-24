import copy,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from geometry import validate,bounds,translate_selected,diff_ledgers,number
from coverage_gate import freeze_inventory,validate_frozen,evaluate_completion
from dxf_io import write_dxf,read_dxf,verify_native,values
from deliver import deliver
from pdf_inventory import inspect_pdf

def fixture():
 d={'project_code':'SYN','version':'rA','model_units':'mm','model_scale':1,'expected_pages':['Sheet_A'],'required_redraw_pages':['Sheet_A'],'pages':[{'id':'Sheet_A','source_name':'invented.pdf','source_version':'synthetic-original','source_sha256':'a'*64,'source_page':3,'plot_scale_denominator':'40'}],'points':{'P0':['0','0'],'P1':['640','0'],'P2':['640','360'],'P3':['0','360'],'T0':['90','240'],'C0':['510','250'],'D0':['0','-65'],'D1':['640','-65'],'DT':['260','-55'],'I0':['220','160'],'B0':['0','0'],'B1':['55','0'],'FREE0':['900','0'],'FREE1':['940','0']},'layers':{'OUTLINE':{'color':7,'linetype':'CONTINUOUS','lineweight':35},'TEXT':{'color':3,'lineweight':18},'DIMENSION':{'color':2,'lineweight':13},'FILL':{'color':8,'lineweight':13},'COMPONENT':{'color':4,'lineweight':25},'DRAFT_UNCERTAIN':{'color':1,'lineweight':13}},'entities':[],'blocks':{},'features':[{'id':'Fshape','page':'Sheet_A','kind':'geometry','source_location':'central outline'},{'id':'Flabel','page':'Sheet_A','kind':'text','source_location':'upper label'},{'id':'Fcircle','page':'Sheet_A','kind':'geometry','source_location':'connector circle'},{'id':'Fdim','page':'Sheet_A','kind':'dimension','source_location':'lower width dimension'},{'id':'Fhatch','page':'Sheet_A','kind':'hatch','source_location':'outline infill'},{'id':'Fblock','page':'Sheet_A','kind':'block','source_location':'repeat component'},{'id':'Ffree','page':'Sheet_A','kind':'geometry','source_location':'independent marker'}],'anchors':[{'id':'AnchorW','page':'Sheet_A','start':'P0','end':'P1','unit':'mm','basis':'written','source_quote':'width 640','value':'640'}],'dimension_chains':[{'id':'ChainX','parts':['175','465'],'total':'640','tolerance':'0','source_locations':['left segment','right segment','overall width']}], 'annotations':[{'id':'A1','page':'Sheet_A','source_location':'width inscription','original_text':'width 640','value':'640','basis':'written','notes':'Independent synthetic inscription'}], 'cross_page_checks':[]}
 def entity(id,type,layer,feature,**kw):return {'id':id,'type':type,'layer':layer,'page':'Sheet_A','basis':'written','source_quote':'Independent synthetic drawing inscription','source_location':'synthetic source position','feature_ids':[feature],**kw}
 d['entities']=[entity('Outline','LWPOLYLINE','OUTLINE','Fshape',points=['P0','P1','P2','P3'],closed=True),entity('Label','TEXT','TEXT','Flabel',at='T0',text='可编辑文本 / synthetic',height='24'),entity('Round','CIRCLE','COMPONENT','Fcircle',at='C0',radius='35'),entity('DimLine','LINE','DIMENSION','Fdim',start='D0',end='D1'),entity('DimText','TEXT','DIMENSION','Fdim',at='DT',text='640',height='18'),entity('Infill','HATCH','FILL','Fhatch',points=['P0','P1','P2','P3'],pattern='ANSI31',spacing='15'),entity('Repeat','INSERT','COMPONENT','Fblock',at='I0',block='BoltPair'),entity('Free','LINE','COMPONENT','Ffree',start='FREE0',end='FREE1')]
 d['blocks']['BoltPair']=[entity('BoltBody','LINE','COMPONENT','Fblock',start='B0',end='B1')]
 common={'object_id':'SyntheticWidth','view_id':'Front','axis':'x','unit':'mm','confirmed':True}
 d['dimension_chains'][0].update(total_scope={**common,'start_station':'0','end_station':'640'},part_scopes=[{**common,'start_station':a,'end_station':b,'source_location':loc,'measured_feature':'contiguous width section'} for a,b,loc in [('0','175','left section endpoint pair'),('175','640','right section endpoint pair')]])
 return d

def inventory_for(d):
 features=[]
 for f in d['features']:
  features.append({**f,'zone_id':'Z1' if f['id'] in ('Fshape','Flabel','Fcircle','Ffree') else 'Z2','expected_min_entities':2 if f['id']=='Fdim' else 1,'required_for_full_redraw':True,'inventory_basis':'mixed','count_evidence':'Independent pre-drawing source inventory count'})
 inv={'schema_version':'cad-source-inventory.v1.1','source_files':[{'name':'invented.pdf','sha256':'a'*64,'page_count':3}],'expected_pages':['Sheet_A'],'required_redraw_pages':['Sheet_A'],'pages':[{'id':'Sheet_A','source_name':'invented.pdf','source_sha256':'a'*64,'source_page':3,'source_density':'moderate','zones':[{'id':'Z1','source_location':'upper and central drawing field','review_note':'First independent source zone review'},{'id':'Z2','source_location':'lower dimensions and repeated symbols','review_note':'Second independent source zone review'}],'required_feature_ids':[f['id'] for f in features],'expected_kinds':sorted(set(f['kind'] for f in features)),'minimum_native_entities':7}],'features':features,'review_passes':[{'id':'Pass_A','method':'visual zone inventory before drawing','reviewed_pages':['Sheet_A'],'evidence_sha256':'b'*64},{'id':'Pass_B','method':'independent source feature recount','reviewed_pages':['Sheet_A'],'evidence_sha256':'c'*64}],'full_redraw_policy':{'minimum_weighted_coverage_ratio':'1','maximum_missing_required_features':0,'maximum_uncertain_required_features':0,'require_all_redraw_pages':True}}
 return inv

def bind_full_claim(d,inv=None):
 inv=inventory_for(d) if inv is None else inv;frozen=freeze_inventory(inv);d['delivery_claim']='full_redraw';d['source_inventory_sha256']=frozen['inventory_sha256']
 for e in d['entities']:e['primary_feature_id']=e['feature_ids'][0]
 return frozen

class CadTests(unittest.TestCase):
 def setUp(self):self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.d=fixture()
 def tearDown(self):self.temp.cleanup()
 def test_native_roundtrip_entities_layers_units(self):
  p=self.root/'x.dxf';write_dxf(self.d,p);r=read_dxf(p);self.assertEqual(r['version'],'AC1024');self.assertEqual(r['units'],4);self.assertEqual(len(r['entities']),8);self.assertEqual(verify_native(self.d,r)['status'],'NATIVE_SUBSET_READBACK_MATCH');self.assertIn('OUTLINE',r['layers'])
 def test_text_is_editable_not_strokes_or_image(self):
  p=self.root/'x.dxf';write_dxf(self.d,p);r=read_dxf(p);texts=[e for e in r['entities'] if e['type']=='TEXT'];self.assertEqual(len(texts),2);self.assertIn('\\U+',values(texts[0],1)[0]);self.assertNotIn('IMAGE',[e['type'] for e in r['entities']])
 def test_reusable_native_block_and_insert(self):
  p=self.root/'x.dxf';write_dxf(self.d,p);r=read_dxf(p);self.assertTrue(any(x[0][1]=='LINE' for x in r['blocks']));self.assertTrue(any(e['type']=='INSERT' and values(e,2)==['BoltPair'] for e in r['entities']))
 def test_native_hatch_pattern_survives(self):
  p=self.root/'x.dxf';write_dxf(self.d,p);r=read_dxf(p);self.assertEqual(values(next(e for e in r['entities'] if e['type']=='HATCH'),2),['ANSI31'])
 def test_model_not_scaled_by_layout_denominator(self):
  p=self.root/'a.dxf';write_dxf(self.d,p);self.d['pages'][0]['plot_scale_denominator']='125';q=self.root/'b.dxf';write_dxf(self.d,q);a=read_dxf(p);b=read_dxf(q);self.assertEqual(a['entities'],b['entities'])
 def test_non_one_model_scale_rejected(self):
  self.d['model_scale']=40;self.assertRaises(ValueError,validate,self.d)
 def test_missing_units_rejected(self):
  del self.d['model_units'];self.assertRaises(ValueError,validate,self.d)
 def test_fake_dwg_extension_rejected(self):
  self.assertRaises(ValueError,write_dxf,self.d,self.root/'x.dwg')
 def test_binary_header_is_not_dxf(self):
  p=self.root/'fake.dxf';p.write_bytes(b'AC1024 binary pretend');self.assertRaises(ValueError,read_dxf,p)
 def test_corrupt_native_vertex_detected(self):
  p=self.root/'x.dxf';write_dxf(self.d,p);r=read_dxf(p);e=r['entities'][0];e['pairs']=[(c,'641' if c==10 and v=='640' else v) for c,v in e['pairs']];self.assertRaises(ValueError,verify_native,self.d,r)
 def test_corrupt_native_units_detected(self):
  p=self.root/'x.dxf';write_dxf(self.d,p);r=read_dxf(p);r['units']=6;self.assertRaises(ValueError,verify_native,self.d,r)
 def test_missing_expected_source_page_reported(self):
  self.d['expected_pages'].append('Sheet_B');r=validate(self.d);self.assertIn('Sheet_B',r['missing_pages']);self.assertEqual(r['status'],'PARTIAL_REQUIRES_REVIEW')
 def test_non_redraw_reference_page_not_false_missing(self):
  self.d['expected_pages'].append('Ref');self.d['pages'].append({'id':'Ref','source_name':'invented.pdf','source_version':'synthetic-original','source_sha256':'a'*64,'source_page':4,'plot_scale_denominator':None});self.assertEqual(validate(self.d)['missing_pages'],[])
 def test_missing_text_feature_not_hidden_by_geometry_count(self):
  self.d['entities']=[e for e in self.d['entities'] if e['id']!='Label'];r=validate(self.d);self.assertEqual(next(c for c in r['coverage'] if c['id']=='Flabel')['status'],'MISSING')
 def test_unknown_not_written_layer(self):
  self.d['entities'][0]['basis']='unknown';self.assertRaises(ValueError,validate,self.d)
 def test_unknown_layer_is_partial_not_confirmed(self):
  self.d['entities'][0].update(basis='unknown',layer='DRAFT_UNCERTAIN');self.assertEqual(validate(self.d)['status'],'PARTIAL_REQUIRES_REVIEW')
 def test_pixel_calibration_not_implicitly_authorized(self):
  self.d['entities'][0].update(basis='calibrated',layer='DRAFT_UNCERTAIN',calibration_id='Cal');self.assertRaises(ValueError,validate,self.d)
 def test_authorized_calibration_remains_uncertain(self):
  self.d.update(allow_calibrated_geometry=True,calibrations={'Cal':{'page':'Sheet_A','anchor_id':'AnchorW','source_distance_pdf_points':'200','written_length':'640','unit':'mm'}});self.d['entities'][0].update(basis='calibrated',layer='DRAFT_UNCERTAIN',calibration_id='Cal');r=validate(self.d);self.assertEqual(r['coverage'][0]['status'],'UNCERTAIN')
 def test_calibration_wrong_written_value_rejected(self):
  self.d['calibrations']={'Cal':{'page':'Sheet_A','anchor_id':'AnchorW','source_distance_pdf_points':'200','written_length':'641','unit':'mm'}};self.assertRaises(ValueError,validate,self.d)
 def test_calibration_wrong_source_page_rejected(self):
  self.d['calibrations']={'Cal':{'page':'Missing','anchor_id':'AnchorW','source_distance_pdf_points':'200','written_length':'640','unit':'mm'}};self.assertRaises(ValueError,validate,self.d)
 def test_native_text_height_tamper_detected(self):
  p=self.root/'x.dxf';write_dxf(self.d,p);r=read_dxf(p);e=next(e for e in r['entities'] if e['type']=='TEXT');e['pairs']=[(c,'99' if c==40 else v) for c,v in e['pairs']];self.assertRaises(ValueError,verify_native,self.d,r)
 def test_native_polyline_closure_tamper_detected(self):
  p=self.root/'x.dxf';write_dxf(self.d,p);r=read_dxf(p);e=next(entity for entity in r['entities'] if entity['type']=='LWPOLYLINE');e['pairs']=[(c,'0' if c==70 else v) for c,v in e['pairs']];self.assertRaises(ValueError,verify_native,self.d,r)
 def test_dimension_chain_mismatch_retains_both(self):
  self.d['dimension_chains'][0]['total']='645';r=validate(self.d);self.assertEqual(r['dimension_chains'][0]['difference'],'-5');self.assertEqual(r['dimension_chains'][0]['status'],'CONFLICT')
 def test_unknown_dimension_chain_not_zero(self):
  self.d['dimension_chains'][0]['parts'][1]=None;r=validate(self.d);self.assertIsNone(r['dimension_chains'][0]['sum']);self.assertEqual(r['dimension_chains'][0]['status'],'UNKNOWN')
 def test_anchor_wrong_geometry_detected(self):
  self.d['points']['P1'][0]='641';self.assertEqual(validate(self.d)['anchors'][0]['status'],'CONFLICT')
 def test_anchor_units_cannot_mix(self):
  self.d['anchors'][0]['unit']='m';self.assertRaises(ValueError,validate,self.d)
 def test_fixed_anchor_prevents_local_move(self):
  self.assertRaises(ValueError,translate_selected,self.d,['Outline'],'10','0',['P0'])
 def test_shared_point_prevents_unselected_change(self):
  self.assertRaises(ValueError,translate_selected,self.d,['Outline'],'10','0',[])
 def test_local_move_preserves_fixed_anchors_and_records_diff(self):
  x,diff=translate_selected(self.d,['Free'],'20','5',['P0','P1']);self.assertEqual(x['points']['P0'],self.d['points']['P0']);self.assertEqual(x['points']['FREE0'],['920','5']);self.assertEqual(len(diff['coordinate_changes']),2)
 def test_external_fixed_anchor_drift_rejected(self):
  x=copy.deepcopy(self.d);x['points']['P0']=['2','0'];self.assertRaises(ValueError,diff_ledgers,self.d,x,['P0'])
 def test_image_only_not_editable_output(self):
  self.d['entities'][0]['type']='IMAGE';self.assertRaises(ValueError,validate,self.d)
 def test_nested_block_rejected(self):
  self.d['blocks']['BoltPair'][0]=copy.deepcopy(self.d['entities'][6]);self.assertRaises(ValueError,validate,self.d)
 def test_precise_geometry_bounds(self):
  self.assertEqual(bounds(self.d),['0','-65','940','360'])
 def test_duplicate_entity_id_rejected(self):
  self.d['entities'].append(copy.deepcopy(self.d['entities'][0]));self.assertRaises(ValueError,validate,self.d)
 def test_unknown_feature_id_rejected(self):
  self.d['entities'][0]['feature_ids']=['not-present'];self.assertRaises(ValueError,validate,self.d)
 def test_real_dxf_svg_png_csv_bundle(self):
  result=deliver(self.d,self.root/'out');names=[f['name'] for f in result['files']];self.assertTrue(any(n.endswith('.dxf') for n in names));self.assertTrue(any(n.endswith('.svg') for n in names));self.assertTrue(any(n.endswith('.png') for n in names));from PIL import Image
  p=next((self.root/'out').glob('*.png'));im=Image.open(p);self.assertEqual(im.size,(1600,1200));im.close();self.assertIn('annotations.csv',names);self.assertIn('cross-page-checks.csv',names)
 def test_csv_formula_safety_preserves_json_original(self):
  self.d['annotations'][0]['original_text']='=1+1';deliver(self.d,self.root/'out');text=(self.root/'out/annotations.csv').read_text(encoding='utf-8-sig');self.assertIn("'=1+1",text);r=json.loads((self.root/'out/geometry-audit.json').read_text());self.assertEqual(r['annotations_original'][0]['original_text'],'=1+1')
 def test_placeholder_cannot_be_confirmed_text(self):
  self.d['entities'][1]['text']='???';self.assertRaises(ValueError,validate,self.d)
 def test_unknown_annotation_keeps_partial_status(self):
  self.d['annotations'][0]['basis']='unknown';self.assertEqual(validate(self.d)['status'],'PARTIAL_REQUIRES_REVIEW')
 def test_hatch_rendered_behind_foreground_and_native_text(self):
  deliver(self.d,self.root/'out');p=next((self.root/'out').glob('*.dxf'));self.assertEqual(read_dxf(p)['entities'][0]['type'],'HATCH')
  from PIL import Image
  im=Image.open(next((self.root/'out').glob('*.png')));scale=1470/940;x=65+545*scale;y=1135-315*scale;pixels=[im.getpixel((xx,yy)) for xx in range(int(x)-3,int(x)+4) for yy in range(int(y)-3,int(y)+4)];self.assertTrue(any(max(px)<100 for px in pixels),'Circle outline was hidden beneath solid preview fill');im.close()
 def test_output_existing_not_overwritten(self):
  p=self.root/'x.dxf';write_dxf(self.d,p);before=p.read_bytes();self.assertRaises(FileExistsError,write_dxf,self.d,p);self.assertEqual(p.read_bytes(),before)
 def test_all_pdf_pages_indexed_and_rendered(self):
  import fitz
  p=self.root/'source.pdf';d=fitz.open();a=d.new_page();a.insert_text((40,40),'Synthetic sheet Alpha');a.draw_line((10,10),(100,10));d.new_page();d.save(p);d.close();r=inspect_pdf(p,self.root/'pdf',True);self.assertEqual(r['page_count'],2);self.assertEqual(len(r['pages']),2);self.assertEqual(r['coordinate_basis'],'PDF_POINTS_NOT_MODEL_LENGTH');self.assertTrue((self.root/'pdf/page-0002.png').exists())
 def test_cross_page_check_requires_both_locations(self):
  self.d['cross_page_checks']=[{'id':'Conflict','left':{'page':'Sheet_A','source_location':'frame','original_text':'A'},'right':{'page':'Sheet_A','original_text':'B'},'status':'CONFLICT','reason':'Different','impact':'cannot confirm archive'}];self.assertRaises(ValueError,validate,self.d)
 def test_frozen_inventory_full_claim_passes_exact_weighted_gate(self):
  frozen=bind_full_claim(self.d);r=validate(self.d,frozen);self.assertTrue(r['completion_gate']['full_redraw_gate_passed']);self.assertEqual(r['completion_gate']['weighted_coverage_ratio'],'1');self.assertEqual(r['completion_gate']['covered_entity_credits'],8)
 def test_frozen_inventory_mutation_detected(self):
  frozen=bind_full_claim(self.d);frozen['inventory']['features'][0]['count_evidence']='mutated after freeze';self.assertRaises(ValueError,validate_frozen,frozen)
 def test_full_claim_without_bound_inventory_blocked(self):
  self.d['delivery_claim']='full_redraw';r=validate(self.d);self.assertFalse(r['completion_gate']['claim_allowed']);self.assertRaises(ValueError,deliver,self.d,self.root/'out')
 def test_full_claim_missing_feature_is_blocked_not_zero_filled(self):
  frozen=bind_full_claim(self.d);self.d['entities']=[e for e in self.d['entities'] if e['id']!='Label'];r=validate(self.d,frozen);self.assertIn('Flabel',r['completion_gate']['missing_features']);self.assertFalse(r['completion_gate']['claim_allowed']);self.assertEqual(r['completion_gate']['weighted_coverage_ratio'],'0.875')
 def test_full_claim_expected_entity_count_underfill_blocks(self):
  inv=inventory_for(self.d);next(f for f in inv['features'] if f['id']=='Fdim')['expected_min_entities']=3;frozen=bind_full_claim(self.d,inv);r=validate(self.d,frozen);self.assertIn('Fdim',r['completion_gate']['underfilled_features']);self.assertFalse(r['completion_gate']['full_redraw_gate_passed'])
 def test_partial_delivery_survives_gate_failure_and_labels_manifest(self):
  frozen=bind_full_claim(self.d);self.d['delivery_claim']='partial_redraw';self.d['entities']=[e for e in self.d['entities'] if e['id']!='Label'];m=deliver(self.d,self.root/'out',frozen);self.assertEqual(m['claim_status'],'PARTIAL_REDRAW');self.assertFalse(m['full_redraw_gate_passed']);self.assertTrue((self.root/'out/completion-gate.json').exists());self.assertTrue((self.root/'out/source-inventory.frozen.json').exists());self.assertIn('不得使用完整复绘完成表述',(self.root/'out/DELIVERY.md').read_text())
 def test_full_delivery_writes_non_shrinkable_inventory_receipt(self):
  frozen=bind_full_claim(self.d);m=deliver(self.d,self.root/'out',frozen);self.assertEqual(m['claim_status'],'FULL_REDRAW_GATE_PASSED');self.assertEqual(m['source_inventory_sha256'],frozen['inventory_sha256']);self.assertEqual(json.loads((self.root/'out/source-inventory.frozen.json').read_text())['inventory_sha256'],frozen['inventory_sha256'])
 def test_inventory_scope_change_after_freeze_blocks_full_claim(self):
  frozen=bind_full_claim(self.d);self.d['features'][0]['source_location']='post-drawing shortened locator';r=validate(self.d,frozen);self.assertIn('FEATURE_BINDING_MISMATCH:Fshape',r['completion_gate']['reasons']);self.assertFalse(r['completion_gate']['claim_allowed'])
 def test_primary_feature_credit_required(self):
  frozen=bind_full_claim(self.d);del self.d['entities'][0]['primary_feature_id'];r=validate(self.d,frozen);self.assertIn('Outline',r['completion_gate']['entities_missing_primary_feature']);self.assertFalse(r['completion_gate']['claim_allowed'])
 def test_two_inventory_review_passes_are_required(self):
  inv=inventory_for(self.d);inv['review_passes']=inv['review_passes'][:1];self.assertRaises(ValueError,freeze_inventory,inv)
 def test_dense_source_requires_four_review_zones(self):
  inv=inventory_for(self.d);inv['pages'][0]['source_density']='dense';self.assertRaises(ValueError,freeze_inventory,inv)

if __name__=='__main__':unittest.main(verbosity=2)
