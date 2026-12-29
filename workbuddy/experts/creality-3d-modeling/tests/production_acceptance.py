#!/usr/bin/env python3
"""Production acceptance probes for the Creality 3D Modeling WorkBuddy expert.

The script distinguishes static package checks from host/browser/slicer/backend
runtime checks. It never treats a missing application or dependency as a pass.
Slicer execution is opt-in and requires caller-supplied CLI arguments/profile.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _status(status: str, **kwargs) -> dict[str, Any]:
    return {'status': status, **kwargs}


def validate_package(root: Path = ROOT) -> dict[str, Any]:
    """Validate the package layout and local references, not WorkBuddy runtime."""
    checks: dict[str, Any] = {}
    plugin_path = root / '.codebuddy-plugin' / 'plugin.json'
    manifest_path = root / 'manifest.yaml'

    try:
        plugin = json.loads(plugin_path.read_text(encoding='utf-8'))
        checks['plugin_json'] = _status('pass', path=str(plugin_path.relative_to(root)))
    except Exception as exc:
        return _status('fail', checks={'plugin_json': _status('fail', reason=str(exc))})

    manifest_text = manifest_path.read_text(encoding='utf-8') if manifest_path.is_file() else ''
    manifest_match = re.search(r'^version:\s*["\']?([^"\'\s]+)', manifest_text, re.M)
    manifest_version = manifest_match.group(1) if manifest_match else None
    plugin_version = str(plugin.get('version', ''))
    checks['version_consistency'] = _status(
        'pass' if plugin_version and plugin_version == manifest_version else 'fail',
        plugin_version=plugin_version,
        manifest_version=manifest_version,
    )

    required_keys = ('name', 'agents', 'skills', 'expertType', 'agentName', 'displayName', 'avatar')
    missing_keys = [key for key in required_keys if key not in plugin]
    checks['plugin_metadata'] = _status(
        'pass' if not missing_keys else 'fail', missing_keys=missing_keys
    )

    missing_refs = []
    agent_refs = plugin.get('agents', [])
    skill_refs = plugin.get('skills', [])
    if not isinstance(agent_refs, list) or not agent_refs:
        missing_refs.append('agents must be a non-empty list')
        agent_refs = []
    if not isinstance(skill_refs, list) or not skill_refs:
        missing_refs.append('skills must be a non-empty list')
        skill_refs = []

    for ref in agent_refs + skill_refs:
        if not isinstance(ref, str):
            missing_refs.append(f'invalid reference type: {ref!r}')
            continue
        target = (root / ref).resolve()
        if root.resolve() not in target.parents and target != root.resolve():
            missing_refs.append(f'reference escapes package root: {ref}')
        elif not target.exists():
            missing_refs.append(f'missing reference: {ref}')
        elif ref.startswith('./skills/') and not (target / 'SKILL.md').is_file():
            missing_refs.append(f'missing skill entrypoint: {ref}/SKILL.md')
    checks['agent_skill_references'] = _status(
        'pass' if not missing_refs else 'fail', missing=missing_refs,
        agent_count=len(agent_refs), skill_count=len(skill_refs),
    )

    avatar_rel = plugin.get('avatar', '')
    avatar = (root / avatar_rel).resolve() if avatar_rel else None
    avatar_ok = bool(avatar and avatar.is_file())
    avatar_dimensions = None
    if avatar_ok:
        try:
            data = avatar.read_bytes()
            if data[:8] == b'\x89PNG\r\n\x1a\n':
                avatar_dimensions = struct.unpack('>II', data[16:24])
            else:
                avatar_ok = False
        except Exception:
            avatar_ok = False
    checks['avatar'] = _status(
        'pass' if avatar_ok else 'fail',
        path=avatar_rel,
        dimensions=list(avatar_dimensions) if avatar_dimensions else None,
    )

    # Check every skill has parseable front matter and a name matching its folder.
    skill_metadata_errors = []
    for ref in skill_refs:
        if not isinstance(ref, str):
            continue
        skill_dir = root / ref
        skill_file = skill_dir / 'SKILL.md'
        if not skill_file.is_file():
            continue
        text = skill_file.read_text(encoding='utf-8')
        front = re.match(r'^---\s*\n(.*?)\n---\s*\n', text, re.S)
        name_match = re.search(r'^name:\s*(.+?)\s*$', front.group(1), re.M) if front else None
        expected = skill_dir.name
        if not name_match or name_match.group(1).strip(" '\"") != expected:
            skill_metadata_errors.append(f'{ref}: frontmatter name must be {expected!r}')
    checks['skill_metadata'] = _status(
        'pass' if not skill_metadata_errors else 'fail', errors=skill_metadata_errors
    )

    failed = [name for name, result in checks.items() if result['status'] == 'fail']
    return {
        'status': 'fail' if failed else 'pass',
        'checks': checks,
        'failed_checks': failed,
        'scope': 'static_package_validation_only',
    }


def _make_test_model(path: Path) -> None:
    import trimesh
    trimesh.creation.box(extents=(10, 10, 10)).export(path)


def run_browser_smoke(root: Path = ROOT, timeout_seconds: int = 20) -> dict[str, Any]:
    """Open a generated preview in Chromium and check WebGL + actual render."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:
        return _status('unavailable', reason=f'Playwright unavailable: {exc}')

    browser_executable = shutil.which('chromium') or shutil.which('chromium-browser') or shutil.which('google-chrome')
    request_failures: list[str] = []
    page_errors: list[str] = []
    console_errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix='creality-preview-smoke-') as temp_dir:
        temp = Path(temp_dir)
        model = temp / 'smoke.stl'
        preview = temp / 'preview.html'
        try:
            _make_test_model(model)
            generated = subprocess.run(
                [sys.executable, str(root / 'skills/sdf-modeling/scripts/make_preview.py'),
                 str(model), '--out', str(preview)],
                capture_output=True, text=True, timeout=60,
            )
            if generated.returncode != 0 or not preview.is_file():
                return _status('fail', reason='preview generation failed', stderr=generated.stderr[-2000:])
        except Exception as exc:
            return _status('fail', reason=f'could not generate preview fixture: {exc}')

        browser = None
        try:
            html_content = preview.read_text(encoding='utf-8')
            with sync_playwright() as playwright:
                launch_args = [
                    '--no-sandbox', '--disable-dev-shm-usage', '--enable-webgl',
                    '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader',
                    '--use-gl=angle', '--use-angle=swiftshader',
                ]
                launch_options = {'headless': True, 'args': launch_args}
                if browser_executable:
                    launch_options['executable_path'] = browser_executable
                browser = playwright.chromium.launch(**launch_options)
                page = browser.new_page()
                page.on('requestfailed', lambda request: request_failures.append(
                    f'{request.url}: {request.failure}'
                ))
                page.on('pageerror', lambda error: page_errors.append(str(error)))
                page.on('console', lambda message: console_errors.append(message.text)
                        if message.type == 'error' else None)
                page.set_content(html_content, wait_until='domcontentloaded', timeout=timeout_seconds * 1000)
                webgl = page.evaluate('''() => {
                    const canvas = document.createElement('canvas');
                    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
                    return {
                      available: !!gl,
                      version: gl ? gl.getParameter(gl.VERSION) : null,
                      renderer: gl ? gl.getParameter(gl.RENDERER) : null
                    };
                }''')
                cdn_probe = page.evaluate('''async () => {
                    const url = 'https://unpkg.com/three@0.160.0/build/three.module.js';
                    const controller = new AbortController();
                    const timeout = setTimeout(() => controller.abort(), 8000);
                    try {
                      const response = await fetch(url, {mode: 'cors', signal: controller.signal});
                      return {available: response.ok, status: response.status};
                    } catch (error) {
                      return {available: false, reason: String(error)};
                    } finally {
                      clearTimeout(timeout);
                    }
                }''')
                if webgl.get('available'):
                    try:
                        page.wait_for_function(
                            "document.getElementById('load-status')?.hidden === true",
                            timeout=timeout_seconds * 1000,
                        )
                    except Exception:
                        pass
                rendered = page.evaluate(
                    "document.getElementById('load-status')?.hidden === true && document.querySelectorAll('#view canvas').length > 0"
                )
                load_status = page.locator('#load-status').inner_text() if page.locator('#load-status').count() else None
                cdn_failures = [item for item in request_failures if 'unpkg.com' in item]
                if rendered and webgl.get('available'):
                    status = 'pass'
                elif not webgl.get('available'):
                    status = 'blocked'
                elif cdn_failures or not cdn_probe.get('available'):
                    status = 'blocked'
                else:
                    status = 'fail'
                return _status(
                    status,
                    browser_executable=browser_executable or 'playwright-managed chromium',
                    webgl_context=webgl,
                    cdn_probe=cdn_probe,
                    preview_rendered=bool(rendered),
                    load_status=load_status,
                    cdn_failures=cdn_failures[:10],
                    page_errors=page_errors[:10],
                    console_errors=console_errors[:10],
                    request_failures=request_failures[:10],
                    tested_url='generated preview loaded with browser page.set_content',
                )
        except Exception as exc:
            return _status('unavailable', reason=f'Chromium launch/navigation unavailable: {exc}',
                           browser_executable=browser_executable)
        finally:
            if browser is not None:
                try:
                    browser.close()
                except Exception:
                    pass


def discover_slicers() -> dict[str, Any]:
    names = {
        'orcaslicer_cli': ('OrcaSlicer', 'orca-slicer', 'orca-slicer-console'),
        'creality_print_cli': ('CrealityPrint', 'creality-print', 'Creality Print'),
    }
    found = {}
    for key, candidates in names.items():
        found[key] = next((shutil.which(name) for name in candidates if shutil.which(name)), None)
    apps = {}
    if platform.system() == 'Darwin':
        for app_name in ('OrcaSlicer.app', 'Creality Print.app'):
            for base in (Path('/Applications'), Path.home() / 'Applications'):
                candidate = base / app_name
                if candidate.exists():
                    apps[app_name] = str(candidate)
    return {'commands': found, 'mac_apps': apps}


def run_slicer_smoke(cli: str | None, args_json: str | None, timeout_seconds: int = 300) -> dict[str, Any]:
    discovered = discover_slicers()
    if not cli:
        found = any(discovered['commands'].values()) or bool(discovered['mac_apps'])
        return _status(
            'detected_unverified' if found else 'unavailable',
            discovered=discovered,
            reason='Only presence was checked; no slice was run. Supply --slicer-cli and --slicer-args-json for a real G-code smoke test.',
        )

    executable = shutil.which(cli) or (cli if Path(cli).is_file() else None)
    if not executable:
        return _status('fail', reason=f'slicer executable not found: {cli}', discovered=discovered)
    if not args_json:
        return _status('detected_unverified', executable=executable,
                       reason='CLI path supplied, but no explicit slicing arguments/profile were supplied.')
    try:
        args = json.loads(args_json)
        if not isinstance(args, list) or not all(isinstance(item, str) for item in args):
            raise ValueError('slicer args JSON must be an array of strings')
        if '{input}' not in args_json or ('{output_dir}' not in args_json and '{output}' not in args_json):
            raise ValueError('args must include {input} and either {output_dir} or {output}')
    except Exception as exc:
        return _status('fail', executable=executable, reason=f'invalid --slicer-args-json: {exc}')

    with tempfile.TemporaryDirectory(prefix='creality-slicer-smoke-') as temp_dir:
        temp = Path(temp_dir)
        model = temp / 'smoke.stl'
        output_dir = temp / 'out'
        output_dir.mkdir()
        output_file = output_dir / 'smoke.gcode'
        try:
            _make_test_model(model)
            expanded = [
                item.replace('{input}', str(model))
                    .replace('{output_dir}', str(output_dir))
                    .replace('{output}', str(output_file))
                for item in args
            ]
            result = subprocess.run(
                [executable, *expanded], capture_output=True, text=True,
                timeout=timeout_seconds, cwd=temp,
            )
            gcode_files = list(output_dir.rglob('*.gcode')) + list(output_dir.rglob('*.gco'))
            nonempty = [path for path in gcode_files if path.is_file() and path.stat().st_size > 0]
            if result.returncode == 0 and nonempty:
                return _status('pass', executable=executable,
                               generated_files=[str(path.relative_to(temp)) for path in nonempty],
                               stdout=result.stdout[-1500:], stderr=result.stderr[-1500:])
            return _status('fail', executable=executable, returncode=result.returncode,
                           generated_files=[str(path.relative_to(temp)) for path in gcode_files],
                           stdout=result.stdout[-1500:], stderr=result.stderr[-1500:],
                           reason='Slicer did not produce a non-empty G-code file in the isolated output directory.')
        except subprocess.TimeoutExpired as exc:
            return _status('fail', executable=executable, reason=f'slicer timed out after {timeout_seconds}s',
                           stdout=str(exc.stdout or '')[-1000:], stderr=str(exc.stderr or '')[-1000:])
        except Exception as exc:
            return _status('fail', executable=executable, reason=str(exc))


def run_assembly_backend_smoke(root: Path = ROOT) -> dict[str, Any]:
    scripts = root / 'skills' / 'sdf-modeling' / 'scripts'
    sys.path.insert(0, str(scripts))
    try:
        import numpy as np
        import trimesh
        import assembly_validation as assembly
    except Exception as exc:
        return _status('unavailable', reason=f'assembly dependencies unavailable: {exc}')

    results: dict[str, Any] = {}
    a = trimesh.creation.box(extents=(10, 10, 10))
    b = trimesh.creation.box(extents=(10, 10, 10))
    b.apply_translation([5, 0, 0])
    try:
        volume = assembly._intersection_volume(a, b)
        passed = abs(volume - 500.0) <= 1e-3
        results['manifold_intersection'] = _status(
            'pass' if passed else 'fail', actual_volume_mm3=volume,
            expected_volume_mm3=500.0, backend='trimesh/manifold3d',
        )
        if not passed:
            results['manifold_intersection']['reason'] = 'intersection volume differs from analytic result'
    except assembly.BackendUnavailable as exc:
        results['manifold_intersection'] = _status('unavailable', reason=str(exc))
    except Exception as exc:
        results['manifold_intersection'] = _status('fail', reason=str(exc))

    separated = trimesh.creation.box(extents=(10, 10, 10))
    separated.apply_translation([11, 0, 0])
    try:
        clearance = assembly._measure_clearance(a, separated, 5000)
        min_mm = clearance['min_mm']
        passed = 0.8 <= min_mm <= 1.5
        results['rtree_clearance'] = _status(
            'pass' if passed else 'fail', result=clearance,
            expected_minimum_gap_mm=1.0, backend='trimesh/rtree',
        )
        if not passed:
            results['rtree_clearance']['reason'] = 'sampled minimum clearance outside smoke-test tolerance'
    except assembly.BackendUnavailable as exc:
        results['rtree_clearance'] = _status('unavailable', reason=str(exc))
    except Exception as exc:
        results['rtree_clearance'] = _status('fail', reason=str(exc))

    small = trimesh.creation.box(extents=(4, 4, 4))
    try:
        profile = assembly._pullout_profile(
            small, a, np.array([1.0, 0.0, 0.0]), step_mm=1.0, distance_mm=8.0
        )
        first = profile['curve'][0]['intersection_volume_mm3']
        last = profile['curve'][-1]['intersection_volume_mm3']
        passed = first > 0 and last <= 1e-8
        results['pullout_profile'] = _status(
            'pass' if passed else 'fail', first_volume_mm3=first,
            final_volume_mm3=last, samples=len(profile['curve']),
        )
    except assembly.BackendUnavailable as exc:
        results['pullout_profile'] = _status('unavailable', reason=str(exc))
    except Exception as exc:
        results['pullout_profile'] = _status('fail', reason=str(exc))

    states = [item['status'] for item in results.values()]
    if all(state == 'pass' for state in states):
        overall = 'pass'
    elif any(state == 'fail' for state in states):
        overall = 'fail'
    else:
        overall = 'unavailable'
    return {
        'status': overall,
        'checks': results,
        'backend_modules': {
            name: bool(importlib.util.find_spec(name))
            for name in ('manifold3d', 'rtree')
        },
        'scope': 'real_geometry_backend_smoke_not_physical_strength_validation',
    }


def run_acceptance(
    root: Path = ROOT,
    run_browser: bool = True,
    slicer_cli: str | None = None,
    slicer_args_json: str | None = None,
    timeout_seconds: int = 300,
) -> dict[str, Any]:
    package = validate_package(root)
    browser = run_browser_smoke(root) if run_browser else _status('not_run', reason='disabled by caller')
    slicer = run_slicer_smoke(slicer_cli, slicer_args_json, timeout_seconds)
    assembly = run_assembly_backend_smoke(root)
    host = _status(
        'manual_required',
        reason='The WorkBuddy host runtime is not part of this Python process and cannot be certified from package files alone.',
        checklist=[
            'Import this ZIP through the WorkBuddy expert-package installer.',
            'Confirm the expert name, avatar, description, and all four Skills appear.',
            'Start a fresh chat and invoke each Skill through a representative task.',
            'Confirm tool execution uses the installed package paths and produces expected artifacts.',
        ],
    )

    runtime_states = [browser['status'], slicer['status'], assembly['status'], host['status']]
    if package['status'] == 'fail' or 'fail' in runtime_states:
        overall = 'fail'
    elif all(state == 'pass' for state in runtime_states):
        overall = 'pass'
    else:
        overall = 'partial_runtime_validation'

    return {
        'checked_at_utc': datetime.now(timezone.utc).isoformat(),
        'package_version': _read_package_version(root),
        'overall_status': overall,
        'environment': {
            'os': platform.platform(),
            'python': sys.version.split()[0],
            'playwright_available': bool(importlib.util.find_spec('playwright')),
            'chromium_path': shutil.which('chromium') or shutil.which('chromium-browser') or shutil.which('google-chrome'),
        },
        'checks': {
            'static_package': package,
            'workbuddy_host_load': host,
            'browser_webgl_and_preview': browser,
            'slicer': slicer,
            'assembly_geometry_backends': assembly,
        },
        'interpretation': (
            'pass means every automated and host-runtime check passed; '
            'partial_runtime_validation means one or more target-runtime checks are unavailable or require manual execution. '
            'Unavailable/manual_required are never treated as pass.'
        ),
    }


def _read_package_version(root: Path) -> str | None:
    try:
        return json.loads((root / '.codebuddy-plugin/plugin.json').read_text(encoding='utf-8')).get('version')
    except Exception:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default=str(ROOT), help='expert package root')
    parser.add_argument('--out', default=None, help='JSON report path')
    parser.add_argument('--skip-browser', action='store_true', help='skip Playwright/Chromium preview smoke test')
    parser.add_argument('--slicer-cli', default=None, help='explicit slicer executable path')
    parser.add_argument('--slicer-args-json', default=None,
                        help='JSON array of exact CLI args; use {input} and {output_dir} or {output} placeholders')
    parser.add_argument('--timeout', type=int, default=300, help='slicer smoke-test timeout in seconds')
    args = parser.parse_args()

    root = Path(args.root).resolve()
    report = run_acceptance(
        root=root,
        run_browser=not args.skip_browser,
        slicer_cli=args.slicer_cli,
        slicer_args_json=args.slicer_args_json,
        timeout_seconds=args.timeout,
    )
    version = _read_package_version(root) or 'unversioned'
    default_report = root / 'tests' / f'production-acceptance-{version}-final.json'
    output = Path(args.out).resolve() if args.out else default_report
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({
        'overall_status': report['overall_status'],
        'report': str(output),
        'checks': {key: value['status'] for key, value in report['checks'].items()},
    }, ensure_ascii=False, indent=2))
    return 1 if report['overall_status'] == 'fail' else 0


if __name__ == '__main__':
    raise SystemExit(main())
