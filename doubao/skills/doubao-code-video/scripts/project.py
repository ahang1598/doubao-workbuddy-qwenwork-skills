#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Project tools. Commands are explicit and execute only on request."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
# --- _internal.project_assets ---
from pathlib import Path as assets_Path
import os as assets_os
import re as assets_re
import shutil as assets_shutil
import stat as assets_stat
assets_IMPORTS = assets_re.compile('(?:\\bfrom\\s*|\\bimport\\s*(?:\\(\\s*)?)[\\"\'](\\.[^\\"\']+)[\\"\']')
assets_CSS_IMPORTS = assets_re.compile('@import\\s+(?:url\\(\\s*)?[\\"\'](\\.[^\\"\']+)[\\"\']')
assets_LICENSE_FILES = assets_re.compile('@license-file\\s+(\\./[\\w./-]+)')

def assets_copy_project_file(source, destination):
    """Copy editable project content without inheriting read-only metadata."""
    (source, destination) = (assets_Path(source), assets_Path(destination))
    if destination.exists() and assets_os.path.samefile(source, destination):
        raise assets_shutil.SameFileError(f'{source} and {destination} are the same file')
    if destination.is_file():
        destination.chmod(assets_stat.S_IMODE(destination.stat().st_mode) | 384)
    assets_shutil.copyfile(source, destination)
    destination.chmod(assets_stat.S_IMODE(source.stat().st_mode) & 511 | 384)
    return str(destination)

def assets_starter_text(skill, engine, name):
    """Read the selected starter source directly."""
    return (assets_Path(skill) / 'assets/starters' / engine / name).read_text(encoding='utf-8')

def assets_materialize_starter(skill, engine, project, scaffold='production'):
    """Copy the selected engine tree without catalog parsing or reconstruction."""
    source = assets_Path(skill) / 'assets/starters' / engine
    project = assets_Path(project)
    for file in source.rglob('*'):
        if file.is_file():
            if engine == 'html' and file.name in ('index.html','engine-smoke.html'):
                if file.name != ('engine-smoke.html' if scaffold == 'engine-smoke' else 'index.html'):
                    continue
                out = project / 'index.html'
            else:
                out = project / file.relative_to(source)
            out.parent.mkdir(parents=True, exist_ok=True)
            assets_copy_project_file(file, out)


def assets_copy_render_tools(skill, project, runtime_entries=()):
    """Ship the local production tools and their runtime dependencies."""
    assets_copy_runtime_assets(skill, project, [*runtime_entries, 'shared/audio/audio.js'])
    for name in ('render.mjs', 'runtime-resources.mjs', 'parallel-render.mjs', 'produce.py', 'project_update.py', 'replace_audio.py', 'collect_once.py', 'render_segments.py', 'fonts.py', 'media.py', 'project.py', 'audio.mjs'):
        assets_copy_project_file(assets_Path(skill) / 'scripts' / name, assets_Path(project) / name)

def assets_copy_project_tree(source, destination, *, ignore=None):
    """Create a new editable tree; keep the installed source untouched."""
    result = assets_shutil.copytree(source, destination, ignore=ignore, copy_function=assets_copy_project_file)
    destination = assets_Path(destination)
    for (current, _, _) in assets_os.walk(destination):
        directory = assets_Path(current)
        directory.chmod(assets_stat.S_IMODE(directory.stat().st_mode) & 511 | 448)
    return result

def assets_copy_runtime_assets(skill, project, entries):
    source = (assets_Path(skill) / 'assets').resolve()
    project = assets_Path(project).resolve()
    pending = []
    for entry in entries:
        rel = assets_Path(entry)
        if rel.is_absolute() or '..' in rel.parts or (not rel.parts) or (rel.parts[0] not in ('shared',)):
            raise ValueError('Runtime asset must be relative to shared/: ' + str(entry))
        pending.append(source / rel)
    selected = set()
    while pending:
        file = pending.pop().resolve()
        if not file.is_relative_to(source) or file.relative_to(source).parts[0] not in ('shared',):
            raise ValueError('Runtime dependency escapes bundled modules: ' + str(file))
        if file in selected:
            continue
        if not file.is_file() or file.suffix not in ('.js', '.mjs', '.css'):
            raise ValueError('Missing JavaScript/CSS runtime module: ' + str(file))
        selected.add(file)
        if file == source / 'shared/audio/designed-audio.mjs':
            selected.add(file.parent / 'sdt-render.c')
            selected.update((p for p in (file.parent / 'vendor').rglob('*') if p.is_file()))
        text = file.read_text(encoding='utf-8')
        for spec in (assets_CSS_IMPORTS if file.suffix == '.css' else assets_IMPORTS).findall(text):
            pending.append(file.parent / spec)
        for spec in assets_LICENSE_FILES.findall(text):
            license_file = (file.parent / spec).resolve()
            if not license_file.is_relative_to(source) or license_file.relative_to(source).parts[0] not in ('shared',) or (not license_file.is_file()) or (license_file.suffix != '.txt'):
                raise ValueError('Invalid runtime license file: ' + str(license_file))
            selected.add(license_file)
    for file in list(selected):
        declaration = file.with_suffix('.d.ts')
        if declaration.is_file():
            selected.add(declaration)
        package = source / file.relative_to(source).parts[0] / 'package.json'
        if package.is_file():
            selected.add(package)
        elif (source / 'package.json').is_file():
            selected.add(source / 'package.json')
    copies = [(file, project / file.relative_to(source)) for file in selected if file != source / 'package.json']
    if source / 'package.json' in selected:
        groups = {file.relative_to(source).parts[0] for file in selected if file != source / 'package.json'}
        copies.extend((source / 'package.json', project / group / 'package.json') for group in sorted(groups))
    for file, out in copies:
        if not out.resolve().is_relative_to(project):
            raise ValueError('Runtime destination escapes project: ' + str(out))
        if out.exists() and (not out.is_file() or out.read_bytes() != file.read_bytes()):
            raise ValueError('Keep modified project file; resolve conflict before adding assets: ' + str(out))
    for file, out in sorted(copies):
        # Existing destinations were compared above; preserve their bytes/mtime.
        if out.exists():
            mode = assets_stat.S_IMODE(file.stat().st_mode) & 511 | 384
            if assets_stat.S_IMODE(out.stat().st_mode) != mode:
                out.chmod(mode)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        assets_copy_project_file(file, out)
    return sorted(out.relative_to(project).as_posix() for _, out in copies)

# --- project ---
import argparse as argparse
import json as json
import math as math
from pathlib import Path as Path
import os as os
import re as re
import shutil as shutil
import subprocess as subprocess
import unicodedata as unicodedata
import tempfile as tempfile
import copy as copy
TRANSITION_TYPES = ('fade', 'wipe', 'slide')
WIPE_DIRECTIONS = ('left', 'right', 'up', 'down')
PRESETS = ('graph', 'morph', 'bars', 'title', 'none')
ROUTES = ('pure-code', 'image-assets', 'model-assets', 'dynamic-elements', 'mixed-assets')
ENGINES = ('canvas', 'html', 'three', 'remotion')
THEME_COLOR_KEYS = ('bg', 'ink', 'accent', 'muted', 'line', 'panel')
TIMELINE_COLOR_KEYS = THEME_COLOR_KEYS + ('captionBg',)
FONT_COMPONENTS = ('latinDisplay', 'latinCondensed', 'latinBody', 'latinSerifDisplay', 'latinSerifBody', 'monoLatin', 'cjkHei', 'cjkSong', 'cjkMono', 'hand', 'kai')

def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def is_num(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)

def check_config(cfg):
    for key in ('width', 'height', 'fps', 'duration'):
        value = cfg.get(key)
        if not is_num(value) or value <= 0:
            raise ValueError(f'{key} must be a positive finite number')
        if key in ('width', 'height') and (int(value) != value or value % 2):
            raise ValueError(f'{key} must be an even integer')
    frames = math.floor(cfg['fps'] * cfg['duration'] + 0.5)
    if frames < 1:
        raise ValueError('duration must contain at least one frame')
    if cfg.get('engine') not in ENGINES:
        raise ValueError('template engine must be canvas, html, three or remotion')
    if 'capture' in cfg and cfg['capture'] not in ('screenshot', 'canvas'):
        raise ValueError('capture must be screenshot or canvas')
    if cfg.get('capture') == 'canvas' and cfg['engine'] not in ('canvas', 'three'):
        raise ValueError('capture:canvas requires a Canvas/Three project')
    if 'canvasRaster' in cfg and (cfg['canvasRaster'] not in ('auto', 'cpu') or cfg['engine'] != 'canvas'):
        raise ValueError('canvasRaster:auto/cpu is only supported by the Canvas engine')
    if 'htmlRaster' in cfg and (cfg['htmlRaster'] not in ('auto', 'cpu') or cfg['engine'] != 'html'):
        raise ValueError('htmlRaster:auto/cpu is only supported by the HTML engine')
    entry = cfg.get('entry')
    if not isinstance(entry, str) or not entry or Path(entry).is_absolute() or ('..' in Path(entry).parts) or re.match('^[a-z]+:', entry, re.I):
        raise ValueError('entry must be a project-relative file')
    if cfg.get('creationKind') == 'production':
        value = cfg.get('program')
        if not isinstance(value, str) or not value or Path(value).is_absolute() or ('..' in Path(value).parts) or re.match('^[a-z]+:', value, re.I):
            raise ValueError('program must be project-relative')
    if cfg.get('route') not in ROUTES:
        raise ValueError('route must contain exactly one supported asset route')
    if cfg['engine'] in ('canvas', 'three') and (not cfg.get('canvasSelector')):
        raise ValueError('canvasSelector is required')
    if cfg['engine'] == 'html' and (not cfg.get('frameSelector')):
        raise ValueError('frameSelector is required for HTML')
    if 'silent' in cfg and (not isinstance(cfg['silent'], bool)):
        raise ValueError('silent must be a boolean')
    if 'audio' in cfg and (not isinstance(cfg['audio'], str) or not cfg['audio'].strip()):
        raise ValueError('audio must be a nonempty file path')
    if cfg.get('silent') and cfg.get('audio'):
        raise ValueError('silent:true cannot be combined with audio')
    if 'theme' in cfg:
        check_theme(cfg['theme'])
    if cfg['engine'] in ('canvas', 'remotion') and cfg.get('creationKind') != 'production':
        missing = [key for key in TIMELINE_COLOR_KEYS if not cfg.get('theme', {}).get(key)]
        if missing:
            raise ValueError('Timeline rendering requires project-authored theme colors: ' + ', '.join(missing))
    fonts = cfg.get('fonts', [])
    if not isinstance(fonts, list):
        raise ValueError('fonts must be a list')
    for font in fonts:
        if not isinstance(font, dict) or not isinstance(font.get('family'), str) or (not font['family'].strip()):
            raise ValueError('font family must be a nonempty string')
        sources = [k for k in ('file', 'src') if k in font]
        if len(sources) != 1 or not isinstance(font[sources[0]], str) or (not font[sources[0]].strip()):
            raise ValueError('each font requires exactly one nonempty file or src')
        if 'src' in font and (not re.match('^https?://', font['src'])):
            raise ValueError('font src must be a verified HTTP(S) URL; use file for project-local fonts')
        for key in ('weight', 'style', 'stretch'):
            if key in font and (isinstance(font[key], bool) or not isinstance(font[key], (str, int, float)) or (not str(font[key]).strip())):
                raise ValueError(f'invalid font {key}')
    if cfg.get('fontFallback', 'none') not in ('none', 'system'):
        raise ValueError('fontFallback must be none or explicitly system')
    roles = cfg.get('fontRoles', {})
    if not isinstance(roles, dict) or any((not isinstance(k, str) or not k or (not isinstance(v, str)) or (not v) for (k, v) in roles.items())):
        raise ValueError('fontRoles must map role names to font stack keys')
    prefer = cfg.get('fontPrefer', {})
    if not isinstance(prefer, dict) or any((not isinstance(v, str) or not v.strip() for v in prefer.values())):
        raise ValueError('fontPrefer must map font components to nonempty family strings')
    unknown_font_components = set(prefer) - set(FONT_COMPONENTS)
    if unknown_font_components:
        raise ValueError('Unknown fontPrefer component(s): ' + ', '.join(sorted(unknown_font_components)) + '; supported: ' + ', '.join(FONT_COMPONENTS))
    return frames

def check_theme(theme):
    if not isinstance(theme, dict) or not theme:
        raise ValueError('theme must be a non-empty object')
    for (key, value) in theme.items():
        if not isinstance(key, str) or not isinstance(value, str) or (not value):
            raise ValueError(f'theme values must be non-empty strings: {key!r}')
        if key in THEME_COLOR_KEYS and (not re.match('^(?:#|rgba?\\(|hsla?\\()', value)):
            raise ValueError(f'theme.{key} looks like neither hex, rgb nor hsl: {value!r}')

def check_intervals(rows, duration, label):
    ids = set()
    for row in rows:
        rid = row.get('id')
        if not isinstance(rid, str) or not rid or rid in ids:
            raise ValueError(f'{label}: missing or duplicate id {rid!r}')
        ids.add(rid)
        (start, end) = (row.get('start'), row.get('end'))
        if not all((is_num(v) for v in (start, end))) or not 0 <= start < end <= duration:
            raise ValueError(f'{label}/{rid}: require 0 <= start < end <= duration')
    return ids


PRESETS={
 'knowledge':dict(engine='remotion',modules=['shared/choreography/layout-motion.js']),
 'product':dict(engine='remotion',modules=['shared/choreography/stage-motion.js']),
 'creative':dict(engine='remotion',modules=['shared/choreography/stage-motion.js']),
 'spatial':dict(engine='three',modules=['shared/three/space.js']),
}

def new_project(a):
    preset=PRESETS.get(getattr(a,'preset',None),{})
    a.engine=a.engine or preset.get('engine') or 'remotion'
    if a.engine == 'three' and a.scaffold == 'engine-smoke':
        raise ValueError('精简版不含 Three 诊断示例；制作视频请使用默认 production。研究示例另存于开发资料包。')
    if a.engine != 'remotion' and getattr(a, 'motions', None):
        raise ValueError('动效为 React 组件，仅 Remotion 可用；请用 --engine remotion 重建工程')
    a.modules=list(dict.fromkeys([*preset.get('modules',[]),*(a.modules or [])]))
    destination = a.project.absolute()
    if destination.exists() or destination.is_symlink():
        raise ValueError(f'destination already exists: {destination}')
    destination = destination.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.' + destination.name + '-creating-', dir=destination.parent) as temporary:
        staged = copy.copy(a)
        staged.project = Path(temporary) / 'project'
        staged.title = a.title or destination.name
        _populate_project(staged)
        setup = populate_selections(staged)
        if a.engine == 'html':
            check_html_scaffold(staged.project)
        if destination.exists() or destination.is_symlink():
            raise ValueError(f'destination already exists: {destination}')
        staged.project.rename(destination)
    print(f'Created {a.engine} project: {destination}')
    if setup:
        print(json.dumps(setup, ensure_ascii=False, indent=2).replace(str(staged.project),str(destination)))

def populate_selections(a):
    motions=getattr(a,'motions',None);style=getattr(a,'style',None)
    if not motions and not style:return None
    from studio import motion_export_library,art_apply
    skill=Path(__file__).resolve().parents[1];result={}
    if motions:
        if a.engine != 'remotion':
            raise ValueError('动效为 React 组件，仅 Remotion 可用；请用 --engine remotion 重建工程')
        keys=list(dict.fromkeys(key for word in motions for key in word.split(',')))
        production=json.loads((a.project/'production.json').read_text())
        if a.scaffold!='production':raise ValueError('--motions requires production scaffold; engine-smoke is a separate labelled diagnostic')
        from studio import motion_resolve
        selected=[motion_resolve(key) for key in keys]
        result['motions']=motion_export_library(a.project/'src/motions',keys,public_out=a.project/'public',full_library=getattr(a,'full_motion_library',False))
        keys=result['motions']['ids']
        # Candidates do not define the film's shots or consume native demo time.
        # Bind actual calls/windows while implementing the authored shot plan.
        result['motions']['candidates']=[dict(id=row['id'],sourceDurationFrames=row['sourceDurationFrames'],sourceFps=30) for row in selected]
        result['motions']['next']='Exported candidates only. Keep the authored shot plan; call the chosen source components or content adapters with real objects and event windows. Exporting is not adoption. Source duration describes the full demo, not a mandatory slot in the film.'
        pkg=json.loads((a.project/'package.json').read_text());extra={k:v for k,v in result['motions']['requiredPackages'].items() if k not in pkg['dependencies']}
        if extra:
            import subprocess
            pkg['dependencies'].update(extra);save(a.project/'package.json',pkg)
            install=subprocess.run(['npm','install','--package-lock-only','--ignore-scripts','--no-audit','--no-fund'],cwd=a.project,capture_output=True,text=True)
            if install.returncode:raise ValueError('Cannot lock selected motion dependencies: '+install.stderr)
        save(a.project/'production.json',production)
    if style:
        art_apply(style,a.project);result['artKit']=style
    return result

def check_html_scaffold(root):
    """Reject an incomplete HTML starter before publishing the staged directory."""
    pkg = json.loads((root / 'package.json').read_text(encoding='utf-8'))
    lock = json.loads((root / 'package-lock.json').read_text(encoding='utf-8'))
    locked = lock.get('packages', {}).get('')
    if not isinstance(locked, dict):
        raise ValueError('HTML starter needs a package-lock.json with root dependencies')
    for kind in ('dependencies', 'devDependencies', 'optionalDependencies'):
        if pkg.get(kind, {}) != locked.get(kind, {}):
            raise ValueError(f'HTML starter package-lock.json differs from package.json {kind}')
    if pkg.get('scripts', {}).get('render') != 'node render.mjs' or not (root / 'render.mjs').is_file():
        raise ValueError('HTML starter needs the shared render entry')

def _populate_project(a):
    a.title = a.title or a.project.name
    cfg = dict(engine=a.engine, mode=a.mode, width=a.width, height=a.height, fps=a.fps, duration=a.duration, entry='src/index.tsx' if a.engine == 'remotion' else 'index.html', title=a.title, timeline='timeline.json', route=a.route, seed=731, assets='assets.json', silent=False, creationKind=a.scaffold)
    if a.scaffold == 'production':
        cfg['program'] = 'src/shots.tsx' if a.engine == 'remotion' else 'shots.js'
    elif a.scaffold == 'engine-smoke' and a.engine in ('canvas', 'remotion'):
        cfg['theme'] = dict(bg='#f4f1e9', ink='#243c40', accent='#b95232', muted='#61716c', line='#bac4ba', panel='#e4e9df', captionBg='rgba(244,241,233,.94)')
    if a.engine in ('canvas', 'three'):
        cfg['canvasSelector'] = '#frame'
        cfg['capture'] = 'canvas'
    elif a.engine == 'html':
        cfg['frameSelector'] = '#frame'
        cfg['htmlRaster'] = 'cpu'
    else:
        cfg['composition'] = 'Main'
    frames = check_config(cfg)
    cfg['duration'] = frames / a.fps
    if a.project.exists():
        raise ValueError(f'destination already exists: {a.project}')
    skill = Path(__file__).resolve().parents[1]
    a.project.mkdir(parents=True)
    assets_materialize_starter(skill, a.engine, a.project, a.scaffold)
    if a.engine == 'canvas':
        assets_copy_project_file(skill / 'assets/starters/common/shots.js', a.project / 'shots.js')
    modules = ['shared/time/timing.js', 'shared/choreography/shot-program.js', 'shared/type/typography.js', 'shared/audio/audio.js']
    if a.engine in ('canvas', 'remotion'):
        modules.append('shared/time/timing.js')
    if a.engine == 'remotion':
        modules.extend(['shared/transitions/scene-transition.js','shared/type/caption-layout.js'])
    if a.engine in ('html','three'):
        modules.append('shared/type/caption-layer.js')
    if a.engine == 'canvas':
        modules.append('shared/drawing/drawing.js')
        modules.append('shared/images/image-composition.js')
    modules.extend(getattr(a, 'modules', None) or ())
    assets_copy_render_tools(skill, a.project, modules)
    duration = cfg['duration']
    timeline = dict(duration=duration, fps=a.fps, scenes=[], captions=[], events=[])
    if a.scaffold == 'engine-smoke':
        candidate = frames // 2 / a.fps
        split = candidate if frames >= 4 and duration - candidate - 1 / a.fps >= 0.85 else duration
        flow = dict(id='flow', start=0, end=split, preset='graph', title=a.title, labels=['输入', '变化', '结果'])
        if frames == 1:
            flow['preset'] = 'none'
        else:
            last_visible = (math.ceil(split * a.fps - 1e-09) - 1) / a.fps
            flow['presetTiming'] = dict(duration=last_visible * 0.14, stagger=last_visible * 0.24, travelDuration=last_visible * 0.78)
        scenes = [flow]
        if split < duration:
            scenes.append(dict(id='title', start=split, end=duration, preset='title', headline='用镜头讲清一件事', subtitle='代码 · 素材 · 时间线'))
        timeline.update(scenes=scenes, captions=[dict(id='caption-1', start=0 if frames == 1 else duration * 0.1, end=duration if frames == 1 else duration * 0.42, text='用镜头变化表达信息')])
    # Author once here; shot code consumes these project-owned decisions directly.
    # Engineering defaults only; creative decisions are empty, explicit contracts.
    production = dict(title=a.title, purpose='creative-video', route=cfg['route'], engine=a.engine, audience='', message='', aspectRatio=f'{a.width}:{a.height}', sourceFacts=[], creative={}, objects=[], segments=[], shots=[], design=dict(fonts=[], palette=[], grid='', motionRules=[], space={}, materials={}, lighting={}, typography={}, camera={}, sound={}, ending={}), imageJobs=[])
    production['schemaVersion'] = 2
    production['creative'] = dict(concept='',heroMoment=dict(shotId='',startFrame=None,endFrame=None,why=''),hooks=[],motionGrammar=[])
    production['design'].update(motionRules=[],dominantElement='',compositionDecision='',motionReason='',typography=dict(character='',weightContrast=''),materials=dict(texture=''))
    if a.scaffold == 'production':
        frames = math.floor(a.duration * a.fps + 0.5)
        cfg['duration'] = frames / a.fps
        timeline = dict(duration=cfg['duration'], fps=cfg['fps'], scenes=[], captions=[], events=[])
        production['shots'] = [dict(id='main', startFrame=0, endFrame=frames, renderer='main', status='draft', purpose='Describe the visible development of this shot', objectIds=['hero'], segmentId='', eventIds=[], mainAction='', rhythmRole='', holdReason='', staging=dict(constructionId='',category='',ambientLayer=dict(type='',params={}),entranceTemplate=''))]
    save(a.project / 'video.json', cfg)
    save(a.project / 'public' / 'timeline.json', timeline)
    save(a.project / 'public' / 'assets.json', {'assets': []})
    save(a.project / 'production.json', production)
    analysis_dir = a.project / 'analysis'
    analysis_dir.mkdir(parents=True, exist_ok=True)

def check_words(words, start, end):
    last = start
    for word in words:
        (ws, we) = (word.get('start'), word.get('end'))
        if not all((is_num(v) for v in (ws, we))) or not start <= ws < we <= end or ws < last:
            raise ValueError('word times must be ordered and lie within their caption')
        if not isinstance(word.get('text'), str):
            raise ValueError('word text must be a string')
        last = ws


def needs_word_gap(prev, cur):
    """Complete word tokens only; mirror typography.js needsWordGap, not RTL layout."""
    left = re.sub('[.,!?;:)\\]”’]+$', '', prev)
    if not left or not cur or left[-1].isspace() or cur[0].isspace():
        return False
    if unicodedata.category(left[-1])[0] not in 'LNM' or unicodedata.category(cur[0])[0] not in 'LN':
        return False
    base = left
    while base and unicodedata.category(base[-1])[0] == 'M':
        base = base[:-1]
    boundary = base[-1:] + cur[:1]
    return not any((any((script in unicodedata.name(char, '') for script in ('CJK', 'IDEOGRAPH', 'HIRAGANA', 'KATAKANA'))) for char in boundary))

def join_word_texts(parts):
    """Join complete word tokens; preserve supplied whitespace and unspaced CJK."""
    if not parts:
        return ''
    out = parts[0]
    for (prev, cur) in zip(parts, parts[1:]):
        gap = ' ' if needs_word_gap(prev, cur) else ''
        out += gap + cur
    return out

def import_words(data, duration):
    if not is_num(duration) or duration <= 0:
        raise ValueError('duration must be positive and finite')
    segments = data.get('segments') if isinstance(data, dict) else None
    if segments is None:
        segments = [dict(words=data.get('words', []) if isinstance(data, dict) else data)]
    captions = []
    for (i, segment) in enumerate(segments):
        words = [dict(start=w['start'], end=w['end'], text=w.get('text', w.get('word', ''))) for w in segment.get('words', [])]
        if not words:
            raise ValueError('each segment needs real word timestamps')
        (start, end) = (words[0]['start'], max((w['end'] for w in words)))
        check_words(words, start, end)
        default_text = segment.get('text') or join_word_texts([w['text'] for w in words])
        captions.append(dict(id=f'words-{i + 1:04}', start=start, end=end, text=default_text, words=words))
    if not captions:
        raise ValueError('no word timestamps')
    check_intervals(captions, duration, 'captions')
    return dict(duration=duration, captions=captions)

def parse_lrc(text, duration):
    if not is_num(duration) or duration <= 0:
        raise ValueError('duration must be positive and finite')
    offsets = re.findall('\\[offset:([+-]?\\d+)\\]', text, flags=re.I)
    offset = int(offsets[-1]) / 1000 if offsets else 0
    rows = []
    tag = re.compile('\\[(\\d+):(\\d{2}(?:\\.\\d+)?)\\]')
    for (line_no, line) in enumerate(text.splitlines(), 1):
        matches = list(tag.finditer(line))
        if not matches:
            continue
        if re.search('<\\d+:\\d', line):
            raise ValueError(f'line {line_no}: enhanced LRC needs word-level parsing')
        lyric = tag.sub('', line).strip()
        for match in matches:
            second = float(match[2])
            if second >= 60:
                raise ValueError(f'line {line_no}: seconds must be < 60')
            start = int(match[1]) * 60 + second + offset
            if not 0 <= start < duration:
                raise ValueError(f'line {line_no}: timestamp outside [0, duration)')
            rows.append(dict(start=start, text=lyric, sourceLine=line_no))
    if not rows:
        raise ValueError('no line timestamps found')
    rows.sort(key=lambda row: row['start'])
    times = sorted(set((row['start'] for row in rows)))
    next_time = dict(zip(times, times[1:] + [duration]))
    for (i, row) in enumerate(rows):
        row.update(id=f'lyric-{i + 1:04d}', end=next_time[row['start']], timing='line')
    return dict(duration=duration, offsetSeconds=offset, captions=rows)
YRC_HDR = re.compile('^\\[(\\d+),(\\d+)\\]')
YRC_TOK = re.compile('\\((\\d+),(\\d+),\\d+\\)')

def parse_yrc(text, duration):
    """Parse NetEase word-by-word YRC into captions with per-word timestamps.
    Line header '[startMs,durMs]'; each word '(startMs,durMs,0)' then text."""
    if not is_num(duration) or duration <= 0:
        raise ValueError('duration must be positive and finite')
    rows = []
    for raw in text.splitlines():
        hm = YRC_HDR.match(raw)
        if not hm:
            continue
        line_start = int(hm.group(1)) / 1000
        line_end = line_start + int(hm.group(2)) / 1000
        marks = [(m.start(), int(m.group(1)), int(m.group(2))) for m in YRC_TOK.finditer(raw)]
        words = []
        for (i, (pos, s, d)) in enumerate(marks):
            ts = pos + raw[pos:].index(')') + 1
            te = marks[i + 1][0] if i + 1 < len(marks) else len(raw)
            words.append(dict(start=s / 1000, end=(s + d) / 1000, text=raw[ts:te]))
        full = join_word_texts([w['text'] for w in words]).strip()
        if not words or not full:
            continue
        try:
            check_words(words, line_start, line_end)
        except ValueError as exc:
            raise ValueError(f'YRC line at {line_start}s: {exc}; source timings were not changed') from exc
        rows.append(dict(start=line_start, end=line_end, text=full, words=words))
    if not rows:
        raise ValueError('no YRC timed text found')
    for (i, row) in enumerate(rows):
        row.update(id=f'yrc-{i + 1:04d}', timing='word')
    check_intervals(rows, duration, 'captions')
    return dict(duration=duration, captions=rows)


def load_beats(path):
    """Read plain beats or audio/timeline JSON; normalize supported energy curves."""
    data = json.loads(path.read_text(encoding='utf-8'))
    if isinstance(data, list):
        (beats, raw_energy, bpm) = (data, [], None)
    elif isinstance(data, dict):
        tempo = data.get('tempo') or {}
        if not isinstance(tempo, dict):
            raise ValueError('tempo must be an object')
        bpm = data.get('bpm', tempo.get('bpm'))
        raw_energy = data.get('energy', []) or []
        beats = data.get('beats', [])
        if isinstance(beats, dict):
            beats = beats.get('times', [])
    else:
        raise ValueError('beat input must be a list or object')
    if not isinstance(beats, list) or not beats or (not all((is_num(x) and x >= 0 for x in beats))):
        raise ValueError('a nonempty list of finite nonnegative beats is required')
    if bpm is not None and (not is_num(bpm) or bpm <= 0):
        raise ValueError('bpm must be positive and finite')
    if not isinstance(raw_energy, list):
        raise ValueError('energy must be a point list')
    (points, measured) = ([], False)
    for point in raw_energy:
        if not isinstance(point, dict):
            raise ValueError('energy points must be objects')
        t = point.get('t', point.get('time'))
        if 'v' in point:
            value = point['v']
            if not is_num(value) or not 0 <= value <= 1:
                raise ValueError('energy.v must lie in 0..1')
        elif 'rms' in point:
            (value, measured) = (point['rms'], True)
        elif 'db' in point:
            if not is_num(point['db']):
                raise ValueError('energy.db must be finite')
            (value, measured) = (10 ** (min(0, point['db']) / 20), True)
        else:
            raise ValueError('energy points need v, rms or db')
        if not is_num(t) or t < 0 or (not is_num(value)) or (value < 0):
            raise ValueError('energy points require finite nonnegative time/value')
        points.append((t, value))
    if points and measured:
        peak = max((v for (_, v) in points))
        points = [(t, v / peak if peak else 0) for (t, v) in points]
    energy = [dict(t=t, v=v) for (t, v) in sorted(dict(points).items())]
    return (sorted(set(beats)), energy, bpm)

def subdivide_grid(beats, subdiv):
    """Positive integer subdivisions or reciprocal integer beat groups."""
    if not is_num(subdiv) or subdiv <= 0:
        raise ValueError('subdiv must be positive and finite')
    steps = subdiv if subdiv >= 1 else 1 / subdiv
    n = round(steps)
    if abs(steps - n) > 1e-08:
        raise ValueError('subdiv must be an integer or its reciprocal, e.g. 2 or .5')
    if subdiv <= 1:
        return beats[::n]
    out = []
    for (i, b) in enumerate(beats):
        out.append(b)
        if i + 1 < len(beats):
            out.extend((b + (beats[i + 1] - b) * k / n for k in range(1, n)))
    return sorted(set(out))

def energy_at(energy, t):
    if not energy:
        return None
    if t <= energy[0]['t']:
        return energy[0]['v']
    for (left, right) in zip(energy, energy[1:]):
        if left['t'] <= t <= right['t']:
            k = (t - left['t']) / (right['t'] - left['t'])
            return left['v'] + (right['v'] - left['v']) * k
    return energy[-1]['v']

def cuts(a):
    """Offer beat markers by default; authored content windows can constrain a candidate edit."""
    from bisect import bisect_left, bisect_right
    if not is_num(a.duration) or a.duration <= 0:
        raise ValueError('duration must be positive and finite')
    if (a.min_len is not None or a.max_gap is not None) and (not a.windows):
        raise ValueError('min-len/max-gap require authored --windows; candidates alone do not define shot lengths')
    minimum = a.min_len if a.min_len is not None else 0
    if a.min_len is not None and (not is_num(minimum) or minimum <= 0 or minimum > a.duration):
        raise ValueError('min-len must be positive and no longer than duration')
    if a.max_gap is not None and (not is_num(a.max_gap) or a.max_gap <= 0 or a.max_gap < minimum):
        raise ValueError('max-gap must be positive, finite and at least min-len')
    fps = a.fps
    if fps is not None:
        if not is_num(fps) or fps <= 0 or abs(a.duration * fps - round(a.duration * fps)) > 1e-06:
            raise ValueError('fps must be positive and duration must contain an integer number of frames')
    (beats, energy, bpm) = load_beats(a.input)
    grid = [b for b in subdivide_grid(beats, a.subdiv) if 0 < b < a.duration]
    if fps:
        grid = [math.floor(b * fps + 0.5) / fps for b in grid]
    nodes = sorted(set([0.0, a.duration] + [b for b in grid if 0 < b < a.duration]))
    base = dict(duration=a.duration, candidateCuts=[dict(time=t, energy=energy_at(energy, t)) for t in nodes], beats=[b for b in beats if b < a.duration], role='beat-candidates')
    if bpm is not None:
        base['bpm'] = bpm
    if not a.windows:
        save(a.out, base)
        print(json.dumps(dict(ok=True, candidates=len(nodes), role=base['role'], out=str(a.out))))
        return
    if a.windows:
        windows = json.loads(a.windows.read_text(encoding='utf-8'))
        if not isinstance(windows, list) or not windows:
            raise ValueError('windows must be a non-empty list of content windows')
        ids = set()
        for w in windows:
            if not isinstance(w, dict) or not isinstance(w.get('id'), str) or (not w['id']) or (w['id'] in ids):
                raise ValueError('each content window needs a unique non-empty id')
            ids.add(w['id'])
            vals = [w.get(k) for k in ('minDuration', 'idealDuration', 'maxDuration')]
            if any((not is_num(v) or v <= 0 for v in vals)) or not vals[0] <= vals[1] <= vals[2]:
                raise ValueError('window durations must be positive: min <= ideal <= max')
        costs = {0: (0.0, [])}
        for w in windows:
            nxt = {}
            for (i, (cost, path)) in costs.items():
                low = max(w['minDuration'], minimum)
                high = min(w['maxDuration'], a.max_gap or a.duration)
                lo = max(i + 1, bisect_left(nodes, nodes[i] + low - 1e-09))
                hi = bisect_right(nodes, nodes[i] + high + 1e-09)
                for j in range(lo, hi):
                    length = nodes[j] - nodes[i]
                    score = cost + ((length - w['idealDuration']) / w['idealDuration']) ** 2
                    if j not in nxt or score < nxt[j][0]:
                        nxt[j] = (score, path + [j])
            costs = nxt
        if len(nodes) - 1 not in costs:
            raise ValueError('content windows and beat grid cannot cover duration; revise content/constraints, not automatic slow motion')
        bounds = [0.0] + [nodes[i] for i in costs[len(nodes) - 1][1]]
        ids = [w['id'] for w in windows]
        base['role'] = 'content-aligned-candidate'
    base['scenes'] = [dict(id=id, start=round(start, 9), end=round(end, 9), preset='none') for (id, start, end) in zip(ids, bounds, bounds[1:])]
    save(a.out, base)
    print(json.dumps(dict(ok=True, role=base['role'], shots=len(ids), out=str(a.out))))






def migrate_project(project, dry_run=False):
    """Upgrade metadata only; preserve authored choices, code, assets and times."""
    import datetime
    import zipfile
    root = Path(project).resolve()
    original, documents, changes = {}, {}, []
    def load(relative):
        target = (root / relative).resolve()
        if root not in target.parents:
            raise ValueError('Migration path escapes project: ' + relative)
        raw = target.read_bytes()
        value = json.loads(raw.decode('utf-8'))
        if not isinstance(value, dict):
            raise ValueError(relative + ' must contain a JSON object')
        original[relative], documents[relative] = raw, value
        return value
    def defaults(parent, values, prefix):
        for key, value in values.items():
            if key not in parent:
                parent[key] = copy.deepcopy(value)
                changes.append(prefix + '.' + key)
    def mapping(parent, key, prefix):
        defaults(parent, {key: {}}, prefix)
        if not isinstance(parent[key], dict):
            raise ValueError(prefix + '.' + key + ' must be an object; resolve this existing value before migration')
        return parent[key]
    cfg, prod = load('video.json'), load('production.json')
    version = prod.get('schemaVersion')
    if version is not None and (type(version) is not int or version not in (0, 1, 2)):
        raise ValueError('Unsupported schemaVersion; refusing to downgrade or guess: ' + str(version))
    defaults(cfg, {'creationKind': 'production'}, 'video')
    if cfg['creationKind'] not in ('production', 'engine-smoke'):
        raise ValueError('Unknown existing creationKind; resolve it before migration')
    if cfg['creationKind'] == 'production' and 'program' not in cfg:
        program = 'src/shots.tsx' if cfg.get('engine') == 'remotion' else 'shots.js'
        if (root / program).is_file():
            defaults(cfg, {'program': program}, 'video')
    creative = mapping(prod, 'creative', 'production')
    defaults(creative, {'concept': '', 'hooks': [], 'motionGrammar': [],
                       'heroMoment': {'shotId': '', 'startFrame': None, 'endFrame': None, 'why': ''}}, 'production.creative')
    design = mapping(prod, 'design', 'production')
    defaults(design, {'motionRules': [], 'dominantElement': '', 'compositionDecision': '', 'motionReason': '',
                      'palette': [], 'typography': {}, 'materials': {}}, 'production.design')
    shots = prod.get('shots', [])
    if not isinstance(shots, list):
        raise ValueError('production.shots must be an array; migration does not rewrite existing shots')
    for i, shot in enumerate(shots):
        prefix = f'production.shots[{i}]'
        if not isinstance(shot, dict):
            raise ValueError(prefix + ' must be an object')
        if version != 2 and cfg['creationKind'] == 'production' and shot.get('status') != 'draft':
            shot['status'] = 'draft'
            changes.append(prefix + '.status')
        defaults(shot, {'mainAction': '', 'rhythmRole': '', 'holdReason': ''}, prefix)
        staging = mapping(shot, 'staging', prefix)
        defaults(staging, {'constructionId': '', 'category': '', 'ambientLayer': {'type': '', 'params': {}},
                           'entranceTemplate': ''}, prefix + '.staging')
    timeline_name = cfg.get('timeline', 'timeline.json')
    if not isinstance(timeline_name, str) or not timeline_name:
        raise ValueError('video.timeline must be a project-relative filename')
    timeline_path = 'public/' + timeline_name
    timeline = load(timeline_path)
    # Derive only mechanical timing metadata. Never rescale or invent events/shots.
    defaults(timeline, {'fps': cfg.get('fps'), 'duration': cfg.get('duration'), 'events': []}, 'timeline')
    if version != 2:
        prod['schemaVersion'] = 2
        changes.append('production.schemaVersion')
    changed = {name: data for name, data in documents.items()
               if data != json.loads(original[name].decode('utf-8'))}
    result = dict(project=str(root), fromSchema=version, toSchema=2, dryRun=dry_run,
                  changedFiles=list(changed), changedFields=changes, backup=None,
                  note='Metadata migration only. Legacy production shots reset to draft; v2 status is preserved. Code, assets and event timing are unchanged; no readiness or quality check is performed.')
    if dry_run:
        return result
    if changed:
        backup_dir = root / '.migration-backups'
        if backup_dir.is_symlink():
            raise ValueError('Migration backup directory must not be a symlink')
        backup_dir.mkdir(exist_ok=True)
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup = backup_dir / ('before-schema-2-' + stamp + '.zip')
        with zipfile.ZipFile(backup, 'x', zipfile.ZIP_DEFLATED) as archive:
            for name in changed:
                archive.writestr(name, original[name])
        result['backup'] = str(backup)
        def replace(name, raw):
            target = root / name
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
                temporary = Path(stream.name)
                try:
                    stream.write(raw)
                    stream.flush()
                    temporary.chmod(target.stat().st_mode & 0o777)
                except BaseException:
                    temporary.unlink(missing_ok=True)
                    raise
            try:
                temporary.replace(target)
            finally:
                temporary.unlink(missing_ok=True)
        written = []
        try:
            for name, value in changed.items():
                replace(name, (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
                written.append(name)
        except BaseException:
            for name in reversed(written):
                replace(name, original[name])
            raise
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, epilog='Preview: project.py preview --directory PROJECT --port 8000')
    sub = p.add_subparsers(dest='command', required=True)
    m = sub.add_parser('migrate', help='Explicit schema v0/v1 -> v2 metadata migration; backup first, preserve authored data')
    m.add_argument('--project', type=Path, required=True)
    m.add_argument('--dry-run', action='store_true', help='List changes without writing or creating a backup')
    n = sub.add_parser('new', help='copy a rendering template')
    n.add_argument('project', type=Path)
    n.add_argument('--preset',choices=PRESETS,help='Engineering assembly only; all creative choices stay empty')
    n.add_argument('--engine', choices=ENGINES, help='choose the renderer for this film; no artistic default')
    n.add_argument('--scaffold', choices=('production', 'engine-smoke'), default='production', help='production binds actual shot functions; engine-smoke is a labelled template test')
    n.add_argument('--route', choices=ROUTES, required=True, help='choose the asset route independently of mode')
    n.add_argument('--mode', choices=('coding', 'ai-coding'), default='coding')
    n.add_argument('--width', type=int, default=1920)
    n.add_argument('--height', type=int, default=1080)
    n.add_argument('--fps', type=float, default=30)
    n.add_argument('--duration', type=float, required=True, help='chosen from user timing or actual content capacity; no default padding length')
    n.add_argument('--modules', nargs='+', help='Copy additional assets-relative shared/ JS/CSS modules and dependencies during creation')
    n.add_argument('--motions', nargs='+', help='Export candidate React motion IDs without auto-playing demos or changing shot boundaries; Remotion only')
    n.add_argument('--style', help='Bind selected style; eight code kits provide parameters, other styles require authored parameters')
    n.add_argument('--full-motion-library', action='store_true', help='With --motions, also keep the complete library files')
    n.add_argument('--title', help='project label; omitted uses the directory name, never a film message')
    r = sub.add_parser('assets', help='add selected shared/ modules and their dependencies; preserve project edits')
    r.add_argument('project', type=Path)
    r.add_argument('modules', nargs='+', help='asset-relative JS/CSS paths, e.g. shared/drawing/drawing.js')
    l = sub.add_parser('lyrics', help='convert ordinary LRC line timestamps')
    l.add_argument('input', type=Path)
    l.add_argument('--duration', type=float, required=True)
    l.add_argument('--out', type=Path, required=True)
    w = sub.add_parser('words', help='import aligned word JSON without estimating times')
    w.add_argument('input', type=Path)
    w.add_argument('--duration', type=float, required=True)
    w.add_argument('--out', type=Path, required=True)
    y = sub.add_parser('yrc', help='parse NetEase word-by-word YRC text')
    y.add_argument('input', type=Path)
    y.add_argument('--duration', type=float, required=True)
    y.add_argument('--out', type=Path, required=True)
    c = sub.add_parser('cuts', help='offer beat candidates; optionally align authored content windows')
    c.add_argument('input', type=Path, help='audio-analysis JSON or a beats list')
    c.add_argument('--duration', type=float, required=True)
    c.add_argument('--subdiv', type=float, default=1.0, help='1 every beat, 2 half-beats, .5 every 2nd beat')
    c.add_argument('--min-len', type=float, help='optional lower bound for authored content windows')
    c.add_argument('--fps', type=float, help='quantize cuts to output frames; duration must be frame-aligned')
    c.add_argument('--max-gap', type=float, default=None, help='optional upper bound for authored content windows')
    c.add_argument('--windows', type=Path, help='JSON list: id, minDuration, idealDuration, maxDuration')
    c.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    try:
        if a.command == 'new':
            new_project(a)
        elif a.command == 'migrate':
            print(json.dumps(migrate_project(a.project, a.dry_run), ensure_ascii=False, indent=2))
        elif a.command == 'assets':
            if not (a.project / 'video.json').is_file():
                raise ValueError('Expected an existing video project: ' + str(a.project))
            files = assets_copy_runtime_assets(Path(__file__).resolve().parents[1], a.project, a.modules)
            print(json.dumps({'project': str(a.project.resolve()), 'files': files}, ensure_ascii=False))
        elif a.command == 'words':
            save(a.out, import_words(json.loads(a.input.read_text(encoding='utf-8')), a.duration))
            print(f'Saved aligned captions: {a.out}')
        elif a.command == 'yrc':
            save(a.out, parse_yrc(a.input.read_text(encoding='utf-8-sig'), a.duration))
            print(f'Saved word captions: {a.out}')
        elif a.command == 'cuts':
            cuts(a)
        else:
            save(a.out, parse_lrc(a.input.read_text(encoding='utf-8-sig'), a.duration))
            print(f'Saved line cues: {a.out}')
    except (ValueError, KeyError, TypeError, OSError) as e:
        p.error(str(e))


# Local preview service and embedded page.
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
PREVIEW_HTML = '<!doctype html><meta charset="utf-8"><title>Frame Preview</title>\n<style>body{margin:0;background:#181818;color:white;font:14px sans-serif}header{padding:12px}iframe{width:100vw;height:85vh;border:0}input{width:55vw}#status{padding-left:12px}</style>\n<header>FRAME PREVIEW <input id="seek" type="range" min="0" value="0"><output id="time"></output> <button id="play">Play / Pause</button><span id="status"></span></header><iframe id="film"></iframe>\n<script type="module">\nconst cfg=await fetch(\'./video.json\').then(r=>r.json());\nif(cfg.engine===\'remotion\'){document.body.textContent=\'Use npx remotion studio src/index.tsx for this project.\';throw new Error(\'Use Remotion Studio\')}\nconst film=document.querySelector(\'#film\'),seek=document.querySelector(\'#seek\'),label=document.querySelector(\'#time\'),status=document.querySelector(\'#status\');\nconst duration=Math.round(cfg.duration*cfg.fps)/cfg.fps;\nseek.max=duration-1/cfg.fps;seek.step=1/cfg.fps;seek.value=0;film.src=\'./\'+cfg.entry;\nconst audio=cfg.audio?new Audio(\'./public/\'+cfg.audio):null;\nif(audio){audio.preload=\'auto\';audio.addEventListener(\'error\',()=>{status.textContent=\'Audio unavailable; check final mix path\';pause();});}\nlet busy=false,playing=false,origin=0,startAt=0,pending=null;\nfunction pause(){playing=false;if(audio)audio.pause();}\nasync function show(t){\n  const w=film.contentWindow;if(!w.__ready)return;\n  pending=Math.floor(Math.min(duration-1/cfg.fps,Math.max(0,t))*cfg.fps+1e-7)/cfg.fps;\n  if(busy)return;\n  busy=true;\n  try{\n    while(pending!==null){\n      const q=pending;pending=null;await w.render(q);\n      if(pending===null){seek.value=q;label.value=q.toFixed(3)+\' s\';}\n    }\n  }catch(e){pause();pending=null;status.textContent=e.message;}\n  finally{busy=false;}\n}\nseek.oninput=()=>{pause();if(audio)audio.currentTime=+seek.value;show(+seek.value);};\ndocument.querySelector(\'#play\').onclick=async()=>{\n  if(playing){pause();return;}\n  startAt=+seek.value;origin=performance.now();\n  if(audio){audio.currentTime=startAt;try{await audio.play();}catch(e){status.textContent=\'Audio playback failed: \'+e.message;return;}}\n  playing=true;status.textContent=\'Realtime preview\';\n};\nfunction tick(now){\n  if(playing){const t=audio?audio.currentTime:startAt+(now-origin)/1000;\n    if(t>=duration||(audio&&audio.ended)){pause();show(Math.min(t,duration-1/cfg.fps));}\n    else if(!busy)show(t);\n  }\n  requestAnimationFrame(tick);\n}\nrequestAnimationFrame(tick);film.onload=()=>show(0);\n</script>\n'

class PreviewHandler(SimpleHTTPRequestHandler):

    def send_head(self):
        self.remaining = None
        if self.path.split('?', 1)[0] in ('/', '/preview.html'):
            import io
            data = PREVIEW_HTML.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            return io.BytesIO(data)
        path = Path(self.translate_path(self.path))
        try:
            path.resolve().relative_to(Path(self.directory).resolve())
        except ValueError:
            self.send_error(403)
            return None
        header = self.headers.get('Range')
        if not header or not path.is_file():
            return super().send_head()
        size = path.stat().st_size
        match = re.fullmatch('bytes=(\\d*)-(\\d*)', header)
        start = end = None
        if match and any(match.groups()):
            (left, right) = match.groups()
            if left:
                start = int(left)
                end = min(int(right), size - 1) if right else size - 1
            elif int(right):
                start = max(0, size - int(right))
                end = size - 1
        if start is None or not 0 <= start <= end < size:
            self.send_response(416)
            self.send_header('Content-Range', f'bytes */{size}')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return None
        try:
            handle = path.open('rb')
            handle.seek(start)
        except OSError:
            self.send_error(404)
            return None
        self.send_response(206)
        self.send_header('Content-Type', self.guess_type(str(path)))
        self.send_header('Content-Length', str(end - start + 1))
        self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Last-Modified', self.date_time_string(path.stat().st_mtime))
        self.end_headers()
        self.remaining = end - start + 1
        return handle

    def end_headers(self):
        self.send_header('Accept-Ranges', 'bytes')
        super().end_headers()

    def copyfile(self, source, outputfile):
        if self.remaining is None:
            return super().copyfile(source, outputfile)
        while self.remaining:
            chunk = source.read(min(65536, self.remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            self.remaining -= len(chunk)

def preview_main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', default='.')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), partial(PreviewHandler, directory=str(Path(args.directory).resolve())))
    print(f'Preview: http://127.0.0.1:{args.port}/ (local only)', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == '__main__':
    if len(sys.argv)>1 and sys.argv[1]=='preview':
        del sys.argv[1];preview_main()
    else:
        raise SystemExit(main())
