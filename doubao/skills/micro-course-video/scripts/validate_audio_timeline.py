#!/usr/bin/env python3
"""Validate narration segments against a rendered timeline."""
import argparse, json, subprocess, sys, math
from pathlib import Path

def duration(path):
    out=subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(path)],text=True)
    return float(out.strip())

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--timeline',required=True, help='JSON array or object with segments')
    ap.add_argument('--base-dir',default='.')
    ap.add_argument('--max-gap',type=float,default=0.35)
    args=ap.parse_args()
    data=json.loads(Path(args.timeline).read_text())
    segs=data.get('segments',data) if isinstance(data,dict) else data
    if not isinstance(segs,list) or not segs: raise SystemExit('timeline must contain non-empty segments array')
    prev_end=0.0; errors=[]; warnings=[]
    for i,s in enumerate(segs):
        start=float(s.get('start_sec',s.get('start',0))); end=float(s.get('end_sec',s.get('end',0)))
        if not math.isfinite(start) or not math.isfinite(end) or start<0: errors.append(f'{i}: timestamps must be finite and non-negative')
        if end<=start: errors.append(f'{i}: non-positive interval {start}-{end}')
        if start < prev_end-0.001: errors.append(f'{i}: overlap {start:.3f} < previous end {prev_end:.3f}')
        if start-prev_end > args.max_gap and i: warnings.append(f'{i}: long gap {start-prev_end:.3f}s')
        audio=s.get('audio') or s.get('audio_path')
        if audio:
            p=Path(args.base_dir)/audio
            try:
                d=duration(p); slot=end-start
                if d>slot+0.08: errors.append(f'{i}: audio {d:.3f}s exceeds slot {slot:.3f}s')
                if d<0.05: errors.append(f'{i}: audio is nearly empty')
            except Exception as e: errors.append(f'{i}: cannot probe audio {p}: {e}')
        prev_end=end
    result={'status':'failed' if errors else 'passed','errors':errors,'warnings':warnings,'segments':len(segs)}
    print(json.dumps(result,ensure_ascii=False,indent=2)); return 1 if errors else 0
if __name__=='__main__':
    try:
        sys.exit(main())
    except (ValueError, TypeError, OSError, AttributeError) as e:
        print(json.dumps({'status':'failed','errors':[str(e)]},ensure_ascii=False))
        sys.exit(1)
