#!/usr/bin/env python3
"""Reuse complete independent scene projects; assemble lossless frames and encode once."""
import argparse,hashlib,json,math,os,platform,re,shutil,subprocess,tempfile,uuid
from pathlib import Path

def digest(path,memo):
    real=path.resolve();s=real.stat();version=[s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns];key=str(real)
    if memo.get(key,{}).get('version')==version:return memo[key]['sha256']
    h=hashlib.sha256()
    with real.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    value=h.hexdigest();memo[key]={'version':version,'sha256':value};return value

def tree(root,memo,exclude=()):
    entries=[]
    def walk(folder,ancestors):
        actual=folder.resolve()
        if actual in ancestors:raise ValueError('Cyclic input directory: '+str(folder))
        for p in sorted(folder.iterdir()):
            if p.resolve() in exclude:continue
            if p.name in ('.git','__pycache__','.DS_Store'):continue
            if folder==root and p.name in ('out','analysis'):continue
            if p.name=='.cache' and 'node_modules' in p.parts:continue
            if p.is_dir():walk(p,ancestors|{actual})
            elif p.is_file():entries.append([str(p.relative_to(root)),digest(p,memo)])
    walk(root,set())
    return entries

def key_for(root,memo,environment):
    return hashlib.sha256(json.dumps([environment,tree(root,memo)],sort_keys=True).encode()).hexdigest()

# Exact bundled loaders only; changes to their implementation return to conservative handling.
LOCAL_RUNTIME_HASHES = {
    "film.js": [
        "f263cddeb1773d07f9328ae7d9a79895f2dc9d31523b958b8b29307587326be9",
        "7a7205f191e5e9c36036ed7423f3efd304b1caee0bc27f0edb95cfa486c506f0",
        "2c9fd37b9ee22941a507ee00d6d6bbe5f2a98c2f7cc6cd5f81f9796dbc3044f2"
    ],
    "src/index.tsx": [
        "500b8880ccee7b59ef75cd5ab785c8fefbc369d32bd5743b40c7d58fe77107be"
    ],
    "shared/choreography/shot-program.js": [
        "edacbf4d3f6a7c23b8e9b25cad9211a578690b1efd8d5b8e487df62320fad000"
    ],
    "shared/images/image-composition.js": [
        "12f02e9c84a7bd9d344ed53958cc1be1c0b8cea23590e34a3efefbab2e1f5481"
    ]
}


def independent_sources(projects):
    imports=re.compile(r'''(?:\bfrom\s*|\bimport\s*(?:\(\s*)?|\brequire\s*\(\s*)["']([^"']+)["']''')
    unknown=re.compile(r'''(?:import|require)\s*\(\s*[^\s"']|\b(?:readFile\w*|fetch|XMLHttpRequest|WebSocket)\b|"(?:paths|extends)"\s*:|\b(?:Date|performance)\s*\.\s*now\s*\(|\bMath\s*\.\s*random\s*\(''')
    for root in projects:
        root=root.resolve()
        for p in root.rglob('*'):
            rel=p.relative_to(root)
            if rel.parts[0] in ('out','analysis','node_modules') or 'node_modules' in rel.parts:continue
            if p.is_symlink() and not p.resolve().is_relative_to(root):return False
            if not p.is_file() or p.suffix not in ('.js','.mjs','.jsx','.ts','.tsx','.json','.gltf','.html','.css','.svg'):continue
            # Registry metadata does not load rendering resources; its full bytes remain hashed.
            if p.name in ('package.json','package-lock.json'):continue
            if p.parent==root and p.name in ('render.mjs','runtime-resources.mjs','parallel-render.mjs','audio.mjs'):continue
            text=p.read_text(errors='replace')
            # Local configuration is hashed; external/absolute/dynamic inputs are not accepted.
            if p.suffix in ('.json','.gltf'):
                def local(value):
                    if isinstance(value,str):return not re.match(r'^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//|/|[A-Za-z]:[\\/])',value) and '..' not in value.replace('\\','/').split('/')
                    if isinstance(value,list):return all(local(v) for v in value)
                    if isinstance(value,dict):return all(local(v) for v in value.values())
                    return True
                try:
                    if not local(json.loads(text)):return False
                except ValueError:return False
            trusted=hashlib.sha256(p.read_bytes()).hexdigest() in LOCAL_RUNTIME_HASHES.get(str(rel),[])
            if not trusted and unknown.search(text):return False
            if p.suffix in ('.html','.css','.svg'):
                # Imports/resources with dynamic or remote resolution do not permit reuse.
                if re.search(r'''(?:src|href)\s*=\s*["'](?:https?:|//|file:)|url\(\s*["']?(?:https?:|//|file:)|@import\s+["'](?:https?:|//|file:)''',text,re.I):return False
            for spec in imports.findall(text):
                if spec.startswith(('/', 'file:', 'http:', 'https:')):return False
                if spec.startswith('.') and not (p.parent/spec).resolve().is_relative_to(root):return False
    return True

def atomic_json(path,data):
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');os.replace(temp,path)

def run(root,spec_path,out):
    cfg=json.loads((root/'video.json').read_text());spec=json.loads(spec_path.read_text());n=math.floor(cfg['duration']*cfg['fps']+0.5);entries=spec['segments']
    if not entries:raise ValueError('Need independent segment projects')
    prepared=[];ids=set();total=0
    for entry in entries:
        name=entry['id']
        if entry.get('selfContained') is not True:raise ValueError('Segment requires explicit selfContained:true: all fonts, assets and authored state must be local and deterministic')
        if not name or name in ids or not all(c.isalnum() or c in '-_' for c in name):raise ValueError('Unique segment ID required')
        ids.add(name);project=(root/entry['project']).resolve()
        if not project.is_relative_to(root) or project==root:raise ValueError('Segment project must be a separate child directory')
        for other,_,_ in prepared:
            if project.is_relative_to(other) or other.is_relative_to(project):raise ValueError('Segment source projects must not overlap')
        sub=json.loads((project/'video.json').read_text())
        if any(sub[k]!=cfg[k] for k in ('fps','width','height')) or sub.get('transparent'):raise ValueError('All segments need identical fps/dimensions and opaque frames')
        count=math.floor(sub['duration']*sub['fps']+0.5);prepared.append((project,name,count));total+=count
    if total!=n:raise ValueError('Segment frame counts must equal the authored full timeline')
    cache=root/'out/segment-cache';cache.mkdir(parents=True,exist_ok=True)
    memo_path=cache/'input-hashes.json';memo=json.loads(memo_path.read_text()) if memo_path.exists() else {}
    chrome=os.environ.get('CHROME_PATH') or next((p for p in ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/usr/bin/google-chrome','/usr/bin/chromium','/usr/local/bin/chromium'] if Path(p).is_file()),None)
    if not chrome:raise ValueError('Set CHROME_PATH to the actual installed browser')
    environment={'node':subprocess.check_output(['node','--version'],text=True).strip(),'chrome':subprocess.check_output([chrome,'--version'],text=True).strip(),'chromeFile':digest(Path(chrome),memo),'system':[platform.system(),platform.release(),platform.machine()],'environment':dict(os.environ)}
    narrow=independent_sources([p for p,_,_ in prepared])
    def environment_now():
        shared=tree(root,memo,exclude={p for p,_,_ in prepared} if narrow else set())
        return {**base_environment,'sharedInputs':shared}
    base_environment={**environment,**({'nonReusableRun':str(uuid.uuid4())} if not narrow else {})}
    environment=environment_now()
    records=[];offset=0
    with tempfile.TemporaryDirectory(prefix='assemble-',dir=cache) as temporary:
        frames=Path(temporary)/'frames';frames.mkdir()
        for project,name,count in prepared:
            key=key_for(project,memo,environment);dest=cache/(name+'-'+key);receipt=dest/'frames.json';reused=False
            if receipt.exists():
                try:
                    saved=json.loads(receipt.read_text())
                    reused=len(saved)==count and all((dest/f).is_file() and digest(dest/f,memo)==h for f,h in saved.items())
                except (ValueError,OSError):reused=False
            if not reused:
                shutil.rmtree(dest,ignore_errors=True);dest.mkdir()
                subprocess.run(['node',str(project/'render.mjs'),'--project',str(project),'--frames',str(dest),'--chrome',chrome],check=True)
                files=sorted(dest.glob('*.png'),key=lambda p:int(''.join(c for c in p.stem if c.isdigit())))
                if len(files)!=count:raise ValueError('Missing actual segment output frames: '+name)
                if key_for(project,memo,environment)!=key:raise ValueError('Source changed while rendering segment: '+name)
                saved={f.name:digest(f,memo) for f in files};atomic_json(receipt,saved)
            else:files=[dest/f for f in saved]
            for i,file in enumerate(files):
                target=frames/(str(offset+i).zfill(8)+'.png')
                try:os.link(file,target)
                except OSError:shutil.copyfile(file,target)
            offset+=count;records.append({'id':name,'reused':reused,'frames':count,'key':key})
        if environment_now()!=environment:raise ValueError('Shared inputs changed during segment rendering')
        subprocess.run(['node',str(root/'render.mjs'),'--project',str(root),'--encode','--frames',str(frames),'--out',str(out)],check=True)
    atomic_json(memo_path,memo)
    receipt=root/'analysis/segments.json';receipt.parent.mkdir(exist_ok=True);atomic_json(receipt,{'segments':records,'frames':n,'output':str(out),'invalidation':'independent-projects' if narrow else 'no-reuse-dynamic-inputs'})
    return {'segments':records,'output':str(out)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',required=True,type=Path);p.add_argument('--spec',required=True,type=Path);p.add_argument('--out',default='out/main.mp4',type=Path);a=p.parse_args();r=a.project.resolve();print(json.dumps(run(r,(r/a.spec).resolve(),(r/a.out).resolve()),ensure_ascii=False))
if __name__=='__main__':main()
