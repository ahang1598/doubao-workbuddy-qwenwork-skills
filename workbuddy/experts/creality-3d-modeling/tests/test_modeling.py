"""Regression checks for geometric evidence, scene transforms and file delivery."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile
import xml.etree.ElementTree as ET

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/sdf-modeling/scripts'
sys.path.insert(0, str(SCRIPTS))
import sdf_check
import sdf_plate_legs
from make_preview import load_stl_bytes
from mesh_validation import validate_mesh, require_valid, artifact_hashes
from package_delivery import package
from stl_to_3mf import export_3mf, validate_archive, CORE, REL, THUMB_REL, THUMB


class SamplingTests(unittest.TestCase):
    def test_empty_outline_is_not_a_bounding_box(self):
        with self.assertRaises(ValueError):
            sdf_check.outline_extent(lambda x, y, z: np.ones_like(x), 10, 10, 5)

    def test_clipped_outline_rejected(self):
        with self.assertRaises(ValueError):
            sdf_check.outline_extent(lambda x, y, z: -np.ones_like(x), 10, 10, 5)

    def test_nonfinite_field_rejected(self):
        with self.assertRaises(ValueError):
            sdf_check.outline_extent(lambda x, y, z: np.full_like(x, np.nan), 10, 10, 5)

    def test_equivalent_diameter_does_not_certify_thin_wall(self):
        field = lambda x, y, z: np.maximum(np.abs(x) - 50, np.abs(y) - .1)
        result = sdf_check.equivalent_section_diameters(field, 50, 1, [5], step=.05)
        self.assertGreater(result[0][1], 4.5)
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter('always')
            sdf_check.min_feature_diameter(field, 50, 1, [5])
            self.assertTrue(any('NOT wall thickness' in str(w.message) for w in captured))

    def test_highest_interval_with_multiple_slabs(self):
        def field(x, y, z):
            return np.minimum(np.maximum(-z, z - 1), np.maximum(4 - z, z - 5))
        height = sdf_check.highest_solid_z(field, np.array([0.]), np.array([0.]), 6)
        np.testing.assert_allclose(height, [5.], atol=1e-6)

    def test_missing_solid_does_not_pass_bulge_check(self):
        with self.assertRaises(ValueError):
            sdf_check.report_top_bulge(lambda x, y, z: np.ones_like(x),
                lambda x, y: np.ones_like(x, dtype=bool), lambda x, y: np.full_like(x, 10),
                20, 20, 10, n=10, verbose=False)

    def test_rejection_sampler_is_bounded(self):
        with self.assertRaises(ValueError):
            sdf_check.report_top_bulge(lambda x, y, z: -np.ones_like(x),
                lambda x, y: np.zeros_like(x, dtype=bool), lambda x, y: x,
                20, 20, 10, n=10, verbose=False)

    def test_leg_bottom_splays_outward(self):
        p = dict(sdf_plate_legs.P, blend=0.)
        x, y = p['leg_inset_x'] + p['leg_splay_x'], p['leg_inset_y'] + p['leg_splay_y']
        self.assertLess(sdf_plate_legs.build_sdf(p, x, y, .1), 0)
        self.assertGreater(sdf_plate_legs.build_sdf(p, p['leg_inset_x'], p['leg_inset_y'], .1), 0)


class GeometryTests(unittest.TestCase):
    def test_closed_mesh_still_has_unverified_engineering(self):
        result = validate_mesh(trimesh.creation.box((10, 20, 30)), [10, 20, 30])
        self.assertTrue(result['delivery_allowed'])
        self.assertEqual(result['geometry_status'], 'pass')
        self.assertEqual(result['status'], 'unverified')
        self.assertEqual(next(c['status'] for c in result['checks'] if c['name'] == 'minimum_wall_thickness'), 'unverified')

    def test_open_mesh_is_blocked(self):
        mesh = trimesh.creation.box()
        mesh.update_faces(np.arange(len(mesh.faces) - 1))
        with self.assertRaises(ValueError):
            require_valid(validate_mesh(mesh))

    def test_dimension_mismatch_is_blocked(self):
        with self.assertRaises(ValueError):
            require_valid(validate_mesh(trimesh.creation.box((10, 20, 30)), [10, 20, 31], .1))

    def test_component_expectation_is_explicit(self):
        a, b = trimesh.creation.box(), trimesh.creation.box()
        b.apply_translation([3, 0, 0])
        mesh = trimesh.util.concatenate([a, b])
        self.assertFalse(validate_mesh(mesh)['delivery_allowed'])
        self.assertTrue(validate_mesh(mesh, expected_components=2)['delivery_allowed'])


class FileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.stl = self.directory / 'box.stl'
        trimesh.creation.box((10, 20, 30)).export(self.stl)

    def report(self):
        report = validate_mesh(trimesh.load(self.stl))
        report['artifacts'] = artifact_hashes([self.stl])
        path = self.directory / 'box.validation.json'
        path.write_text(json.dumps(report))
        return path

    @unittest.skipUnless(importlib.util.find_spec('lxml'), 'lxml is required for 3MF export checks')
    def test_3mf_metadata_thumbnail_and_geometry_roundtrip(self):
        output = self.directory / 'box.3mf'
        export_3mf(self.stl, output, title='A & B <测试>', author='甲 & 乙')
        entries = validate_archive(output.read_bytes())
        root = ET.fromstring(next(v for k, v in entries.items() if k.endswith('.model')))
        self.assertEqual(next(e.text for e in root.findall(f'{{{CORE}}}metadata') if e.attrib['name'] == 'Title'), 'A & B <测试>')
        rels = ET.fromstring(entries['_rels/.rels'])
        self.assertTrue(any(e.attrib.get('Type') == THUMB_REL and e.attrib.get('Target').lstrip('/') == THUMB for e in rels))
        scene = trimesh.load_scene(output)
        np.testing.assert_allclose(scene.to_mesh().extents, [10, 20, 30])
        self.assertTrue(output.with_suffix('.3mf.validation.json').exists())

    @unittest.skipUnless(importlib.util.find_spec('lxml'), 'lxml is required for 3MF scene export checks')
    def test_scene_instances_keep_transforms_and_copies(self):
        scene = trimesh.Scene()
        scene.add_geometry(trimesh.creation.box((2, 4, 6)), geom_name='box', node_name='first')
        transform = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1])
        transform[:3, 3] = [30, 7, 0]
        scene.graph.update(frame_to='second', matrix=transform, geometry='box')
        source = self.directory / 'instances.3mf'
        scene.export(source)
        actual = trimesh.load(io.BytesIO(load_stl_bytes(source)), file_type='stl')
        expected = scene.to_mesh()
        self.assertEqual(len(actual.faces), 24)
        np.testing.assert_allclose(actual.bounds, expected.bounds, atol=1e-5)

    def test_preview_escapes_notes_and_reports_original_axis_order(self):
        output = self.directory / 'preview.html'
        subprocess.run([sys.executable, str(SCRIPTS / 'make_preview.py'), str(self.stl),
                        '--out', str(output), '--note', '<script>alert(1)</script>'], check=True, capture_output=True)
        text = output.read_text()
        self.assertNotIn('<script>alert(1)</script>', text)
        self.assertIn('&lt;script&gt;', text)
        self.assertIn('size.z.toFixed(1)', text)
        self.assertIn('工程可打印性待验证', text)
        self.assertIn('预览加载失败', text)

    def test_package_includes_sources_and_evidence(self):
        report = self.report()
        output = self.directory / 'delivery.zip'
        with contextlib.redirect_stdout(io.StringIO()):
            package([self.stl, SCRIPTS / 'sdf_plate_legs.py'], output, validation=report)
        with zipfile.ZipFile(output) as archive:
            self.assertIn('delivery/box.validation.json', archive.namelist())
            self.assertIn('delivery/sdf_plate_legs.py', archive.namelist())

    def test_failed_report_is_blocked(self):
        report = self.report()
        data = json.loads(report.read_text()); data['delivery_allowed'] = False
        report.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            package([self.stl], self.directory / 'delivery.zip', validation=report)

    def test_stale_report_is_blocked(self):
        report = self.report()
        trimesh.creation.box((11, 20, 30)).export(self.stl)
        with self.assertRaises(ValueError):
            package([self.stl], self.directory / 'delivery.zip', validation=report)

    def test_duplicate_archive_names_are_blocked(self):
        other = self.directory / 'other'; other.mkdir()
        duplicate = other / self.stl.name; duplicate.write_bytes(self.stl.read_bytes())
        with self.assertRaises(ValueError):
            package([self.stl, duplicate], self.directory / 'delivery.zip')

    def test_generator_rejects_disconnected_model_without_export(self):
        output = self.directory / 'disconnected'
        result = subprocess.run([sys.executable, str(SCRIPTS / 'sdf_plate_legs.py'),
            '--outdir', str(output), '--leg_top_z', '10', '--res', '2', '--no-check',
            '--target_tris', '0'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((output / 'plate_legs_riser.stl').exists())
        evidence = json.loads((output / 'plate_legs_riser.validation.json').read_text())
        self.assertFalse(evidence['delivery_allowed'])
        self.assertEqual(next(c['value'] for c in evidence['checks'] if c['name'] == 'connected_components'), 5)

    def test_generator_rejects_invalid_step(self):
        result = subprocess.run([sys.executable, str(SCRIPTS / 'sdf_plate_legs.py'),
            '--outdir', str(self.directory / 'invalid'), '--res', '0'], capture_output=True)
        self.assertNotEqual(result.returncode, 0)


try:
    import lib3mf
except ImportError:  # colour support degrades, geometry checks still run
    lib3mf = None


def _colored_3mf(path):
    """Author a two-part 3MF, one base material each."""
    wrapper = lib3mf.Wrapper()
    model = wrapper.CreateModel()
    group = model.AddBaseMaterialGroup()
    red = group.AddMaterial('Red', lib3mf.Color(230, 40, 40, 255))
    green = group.AddMaterial('Green', lib3mf.Color(40, 190, 80, 255))
    gid = group.GetResourceID()
    corners = ((0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0),
               (0, 0, 5), (10, 0, 5), (10, 10, 5), (0, 10, 5))
    tris = ((0, 2, 1), (0, 3, 2), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
            (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7), (4, 5, 6), (4, 6, 7))
    for name, offset, index in (('red', 0.0, red), ('green', 20.0, green)):
        mesh = model.AddMeshObject()
        mesh.SetName(name)
        for x, y, z in corners:
            p = lib3mf.Position()
            p.Coordinates[0] = float(x) + offset
            p.Coordinates[1] = float(y)
            p.Coordinates[2] = float(z)
            mesh.AddVertex(p)
        for a, b, c in tris:
            t = lib3mf.Triangle()
            t.Indices[0], t.Indices[1], t.Indices[2] = a, b, c
            mesh.AddTriangle(t)
        props = []
        for _ in tris:
            tp = lib3mf.TriangleProperties()
            tp.ResourceID = gid
            tp.PropertyIDs[0] = index
            tp.PropertyIDs[1] = index
            tp.PropertyIDs[2] = index
            props.append(tp)
        mesh.SetAllTriangleProperties(props)
        identity = lib3mf.Transform()
        for axis in range(3):
            identity.Fields[axis][axis] = 1.0
        model.AddBuildItem(mesh, identity)
    model.QueryWriter('3mf').WriteToFile(str(path))


@unittest.skipUnless(lib3mf, 'lib3mf is required for 3MF colour checks')
class ThreeMfColorTests(unittest.TestCase):
    def setUp(self):
        import three_mf_color
        self.reader = three_mf_color

    def test_base_materials_are_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'painted.3mf'
            _colored_3mf(target)
            parts = self.reader.read_3mf_parts(target)
            self.assertEqual(len(parts), 2)
            self.assertEqual({p['color'] for p in parts}, {'#e62828', '#28be50'})
            self.assertEqual({p['name'] for p in parts}, {'red', 'green'})

    def test_object_placement_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'painted.3mf'
            _colored_3mf(target)
            parts = {p['name']: p for p in self.reader.read_3mf_parts(target)}
            xs = [v for v in parts['green']['verts'][0::3]]
            self.assertAlmostEqual(min(xs), 20.0, places=3)

    def test_missing_materials_fall_back_to_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'plain.3mf'
            trimesh.creation.box((20, 10, 5)).export(target)
            self.assertIsNone(self.reader.read_3mf_parts(target))

    def test_unreadable_file_does_not_raise(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(self.reader.read_3mf_parts(Path(tmp) / 'nope.3mf'))


class ColorizeTests(unittest.TestCase):
    """End-to-end color write/read; must pass with and without lib3mf."""

    def test_colored_3mf_roundtrip(self):
        import colorize_3mf
        import three_mf_color
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'box.stl'
            trimesh.creation.box((10, 20, 30)).export(source)
            target = Path(tmp) / 'colored.3mf'
            _, info = colorize_3mf.colorize(
                str(source), str(target), [('Red', 'E83030'), ('White', 'F5F5F0')],
                'bands', 2, 4, 'colored box')
            self.assertEqual(info['groups'], 2)
            self.assertIn(info['backend'], ('lib3mf', 'pure-python'))
            self.assertTrue(Path(str(target) + '.validation.json').exists())
            self.assertTrue(Path(str(target) + '.palette.json').exists())
            parts = three_mf_color.read_3mf_parts(str(target))
            self.assertIsNotNone(parts)
            self.assertEqual(len({part['color'] for part in parts}), 2)

    def test_color_list_is_validated(self):
        import colorize_3mf
        with self.assertRaises(ValueError):
            colorize_3mf.parse_colors('荧光紫', 4)
        with self.assertRaises(ValueError):
            colorize_3mf.parse_colors('红,绿,蓝,黑,白', 4)

    def test_multi_body_exports_independent_objects(self):
        import colorize_3mf
        import three_mf_color
        import xml.etree.ElementTree as ET
        import zipfile
        CORE = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
        ns = {'m': CORE}
        with tempfile.TemporaryDirectory() as tmp:
            a = trimesh.creation.box((10, 10, 10))
            b = trimesh.creation.box((10, 10, 10))
            b.apply_translation((50, 0, 0))
            source = Path(tmp) / 'two.stl'
            trimesh.util.concatenate([a, b]).export(source)
            target = Path(tmp) / 'colored.3mf'
            _, info = colorize_3mf.colorize(
                str(source), str(target), [('Red', 'E83030'), ('White', 'F5F5F0')],
                'parts', None, 4, 'two boxes')
            self.assertEqual(info['objects'], 2)
            with zipfile.ZipFile(target) as archive:
                root = ET.fromstring(archive.read('3D/3dmodel.model'))
            self.assertEqual(len(root.findall('.//m:object', ns)), 2)
            self.assertEqual(len(root.findall('.//m:build/m:item', ns)), 2)
            parts = three_mf_color.read_3mf_parts(str(target))
            self.assertIsNotNone(parts)
            self.assertEqual({p['color'] for p in parts}, {'#e83030', '#f5f5f0'})

    def test_single_body_keeps_single_object(self):
        import colorize_3mf
        import xml.etree.ElementTree as ET
        import zipfile
        CORE = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
        ns = {'m': CORE}
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'box.stl'
            trimesh.creation.box((10, 20, 30)).export(source)
            target = Path(tmp) / 'colored.3mf'
            _, info = colorize_3mf.colorize(
                str(source), str(target), [('Red', 'E83030'), ('White', 'F5F5F0')],
                'bands', 2, 4, 'one box')
            self.assertEqual(info['objects'], 1)
            with zipfile.ZipFile(target) as archive:
                root = ET.fromstring(archive.read('3D/3dmodel.model'))
            self.assertEqual(len(root.findall('.//m:object', ns)), 1)
            self.assertEqual(len(root.findall('.//m:build/m:item', ns)), 1)

    def test_axis_mode_splits_single_body(self):
        import colorize_3mf
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'box.stl'
            trimesh.creation.box((20, 20, 20)).export(source)  # z in [-10, 10]
            target = Path(tmp) / 'colored.3mf'
            _, info = colorize_3mf.colorize(
                str(source), str(target), [('Red', 'E83030'), ('White', 'F5F5F0')],
                'axis', None, 4, 'axis box', axis='z', cuts=[0.0])
            self.assertEqual(info['groups'], 2)
            self.assertIn('z 轴', info['strategy'])

    def test_zones_mode_spatial_rules(self):
        import colorize_3mf
        import three_mf_color
        import json
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'box.stl'
            trimesh.creation.box((20, 20, 20)).export(source)  # z in [-10, 10]
            zones = Path(tmp) / 'zones.json'
            zones.write_text(json.dumps({
                'default_group': 0,
                'zones': [{'group': 1, 'all': [{'axis': 'z', 'min': 0.0}]}],
            }, ensure_ascii=False), encoding='utf-8')
            target = Path(tmp) / 'colored.3mf'
            _, info = colorize_3mf.colorize(
                str(source), str(target), [('White', 'F5F5F0'), ('Blue', '2050D0')],
                'zones', None, 4, 'zoned box', zones=str(zones))
            self.assertEqual(info['groups'], 2)
            parts = three_mf_color.read_3mf_parts(str(target))
            self.assertEqual({p['color'] for p in parts}, {'#f5f5f0', '#2050d0'})

    def test_zone_group_out_of_range_raises(self):
        import colorize_3mf
        import json
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'box.stl'
            trimesh.creation.box((20, 20, 20)).export(source)
            zones = Path(tmp) / 'zones.json'
            zones.write_text(json.dumps({
                'zones': [{'group': 3, 'all': [{'axis': 'z', 'min': 0.0}]}],
            }, ensure_ascii=False), encoding='utf-8')
            target = Path(tmp) / 'colored.3mf'
            with self.assertRaises(ValueError):
                colorize_3mf.colorize(
                    str(source), str(target), [('White', 'F5F5F0'), ('Blue', '2050D0')],
                    'zones', None, 4, 'bad zones', zones=str(zones))


if __name__ == '__main__':
    unittest.main()
