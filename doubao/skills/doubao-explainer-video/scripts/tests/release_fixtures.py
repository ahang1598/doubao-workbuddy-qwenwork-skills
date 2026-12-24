"""Tiny local release fixtures; no real fonts, renderers, installs or networking."""
from pathlib import Path
import json
import shutil

from backend_catalog import BACKENDS, CAPABILITIES
from release_manifest import RELEASE_ID, SKILL_NAME, generate, required_files, required_approved_files


def make_release(root: Path) -> dict:
    root.mkdir(parents=True, exist_ok=True)
    required = set().union(*(required_files(backend) for backend in BACKENDS))
    required.update(required_approved_files())
    required.update(set().union(*(required_files(item['backend'], capability) for capability, item in CAPABILITIES.items())))
    for relative in required:
        file = root / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text('release fixture\n', encoding='utf-8')
    (root / 'SKILL.md').write_text(f'---\nname: {SKILL_NAME}\ndescription: fixture\n---\nreleaseId: {RELEASE_ID}\n', encoding='utf-8')
    scripts = Path(__file__).resolve().parents[1]
    for name in ('backend_catalog.py', 'release_manifest.py', 'audit_install.py', 'init_backend.py', 'check_environment.py', 'render_quality.py', 'delivery_requirements.py'):
        shutil.copy2(scripts / name, root / 'scripts' / name)
    dependencies = {'remotion': {'remotion': '4.0.532'}, 'p5': {'p5': '1.11.3'},
                    'three': {'three': '0.174.0'}, 'svg-canvas': {'esbuild': '0.25.0'},
                    'native-canvas': {'@napi-rs/canvas': '0.1.68'}}
    for backend, item in BACKENDS.items():
        template = root / item['template']
        (template / 'render-profile.json').write_text(json.dumps({'mode': 'final'}))
        config = {'width': 1920, 'height': 1080, 'fps': 24, 'frames': 48}
        target = 'video-plan.json' if backend == 'remotion' else 'video-config.json'
        (template / target).write_text(json.dumps({'video': config} if backend == 'remotion' else config))
        if backend == 'manim':
            (root / item['template'] / 'scene.py').write_text('from manim import Scene\nclass Demo(Scene):\n    pass\n')
            continue
        package = {'name': 'fixture-' + backend, 'codeVideoBackend': backend,
                   'scripts': {'render': 'node scripts/render.mjs'}, 'dependencies': dependencies[backend]}
        (root / item['template'] / 'package.json').write_text(json.dumps(package))
        (root / item['template'] / 'package-lock.json').write_text(json.dumps({'packages': {'': package}}))
    voice = root / 'assets/voice-profiles/default/reference-doubao.m4a'
    voice.parent.mkdir(parents=True, exist_ok=True)
    voice.write_bytes(b'never read during a selected backend audit')
    (root / 'assets/backends/p5/only-p5.txt').write_text('p5-only fixture')
    for capability, item in CAPABILITIES.items():
        template = root / item['template']
        (template / 'src/scene.js').write_text('// selected capability scene, intentionally different from base\n')
        (template / 'video-config.json').write_text(json.dumps({'width': 1920, 'height': 1080, 'fps': 24, 'frames': 4}))
        for name in item['configFiles']:
            (template / name).write_text(json.dumps({'fixture': capability}))
        if (template / 'src/package.json').exists():
            (template / 'src/package.json').write_text(json.dumps({'type': 'module'}))
    return generate(root)
