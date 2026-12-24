#!/usr/bin/env python3
"""Upsert authored shots/events/assets in the existing schema; preserve unrelated fields."""
import argparse,copy,json,math,os,tempfile
from pathlib import Path

def merge(old,new):
    for key,value in new.items():
        if isinstance(value,dict) and isinstance(old.get(key),dict):merge(old[key],value)
        else:old[key]=copy.deepcopy(value)
    return old

def upsert(old,rows):
    result=copy.deepcopy(old);indexes={r['id']:i for i,r in enumerate(result)};seen=set()
    for row in rows:
        key=row.get('id')
        if not isinstance(key,str) or not key or key in seen:raise ValueError('Need unique nonempty patch IDs')
        seen.add(key)
        if key in indexes:merge(result[indexes[key]],row)
        else:indexes[key]=len(result);result.append(copy.deepcopy(row))
    return result

def resource_path(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute() or '..' in Path(name).parts:
        raise ValueError('Resource manifest must be a public-relative filename')
    public=(root/'public').resolve();path=(public/name).resolve()
    if not path.is_relative_to(public):raise ValueError('Resource manifest escapes public/')
    return path


def update(root,patch):
    allowed={'shots','events','assets','captions','production','video'}
    if set(patch)-allowed:raise ValueError('Unknown patch keys: '+str(set(patch)-allowed))
    files={'production':root/'production.json','video':root/'video.json'}
    original={k:p.read_bytes() for k,p in files.items()};data={k:json.loads(v) for k,v in original.items()}
    if data['production'].get('schemaVersion')!=2:raise ValueError('Migrate the existing project to schema 2 before updating')
    old_video=copy.deepcopy(data['video'])
    for key in ('production','video'):
        if key in patch:merge(data[key],patch[key])
    if data['production'].get('schemaVersion')!=2:raise ValueError('Cannot replace the current schema')
    for key,default in [('timeline','timeline.json'),('assets','assets.json')]:
        path=resource_path(root,data['video'].get(key,default));old=resource_path(root,old_video.get(key,default))
        files[key]=path;original[key]=path.read_bytes() if path.exists() else None
        source=original[key] if original[key] is not None else old.read_bytes()
        data[key]=json.loads(source)
    if len(set(files.values()))!=len(files):raise ValueError('Configuration and manifest paths must be distinct')
    for key,owner in [('shots','production'),('events','timeline'),('captions','timeline'),('assets','assets')]:
        if key in patch:data[owner][key]=upsert(data[owner].get(key,[]),patch[key])
    fps=data['video']['fps'];duration=data['video']['duration']
    if type(fps) not in (int,float) or type(duration) not in (int,float) or not math.isfinite(fps) or not math.isfinite(duration) or fps<=0 or duration<=0:
        raise ValueError('Need positive finite fps and duration')
    n=math.floor(fps*duration+0.5)
    if n<1:raise ValueError('Need at least one frame')
    data['video']['duration']=n/fps;data['timeline'].update(fps=fps,duration=n/fps)
    for shot in data['production']['shots']:
        a,b=shot['startFrame'],shot['endFrame']
        if type(a)!=int or type(b)!=int or not 0<=a<b<=n:raise ValueError('Shot range outside authored project: '+shot['id'])
    for event in data['timeline']['events']:
        if type(event.get('frame'))!=int or not 0<=event['frame']<n:raise ValueError('Need real integer event frame: '+event['id'])
    changed={k:json.dumps(v,ensure_ascii=False,indent=2).encode()+b'\n' for k,v in data.items() if original[k] is None or v!=json.loads(original[k])}
    staged={}
    try:
        for key,content in changed.items():
            files[key].parent.mkdir(parents=True,exist_ok=True)
            fd,name=tempfile.mkstemp(prefix='.'+files[key].name,dir=files[key].parent)
            with os.fdopen(fd,'wb') as stream:stream.write(content)
            staged[key]=Path(name)
        completed=[]
        try:
            for key,temp in staged.items():os.replace(temp,files[key]);completed.append(key)
        except Exception:
            for key in completed:
                if original[key] is None:files[key].unlink(missing_ok=True)
                else:files[key].write_bytes(original[key])
            raise
    finally:
        for p in staged.values():p.unlink(missing_ok=True)
    return {'updated':[str(files[k]) for k in changed],'schemaVersion':2}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',required=True,type=Path);p.add_argument('--patch',required=True,type=Path);a=p.parse_args();root=a.project.resolve();lock=root/'analysis/.project-update.lock';lock.parent.mkdir(exist_ok=True)
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    try:
        os.write(fd,str(os.getpid()).encode());print(json.dumps(update(root,json.loads((root/a.patch).read_text())),ensure_ascii=False))
    finally:os.close(fd);lock.unlink()
if __name__=='__main__':main()
