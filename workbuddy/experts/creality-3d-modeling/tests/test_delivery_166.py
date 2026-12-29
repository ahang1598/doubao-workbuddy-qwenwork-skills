"""Integration regressions for the 1.6.6 delivery fixes."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
import xml.etree.ElementTree as ET

import numpy as np
import trimesh

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/sdf-modeling/scripts'
sys.path.insert(0, str(SCRIPTS))
from package_delivery import package
import colorize_3mf as color


class Delivery166Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'box.stl'
        trimesh.creation.box((10, 20, 30)).export(self.source)
        self.out = self.root / 'parts.3mf'

    def export_parts(self, names='part,part,part_2', scale='1'):
        return subprocess.run([sys.executable, str(SCRIPTS / 'parts_to_3mf.py'),
            str(self.source), str(self.source), str(self.source), '--names', names,
            '--scale=' + scale, '--out', str(self.out)], capture_output=True, text=True)

    def test_multi_object_export_validation_and_package(self):
        result = self.export_parts()
        self.assertEqual(result.returncode, 0, result.stderr)
        back = trimesh.load_scene(self.out)
        self.assertEqual(set(back.geometry), {'part', 'part_3', 'part_2'})
        report_path = self.out.with_suffix('.3mf.validation.json')
        report = json.loads(report_path.read_text(encoding='utf-8'))
        self.assertEqual(report['status'], 'unverified')
        self.assertTrue(report['checks'])
        with contextlib.redirect_stdout(io.StringIO()):
            package([self.out], self.root / 'delivery.zip', validation=report_path)
        self.assertTrue((self.root / 'delivery.zip').exists())

    def test_empty_name_rejected_before_export(self):
        result = self.export_parts(names='part, ,other')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('must not be empty', result.stderr)
        self.assertFalse(self.out.exists())

    def test_invalid_scales_rejected_before_export(self):
        for scale in ('0', '-1', 'nan', 'inf', '-inf'):
            with self.subTest(scale=scale):
                result = self.export_parts(scale=scale)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('positive finite', result.stderr)
                self.assertFalse(self.out.exists())

    def test_scaled_final_mesh_is_validated(self):
        result = self.export_parts(scale='2')
        self.assertEqual(result.returncode, 0, result.stderr)
        back = trimesh.load_scene(self.out)
        for mesh in back.geometry.values():
            np.testing.assert_allclose(mesh.extents, [20, 40, 60])
        report = json.loads(self.out.with_suffix('.3mf.validation.json').read_text(encoding='utf-8'))
        dims = [c for c in report['checks'] if c['name'].endswith('.design_dimensions')]
        self.assertEqual(len(dims), 3)
        self.assertTrue(all(c['status'] == 'pass' for c in dims))

    def test_sources_include_transitive_modules_and_reproduction_files(self):
        target = self.root / 'sources.zip'
        with contextlib.redirect_stdout(io.StringIO()):
            package([SCRIPTS / 'colorize_3mf.py'], target)
        with zipfile.ZipFile(target) as archive:
            names = {Path(n).name for n in archive.namelist()}
            self.assertTrue({'colorize_3mf.py', 'mesh_io.py', 'mesh_validation.py',
                             'stl_to_3mf.py', 'requirements.txt', 'REPRODUCE.md'} <= names)
            archive.extractall(self.root / 'unpacked')
        result = subprocess.run([sys.executable, 'colorize_3mf.py', '--help'],
                                cwd=self.root / 'unpacked/sources', capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_colored_pure_output_roundtrip_and_package(self):
        with mock.patch.dict(sys.modules, {'lib3mf': None, 'lxml': None}):
            output, info = color.colorize(self.source, self.out,
                [('Red', 'E83030'), ('White', 'F5F5F0')], 'bands', 2, 4, 'test')
        self.assertEqual(info['backend'], 'pure-python')
        from three_mf_color import read_3mf_parts
        with mock.patch.dict(sys.modules, {'lib3mf': None, 'lxml': None}):
            self.assertEqual({p['color'].upper() for p in read_3mf_parts(output)},
                             {'#E83030', '#F5F5F0'})
        report = json.loads(Path(str(output) + '.validation.json').read_text(encoding='utf-8'))
        self.assertEqual(report['format_validation']['materials_roundtrip'], 'pass')
        with contextlib.redirect_stdout(io.StringIO()):
            package([output], self.root / 'colored.zip', validation=str(output) + '.validation.json')

    def test_invalid_material_output_is_not_published(self):
        def invalid_archive(mesh, groups, colors, title):
            # Corrupt the actual post-refinement output, keeping geometry valid
            # so this regression still isolates material-index rejection.
            data = color.build_pure(color.component_parts(mesh, groups), colors, title)
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                entries = {n: archive.read(n) for n in archive.namelist()}
            root = ET.fromstring(entries[color.MODEL_PART])
            root.find('.//{%s}triangle' % color.CORE).set('p1', '999')
            entries[color.MODEL_PART] = ET.tostring(root)
            payload = io.BytesIO()
            with zipfile.ZipFile(payload, 'w') as archive:
                for name, content in entries.items():
                    archive.writestr(name, content)
            return payload.getvalue(), 'pure-python'

        with mock.patch.object(color, 'build_archive', side_effect=invalid_archive):
            with self.assertRaisesRegex(ValueError, 'material index'):
                color.colorize(self.source, self.out, [('Red', 'E83030'), ('White', 'F5F5F0')], 'bands', 2, 4, 'test')
        self.assertFalse(self.out.exists())
        self.assertFalse(Path(str(self.out) + '.validation.json').exists())

    def test_changed_geometry_is_rejected_on_color_roundtrip(self):
        mesh = trimesh.load(self.source)
        groups = np.zeros(len(mesh.faces), dtype=np.int64)
        parts = color.component_parts(mesh, groups)
        shifted = mesh.copy(); shifted.apply_translation([1, 0, 0])
        data = color.build_pure(color.component_parts(shifted, groups), [('Red', 'E83030')], 'test')
        with self.assertRaisesRegex(ValueError, 'geometry round-trip'):
            color.validate_colored_output(data, parts, [('Red', 'E83030')])


if __name__ == '__main__':
    unittest.main()
