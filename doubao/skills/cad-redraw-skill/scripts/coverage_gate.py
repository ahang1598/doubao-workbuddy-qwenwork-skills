#!/usr/bin/env python3
"""Freeze source inventories before drawing and evaluate non-shrinkable coverage gates."""
import argparse,hashlib,json,re
from decimal import Decimal
from pathlib import Path

INVENTORY_SCHEMA='cad-source-inventory.v1.1'
FROZEN_SCHEMA='cad-source-inventory-frozen.v1.1'
KINDS={'geometry','text','dimension','hatch','block','table','symbol'}
DENSITY_ZONES={'sparse':1,'moderate':2,'dense':4}
CLAIMS={'evidence_only','partial_redraw','full_redraw'}

def require(value,message):
 if not value:raise ValueError(message)
def canon(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def fingerprint(value):return hashlib.sha256(canon(value)).hexdigest()
def safe_id(value):return isinstance(value,str) and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*',value)
def mapping(rows,key='id'):
 out={}
 for row in rows:
  require(row.get(key) not in out,'Duplicate '+key);out[row[key]]=row
 return out

def validate_inventory(inv):
 require(inv.get('schema_version')==INVENTORY_SCHEMA,'Unsupported source inventory schema')
 sources=mapping(inv.get('source_files',[]),'name');require(sources,'source_files required')
 for name,row in sources.items():
  require(isinstance(name,str) and name,'Source filename required');require(re.fullmatch(r'[0-9a-f]{64}',row.get('sha256','')),'Source SHA256 required');require(isinstance(row.get('page_count'),int) and row['page_count']>0,'Source page_count required')
 expected=inv.get('expected_pages');redraw=inv.get('required_redraw_pages');require(isinstance(expected,list) and expected and len(expected)==len(set(expected)),'expected_pages required and unique');require(isinstance(redraw,list) and redraw and set(redraw)<=set(expected),'required_redraw_pages invalid')
 pages=mapping(inv.get('pages',[]));require(set(pages)==set(expected),'Inventory pages must exactly equal expected_pages')
 features=mapping(inv.get('features',[]));require(features,'features required')
 for pid,page in pages.items():
  require(safe_id(pid),'Unsafe page id');require(page.get('source_name') in sources,'Unknown source file');require(page.get('source_sha256')==sources[page['source_name']]['sha256'],'Page/source SHA mismatch');require(isinstance(page.get('source_page'),int) and 1<=page['source_page']<=sources[page['source_name']]['page_count'],'Invalid physical source page')
  density=page.get('source_density');require(density in DENSITY_ZONES,'source_density must be sparse/moderate/dense')
  zones=page.get('zones');require(isinstance(zones,list) and len(zones)>=DENSITY_ZONES[density],'Insufficient source zones for declared density');zone_ids=set()
  for zone in zones:
   require(safe_id(zone.get('id')) and zone['id'] not in zone_ids,'Invalid/duplicate zone id');zone_ids.add(zone['id']);require(zone.get('source_location') and zone.get('review_note'),'Zone needs source location and review note')
  required=page.get('required_feature_ids');require(isinstance(required,list) and required and len(required)==len(set(required)),'Page required_feature_ids required');require(set(required)<=set(features),'Page references unknown feature')
  expected_kinds=set(page.get('expected_kinds',[]));require(expected_kinds and expected_kinds<=KINDS,'Page expected_kinds invalid')
  page_features=[features[fid] for fid in required];require(all(f.get('page')==pid for f in page_features),'Feature assigned to wrong page');require(expected_kinds<=set(f['kind'] for f in page_features),'Expected source kind absent from feature inventory')
  expected_entities=sum(int(f['expected_min_entities']) for f in page_features if f.get('required_for_full_redraw'))
  minimum=page.get('minimum_native_entities');require(isinstance(minimum,int) and minimum>=len([f for f in page_features if f.get('required_for_full_redraw')]),'minimum_native_entities below required feature count');require(minimum<=expected_entities,'minimum_native_entities exceeds summed feature expectations')
  require(all(f.get('zone_id') in zone_ids for f in page_features),'Feature lacks a same-page source zone')
 require(set(f['id'] for f in features.values())==set(features),'Feature IDs invalid')
 for fid,f in features.items():
  require(safe_id(fid) and f.get('page') in pages,'Invalid feature id/page');require(f.get('kind') in KINDS,'Invalid feature kind');require(f.get('source_location') and f.get('zone_id'),'Feature source locator required');require(f.get('inventory_basis') in ('written','visual','vector','mixed'),'Feature inventory basis required');require(f.get('count_evidence'),'Feature count evidence required');require(isinstance(f.get('expected_min_entities'),int) and f['expected_min_entities']>=1,'expected_min_entities must be positive integer');require(isinstance(f.get('required_for_full_redraw'),bool),'required_for_full_redraw boolean required')
 passes=inv.get('review_passes');require(isinstance(passes,list) and len(passes)>=2,'At least two inventory review passes required');pass_ids=set()
 for row in passes:
  require(safe_id(row.get('id')) and row['id'] not in pass_ids,'Invalid/duplicate review pass id');pass_ids.add(row['id']);require(row.get('method') and re.fullmatch(r'[0-9a-f]{64}',row.get('evidence_sha256','')),'Review pass method/evidence SHA required');require(set(row.get('reviewed_pages',[]))==set(redraw),'Each review pass must cover all required redraw pages')
 policy=inv.get('full_redraw_policy',{});require(policy.get('minimum_weighted_coverage_ratio')=='1','Full redraw coverage ratio is fixed at 1');require(policy.get('maximum_missing_required_features')==0 and policy.get('maximum_uncertain_required_features')==0,'Full redraw cannot allow missing/uncertain required features');require(policy.get('require_all_redraw_pages') is True,'Full redraw requires all redraw pages')
 return inv

def freeze_inventory(inv):
 inv=validate_inventory(inv);return {'schema_version':FROZEN_SCHEMA,'inventory_sha256':fingerprint(inv),'inventory':inv}

def validate_frozen(frozen):
 require(frozen.get('schema_version')==FROZEN_SCHEMA,'Unsupported frozen inventory schema');inv=validate_inventory(frozen.get('inventory',{}));require(frozen.get('inventory_sha256')==fingerprint(inv),'Frozen inventory hash mismatch');return frozen

def load_frozen(path):return validate_frozen(json.loads(Path(path).read_text()))

def evaluate_completion(ledger,audit,frozen=None):
 claim=ledger.get('delivery_claim','partial_redraw');require(claim in CLAIMS,'delivery_claim invalid')
 if frozen is None:
  reasons=['BOUND_FROZEN_SOURCE_INVENTORY_REQUIRED']
  return {'schema_version':'cad-completion-gate.v1.1','delivery_claim':claim,'inventory_bound':False,'full_redraw_gate_passed':False,'claim_allowed':claim!='full_redraw','claim_status':'PARTIAL_REDRAW' if claim=='partial_redraw' else 'EVIDENCE_ONLY' if claim=='evidence_only' else 'FULL_REDRAW_BLOCKED','weighted_coverage_ratio':None,'reasons':reasons}
 frozen=validate_frozen(frozen);inv=frozen['inventory'];reasons=[]
 if ledger.get('source_inventory_sha256')!=frozen['inventory_sha256']:reasons.append('LEDGER_INVENTORY_HASH_MISMATCH')
 if ledger.get('expected_pages')!=inv['expected_pages']:reasons.append('EXPECTED_PAGES_CHANGED_AFTER_INVENTORY_FREEZE')
 if ledger.get('required_redraw_pages',ledger.get('expected_pages'))!=inv['required_redraw_pages']:reasons.append('REDRAW_SCOPE_CHANGED_AFTER_INVENTORY_FREEZE')
 page_map={p['id']:p for p in ledger.get('pages',[])}
 inv_pages={p['id']:p for p in inv['pages']}
 for pid,p in inv_pages.items():
  lp=page_map.get(pid)
  if not lp or any(lp.get(k)!=p.get(k) for k in ('source_name','source_sha256','source_page')):reasons.append('SOURCE_PAGE_BINDING_MISMATCH:'+pid)
 ledger_features={f['id']:f for f in ledger.get('features',[])};inv_features={f['id']:f for f in inv['features']}
 if set(ledger_features)!=set(inv_features):reasons.append('FEATURE_INVENTORY_CHANGED_AFTER_FREEZE')
 for fid,f in inv_features.items():
  lf=ledger_features.get(fid,{});keys=('page','kind','source_location')
  if any(lf.get(k)!=f.get(k) for k in keys):reasons.append('FEATURE_BINDING_MISMATCH:'+fid)
 required={fid:f for fid,f in inv_features.items() if f['required_for_full_redraw']};actual={fid:0 for fid in required};duplicate_primary=[];missing_primary=[]
 for entity in ledger.get('entities',[]):
  related=set(entity.get('feature_ids',[])).intersection(required)
  if not related:continue
  primary=entity.get('primary_feature_id')
  if primary not in related:missing_primary.append(entity.get('id'))
  else:actual[primary]+=1
  if len(related)>1 and primary is None:duplicate_primary.append(entity.get('id'))
 coverage_by_id={row['id']:row for row in audit.get('coverage',[])};missing=[fid for fid in required if coverage_by_id.get(fid,{}).get('status')=='MISSING'];uncertain=[fid for fid in required if coverage_by_id.get(fid,{}).get('status')=='UNCERTAIN'];underfilled=[fid for fid,f in required.items() if actual[fid]<f['expected_min_entities']]
 total=sum(f['expected_min_entities'] for f in required.values());covered=sum(min(actual[fid],f['expected_min_entities']) for fid,f in required.items());ratio=Decimal(covered)/Decimal(total) if total else Decimal(0)
 page_results=[]
 for page in inv['pages']:
  if page['id'] not in inv['required_redraw_pages']:continue
  count=sum(1 for e in ledger.get('entities',[]) if e.get('page')==page['id']);ok=count>=page['minimum_native_entities'];page_results.append({'page':page['id'],'actual_native_entities':count,'minimum_native_entities':page['minimum_native_entities'],'passed':ok})
 if missing_primary:reasons.append('ENTITIES_MISSING_UNIQUE_PRIMARY_FEATURE')
 if duplicate_primary:reasons.append('AMBIGUOUS_ENTITY_FEATURE_CREDIT')
 if missing:reasons.append('MISSING_REQUIRED_FEATURES')
 if uncertain:reasons.append('UNCERTAIN_REQUIRED_FEATURES')
 if underfilled:reasons.append('REQUIRED_FEATURE_ENTITY_COUNTS_UNDERFILLED')
 if ratio!=Decimal(1):reasons.append('WEIGHTED_COVERAGE_BELOW_ONE')
 if any(not x['passed'] for x in page_results):reasons.append('PAGE_NATIVE_ENTITY_MINIMUM_NOT_MET')
 if audit.get('missing_pages'):reasons.append('REQUIRED_REDRAW_PAGE_MISSING')
 if any(x.get('status')!='MATCH' for x in audit.get('anchors',[])+audit.get('dimension_chains',[])):reasons.append('DIMENSION_OR_ANCHOR_GATE_NOT_MATCH')
 passed=not reasons;allowed=claim!='full_redraw' or passed
 return {'schema_version':'cad-completion-gate.v1.1','delivery_claim':claim,'inventory_bound':True,'source_inventory_sha256':frozen['inventory_sha256'],'full_redraw_gate_passed':passed,'claim_allowed':allowed,'claim_status':'FULL_REDRAW_GATE_PASSED' if claim=='full_redraw' and passed else 'FULL_REDRAW_BLOCKED' if claim=='full_redraw' else 'PARTIAL_REDRAW' if claim=='partial_redraw' else 'EVIDENCE_ONLY','weighted_coverage_ratio':format(ratio,'f'),'required_entity_credits':total,'covered_entity_credits':covered,'required_feature_count':len(required),'missing_features':missing,'uncertain_features':uncertain,'underfilled_features':underfilled,'entities_missing_primary_feature':missing_primary,'ambiguous_entity_feature_credit':duplicate_primary,'page_results':page_results,'reasons':reasons}

def enforce_delivery_claim(gate):
 if not gate.get('claim_allowed'):raise ValueError('Full redraw delivery claim blocked: '+','.join(gate.get('reasons',[])))

def main():
 ap=argparse.ArgumentParser();sp=ap.add_subparsers(dest='cmd',required=True);f=sp.add_parser('freeze');f.add_argument('inventory');f.add_argument('--out',required=True);c=sp.add_parser('check');c.add_argument('ledger');c.add_argument('--inventory',required=True);a=ap.parse_args()
 if a.cmd=='freeze':
  out=Path(a.out);out.write_text(json.dumps(freeze_inventory(json.loads(Path(a.inventory).read_text())),ensure_ascii=False,indent=2));print(out)
 else:
  from geometry import validate
  ledger=json.loads(Path(a.ledger).read_text());frozen=load_frozen(a.inventory);audit=validate(ledger,frozen);print(json.dumps(audit['completion_gate'],ensure_ascii=False,indent=2))
if __name__=='__main__':main()
