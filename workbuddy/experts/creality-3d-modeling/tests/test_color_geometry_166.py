"""Regressions for transformed previews and boundary-conforming face colors."""
import io
import json
from pathlib import Path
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
import colorize_3mf as color
import three_mf_color as reader

try:
    import lib3mf
except ImportError:
    lib3mf = None


class TransformTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.mesh = trimesh.creation.box((2, 4, 6))

    def fixture(self, transforms, nested=False):
        data = color.build_pure([(self.mesh, np.zeros(len(self.mesh.faces), dtype=int))],
                                [('Red', 'FF0000')], 'box')
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = {n: archive.read(n) for n in archive.namelist()}
        root = ET.fromstring(entries[color.MODEL_PART])
        ns = '{%s}' % color.CORE
        build = root.find(ns + 'build')
        build.clear()
        if nested:
            resources = root.find(ns + 'resources')
            parent_id = '2'
            for i, transform in enumerate(transforms[:-1], start=3):
                obj = ET.SubElement(resources, ns + 'object', {'id': str(i), 'type': 'model'})
                components = ET.SubElement(obj, ns + 'components')
                ET.SubElement(components, ns + 'component',
                              {'objectid': parent_id, 'transform': transform})
                parent_id = str(i)
            ET.SubElement(build, ns + 'item',
                          {'objectid': parent_id, 'transform': transforms[-1]})
        else:
            for transform in transforms:
                ET.SubElement(build, ns + 'item', {'objectid': '2', 'transform': transform})
        entries[color.MODEL_PART] = ET.tostring(root, encoding='utf-8', xml_declaration=True)
        path = self.root / 'transform.3mf'
        with zipfile.ZipFile(path, 'w') as archive:
            for name, value in entries.items():
                archive.writestr(name, value)
        return path

    def assert_vertices(self, parts, expected):
        self.assertIsNotNone(parts)
        actual = np.vstack([np.asarray(p['verts']).reshape(-1, 3) for p in parts])
        np.testing.assert_allclose(np.unique(actual, axis=0), np.unique(expected, axis=0), atol=1e-4)

    def test_pure_translation_and_repeated_build_instances(self):
        path = self.fixture(['1 0 0 0 1 0 0 0 1 30 7 0',
                             '1 0 0 0 1 0 0 0 1 -20 0 9'])
        with mock.patch.dict(sys.modules, {'lib3mf': None}):
            parts = reader.read_3mf_parts(path)
        self.assertEqual(len(parts), 2)
        self.assert_vertices(parts, np.vstack([self.mesh.vertices + [30, 7, 0],
                                              self.mesh.vertices + [-20, 0, 9]]))

    def test_pure_rotation_nonuniform_scale_and_translation(self):
        path = self.fixture(['0 2 0 -3 0 0 0 0 4 30 7 9'])
        expected = self.mesh.vertices @ np.array([[0, 2, 0], [-3, 0, 0], [0, 0, 4]]) + [30, 7, 9]
        self.assert_vertices(reader._read_pure(path), expected)

    def test_pure_invalid_transform_is_not_rendered_at_identity(self):
        for transform in ('1 0 0', '1 0 0 0 1 0 0 0 1 nan 0 0'):
            with self.subTest(transform=transform):
                self.assertIsNone(reader._read_pure(self.fixture([transform])))

    def test_reflection_keeps_outward_winding(self):
        path = self.fixture(['-1 0 0 0 1 0 0 0 1 30 7 9'])
        backends = [reader._read_pure]
        if lib3mf:
            backends.append(reader.read_3mf_parts)
        for backend in backends:
            with self.subTest(backend=backend.__name__):
                parts = backend(path)
                self.assert_vertices(parts, self.mesh.vertices * [-1, 1, 1] + [30, 7, 9])
                part = parts[0]
                mesh = trimesh.Trimesh(vertices=np.asarray(part['verts']).reshape(-1, 3),
                                       faces=np.asarray(part['idx']).reshape(-1, 3), process=True)
                self.assertTrue(mesh.is_watertight)
                self.assertAlmostEqual(mesh.volume, self.mesh.volume)

    @unittest.skipUnless(lib3mf, 'lib3mf is required for SDK transform checks')
    def test_sdk_transform_fields(self):
        transform = lib3mf.Transform()
        values = np.array([[0, 2, 0], [-3, 0, 0], [0, 0, 4], [30, 7, 9]])
        for i in range(4):
            for j in range(3):
                transform.Fields[i][j] = float(values[i, j])
        actual = reader._apply(self.mesh.vertices, reader._to_rgba_matrix(transform))
        np.testing.assert_allclose(actual, self.mesh.vertices @ values[:3] + values[3])

    @unittest.skipUnless(lib3mf, 'lib3mf is required for SDK transform checks')
    def test_sdk_translated_build_does_not_use_fallback(self):
        path = self.fixture(['1 0 0 0 1 0 0 0 1 30 7 9'])
        with mock.patch.object(reader, '_read_pure', side_effect=AssertionError('SDK fallback')):
            parts = reader.read_3mf_parts(path)
        self.assert_vertices(parts, self.mesh.vertices + [30, 7, 9])

    @unittest.skipUnless(lib3mf, 'lib3mf is required for SDK transform checks')
    def test_sdk_rotation_scale_and_repeated_instances(self):
        path = self.fixture(['0 2 0 -3 0 0 0 0 4 30 7 9',
                             '1 0 0 0 1 0 0 0 1 -20 0 9'])
        expected = np.vstack([self.mesh.vertices @ np.array([[0, 2, 0], [-3, 0, 0], [0, 0, 4]]) + [30, 7, 9],
                              self.mesh.vertices + [-20, 0, 9]])
        with mock.patch.object(reader, '_read_pure', side_effect=AssertionError('SDK fallback')):
            parts = reader.read_3mf_parts(path)
        self.assertEqual(len(parts), 2)
        self.assert_vertices(parts, expected)

    @unittest.skipUnless(lib3mf, 'lib3mf is required for SDK transform checks')
    def test_sdk_nested_component_transform_order(self):
        path = self.fixture(['1 0 0 0 1 0 0 0 1 10 0 0',
                             '0 1 0 -1 0 0 0 0 1 0 0 0',
                             '1 0 0 0 1 0 0 0 1 30 7 9'], nested=True)
        expected = (self.mesh.vertices + [10, 0, 0]) @ np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]]) + [30, 7, 9]
        with mock.patch.object(reader, '_read_pure', side_effect=AssertionError('SDK fallback')):
            parts = reader.read_3mf_parts(path)
        self.assert_vertices(parts, expected)


class ColorBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.mesh = trimesh.creation.box((20, 20, 20))
        self.source = self.root / 'box.stl'
        self.mesh.export(self.source)
        self.palette = [('Red', 'FF0000'), ('White', 'FFFFFF'), ('Blue', '0000FF')]

    def export(self, mode, **kwargs):
        output = self.root / 'colored.3mf'
        color.colorize(self.source, output, self.palette, mode, None, 4, 'boundary', **kwargs)
        with zipfile.ZipFile(output) as archive:
            root = ET.fromstring(archive.read(color.MODEL_PART))
        ns = {'m': color.CORE}
        triangles_by_color = {}
        all_meshes = []
        for obj in root.findall('.//m:object', ns):
            vertices = np.array([[float(v.get(a)) for a in 'xyz']
                                 for v in obj.findall('m:mesh/m:vertices/m:vertex', ns)])
            faces = []
            for triangle in obj.findall('m:mesh/m:triangles/m:triangle', ns):
                face = [int(triangle.get(a)) for a in ('v1', 'v2', 'v3')]
                pid = triangle.get('pid', obj.get('pid'))
                palette = root.find(".//m:basematerials[@id='%s']" % pid, ns)
                index = int(triangle.get('p1', obj.get('pindex', '0')))
                rgb = palette.findall('m:base', ns)[index].get('displaycolor')[1:7].upper()
                triangles_by_color.setdefault(rgb, []).append(vertices[face])
                faces.append(face)
            all_meshes.append(trimesh.Trimesh(vertices=vertices, faces=faces, process=True))
        mesh = trimesh.util.concatenate(all_meshes)
        expected = trimesh.load(self.source)
        self.assertTrue(mesh.is_watertight)
        self.assertTrue(mesh.is_winding_consistent)
        np.testing.assert_allclose(mesh.bounds, expected.bounds, atol=1e-6)
        # 3MF XML writes six decimal places, while the SDK uses float32.
        self.assertLessEqual(abs(mesh.volume - expected.volume), expected.area * 1e-6)
        self.assertEqual(len(mesh.split()), len(expected.split()))
        return {rgb: np.asarray(tris) for rgb, tris in triangles_by_color.items()}

    def test_axis_cut_has_no_cross_boundary_triangles(self):
        for axis in 'xyz':
            with self.subTest(axis=axis):
                triangles = self.export('axis', axis=axis, cuts=[0.0])
                i = 'xyz'.index(axis)
                self.assertLessEqual(triangles['FF0000'][:, :, i].max(), 1e-6)
                self.assertGreaterEqual(triangles['FFFFFF'][:, :, i].min(), -1e-6)
                self.assertAlmostEqual(trimesh.triangles.area(triangles['FF0000']).sum(), 1200.0)
                self.assertAlmostEqual(trimesh.triangles.area(triangles['FFFFFF']).sum(), 1200.0)

    def test_multiple_axis_cuts_preserve_middle_band(self):
        triangles = self.export('axis', axis='z', cuts=[-3.0, 4.0])
        self.assertLessEqual(triangles['FF0000'][:, :, 2].max(), -3.0 + 1e-6)
        middle = triangles['FFFFFF'][:, :, 2]
        self.assertGreaterEqual(middle.min(), -3.0 - 1e-6)
        self.assertLessEqual(middle.max(), 4.0 + 1e-6)
        self.assertGreaterEqual(triangles['0000FF'][:, :, 2].min(), 4.0 - 1e-6)

    def test_zones_box_and_first_match_priority(self):
        rules = self.root / 'zones.json'
        rules.write_text(json.dumps({'default_group': 0, 'zones': [
            {'group': 1, 'box': [-4, -3, -20, 4, 3, 20]},
            {'group': 2, 'axis': 'x', 'min': 0}]}), encoding='utf-8')
        triangles = self.export('zones', zones=rules)
        inside = triangles['FFFFFF']
        self.assertGreaterEqual(inside[:, :, 0].min(), -4.0 - 1e-6)
        self.assertLessEqual(inside[:, :, 0].max(), 4.0 + 1e-6)
        self.assertGreaterEqual(inside[:, :, 1].min(), -3.0 - 1e-6)
        self.assertLessEqual(inside[:, :, 1].max(), 3.0 + 1e-6)
        self.assertAlmostEqual(trimesh.triangles.area(inside).sum(), 96.0)
        self.assertGreaterEqual(triangles['0000FF'][:, :, 0].min(), -1e-6)

    def test_bands_boundaries_do_not_cross_faces(self):
        triangles = self.export('bands')
        z = self.mesh.triangles_center[:, 2]
        cuts = np.quantile(z, [1 / 3, 2 / 3])
        self.assertLessEqual(triangles['FF0000'][:, :, 2].max(), cuts[0] + 1e-6)
        self.assertGreaterEqual(triangles['FFFFFF'][:, :, 2].min(), cuts[0] - 1e-6)
        self.assertLessEqual(triangles['FFFFFF'][:, :, 2].max(), cuts[1] + 1e-6)
        self.assertGreaterEqual(triangles['0000FF'][:, :, 2].min(), cuts[1] - 1e-6)

    def test_boundary_through_existing_vertices_and_edges(self):
        self.mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 4, [0, 0, 1]))
        self.mesh.export(self.source)
        triangles = self.export('axis', axis='x', cuts=[0.0])
        self.assertLessEqual(triangles['FF0000'][:, :, 0].max(), 1e-6)
        self.assertGreaterEqual(triangles['FFFFFF'][:, :, 0].min(), -1e-6)

    def test_boundary_refinement_keeps_separate_objects(self):
        other = self.mesh.copy()
        other.apply_translation([30, 0, 0])
        self.mesh = trimesh.util.concatenate([self.mesh, other])
        self.mesh.export(self.source)
        self.export('axis', axis='z', cuts=[0.0])

    def test_pure_writer_boundary_and_validation_report(self):
        with mock.patch.dict(sys.modules, {'lib3mf': None, 'lxml': None}):
            triangles = self.export('axis', axis='z', cuts=[0.0])
        self.assertLessEqual(triangles['FF0000'][:, :, 2].max(), 1e-6)
        self.assertGreaterEqual(triangles['FFFFFF'][:, :, 2].min(), -1e-6)
        report = json.loads((self.root / 'colored.3mf.validation.json').read_text(encoding='utf-8'))
        self.assertEqual(report['color']['backend'], 'pure-python')
        self.assertEqual(report['format_validation']['materials_roundtrip'], 'pass')

    def test_nonfinite_cut_and_zone_bounds_are_rejected(self):
        for cut in (float('nan'), float('inf')):
            with self.subTest(cut=cut), self.assertRaises(ValueError):
                self.export('axis', cuts=[cut])
        rules = self.root / 'zones.json'
        rules.write_text(json.dumps({'zones': [{'group': 1, 'axis': 'z', 'min': float('nan')}]}))
        with self.assertRaises(ValueError):
            self.export('zones', zones=rules)


if __name__ == '__main__':
    unittest.main()
