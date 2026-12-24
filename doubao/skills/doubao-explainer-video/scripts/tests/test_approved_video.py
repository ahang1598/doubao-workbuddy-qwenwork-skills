"""Skill support and external materials remain separate through video initialization."""
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from approved_video_catalog import APPROVED_REFERENCES, RUNTIME_ROOT, RUNTIME_REQUIRED, SHARED_FILES, audit_source
from audit_install import AuditError
from delivery_requirements import check_plan
from init_approved_video import initialize, main
from material_pack import SOURCE_ID, PACK_ID, MANIFEST_NAME as MATERIAL_MANIFEST, MaterialPackError, generate_material_manifest, audit_materials
from release_manifest import FONT_FILES, MANIFEST_NAME, RELEASE_ID, SKILL_NAME, sha_file


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


class ApprovedVideoTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='approved-video-split-')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.skill, self.materials = self.root / 'skill', self.root / 'separate-materials'
        self.materials.mkdir()
        for relative in (*SHARED_FILES, *FONT_FILES):
            file = self.skill / relative
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('shared skill fixture\n')
        (self.skill / 'SKILL.md').write_text(f'---\nname: {SKILL_NAME}\ndescription: fixture\n---\nreleaseId: {RELEASE_ID}\n')
        for name in RUNTIME_REQUIRED:
            file = self.skill / RUNTIME_ROOT / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('shared runtime fixture\n')
        write_json(self.skill / RUNTIME_ROOT / 'package.json', {'dependencies': {'esbuild': '1', 'puppeteer-core': '2'}})
        write_json(self.skill / RUNTIME_ROOT / 'package-lock.json', {'lockfileVersion': 3})
        profile = {'schemaVersion': 1, 'sourceId': SOURCE_ID, 'original': {}, 'renderer': {}}
        for reference, item in APPROVED_REFERENCES.items():
            music = self.materials / item['musicFile']; music.parent.mkdir(parents=True, exist_ok=True)
            music.write_bytes(f'companion music fixture: {reference}\n'.encode())
            for folder in ('original', 'renderer'):
                for name in item['sourceFiles']:
                    file = self.materials / folder / name; file.parent.mkdir(parents=True, exist_ok=True)
                    file.write_text(f'// approved {folder}/{name}\n'); profile[folder][name] = sha_file(file)
            write_json(self.materials / item['recipe'], {'schemaVersion': 1, 'reference': reference, 'seed': 23,
                'video': {'width': 1920, 'height': 1080, 'fps': 30, 'durationSec': 12}, 'motion': {'events': []}})
            if item['packageOverlay']:
                write_json(self.skill / item['packageOverlay'] / 'package.json', {'dependencies': {'esbuild': '1', 'puppeteer-core': '2', 'three': '3'}})
                write_json(self.skill / item['packageOverlay'] / 'package-lock.json', {'lockfileVersion': 3})
        write_json(self.materials / 'source-profile.json', profile)
        generate_material_manifest(self.materials)
        self.sign_release()

    def sign_release(self):
        files = {file.relative_to(self.skill).as_posix(): {'sha256': sha_file(file), 'bytes': file.stat().st_size, 'kind': 'text'}
                 for file in self.skill.rglob('*') if file.is_file() and file.name != MANIFEST_NAME}
        write_json(self.skill / MANIFEST_NAME, {'schemaVersion': 1, 'skillName': SKILL_NAME, 'releaseId': RELEASE_ID,
            'entrypoint': 'SKILL.md', 'files': files, 'groups': {'common': list(SHARED_FILES), 'fonts': list(FONT_FILES),
            'approved-runtime': sorted(name for name in files if name.startswith(RUNTIME_ROOT + '/'))}})

    def init(self, reference='mojing-v2', output=None, **kwargs):
        return initialize(self.skill, reference, output or self.root / 'project', materials=self.materials, **kwargs)

    def resign_one_material_record(self, relative):
        manifest = json.loads((self.materials / MATERIAL_MANIFEST).read_text())
        file = self.materials / relative
        manifest['files'][relative] = {'bytes': file.stat().st_size, 'sha256': sha_file(file)}
        write_json(self.materials / MATERIAL_MANIFEST, manifest)

    def test_sources_are_loaded_from_external_package_and_not_copied_into_skill(self):
        before = {p.relative_to(self.skill) for p in self.skill.rglob('*')}
        output = self.root / 'mojing'; result = self.init(output=output)
        self.assertEqual({p.name for p in (output / 'original').iterdir()}, {'ink.js', 'ink-fluid.js'})
        self.assertEqual({p.name for p in (output / 'renderer').iterdir()}, {'ink.js', 'ink-fluid.js'})
        self.assertEqual(before, {p.relative_to(self.skill) for p in self.skill.rglob('*')})
        self.assertFalse((self.skill / 'assets/approved-video').exists())
        self.assertEqual(result['materialRoot'], str(self.materials.resolve()))
        self.assertEqual(result['materialPackId'], PACK_ID)
        self.assertEqual(result['copiedFiles']['renderer/ink.js']['origin'], 'materials')
        self.assertEqual(result['copiedFiles']['scripts/render.mjs']['origin'], 'skill')
        self.assertNotIn('three', json.loads((output / 'package.json').read_text())['dependencies'])
        self.assertEqual(result['frames'], 360)
        self.assertFalse(result['rendered']); self.assertFalse(result['deliveryReady'])
        for folder in ('original', 'renderer'):
            for name, digest in result['sourceHashes'][folder].items():
                self.assertEqual(sha_file(output / folder / name), digest)
        self.assertEqual((output / 'source-profile.json').read_bytes(), (self.materials / 'source-profile.json').read_bytes())

    def test_qiju_copies_only_home_and_its_dependency_overlay(self):
        output = self.root / 'qiju'; self.init('qiju-v1', output)
        names = {'home.js', 'home-scene.js', 'home-materials.js'}
        self.assertEqual({p.name for p in (output / 'renderer').iterdir()}, names)
        self.assertEqual({p.name for p in (output / 'original').iterdir()}, names)
        self.assertIn('three', json.loads((output / 'package.json').read_text())['dependencies'])
        self.assertFalse((output / 'packages').exists())

    def test_missing_materials_continue_to_planning_without_creating_an_empty_project(self):
        for materials, code in [(None, 'MATERIAL_PACK_REQUIRED'), (self.root / 'missing', 'MATERIAL_PACK_MISSING')]:
            output = self.root / code
            with self.subTest(materials=materials):
                result = initialize(self.skill, 'mojing-v2', output, materials=materials)
                self.assertEqual(result['status'], 'planning-required')
                self.assertEqual(result['sourceMode'], 'model-planned')
                self.assertFalse(result['referenceUsed'])
                self.assertFalse(result['projectCreated'])
                self.assertEqual(result['materialIssue']['code'], code)
                self.assertEqual(result['materialIssue']['severity'], 'info')
                self.assertIn('continue with model planning', result['materialIssue']['message'])
                self.assertNotIn('Pass --materials', result['materialIssue']['message'])
            self.assertFalse(output.exists())
        (self.materials / MATERIAL_MANIFEST).unlink()
        result = self.init()
        self.assertEqual(result['status'], 'planning-required')
        self.assertFalse((self.root / 'project').exists())

    def test_planning_guidance_preserves_video_requirements_and_never_claims_a_render(self):
        for reference, backend, capability in [('mojing-v2','svg-canvas','flow-field-2d'), ('qiju-v1','three','spatial-scene-3d')]:
            for purpose in ['showcase', 'explanation']:
                result = initialize(self.skill, reference, self.root / f'{reference}-{purpose}', purpose=purpose)
                self.assertEqual(result['suggestedBackend'], backend)
                self.assertEqual(result['suggestedCapability'], capability)
                self.assertEqual(result['deliveryRequirements']['audio'], 'music' if purpose=='showcase' else 'narration')
                self.assertEqual(result['deliveryRequirements']['captions'], purpose=='explanation')
                self.assertFalse(result['rendered']); self.assertFalse(result['deliveryReady'])
                self.assertIn('do not wait', result['next'][0])
                self.assertEqual(result['initialization']['script'], 'scripts/init_backend.py')
                self.assertEqual(result['initialization']['arguments'][-1], purpose)

    def test_partial_material_package_also_continues_planning(self):
        (self.materials / 'renderer/ink.js').unlink()
        result = self.init()
        self.assertEqual(result['status'], 'planning-required')
        self.assertEqual(result['materialIssue']['code'], 'MATERIAL_RESOURCE_MISSING')
        self.assertFalse((self.root / 'project').exists())

    def test_material_version_is_independent_of_skill_release(self):
        manifest = json.loads((self.materials / MATERIAL_MANIFEST).read_text()); manifest['version'] = '20300101-material-v7'
        write_json(self.materials / MATERIAL_MANIFEST, manifest)
        result = self.init()
        self.assertEqual(result['releaseId'], RELEASE_ID)
        self.assertEqual(result['materialPackVersion'], '20300101-material-v7')

    def test_wrong_pack_identity_and_malformed_reference_are_rejected(self):
        path = self.materials / MATERIAL_MANIFEST; before = path.read_bytes()
        manifest = json.loads(before); manifest['packId'] = 'unrelated-materials'; write_json(path, manifest)
        result = self.init(); self.assertEqual(result['status'], 'planning-required')
        self.assertEqual(result['materialIssue']['code'], 'MATERIAL_MANIFEST_INVALID')
        path.write_bytes(before); manifest = json.loads(before); manifest['references']['mojing-v2']['recipe'] = '../escape.json'; write_json(path, manifest)
        with self.assertRaisesRegex(AuditError, 'MATERIAL_PATH_INVALID'): self.init()

    def test_unselected_missing_materials_are_not_opened(self):
        item = APPROVED_REFERENCES['qiju-v1']
        for folder in ('original', 'renderer'):
            for name in item['sourceFiles']: (self.materials / folder / name).unlink()
        (self.materials / item['recipe']).unlink(); (self.materials / item['musicFile']).unlink()
        (self.skill / item['packageOverlay'] / 'package.json').unlink()
        self.assertEqual(self.init()['reference'], 'mojing-v2')

    def test_unpublished_runtime_and_material_leftovers_are_not_copied(self):
        (self.skill / RUNTIME_ROOT / 'draft.txt').write_text('draft')
        (self.materials / 'renderer/unpublished.js').write_text('draft')
        out = self.root / 'clean'; self.init(output=out)
        self.assertFalse((out / 'draft.txt').exists()); self.assertFalse((out / 'renderer/unpublished.js').exists())

    def test_selected_material_changes_fail_before_copy(self):
        for relative in ['original/ink.js', 'renderer/ink.js', 'recipes/mojing-v2.json', 'music/mojing-v2.wav']:
            file = self.materials / relative; before = file.read_bytes()
            with self.subTest(file=relative):
                file.write_bytes(before + b'changed')
                result = self.init()
                self.assertEqual(result['status'], 'planning-required')
                self.assertEqual(result['materialIssue']['code'], 'MATERIAL_DIGEST_MISMATCH')
                self.assertEqual(result['materialIssue']['severity'], 'warning')
                self.assertIn('skip supplied materials and continue planning', result['materialIssue']['message'])
                self.assertFalse(result['referenceUsed'])
                with self.assertRaisesRegex(AuditError, 'MATERIAL_DIGEST_MISMATCH'):
                    audit_source(self.skill, 'mojing-v2', materials=self.materials)
                self.assertFalse((self.root / 'project').exists()); file.write_bytes(before)

    def test_resigning_inventory_does_not_override_approved_profile(self):
        profile = self.materials / 'source-profile.json'; before = profile.read_bytes()
        (self.materials / 'renderer/ink.js').write_text('// replaced')
        self.resign_one_material_record('renderer/ink.js')
        result = self.init()
        self.assertEqual(result['status'], 'planning-required')
        self.assertEqual(result['materialIssue']['code'], 'APPROVED_SOURCE_DIGEST_MISMATCH')
        self.assertEqual(result['materialIssue']['severity'], 'warning')
        with self.assertRaisesRegex(MaterialPackError, 'APPROVED_SOURCE_DIGEST_MISMATCH'):
            generate_material_manifest(self.materials)
        self.assertEqual(profile.read_bytes(), before)

    def test_profile_is_bound_to_material_manifest(self):
        profile = self.materials / 'source-profile.json'; data = json.loads(profile.read_text()); data['note'] = 'changed'; write_json(profile, data)
        self.resign_one_material_record('source-profile.json')
        result = self.init()
        self.assertEqual(result['status'], 'planning-required')
        self.assertEqual(result['materialIssue']['code'], 'MATERIAL_PROFILE_MISMATCH')

    def test_shared_skill_script_and_runtime_tampering_fail(self):
        for relative in ['scripts/compose_media.py', f'{RUNTIME_ROOT}/scripts/render.mjs']:
            file = self.skill / relative; before = file.read_bytes(); file.write_bytes(before + b'changed')
            with self.subTest(file=relative), self.assertRaisesRegex(AuditError, 'BUNDLE_DIGEST_MISMATCH'): self.init()
            file.write_bytes(before)

    def test_existing_work_and_symlinks_are_preserved(self):
        output = self.root / 'existing'; output.mkdir(); (output / 'work.txt').write_text('keep')
        with self.assertRaisesRegex(ValueError, 'OUTPUT_NOT_EMPTY'): self.init(output=output)
        self.assertEqual((output / 'work.txt').read_text(), 'keep')
        linked = self.root / 'linked'; linked.symlink_to(output, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'OUTPUT_NOT_EMPTY'): self.init(output=linked)
        file = self.materials / 'renderer/ink.js'; data = file.read_bytes(); file.unlink(); (self.root / 'external.js').write_bytes(data); file.symlink_to(self.root / 'external.js')
        with self.assertRaisesRegex(AuditError, 'MATERIAL_PATH_INVALID'): self.init()

    def test_missing_materials_do_not_relax_invalid_arguments_or_output_protection(self):
        existing = self.root / 'existing-without-materials'; existing.mkdir(); (existing / 'keep.txt').write_text('keep')
        with self.assertRaisesRegex(ValueError, 'OUTPUT_NOT_EMPTY'):
            initialize(self.skill, 'mojing-v2', existing)
        with self.assertRaisesRegex(AuditError, 'APPROVED_REFERENCE_UNKNOWN'):
            initialize(self.skill, 'unsupported', self.root / 'unknown')
        with self.assertRaisesRegex(ValueError, 'INVALID_DELIVERY_REQUIREMENTS'):
            initialize(self.skill, 'mojing-v2', self.root / 'purpose', purpose='unsupported')
        with self.assertRaisesRegex(ValueError, 'OUTPUT_INSIDE_MATERIALS'):
            initialize(self.skill, 'mojing-v2', self.materials / 'new', materials=self.materials / 'absent' / '..')
        self.assertEqual((existing / 'keep.txt').read_text(), 'keep')

    def test_empty_directory_is_allowed_but_source_directories_are_not(self):
        output = self.root / 'empty'; output.mkdir(); self.init(output=output)
        self.assertTrue((output / 'reference-project.json').exists())
        for output, code in [(self.skill / 'project', 'OUTPUT_INSIDE_SKILL'), (self.materials / 'project', 'OUTPUT_INSIDE_MATERIALS')]:
            with self.subTest(output=output), self.assertRaisesRegex(ValueError, code): self.init(output=output)
            self.assertFalse(output.exists())

    def test_audio_requirements_and_caption_fonts_remain_correct(self):
        for reference in APPROVED_REFERENCES:
            for purpose in ['showcase', 'explanation']:
                output = self.root / f'{reference}-{purpose}'; result = self.init(reference, output, purpose=purpose)
                requirements = json.loads((output / 'delivery-requirements.json').read_text())
                comp = json.loads((output / 'composition.json').read_text())
                self.assertEqual(requirements['audio'], 'music' if purpose == 'showcase' else 'narration')
                self.assertEqual(requirements['captions'], purpose == 'explanation')
                self.assertEqual(comp['audioMode'], 'sound' if purpose == 'showcase' else 'narration')
                self.assertEqual(bool(comp['audio']), purpose == 'showcase')
                self.assertEqual(result['audioConnectionPending'], purpose == 'explanation')
                self.assertFalse(result['deliveryReady'])
                self.assertTrue((output / 'audio/reference-music.wav').is_file())
                self.assertEqual(result['copiedFiles']['audio/reference-music.wav']['origin'], 'materials')
                for relative in FONT_FILES:
                    destination = f'public/fonts/{Path(relative).name}'
                    self.assertEqual(sha_file(output / destination), sha_file(self.skill / relative))
                    self.assertEqual(result['copiedFiles'][destination]['origin'], 'skill')
                with self.assertRaisesRegex(ValueError, 'DELIVERY_'): check_plan(requirements, [], requirements['captions'], [])

    def test_invalid_recipe_video_does_not_create_project(self):
        p = self.materials / 'recipes/mojing-v2.json'; data = json.loads(p.read_text()); data['video']['width'] = 640; data['video']['height'] = 360; write_json(p, data)
        generate_material_manifest(self.materials)
        with self.assertRaisesRegex(ValueError, 'FINAL_RESOLUTION_TOO_LOW'): self.init()
        self.assertFalse((self.root / 'project').exists())

    def test_copy_race_is_rejected_and_temporary_directory_removed(self):
        import shutil
        real_copy = shutil.copy2
        def changed_copy(source, target):
            result = real_copy(source, target)
            if str(source).endswith('/renderer/ink.js'): Path(target).write_text('changed during copy')
            return result
        with patch('init_approved_video.shutil.copy2', side_effect=changed_copy): result = self.init()
        self.assertEqual(result['status'], 'planning-required')
        self.assertEqual(result['materialIssue']['code'], 'MATERIAL_DIGEST_MISMATCH')
        self.assertEqual(result['materialIssue']['severity'], 'warning')
        self.assertFalse((self.root / 'project').exists())
        self.assertEqual(list(self.root.glob('.project-approved-*')), [])

    def test_list_does_not_require_or_read_materials_and_cli_passes_path(self):
        stream = io.StringIO()
        with patch('init_approved_video.audit_source') as audit, redirect_stdout(stream): self.assertEqual(main(['--list']), 0)
        audit.assert_not_called()
        with patch('init_approved_video.initialize', return_value={}) as init, redirect_stdout(io.StringIO()):
            self.assertEqual(main(['--reference', 'mojing-v2', '--materials', str(self.materials), '--output', str(self.root / 'cli')]), 0)
        self.assertEqual(init.call_args.kwargs['materials'], self.materials)
        stream = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(io.StringIO()):
            self.assertEqual(main(['--reference', 'mojing-v2', '--output', str(self.root / 'missing-cli')]), 0)
        self.assertEqual(json.loads(stream.getvalue())['status'], 'planning-required')


if __name__ == '__main__':
    unittest.main()
