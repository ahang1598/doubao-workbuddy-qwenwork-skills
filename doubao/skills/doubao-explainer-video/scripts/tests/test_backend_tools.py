from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from audit_install import AuditError, main as audit_main
from backend_catalog import BACKENDS, CAPABILITIES
from init_backend import initialize, main as init_main
from check_environment import EnvironmentError, check, main as check_main, python_module_presence
from release_manifest import RELEASE_ID, SKILL_NAME
from release_fixtures import make_release
from run_backend import main as run_main

CAPABILITY = 'three-product-motion'
SIX_BACKENDS = {'svg-canvas', 'remotion', 'p5', 'three', 'manim', 'native-canvas'}


class BackendToolsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='backend-source-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.skill = self.root / 'skill'
        make_release(self.skill)

    def test_routing_metadata_lists_exactly_six_backends_and_product_motion(self):
        output = io.StringIO()
        with redirect_stdout(output), patch('init_backend.audit', side_effect=AssertionError('listing must not audit')):
            self.assertEqual(init_main(['--list']), 0)
        report = json.loads(output.getvalue())
        self.assertEqual(set(report['backends']), SIX_BACKENDS)
        self.assertEqual(set(BACKENDS), SIX_BACKENDS)
        self.assertEqual(set(report['capabilities']), {CAPABILITY, 'flow-field-2d', 'spatial-scene-3d'})
        self.assertEqual(report['capabilities'][CAPABILITY]['backend'], 'three')
        self.assertEqual(SKILL_NAME, 'doubao-explainer-video')
        self.assertEqual(RELEASE_ID, 'code-video-20261113-r20')
        self.assertEqual(report['skillName'], SKILL_NAME)
        self.assertEqual(report['releaseId'], RELEASE_ID)

    def test_cli_rejects_removed_backend_before_any_work(self):
        cases = (
            (init_main, 'init_backend.initialize', ['--output', str(self.root / 'rejected')]),
            (audit_main, 'audit_install.audit', []),
            (check_main, 'check_environment.check', []),
            (run_main, 'run_backend.run_backend', ['--project', str(self.root), '--expected-release', RELEASE_ID]),
        )
        for main, target, extra in cases:
            errors = io.StringIO()
            with self.subTest(cli=target), redirect_stderr(errors), patch(target) as action:
                with self.assertRaises(SystemExit) as raised:
                    main(['--backend', 'blender', *extra])
                self.assertEqual(raised.exception.code, 2)
                self.assertIn("invalid choice: 'blender'", errors.getvalue())
                action.assert_not_called()
        self.assertFalse((self.root / 'rejected').exists())

    def test_cli_rejects_removed_source_option_before_environment_check(self):
        errors = io.StringIO()
        with redirect_stderr(errors), patch('check_environment.check') as action:
            with self.assertRaises(SystemExit) as raised:
                check_main(['--backend', 'three', '--project', str(self.root), '--existing-project',
                            '--source-blend', 'scene.blend'])
        self.assertEqual(raised.exception.code, 2)
        self.assertIn('unrecognized arguments: --source-blend', errors.getvalue())
        action.assert_not_called()

    def test_three_initialization_includes_world_anchor_runtime(self):
        project = self.root / 'three-anchor-project'
        initialize(self.skill, 'three', project)
        source = self.skill / 'assets/backends/three/src/three-layout.mjs'
        self.assertEqual((project / 'src/three-layout.mjs').read_bytes(), source.read_bytes())

    def test_all_six_initialize_and_probe_only_their_supported_dependencies(self):
        expected = {
            'svg-canvas': {'node', 'npm', 'browser', 'npm package: esbuild'},
            'remotion': {'node', 'npm', 'browser', 'npm package: remotion'},
            'p5': {'node', 'npm', 'browser', 'npm package: p5'},
            'three': {'node', 'npm', 'browser', 'npm package: three'},
            'manim': {'Python module: manim', 'ffprobe'},
            'native-canvas': {'node', 'npm', 'Python module: av', 'ffprobe', 'npm package: @napi-rs/canvas'},
        }

        def executable(name, variable=None):
            self.assertIn(name, {'node', 'npm', 'ffprobe'})
            return {'name': name, 'present': False, 'path': None}

        def which(name):
            self.assertIn(name, {'chromium', 'chromium-browser', 'google-chrome', 'chrome'})
            return None

        def python_module(module, project):
            self.assertIn(module, {'manim', 'av'})
            return {'name': f'Python module: {module}', 'present': False}

        for backend in SIX_BACKENDS:
            with self.subTest(backend=backend):
                project = self.root / backend
                result = initialize(self.skill, backend, project)
                self.assertEqual(result['backend'], backend)
                self.assertEqual(result['releaseId'], RELEASE_ID)
                with patch.dict(os.environ, {'BLENDER_PATH': '/must-not-be-probed/blender'}), \
                        patch('check_environment.executable', side_effect=executable), \
                        patch('check_environment.shutil.which', side_effect=which), \
                        patch('check_environment.python_module_presence', side_effect=python_module), \
                        patch('check_environment.subprocess.run', side_effect=AssertionError('no renderer or version command may run')):
                    report = check(backend, project, skill_root=self.skill)
                self.assertEqual({item['name'] for item in report['checks']}, expected[backend])
                self.assertEqual(report['projectIdentity']['backend'], backend)
                self.assertEqual(report['releaseId'], RELEASE_ID)
                self.assertFalse(report['rendered'])

    def test_selected_backend_only_and_provenance_without_install(self):
        out = self.root / 'project'
        result = initialize(self.skill, 'svg-canvas', out)
        self.assertTrue((out / 'scripts/render.mjs').exists())
        self.assertTrue((out / 'public/fonts/OFL.txt').exists())
        self.assertFalse((out / 'only-p5.txt').exists())
        self.assertFalse((out / 'node_modules').exists())
        self.assertFalse(result['dependenciesInstalled'])
        self.assertFalse(result['rendered'])
        self.assertEqual(result['releaseId'], RELEASE_ID)
        self.assertEqual(result['sourceRoot'], str(self.skill.resolve()))
        self.assertEqual(len(result['entrySha256']), 64)
        self.assertEqual(len(result['manifestSha256']), 64)

    def test_layout_helpers_match_selected_language_and_audited_bytes(self):
        for backend in BACKENDS:
            with self.subTest(backend=backend):
                project = self.root / ('layout-' + backend)
                report = initialize(self.skill, backend, project)
                names = ['geometry.py'] if backend == 'manim' else ['layout.mjs', 'layout.d.mts']
                self.assertEqual(report['layoutHelpers'], ['layout/' + name for name in names])
                self.assertEqual({p.name for p in (project / 'layout').iterdir()}, set(names))
                for name in names:
                    self.assertEqual((project / 'layout' / name).read_bytes(),
                                     (self.skill / 'assets/layout-runtime' / name).read_bytes())

    def test_missing_selected_file_prevents_initialization_and_no_false_success(self):
        (self.skill / 'assets/backends/p5/src/scene.js').unlink()
        out = self.root / 'project'
        with self.assertRaisesRegex(AuditError, 'SELECTED_FILES_MISSING'):
            initialize(self.skill, 'p5', out)
        self.assertFalse(out.exists())

    def test_unknown_unpublished_source_leftovers_are_not_copied(self):
        (self.skill / 'assets/backends/p5/unknown.txt').write_text('not published')
        out = self.root / 'project'
        initialize(self.skill, 'p5', out)
        self.assertFalse((out / 'unknown.txt').exists())

    def test_existing_project_and_skill_are_protected(self):
        out = self.root / 'project'
        out.mkdir()
        (out / 'work.txt').write_text('keep')
        with self.assertRaises(ValueError):
            initialize(self.skill, 'svg-canvas', out)
        self.assertEqual((out / 'work.txt').read_text(), 'keep')
        with self.assertRaises(ValueError):
            initialize(self.skill, 'svg-canvas', self.skill / 'project')

    def test_native_frames_do_not_inspect_pyav_or_ffprobe(self):
        with patch('check_environment.python_module_presence', side_effect=AssertionError('unselected Python runtime was inspected')):
            report = check('native-canvas', frames_only=True, skill_root=self.skill)
        self.assertEqual({c['name'] for c in report['checks']}, {'node', 'npm'})
        self.assertFalse(report['renderVerified'])
        self.assertFalse(report['dependenciesInstalled'])

    def test_project_checks_only_its_dependencies_and_allows_authored_scene_changes(self):
        project = self.root / 'p5-project'
        initialize(self.skill, 'p5', project)
        (project / 'src/scene.js').write_text('export function setup() { return {renderFrame() {}}; }')
        report = check('p5', project, frames_only=True, skill_root=self.skill)
        packages = [c['name'] for c in report['checks'] if c['name'].startswith('npm package:')]
        self.assertEqual(packages, ['npm package: p5'])
        self.assertFalse(report['allPresent'])
        self.assertFalse(report['projectIdentity']['templateContentCompared'])
        self.assertEqual(report['projectIdentity']['projectMode'], 'release-initialized')
        self.assertFalse(report['rendered'])

    def test_p5_cannot_point_to_remotion_even_in_existing_mode(self):
        project = self.root / 'remotion-project'
        initialize(self.skill, 'remotion', project)
        for legacy in (False, True):
            with self.subTest(legacy=legacy), self.assertRaisesRegex(EnvironmentError, 'BACKEND_PROJECT_MISMATCH'):
                check('p5', project, frames_only=True, existing_project=legacy, skill_root=self.skill)
        (project / 'backend-project.json').unlink()
        package_file = project / 'package.json'
        package = json.loads(package_file.read_text())
        package.pop('codeVideoBackend')
        package['dependencies']['p5'] = '1.11.3'
        package_file.write_text(json.dumps(package))
        with self.assertRaisesRegex(EnvironmentError, 'BACKEND_PROJECT_MISMATCH'):
            check('p5', project, frames_only=True, existing_project=True, skill_root=self.skill)

    def test_real_existing_remotion_project_is_inspected_without_migration(self):
        project = self.root / 'remotion-project'
        initialize(self.skill, 'remotion', project)
        (project / 'backend-project.json').unlink()
        (project / 'src/index.ts').write_text('// user-owned existing entry\n')
        before = {file.relative_to(project): file.read_bytes() for file in project.rglob('*') if file.is_file()}
        with self.assertRaisesRegex(EnvironmentError, 'PROJECT_RECORD_MISSING'):
            check('remotion', project, skill_root=self.skill)
        report = check('remotion', project, existing_project=True, skill_root=self.skill)
        self.assertEqual(report['projectIdentity']['projectMode'], 'legacy-existing')
        self.assertFalse(report['projectIdentity']['migrated'])
        self.assertEqual(before, {file.relative_to(project): file.read_bytes() for file in project.rglob('*') if file.is_file()})

    def test_older_project_release_requires_explicit_existing_mode(self):
        project = self.root / 'p5-project'
        initialize(self.skill, 'p5', project)
        marker = project / 'backend-project.json'
        data = json.loads(marker.read_text())
        data['releaseId'] = 'older-release'
        marker.write_text(json.dumps(data))
        with self.assertRaisesRegex(EnvironmentError, 'PROJECT_RELEASE_MISMATCH'):
            check('p5', project, frames_only=True, skill_root=self.skill)
        report = check('p5', project, frames_only=True, existing_project=True, skill_root=self.skill)
        self.assertEqual(report['projectIdentity']['sourceReleaseId'], 'older-release')
        self.assertFalse(report['rendered'])

    def test_existing_flag_is_not_a_bypass_for_missing_entry(self):
        project = self.root / 'p5-project'
        initialize(self.skill, 'p5', project)
        (project / 'src/scene.js').unlink()
        with self.assertRaisesRegex(EnvironmentError, 'PROJECT_ENTRY_MISSING'):
            check('p5', project, frames_only=True, existing_project=True, skill_root=self.skill)

    def test_python_override_is_one_executable_even_when_its_path_has_spaces(self):
        interpreter = self.root / 'other environment' / 'python'
        interpreter.parent.mkdir()
        interpreter.write_text('fixture executable')
        interpreter.chmod(0o755)
        result = subprocess.CompletedProcess([], 0, json.dumps({'module': 'av', 'present': True, 'interpreter': str(interpreter)}), '')
        with patch.dict(os.environ, {'PYTHON': str(interpreter)}), patch('check_environment.subprocess.run', return_value=result) as run:
            report = python_module_presence('av')
        self.assertTrue(report['present'])
        args, options = run.call_args
        self.assertEqual(args[0][0], str(interpreter))
        self.assertEqual(args[0][-1], 'av')
        self.assertFalse(options['shell'])
        self.assertNotIn('import av', args[0][3])

    def test_python_probe_follows_interpreter_module_visibility_without_import(self):
        modules = self.root / 'only-selected-interpreter-modules'
        modules.mkdir()
        marker = self.root / 'module-was-imported'
        (modules / 'manim.py').write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("bad import")\nraise RuntimeError("must not import")\n')
        interpreter = self.root / 'selected-python'
        interpreter.write_text(f'#!{sys.executable}\nimport os,sys\nos.environ["PYTHONPATH"]={str(modules)!r}\nos.execv({sys.executable!r}, [{sys.executable!r}, *sys.argv[1:]])\n')
        interpreter.chmod(0o755)
        with patch.dict(os.environ, {'PYTHON': str(interpreter)}):
            report = python_module_presence('manim')
        self.assertTrue(report['present'])
        self.assertEqual(report['requestedInterpreter'], str(interpreter))
        self.assertFalse(marker.exists())

    def test_selected_python_probe_failure_is_not_reported_as_missing_module(self):
        for result in [subprocess.CompletedProcess([], 7, '', 'private stderr'),
                       subprocess.CompletedProcess([], 0, 'not JSON', ''),
                       subprocess.CompletedProcess([], 0, '{"module":"other","present":true,"interpreter":"x"}', '')]:
            with self.subTest(returncode=result.returncode), patch.dict(os.environ, {'PYTHON': sys.executable}), \
                    patch('check_environment.subprocess.run', return_value=result), \
                    self.assertRaisesRegex(EnvironmentError, 'PYTHON_PROBE_FAILED') as raised:
                python_module_presence('av')
            self.assertNotIn('private stderr', str(raised.exception))

    def test_invalid_python_command_strings_are_never_executed(self):
        for value in ('python3 -u', sys.executable + ' -c print(1)', 'python3; touch marker', '', 'python3\n--version'):
            with self.subTest(value=value), patch.dict(os.environ, {'PYTHON': value}), \
                    patch('check_environment.subprocess.run') as run, \
                    self.assertRaisesRegex(EnvironmentError, 'PYTHON_EXECUTABLE_INVALID'):
                python_module_presence('av')
            run.assert_not_called()

    def test_default_python_and_missing_module_result_are_explicit(self):
        clean = {key: value for key, value in os.environ.items() if key != 'PYTHON'}
        result = subprocess.CompletedProcess([], 0, json.dumps({'module': 'av', 'present': False, 'interpreter': sys.executable}), '')
        with patch.dict(os.environ, clean, clear=True), patch('check_environment.subprocess.run', return_value=result) as run:
            report = python_module_presence('av')
        self.assertFalse(report['present'])
        self.assertEqual(run.call_args.args[0][0], str(Path(sys.executable).absolute()))
        self.assertEqual(report['probe'], 'stdlib-find-spec-only')

    def test_only_selected_python_module_is_probed(self):
        for backend, module in [('manim', 'manim'), ('native-canvas', 'av')]:
            result = {'name': f'Python module: {module}', 'present': False, 'interpreter': sys.executable}
            with self.subTest(backend=backend), patch('check_environment.python_module_presence', return_value=result) as probe:
                check(backend, skill_root=self.skill)
            probe.assert_called_once_with(module, None)
        with patch('check_environment.subprocess.run') as run, self.assertRaisesRegex(EnvironmentError, 'UNSUPPORTED_PYTHON_PROBE'):
            python_module_presence('unselected_backend')
        run.assert_not_called()

    def test_selected_capability_overlays_scene_config_and_records_identity(self):
        project = self.root / 'product-project'
        result = initialize(self.skill, 'three', project, capability=CAPABILITY)
        template = self.skill / 'assets/capabilities/three-product-motion'
        self.assertEqual(result['capability'], CAPABILITY)
        for name in ('src/scene.js', 'video-config.json', 'product-motion.json',
                     'src/product-motion/assets.mjs', 'src/product-motion/motion.mjs',
                     'src/product-motion/effects.mjs', 'PRODUCT_MOTION.md'):
            self.assertEqual((project / name).read_bytes(), (template / name).read_bytes())
        self.assertTrue((project / 'scripts/render.mjs').is_file())
        self.assertFalse(result['dependenciesInstalled'])
        self.assertFalse(result['rendered'])

    def test_video_effect_capabilities_keep_backend_package_and_sound_contract(self):
        for capability in ('flow-field-2d', 'spatial-scene-3d'):
            backend = CAPABILITIES[capability]['backend']
            with self.subTest(capability=capability):
                project = self.root / capability
                result = initialize(self.skill, backend, project, capability=capability)
                package = json.loads((project / 'package.json').read_text())
                self.assertEqual(package['codeVideoBackend'], backend)
                self.assertEqual(package['name'], 'fixture-' + backend)
                self.assertEqual(json.loads((project / 'src/package.json').read_text()), {'type': 'module'})
                self.assertEqual(result['deliveryRequirements']['audio'], 'narration')
                self.assertTrue(result['deliveryRequirements']['captions'])
                self.assertTrue(result['audioConnectionPending'])
                self.assertFalse(result['deliveryReady'])
                composition = json.loads((project / 'composition.json').read_text())
                self.assertEqual(composition['audioMode'], 'narration')
                self.assertEqual(composition['audio'], [])
                self.assertTrue(composition['subtitles']['enabled'])
                self.assertEqual(composition['segments'][0]['layers'][0]['file'], 'out/render.mp4')
                self.assertFalse((project / 'index.html').exists())

    def test_video_effect_preview_preserves_authored_frame_count(self):
        for capability in ('flow-field-2d', 'spatial-scene-3d'):
            backend = CAPABILITIES[capability]['backend']
            project = self.root / ('preview-' + capability)
            source = json.loads((self.skill / CAPABILITIES[capability]['template'] / 'video-config.json').read_text())
            initialize(self.skill, backend, project, capability=capability, profile='preview', purpose='showcase')
            actual = json.loads((project / 'video-config.json').read_text())
            self.assertEqual((actual['width'], actual['height']), (640, 360))
            self.assertEqual((actual['fps'], actual['frames']), (source['fps'], source['frames']))
            composition = json.loads((project / 'composition.json').read_text())
            self.assertEqual(composition['segments'][0]['frames'], source['frames'])
            self.assertEqual(composition['audioMode'], 'sound')
            self.assertEqual(composition['audio'], [])
            self.assertFalse(composition['subtitles']['enabled'])

    def test_base_three_and_other_routes_do_not_copy_unselected_capability(self):
        (self.skill / 'assets/capabilities/three-product-motion/product-motion.json').unlink()
        for backend in ('three', 'p5'):
            with self.subTest(backend=backend):
                project = self.root / backend
                result = initialize(self.skill, backend, project)
                self.assertIsNone(result['capability'])
                self.assertFalse((project / 'product-motion.json').exists())
                self.assertFalse((project / 'src/product-motion').exists())
                self.assertFalse((project / 'PRODUCT_MOTION.md').exists())

    def test_capability_init_rejects_wrong_backend_or_missing_selected_module(self):
        project = self.root / 'invalid-capability'
        with self.assertRaisesRegex(AuditError, 'CAPABILITY_BACKEND_MISMATCH'):
            initialize(self.skill, 'p5', project, capability=CAPABILITY)
        self.assertFalse(project.exists())
        (self.skill / 'assets/capabilities/three-product-motion/src/product-motion/assets.mjs').unlink()
        with self.assertRaisesRegex(AuditError, 'SELECTED_FILES_MISSING'):
            initialize(self.skill, 'three', project, capability=CAPABILITY)
        self.assertFalse(project.exists())

    def test_check_infers_capability_and_allows_edited_scene_and_data(self):
        project = self.root / 'product-project'
        initialize(self.skill, 'three', project, capability=CAPABILITY)
        (project / 'src/scene.js').write_text('// a different authored product story\n')
        (project / 'product-motion.json').write_text('{"product":"user-content"}')
        report = check('three', project, frames_only=True, skill_root=self.skill)
        self.assertEqual(report['capability'], CAPABILITY)
        self.assertEqual(report['projectIdentity']['capability'], CAPABILITY)
        self.assertFalse(report['projectIdentity']['templateContentCompared'])
        (self.skill / 'assets/capabilities/three-product-motion/src/product-motion/motion.mjs').unlink()
        with self.assertRaisesRegex(AuditError, 'SELECTED_FILES_MISSING'):
            check('three', project, frames_only=True, skill_root=self.skill)

    def test_check_rejects_missing_capability_module_or_explicit_marker_mismatch(self):
        project = self.root / 'product-project'
        initialize(self.skill, 'three', project, capability=CAPABILITY)
        (project / 'src/product-motion/effects.mjs').unlink()
        with self.assertRaisesRegex(EnvironmentError, 'CAPABILITY_PROJECT_FILES_MISSING'):
            check('three', project, frames_only=True, skill_root=self.skill)
        base = self.root / 'plain-three'
        initialize(self.skill, 'three', base)
        with self.assertRaisesRegex(EnvironmentError, 'CAPABILITY_PROJECT_MISMATCH'):
            check('three', base, frames_only=True, capability=CAPABILITY, skill_root=self.skill)


if __name__ == '__main__':
    unittest.main()
