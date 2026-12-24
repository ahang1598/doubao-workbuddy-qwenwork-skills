#!/usr/bin/env python3
"""Resolve either segment-array or id-keyed browser timeline without changing renderer schema."""
import json, pathlib, math, sys

def resolve(cfg):
    if not isinstance(cfg, dict): raise ValueError('timeline must be a JSON object')
    fps=float(cfg.get('fps',20)); gap=float(cfg.get('gap',1.0))
    if not math.isfinite(fps) or fps<=0 or not math.isfinite(gap) or gap<0:
        raise ValueError('fps must be positive and gap non-negative')
    segments=cfg.get('segments')
    if segments is None:
        segments=[dict(value,id=key) for key,value in cfg.items() if isinstance(value,dict)]
    if not isinstance(segments,list) or not segments: raise ValueError('timeline needs non-empty segments or id-keyed duration objects')
    rows=[]; cursor=0.; seen=set()
    for s in segments:
        if not isinstance(s,dict) or not s.get('id') or s['id'] in seen:
            raise ValueError('segments need unique non-empty ids')
        seen.add(s['id']); d=float(s.get('dur',0))
        if not math.isfinite(d) or d<=0: raise ValueError(f"{s['id']}: dur must be positive")
        rows.append({**s,'title':s.get('title',s['id']),'start':round(cursor,6),'end':round(cursor+d,6)})
        cursor+=d+gap
    total=cursor-gap
    return {'fps':fps,'gap':gap,'total':total,'frames':math.ceil(total*fps),'segments':rows}

def main():
    root=pathlib.Path(__file__).resolve().parent.parent
    try:
        result=resolve(json.loads((root/'web/timeline.json').read_text(encoding='utf-8')))
        out=root/'out';out.mkdir(exist_ok=True)
        (out/'timeline_resolved.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'ok':True,'output':str(out/'timeline_resolved.json'),'frames':result['frames']},ensure_ascii=False));return 0
    except (ValueError,TypeError,OSError) as e:
        print(json.dumps({'ok':False,'error':str(e)},ensure_ascii=False));return 1
if __name__=='__main__':sys.exit(main())
