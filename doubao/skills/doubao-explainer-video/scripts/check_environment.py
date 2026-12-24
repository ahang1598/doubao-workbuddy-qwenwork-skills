#!/usr/bin/env python3
"""Audit one release/backend, then check environment presence without executing it."""
from __future__ import annotations
import argparse
import ast
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from backend_catalog import BACKENDS, CAPABILITIES
from audit_install import AuditError, audit
from release_manifest import RELEASE_ID


class EnvironmentError(ValueError):
    def __init__(self, code: str, message: str):
        self.code, self.message = code, message
        super().__init__(f'{code}: {message}')


def require(condition, code, message):
    if not condition:
        raise EnvironmentError(code, message)


def read_json(file):
    try:
        return json.loads(file.read_text(encoding='utf-8'))
    except (OSError, ValueError, UnicodeError) as error:
        raise EnvironmentError('PROJECT_METADATA_INVALID', 'Cannot read valid project metadata') from error


def project_capability(backend: str, project: Path | None = None, capability: str | None = None) -> str | None:
    """Read only project provenance to select one optional capability, never its assets."""
    if project is not None:
        marker = Path(project).resolve() / 'backend-project.json'
        if marker.is_file():
            record = read_json(marker)
            require(isinstance(record, dict) and record.get('backend') == backend,
                    'BACKEND_PROJECT_MISMATCH', 'Requested backend disagrees with backend-project.json')
            recorded = record.get('capability')
            require(capability is None or capability == recorded, 'CAPABILITY_PROJECT_MISMATCH',
                    'Explicit capability disagrees with the initialized project')
            capability = recorded
    if capability is not None:
        require(isinstance(capability, str) and capability in CAPABILITIES,
                'CAPABILITY_UNKNOWN', 'Select a capability declared by this release')
        require(CAPABILITIES[capability]['backend'] == backend, 'CAPABILITY_BACKEND_MISMATCH',
                'The selected capability requires its declared backend')
    return capability


def executable(name: str, variable: str = '') -> dict:
    candidate = os.environ.get(variable) if variable else None
    value = (shutil.which(candidate) if candidate else None) or (candidate if candidate and Path(candidate).is_file() and os.access(candidate, os.X_OK) else None)
    if not candidate:
        value = shutil.which(name)
    return {'name': name, 'present': bool(value), 'path': value}


PYTHON_MODULE_PROBE = (
    'import importlib.util,json,sys; '
    'name=sys.argv[1]; '
    'print(json.dumps({"module":name,"present":importlib.util.find_spec(name) is not None,'
    '"interpreter":sys.executable}))'
)


def python_module_presence(module: str, project: Path | None = None) -> dict:
    """Use the renderer's interpreter; find one module without importing it."""
    require(module in {'manim', 'av'}, 'UNSUPPORTED_PYTHON_PROBE', 'Probe only the selected backend module')
    candidate = os.environ.get('PYTHON', sys.executable)
    require(bool(candidate) and not any(ord(char) < 32 for char in candidate),
            'PYTHON_EXECUTABLE_INVALID', 'PYTHON must name one executable, not a command string')
    selected = shutil.which(candidate)
    if selected is None and Path(candidate).is_file() and os.access(candidate, os.X_OK):
        selected = candidate
    require(selected is not None, 'PYTHON_EXECUTABLE_INVALID',
            'PYTHON must name one existing executable; shell arguments and expansion are not accepted')
    # Keep a virtualenv's symlink path: resolving it to the base binary changes
    # sys.prefix and can inspect the wrong environment again.
    selected = str(Path(selected).absolute())
    try:
        result = subprocess.run([selected, '-B', '-c', PYTHON_MODULE_PROBE, module],
                                cwd=str(Path(project).resolve()) if project else None,
                                capture_output=True, text=True, timeout=15, shell=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise EnvironmentError('PYTHON_PROBE_FAILED', 'The selected Python executable could not complete its module-presence check') from error
    require(result.returncode == 0, 'PYTHON_PROBE_FAILED', 'The selected interpreter rejected the module-presence check')
    try:
        observed = json.loads(result.stdout)
    except (ValueError, UnicodeError) as error:
        raise EnvironmentError('PYTHON_PROBE_FAILED', 'The selected interpreter returned no valid module-presence result') from error
    require(isinstance(observed, dict) and observed.get('module') == module
            and type(observed.get('present')) is bool and isinstance(observed.get('interpreter'), str)
            and bool(observed['interpreter']), 'PYTHON_PROBE_FAILED', 'Invalid selected-interpreter result')
    return {'name': f'Python module: {module}', 'present': observed['present'],
            'interpreter': observed['interpreter'], 'requestedInterpreter': selected,
            'probe': 'stdlib-find-spec-only'}


def inspect_project(project: Path, backend: str, source_audit: dict, existing_project: bool) -> tuple[dict, dict]:
    """Check project identity/entrypoints, not equality with editable template scenes."""
    project = Path(project).resolve()
    require(project.is_dir(), 'PROJECT_MISSING', 'The selected project directory does not exist')
    marker = project / 'backend-project.json'
    record = read_json(marker) if marker.is_file() else None
    if record is not None:
        require(isinstance(record, dict) and record.get('backend') == backend,
                'BACKEND_PROJECT_MISMATCH', 'Requested backend disagrees with backend-project.json')
        require(record.get('capability') == source_audit.get('capability'), 'CAPABILITY_PROJECT_MISMATCH',
                'Project capability changed or differs from the audited selection')
        if not existing_project:
            require(record.get('releaseId') == source_audit['releaseId'], 'PROJECT_RELEASE_MISMATCH',
                    'Project was not initialized from this release; explicitly inspect an existing project without migrating it')
            require(record.get('entrySha256') == source_audit['entrySha256']
                    and record.get('manifestSha256') == source_audit['manifestSha256'],
                    'PROJECT_SOURCE_MISMATCH', 'Project provenance differs from this release; use --existing-project for intentional reuse')
    else:
        require(existing_project, 'PROJECT_RECORD_MISSING',
                'Missing project provenance; use --existing-project to inspect a real existing project without migration')

    package, dependencies, entries = {}, {}, []
    if backend != 'manim':
        package_file = project / 'package.json'
        require(package_file.is_file(), 'PROJECT_ENTRY_MISSING', 'Selected Node project needs package.json')
        package = read_json(package_file)
        require(isinstance(package, dict), 'PROJECT_METADATA_INVALID', 'package.json must be an object')
        declared = package.get('codeVideoBackend')
        require(declared is None or declared == backend, 'BACKEND_PROJECT_MISMATCH',
                'Requested backend disagrees with package.json codeVideoBackend')
        for section in ('dependencies', 'devDependencies'):
            values = package.get(section, {})
            require(isinstance(values, dict), 'PROJECT_METADATA_INVALID', 'Project dependency declarations must be objects')
            dependencies.update(values)
        scripts = package.get('scripts', {})
        require(isinstance(scripts, dict) and isinstance(scripts.get('render'), str) and scripts['render'].strip(),
                'PROJECT_ENTRY_MISSING', 'Selected project needs its actual render script')
        required_package = {'remotion': 'remotion', 'p5': 'p5', 'three': 'three', 'native-canvas': '@napi-rs/canvas'}.get(backend)
        if required_package:
            require(required_package in dependencies, 'BACKEND_PROJECT_MISMATCH',
                    f'The selected project does not declare {required_package}')
        if record is None and declared is None and backend != 'remotion':
            require('remotion' not in dependencies, 'BACKEND_PROJECT_MISMATCH',
                    'A Remotion project cannot be relabelled as another backend by --existing-project')
        if backend == 'svg-canvas' and record is None and declared is None:
            require(not set(dependencies) & {'p5', 'three', '@napi-rs/canvas'}, 'BACKEND_PROJECT_MISMATCH',
                    'Existing project dependencies identify another backend; use its real route')
        if backend == 'remotion':
            choices = ('src/index.ts', 'src/index.tsx', 'src/index.js', 'src/index.jsx', 'index.ts', 'index.tsx')
            entries = [name for name in choices if (project / name).is_file()]
            require(bool(entries), 'PROJECT_ENTRY_MISSING', 'No supported existing Remotion entrypoint was found')
        else:
            entries = ['scripts/render.mjs', 'scene.mjs' if backend == 'native-canvas' else 'src/scene.js']
            require(all((project / name).is_file() for name in entries), 'PROJECT_ENTRY_MISSING',
                    'Selected backend render entry or editable scene is missing')
    else:
        entries = ['scene.py']
        require((project / 'scene.py').is_file(), 'PROJECT_ENTRY_MISSING', 'Existing Manim project needs scene.py')
        try:
            tree = ast.parse((project / 'scene.py').read_text(encoding='utf-8'))
        except (OSError, SyntaxError, UnicodeError) as error:
            raise EnvironmentError('PROJECT_ENTRY_INVALID', 'Cannot inspect the Manim scene source') from error
        imports_manim = any((isinstance(node, ast.ImportFrom) and (node.module or '').split('.')[0] == 'manim')
                           or (isinstance(node, ast.Import) and any(name.name.split('.')[0] == 'manim' for name in node.names))
                           for node in ast.walk(tree))
        require(imports_manim, 'BACKEND_PROJECT_MISMATCH', 'The scene does not identify Manim Community')
        if not existing_project:
            require((project / 'scripts/render.py').is_file(), 'PROJECT_ENTRY_MISSING', 'Initialized Manim runner is missing')
        if (project / 'scripts/render.py').is_file():
            entries.append('scripts/render.py')
    capability = source_audit.get('capability')
    if capability is not None:
        item = CAPABILITIES[capability]
        capability_files = (*item['configFiles'], *item['sourceFiles'])
        require(all((project / name).is_file() and (project / name).stat().st_size > 0 for name in capability_files),
                'CAPABILITY_PROJECT_FILES_MISSING', 'Selected capability needs its editable configuration and source modules')
        entries.extend(capability_files)
    return {'project': str(project), 'projectMode': 'legacy-existing' if existing_project else 'release-initialized',
            'backend': backend, 'capability': capability, 'sourceReleaseId': record.get('releaseId') if record else None,
            'entrypoints': entries, 'templateContentCompared': False, 'migrated': False}, dependencies


def check(backend: str, project: Path | None = None, frames_only: bool = False, *,
          existing_project: bool = False, expected_release: str = RELEASE_ID, skill_root: Path | None = None,
          capability: str | None = None) -> dict:
    if backend not in BACKENDS:
        raise EnvironmentError('BACKEND_UNKNOWN', 'Unknown backend')
    if frames_only and backend not in {'svg-canvas', 'p5', 'three', 'native-canvas'}:
        raise EnvironmentError('INVALID_CHECK_MODE', '--frames-only is supported only for frame-producing backends')
    require(not existing_project or project is not None, 'PROJECT_REQUIRED', '--existing-project requires --project')
    capability = project_capability(backend, project, capability)
    source_audit = audit(skill_root or Path(__file__).resolve().parents[1], backend, expected_release, capability=capability)
    identity, dependencies = (inspect_project(project, backend, source_audit, existing_project) if project else (None, {}))
    checks, notes = [], []
    if backend != 'manim':
        checks.extend([executable('node'), executable('npm')])
    if backend in {'svg-canvas', 'remotion', 'p5', 'three'}:
        variable = 'REMOTION_BROWSER_EXECUTABLE' if backend == 'remotion' else 'CODE_VIDEO_BROWSER_EXECUTABLE'
        browser = os.environ.get(variable)
        candidates = [browser] if browser else [shutil.which(n) for n in ('chromium', 'chromium-browser', 'google-chrome', 'chrome')]
        if not browser:
            candidates += ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
        available = next((str(p) for p in candidates if p and Path(p).is_file() and os.access(p, os.X_OK)), None)
        checks.append({'name': 'browser', 'present': bool(available), 'path': available})
        notes.append('Remotion may use its own managed browser cache.' if backend == 'remotion' else 'Browser presence does not verify headless launch or Canvas/WebGL support.')
    if backend == 'manim' or (backend == 'native-canvas' and not frames_only):
        module = 'manim' if backend == 'manim' else 'av'
        checks.append(python_module_presence(module, project))
        checks.append(executable('ffprobe', 'FFPROBE_PATH'))
        notes.append('Python presence is probed through PYTHON when set, otherwise this checker\'s sys.executable; the selected backend module is not imported.')
    if project and backend != 'manim':
        for name in sorted(dependencies):
            require(isinstance(name, str) and name and not any(part in ('.', '..', '') for part in name.split('/'))
                    and not Path(name).is_absolute() and '\\' not in name, 'PROJECT_METADATA_INVALID', 'Invalid dependency name')
            path = Path(project).resolve() / 'node_modules' / name / 'package.json'
            checks.append({'name': f'npm package: {name}', 'present': path.is_file()})
    if backend in {'svg-canvas', 'p5', 'three'}:
        notes.append('Default output is PNG frames. Optional MP4/common composition needs its separate media tools.')
    if backend == 'p5':
        notes.append('p5.brush is checked only if this project explicitly declares it; ordinary p5 does not require it.')
    if backend == 'svg-canvas':
        notes.append('GSAP is checked only if this project explicitly declares it; ordinary SVG/Canvas does not require it.')
    return {'backend': backend, 'capability': capability, 'releaseId': source_audit['releaseId'], 'sourceRoot': source_audit['sourceRoot'],
            'entrySha256': source_audit['entrySha256'], 'manifestSha256': source_audit['manifestSha256'],
            'status': 'presence-check-only', 'allPresent': all(c['present'] for c in checks),
            'dependenciesInstalled': False, 'rendered': False, 'renderVerified': False,
            'projectIdentity': identity, 'sourceAuditStatus': source_audit['status'], 'checks': checks, 'notes': notes}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend', required=True, choices=tuple(BACKENDS))
    parser.add_argument('--capability', choices=tuple(CAPABILITIES))
    parser.add_argument('--project', type=Path)
    parser.add_argument('--frames-only', action='store_true')
    parser.add_argument('--existing-project', action='store_true')
    parser.add_argument('--expected-release', default=RELEASE_ID)
    args = parser.parse_args(argv)
    try:
        report = check(args.backend, args.project, args.frames_only,
                       existing_project=args.existing_project, expected_release=args.expected_release, capability=args.capability)
    except (AuditError, EnvironmentError) as error:
        print(json.dumps({'status': 'failed', 'backend': args.backend, 'rendered': False,
                          'error': {'code': error.code, 'message': error.message}}, ensure_ascii=False, indent=2))
        return 1
    except (ValueError, OSError, UnicodeError):
        print(json.dumps({'status': 'failed', 'error': {'code': 'ENVIRONMENT_CHECK_IO_ERROR',
                          'message': 'Unable to inspect the selected environment'}, 'rendered': False}))
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['allPresent'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
