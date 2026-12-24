#!/usr/bin/env python3
"""Evidence-constrained scheme audit. Human-entered interpretations stay explicit."""
import hashlib,json
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from urllib.parse import urlparse
from source_index import index_source

UNITS={'m':('length','1'),'mm':('length','.001'),'cm':('length','.01'),'kN':('force','1'),'N':('force','.001'),'MPa':('stress','1000'),'kPa':('stress','1'),'kN/m2':('stress','1'),'m2':('area','1'),'cm2':('area','.0001'),'mm2':('area','.000001'),'m3':('volume','1'),'cm3':('volume','.000001'),'mm3':('volume','.000000001'),'kN*m':('moment','1'),'N*mm':('moment','.000001'),'count':('count','1'),'%':('ratio','.01'),'ratio':('ratio','1'),'d':('time','1'),'h':('time','1/24')}
# Canonical dimensions: length, force, time, count. No arbitrary expression execution.
DIMENSIONS={'length':(1,0,0,0),'force':(0,1,0,0),'stress':(-2,1,0,0),'area':(2,0,0,0),'volume':(3,0,0,0),'moment':(1,1,0,0),'count':(0,0,0,1),'ratio':(0,0,0,0),'time':(0,0,1,0)}
ROLES={'scheme','expert','supervisor','reply','calculation','drawing','standard','record'}
STATES={'MODIFIED':'已修改','UNMODIFIED':'未修改','UNVERIFIED':'无法核实'}

def require(value,message):
 if not value:raise ValueError(message)
def timestamp(s):
 value=datetime.fromisoformat(s.replace('Z','+00:00'));require(value.tzinfo is not None,'Timestamp needs explicit timezone');return value
def unique_map(rows,key):
 out={}
 for r in rows:
  require(isinstance(r.get(key),str) and bool(r[key]),f'Missing {key}')
  require(r[key] not in out,f'Duplicate {key}: {r[key]}');out[r[key]]=r
 return out
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def normalized(value,unit):
 require(unit in UNITS,'Unsupported unit: '+str(unit));require(not isinstance(value,(float,bool)), 'Numeric values must be exact strings or integers')
 try:d=Decimal(value)
 except (InvalidOperation,TypeError):raise ValueError('Invalid numeric value')
 require(d.is_finite(),'Nonfinite numeric value');dim,factor=UNITS[unit]
 if unit=='count':require(d>=0 and d==d.to_integral_value(),'Count must be a nonnegative integer')
 require(len(d.as_tuple().digits)<=40,'Numeric precision exceeds supported 40 digits')
 with localcontext() as ctx:
  ctx.prec=60
  if '/' in factor:
   numerator,denominator=factor.split('/');converted=d*Decimal(numerator)/Decimal(denominator)
  else:converted=d*Decimal(factor)
 return dim,converted

class Audit:
 def __init__(self,ledger,base):
  self.l=ledger;self.strict=ledger.get('schema_version')=='scheme-audit-ledger.v2';self.base=Path(base);self.cutoff=timestamp(ledger['as_of']);self.sources=unique_map(ledger['sources'],'id');self.indexes={};self.source_rows=[]
  require(bool(self.sources),'At least one source required')
  for sid,s in self.sources.items():
   require(s.get('role') in ROLES,'Unknown source role');require(bool(s.get('version')),'Source version required');require(isinstance(s.get('current'),bool),'Source current flag required')
   idx=index_source(self.base/s['path']);self.indexes[sid]=idx
   hash_ok=bool(s.get('sha256')) and s['sha256']==idx['sha256'];available=s.get('available_at');asof_ok=bool(available) and timestamp(available)<=self.cutoff
   derived=s.get('derived_from_source_id');
   if self.strict and derived:
    require(derived in self.sources and derived!=sid,'Derived source must name a different registered original source');require(bool(s.get('conversion_method')),'Derived source conversion_method required');require(s.get('presented_as_original') is False,'Derived source must not be presented as original')
   self.source_rows.append({'id':sid,'name':idx['name'],'role':s['role'],'version':s['version'],'current':s['current'],'read_status':idx['read_status'],'sha256':idx['sha256'],'hash_ok':hash_ok,'available_as_of':asof_ok,'page_count':idx['page_count'],'limitations':idx['limitations'],'derived_from_source_id':derived,'conversion_method':s.get('conversion_method'),'identity_class':'DERIVED' if derived else 'ORIGINAL'})
  self.source_status={s['id']:s for s in self.source_rows}
 def locator(self,loc,roles=None,current=True):
  if not isinstance(loc,dict):return False,'Missing evidence locator'
  sid=loc.get('source_id');s=self.sources.get(sid)
  if not s:return False,'Unknown source_id'
  status=self.source_status[sid]
  if not status['hash_ok']:return False,'Source hash missing or changed'
  if not status['available_as_of']:return False,'Source unavailable by cutoff'
  if current and not s['current']:return False,'Superseded version'
  if roles and s['role'] not in roles:return False,'Wrong evidence role: '+s['role']
  blocks={b['id']:b for b in self.indexes[sid]['blocks']};block=blocks.get(loc.get('block_id'))
  if not block:return False,'Unknown or unreadable source block'
  quote=loc.get('quote')
  if not isinstance(quote,str) or not quote.strip() or quote not in block['text']:return False,'Quote is empty or does not match source block'
  if loc.get('page') is not None:
   if block['page_basis']!='PDF_PHYSICAL_PAGE' or loc['page']!=block['page']:return False,'Page not verified by source index'
  return True,'Exact quote and location validated; semantic assessment remains author supplied'
 def parameters(self):
  raw=self.l.get('parameters',[]);unique_map(raw,'id');groups=defaultdict(list);out=[]
  for r in raw:
   for key in ('key','scope','condition','meaning'):require(bool(r.get(key)),f'Parameter {r["id"]}: {key} required')
   valid,reason=self.locator(r.get('locator'));state='VERIFIED' if valid else 'UNVERIFIED';num=None;dim=None
   if r.get('value') is None:state='UNVERIFIED';reason='Missing numerical value'
   elif valid:
    try:
     import re
     value_loc=r['locator'];source_block=next(b for b in self.indexes[value_loc['source_id']]['blocks'] if b['id']==value_loc['block_id'])
     require(source_block.get('cell_type')!='f','Formula text is not a verified parameter value')
     require(re.search(r'(?<![\w.])'+re.escape(str(r['value']))+r'(?![\d.])',value_loc['quote']) is not None,'Value lexeme absent from exact quotation')
     unit_loc=r.get('unit_locator',value_loc)
     require(self.locator(unit_loc)[0],'Unit locator is invalid')
     require(unit_loc['source_id']==value_loc['source_id'],'Unit must come from the same source')
     unit_block=next(b for b in self.indexes[unit_loc['source_id']]['blocks'] if b['id']==unit_loc['block_id'])
     if source_block.get('sheet'):require(unit_block.get('sheet')==source_block['sheet'],'Unit must come from the same worksheet')
     require(re.search(r'(?<![A-Za-z])'+re.escape(r.get('unit',''))+r'(?![A-Za-z0-9])',unit_loc['quote']) is not None,'Unit absent from exact quotation')
     dim,num=normalized(r['value'],r.get('unit'))
    except ValueError as e:state='UNVERIFIED';reason=str(e)
   # A transcribed capacity from a mismatched report remains only a conditional value.
   applicable=r.get('applicability_verified')
   if state=='VERIFIED' and (applicable is False or (r.get('usage')=='capacity' and applicable is not True)):
    state='CONDITIONAL';reason=r.get('applicability_reason') or 'Object/configuration applicability has not been established'
   if state=='VERIFIED' and applicable is True:
    app_ev=r.get('applicability_evidence',[])
    if not r.get('applicability_reason') or not app_ev or not all(self.locator(e)[0] for e in app_ev):
     state='CONDITIONAL';reason='Claimed applicability requires a reason and valid evidence'
   rr={**r,'status':state,'reason':reason,'normalized_dimension':dim,'normalized_value':str(num) if num is not None else None};out.append(rr)
   if state=='VERIFIED':groups[(r['key'],r['scope'],r['condition'],r['meaning'])].append(rr)
  conflicts=[]
  for key,rs in groups.items():
   # Decimal equality, not spelling equality: 2 == 2.000
   numeric_vals={(r['normalized_dimension'],Decimal(r['normalized_value'])) for r in rs}
   if len(numeric_vals)>1:
    conflict={'key':key[0],'scope':key[1],'condition':key[2],'meaning':key[3],'parameter_ids':[r['id'] for r in rs],'reason':'Same semantic parameter, scope and construction condition differ across validated sources'};conflicts.append(conflict)
    for r in rs:r['status']='CONFLICT';r['reason']=conflict['reason']
  return out,conflicts
 def standards(self):
  standards=self.l.get('standards',[]);unique_map(standards,'id');out=[]
  for s in standards:
   reasons=[];valid,reason=self.locator(s.get('locator'),{'standard'})
   if not valid:reasons.append(reason)
   for key in ('name','identifier','version','clause','jurisdiction','scope_reason'):
    if not s.get(key):reasons.append('Missing '+key)
   url=urlparse(s.get('official_source_url',''))
   if url.scheme not in ('https','http') or not url.netloc:reasons.append('Missing source URL')
   if s.get('official_source_verified') is not True:reasons.append('Official provenance not externally verified')
   if s.get('scope_applicability_verified') is not True:reasons.append('Project applicability not verified')
   if self.strict:
    if not s.get('official_checked_at'):reasons.append('Missing official_checked_at')
    elif timestamp(s['official_checked_at'])>self.cutoff:reasons.append('Official check occurs after cutoff')
    official=s.get('official_evidence',[])
    if not official:reasons.append('Missing per-claim official evidence')
    elif not all(self.locator(x,{'standard'})[0] for x in official):reasons.append('Official evidence locator invalid')
    if not self.locator(s.get('scope_locator'),{'scheme'})[0]:reasons.append('Project applicability locator invalid')
   if not s.get('effective_from'):reasons.append('Missing effective_from')
   elif timestamp(s['effective_from'])>self.cutoff:reasons.append('Not effective at cutoff')
   if s.get('effective_until') and timestamp(s['effective_until'])<self.cutoff:reasons.append('Expired at cutoff')
   out.append({**s,'status':'VERIFIED_BASIS' if not reasons else 'PENDING_BASIS','reasons':reasons,'meaning':'Verified source/date/scope metadata, not an independent legal opinion'})
  return out
 def calculations(self,param_rows):
  rows=self.l.get('calculations',[]);unique_map(rows,'id');params={p['id']:p for p in param_rows};computed={};out=[]
  for r in rows:
   op=r.get('operator');require(op in {'sum','subtract','multiply','divide','square','sqrt'},'Unsupported calculation operator')
   refs=r.get('operands')
   if refs is None:
    ids=r.get('parameter_ids',[])
    require(len(ids)==len(set(ids)),'Legacy parameter_ids must be unique')
    refs=[{'parameter_id':i} for i in ids]
   require(isinstance(refs,list) and bool(refs),'Calculation operands required')
   if op=='sum':require(len(refs)>=2,'Sum requires at least two operands')
   else:require(len(refs)==(1 if op in {'square','sqrt'} else 2),'Wrong operand count')
   vals=[];vectors=[];conditional=False;problems=[]
   for ref in refs:
    require(isinstance(ref,dict) and len(ref)==1 and next(iter(ref)) in {'parameter_id','calculation_id'},'Operand must reference one parameter or prior calculation')
    key=next(iter(ref));row=(params if key=='parameter_id' else computed).get(ref[key])
    if row is None:problems.append('Unknown or forward dependency: '+str(ref[key]));continue
    if row['status'] not in {'VERIFIED','CONDITIONAL'} or row.get('normalized_value') is None:
     problems.append('Unresolved dependency: '+str(ref[key]));continue
    conditional=conditional or row['status']=='CONDITIONAL'
    vals.append(Decimal(row['normalized_value']))
    vectors.append(DIMENSIONS[row['normalized_dimension']])
   actual=None;dim=None;comparison=None
   try:
    if problems:raise ValueError('; '.join(problems))
    with localcontext() as ctx:
     ctx.prec=60
     if op in {'sum','subtract'}:
      require(len(set(vectors))==1,'Operand dimensions differ')
      vector=vectors[0];actual=sum(vals) if op=='sum' else vals[0]-vals[1]
     elif op=='multiply':
      vector=tuple(a+b for a,b in zip(*vectors));actual=vals[0]*vals[1]
     elif op=='divide':
      require(vals[1]!=0,'Division by zero');vector=tuple(a-b for a,b in zip(*vectors));actual=vals[0]/vals[1]
     elif op=='square':vector=tuple(2*a for a in vectors[0]);actual=vals[0]*vals[0]
     else:
      require(vals[0]>=0 and all(a%2==0 for a in vectors[0]),'Invalid square root value or dimensions')
      vector=tuple(a//2 for a in vectors[0]);actual=vals[0].sqrt()
     dim=next((name for name,v in DIMENSIONS.items() if v==vector),None)
     require(dim is not None,'Result dimension is not supported')
     unit=r.get('unit');require(unit in UNITS and UNITS[unit][0]==dim,'Output unit dimension differs')
     if r.get('expected') is not None:
      _,expected=normalized(r['expected'],unit)
      _,tolerance=normalized(r.get('tolerance','0'),unit);require(tolerance>=0,'Tolerance must be nonnegative')
      comparison=abs(actual-expected)<=tolerance
    ev=r.get('evidence',[]);require(bool(ev) and all(self.locator(x)[0] for x in ev),'Calculation evidence missing or invalid')
    state='CONDITIONAL' if conditional else 'CONFLICT' if comparison is False else 'VERIFIED'
    reason='Conditional comparison only; actual capability/judgment remains unresolved' if conditional else 'Arithmetic differs from recorded result' if comparison is False else 'Deterministic arithmetic and evidence validated; model applicability remains human assessed'
   except (ValueError,InvalidOperation,ArithmeticError) as e:
    state='PENDING';reason=str(e)
   normalized_value=str(actual) if actual is not None and dim is not None else None
   computed_value=None
   if normalized_value is not None and r.get('unit') in UNITS and UNITS[r['unit']][0]==dim:
    with localcontext() as ctx:
     ctx.prec=60;computed_value=str(actual/normalized('1',r['unit'])[1])
   rr={**r,'parameter_ids':r.get('parameter_ids',[x['parameter_id'] for x in refs if 'parameter_id' in x]),'operands':refs,'expected':r.get('expected'),'status':state,'computed_value':computed_value,'normalized_value':normalized_value,'normalized_dimension':dim,'actual_value':computed_value if state=='VERIFIED' else None,'comparison_matches':comparison,'reason':reason}
   out.append(rr);computed[r['id']]=rr
  return out
 def opinions(self,param_rows,calculation_rows):
  inventory=self.l.get('opinions',[]);op=unique_map(inventory,'id');reviews=unique_map(self.l.get('reviews',[]),'opinion_id');require(set(reviews)<=set(op),'Review refers to opinion absent from inventory')
  expected=self.l.get('expected_opinions');require(isinstance(expected,list),'expected_opinions inventory required');require(len(expected)==len(set(expected)),'Duplicate expected opinion ID')
  require(set(op)<=set(expected),'Opinion not in expected source inventory')
  groups=self.l.get('expected_opinion_groups',{});require(set(groups)==set(expected) and all(g in ('expert','supervisor') for g in groups.values()),'Expected opinion groups must cover every original ID')
  missing=[i for i in expected if i not in op];out=[];params={p['id']:p for p in param_rows};calculations={c['id']:c for c in calculation_rows}
  for oid in expected:
   if oid not in op:
    out.append({'id':oid,'group':groups[oid],'text':'[意见原文缺失]','status':'UNVERIFIED','status_label':STATES['UNVERIFIED'],'reasons':['Missing opinion from supplied source inventory'],'promise':'','body_evidence':[],'locator':None,'recommendation':'补齐该原编号意见及对应来源，不重新编号隐藏漏项。'});continue
   o=op[oid];require(o.get('group')==groups[oid],'Opinion group differs from source inventory');require(o.get('text')==o.get('locator',{}).get('quote'),'Preserve opinion original text exactly in its locator')
   valid,reason=self.locator(o.get('locator'),{o['group']});reasons=[] if valid else [reason]
   requirements=o.get('requirements',[]);require(requirements and all(isinstance(i,str) and i for i in requirements),'Opinion requirements cannot be empty');require(len(requirements)==len(set(requirements)),'Duplicate criterion')
   review=reviews.get(oid,{});checks=review.get('checks',[]);unique_map(checks,'criterion');require({c['criterion'] for c in checks}<=set(requirements),'Unknown opinion criterion')
   results=[];all_meet=True
   for criterion in requirements:
    check=next((c for c in checks if c['criterion']==criterion),None)
    if check is None:
     reasons.append('Missing criterion review: '+criterion);all_meet=False
     results.append({'criterion':criterion,'meets':False,'assessment':'INSUFFICIENT','author_reason':'No review supplied','evidence':[]});continue
    target_roles=set(check.get('target_roles',['scheme']))
    require(bool(target_roles) and target_roles<=ROLES-{'reply','expert','supervisor'},'Invalid target evidence roles')
    evidence=check.get('evidence',[]);ev=[{'locator':loc,'valid':self.locator(loc,target_roles)[0],'reason':self.locator(loc,target_roles)[1]} for loc in evidence]
    valid_evidence=bool(check.get('reason')) and bool(ev) and all(e['valid'] for e in ev)
    author_assessment=check.get('assessment','SATISFIED' if check.get('meets') is True else 'INSUFFICIENT')
    require(author_assessment in {'SATISFIED','CONTRADICTED','INSUFFICIENT'},'Unknown criterion assessment')
    assessment=author_assessment if valid_evidence else 'INSUFFICIENT'
    meets=assessment=='SATISFIED' and check.get('meets') is True
    if not meets:reasons.append('Criterion '+assessment+': '+criterion);all_meet=False
    results.append({'criterion':criterion,'meets':meets,'assessment':assessment,'author_reason':check.get('reason',''),'target_roles':sorted(target_roles),'evidence':ev})
   for pid in o.get('parameter_ids',[]):
    if pid not in params or params[pid]['status']!='VERIFIED':reasons.append('Related parameter unresolved: '+pid);all_meet=False
   for cid in o.get('calculation_ids',[]):
    if cid not in calculations or calculations[cid]['status']!='VERIFIED':reasons.append('Related arithmetic unresolved: '+cid);all_meet=False
   state='MODIFIED' if valid and all_meet else 'UNVERIFIED'
   if state!='MODIFIED' and valid and review.get('observed_no_change') is True:
    searched=review.get('searched_scheme_sources',[]);active=[sid for sid,s in self.sources.items() if s['role']=='scheme' and s['current']]
    fully_read=bool(active) and set(searched)==set(active) and all(self.source_status[s]['hash_ok'] and self.source_status[s]['available_as_of'] and self.indexes[s]['read_status']=='TEXT_EXTRACTED' for s in active)
    if fully_read and review.get('no_change_reason') and not any(c['meets'] for c in results):state='UNMODIFIED';reasons.append('Author reports no change after complete indexed current-body review; no automatic semantic guarantee')
   promise=review.get('promise','');promise_loc=review.get('promise_locator');promise_valid=self.locator(promise_loc,{'reply'})[0] if promise else None
   if promise and not promise_valid:reasons.append('Reply promise location is unverified; cannot establish closure')
   out.append({'id':oid,'group':o['group'],'text':o['text'],'locator':o['locator'],'status':state,'status_label':STATES[state],'reasons':reasons,'promise':promise,'promise_locator':promise_loc,'promise_verified':promise_valid,'body_evidence':results,'evidence_summary':{'satisfied':sum(c['meets'] for c in results),'contradicted':sum(c['assessment']=='CONTRADICTED' for c in results),'insufficient':sum(c['assessment']=='INSUFFICIENT' for c in results)},'recommendation':review.get('recommendation',''),'missing_requirements':[r for r in requirements if not any(c['criterion']==r and c['meets'] for c in results)]})
  return out,missing
 def run(self):
  parameters,conflicts=self.parameters();calculations=self.calculations(parameters);standards=self.standards();opinions,missing=self.opinions(parameters,calculations)
  checklist=self.l.get('checklist',[]);unique_map(checklist,'id');checks=[]
  for c in checklist:
   require(c.get('topic') and c.get('scope') and c.get('condition'),'Checklist needs topic/scope/condition')
   evidence=c.get('evidence',[]);valid=bool(evidence) and all(self.locator(e)[0] for e in evidence)
   good=c.get('author_assessment')=='SUPPORTED' and valid and bool(c.get('reason'))
   if any(p not in {x['id'] for x in parameters} or next(x for x in parameters if x['id']==p)['status']!='VERIFIED' for p in c.get('parameter_ids',[])):good=False
   if any(s not in {x['id'] for x in standards} or next(x for x in standards if x['id']==s)['status']!='VERIFIED_BASIS' for s in c.get('standard_ids',[])):good=False
   if any(z not in {x['id'] for x in calculations} or next(x for x in calculations if x['id']==z)['status']!='VERIFIED' for z in c.get('calculation_ids',[])):good=False
   checks.append({**c,'status':'SUPPORTED' if good else 'PENDING','evidence_valid':valid})
  issues=[]
  for s in self.source_rows:
   if not s['hash_ok'] or not s['available_as_of'] or s['read_status']!='TEXT_EXTRACTED':issues.append({'kind':'SOURCE','id':s['id'],'reason':'; '.join(s['limitations']) or 'Hash/date unavailable','needed':'补原文件、正确版本、截点证明或可核查渲染/人工读图证据'})
  for p in parameters:
   if p['status'] in {'UNVERIFIED','CONDITIONAL'}:issues.append({'kind':'PARAMETER_UNKNOWN' if p['status']=='UNVERIFIED' else 'PARAMETER_APPLICABILITY','id':p['id'],'reason':p['reason'],'needed':'补准确数值、单位、有效身份及适用依据；未知不按零处理'})
  for c in calculations:
   if c['status']!='VERIFIED':issues.append({'kind':'ARITHMETIC','id':c['id'],'reason':c['reason'],'needed':'核对原算式、量纲、分项与汇总，算术未通过前不得判闭环'})
  for c in conflicts:issues.append({'kind':'PARAMETER_CONFLICT','id':','.join(c['parameter_ids']),'reason':c['reason'],'needed':'由设计/技术负责人核对同一范围及工况的有效参数，不自行选择较有利值'})
  for o in opinions:
   if o['status']!='MODIFIED':issues.append({'kind':'OPINION','id':o['id'],'reason':'; '.join(o['reasons']),'needed':o['recommendation'] or '补正文位置、逐项落实证据及复核意见'})
  for s in standards:
   if s['status']!='VERIFIED_BASIS':issues.append({'kind':'STANDARD','id':s['id'],'reason':'; '.join(s['reasons']),'needed':'补官方条文、版本/生效日期和项目适用性核验'})
  for c in checks:
   if c['status']!='SUPPORTED':issues.append({'kind':'CHECKLIST','id':c['id'],'reason':c.get('reason','Evidence incomplete'),'needed':c.get('needed','补相关来源证据，完成对应专项及工况复核')})
  result={'schema_version':'scheme-audit-result.v2' if self.strict else 'scheme-audit-result.v1','project_label':self.l.get('project_label','施工专项方案'),'as_of':self.l['as_of'],'discipline':self.l.get('discipline','unspecified'),'sources':self.source_rows,'parameters':parameters,'parameter_conflicts':conflicts,'calculations':calculations,'standards':standards,'opinions':opinions,'opinion_inventory_missing':missing,'checklist':checks,'issues':issues,'summary':{'opinion_total':len(opinions),'modified':sum(o['status']=='MODIFIED' for o in opinions),'unmodified':sum(o['status']=='UNMODIFIED' for o in opinions),'unverified':sum(o['status']=='UNVERIFIED' for o in opinions),'conflict_groups':len(conflicts),'arithmetic_conflicts':sum(c['status']!='VERIFIED' for c in calculations),'pending_basis':sum(s['status']=='PENDING_BASIS' for s in standards),'advisory_only':True,'readiness':'需补充证据或整改后复核' if issues else '已提供证据链供人工复核，不构成实施许可'},'limitations':['Exact quotation and deterministic metadata checks do not replace engineering judgment.','No automatic approval, expert demonstration, law lookup, OCR, DOC binary parsing, or Word pagination.','An opinion inventory is author-supplied: its completeness against every original page requires human review.']}
  result['result_sha256']=hashlib.sha256(canonical(result)).hexdigest();return result

def audit(ledger,base='.'):return Audit(ledger,base).run()
