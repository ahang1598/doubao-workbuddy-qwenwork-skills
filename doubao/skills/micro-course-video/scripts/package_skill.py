#!/usr/bin/env python3
"""Build the single Skill bundle excluding caches, outputs and OS metadata."""
from pathlib import Path
import zipfile, json, fnmatch
R=Path(__file__).resolve().parents[1]
DENY={'__pycache__','.DS_Store','node_modules','.git','temp_data','out','frames'}
def allowed(p):
    rel=p.relative_to(R)
    if any(x in DENY or x.endswith('.pyc') for x in rel.parts): return False
    # Apply module-local .skillignore simple glob and directory patterns.
    for parent in [R,*p.parents]:
        if parent!=R and R not in parent.parents: continue
        ignore=parent/'.skillignore'
        if not ignore.is_file(): continue
        value=p.relative_to(parent).as_posix()
        for raw in ignore.read_text().splitlines():
            pat=raw.strip()
            if not pat or pat.startswith('#'): continue
            if pat.endswith('/') and pat.rstrip('/') in p.relative_to(parent).parts: return False
            if fnmatch.fnmatch(value,pat) or fnmatch.fnmatch(p.name,pat): return False
    return True
if __name__=='__main__':
    files=sorted(p for p in R.rglob('*') if p.is_file() and allowed(p))
    assert sum(p.name.lower()=='skill.md' for p in files)==1
    target=R.parent/(R.name+'.zip')
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,p.relative_to(R.parent))
    with zipfile.ZipFile(target) as z: assert z.testzip() is None
    print(json.dumps({'path':str(target),'files':len(files),'bytes':target.stat().st_size},ensure_ascii=False))
