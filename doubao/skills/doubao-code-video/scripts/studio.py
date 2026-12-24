#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Creative selection, guides, reusable motions and art kits."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse as motion_argparse
import json as motion_json
import math as motion_math
import hashlib as motion_hashlib
import os as motion_os
import re as motion_re
from pathlib import Path as motion_Path
import shutil as motion_shutil
import tempfile as motion_tempfile
from functools import lru_cache as motion_cache
from threading import RLock as motion_RLock
motion_read_lock = motion_RLock()

motion_path_locks = {}

def path_read_lock(path):
    # Only lock lookup is shared; independent files do not wait for disk I/O.
    with motion_read_lock:
        if path not in motion_path_locks:
            motion_path_locks[path] = motion_RLock()
        return motion_path_locks[path]

@motion_cache(maxsize=128)
def _cached_text(path, modified_ns, size):
    return path.read_text(encoding='utf-8')

def load_text(path):
    path = motion_Path(path).resolve()
    stat = path.stat()
    with path_read_lock(path):
        return _cached_text(path, stat.st_mtime_ns, stat.st_size)

@motion_cache(maxsize=32)
def _cached_json(path, modified_ns, size):
    return motion_json.loads(_cached_text(path, modified_ns, size))

def load_json(path):
    path = motion_Path(path).resolve()
    stat = path.stat()
    with path_read_lock(path):
        return _cached_json(path, stat.st_mtime_ns, stat.st_size)

motion_LIBRARY = motion_Path(__file__).resolve().parent.parent / 'assets/motions'

def motion_load_catalog():
    return load_json(motion_LIBRARY / 'catalog.json')

def motion_resolve(key):
    row = next((t for t in motion_load_catalog()['templates'] if key in (t['id'], t.get('group'))), None)
    if row is None:
        raise ValueError('Unknown motion: ' + key)
    return row



def motion_registry(rows):
    imports, entries = [], []
    for i, t in enumerate(rows):
        imports.append("import {%s as C%d, %s as D%d} from './%s';" % (t['component'], i, t['durationExport'], i, t['source'][:-4]))
        ref = ''
        if t.get('referenceSource'):
            imports.append("import {%s as R%d} from './%s';" % (t['referenceComponent'], i, t['referenceSource'][:-4]))
            ref = ', referenceComponent: R%d' % i
        entries.append("%s: {component:C%d, durationInFrames:D%d, fps:30, preferred:%s%s}" % (motion_json.dumps(t['id']), i, i, str(t['preferred']).lower(), ref))
    return '\n'.join(imports) + '\nexport const templateRegistry={\n' + ',\n'.join(entries) + '\n} as const;\n'

def motion_dependency_files(rows):
    """Resolve both variants and all relative imports before writing a project."""
    root = motion_LIBRARY.resolve()
    pending = [root/'adapter.tsx'] + [root/t[k] for t in rows for k in ('source','referenceSource') if t.get(k)]
    selected = set()
    imports = motion_re.compile(r'''(?:\bfrom\s*|\bimport\s*(?:\(\s*)?|\brequire\s*\(\s*)["'](\.[^"']+)["']''')
    while pending:
        file = pending.pop().resolve()
        if not file.is_relative_to(root) or not file.is_file():
            raise ValueError('Missing or unsafe motion dependency: ' + str(file))
        rel = file.relative_to(root).as_posix()
        if rel == 'registry.ts' or rel in selected:
            continue
        selected.add(rel)
        if file.suffix not in ('.ts','.tsx','.js','.mjs','.jsx'):
            continue
        for spec in imports.findall(load_text(file)):
            base = file.parent/spec
            candidates = [base] + [motion_Path(str(base)+ext) for ext in ('.ts','.tsx','.js','.mjs','.jsx','.json')] + [base/('index'+ext) for ext in ('.ts','.tsx','.js','.json')]
            target = next((p for p in candidates if p.is_file()), None)
            if target is None:
                raise ValueError('Unresolved motion import: ' + rel + ' -> ' + spec)
            pending.append(target)
    # License and provenance accompany the copied implementation.
    selected.update(p for p in ('LICENSE','NOTICE') if (root/p).is_file())
    return selected

def motion_needs_public_assets(rows, files, catalog):
    """Reuse a recorded dependency index; changed or unknown sources keep all assets."""
    index = catalog.get('textureFreeMotions', {})
    if not all(row['id'] in index.get('ids', []) for row in rows):
        return True
    hashes = index.get('sources', {})
    for rel in files:
        if motion_Path(rel).suffix not in ('.ts','.tsx','.js','.mjs','.jsx','.json'):
            continue
        if hashes.get(rel) != motion_hashlib.sha256(load_text(motion_LIBRARY/rel).encode('utf-8')).hexdigest():
            return True
    return False

def motion_export_library(out, keys=None, catalog=None, public_out=None, full_library=False):
    out = motion_Path(out).resolve()
    if out.exists():
        raise ValueError('Destination exists; preserve project edits and use a new directory')
    rows = (catalog or motion_load_catalog())['templates'] if keys is None else [motion_resolve(k) for k in keys]
    if not rows or len({t['id'] for t in rows}) != len(rows):
        raise ValueError('Select unique nonempty motion IDs')
    full_library = full_library or keys is None
    files = None if full_library else motion_dependency_files(rows)
    # Only indexed, unchanged texture-free implementations skip public files.
    # Dynamic paths, changed dependencies and full exports retain all variants.
    package = load_json(motion_LIBRARY/'package.json')
    if full_library:
        required_packages = package['dependencies']
    else:
        imports = motion_re.compile(r'''(?:\bfrom\s*|\bimport\s*(?:\(\s*)?|\brequire\s*\(\s*)["']([^"']+)["']''')
        external = {spec.split('/')[0] if not spec.startswith('@') else '/'.join(spec.split('/')[:2]) for rel in files if motion_Path(rel).suffix in ('.ts','.tsx','.js','.mjs') for spec in imports.findall(load_text(motion_LIBRARY/rel)) if not spec.startswith('.')}
        if 'react' in external:
            external.add('react-dom')
        required_packages = {name:version for name,version in package['dependencies'].items() if name in external}
    needs_assets = full_library or motion_needs_public_assets(rows, files, catalog or motion_load_catalog())
    assets = [f for f in (motion_LIBRARY / 'public').rglob('*') if f.is_file()] if needs_assets else []
    if public_out:
        public_out = motion_Path(public_out).resolve()
        if out == public_out or out in public_out.parents or public_out in out.parents:
            raise ValueError('public-out must be separate from the library destination')
        for f in assets:
            dest = public_out / f.relative_to(motion_LIBRARY / 'public')
            if dest.exists() and (not dest.is_file() or dest.read_bytes() != f.read_bytes()):
                raise ValueError('Preserve existing public asset: ' + str(dest))
    out.parent.mkdir(parents=True, exist_ok=True)
    temp = motion_Path(motion_tempfile.mkdtemp(prefix='.motions-', dir=out.parent))
    try:
        stage = temp / 'library'
        if full_library:
            def ignore(directory, names):
                excluded = {'node_modules','out','.cache','__pycache__'}
                if motion_Path(directory).resolve() == motion_LIBRARY.resolve() and public_out:
                    excluded.add('public')
                return [name for name in names if name in excluded]
            motion_shutil.copytree(motion_LIBRARY, stage, copy_function=motion_shutil.copyfile, ignore=ignore)
        else:
            stage.mkdir()
            for rel in sorted(files):
                dest = stage/rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                motion_shutil.copyfile(motion_LIBRARY/rel, dest)
            if not public_out:
                (stage/'public').mkdir()
                for f in assets:
                    dest = stage/'public'/f.relative_to(motion_LIBRARY/'public')
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    motion_shutil.copyfile(f,dest)
        for current, _, _ in motion_os.walk(stage):
            motion_Path(current).chmod(0o755)
        (stage / 'registry.ts').write_text(motion_registry(rows), encoding='utf-8')
        if public_out:
            public_out.mkdir(parents=True,exist_ok=True)
            for f in assets:
                dest = public_out / f.relative_to(motion_LIBRARY / 'public')
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not dest.exists():
                    motion_shutil.copyfile(f, dest)
        stage.rename(out)
    finally:
        motion_shutil.rmtree(temp)
    return {'out':str(out), 'ids':[t['id'] for t in rows], 'registryKeys':[t['id'] for t in rows], 'requiredPackages':required_packages, 'exportMode':'full-library' if full_library else 'selected-dependencies', 'publicAssets':str(public_out or out/'public'), 'publicAssetCount':len(assets), 'next':'Read motion show ID integration: author a local component from the exported source and bind its phases to the authored event window. Exported candidates do not allocate shots or determine film duration. MotionShot/MotionProductionShot are full-demo renderers only for an explicitly requested source demo.'}

def motion_editable_inputs(key, variant='default'):
    row = motion_resolve(key)
    key = row['id']
    variant = 'reference' if variant == 'default' else variant
    manual = row.get('hasLiteralInputs') is False or bool(row.get('referenceSource') and variant != 'reference')
    data = None if manual else load_json(motion_LIBRARY / 'editable-inputs.json')
    manual = manual or key not in data['templates']
    if manual:
        return {'template':key,'variant':variant,'fields':[], 'source':'src/motions/'+(row.get('referenceSource',row['source']) if variant=='reference' else row['source']), 'manualSourceEditing':True, 'note':'Edit the actual text arrays, geometry, phase constants and shared art helpers in the exported project source. Automatic literal inputs are available only for registered implementations; Default inputs target the reference implementation; --variant preferred requests the clear implementation.'}
    info = data['templates'][key]
    files = info.get('files', [info['source']])
    return {'template':key, 'variant':variant, 'fields':[{**f,'file':p} for p in files for f in data['files'][p]['fields']], 'layout':'adapter.tsx: scale, x, y, contain/cover', 'timing':'motion timing; reference (source alias)/compact/standard/explain are phase references, not film length; author local anchors', 'artKits':'studio.py art list; adapt --values supports artKit', 'limits':'Literal source inputs; actual text, layout and object capacity still require task-specific implementation.'}

def motion_input_summary(info, include_all=False):
    fields = info['fields']
    return {**{k:v for k,v in info.items() if k!='fields'}, 'fieldCount':len(fields), 'includedKinds':'all' if include_all else ['text','font','asset'], 'fields':[{k:f[k] for k in ('id','label','kind','value','file')} for f in fields if include_all or f['kind'] in ('text','font','asset')]}

def motion_integration_example(motion):
    """Author-owned local component contract, never a ready-made demo shot."""
    mid = motion['id']
    snippet = """import React from 'react';
import {AbsoluteFill} from 'remotion';
// Supply a real local component extracted/adapted from the exported source.
// It must draw this film's subject, consume the props below, and preserve the
// adopted shape/layers/action phases. A generic ease helper alone is not reuse.
type LocalProps = {frame:number;durationFrames:number;progress:number;
  active:boolean;subject:{label:string}};
export const bindSubject = (LocalMotion:React.ComponentType<LocalProps>) => {
  const SubjectShot = ({cfg,events,frame}:any) => {
    const start = events.frame('subject-start');
    const end = events.frame('subject-settled');
    if(end<=start) throw new Error('Need a positive authored event window');
    const local = Math.max(0,Math.min(end-start-1,frame-start));
    // Layout and duration come from this film, not the demo's full board.
    // Before/after the window draw the same subject's initial/final state;
    // the next authored shot takes over that state at its own event.
    return <AbsoluteFill style={{backgroundColor:cfg.theme?.bg||'#fff'}}>
      <div style={{position:'absolute',left:cfg.width*.12,top:cfg.height*.2,
        width:cfg.width*.76,height:cfg.height*.55}}>
        <LocalMotion frame={local} durationFrames={end-start}
          progress={local/Math.max(1,end-start-1)}
          active={frame>=start&&frame<end} subject={{label:'本片的真实对象'}}/>
      </div>
    </AbsoluteFill>;
  };
  return {subject:SubjectShot};
};
// In your authored shots.tsx: export const registry=bindSubject(YourLocalMotion);
// YourLocalMotion is project code YOU implement, not a module auto-exported by --motions.
"""
    return {'kind':'local-component-contract', 'shotsTsx':snippet,
      'exampleOnly':'以下180帧/24–66帧仅为30fps、6秒内容段的配置示意；先按本片内容和声音定镜头及事件，再改这些值。不是原例时长，也不是自动生成的可交付镜头。',
      'eventsExample':[{'id':'subject-start','frame':24},{'id':'subject-settled','frame':66}],
      'shotExample':{'id':'subject','startFrame':0,'endFrame':180,'renderer':'subject','status':'draft',
        'purpose':'本片真实主体的变化与可读结果','content':[],'objectIds':['subject'],
        'handoff':{'description':'下一镜接手同一主体的结果状态、位置与大小'},
        'motions':[{'id':'subject-motion','template':mid,'mode':'modify','startFrame':24,'endFrame':66}]},
      'adapt':'候选只导出源码和依赖，不分配镜头或占片长。先在工程副本实现 YourLocalMotion，迁移所选源动作的实际几何、层次和阶段，接入真实内容；有现成参数化适配器优先消费其几何。把源关键阶段映射到本片事件窗口，结果状态由作者镜头接续。实际调用后再将status改为implemented；示例绑定、导出文件或通用缓动不等于采用。整板适配器仅用于明确请求的原例演示。'}


def motion_main(scope='all'):
    parser = motion_argparse.ArgumentParser(description='Motion components: discover, adapt and export')
    sub = parser.add_subparsers(dest='command', required=True)
    listing = sub.add_parser('list')
    listing.add_argument('--query', default='')
    listing.add_argument('--preferred', action='store_true')
    display = listing.add_mutually_exclusive_group()
    display.add_argument('--compact', action='store_true', help='Mechanism catalogue with search terms')
    display.add_argument('--overview', action='store_true', help='Brief ID, purpose and source duration; share once across a film')
    show = sub.add_parser('show'); show.add_argument('key'); show.add_argument('--section'); show.add_argument('--variant', choices=['default','preferred','reference'], default='reference' if scope=='reference' else 'default')
    show.add_argument('--all-inputs', action='store_true', help='Also include color and numeric literals in the same response')
    export = sub.add_parser('export')
    export.add_argument('--out', type=motion_Path, required=True)
    export.add_argument('--keys', nargs='+', help='IDs or group aliases; space or comma separated')
    export.add_argument('--preferred','--preferred-only', action='store_true')
    export.add_argument('--full-library', action='store_true', help='Copy the complete library; --keys otherwise exports selected source dependencies')
    export.add_argument('--public-out', type=motion_Path)
    inputs = sub.add_parser('inputs'); inputs.add_argument('key')
    inputs.add_argument('--variant', choices=['default','preferred','reference'], default='reference' if scope=='reference' else 'default')
    inputs.add_argument('--kind', choices=['text','color','font','asset','number','all'], default='text')
    inputs.add_argument('--query', default=''); inputs.add_argument('--limit',type=int,default=30);inputs.add_argument('--offset',type=int,default=0)
    timing = sub.add_parser('timing');timing.add_argument('key')
    timing.add_argument('--pace', choices=['reference','source','compact','standard','explain'],default='reference',help='Reference phase coordinates only; source is a compatibility alias, never a film/shot duration requirement')
    timing.add_argument('--fps',type=float,default=30)
    adapt = sub.add_parser('adapt');adapt.add_argument('--out',type=motion_Path,required=True);adapt.add_argument('--values',type=motion_Path,required=True)
    args = parser.parse_args();catalog = motion_load_catalog()
    rows = [t for t in catalog['templates'] if (scope!='preferred' or t['preferred']) and (scope!='reference' or t.get('legacyReference') or not t['preferred'])]
    try:
        if args.command=='list':
            q=args.query.casefold()
            matched=[t for t in rows if (not args.preferred or t['preferred']) and q in ' '.join(str(t.get(k,'')) for k in ('id','group','name','category','task','searchTerms')).casefold()]
            if args.overview:
                result=[{'id':t['id'],'task':t['task'],'seconds':round(t['sourceDurationSeconds'],2)} for t in matched]
            else:
                result=[({'id':t['id'],'name':t['name'],'task':t['task'],'mechanismFamily':t.get('selection',{}).get('mechanismFamily'),'searchTerms':t.get('searchTerms',[])} if args.compact else {k:t[k] for k in ('id','group','name','category','task','sourceDurationFrames','sourceDurationSeconds','preferred','tags','selection')}) for t in matched]
        elif args.command=='show':
            t=motion_resolve(args.key)
            source=t['source'] if args.variant=='preferred' else t.get('referenceSource',t['source'])
            inputs=motion_editable_inputs(t['id'],args.variant)
            result={**t,'source':str(motion_LIBRARY/source),'recipe':str(motion_LIBRARY/t['card']),'strategy':read_reference(t['card'], args.section, base=motion_LIBRARY)['content'],'variant':args.variant,'contentInputs':motion_input_summary(inputs,args.all_inputs) | {'command':'python3 scripts/studio.py motion inputs '+t['id']+' --variant '+args.variant},'timingCommand':'python3 scripts/studio.py motion timing '+t['id']+' --pace reference --fps 30'}
            result['timingProfiles']=load_json(motion_LIBRARY/'timing-profiles.json')[t['id']]
            result['integration']=motion_integration_example(t)
            result['timingUse']='Source timing is reference only; choose film length from content and bind source phases to authored local events.'
        elif args.command=='timing':
            t=motion_resolve(args.key);row=load_json(motion_LIBRARY/'timing-profiles.json')[t['id']]
            if not motion_math.isfinite(args.fps) or args.fps<=0:raise ValueError('Invalid fps')
            if args.pace in ('reference','source'):
                frames=motion_math.ceil(t['sourceDurationFrames']*args.fps/30)
                anchors=[{'at':0,'source':0},{'at':frames-1,'source':t['sourceDurationFrames']-1}]
            else:
                anchors=[{'at':motion_math.floor(a['at']*args.fps/30+0.5),'source':a['source']} for a in row['presets'][args.pace]['anchors30']]
            if any(b['at']<=a['at'] for a,b in zip(anchors,anchors[1:])):raise ValueError('FPS too low to preserve phases')
            result={'template':t['id'],'pace':'source' if args.pace=='reference' else args.pace,'requestedPace':args.pace,'timingRole':'source-reference-not-shot-duration','label':'参考阶段坐标，不分配镜头或占片长','adapterUse':'reference is a CLI label only. Prefer passing the returned anchors into an authored local window; pace retains the original adapter-compatible name. Do not pass reference as a MotionShot pace prop.','usage':'These are source phase coordinates, not an allocated shot. Set film length from content and audio; map only adopted phases to authored local event anchors. source is a compatibility alias for reference.','fps':args.fps,'frames':anchors[-1]['at']+1,'anchors':anchors,'events':row['events'],'sourceTimingOnly':args.pace in ('reference','source') or row.get('sourceTimingOnly',False),'endBehavior':'hide','handoff':'Parent scene continues the result or next event after this window; hold is explicit.'}
        elif args.command=='inputs':
            result=motion_editable_inputs(args.key,args.variant)
            if not 1<=args.limit<=100 or args.offset<0:raise ValueError('Use limit 1..100 and nonnegative offset')
            fields=[f for f in result['fields'] if (args.kind=='all' or f['kind']==args.kind) and args.query.casefold() in (f['label']+' '+str(f['value'])).casefold()]
            def field_row(f):
                source=load_text(motion_LIBRARY/f['file']);line=source.count('\n',0,f['start'])+1
                return {'path':'src/motions/'+f['file'],'line':line,'field':f['label'],'kind':f['kind'],'value':f['value'],'adaptKey':f['id']}
            result.update(total=len(fields),offset=args.offset,nextOffset=args.offset+args.limit if args.offset+args.limit<len(fields) else None,fields=[field_row(f) for f in fields[args.offset:args.offset+args.limit]],pathBase='PROJECT; default Remotion export is src/motions. For --out DIR substitute that directory.',compatibility='adaptKey is retained only for legacy motion adapt --values; edit path+field directly in the project copy.')
        elif args.command=='adapt':
            result=motion_adapt_library(args.out,motion_json.loads(args.values.read_text()))
        else:
            keys=[k for word in args.keys for k in word.split(',')] if args.keys is not None else None
            chosen=[t for t in rows if not args.preferred or t['preferred']]
            result=motion_export_library(args.out,[t['id'] for t in chosen] if args.preferred and keys is None else keys,{**catalog,'templates':chosen},args.public_out,args.full_library)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
    print(motion_json.dumps(result,ensure_ascii=False,indent=None if args.command=='list' and args.overview else 2))
    return 0

def motion_adapt_library(out, values):
    data = load_json(motion_LIBRARY / 'editable-inputs.json')
    if not (out / 'registry.ts').is_file():
        raise ValueError('Export the library into this directory first')
    if not isinstance(values, dict) or set(values) - {'values', 'artKit'}:
        raise ValueError('Expected {values: {inputId: value}, artKit?: id}')
    data = {**data, 'files':{rel:info for rel,info in data['files'].items() if (out/rel).is_file()}}
    requested = values.get('values', {})
    if not isinstance(requested, dict):
        raise ValueError('values must map source input IDs to actual values')
    font_ids = {f['id'] for info in data['files'].values() for f in info['fields'] if f['kind'] == 'font'}
    previous_path = out / 'content-config.json'
    previous = motion_json.loads(previous_path.read_text()) if previous_path.is_file() else {}
    previous_values = previous.get('values', {})
    if not isinstance(previous_values, dict):
        raise ValueError('Previous content-config.json values must be an object')
    changes = {**{k: v for (k, v) in previous_values.items() if k in font_ids}, **requested}
    known = {f['id'] for info in data['files'].values() for f in info['fields']}
    if set(changes) - known:
        raise ValueError('Unknown editable input: ' + str(sorted(set(changes) - known)))
    kit = None
    if values.get('artKit'):
        kits = motion_json.loads((motion_LIBRARY.parents[1] / 'assets/shared/style/art-kits.json').read_text())
        if values['artKit'] not in kits:
            raise ValueError('Unknown executable art kit')
        kit = kits[values['artKit']]
    state_path = out / 'adaptation-state.json'
    state = motion_json.loads(state_path.read_text()) if state_path.exists() else {}
    pending = {}
    for (rel, info) in data['files'].items():
        baseline = (motion_LIBRARY / rel).read_bytes()
        file = out / rel
        if motion_hashlib.sha256(baseline).hexdigest() != info['sha256']:
            raise ValueError('Input map out of date: ' + rel)
        if not file.is_file() or motion_hashlib.sha256(file.read_bytes()).hexdigest() != state.get(rel, info['sha256']):
            raise ValueError('Preserve manual source edits; use a fresh export before applying configuration: ' + rel)
        patches = []
        for f in info['fields']:
            value = f['value']
            label = f['label'].split('.')[-1]
            if kit and rel.endswith('/Look.tsx') and (f['kind'] == 'color'):
                role = {'bg': 'background', 'light': 'surface', 'surface': 'surface', 'surface2': 'background', 'line': 'line', 'ink': 'ink', 'ink2': 'muted', 'ink3': 'muted', 'accent': 'accent', 'accent2': 'secondary', 'onAccent': 'surface', 'shadow': 'ink'}.get(label)
                if role:
                    value = kit['palette'][role]
            value = changes.get(f['id'], value)
            if value == f['value']:
                continue
            if f.get('rawColor'):
                if not isinstance(value, str) or not motion_re.fullmatch('#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})', value):
                    raise ValueError('Inline CSS color requires a hex color: ' + f['id'])
                replacement = value
            elif f['kind'] == 'number':
                if type(value) not in (int, float) or not motion_math.isfinite(value):
                    raise ValueError('Numeric input must be finite: ' + f['id'])
                replacement = str(value)
            else:
                if not isinstance(value, str):
                    raise ValueError('Text/color/asset input must be a string: ' + f['id'])
                literal = motion_json.dumps(value, ensure_ascii=False)
                replacement = '{' + literal + '}' if f['jsx'] or f.get('jsxAttribute') else literal
            patches.append((f['start'], f['end'], replacement.encode()))
        for (a, b, value) in sorted(patches, reverse=True):
            baseline = baseline[:a] + value + baseline[b:]
        pending[rel] = baseline
    for (rel, raw) in pending.items():
        (out / rel).write_bytes(raw)
    state_path.write_text(motion_json.dumps({p: motion_hashlib.sha256(v).hexdigest() for (p, v) in pending.items()}, indent=2) + '\n')
    effective = {**values, 'values': changes}
    (out / 'content-config.json').write_text(motion_json.dumps(effective, ensure_ascii=False, indent=2) + '\n')
    return {'out': str(out), 'configuredInputs': len(changes), 'artKit': values.get('artKit'), 'fontBindings': {k: v for (k, v) in changes.items() if k in font_ids}, 'note': 'Content configuration replaces previous content; explicit fonts are retained until explicitly replaced. Art kits map colors, not font resources. Manually edited sources are protected. Lay out actual text with measured bounds and implement adjoining scenes with shared object states and event times.'}


import re as caps_re
from functools import lru_cache as caps_lru_cache
caps_DEFINITIONS = [('action.stagger', 'action', '错峰与接力', '错峰|逐个|逐字|依次|接力|轮流|stagger|cascade'), ('action.contact', 'action', '接触与受力响应', '着地|落地|触地|碰撞|撞击|挤压|反弹|回弹|压合|按压|弹跳|bounce|impact|squash'), ('action.gather', 'action', '多物聚合', '汇聚|聚合|收束|收拢|汇流|汇总|汇入|gather|converge'), ('action.split', 'action', '拆分与分层', '拆分|拆解|分裂|分解|爆炸图|分层爆炸|分离|explode|disassemble'), ('action.morph', 'action', '连续形变', '形变|变形|变成|化为|变为|轮廓转换|morph'), ('action.fold', 'action', '折叠翻面', '折叠|翻折|翻面|翻页|折纸|折成|fold|flip'), ('action.orbit', 'action', '环绕交错', '环绕|绕行|绕字|交错|穿插|螺旋|orbit|helix'), ('action.path', 'action', '沿路径运动', '沿线|沿路径|路径跟随|沿轨|轨道|动线|motion path'), ('action.grow', 'action', '生长与描画', '生长|描画|描边|笔画|书写|签名|连笔|draw-on|growth'), ('action.constraint', 'action', '约束联动', '约束|齿轮|铰链|绳链|弹簧|杠杆|机械联动|joint|constraint'), ('action.flow', 'action', '流动与传播', '流动|绕流|流体|液态|流场|波浪|扩散|传播|flow|ripple'), ('action.identity', 'action', '身份保持与重排', '保持身份|身份不变|稳定索引|排序|重排|重新排列|同一对象|sort|reorder'), ('layout.hierarchy', 'layout', '层级展开与让位', '层级|逐层|展开|让位|收起|主次|hierarchy|expand'), ('layout.focus', 'layout', '注意力与焦点迁移', '焦点|聚焦|特写|局部放大|高亮|强调|focus|highlight'), ('layout.compare', 'layout', '对照与并行', '对照|对比|比较|双栏|分屏|并排|并行|split screen|comparison'), ('layout.density', 'layout', '密度与阵列', '密集|阵列|矩阵|网格|字墙|照片墙|密度|grid|wall|array'), ('layout.type', 'layout', '文字构图与字图关系', '排版|字图|字距|行距|基线|字形|文字空间|标题|字腔|typography|typesetting'), ('layout.container', 'layout', '容器与内容换位', '容器|卡片|窗口|框内|版心|面板|container|panel|card'), ('layout.network', 'layout', '节点与连接结构', '节点|连线|关系网络|架构|网络图|连接|node|network'), ('layout.data', 'layout', '数据编码与图表转换', '图表|柱状|条形|折线|饼图|径向|散点|数据可视化|数据故事|chart|scatter|bar chart'), ('camera.depth', 'camera', '纵深与视差', '纵深|视差|景深|前景|深度|透视|多平面|2.5d|parallax|depth'), ('camera.push', 'camera', '推拉与尺度揭示', '推近|推进|推镜|拉远|拉开|拉镜|穿入|放大镜|zoom|dolly'), ('camera.travel', 'camera', '穿梭与空间漫游', '穿梭|穿越|漫游|飞入|飞越|穿行|巡游|travel|flythrough'), ('camera.orbit', 'camera', '绕拍与视点切换', '绕拍|环拍|机位|视点|正反打|过肩|俯视|仰视|环绕镜头|camera orbit'), ('camera.track', 'camera', '跟随与构图保持', '跟随|跟踪|追踪|锁定|构图保持|tracking|follow'), ('camera.scale', 'camera', '跨尺度与整体细节', '尺度|微观|宏观|整体到局部|局部到整体|微距|宇宙|scale|macro'), ('transition.match', 'transition', '形状与动作匹配接镜', '匹配剪辑|匹配切|轮廓匹配|同形|共同轮廓|match cut'), ('transition.occlude', 'transition', '遮挡揭示与遮罩接镜', '遮挡|遮罩|掠过|擦除|揭示|幕布|mask|wipe|reveal'), ('transition.carry', 'transition', '对象与运动接管', '接管|承接|接力|连续转场|无缝转场|贯穿|交接|handoff'), ('transition.cut', 'transition', '对照硬切与节拍切', '硬切|快切|跳切|闪切|切片|跳帧|stutter|cut'), ('transition.portal', 'transition', '窗口与空间穿越', '传送|隧道|猫眼|进入画|门洞|窗口穿|portal|tunnel'), ('rhythm.beat', 'rhythm', '节拍与声画事件', '卡点|节拍|踩点|音乐同步|拍点|节奏切|beat|rhythm'), ('rhythm.accent', 'rhythm', '冲击与重音', '冲击|急停|顿挫|重音|爆发|甩动|弹性|punch|overshoot'), ('rhythm.hold', 'rhythm', '停顿蓄力与释放', '停顿|蓄力|释放|悬停|读态|留白|anticipation|hold'), ('rhythm.time', 'rhythm', '时间重组', '时间切片|时间反转|逆转|倒放|定格|延时|残影|时间偏移|time slice|reverse'), ('rhythm.loop', 'rhythm', '循环与回返', '循环|回环|回返|首尾|无缝|loop'), ('surface.glass', 'surface', '透明折射与玻璃层次', '玻璃|折射|磨砂|glass|refraction'), ('surface.print', 'surface', '纸张拼贴与印刷', '纸张|拼贴|剪纸|剪报|撕纸|印刷|报刊|网点|collage|paper|halftone'), ('surface.light', 'surface', '光影与反射', '反射|金属|铬|光照|光影|投影|反光|metal|reflection|lighting'), ('surface.distort', 'surface', '图像形变与置换', '置换|扭曲|网格形变|像素|反馈|色散|噪声|畸变|displacement|pixel|feedback'), ('surface.particle', 'surface', '粒子与点云', '粒子|点云|点阵|particle|point cloud'), ('surface.volume', 'surface', '厚度体积与空间材质', '三维|3d|体积|立体|厚度|曲面|雕塑|volume'), ('surface.ink', 'surface', '墨色渗化与色版叠合', '渗墨|渗化|湿边|水彩|水墨|叠印|套印|色版|分色|ink|watercolor|overprint'), ('surface.halftone', 'surface', '网点与排线成像', '网点|半调|排线|刻线|刀痕|铜版|木刻|halftone|hatching|engraving'), ('surface.stroke', 'surface', '笔触与线条构造', '笔触|笔尖|绘制|线稿|一笔|勾线|蜡笔|brush|stroke|drawing'), ('surface.cutout', 'surface', '剪影与分层纸面', '剪影|纸片|镂空|剪纸|皮影|薄片|cutout|silhouette'), ('surface.cel', 'surface', '色块与离散姿态', '赛璐璐|色块|关键姿态|姿态帧|逐格|定格动画|cel|pose|stop motion'), ('layout.annotation', 'layout', '标注与空间定位', '标注|尺寸线|注释|呼出线|定位框|坐标|annotation|callout'), ('layout.negative', 'layout', '图底反转与负空间', '负形|负空间|图底|字腔|镂空|negative space|figure ground'), ('surface.film', 'surface', '胶片与档案成像', '胶片|片门|放映|划痕|银盐|film grain|newsreel'), ('surface.grain', 'surface', '纸纤维与颗粒', '纸纹|纤维|颗粒|蜡笔|压痕|grain|fiber|crayon'), ('surface.wire', 'surface', '线框与工程线型', '线框|工程图|技术制图|尺寸线|wireframe|blueprint'), ('surface.character', 'surface', '字符与终端成像', '字符|终端|字元|ascii|crt|terminal'), ('surface.pixel', 'surface', '像素与离散网格', '像素|像元|精灵|点阵|pixel|sprite'), ('surface.scan', 'surface', '扫描与投影显露', '扫描|扫光|投影映射|扫描线|scan|projection mapping'), ('layout.geometry', 'layout', '几何构成与形状语法', '几何|圆形|三角|矩形|方形|图标|象形|geometry|pictogram'), ('camera.isometric', 'camera', '等距与平行投影', '等距|正交|平行投影|isometric|orthographic'), ('action.pose', 'action', '角色姿态与表演', '角色|表情|姿态|口型|关节|角色表演|character|pose|acting'), ('narrative.process', 'narrative', '状态演进与过程', '状态|步骤|过程|流程|输入|输出|执行|进度|process|state'), ('narrative.relation', 'narrative', '关系与组成变化', '关系|系统|组成|部分|整体|依赖|因果|relation|system'), ('narrative.reveal', 'narrative', '悬念与信息揭示', '悬念|揭晓|揭示|发现|线索|隐藏|reveal|discover'), ('narrative.metaphor', 'narrative', '视觉类比与身份转换', '隐喻|类比|比喻|语义|身份转换|具象|metaphor')]
caps_BY_ID = {row[0]: row for row in caps_DEFINITIONS}
caps_DIMENSIONS = list(dict.fromkeys((row[1] for row in caps_DEFINITIONS)))
caps_SUBJECTS = {'text': ('文字', '字母', '汉字', '字形', '字体', '字效', '歌词', '标题', '字幕', 'typography', 'letter', 'type'), 'image': ('图片', '照片', '相册', '图像', '插画', '拼贴', 'photo', 'image'), 'ui': ('界面', '按钮', '面板', '控件', '网页', '播放器', '软件', '交互', 'interface', 'dashboard'), 'data': ('数据', '图表', '数值', '统计', '排序', '柱状', '分布', 'chart', 'data'), 'objects': ('物体', '物品', '产品', '部件', '零件', '食材', '球体', '腕表', '胶囊', 'object', 'product'), 'space': ('空间', '建筑', '场景', '地形', '房间', '城市', '星球', '地球', 'space', 'terrain'), 'character': ('人物', '角色', '姿势', '表情', '手掌', '双手', '人偶', 'character'), 'logo': ('logo', '标识', '字标', '商标', '品牌标志', 'emblem')}

def caps_norm(s):
    return caps_re.sub('[^a-z0-9\\u3400-\\u9fff]+', '', s.lower()).replace('的', '')

def caps_contains(text, signal):
    if caps_re.fullmatch('[a-z0-9 .-]+', signal):
        return bool(caps_re.search('(?<![a-z])' + caps_re.escape(signal) + '(?![a-z])', text.lower()))
    return signal in text

@caps_lru_cache(maxsize=8192)
def caps_detect(text):
    return {key: [s for s in signals.split('|') if caps_contains(text, s)] for (key, dim, label, signals) in caps_DEFINITIONS if any((caps_contains(text, s) for s in signals.split('|')))}

def caps_subjects(text):
    return [k for (k, signals) in caps_SUBJECTS.items() if any((caps_contains(text, s) for s in signals))]

def caps_profile(t):
    fields = {k: str(t.get(k, '')) for k in ('name', 'description', 'method')}
    evidence = {}
    for (field, value) in fields.items():
        for (key, signals) in caps_detect(value).items():
            evidence.setdefault(key, []).append({'field': field, 'signals': signals})
    for facet in ('mechanism', 'style'):
        value = ' '.join(('/'.join(p) for p in t.get('paths', {}).get(facet, [])))
        for (key, signals) in caps_detect(value).items():
            evidence.setdefault(key, []).append({'field': 'paths.' + facet, 'signals': signals})
    return {'basis': 'catalogue text and taxonomy; not visually verified', 'abilities': [{'id': k, 'dimension': caps_BY_ID[k][1], 'label': caps_BY_ID[k][2], 'evidence': v} for (k, v) in evidence.items()], 'sourceSubjects': caps_subjects(' '.join(fields.values())), 'inputHints': t.get('inputs', {}), 'sourceProperties': {'kind': t.get('kind'), 'layout': t.get('layout'), 'sourceDuration': t.get('sourceDuration')}, 'verification': 'Read manifest slots/defaults/limits; implement actual content.'}

def caps_query_features(query, requested=(), subject=None):
    invalid = set(requested) - caps_BY_ID.keys()
    if invalid:
        raise ValueError('Unknown capability: ' + ', '.join(sorted(invalid)))
    negative = caps_re.findall('(?:不要|不用|避免|禁用|不使用)([^，。；;\\n]+)', query)
    positive = query
    for n in negative:
        positive = positive.replace(n, '')
    hard = set()
    unresolved = []
    avoid_signals = {}
    for clause in negative:
        exact = {k for (k, _, _, signals) in caps_DEFINITIONS if any((caps_norm(clause) == caps_norm(s) for s in signals.split('|')))}
        hard.update(exact)
        for key in exact:
            avoid_signals.setdefault(key, []).append(clause)
        if not exact:
            unresolved.append(clause)
    return {'abilities': sorted(set(caps_detect(positive)) | set(requested)), 'subjects': [subject] if subject else caps_subjects(positive), 'avoid': sorted(hard), 'avoidSignals': avoid_signals, 'negativeClues': sorted(caps_detect(' '.join(negative))), 'unresolvedNegations': unresolved, 'positive': positive}

def caps_negative_conflicts(features, projection):
    signals = features.get('avoidSignals')
    if signals is None:
        return sorted(set(features['avoid']) & {a['id'] for a in projection['abilities']})
    return sorted((a['id'] for a in projection['abilities'] if any((caps_norm(s) == caps_norm(term) for e in a['evidence'] for s in e['signals'] for term in signals.get(a['id'], [])))))

def caps_rank(t, query, requested=(), subject=None, projection=None, features=None):
    p = projection or caps_profile(t)
    features = features or caps_query_features(query, requested, subject)
    cap = {x['id']: x for x in p['abilities']}
    q = caps_norm(features['positive'])
    name = caps_norm(t['name'])
    tid = t['id'].lower()
    exact = bool(q and (q == name or query.lower().strip() == tid))
    chunks = [x for x in caps_re.split('[\\s,，、;；。！？!?:：/]+', features['positive'].lower()) if x]
    strong = [x for x in chunks if len(caps_norm(x)) >= 3 and caps_norm(x) in name]
    source = ' '.join((str(t.get(k, '')) for k in ('name', 'description', 'method'))).lower()
    bigrams = {x[i:i + 2] for x in chunks for i in range(len(x) - 1) if caps_re.fullmatch('[\\u3400-\\u9fff]{2}', x[i:i + 2])}
    hits = sorted((x for x in bigrams if x in source))
    english = [x for x in caps_re.findall('[a-z0-9_-]{2,}', features['positive'].lower()) if caps_contains(source, x)]
    lexical = (140 if exact else 0) + (40 if q and len(q) >= 3 and (q in name) else 0) + min(22, 8 * len(strong)) + min(14, 2 * len(hits)) + min(12, 4 * len(english))
    matched = sorted(set(features['abilities']) & cap.keys())
    capability = sum((12 if any((e['field'] in ('name', 'method', 'description') for e in cap[k]['evidence'])) else 3 for k in matched))
    coverage = len(matched) / max(1, len(features['abilities']))
    affinity = bool(set(features['subjects']) & set(p['sourceSubjects']))
    avoided = caps_negative_conflicts(features, p)
    score = lexical + min(60, capability) + 12 * coverage + (12 if affinity else 0) - 18 * len(avoided)
    return {'score': round(score, 3), 'exact': exact, 'lexicalTerms': sorted(set(strong + hits + english)), 'capabilities': matched, 'capabilityCoverage': round(coverage, 3), 'subjectAffinity': affinity, 'avoidConflicts': avoided, 'features': features, 'profile': p, 'supported': bool(exact or matched or strong or english or (len(hits) >= 3))}

def caps_catalogue():
    return [{'id': k, 'dimension': d, 'label': label} for (k, d, label, _) in caps_DEFINITIONS]
import hashlib as styles_hashlib
import json as styles_json
from pathlib import Path as styles_Path
import re as styles_re
styles_SOURCE = 'references/视觉设计与风格.md'

def styles_catalogue_counts(styles):
    presentations = sum((s['kind'] == 'presentation' for s in styles))
    return {'plans': len(styles), 'styles': len(styles) - presentations, 'presentations': presentations}

def styles_read_methods(root, method_id=None, *, include_content=True):
    """Resolve the maintained method section, including merged chapter anchors."""
    root = styles_Path(root).resolve()
    metadata = load_json(root / 'assets/templates/style-features.json')
    result = []
    for key, method in metadata.get('methods', {}).items():
        if method_id is not None and key != method_id:
            continue
        if set(method['relatedStyles']) - metadata['styles'].keys():
            raise ValueError('Unknown related style: ' + key)
        row = {'id':key, **method}
        if include_content:
            row['content'] = read_reference(method['reference'], base=root)['content']
        result.append(row)
    return result

def styles_search_methods(methods, query):
    name_matches = tasks_name_matches
    positive_query = tasks_positive_query
    q = positive_query(query)
    if not q:
        return []
    named = {m['row']['id']: m for m in name_matches(query, methods)}
    result = []
    for method in methods:
        names = [method['id'], method['name'], *method.get('aliases', [])]
        match = named.get(method['id'])
        exact = bool(match and match['exact'])
        if match or any((q in name.casefold() for name in names)) or q in method['use'].casefold():
            result.append({k: v for (k, v) in method.items() if k != 'content'} | {'exact': exact, 'matchedTerms': match['matchedTerms'] if match else [q]})
    return sorted(result, key=lambda m: (not m['exact'], m['id']))

def styles_read_styles(root, style_id=None):
    root = styles_Path(root).resolve()
    index = root / styles_SOURCE
    metadata = load_json(styles_Path(root) / 'assets/templates/style-features.json')
    if metadata.get('schema') != 'code-video-style-features/1':
        raise ValueError('Unsupported style feature schema')
    selected_id = style_id
    by_heading = {}
    if selected_id is not None and selected_id not in metadata['styles']:
        return []
    for (style_id, hints) in metadata['styles'].items():
        heading = hints['heading']
        if heading in by_heading:
            raise ValueError('Duplicate style heading: ' + heading)
        if selected_id is None or style_id == selected_id:
            by_heading[heading] = style_id
    direct = metadata['styles'].get(selected_id, {}).get('source')
    if direct:
        target = (root / direct).resolve()
        if not target.is_relative_to(index.parent.resolve()) or not target.is_file():
            raise ValueError('Invalid style source: ' + direct)
        files = [target]
    else:
        text = load_text(index)
        files = [index]
        for link in styles_re.findall('\\]\\(([^)]+\\.md)(?:#[^)]*)?\\)', text):
            target = (index.parent / link).resolve()
            if index.parent.resolve() not in target.parents or target.parent == index.parent:
                continue
            if target not in files and target.is_file():
                files.append(target)
    result = []
    for file in files:
        text = load_text(file)
        if selected_id is not None and not any(('## ' + heading) in text for heading in by_heading):
            continue
        source = file.relative_to(root).as_posix()
        document = reference_document(source, base=root)
        anchors_by_title = {h['title']:h['id'] for h in document['headings']}
        text = styles_re.sub(r'^<a id="[^"]+"></a>\s*\n', '', text, flags=styles_re.M)
        text = styles_re.sub(r'^<!-- studio:(?:chapter [^\n]+|endchapter|source [^\n]+|endsource) -->\n?', '', text, flags=styles_re.M)
        matches = [m for m in styles_re.finditer('^#{2,3} ([^\\n]+)', text, styles_re.M) if m[1] in by_heading]
        for (i, match) in enumerate(matches):
            style_name = match[1]
            style_id = by_heading[style_name]
            fragment = anchors_by_title[style_name]
            level = len(match[0].split(' ', 1)[0])
            boundary = styles_re.search('^#{1,' + str(level) + '} ', text[match.end():], styles_re.M)
            end = match.end() + boundary.start() if boundary else len(text)
            body = text[match.end():end]
            sections = dict(styles_re.findall('\\*\\*([^*]+)。\\*\\*\\s*(.*?)(?=\\n\\*\\*|\\n#{1,6} |\\Z)', body, styles_re.S))
            digest = styles_hashlib.sha256(body.encode()).hexdigest()
            hints = metadata['styles'].get(style_id, {})
            if set(hints.get('signature', [])) - caps_BY_ID.keys():
                raise ValueError('Unknown style signature capability: ' + style_id)
            fresh = hints.get('sourceDigest') == digest
            context = hints.get('signature', []) if fresh else []
            strategies = []
            for line in sections.get('策略分支', '').splitlines():
                if not line.startswith('|'):
                    continue
                cells = [c.strip() for c in styles_re.split('(?<!\\\\)\\|', line)[1:-1]]
                if len(cells) != 3 or cells[0] == '策略' or styles_re.fullmatch('[-: ]+', cells[0]):
                    continue
                (name, when, how) = cells
                strategies.append({'id': style_id + '/' + styles_hashlib.sha256(name.encode()).hexdigest()[:10], 'name': name, 'when': when, 'how': how, 'abilities': sorted(caps_detect(name + ' ' + how)), 'styleId': style_id, 'styleName': style_name, 'contextAbilities': context, 'reference': source + '#' + fragment})
            if not strategies:
                raise ValueError('Plan has no strategy rows: ' + style_id)
            result.append({'id': style_id, 'name': style_name, 'reference': source + '#' + fragment, 'kind': hints.get('kind', 'visual-style'), 'aliases': hints.get('aliases', []), 'searchTerms': hints.get('searchTerms', []), 'sourceDigest': digest, 'signature': context, 'signatureStatus': 'reviewed' if fresh else 'needs-review; strategy text remains searchable', 'use': sections.get('适用与取舍', '').strip(), 'construction': sections.get('构造', '').strip(), 'cameraAndType': sections.get('镜头与文字', '').strip(), 'development': sections.get('段落组织', '').strip(), 'adoption': body.split('### 采用条件与制作步骤', 1)[1].strip() if '### 采用条件与制作步骤' in body else '', 'strategies': strategies})
    ids = [s['id'] for s in result]
    if len(set(ids)) != len(ids) or set(ids) != ({selected_id} if selected_id is not None else set(metadata['styles'])):
        raise ValueError('Missing or duplicate style headings')
    return result

def styles_select(styles, ids):
    by_id = {s['id']: s for s in styles}
    unknown = set(ids) - by_id.keys()
    if unknown:
        raise ValueError('Unknown style plan: ' + ', '.join(sorted(unknown)) + '; shared methods use studio.py method ID, not --style-plan')
    return [by_id[key] for key in dict.fromkeys(ids)]

def styles_search(styles, query='', style_id=None, limit=6, offset=0, methods=()):
    if style_id:
        method = next((m for m in methods if m['id'] == style_id), None)
        if method:
            return {'source': styles_SOURCE, 'method': method, 'meaning': 'Shared method or variant; choose a compatible visual plan separately.'}
        return {'source': styles_SOURCE, 'style': styles_select(styles, [style_id])[0], 'meaning': 'Creative strategy, not a runnable template or a fixed effect package.'}
    features = set(caps_query_features(query)['abilities'])
    rows = []
    for style in styles:
        for branch in style['strategies']:
            text = branch['name'] + ' ' + branch['when'] + ' ' + branch['how']
            abilities = sorted(features & set(branch['abilities']))
            names = [style['id'], style['name'], *style.get('aliases', [])]
            exact = bool(query and any((caps_norm(query) in caps_norm(name) for name in names)))
            words = [w for w in styles_re.split('[\\s，。；、]+', query) if len(w) >= 2]
            hits = [w for w in words if w.lower() in text.lower()]
            if query and (not (exact or abilities or hits)):
                continue
            rows.append({'style': style['id'], 'styleName': style['name'], 'kind': style['kind'], **branch, 'score': 100 * exact + 10 * len(abilities) + 4 * len(hits), 'matchedAbilities': abilities})
    rows.sort(key=lambda x: (-x['score'], x['style'], x['id']))
    counts = styles_catalogue_counts(styles)
    return {'source': styles_SOURCE, 'styleCount': counts['styles'], 'planCount': counts['plans'], 'presentationCount': counts['presentations'], 'methods': styles_search_methods(methods, query), 'strategyCount': sum((len(s['strategies']) for s in styles)), 'matches': len(rows), 'results': rows[offset:offset + limit], 'nextOffset': offset + limit if offset + limit < len(rows) else None, 'meaning': 'Read the linked full strategy before choosing. No template is bound to a style.'}
import re as tasks_re
MOTION_SELECTION_GUIDANCE = '默认由模型从本片只读一次的 motion list --overview 完整概览选择单项或组合；上下文已有概览时直接复用，新增镜头和返工不重新加载全库。将采用 ID、用途与改造点留在原分镜或工程记录，已知适配项直接沿用。find/choose 的规则候选仅作可选查找辅助，前三项不限制选择范围；已读概览时 find 加 --overview-read，避免兜底重复附全表。只对拟用项或关键疑点读说明、接口与必要源码，满足主体表达、素材、布局、阶段及时长条件即停止。直接复用 → 基于源码改造或组合 → 最后原创；同片及单镜可多选，按对象和阶段组合，不强凑数量。改造只作用于本片工程副本，保留原动效源码、资源和默认效果。'
tasks_ROUTES = [dict(id='regional-attention-handoff', name='分区接续与关注权交接', kind='local-strategy', groups=[['局部遮挡', '分区接续', '关注权交接', 'regional occlusion', 'attention handoff']], reference='references/材料与参考.md#构造一改变尺度保留同一内容', styles=[], methods=[], use='同一内容保留身份；分区定义旧景、新景和遮挡归属，读完背景信息再转移焦点。'), dict(id='semantic-unfold', name='语义锚点与分阶段展开', kind='local-strategy', groups=[['外形展开', '伞中城市', '语义锚点', 'semantic unfold']], reference='references/材料与参考.md#构造二外形与内部世界共用语义部件分阶段响应', styles=[], methods=[], use='旋转、轮廓与内部显露各有阶段；共享语义轴，不把整张图同速拉伸。'), dict(id='repeat-result-release', name='重复、聚合与结果窗口', kind='local-strategy', groups=[['清楚结果', '聚合', 'result hold', 'gather result']], reference='references/材料与参考.md#构造三重复有保持量变化量和清楚结果', styles=[], methods=[], use='稳定副本身份，区分运输、清楚结果与释放；知识段每轮需有新的条件或推导。'), dict(id='condition-driven-action', name='条件改变行动', kind='local-strategy', groups=[['障碍', '支撑消失', '环境改变', 'broken support'], ['行动', '应对', '角色', 'action']], reference='references/材料与参考.md#构造四环境改变行动不只改变壁纸', styles=[], methods=[], use='障碍或道具状态触发姿态和接触改变；遮挡、支撑与道具接续读同一事件。'), dict(id='prop-perspective-reprise', name='道具后果与视角复现', kind='local-strategy', groups=[['同景复现', '换视角', '道具交接', 'perspective reprise']], reference='references/材料与参考.md#构造五用同一种物件规则组织剧情与视角', styles=[], methods=[], use='道具唯一所有权、同一空位与落点；复现补准备或动机，不能只换背景。'), dict(id='registered-world-mask', name='配准图底与共享遮罩', kind='local-strategy', groups=[['共享斜带', '图底反转', '配准遮罩', 'shared mask']], reference='references/材料与参考.md#构造六稳定主体与移动图底共同承担动态', styles=[], methods=[], use='正常与替代版本共用相机、裁切和主体位置，用同一世界遮罩切换，先确保母版造型成立。'), dict(id='product-relay', name='多工具产品接力', groups=[['多工具', '工具接力', '跨站', '工作流', 'multi-tool', 'tool relay'], ['产品', '发布', '宣传', '软件', 'product', 'launch']], reference='references/场景-创意短片.md#桌面穿梭', styles=['paper-popup'], methods=['desktop-flythrough'], use='先确认前一步的输出是否真被后一步使用，再安排成果移动和镜头位置；独立功能分别展示。'), dict(id='product-launch', name='产品发布与宣传', groups=[['产品', '发布片', '宣传片', '广告', 'product', 'launch']], reference='references/场景-创意短片.md#多功能产品片的强弱编排', styles=[], methods=[], use='确定要展示哪项产品能力，用对应操作和结果说明；再选择纸片、三维或其他画法。'), dict(id='music-visual', name='音乐可视化与抽象音乐影像', groups=[['音乐', '音频响应', '声驱', 'music', 'audio reactive']], reference='references/场景-艺术影像.md#视觉路线', styles=[], methods=[], use='先选音乐中的节奏、旋律或音色，以及反复出现的物体或形状；写出动作后再查组件。'), dict(id='music-material', name='声音驱动材料', kind='local-strategy', groups=[['音乐', '音频', '声音', '声驱', 'audio', 'music'], ['抽象', '材料', '液态', '流体', '渐变', '包络', 'abstract', 'material', 'liquid']], reference='references/声音设计与制作.md#连续包络到局部参数', styles=['aurora-glass'], methods=['liquid-motion'], use='选适合本片的材料，用实际音轨控制一个可见参数，例如液体伸展量；检查声音变强、变弱时形状是否正常。'), dict(id='lyric-mv', name='歌词与叙事 MV', groups=[['mv', '歌词', '文字pv', '音乐短片', 'lyric', 'music video']], reference='references/场景-音乐MV.md#歌词节律和动作分职责', styles=[], methods=[], use='安排每句歌词对应的文字或行动，并让前后段发生变化；没有歌词时也可选音乐可视化。'), dict(id='knowledge-process', name='机制、推导与知识讲解', groups=[['机制', '原理', '推导', '讲解', '知识', '缓存', '算法', '排队', 'explain', 'mechanism', 'cache']], reference='references/场景-知识讲解.md#按表现方式编排过程', styles=[], methods=[], use='先写清规则、初始条件和运行结果，再决定怎样画；位置、数字和提示读取同一份事件记录。'), dict(id='same-world-comparison', name='同场规则比较', kind='local-strategy', groups=[['同场', '排队', '行走', '资源分配', 'queue'], ['比较', '对比', '规则', 'compare', 'comparison']], reference='references/视觉设计与风格.md#等距绘本与行动规则', styles=['iso-infographic'], methods=['isometric-picture-book'], use='两组使用相同初始条件和到达顺序，只改要比较的规则；从运行记录计算结果，等距画法按需选择。'), dict(id='art-journey', name='艺术演绎与连续游观', groups=[['艺术', '视觉诗', '绘画', '画作', '跨画风', 'art', 'painting']], reference='references/场景-艺术影像.md#局部唤醒与层次游观', styles=[], methods=[], use='从画中物体可以做什么、前后形象怎样关联出发，设计动作、空间和材料；再选合适画风。'), dict(id='stage-vj', name='舞台与 VJ 视觉', groups=[['舞台', 'vj', '现场音乐', '演出', 'stage', 'live visual']], reference='references/场景-现场与空间.md#建立可组合的视觉家族', styles=[], methods=[], use='设计一组相关画面，说明怎样叠加、从哪里重新进入、怎样循环；需要现场音频输入时另接实际系统。')]

def tasks_positive_query(query):
    return tasks_re.sub(r'(?:(?:不要|不用|避免|禁用|不使用|禁止|不允许)(?!忘|漏)|(?:^|(?<=[，。；,;\s]))(?:请|千万|一定)?别(?!忘|漏))\s*[^，。；,;\n]+', '', query.casefold()).strip()

def tasks_signal_hits(query, signals):
    return [s for s in signals if caps_contains(query, s.casefold())]

def tasks_task_routes(query):
    q = tasks_positive_query(query)
    rows = []
    for route in tasks_ROUTES:
        groups = [tasks_signal_hits(q, group) for group in route['groups']]
        if all(groups):
            hits = list(dict.fromkeys((h for group in groups for h in group)))
            rows.append({k: v for (k, v) in route.items() if k != 'groups'} | {'kind': route.get('kind', 'scene'), 'matchedTerms': hits, 'score': 100 * len(groups) + sum((len(h) for h in hits))})
    return sorted(rows, key=lambda r: (-r['score'], r['id']))

def tasks_name_matches(query, rows):
    """Match maintained IDs, aliases and search terms inside a longer brief."""
    q = tasks_positive_query(query)
    result = []
    if not q:
        return result
    for row in rows:
        names = [row['id'], row['name'], *row.get('aliases', [])]
        exact = q in [s.casefold() for s in names]
        terms = [*names, *row.get('searchTerms', [])]
        hits = tasks_signal_hits(q, terms)
        if hits:
            result.append({'row': row, 'exact': exact, 'matchedTerms': hits, 'score': (10000 if exact else 1000) + max(map(len, hits))})
    return sorted(result, key=lambda r: (-r['score'], r['row']['id']))

def tasks_motion_query(query):
    """Interpret maintained expression purposes, independently of template IDs.

    Local rules provide recall and inspectable evidence, not semantic certainty.
    The authoring model still checks actual content and source conditions.
    """
    q = tasks_positive_query(query)
    config = motion_load_catalog().get('retrieval', {})
    purposes = []
    for definition in config.get('purposeDefinitions', []):
        evidence = []
        for rule in definition['rules']:
            groups = [tasks_signal_hits(q, alternatives) for alternatives in rule]
            if groups and all(groups):
                evidence.extend(max(group, key=len) for group in groups)
        if evidence:
            purposes.append({k: definition[k] for k in ('id', 'label', 'role')} |
                            {'evidence': list(dict.fromkeys(evidence))})
    materials = {key: hits for key, signals in config.get('materialSignals', {}).items()
                 if (hits := tasks_signal_hits(q, signals))}
    unavailable = []
    if tasks_re.search(r'(?:只有|仅有|仅提供).{0,10}(?:整机|外观)(?:照片|图片|图)|(?:没有|缺少|未提供).{0,10}(?:独立部件|零件图|部件图|拆开的素材|分层素材)', query):
        unavailable.append('independent-parts')
    return {'positiveQuery': q, 'disabled': bool(query.strip()) and not q,
            'purposes': purposes, 'materials': materials, 'unavailableMaterials': unavailable}

def tasks_motion_fallback(query, motions, candidates):
    context = tasks_motion_query(query)
    primary = {p['id'] for p in context['purposes'] if p['role'] == 'primary'}
    reliable = [row for row in candidates if not row.get('constraintConflicts')]
    covered = {p for row in reliable for p in row.get('matchedPurposes', [])}
    if context['disabled']:
        return context, None
    missing = sorted(primary - covered)
    direct = any(row.get('matchBasis') in ('named', 'mechanism') for row in reliable)
    # Unknown main tasks must not be considered solved by support purposes or
    # shared capability labels. Coverage is rule evidence, never semantic proof.
    if reliable and ((primary and not missing) or (not primary and direct)):
        return context, None
    # Supply the actual small catalogue in this response, avoiding another CLI
    # round trip or random low-relevance padding to make the list nonempty.
    return context, {'command': 'python3 scripts/studio.py motion list --overview',
                     'action': 'model-select-from-overview', 'providedInline': True,
                     'needsPrimaryMechanism': True,
                     'reason': ('uncovered-primary-purposes' if missing else
                                'unconfirmed-main-task' if reliable else 'no-reliable-candidates'),
                     'uncoveredPurposes': missing,
                     'overview': [{'id': row['id'], 'task': row['task'],
                                   'seconds': round(row['sourceDurationSeconds'], 2)}
                                  for row in motions]}

def tasks_rank_motions(query, motions):
    """Rank direct mechanisms and transferable purposes before broad labels."""
    context = tasks_motion_query(query)
    q = tasks_positive_query(query)
    if context['disabled']:
        return []
    features = set(caps_query_features(q)['abilities'])
    flow_signals = caps_detect(q).get('action.flow', [])
    if flow_signals and set(flow_signals) <= {'液态', '流体'}:
        features.discard('action.flow')
    comparison_signals = caps_detect(q).get('layout.compare', [])
    if comparison_signals and set(comparison_signals) <= {'比较', '对比', 'comparison'}:
        features.discard('layout.compare')
    generic = {'narrative.relation', 'narrative.process', 'action.stagger', 'layout.focus'}
    specific_features = features - generic
    generic_words = {'关系', '过程', '依次', '整体', '展示', '变化', '内容', '效果', '进度', '重点'}
    words = [w for w in tasks_re.split(r'[\s，。；,;、]+', q)
             if len(w) >= 2 and w not in generic_words]
    result = []
    for motion in motions:
        names = [motion['id'], motion['name'], motion.get('group', '')]
        exact = bool(q) and q in [name.casefold() for name in names]
        named = tasks_signal_hits(q, names[:2])
        action_terms = tasks_signal_hits(q, motion.get('searchTerms', []))
        relation_hits=[]
        for rule in motion.get('searchRules', []):
            groups=[tasks_signal_hits(q, alternatives) for alternatives in rule]
            if groups and all(groups):
                relation_hits.extend(max(group,key=len) for group in groups)
        term_specificity = max(max((min(10,len(term.replace(' ',''))) for term in action_terms), default=0), min(10,sum(map(len,relation_hits))))
        action_terms=list(dict.fromkeys(action_terms+relation_hits))
        profile = motion.get('retrieval', {})
        conflicts = sorted(set(profile.get('requires', [])) & set(context['unavailableMaterials']))
        if conflicts and not (exact or named):
            continue
        purpose_matches = [p for p in context['purposes']
                           if p['id'] in profile.get('purposes', [])]
        material_matches = sorted(set(context['materials']) & set(profile.get('materials', [])))
        purpose_score = sum(70 if p['role'] == 'primary' else 22 for p in purpose_matches)
        text = ' '.join((str(motion.get(k, '')) for k in ('id', 'name', 'task', 'summary')))
        matched = sorted(features & set(caps_detect(text)))
        specific_matched = specific_features & set(matched)
        hits = [word for word in words if caps_contains(text.casefold(), word)]
        enough = len(specific_matched) >= min(2, len(specific_features)) if specific_features else False
        if not q or exact or named or action_terms or purpose_matches or enough or hits:
            result.append({k: motion[k] for k in ('id', 'name', 'task', 'library', 'preferred')} |
                          {'matchedAbilities': matched,
                           'matchedTerms': list(dict.fromkeys(named + action_terms + hits)),
                           'matchedPurposes': [p['id'] for p in purpose_matches],
                           'purposeEvidence': purpose_matches, 'materialAffinity': material_matches,
                           'matchBasis': 'named' if exact or named else 'mechanism' if action_terms else 'purpose' if purpose_matches else 'specific-capability' if enough else 'lexical' if hits else 'catalogue',
                           'sourceConditions': profile.get('sourceConditions', []),
                           'constraintConflicts': conflicts,
                           'selection': motion.get('selection', {}),
                           'score': (10000 if exact else 9000 if named else 0) +
                                    (300 + 10 * term_specificity if action_terms else 0) +
                                    purpose_score + 6 * len(material_matches) +
                                    10 * len(specific_matched) + 4 * len(hits)})
    primary = {p['id'] for p in context['purposes'] if p['role'] == 'primary'}
    if primary and any(primary & set(row['matchedPurposes']) for row in result):
        # Do not fill a short list with unrelated capability-only candidates
        # once a concrete expression purpose has been matched.
        result = [row for row in result if row['matchBasis'] in ('named', 'mechanism', 'purpose')]
    # Relevance first. Within one score tier, surface different mechanisms
    # and source looks before duplicates; preferred is only a tie-breaker.
    pending=sorted(result,key=lambda r:(-r['score'],not r.get('preferred',False),r['id']))
    ranked=[];families={};looks={}
    while pending:
        score=pending[0]['score']
        tier=[r for r in pending if r['score']==score]
        def repetition(row):
            note=row.get('selection',{})
            family=note.get('mechanismFamily',row['id'])
            look=tuple(note.get('sourceLooks',[]))
            return (families.get(family,0),looks.get(look,0) if look else 0,not row.get('preferred',False),row['id'])
        chosen=min(tier,key=repetition)
        pending.remove(chosen);ranked.append(chosen)
        note=chosen.get('selection',{});family=note.get('mechanismFamily',chosen['id']);look=tuple(note.get('sourceLooks',[]))
        families[family]=families.get(family,0)+1
        if look:looks[look]=looks.get(look,0)+1
    return ranked

def tasks_find_candidates(styles, methods, motions, query, limit, style_impl, *, overview_read=False):
    search = styles_search
    q = tasks_positive_query(query)
    routes = tasks_task_routes(query)
    (named_styles, named_methods) = (tasks_name_matches(query, styles), tasks_name_matches(query, methods))
    style_by_id = {s['id']: s for s in styles}
    method_by_id = {m['id']: m for m in methods}
    (ranked_styles, ranked_methods) = ({}, {})

    def add_style(sid, score, terms, reason):
        row = style_by_id[sid]
        if sid not in ranked_styles or score > ranked_styles[sid]['score']:
            ranked_styles[sid] = {k: row[k] for k in ('id', 'name', 'kind', 'reference')} | {'use': row['use'], 'implementation': style_impl(sid), 'score': score, 'matchedTerms': terms, 'reason': reason}

    def add_method(mid, score, terms, exact=False):
        row = method_by_id[mid]
        if mid not in ranked_methods or score > ranked_methods[mid]['score']:
            ranked_methods[mid] = {k: v for (k, v) in row.items() if k != 'content'} | {'score': score, 'matchedTerms': terms, 'exact': exact}
    for match in named_styles:
        add_style(match['row']['id'], match['score'], match['matchedTerms'], '名称或别名命中')
    for match in named_methods:
        add_method(match['row']['id'], match['score'], match['matchedTerms'], match['exact'])
        for (index, sid) in enumerate(match['row']['relatedStyles']):
            add_style(sid, match['score'] - 1 - index / 100, match['matchedTerms'], '与所选方法兼容；仍需按本片选择')
    exact_method = any((match['exact'] for match in named_methods))
    if not exact_method:
        if not query.strip():
            for style in styles:
                add_style(style['id'], 0, [], '目录浏览；按本片任务另筛候选')
        for route in routes:
            for sid in route['styles']:
                add_style(sid, route['score'], route['matchedTerms'], route['use'])
            for mid in route['methods']:
                add_method(mid, route['score'], route['matchedTerms'])
        if not routes and (not named_styles) and (not named_methods):
            for row in search(styles, q, limit=100)['results']:
                if len(row['matchedAbilities']) >= 2:
                    add_style(row['style'], min(row['score'], 99), row['matchedAbilities'], '策略中命中多个动作/构造；需读正文核适配')
    selected = sorted(ranked_styles.values(), key=lambda r: (-r['score'], r['id']))
    found_motions = tasks_rank_motions(query, motions)
    motion_query, motion_fallback = tasks_motion_fallback(query, motions, found_motions[:limit])
    if overview_read and motion_fallback is not None:
        motion_fallback = {key: value for key, value in motion_fallback.items()
                           if key not in ('overview', 'command')}
        motion_fallback.update(action='reuse-video-overview', providedInline=False,
                               overviewAlreadyRead=True)
    return {'scenes': [r for r in routes if r['kind'] == 'scene'][:limit], 'localStrategies': [r for r in routes if r['kind'] == 'local-strategy'][:limit], 'styles': [s for s in selected if s['kind'] != 'presentation'][:limit], 'presentations': [s for s in selected if s['kind'] == 'presentation'][:limit], 'methods': sorted(ranked_methods.values(), key=lambda r: (-r['score'], r['id']))[:limit], 'motions': found_motions[:limit], 'motionGuidance': MOTION_SELECTION_GUIDANCE, 'motionQuery': motion_query, 'motionFallback': motion_fallback, 'basis': '结合表达目的、动作机制、材料类型与具体能力匹配；仅过程/关系等宽泛标签不构成入选依据。目的识别为本地规则而非完整语义理解。候选附匹配依据和已登记的源码条件；无可靠主体候选时同次返回简短概览，交由模型结合真实内容选型。'}
import argparse as art_argparse, json as art_json
from pathlib import Path as art_Path
from project import assets_copy_runtime_assets as art_copy_runtime_assets
art_ROOT = art_Path(__file__).resolve().parents[1]

def art_apply(style, project):
    project = art_Path(project)
    kits = load_json(art_ROOT / 'assets/shared/style/art-kits.json')
    if style not in kits:
        styles=styles_read_styles(art_ROOT,style)
        if not styles and style!='custom':raise ValueError('Unknown visual style: '+style)
        cfg=load_json(project/'video.json');cfg['stylePlan']=style
        (project/'video.json').write_text(art_json.dumps(cfg,ensure_ascii=False,indent=2)+'\n')
        kit={'id':style,'requiresCustomImplementation':True,'reference':styles[0]['reference'] if styles else None,'palette':{}}
        (project/'public').mkdir(parents=True,exist_ok=True)
        (project/'public/art-direction.json').write_text(art_json.dumps(kit,ensure_ascii=False,indent=2)+'\n')
        art_copy_runtime_assets(art_ROOT,project,['shared/style/art-direction.js'])
        return kit
    kit = kits[style]
    file = project / 'video.json'
    cfg = art_json.loads(file.read_text())
    cfg['stylePlan'] = style
    colors = kit['palette']
    cfg['theme'] = {**cfg.get('theme', {}), 'bg': colors['background'], 'ink': colors['ink'], 'accent': colors['accent'], 'muted': colors['muted'], 'line': colors['line'], 'panel': colors['surface'], 'captionBg': colors['surface']}
    (project / 'public').mkdir(parents=True, exist_ok=True)
    (project / 'public/art-direction.json').write_text(art_json.dumps(kit, ensure_ascii=False, indent=2) + '\n')
    art_copy_runtime_assets(art_ROOT, project, ['shared/style/art-direction.js'])
    file.write_text(art_json.dumps(cfg, ensure_ascii=False, indent=2) + '\n')
    return kit

def art_main():
    p = art_argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=['list', 'show', 'apply'])
    p.add_argument('style', nargs='?')
    p.add_argument('--project', type=art_Path)
    a = p.parse_args()
    kits = load_json(art_ROOT / 'assets/shared/style/art-kits.json')
    if a.command == 'list':
        print(art_json.dumps([{'id': k, 'name': v['name']} for (k, v) in kits.items()], ensure_ascii=False, indent=2))
        return
    if a.style not in kits:
        p.error('Select an executable kit from list; other styles still use their source guidance')
    kit = kits[a.style]
    if a.command == 'apply':
        if not a.project:
            p.error('apply requires --project')
        art_apply(a.style, a.project)
    print(art_json.dumps(kit, ensure_ascii=False, indent=2))

import argparse as argparse, json as json
from pathlib import Path as Path
ROOT = Path(__file__).resolve().parents[1]
GUIDES = {'content': 'references/内容与叙事.md', 'scenes': 'references/场景选择.md', 'narrative': 'references/内容与叙事.md', 'visual': 'references/视觉设计与风格.md', 'fonts': 'references/字体与文字.md', 'motion': 'references/动作与表演.md', 'acting': 'references/动作与表演.md', 'optics': 'references/后期与交付.md', 'construction': 'references/代码驱动画面运动.md', 'effects': 'references/动画构造.md', 'camera': 'references/运动与布局.md', 'reference': 'references/材料与参考.md#参考片机制与跨题材迁移', 'delivery': 'references/后期与交付.md#直接交付与按需排障', 'external': 'references/在线模板检索与下载.md', 'knowledge': 'references/场景-知识讲解.md', 'professional': 'references/场景-专业演示.md', 'creative': 'references/场景-创意短片.md', 'mv': 'references/场景-音乐MV.md', 'art': 'references/场景-艺术影像.md', 'live-space': 'references/场景-现场与空间.md', 'audio': 'references/声音与音轨.md', 'audio-runtime': 'references/声音与音轨.md', 'sound': 'references/声音设计与制作.md', 'voice': 'references/声音设计与制作.md#配音与人声', 'execution': 'references/制作决策与执行示例.md#制作执行细则', 'typography': 'references/字体与文字.md', 'layout': 'references/运动与布局.md'}
# Deprecated topic aliases remain solely for old commands; use real file#heading references.
GUIDE_SCOPES = {'external': 'source-implementation-模板-在线模板检索与下载', 'content': 'source-craft-内容构思与叙事-内容策划与研究', 'scenes': 'source-scenes-index', 'narrative': 'source-craft-内容构思与叙事-内容组织与叙事', 'visual': 'source-craft-视觉与美术-风格方案', 'fonts': 'source-inputs-字体准备加载与验证', 'motion': 'source-craft-动画与表演-动作设计', 'acting': 'source-craft-动画与表演-角色表演', 'optics': 'source-craft-合成与后期-调色与后期效果', 'construction': 'source-craft-动画与表演-代码驱动的画面运动', 'effects': 'source-craft-动画与表演-复杂效果与连续段落', 'camera': 'source-implementation-专项实现-镜头转场与对象接续', 'reference': 'source-inputs-参考分析与迁移', 'delivery': 'source-craft-合成与后期-制作收尾与按需排障',  'knowledge': 'source-scenes-知识讲解', 'professional': 'source-scenes-专业演示', 'creative': 'source-scenes-创意短片', 'mv': 'source-scenes-音乐MV', 'art': 'source-scenes-艺术影像', 'live-space': 'source-scenes-现场与空间', 'audio': 'source-implementation-专项实现-模型音频生成调用', 'audio-runtime': 'source-implementation-专项实现-音轨事件对齐与混音', 'sound': 'source-craft-声音设计-声音策划与场景', 'voice': 'source-craft-声音设计-配音配乐与音效', 'execution': 'source-craft-制作决策与执行示例', 'typography': 'source-craft-视觉与美术-字体字幕与字词编舞', 'layout': 'source-implementation-专项实现-坐标测排与部件连接'}

import re

GUIDE_SECTIONS = {'audio': '获取路线与能力边界', 'audio-runtime': '从事件与真实声音直接编排', 'layout': '先求布局再绘制'}

from functools import lru_cache

def reference_document(reference, *, base=None):
    """Load chapter boundaries and headings without treating fenced code as prose."""
    from urllib.parse import unquote
    root = (base or ROOT).resolve()
    scope_id = None
    if str(reference).startswith('@'):
        topic, separator, fragment = str(reference)[1:].partition('#')
        if topic not in GUIDES:
            raise ValueError('Unknown guide alias: @' + topic)
        scope_id = GUIDE_SCOPES[topic]
        reference = GUIDES[topic].partition('#')[0] + ('#' + fragment if separator else ('#' + GUIDES[topic].partition('#')[2] if '#' in GUIDES[topic] else ''))
    relative, _, fragment = str(reference).partition('#')
    path = (root / unquote(relative)).resolve()
    if not path.is_relative_to(root) or path.suffix != '.md':
        raise ValueError('Reference must be a Markdown file inside this library')
    stat = path.stat()
    with path_read_lock(path):
        parsed = _parsed_reference(path, stat.st_mtime_ns, stat.st_size)
    return {**parsed, 'fragment':unquote(fragment), 'scope':next((s for s in parsed['sources'] if s['id'] == scope_id), None)}

@lru_cache(maxsize=128)
def _parsed_reference(path, modified_ns, size):
    text = load_text(path)
    chapters = []
    for m in re.finditer(r'^<!-- studio:chapter (\{[^\n]+\}) -->\n(.*?)^<!-- studio:endchapter -->', text, re.M | re.S):
        info = json.loads(m[1])
        chapters.append({**info, 'start':m.start(2), 'end':m.end(2)})
    documents = []
    for m in re.finditer(r'^<!-- studio:document (\{[^\n]+\}) -->\n(.*?)^<!-- studio:enddocument -->', text, re.M | re.S):
        documents.append({**json.loads(m[1]), 'start':m.start(2), 'end':m.end(2)})
    sources = []
    for m in re.finditer(r'^<!-- studio:source (\{[^\n]+\}) -->\n(.*?)^<!-- studio:endsource -->', text, re.M | re.S):
        sources.append({**json.loads(m[1]), 'start':m.start(2), 'end':m.end(2)})
    headings, offset, fence, pending = [], 0, None, []
    counts = {}
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        fm = re.match(r'(`{3,}|~{3,})', stripped)
        if fm:
            marker = fm[1]
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
        elif fence is None:
            am = re.fullmatch(r'<a id="([^"]+)"></a>\s*', line)
            hm = re.match(r'^(#{1,6})\s+(.+?)\s*$', line)
            if am:
                pending.append((am[1], offset))
            elif hm:
                title = hm[2]
                slug = re.sub(r'[^\w\- ]', '', title.lower()).replace(' ', '-')
                count = counts.get(slug, 0); counts[slug] = count + 1
                generated = slug + ('-' + str(count) if count else '')
                anchor, start = pending[-1] if pending else (generated, offset)
                chapter = next((c for c in chapters if c['start'] <= offset < c['end']), None)
                headings.append({'id':anchor, 'slug':slug, 'title':title, 'level':len(hm[1]), 'start':start, 'headingStart':offset, 'chapter':chapter['id'] if chapter else None})
                pending = []
            elif stripped.strip():
                pending = []
        offset += len(line)
    for h in headings:
        bound = next((c['end'] for c in chapters if c['id'] == h['chapter']), len(text))
        bound = min([bound] + [d['end'] for d in documents if d['start'] <= h['headingStart'] < d['end']])
        bound = min([bound] + [s['end'] for s in sources if s['start'] <= h['headingStart'] < s['end']])
        h['end'] = next((n['start'] for n in headings if h['headingStart'] < n['headingStart'] < bound and n['level'] <= h['level']), bound)
    return {'path':path, 'text':text, 'chapters':chapters, 'documents':documents, 'sources':sources, 'headings':headings}

def read_reference(reference, section=None, *, base=None):
    """Read a Markdown ID, JSON pointer, or text source in the same batch."""
    from urllib.parse import unquote
    root = (base or ROOT).resolve()
    rel, _, fragment = unquote(str(reference)).partition('#')
    asset = (root / rel).resolve()
    if not str(reference).startswith('@') and asset.suffix != '.md':
        if not asset.is_relative_to(root):
            raise ValueError('Read sources must stay inside this skill')
        if asset.suffix not in ('.js','.mjs','.ts','.tsx','.jsx','.json','.html','.css','.d.ts') or not asset.is_file():
            raise ValueError('Expected a bundled text source, JSON, or Markdown reference')
        key = section or fragment
        if asset.suffix == '.json':
            entries = load_json(asset)
            value = entries
            if key:
                tokens = key[1:].split('/') if key.startswith('/') else [key]
                try:
                    for token in tokens:
                        token = token.replace('~1','/').replace('~0','~')
                        if isinstance(value,list) and not re.fullmatch(r'0|[1-9]\d*',token):
                            raise ValueError('Invalid JSON array index')
                        value = value[int(token)] if isinstance(value,list) else value[token]
                except (KeyError, IndexError, ValueError, TypeError):
                    raise ValueError('JSON key or pointer not found: ' + key)
            elif asset == root / 'assets/shared/style/art-kits.json':
                return {'source':str(asset),'section':'目录','id':None,'content':'按美术 ID 读取采用项；未选择 ID 时只返回目录。','sections':[{'id':k,'title':k,'reference':str(asset)+'#'+k} for k in entries]}
            return {'source':str(asset),'section':key or asset.name,'id':key or None,'content':json.dumps(value,ensure_ascii=False,indent=2),'sections':[]}
        text = load_text(asset)
        line = 1
        if key:
            match = re.fullmatch(r'L([1-9]\d*)(?:-L?([1-9]\d*))?',key)
            if not match:
                raise ValueError('Source fragments use #LSTART-LEND')
            line = int(match[1]); end_line = int(match[2] or match[1]); lines = text.splitlines(keepends=True)
            if not line <= end_line <= len(lines):
                raise ValueError('Source line range is outside the file')
            text = ''.join(lines[line-1:end_line])
        return {'source':str(asset),'section':key or asset.name,'id':key or None,'line':line,'content':text,'sections':[]}
    doc = reference_document(reference, base=base)
    path, text = doc['path'], doc['text']
    chapters, headings = doc['chapters'], doc['headings']
    scope = doc.get('scope')
    start, end = (scope['start'], scope['end']) if scope else (0, len(text))
    selected = None
    fragment = doc['fragment']
    def select(key, lo, hi, allow_partial=False):
        cs = [c for c in chapters + doc['documents'] if lo <= c['start'] < hi]
        hs = [h for h in headings if lo <= h['headingStart'] < hi]
        matches = [c for c in cs if key == c['id']]
        if not matches:
            matches = [h for h in hs if key == h['id']]
        if not matches:
            matches = [c for c in cs if key == c['title']]
        if not matches:
            matches = [h for h in hs if key in (h['title'], h['slug'])]
        if not matches and allow_partial:
            matches = [c for c in cs if key in c['title']]
            if not matches:
                matches = [h for h in hs if key in h['title']]
        if len(matches) != 1:
            choices = [{'id':x['id'], 'title':x['title']} for x in (cs or hs)]
            raise ValueError('章节不存在或不唯一：' + key + '；请用目录中的 ID：' + json.dumps(choices, ensure_ascii=False))
        return matches[0]
    if fragment:
        selected = select(fragment, start, end)
        start, end = selected['start'], selected['end']
    if section:
        selected = select(section, start, end, True)
        start, end = selected['start'], selected['end']
    def public(item):
        return {'id':item['id'], 'title':item['title'], 'line':text.count('\n',0,item.get('headingStart',item['start']))+1, 'reference':str(path)+'#'+item['id']}
    def clean(raw):
        raw = re.sub(r'^<!-- studio:(?:chapter [^\n]+|endchapter|document [^\n]+|enddocument|source [^\n]+|endsource) -->\n?', '', raw, flags=re.M)
        return re.sub(r'^<a id="[^"]+"></a>\s*\n', '', raw, flags=re.M).strip()
    if selected:
        options = [h for h in headings if start <= h['headingStart'] < end]
        content = clean(text[start:end])
    else:
        local_documents = [d for d in doc['documents'] if start <= d['start'] < end]
        local_chapters = [c for c in chapters if start <= c['start'] < end]
        local_headings = [h for h in headings if start <= h['headingStart'] < end and h['level'] > 1]
        options = local_documents or local_chapters or local_headings
        first = next((h['start'] for h in local_headings), end)
        if local_chapters:
            first = min(first, local_chapters[0]['start'])
        if local_documents:
            first = min(first, local_documents[0]['start'])
        content = clean(text[start:first])
    return {'source':str(path), 'section':selected['title'] if selected else '目录', 'id':selected['id'] if selected else None, 'line':text.count('\n',0,start)+1, 'content':content, 'sections':[public(x) for x in options], 'next':'可一次向 studio.py read 传入多个 文件路径#章节ID 或 @主题#章节ID 并行读取；只补当前缺少的部分，不递归遍历链接。'}

def parallel_read(items, reader):
    """Independent reads run concurrently; results retain request order."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=min(8, len(items))) as pool:
        results = list(pool.map(reader, items))
    return results[0] if len(items) == 1 else {'count':len(results), 'results':results, 'reading':'parallel; request order preserved; no recursive link loading'}

def guide(topic, section=None):
    reference = '@' + topic
    doc = reference_document(reference)
    # Execution guides return their operational body; discovery-only groups retain
    # their chapter outline until a concrete section is selected.
    if section is None:
        try:
            result = read_reference(reference, GUIDE_SECTIONS.get(topic, '本次怎么做'))
            scope = next((c for c in doc['chapters'] if c['id'] == doc['fragment']), None)
            source_scope = doc.get('scope')
            local_documents = [d for d in doc['documents'] if source_scope is None or source_scope['start'] <= d['start'] < source_scope['end']]
            scope = scope or next(iter(local_documents), None) or source_scope
            begin, end = (scope['start'], scope['end']) if scope else (0, len(doc['text']))
            first = next((h['start'] for h in doc['headings'] if begin <= h['headingStart'] < end and h['level'] > 1), end)
            intro = doc['text'][begin:first]
            intro = re.sub(r'^<a id="[^"]+"></a>\s*\n', '', intro, flags=re.M).strip()
            if intro:
                result['content'] = intro + '\n\n' + result['content']
        except ValueError:
            result = read_reference(reference)
    else:
        result = read_reference(reference, section)
    return {'topic':topic, **result}


def attached_reads(references, included=()):
    """Use the existing parallel reader in the selection call; no recursive expansion."""
    from urllib.parse import unquote
    def identity(reference):
        path, _, fragment = unquote(str(reference)).partition('#')
        alias = path.startswith('@')
        if not alias and Path(path).suffix != '.md':
            return str((ROOT / path).resolve()), fragment
        doc = reference_document(reference)
        scope = doc.get('scope')
        lo, hi = (scope['start'], scope['end']) if scope else (0, len(doc['text']))
        def select(key):
            containers = [c for c in doc['chapters'] + doc['documents'] if lo <= c['start'] < hi]
            headings = [h for h in doc['headings'] if lo <= h['headingStart'] < hi]
            for items, field in ((containers, 'id'), (headings, 'id'), (containers, 'title'), (headings, 'title'), (headings, 'slug')):
                matches = [item for item in items if item.get(field) == key]
                if matches:
                    return matches[0] if len(matches) == 1 else None
            return None
        selected = select(doc['fragment']) if doc['fragment'] else None
        if selected:
            lo, hi = selected['start'], selected['end']
        if alias and not fragment:
            selected = select(GUIDE_SECTIONS.get(path[1:], '本次怎么做')) or selected
        return str(doc['path']), selected['id'] if selected else ('scope', scope['id'] if scope else None)
    seen = {identity(ref) for ref in included}
    pending, reused = [], []
    for ref in references:
        key = identity(ref)
        if key in seen:
            reused.append(ref)
        else:
            seen.add(key);pending.append(ref)
    def read(ref):
        topic = ref[1:] if ref.startswith('@') and '#' not in ref else None
        return guide(topic) if topic else read_reference(ref)
    data = parallel_read(pending, read) if pending else None
    results = [] if data is None else data['results'] if len(pending)>1 else [data]
    return {'references':pending,'reusedReferences':reused,'results':results,
            'use':'这些正文与本次选型同批返回，直接用于原分镜和实际代码；已读项复用，不递归加载链接或另建检查步骤。'}


def selection_show(style, motion, kits, preferred_ids, style_strategy, *, expanded=False, all_inputs=False):
    mid = motion['id']
    chosen = mid in preferred_ids
    base = motion_LIBRARY
    result = {'style': style if expanded else {k:style[k] for k in ('id','name','reference','kind','aliases','signature','signatureStatus')}, 'artKit': kits.get(style['id']), 'motion': motion, 'handoff': motion['handoff'], 'implementationActions': ['用真实文字与对象确定字宽、数量、间距和阅读窗口', '实现所需造型、材质、角色动作与表情，让光效服务可辨的主体', '把主行动及最后一个对象的完成安排进动作窗口', '保留可读结果，下一镜从同一对象状态继续'], 'detail': str(base / motion['card'])}
    result['styleStrategy'] = style_strategy
    result['motionStrategy'] = read_reference(motion['card'], base=base)['content']
    result['timingProfiles'] = load_json(base / 'timing-profiles.json')[mid]
    result['motionSelection'] = motion.get('selection',{})
    result['reusePolicy'] = {'priority':['直接复用','基于库源码改造或组合','最后原创'],'defaultFoundation':'主动充分使用成熟库动作及其衍生，贯穿主体过程、强调、反馈和接续；创意落实在内容迁移、选型、组合、构图、节奏与交接；主次和阅读窗口由内容决定，不设固定采用数量或覆盖比例','match':'对象关系和动作机制；示例题材和外观不限制迁移','composition':'一片及单镜可用多个；工程副本提取局部动作，共享背景和状态，安排主辅对象、图层与窗口','scope':'只改本片工程，保留原库及原版默认；原创依据仅在内部 reason 记录'}
    result['editableInputs'] = motion_input_summary(motion_editable_inputs(mid), all_inputs)
    result['readTogether'] = {'references':['@typography','@motion','@camera','@fonts','@audio-runtime'], 'includedReferences':[style['reference'], str(base / motion['card'])], 'sources':list(dict.fromkeys(str(base / motion[k]) for k in ('source','referenceSource') if motion.get(k))), 'instruction':'所选策略、源码入口、输入及时间配置已返回。按当前实际问题读取需要的字段说明、模块或源码；已读内容不重复加载。'}
    result['selectionRule'] = '这是信息呈现方式。还要沿用已有画法，或在分镜写清物体轮廓、字体、颜色和材质' if style['kind'] == 'presentation' else '这是对象的画法、材料或空间方案。需要某种具体动作时再读共用方法'
    if chosen:
        result.update(source=str(base / motion.get('referenceSource',motion['source'])), timing={'sourceFrames30': motion['sourceDurationFrames'], 'sourceSeconds': motion['sourceDurationFrames'] / 30, 'adjust': 'Read source phases; trim excess holds/repetitions and map anchors; do not stretch to eight seconds'}, commands={'show': f'python3 scripts/studio.py motion show {mid}', 'export': f'python3 scripts/studio.py motion export --out PROJECT/src/motions --keys {mid} --public-out PROJECT/public'}, contentInputs='Original source constants/arrays, shared brand/color/font helpers and texture geometry; edit project copy, not all components expose props')
        if mid in ('basic-3d-scene', 'graze-face-tour'):
            result['optics'] = {'adapterDefaults': 'MotionShot: original reference; variant=preferred explicitly selects clear optics', 'binding': 'MotionShot optics or shot.motion/shot.motions[].optics', 'reference': str(motion_LIBRARY / 'index.md') + '#清晰度参数与原版对照', 'limits': 'Only these two preferred variants; motionBlur only for basic-3d-scene. variant=reference retains the original implementation.'}
    else:
        fields = motion_editable_inputs(mid)['fields']
        profile = load_json(motion_LIBRARY / 'timing-profiles.json')[mid]
        result.update(timing={k: round(v['frames30'] / 30, 2) for (k, v) in profile['presets'].items()}, events=profile['events'], contentInputs=[{k: f[k] for k in ('id', 'label', 'value')} for f in fields if f['kind'] == 'text'][:12], commands={'export': f'python3 scripts/studio.py motion export --out PROJECT/src/motions --keys {mid} --public-out PROJECT/public', 'inputs': f'python3 scripts/studio.py motion inputs {mid}', 'timing': f'python3 scripts/studio.py motion timing {mid} --pace reference --fps 30'})
    if not expanded and isinstance(result.get('contentInputs'), list):
        result.pop('contentInputs', None)
    result['integration'] = motion_integration_example(motion)
    return result

def choose_visual(styles, *, seed=None, pool=None, exclude=None):
    """Explore reusable visual languages without assigning genres to styles.

    Hard constraints are supplied as explicit IDs by the author. The function
    does not pretend keyword matching can establish creative suitability.
    """
    import random
    import secrets
    by_id = {row['id']: row for row in styles}
    def ids(words):
        return {key for word in (words or []) for key in word.split(',') if key}
    allowed, denied = ids(pool), ids(exclude)
    unknown = (allowed | denied) - by_id.keys()
    if unknown:
        raise ValueError('Unknown style IDs: ' + ', '.join(sorted(unknown)))
    if allowed and any(by_id[key]['kind'] == 'presentation' for key in allowed):
        raise ValueError('The primary pool must contain visual styles; presentation forms are selected separately')
    candidates = sorted(key for key, row in by_id.items()
                        if row['kind'] != 'presentation' and
                        (not allowed or key in allowed) and key not in denied)
    if not candidates:
        raise ValueError('No visual styles remain after pool/exclude constraints')
    if seed is None:
        seed = secrets.token_hex(12)
    chosen = random.Random(seed).choice(candidates)
    return by_id[chosen], {'seed':seed, 'pool':candidates,
        'excluded':sorted(denied), 'poolSize':len(candidates),
        'rule':'随机探索画法；用户限制与素材/构造硬条件由作者通过 pool/exclude 明确提供。题材不锁画风。将种子与所选 ID 写回原分镜，修改沿用；事实、叙事和动作按真实内容设计。'}


def creative_hooks(query):
    """Tagged, sourced proposals; subject remains authored, no automatic suitability claim."""
    rows=load_json(ROOT/'assets/creative/hooks.json');subject=query.strip() or '本片的真实主体与动作'
    scored=[(sum(len(tag) for tag in row['tags'] if tag.casefold() in query.casefold()),i,row) for i,row in enumerate(rows)]
    scored.sort(key=lambda x:(-x[0],x[1]));chosen=[];structures=set()
    for score,_,row in scored:
        if row['structure'] in structures:continue
        structures.add(row['structure']);chosen.append({**row,'proposal':row['proposal'].replace('{subject}',subject),'match':'tagged' if score else 'structural-fallback','query':query})
        if len(chosen)==3:break
    return chosen

def selection_compact(style,motions,kits,engine,snippet=False):
    if engine != 'remotion':raise ValueError('动效为 React 组件，仅 Remotion 可用；请用 --engine remotion 重建工程')
    result={'style':{k:style[k] for k in ('id','name','kind','reference')},'artKit':kits.get(style['id']),
      'apply':f'python3 scripts/project.py new PROJECT --engine {engine} --route pure-code --duration SECONDS --style {style["id"]}'+(' --motions '+' '.join(t['id'] for t in motions) if motions else ''),
      'results':[],'readTogether':{'includedReferences':[],'sources':[]},
      'customStyle':style['id'] not in kits,'rule':'以成熟库动作及其衍生为默认创作基础，主动充分采用，让多个有效机制贯穿主体过程、强调、反馈和接续；按主次安排密度与阅读窗口，统一整片美术，不设固定采用数量或覆盖比例。逐镜执行直接复用 → 基于源码改造或组合 → 最后原创；按动作机制迁移，不因示例题材、文案、配色不同放弃。单镜可组合多个实例，完整原例先提取局部动作、移除重复背景并统一对象状态和层序。仅原创依据记内部 reason，不向用户展示。修改本片工程副本，保留原库与原版默认。--style 仅写主题配置，内层颜色、几何和材质须由实际源码消费。', 'candidateTiming':'源时长仅供理解阶段；候选不占片长，不求和作为最短片长，按本片内容和事件窗口编排'}
    sheets=set()
    for motion in motions:
        mid=motion['id'];duration=motion['sourceDurationFrames']
        row={'id':mid,'category':motion['category'],'task':motion['task'], 'selection':motion.get('selection',{}),
         'component':motion.get('component'),'sourceDurationFrames':duration,'source':'src/motions/'+motion.get('referenceSource',motion['source']),
         'inputsCommand':f'python3 scripts/studio.py motion inputs {mid}',
         'timingCommand':f'python3 scripts/studio.py motion timing {mid} --pace reference --fps 30'}
        result['readTogether']['sources'].append(str(motion_LIBRARY/motion.get('referenceSource',motion['source'])))
        if snippet:
            source_inputs=motion_editable_inputs(mid)
            literals=[f for f in source_inputs['fields'] if f['kind']=='text' and not re.match(r'^M[0-9 .,-]',str(f['value'])) and '_fixtures/' not in f['file']]
            if literals:
                field=literals[0];file=field['file'];offset=int(field['id'].rsplit(':',1)[-1]);line=load_text(motion_LIBRARY/file)[:offset].count('\n')+1
                row['contentExample']={'path':'src/motions/'+file,'line':line,'field':field['label'],'currentValue':field['value'],'exampleValue':'从本金到增长','method':'在工程源码中替换该字段；MotionShot 不支持 text prop，不能假设传入后生效'}
            else:row['contentExample']={'path':source_inputs.get('source','src/motions/'+motion.get('referenceSource',motion['source'])),'method':'该实现需在导出源码中改真实文案与几何；以 motion inputs 返回的入口为准'}
            row['integration']=motion_integration_example(motion)
            row['snippet']=row['integration'].pop('shotsTsx')  # Return the same code once, not twice.
            sheets.update(['timing','shot-program'])
            if style['id'] in kits:sheets.add('art-direction')
            if motion['category']=='typography':sheets.add('typography')
        adapters={'radial-wave':'compileRadialWave','before-after-slider-scrub':'compileComparisonSweep','circle-match-iris':'compileMatchIris','diagram-cascade':'compileDiagramCascade'}
        if mid in adapters:
            row['projectAdapter']={'module':'shared/choreography/motion-adapters.js','function':adapters[mid],
                'read':'assets/shared/choreography/motion-adapters.cheatsheet.md',
                'use':'Parameterize actual content and consume returned geometry in the authored renderer; original default component remains available.'}
        result['results'].append(row)
    if snippet:
        paths={'timing':'time','typography':'type','drawing':'drawing','shot-program':'choreography','layout-motion':'choreography','art-direction':'style'}
        result['cheatsheets']=[{'path':f'assets/shared/{paths[name]}/{name}.cheatsheet.md','content':load_text(ROOT/f'assets/shared/{paths[name]}/{name}.cheatsheet.md')} for name in sorted(sheets)]
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    f = sub.add_parser('find')
    f.add_argument('query', nargs='?', default='')
    f.add_argument('--limit', type=int, default=5)
    f.add_argument('--overview-read', action='store_true', help='This video already read the overview; reuse it and omit the duplicate inline catalogue')
    c = sub.add_parser('choose', help='Choose a reproducible random visual language; no genre whitelist')
    c.add_argument('--seed', help='Saved seed; omit to generate and return a new seed')
    c.add_argument('--pool', nargs='+', help='Optional feasible visual style IDs, space or comma separated')
    c.add_argument('--exclude', nargs='+', help='Explicitly unsupported or user-prohibited style IDs')
    c.add_argument('--motion-query', default='', help='Actual subjects/actions for motion candidates; motions are not randomized')
    s = sub.add_parser('show')
    s.add_argument('--style', required=True)
    s.add_argument('--motion', nargs='+', default=[], help='One or multiple motion IDs, space or comma separated; shared style is returned once')
    s.add_argument('--engine',choices=['remotion','canvas','html','three'],default='remotion')
    s.add_argument('--snippet',action='store_true',help='Local component integration contract and needed shared cheatsheets; author the supplied component')
    s.add_argument('--guide',action='store_true',help='Include full strategy prose (legacy expanded output)')
    c.add_argument('--guide',action='store_true',help='Include full selected style strategy')
    s.add_argument('--reuse-style', action='store_true', help='Style body was already read; return its ID/reference without repeating it')
    s.add_argument('--expanded', action='store_true', help='Also include the original parsed style fields alongside the full strategy')
    s.add_argument('--all-inputs', action='store_true', help='Also include color and numeric literals in the same response')
    s.add_argument('--with-sources', action='store_true', help='Return adopted default motion source bodies with the strategies; use motion show --variant preferred for the clear source, omit already-read sources')
    for command in (c, s):
        command.add_argument('--read', nargs='+', default=[], help='Return needed guide sections or sources concurrently in this selection call; omit already-read items')
    m = sub.add_parser('method', help='Read a shared construction, material variant or scene recipe')
    m.add_argument('id')
    g = sub.add_parser('guide')
    g.add_argument('topic', nargs='+', choices=GUIDES)
    g.add_argument('--section')
    r = sub.add_parser('read', help='Read chapters and text/JSON sources together concurrently; accepts @guide#chapter, file.ts#L1-L20 and file.json#/key')
    r.add_argument('reference', nargs='+')
    r.add_argument('--section')
    a = p.parse_args()
    if a.command == 'read':
        try:
            result = parallel_read(a.reference, lambda ref: read_reference(ref, a.section))
        except (ValueError, OSError) as e:
            p.error(str(e))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if a.command == 'guide':
        try:
            result = parallel_read(a.topic, lambda topic: guide(topic, a.section))
        except (ValueError, OSError) as e:
            p.error(str(e))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    methods = styles_read_methods(ROOT, a.id) if a.command == 'method' else styles_read_methods(ROOT, include_content=False) if a.command == 'find' else []
    if a.command == 'method':
        result = next((m for m in methods if m['id'] == a.id), None)
        if result is None:
            p.error('Unknown method; use find')
        print(json.dumps({**result, 'next': '把本段方法用到当前对象上，保留已选画法。relatedStyles 是可搭配的风格，可用 studio.py show --style ID 读取。此方法不是独立风格，不能直接填入 stylePlan。画面普通时先分清主体造型、构图、材质与表演缺口；角色用 guide acting，清晰度用 guide optics。变化本身缺少发展时再用 guide effects'}, ensure_ascii=False, indent=2))
        return
    if a.command == 'choose':
        metadata = load_json(ROOT / 'assets/templates/style-features.json')['styles']
        styles = [{'id':sid,'kind':row.get('kind','visual-style')} for sid,row in metadata.items()]
    else:
        styles = styles_read_styles(ROOT, a.style if a.command == 'show' else None)
    kits = load_json(ROOT / 'assets/shared/style/art-kits.json') if a.command != 'choose' else {}
    motions = motion_load_catalog()['templates']
    preferred_ids = {t['id'] for t in motions if t['preferred']}

    def style_impl(sid):
        return 'local art primitives; map onto actual objects' if sid in kits else 'strategy; custom implementation needed'
    if a.command == 'choose':
        try:
            selected, selection = choose_visual(styles, seed=a.seed, pool=a.pool, exclude=a.exclude)
            style = styles_read_styles(ROOT, selected['id'])[0]
        except ValueError as error:
            p.error(str(error))
        ranked = tasks_rank_motions(a.motion_query, motions) if a.motion_query.strip() else []
        result = {'creativeHooks':creative_hooks(a.motion_query),'style':{k:style[k] for k in ('id','name','kind','reference')},
            'selection':selection,
            'motionCandidates':ranked, 'motionGuidance':MOTION_SELECTION_GUIDANCE,
            'application':'按所选风格策略实现，把画法落实为轮廓、材质、动作性格、镜头与跨段发展；直接用于正式工程，禁止整片标题加卡片切换。',
            'next':'已返回风格正文，不重读。采用动效后用 show --with-sources 同次取得策略、时序和采用源码正文，--read 携带本阶段尚缺资料；源码已读时省去该开关。'}
        if a.guide:result['styleStrategy']=read_reference(style['reference'])['content']
        result['next']='选中候选后：project.py new --style ID --motions ID；show --snippet 返回调用片段，策略正文仅 --guide 读取。'
    elif a.command == 'find':
        if not 1 <= a.limit <= 20:
            p.error('limit must be 1..20')
        result = {**tasks_find_candidates(styles, methods, motions, a.query, a.limit, style_impl, overview_read=a.overview_read), 'counts': {**styles_catalogue_counts(styles), 'methods': len(methods), 'preferred': len(preferred_ids), 'uniqueMotions': len(motions)}, 'next': '根据本次任务将内容、场景、声音与风格章节同批并行读取；已明确的章节直接进入，不依次遍历链接。候选确定后，show 返回 readTogether，可将采用策略与源码放在下一批并行读取。methods 用 method ID；局部构造仅补当前需要的方法。阅读停留按 staging.ambientLayer 声明；none 必须附具体理由。'}
    else:
        style = next((s for s in styles if s['id'] == a.style), None)
        if not style and any((m['id'] == a.style for m in methods)):
            p.error('This is a shared method, not a stylePlan; use method ' + a.style)
        if not style:
            p.error('Unknown style/motion; use find')
        keys = [key for word in a.motion for key in word.split(',')]
        selected = [next((t for t in motions if key in (t['id'],t.get('group'))),None) for key in keys]
        if any(t is None for t in selected):
            p.error('Unknown style/motion; use find')
        if len({t['id'] for t in selected}) != len(selected):
            p.error('Select unique motion IDs')
        strategy = '' if a.reuse_style or not a.guide else read_reference(style['reference'])['content']
        results = [selection_show(style,t,kits,preferred_ids,strategy,expanded=a.expanded,all_inputs=a.all_inputs) for t in selected] if a.guide else []
        if not a.guide or not results:
            result=selection_compact(style,selected,kits,a.engine,a.snippet)
        elif len(results) == 1:
            result = results[0]
        else:
            common = ('style','artKit','styleStrategy','selectionRule','implementationActions')
            result = {key:results[0][key] for key in common}
            together = [row['readTogether'] for row in results]
            result['readTogether'] = {**together[0], 'includedReferences':list(dict.fromkeys(ref for row in together for ref in row['includedReferences'])), 'sources':list(dict.fromkeys(ref for row in together for ref in row['sources']))}
            result['count'] = len(results)
            result['results'] = [{key:value for key,value in row.items() if key not in common and key!='readTogether'} for row in results]
    if a.command == 'show' and a.guide and a.snippet:
        result['implementationSnippets']=selection_compact(style,selected,kits,a.engine,True)
    if a.command == 'show' and a.reuse_style:
        result.pop('styleStrategy', None)
        result['styleReused'] = {'id':style['id'],'reference':style['reference'],'instruction':'沿用已读画法与策略，不重读正文。'}
    requested_reads = list(getattr(a, 'read', None) or [])
    if a.command == 'show' and a.with_sources:
        requested_reads.extend(str(motion_LIBRARY / row.get('referenceSource',row['source'])) for row in selected)
    if requested_reads:
        included = result.get('readTogether', {}).get('includedReferences', [])
        if a.command == 'choose':
            included = [style['reference']] if a.guide else []
        result['productionResources'] = attached_reads(requested_reads, included)
        if a.command == 'show':
            available = {entry.get('source') for entry in result['productionResources']['results']}
            result['readTogether']['includedSources'] = [source for source in result['readTogether']['sources'] if source in available]
            result['readTogether']['instruction'] = 'includedSources 的源码正文与采用策略已在本次结果返回，直接用于工程，不再打开同一源码；其余资料仅补本片适用且尚缺的部分。'
    result['fontSelection'] = {'entry': 'python3 scripts/fonts.py select --use title --language zh --theme THEME --limit 3', 'themes': 'python3 scripts/fonts.py select --list-themes', 'rule': '新字体优先从 CDN 获取；候选须同时满足语言、用途、字形和标签。美术示例里的字体名只供参考，采用时选择实际 face，下载后以真实文案加载排版'}
    result.setdefault('motionGuidance', MOTION_SELECTION_GUIDANCE)
    result['fontSelection']['batch'] = '多个独立角色或采用 face 用 python3 scripts/fonts.py batch --spec PROJECT/production.json；fontRequests 复用原工程配置，已确定采用项才下载。'
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    import sys
    routes={'motion':motion_main,'selected':lambda:motion_main('preferred'),'curated':lambda:motion_main('reference'),'art':art_main}
    if len(sys.argv)<2 or sys.argv[1] in ('--help','-h'):
        print('Usage: studio.py choose [--seed SEED] [--pool ID ...] [--exclude ID ...] [--motion-query ACTION]\n       studio.py find|show|method ...\n       studio.py guide TOPIC [TOPIC ...] [--section ID]\n       studio.py read REFERENCE [REFERENCE ...] [--section ID]\n       studio.py motion list|show|export ...\n       studio.py motion inputs|timing|adapt ...\n       studio.py art list|show|apply ...')
    elif sys.argv[1] in routes:
        handler=routes[sys.argv.pop(1)];raise SystemExit(handler())
    else:
        raise SystemExit(main())
