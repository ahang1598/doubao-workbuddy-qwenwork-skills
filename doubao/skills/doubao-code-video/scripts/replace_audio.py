#!/usr/bin/env python3
"""Replace only the soundtrack of an unchanged picture; stream-copy video."""
import argparse,json,os,subprocess,tempfile
from pathlib import Path

def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))

def replace(video,audio,out):
    video,audio,out=map(lambda p:Path(p).resolve(),(video,audio,out))
    if out in (video,audio):raise ValueError('Use a separate output path; preserve both sources')
    v=next(s for s in probe(video)['streams'] if s['codec_type']=='video');a=probe(audio)
    if not any(s['codec_type']=='audio' for s in a['streams']):raise ValueError('No audio stream')
    duration=float(v.get('duration') or probe(video)['format']['duration'])
    rate=v.get('avg_frame_rate','30/1').split('/');fps=float(rate[0])/float(rate[1])
    length=float(a['format']['duration'])
    if length>duration+1/max(fps,1):raise ValueError('New audio exceeds the unchanged picture; update the content timeline before rendering')
    out.parent.mkdir(parents=True,exist_ok=True);fd,temp=tempfile.mkstemp(prefix='.'+out.stem+'-',suffix=out.suffix,dir=out.parent);os.close(fd)
    try:
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-xerror','-y','-i',str(video),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-map_metadata','0','-c:v','copy','-af','apad','-c:a','aac','-b:a','192k','-ar','48000','-t',str(duration),'-movflags','+faststart',temp],check=True)
        os.replace(temp,out)
    finally:Path(temp).unlink(missing_ok=True)
    return {'output':str(out),'picture':'stream-copy','duration':duration}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--video',required=True);p.add_argument('--audio',required=True);p.add_argument('--out',required=True);a=p.parse_args();print(json.dumps(replace(a.video,a.audio,a.out),ensure_ascii=False))
if __name__=='__main__':main()
