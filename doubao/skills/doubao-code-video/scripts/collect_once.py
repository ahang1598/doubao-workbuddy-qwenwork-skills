#!/usr/bin/env python3
"""Fetch one public source with at most one retry; preserve existing output on failure."""
import argparse,json,os,sys,tempfile,urllib.request,urllib.error
from pathlib import Path

def fetch_once(url,out,timeout=20):
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(prefix='.'+out.name+'-',dir=out.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CodeVideoStudio/1.0'}),timeout=timeout) as response:
                if response.status and response.status>=400:raise RuntimeError('HTTP '+str(response.status))
                while True:
                    chunk=response.read(1024*1024)
                    if not chunk:break
                    stream.write(chunk)
        os.replace(temp,out)
        return {'status':'success','output':str(out),'bytes':out.stat().st_size}
    except Exception:
        Path(temp).unlink(missing_ok=True);raise

def fetch(url,out,timeout=20):
    limit=1 if os.environ.get('CVS_EXTERNAL_ATTEMPT') else 2
    for attempt in range(1,limit+1):
        try:
            return {**fetch_once(url,out,timeout),'attempts':attempt}
        except (urllib.error.URLError,TimeoutError,ConnectionError) as error:
            if attempt==limit:
                error.attempts=attempt
                raise


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('url');p.add_argument('--out',required=True,type=Path);p.add_argument('--timeout',default=20,type=float);a=p.parse_args()
    if not a.url.startswith(('http://','https://')) or a.timeout<=0:p.error('Need HTTP(S) URL and positive timeout')
    try:print(json.dumps(fetch(a.url,a.out,a.timeout),ensure_ascii=False))
    except Exception as e:
        print(json.dumps({'status':'failed','error':str(e),'continued':False,'attempts':getattr(e,'attempts',0)},ensure_ascii=False),file=sys.stderr);raise SystemExit(1)
if __name__=='__main__':main()
