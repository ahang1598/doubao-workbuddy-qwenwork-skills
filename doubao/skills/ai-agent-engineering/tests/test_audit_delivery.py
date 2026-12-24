import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'audit_delivery.py'
SPEC = importlib.util.spec_from_file_location('delivery_audit', SCRIPT)
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


class DeliveryAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def check(self, contents, fmt='text', name='artifact.txt'):
        (self.root / name).write_text(contents, encoding='utf-8')
        return M.audit(self.root, {'files': [{'path': name, 'format': fmt}]})

    def test_valid_text(self):
        self.assertTrue(self.check('hello')['passed'])

    def test_json_duplicate_key(self):
        self.assertFalse(self.check('{"a":1,"a":2}', 'json')['passed'])

    def test_json_nonfinite(self):
        self.assertFalse(self.check('{"x":NaN}', 'json')['passed'])

    def test_valid_jsonl(self):
        result = self.check('{"x":1}\n{"x":2}\n', 'jsonl')
        self.assertTrue(result['passed'])
        self.assertEqual(result['files'][0]['records'], 2)

    def test_jsonl_blank_line(self):
        self.assertFalse(self.check('{}\n\n{}', 'jsonl')['passed'])

    def test_csv_width(self):
        self.assertFalse(self.check('a,b\n1,2,3\n', 'csv')['passed'])

    def test_csv_duplicate_header(self):
        self.assertFalse(self.check('a,a\n1,2\n', 'csv')['passed'])

    def test_csv_valid_quotes(self):
        self.assertTrue(self.check('a,b\n"x,y",2\n', 'csv')['passed'])

    def test_python_parse_not_execute(self):
        self.assertTrue(self.check('raise RuntimeError("not executed")', 'python')['passed'])

    def test_python_syntax_error(self):
        self.assertFalse(self.check('def broken(', 'python')['passed'])

    def test_empty(self):
        self.assertFalse(self.check('')['passed'])

    def test_missing(self):
        self.assertFalse(M.audit(self.root, {'files': [{'path': 'missing', 'format': 'text'}]})['passed'])

    def test_path_escape(self):
        for name in ['../outside', '/absolute', 'a/../../outside']:
            with self.subTest(name=name):
                self.assertFalse(M.audit(self.root, {'files': [{'path': name, 'format': 'text'}]})['passed'])

    def test_symlink_escape(self):
        (self.root / 'escape').symlink_to('/etc/hosts')
        self.assertFalse(M.audit(self.root, {'files': [{'path': 'escape', 'format': 'text'}]})['passed'])

    def test_duplicate_path(self):
        self.check('hi')
        item = {'path': 'artifact.txt', 'format': 'text'}
        self.assertFalse(M.audit(self.root, {'files': [item, item]})['passed'])

    def test_empty_manifest(self):
        with self.assertRaises(ValueError):
            M.audit(self.root, {'files': []})

    def test_zip_traversal(self):
        with zipfile.ZipFile(self.root / 'unsafe.zip', 'w') as archive:
            archive.writestr('../escape.txt', 'data')
        self.assertFalse(M.audit(self.root, {'files': [{'path': 'unsafe.zip', 'format': 'zip'}]})['passed'])

    def test_no_content_in_error(self):
        result = self.check('{"synthetic-secret": invalid}', 'json')
        self.assertNotIn('synthetic-secret', json.dumps(result))

    def test_invalid_format_type(self):
        for fmt in [[], {}, None, 12]:
            with self.subTest(fmt=fmt):
                result = M.audit(self.root, {'files': [{'path': 'missing', 'format': fmt}]})
                self.assertFalse(result['passed'])
                self.assertEqual(result['files'][0]['status'], 'FAIL')

    def test_cli_nonzero_on_missing(self):
        manifest = self.root / 'manifest.json'
        manifest.write_text(json.dumps({'files': [{'path': 'missing', 'format': 'text'}]}))
        proc = subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.root), '--manifest', str(manifest)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(json.loads(proc.stdout)['passed'])


if __name__ == '__main__':
    unittest.main()
