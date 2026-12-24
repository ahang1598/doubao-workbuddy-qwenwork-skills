#!/usr/bin/env python3
"""Read-only checks of declared statistical-plan links, parameter states and run-record bytes."""
import argparse,hashlib,json,sys
from pathlib import Path

def check(path):
    raw=path.read_bytes();d=json.loads(raw);errors=[]
    def error(code,item):errors.append({'code':code,'id':item})
    def indexed(name):
        result={}
        for v in d.get(name,[]):
            vid=v.get('id')
            if not isinstance(vid,str) or not vid.strip() or vid in result:error('missing_or_duplicate_'+name,vid)
            else:result[vid]=v
        return result
    names=['sources','endpoints','estimands','analysisSets','events','analyses','outputs','parameters','executions']
    tables={n:indexed(n) for n in names}
    def link(table,vid,item):
        if vid not in tables[table]:error('unresolved_'+table,item);return None
        return tables[table][vid]
    if not tables['analyses']:error('no_declared_analyses','plan')
    for eid,e in tables['estimands'].items():
        link('endpoints',e.get('endpointId'),eid)
        for event_id in e.get('eventIds',[]):link('events',event_id,eid)
    for aid,a in tables['analyses'].items():
        estimand=link('estimands',a.get('estimandId'),aid)
        link('endpoints',a.get('endpointId'),aid);link('analysisSets',a.get('analysisSetId'),aid)
        if estimand and a.get('endpointId')!=estimand.get('endpointId'):error('endpoint_estimand_mismatch',aid)
        if estimand and set(a.get('eventIds',[]))!=set(estimand.get('eventIds',[])):error('event_coverage_mismatch',aid)
        for event_id in a.get('eventIds',[]):link('events',event_id,aid)
        if a.get('role') not in ('primary','secondary','exploratory','sensitivity','supplementary'):error('analysis_role_missing',aid)
        if a.get('role')=='sensitivity':
            primary=link('analyses',a.get('sensitivityOf'),aid)
            if primary and a.get('estimandId')!=primary.get('estimandId'):error('sensitivity_targets_different_estimand',aid)
        if not a.get('outputIds'):error('output_mapping_missing',aid)
        for oid in a.get('outputIds',[]):
            output=link('outputs',oid,aid)
            if output and output.get('analysisId')!=aid:error('output_analysis_mismatch',oid)
    for oid,o in tables['outputs'].items():
        a=link('analyses',o.get('analysisId'),oid)
        if a and oid not in a.get('outputIds',[]):error('orphan_output',oid)
    unresolved=[]
    for pid,p in tables['parameters'].items():
        state=p.get('status')
        if state not in ('confirmed','assumption','unknown'):error('parameter_state_missing',pid)
        if state=='unknown':unresolved.append(pid)
        if state in ('confirmed','assumption'):
            if 'value' not in p or p['value'] is None:error('parameter_value_missing',pid)
            if not p.get('sourceIds'):error('parameter_basis_missing',pid)
        for sid in p.get('sourceIds',[]):link('sources',sid,pid)
    execution_reports=[]
    for xid,x in tables['executions'].items():
        link('analyses',x.get('analysisId'),xid)
        scope=x.get('scope')
        if scope not in ('synthetic','blinded','authorized_actual'):error('execution_scope_missing',xid)
        try:
            f=Path(x['recordPath']);f=f if f.is_absolute() else path.parent/f
            digest=hashlib.sha256(f.read_bytes()).hexdigest()
            if digest!=x.get('sha256'):error('execution_record_sha_mismatch',xid)
            execution_reports.append({'id':xid,'declaredScope':scope,'actualRecordSha256':digest})
        except (OSError,KeyError,TypeError):error('execution_record_unreadable',xid)
    return {'status':'needs_attention' if errors or unresolved else 'declared_links_checked',
            'errors':errors,'unresolvedParameters':unresolved,'inputSha256':hashlib.sha256(raw).hexdigest(),
            'executionRecords':execution_reports,'analysisCount':len(tables['analyses']),
            'sourceContentVerified':False,'semanticSupportVerified':False,'clinicalValidityVerified':False,
            'allPlanContentDiscovered':False,'modelExecutionVerified':False,'evaluationAdmissionGate':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    try:
        r=check(a.input)
        if a.input.resolve()==a.output.resolve():raise ValueError('Output must not overwrite input')
        with a.output.open('x') as f:f.write(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({'status':r['status'],'errors':r['errors'],'unresolvedParameters':r['unresolvedParameters']}));return int(r['status']=='needs_attention')
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(json.dumps({'status':'invalid_input','error':str(exc)},ensure_ascii=False));return 2

if __name__=='__main__':sys.exit(main())
