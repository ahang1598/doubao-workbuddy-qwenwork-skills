#!/usr/bin/env python3
"""Check required/optional condition propagation across report artifacts."""
import argparse,json,sys
from pathlib import Path

ALLOWED={'required','optional'}

def load_json(path):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError('duplicate JSON key')
            out[k]=v
        return out
    return json.loads(Path(path).read_text(encoding='utf-8'),object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('non-finite JSON')))

def audit(payload):
    occurrences=payload.get('occurrences') if isinstance(payload,dict) else None
    if not isinstance(occurrences,list) or not occurrences:raise ValueError('nonempty occurrences required')
    grouped={};errors=[]
    for i,item in enumerate(occurrences):
        if not isinstance(item,dict) or set(item)!={'condition_id','artifact','section','requirement'}:
            errors.append({'index':i,'error':'invalid fields'});continue
        cid=item['condition_id'];req=item['requirement']
        if not all(isinstance(item[k],str) and item[k].strip() for k in ['condition_id','artifact','section']):
            errors.append({'index':i,'error':'blank identity'});continue
        if not isinstance(req,str) or req not in ALLOWED:errors.append({'index':i,'error':'invalid requirement'});continue
        grouped.setdefault(cid,[]).append(item)
    conditions=[]
    for cid,items in grouped.items():
        states={x['requirement'] for x in items}
        cross=len({(x['artifact'],x['section']) for x in items})>=2
        ok=len(states)==1
        conditions.append({'condition_id':cid,'occurrences':len(items),'cross_artifact_or_section':cross,
                           'requirements':sorted(states),'consistent':ok})
        if not ok:errors.append({'condition_id':cid,'error':'required/optional conflict'})
    return {'scope':'condition identity and requirement consistency only; does not judge risk or approval',
            'passed':not errors,'conditions':conditions,'errors':errors}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--input',required=True);args=ap.parse_args()
    try:r=audit(load_json(args.input))
    except (OSError,ValueError) as exc:
        print(json.dumps({'passed':False,'error_type':type(exc).__name__}));return 2
    print(json.dumps(r,ensure_ascii=False,indent=2));return 0 if r['passed'] else 1
if __name__=='__main__':sys.exit(main())
