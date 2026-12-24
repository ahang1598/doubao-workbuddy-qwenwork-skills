#!/usr/bin/env python3
"""Typed 2D geometry, provenance, source-page coverage and bounded changes."""
import copy,hashlib,json,math,re
from decimal import Decimal,localcontext
from coverage_gate import evaluate_completion
SUPPORTED={'LINE','LWPOLYLINE','TEXT','CIRCLE','ARC','INSERT','HATCH'}
BASIS={'written','derived','calibrated','unknown'}
UNITS={'mm':4,'m':6}

def require(x,msg):
 if not x:raise ValueError(msg)
def number(x):
 require(not isinstance(x,(float,bool)),'Use decimal strings or integers, not floats')
 d=Decimal(x);require(d.is_finite() and abs(d)<=Decimal('1e12') and len(d.as_tuple().digits)<=30,'Coordinate/quantity outside finite supported range');return d
def textnum(x):return format(number(x),'f')
def name(x):require(isinstance(x,str) and re.fullmatch('[A-Za-z_][A-Za-z0-9_-]*',x),'ID/layer/block must be a safe ASCII identifier');return x
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def fingerprint(x):return hashlib.sha256(canon(x)).hexdigest()
def mapping(rows,key='id'):
 d={}
 for x in rows:require(x[key] not in d,'Duplicate '+key);d[x[key]]=x
 return d

def point_refs(e):
 if e['type']=='LINE':return [e['start'],e['end']]
 if e['type'] in ('LWPOLYLINE','HATCH'):return e['points']
 return [e['at']]

def evaluate_dimension_chain(c):
 """Numeric agreement is not a chain until source endpoints form one scope."""
 require(c.get('source_locations'),'Dimension chain sources required')
 parts=c.get('parts',[]);total=c.get('total');tol=number(c.get('tolerance','0'));require(tol>=0,'Negative chain tolerance')
 result={**c,'status':'UNKNOWN','sum':None,'difference':None,'relationship_verified':False}
 if not parts or any(v is None for v in parts) or total is None:
  return {**result,'reason':'MISSING_NUMERIC_VALUE'}
 with localcontext() as ctx:
  ctx.prec=60;s=sum((number(v) for v in parts),Decimal(0));diff=s-number(total)
 result.update(sum=str(s),difference=str(diff))
 scope=c.get('total_scope',{});segments=c.get('part_scopes',[])
 keys=('object_id','view_id','axis','unit')
 if not all(scope.get(k) for k in keys) or len(segments)!=len(parts) or scope.get('confirmed') is not True:
  return {**result,'reason':'SOURCE_ENDPOINT_RELATION_NOT_VERIFIED'}
 if scope['axis'] not in ('x','y','aligned') or scope['unit'] not in UNITS:
  return {**result,'reason':'UNSUPPORTED_CHAIN_AXIS_OR_UNIT'}
 if any(any(p.get(k)!=scope[k] for k in keys) or p.get('confirmed') is not True or not p.get('source_location') or not p.get('measured_feature') for p in segments):
  return {**result,'reason':'MIXED_OR_UNCONFIRMED_MEASURED_OBJECTS'}
 try:
  lo,hi=sorted(number(scope[k]) for k in ('start_station','end_station'))
  spans=sorted(tuple(sorted(number(p[k]) for k in ('start_station','end_station'))) for p in segments)
 except (KeyError,ValueError,TypeError):
  return {**result,'reason':'SOURCE_ENDPOINT_STATIONS_MISSING_OR_INVALID'}
 if hi<=lo or any(b<=a for a,b in spans):return {**result,'reason':'DEGENERATE_CHAIN_SPAN'}
 if abs(spans[0][0]-lo)>tol or abs(spans[-1][1]-hi)>tol or any(abs(spans[i][1]-spans[i+1][0])>tol for i in range(len(spans)-1)):
  return {**result,'reason':'GAP_OVERLAP_OR_DIFFERENT_TOTAL_RANGE'}
 return {**result,'relationship_verified':True,'reason':'CONTIGUOUS_SOURCE_ENDPOINTS','status':'MATCH' if abs(diff)<=tol else 'CONFLICT'}

def validate(ledger,source_inventory=None):
 require(ledger.get('model_units') in UNITS,'Explicit supported model_units required');require(ledger.get('model_scale')==1,'Model geometry must be 1:1; plot scale is separate')
 pages=mapping(ledger['pages']);require(bool(pages),'Source page inventory required')
 for pid,p in pages.items():
  name(pid);require(isinstance(p.get('source_page'),int) and p['source_page']>0,'Actual source page number required');require(p.get('source_sha256') and re.fullmatch('[0-9a-f]{64}',p['source_sha256']),'Source SHA required');require(bool(p.get('source_name')),'Source filename required');require(bool(p.get('source_version')),'Source version required')
  if p.get('plot_scale_denominator') is not None:require(number(p['plot_scale_denominator'])>0,'Plot scale must be positive')
  if p.get('paper_layout'):
   require(ledger['model_units']=='mm','Paper layout requires millimeter model units')
   cfg=p['paper_layout'];require(p.get('plot_scale_denominator') and len(cfg.get('paper_size_mm',[]))==2 and len(cfg.get('view_center',[]))==2,'Layout needs size, view center and plot denominator');require(all(number(v)>0 for v in cfg['paper_size_mm']),'Paper size must be positive');[number(v) for v in cfg['view_center']]
 expected=ledger.get('expected_pages');require(isinstance(expected,list) and len(expected)==len(set(expected)),'Expected pages required and unique');require(set(pages)<=set(expected),'Unexpected page outside requested inventory')
 points=ledger['points'];require(bool(points),'No geometry points supplied')
 for pid,xy in points.items():name(pid);require(isinstance(xy,list) and len(xy)==2,'Point must have x,y');[number(v) for v in xy]
 layers=ledger['layers'];require(bool(layers),'Explicit layers required')
 for layer,spec in layers.items():name(layer);require(isinstance(spec.get('color'),int) and 1<=spec['color']<=255,'ACI color required');require(spec.get('linetype','CONTINUOUS') in ('CONTINUOUS','DASHED','CENTER'),'Unsupported linetype');require(spec.get('lineweight',25) in (0,5,9,13,15,18,20,25,30,35,40,50,53,60,70,80,90,100,106,120,140,158,200,211),'Unsupported DXF lineweight')
 anchors_by_id=mapping(ledger.get('anchors',[]))
 for cid,cal in ledger.get('calibrations',{}).items():
  name(cid);require(cal.get('page') in pages and cal.get('anchor_id') in anchors_by_id,'Calibration needs a same-page known anchor')
  anchor=anchors_by_id[cal['anchor_id']];require(anchor.get('page')==cal['page'],'Calibration anchor page mismatch');require(anchor.get('basis')=='written' and anchor.get('source_quote'),'Calibration reference must be a written inscription');require(number(cal.get('source_distance_pdf_points','0'))>0,'Calibration PDF distance must be positive');require(number(cal.get('written_length','0'))==number(anchor['value']) and cal.get('unit')==ledger['model_units'],'Calibration written dimension/unit mismatch')
 entities=ledger['entities'];require(bool(entities),'Empty/image-only is not editable redraw');mapping(entities);blocks=ledger.get('blocks',{})
 all_entities=list(entities)
 for bn,block in blocks.items():name(bn);require(bool(block),'Empty block');mapping(block);all_entities+=block
 for e in all_entities:
  name(e['id']);require(e['type'] in SUPPORTED,'Unsupported/native-image-only entity: '+e['type']);require(e['layer'] in layers,'Undefined layer');require(e.get('page') in pages,'Entity has no inventoried source page');require(e.get('basis') in BASIS,'Evidence basis required')
  require(e.get('source_location'),'Source position required; geometry alone is not evidence')
  require(isinstance(e.get('feature_ids'),list) and bool(e['feature_ids']),'Entity-to-source feature mapping required')
  if e['basis']=='calibrated':
   require(ledger.get('allow_calibrated_geometry') is True and e.get('calibration_id') in ledger.get('calibrations',{}),'Unapproved/unsupported pixel calibration');require(ledger['calibrations'][e['calibration_id']]['page']==e['page'],'Cannot borrow another page calibration')
  if e['basis']=='derived':require(bool(e.get('derivation')),'Derived values need a traceable derivation')
  if e['basis']=='written':require(bool(e.get('source_quote')),'Written evidence needs the actual inscription')
  if e['basis'] in ('calibrated','unknown'):require(e['layer'].endswith('_UNCERTAIN'),'Uncertain geometry must stay on explicit uncertain layer')
  for pt in point_refs(e):require(pt in points,'Unknown coordinate reference: '+pt)
  if e['type']=='LINE':require(points[e['start']]!=points[e['end']],'Zero-length LINE')
  if e['type'] in ('LWPOLYLINE','HATCH'):
   if e['type']=='LWPOLYLINE':require(isinstance(e.get('closed'),bool),'Polyline closed flag must be explicit boolean')
   require(len(e['points'])>=(3 if e['type']=='HATCH' else 2),'Insufficient polygon/polyline vertices');require(len(set(e['points']))==len(e['points']),'Duplicate polygon vertex IDs')
  if e['type']=='TEXT':
   require(isinstance(e.get('text'),str) and e['text'] and '\n' not in e['text'] and '\r' not in e['text'],'TEXT must have explicit single-line content');require(number(e['height'])>0,'Text height must be positive');require(e['basis']!='written' or '???' not in e['text'],'Uncertain placeholder text cannot claim written evidence')
  if e['type'] in ('CIRCLE','ARC'):require(number(e['radius'])>0,'Circle/arc radius must be positive')
  if e['type']=='ARC':
   start,end=number(e['start_angle']),number(e['end_angle']);require(0<=start<360 and 0<=end<360 and start!=end,'ARC requires distinct CCW angles in [0,360); full circle uses CIRCLE')
  if e['type']=='INSERT':require(e.get('block') in blocks,'Undefined block')
  if e['type']=='HATCH':require(e.get('pattern') in ('SOLID','ANSI31'),'Unsupported hatch pattern');require(number(e.get('spacing','1'))>0,'Hatch spacing must be positive')
 # Nested INSERT is deliberately unsupported to avoid recursive or wrongly scaled block expansion.
 require(not any(e['type']=='INSERT' for block in blocks.values() for e in block),'Nested blocks unsupported')
 anchors=[]
 with localcontext() as ctx:
  ctx.prec=60
  for a in ledger.get('anchors',[]):
   name(a['id']);require(a.get('page') in pages,'Anchor source page required');require(a['start'] in points and a['end'] in points,'Unknown anchor point');require(a.get('unit')==ledger['model_units'],'Anchor unit differs from model units');require(a.get('basis')=='written' and a.get('source_quote'),'Anchor needs a written dimension, not a pixel-derived value')
   p,q=points[a['start']],points[a['end']];axis=a.get('measurement_axis','distance');require(axis in ('distance','x','y'),'Invalid anchor measurement axis');delta=[number(q[i])-number(p[i]) for i in (0,1)];distance=abs(delta[0]) if axis=='x' else abs(delta[1]) if axis=='y' else (delta[0]**2+delta[1]**2).sqrt();value=number(a['value']);tol=number(a.get('tolerance','0.001'));require(tol>=0,'Negative tolerance')
   anchors.append({**a,'actual_distance':str(distance),'difference':str(distance-value),'status':'MATCH' if abs(distance-value)<=tol else 'CONFLICT'})
 chains=[evaluate_dimension_chain(c) for c in ledger.get('dimension_chains',[])]
 features=ledger.get('features',[]);feature_map=mapping(features);require(bool(features),'Source feature inventory required; counts alone cannot prove fidelity')
 for e in entities:
  require(set(e['feature_ids'])<=set(feature_map),'Unknown feature ID')
  for fid in e['feature_ids']:require(feature_map[fid]['page']==e['page'],'Cross-page feature misassignment')
 coverage=[]
 for f in features:
  require(f['page'] in pages,'Feature page absent');require(f.get('kind') in ('geometry','text','dimension','hatch','block','table','symbol'),'Unknown source feature kind');es=[e for e in entities if f['id'] in e['feature_ids']]
  types={e['type'] for e in es};covered=bool(es)
  if f['kind']=='text':covered=covered and 'TEXT' in types
  if f['kind']=='dimension':covered=covered and {'LINE','TEXT'}<=types
  if f['kind']=='hatch':covered=covered and 'HATCH' in types
  if f['kind']=='block':covered=covered and 'INSERT' in types
  state='COVERED' if covered and all(e['basis']=='written' for e in es) else 'UNCERTAIN' if covered else 'MISSING'
  coverage.append({**f,'entity_ids':[e['id'] for e in es],'status':state})
 redraw=ledger.get('required_redraw_pages',expected);require(isinstance(redraw,list) and set(redraw)<=set(expected),'Redraw scope outside source inventory')
 missing_pages=[p for p in expected if p not in pages or (p in redraw and not any(e['page']==p for e in entities))]
 for a in ledger.get('annotations',[]):require(a.get('page') in pages and a.get('source_location') and a.get('original_text') and a.get('basis') in BASIS,'Annotation missing source/page/evidence grade')
 for c in ledger.get('cross_page_checks',[]):
  for side in ('left','right'):require(c.get(side,{}).get('page') in pages and c[side].get('source_location') and c[side].get('original_text'),'Cross-page check must preserve both exact source positions and quotations')
  require(c.get('reason') and c.get('impact') and c.get('status') in ('MATCH','CONFLICT','UNKNOWN'),'Cross-page check conclusion/effect required')
 unresolved=bool(missing_pages or any(c['status']!='COVERED' for c in coverage) or any(a['status']!='MATCH' for a in anchors+chains) or any(c['status']!='MATCH' for c in ledger.get('cross_page_checks',[])) or any(a['basis']!='written' for a in ledger.get('annotations',[])))
 result={'schema_version':'cad-geometry-audit.v1.1','model_units':ledger['model_units'],'model_scale':1,'format':'ASCII DXF AC1024 (R2010)','supported_entities':sorted(SUPPORTED),'coverage':coverage,'missing_pages':missing_pages,'anchors':anchors,'dimension_chains':chains,'status':'PARTIAL_REQUIRES_REVIEW' if unresolved else 'INVENTORY_COVERED_REQUIRES_VISUAL_REVIEW','ledger_sha256':fingerprint(ledger),'full_source_fidelity':'NOT_PROVEN_BY_ENTITY_COUNTS_OR_PREVIEW','dwg':'NOT_GENERATED_NO_VERIFIED_CONVERTER','native_associative_dimensions':'UNSUPPORTED; dimension graphics are explicit LINE/TEXT, not DIMENSION objects','actual_CAD_application_open':'NOT_VERIFIED'}
 result['completion_gate']=evaluate_completion(ledger,result,source_inventory)
 return result

def entity_points(ledger,e):return [[number(v) for v in ledger['points'][p]] for p in point_refs(e)]
def expanded_entities(ledger,page=None):
 result=[]
 for e in ledger['entities']:
  if page and e['page']!=page:continue
  if e['type']!='INSERT':result.append((e,entity_points(ledger,e)));continue
  offset=entity_points(ledger,e)[0]
  for child in ledger['blocks'][e['block']]:result.append((child,[[q[0]+offset[0],q[1]+offset[1]] for q in entity_points(ledger,child)]))
 return result

def bounds(ledger,page=None):
 vals=[]
 for e,pts in expanded_entities(ledger,page):
  vals+=pts
  if e['type']=='CIRCLE':r=number(e['radius']);vals += [[pts[0][0]-r,pts[0][1]-r],[pts[0][0]+r,pts[0][1]+r]]
  if e['type']=='ARC':
   # Bounds use only endpoints and cardinal angles on the CCW sweep, not the full circle.
   vals=vals[:-1];r=number(e['radius']);a=float(number(e['start_angle']));b=float(number(e['end_angle']));sweep=(b-a)%360
   for angle in [a,b]+[t for t in (0,90,180,270) if (t-a)%360<=sweep]:
    if angle%90==0:
     ux,uy={0:(1,0),90:(0,1),180:(-1,0),270:(0,-1)}[int(angle)%360]
     vals.append([pts[0][0]+r*ux,pts[0][1]+r*uy])
    else:
     vals.append([pts[0][0]+r*Decimal(str(math.cos(math.radians(angle)))),pts[0][1]+r*Decimal(str(math.sin(math.radians(angle))))])
 require(bool(vals),'No source geometry on requested page')
 return [str(min(p[0] for p in vals)),str(min(p[1] for p in vals)),str(max(p[0] for p in vals)),str(max(p[1] for p in vals))]

def translate_selected(ledger,ids,dx,dy,fixed_points):
 validate(ledger);require(set(ids)<=set(e['id'] for e in ledger['entities']),'Unknown selected entity');require(set(fixed_points)<=set(ledger['points']),'Unknown fixed anchor');delta=[number(dx),number(dy)];selected=[e for e in ledger['entities'] if e['id'] in ids];touched={p for e in selected for p in point_refs(e)}
 require(not touched.intersection(fixed_points),'Selected change would move fixed anchor')
 other={p for e in ledger['entities'] if e['id'] not in ids for p in point_refs(e)};require(not touched.intersection(other),'Shared point would silently alter unselected geometry')
 result=copy.deepcopy(ledger)
 for pid in touched:result['points'][pid]=[str(number(v)+delta[i]) for i,v in enumerate(ledger['points'][pid])]
 for pid in fixed_points:require(result['points'][pid]==ledger['points'][pid],'Fixed anchor changed')
 return result,diff_ledgers(ledger,result,fixed_points)

def diff_ledgers(before,after,fixed_points=()):
 require(before['model_units']==after['model_units'],'Unit drift must be handled as explicit conversion, not local change');fixed_changed=[p for p in fixed_points if before['points'].get(p)!=after['points'].get(p)];require(not fixed_changed,'Fixed anchor drift')
 changes=[{'point':p,'before':before['points'].get(p),'after':after['points'].get(p)} for p in sorted(set(before['points'])|set(after['points'])) if before['points'].get(p)!=after['points'].get(p)]
 return {'before_sha256':fingerprint(before),'after_sha256':fingerprint(after),'coordinate_changes':changes,'fixed_points_preserved':list(fixed_points),'entity_definition_changes':[i for i in set(mapping(before['entities']))|set(mapping(after['entities'])) if mapping(before['entities']).get(i)!=mapping(after['entities']).get(i)]}
