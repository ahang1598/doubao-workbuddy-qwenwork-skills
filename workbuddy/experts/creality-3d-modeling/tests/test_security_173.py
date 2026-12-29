"""Security regressions for 1.7.3 preview HTML generation."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import trimesh

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills' / 'sdf-modeling' / 'scripts'
sys.path.insert(0, str(SCRIPTS))

from make_preview import render_template, safe_json_for_html_script


class PreviewHtmlSecurity173Tests(unittest.TestCase):
    def test_script_json_escapes_html_raw_text_terminators_and_roundtrips(self):
        value = {
            'name': '</script><script>window.__preview_xss=1</script>',
            'amp': 'a&b',
            'unicode': '\u2028\u2029',
        }
        encoded = safe_json_for_html_script(value)
        self.assertNotIn('<', encoded)
        self.assertNotIn('>', encoded)
        self.assertNotIn('</script', encoded.lower())
        self.assertEqual(json.loads(encoded), value)

    def test_template_replacement_is_single_pass(self):
        rendered = render_template(
            '<title>__TITLE__</title><main>__NOTEBLOCK__</main>',
            {'__TITLE__': '__NOTEBLOCK__', '__NOTEBLOCK__': '<p>trusted generated markup</p>'},
        )
        self.assertEqual(
            rendered,
            '<title>__NOTEBLOCK__</title><main><p>trusted generated markup</p></main>',
        )

    def test_missing_template_token_replacement_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'missing template replacements'):
            render_template('<p>__TITLE__</p><p>__NOTE__</p>', {'__TITLE__': 'safe'})

    def test_generated_preview_escapes_untrusted_model_name_title_note_and_spec(self):
        with tempfile.TemporaryDirectory(prefix='preview-xss-') as temp_dir:
            temp = Path(temp_dir)
            model = temp / 'hostile.3mf'
            preview = temp / 'preview.html'
            spec = temp / 'spec.json'

            scene = trimesh.Scene()
            scene.add_geometry(
                trimesh.creation.box(), geom_name='safe_geometry', node_name='safe_part'
            )
            transform = trimesh.transformations.translation_matrix([5, 0, 0])
            scene.graph.update(
                frame_to='</script><script>window.__model_xss=1</script>',
                matrix=transform,
                geometry='safe_geometry',
            )
            scene.export(model)
            spec.write_text(json.dumps({
                '</td><script>window.__spec_xss=1</script>':
                '</td><script>window.__spec_value_xss=1</script>'
            }), encoding='utf-8')

            title = '</title><script>window.__title_xss=1</script> __NOTEBLOCK__'
            note = '</p><script>window.__note_xss=1</script> __SPECBLOCK__'
            result = subprocess.run(
                [
                    sys.executable, str(SCRIPTS / 'make_preview.py'), str(model),
                    '--out', str(preview), '--title', title, '--note', note,
                    '--spec', str(spec),
                ],
                capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            page = preview.read_text(encoding='utf-8')

            self.assertIn(r'\u003c/script\u003e', page)
            self.assertNotIn('</script><script>window.__model_xss', page)
            self.assertIn('&lt;/title&gt;&lt;script&gt;', page)
            self.assertIn('&lt;/p&gt;&lt;script&gt;', page)
            self.assertIn('&lt;/td&gt;&lt;script&gt;', page)
            # Placeholder-looking user text must remain literal after substitution.
            self.assertIn('__NOTEBLOCK__', page)
            self.assertIn('__SPECBLOCK__', page)

            if importlib.util.find_spec('playwright') and (shutil.which('chromium') or shutil.which('google-chrome')):
                from playwright.sync_api import sync_playwright
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(
                        headless=True,
                        executable_path=shutil.which('chromium') or shutil.which('google-chrome'),
                        args=['--no-sandbox', '--disable-dev-shm-usage'],
                    )
                    try:
                        browser_page = browser.new_page()
                        browser_page.set_content(page, wait_until='domcontentloaded', timeout=15000)
                        browser_page.wait_for_timeout(250)
                        injected = browser_page.evaluate('''() => ({
                            model: window.__model_xss === 1,
                            title: window.__title_xss === 1,
                            note: window.__note_xss === 1,
                            spec: window.__spec_xss === 1,
                            specValue: window.__spec_value_xss === 1
                        })''')
                        self.assertFalse(any(injected.values()), injected)
                    finally:
                        browser.close()


if __name__ == '__main__':
    unittest.main()
