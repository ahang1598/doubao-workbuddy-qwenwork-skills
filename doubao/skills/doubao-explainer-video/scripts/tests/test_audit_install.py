import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
from audit_install import AuditError, audit
from release_manifest import FONT_FILES, MANIFEST_NAME, RELEASE_ID, SKILL_NAME, generate, sha_file
from release_fixtures import make_release

CAPABILITY = 'three-product-motion'
LEGACY_SKILL_NAME = 'code-video-six-routes'
LEGACY_RELEASE_ID = 'code-video-six-routes-20261027-r6'


class AuditInstallTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='selected-release-')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / 'actual-skill-root'
        self.manifest = make_release(self.root)

    def test_selected_audit_is_not_render_or_complete_bundle_verification(self):
        report = audit(self.root, 'p5')
        self.assertEqual(report['status'], 'selected-audit-passed')
        self.assertEqual(report['releaseId'], RELEASE_ID)
        self.assertEqual(report['skillName'], SKILL_NAME)
        self.assertEqual(report['sourceRoot'], str(self.root.resolve()))
        self.assertFalse(report['dependenciesInstalled'])
        self.assertFalse(report['rendered'])
        self.assertFalse(report['fullBundleVerified'])
        self.assertIn('assets/browser-runtime/scripts/render.mjs', report['checkedFiles'])
        self.assertIn('assets/backends/p5/src/scene.js', report['checkedFiles'])

    def test_old_64_file_installation_is_not_treated_as_backend_limit(self):
        old = self.base / 'old-root'
        old.mkdir()
        for number in range(63):
            (old / f'old-{number}.txt').write_text('old bundle')
        (old / 'SKILL.md').write_text('old Remotion-only entry')
        with self.assertRaises(AuditError) as raised:
            audit(old, 'three')
        self.assertEqual(raised.exception.code, 'RELEASE_MANIFEST_MISSING')
        self.assertIn('deployment', raised.exception.message)

    def test_missing_root_release_mismatch_and_modified_entry_are_distinct(self):
        cases = [(self.base / 'missing', RELEASE_ID, 'BUNDLE_ROOT_MISSING'),
                 (self.root, 'another-release', 'RELEASE_MISMATCH')]
        for root, expected, code in cases:
            with self.subTest(code=code), self.assertRaises(AuditError) as raised:
                audit(root, 'p5', expected)
            self.assertEqual(raised.exception.code, code)
        (self.root / 'SKILL.md').write_text('different embedded instructions')
        with self.assertRaises(AuditError) as raised:
            audit(self.root, 'p5')
        self.assertEqual(raised.exception.code, 'BUNDLE_DIGEST_MISMATCH')

    def test_legacy_manifest_identity_is_rejected(self):
        for field, value, code in (
                ('skillName', LEGACY_SKILL_NAME, 'MANIFEST_INVALID'),
                ('releaseId', LEGACY_RELEASE_ID, 'RELEASE_MISMATCH')):
            with self.subTest(field=field):
                data = json.loads(json.dumps(self.manifest))
                data[field] = value
                (self.root / MANIFEST_NAME).write_text(json.dumps(data))
                with self.assertRaises(AuditError) as raised:
                    audit(self.root, 'p5')
                self.assertEqual(raised.exception.code, code)

    def test_legacy_entry_name_is_rejected_even_with_a_matching_file_hash(self):
        entry = self.root / 'SKILL.md'
        entry.write_text(f'---\nname: {LEGACY_SKILL_NAME}\n---\nreleaseId: {RELEASE_ID}\n')
        data = json.loads(json.dumps(self.manifest))
        data['files']['SKILL.md'].update(sha256=sha_file(entry), bytes=entry.stat().st_size)
        (self.root / MANIFEST_NAME).write_text(json.dumps(data))
        with self.assertRaises(AuditError) as raised:
            audit(self.root, 'p5')
        self.assertEqual(raised.exception.code, 'ENTRY_NAME_MISMATCH')

    def test_selected_missing_file_is_detected_without_touching_output(self):
        (self.root / 'assets/backends/p5/src/scene.js').unlink()
        with self.assertRaises(AuditError) as raised:
            audit(self.root, 'p5')
        self.assertEqual(raised.exception.code, 'SELECTED_FILES_MISSING')

    def test_browser_runner_helpers_are_required_at_publication_and_use(self):
        for name in ('browser-core.mjs', 'build.mjs', 'page-errors.mjs', 'receipt.mjs'):
            with self.subTest(name=name):
                file = self.root / 'assets/browser-runtime/scripts' / name
                original = file.read_bytes()
                file.unlink()
                with self.assertRaisesRegex(ValueError, 'RELEASE_FILE_MISSING'):
                    generate(self.root)
                with self.assertRaisesRegex(AuditError, 'SELECTED_FILES_MISSING'):
                    audit(self.root, 'p5')
                file.write_bytes(original)

    def test_unselected_manim_missing_and_voice_corruption_do_not_affect_p5(self):
        shutil.rmtree(self.root / 'assets/backends/manim')
        (self.root / 'assets/voice-profiles/default/reference-doubao.m4a').write_bytes(b'changed')
        opened = []
        def hash_selected(file):
            opened.append(file.relative_to(self.root).as_posix())
            return sha_file(file)
        with patch('audit_install.sha_file', side_effect=hash_selected):
            report = audit(self.root, 'p5')
        self.assertTrue(opened)
        self.assertFalse(any('backends/manim' in path or 'voice-profiles' in path or path.endswith('.otf') for path in opened))
        self.assertEqual(report['checkedAssets'][0]['verification'], 'presence-and-size')

    def test_font_size_checked_without_claiming_content_hash(self):
        font = self.root / FONT_FILES[0]
        font.write_bytes(b'x' * font.stat().st_size)
        self.assertFalse(audit(self.root, 'p5')['fullBundleVerified'])
        with font.open('ab') as stream:
            stream.write(b'x')
        with self.assertRaises(AuditError) as raised:
            audit(self.root, 'p5')
        self.assertEqual(raised.exception.code, 'ASSET_SIZE_MISMATCH')

    def test_manifest_cannot_omit_required_file_or_reclassify_code_as_asset(self):
        for mode in ('omit', 'asset'):
            with self.subTest(mode=mode):
                data = json.loads(json.dumps(self.manifest))
                if mode == 'omit':
                    data['groups']['backend:p5'].remove('assets/backends/p5/src/scene.js')
                else:
                    data['files']['SKILL.md']['kind'] = 'asset'
                (self.root / MANIFEST_NAME).write_text(json.dumps(data))
                with self.assertRaises(AuditError) as raised:
                    audit(self.root, 'p5')
                self.assertEqual(raised.exception.code, 'MANIFEST_INVALID')

    def test_audit_uses_script_root_regardless_of_current_directory(self):
        result = subprocess.run([sys.executable, '-B', str(self.root / 'scripts/audit_install.py'),
                                 '--backend', 'p5', '--expected-release', RELEASE_ID],
                                cwd=self.base, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['sourceRoot'], str(self.root))
        self.assertFalse(json.loads(result.stdout)['rendered'])

    def test_publication_checks_all_backends(self):
        self.assertIn('assets/backends/manim/scene.py', self.manifest['files'])
        self.assertIn('assets/voice-profiles/default/reference-doubao.m4a', self.manifest['files'])
        self.assertNotIn(MANIFEST_NAME, self.manifest['files'])
        (self.root / 'assets/backends/manim/scene.py').unlink()
        with self.assertRaisesRegex(ValueError, 'RELEASE_FILE_MISSING'):
            generate(self.root)

    def test_publication_rejects_legacy_and_unknown_skill_names(self):
        for name in (LEGACY_SKILL_NAME, 'unrelated-skill'):
            with self.subTest(name=name):
                (self.root / 'SKILL.md').write_text(f'---\nname: {name}\n---\nreleaseId: {RELEASE_ID}\n')
                with self.assertRaisesRegex(ValueError, 'ENTRY_NAME_MISMATCH'):
                    generate(self.root)

    def test_capability_is_not_read_when_unselected_even_if_broken(self):
        (self.root / 'assets/capabilities/three-product-motion/src/product-motion/motion.mjs').unlink()
        opened = []
        def hash_selected(file):
            opened.append(file.relative_to(self.root).as_posix())
            return sha_file(file)
        with patch('audit_install.sha_file', side_effect=hash_selected):
            report = audit(self.root, 'three')
            audit(self.root, 'p5')
        self.assertIsNone(report['capability'])
        self.assertFalse(any('/capabilities/' in name for name in opened))

    def test_capability_required_files_are_checked_when_publishing_and_selected(self):
        report = audit(self.root, 'three', capability=CAPABILITY)
        self.assertEqual(report['capability'], CAPABILITY)
        self.assertIn('references/capabilities/three-product-motion.md', report['checkedFiles'])
        self.assertIn('assets/capabilities/three-product-motion/src/product-motion/effects.mjs', report['checkedFiles'])
        (self.root / 'assets/capabilities/three-product-motion/src/product-motion/effects.mjs').unlink()
        with self.assertRaisesRegex(AuditError, 'SELECTED_FILES_MISSING'):
            audit(self.root, 'three', capability=CAPABILITY)
        with self.assertRaisesRegex(ValueError, 'RELEASE_FILE_MISSING'):
            generate(self.root)

    def test_capability_cannot_be_used_with_another_backend(self):
        with self.assertRaisesRegex(AuditError, 'CAPABILITY_BACKEND_MISMATCH'):
            audit(self.root, 'p5', capability=CAPABILITY)
        with self.assertRaisesRegex(AuditError, 'CAPABILITY_UNKNOWN'):
            audit(self.root, 'three', capability='unknown-capability')


if __name__ == '__main__':
    unittest.main()
