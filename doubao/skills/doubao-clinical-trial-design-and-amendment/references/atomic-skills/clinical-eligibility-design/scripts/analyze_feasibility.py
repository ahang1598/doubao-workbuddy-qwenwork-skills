#!/usr/bin/env python3
"""Aggregate declared eligibility judgments or conditional recruitment forecasts offline."""
import argparse,hashlib,json,math,sys
from pathlib import Path

def number(x,label,upper=None):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x<0 or (upper is not None and x>upper):
        raise ValueError('Invalid nonnegative number: '+label)
    return x

def impact(data):
    criteria=data['criteria'];records=data['records']
    if not criteria or len(set(criteria))!=len(criteria) or not all(isinstance(c,str) and c.strip() for c in criteria):
        raise ValueError('Criteria must have unique nonempty IDs')
    seen=set()
    for row in records:
        rid=row['id'];values=row['criteria']
        if not isinstance(rid,str) or not rid.strip() or rid in seen:raise ValueError('Missing/duplicate candidate ID')
        seen.add(rid)
        if set(values)!=set(criteria) or not all(x in ('pass','fail','unknown') for x in values.values()):
            raise ValueError('Each candidate needs pass/fail/unknown for every criterion')
    confirmed=lambda r,cs:all(r['criteria'][c]=='pass' for c in cs)
    possible=lambda r,cs:all(r['criteria'][c]!='fail' for c in cs)
    sequential=[];previous=len(records)
    for i,c in enumerate(criteria):
        remaining=sum(possible(r,criteria[:i+1]) for r in records)
        sequential.append({'criterionId':c,'newlyFailedGivenOrder':previous-remaining,
                           'notYetRuledOut':remaining,
                           'confirmedPassToThisStep':sum(confirmed(r,criteria[:i+1]) for r in records)})
        previous=remaining
    effects=[]
    for c in criteria:
        rest=[x for x in criteria if x!=c]
        effects.append({'criterionId':c,
          'standaloneFailed':sum(r['criteria'][c]=='fail' for r in records),
          'unknown':sum(r['criteria'][c]=='unknown' for r in records),
          'newConfirmedIfCriterionRemoved':sum(r['criteria'][c]!='pass' and confirmed(r,rest) for r in records),
          'failedOnlyThisWithAllOthersPass':sum(r['criteria'][c]=='fail' and confirmed(r,rest) for r in records),
          'unknownOnlyThisWithAllOthersPass':sum(r['criteria'][c]=='unknown' and confirmed(r,rest) for r in records)})
    return {'candidates':len(records),'confirmedEligible':sum(confirmed(r,criteria) for r in records),
            'notRuledOutIncludingUnknown':sum(possible(r,criteria) for r in records),
            'candidatesWithUnknown':sum('unknown' in r['criteria'].values() for r in records),
            'multipleFailedCriteria':sum(sum(v=='fail' for v in r['criteria'].values())>1 for r in records),
            'sequentialOrderDependent':True,'sequential':sequential,'criterionEffects':effects,
            'effectsAreNotAdditive':True,'removalScenariosAreNotApprovedChanges':True,
            'eligibilityMedicallyVerified':False}

def forecast(data):
    if data['candidateBasis']!='unique_available_in_active_period':
        raise ValueError('Candidate counts must already represent unique available candidates during the active period')
    seen=set();rows=[];totals={}
    for r in data['months']:
        key=tuple(r[k] for k in ('scenario','site','month'))
        if not all(isinstance(x,str) and x.strip() for x in key) or key in seen:raise ValueError('Duplicate/empty scenario-site-month')
        seen.add(key)
        if not isinstance(r['active'],bool):raise ValueError('active must be boolean')
        n=number(r['candidates'],'candidates');capacity=number(r['capacity'],'capacity')
        if not r.get('evidenceRef'):raise ValueError('Monthly assumptions need evidenceRef, including labeled scenario assumptions')
        if not r['transitions']:raise ValueError('Declare conditional transitions, not an implicit default rate')
        stage_names=set();expected=n;steps=[]
        for stage in r['transitions']:
            name=stage['name']
            if not isinstance(name,str) or not name.strip() or name in stage_names:raise ValueError('Duplicate/empty transition')
            stage_names.add(name)
            if not stage.get('evidenceRef'):raise ValueError('Transition evidenceRef missing')
            rate=number(stage['conditionalRate'],'conditionalRate',1);expected*=rate
            steps.append({'name':name,'expected':expected})
        if not r['active'] and (n!=0 or capacity!=0):raise ValueError('Inactive month requires explicit zero available candidates and capacity')
        enrollment=min(expected,capacity) if r['active'] else 0
        rows.append({'scenario':key[0],'site':key[1],'month':key[2],'expectedBeforeCapacity':expected,
                     'expectedEnrollment':enrollment,'capacityBinding':expected>capacity,'steps':steps})
        totals[key[0]]=totals.get(key[0],0)+enrollment
    if not rows:raise ValueError('No monthly observations')
    return {'months':rows,'totalsByScenario':totals,'expectationsNotIntegerCommitments':True,
            'crossSiteDeduplicationVerified':False,'assumptionsIndependenceOrTruthVerified':False,
            'seasonalityMustAlreadyBeInCandidates':True}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['impact','forecast'])
    p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    try:
        b=a.input.read_bytes();d=json.loads(b);result=impact(d) if a.mode=='impact' else forecast(d)
        result.update({'inputSha256':hashlib.sha256(b).hexdigest(),'mode':a.mode})
        if a.output.resolve()==a.input.resolve():raise ValueError('Output must not overwrite input')
        with a.output.open('x') as f:f.write(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
        print(json.dumps({'ok':True,'mode':a.mode,'output':str(a.output)}));return 0
    except (ValueError,KeyError,TypeError,OSError) as exc:
        print(json.dumps({'ok':False,'error':str(exc)},ensure_ascii=False));return 2

if __name__=='__main__':sys.exit(main())
