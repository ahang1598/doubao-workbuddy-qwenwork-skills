"""Regression tests for the 1.7.3 functional fixes (items 2-6)."""
from __future__ import annotations

import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
SDF_SCRIPTS = ROOT / 'skills/sdf-modeling/scripts'
MODEL_SCRIPTS = ROOT / 'skills/model-search/scripts'
PRINT_SCRIPTS = ROOT / 'skills/creality-printing/scripts'
sys.path.insert(0, str(SDF_SCRIPTS))
sys.path.insert(0, str(MODEL_SCRIPTS))
sys.path.insert(0, str(PRINT_SCRIPTS))

import assembly_validation as assembly
import download_model
from make_preview import read_scene_parts
from probe_environment import probe


class AssemblyValidation173Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.a = self.root / 'base.stl'
        self.b = self.root / 'lid.stl'
        trimesh.creation.box((10, 10, 10)).export(self.a)
        trimesh.creation.box((4, 4, 4)).export(self.b)
        self.manifest_path = self.root / 'assembly.json'
        self.manifest = {
            'schema_version': 1,
            'units': 'mm',
            'parts': [
                {'name': 'base', 'mesh': 'base.stl'},
                {
                    'name': 'lid', 'mesh': 'lid.stl',
                    'transform': [
                        [1, 0, 0, 20],
                        [0, 1, 0, 0],
                        [0, 0, 1, 0],
                        [0, 0, 0, 1],
                    ],
                },
            ],
            'interfaces': [{
                'part_pair': ['lid', 'base'],
                'expected_clearance_mm': 10.0,
                'clearance_tolerance_mm': 0.2,
                'sample_count': 200,
                'pull_direction': [1, 0, 0],
                'pull_step_mm': 1.0,
                'pull_distance_mm': 2.0,
            }],
        }
        self.manifest_path.write_text(json.dumps(self.manifest), encoding='utf-8')

    def test_assembly_transform_is_applied_and_hash_recorded(self):
        loaded = assembly.load_assembly_parts(self.manifest, self.manifest_path)
        np.testing.assert_allclose(loaded['lid']['mesh'].bounds, [[18, -2, -2], [22, 2, 2]])
        self.assertEqual(len(loaded['lid']['sha256']), 64)

    def test_missing_optional_backends_are_unverified_not_pass(self):
        with mock.patch.object(assembly, '_intersection_volume', side_effect=assembly.BackendUnavailable('manifold3d missing')):
            with mock.patch.object(assembly, '_measure_clearance', side_effect=assembly.BackendUnavailable('rtree missing')):
                with mock.patch.object(assembly, '_pullout_profile', side_effect=assembly.BackendUnavailable('manifold3d missing')):
                    report = assembly.validate_assembly(self.manifest, self.manifest_path)
        self.assertEqual(report['status'], 'unverified')
        interface = report['interfaces'][0]
        self.assertEqual(interface['interference']['status'], 'unverified')
        self.assertEqual(interface['clearance']['status'], 'unverified')
        self.assertEqual(interface['pullout_geometry']['status'], 'unverified')
        self.assertEqual(interface['physical_strength']['status'], 'unverified')

    def test_known_interference_fails_overall_report(self):
        with mock.patch.object(assembly, '_intersection_volume', return_value=0.5):
            with mock.patch.object(assembly, '_measure_clearance', return_value={
                'min_mm': 10.0, 'p05_mm': 10.0, 'mean_mm': 10.0,
                'sample_count_per_part': 200,
            }):
                with mock.patch.object(assembly, '_pullout_profile', return_value={'status': 'pass', 'curve': []}):
                    report = assembly.validate_assembly(self.manifest, self.manifest_path)
        self.assertEqual(report['status'], 'fail')
        self.assertEqual(report['interfaces'][0]['interference']['status'], 'fail')

    def test_geometric_checks_can_pass_while_physical_strength_stays_unverified(self):
        with mock.patch.object(assembly, '_intersection_volume', return_value=0.0):
            with mock.patch.object(assembly, '_measure_clearance', return_value={
                'min_mm': 10.0, 'p05_mm': 10.0, 'mean_mm': 10.0,
                'sample_count_per_part': 200,
            }):
                with mock.patch.object(assembly, '_pullout_profile', return_value={'status': 'pass', 'curve': []}):
                    report = assembly.validate_assembly(self.manifest, self.manifest_path)
        self.assertEqual(report['status'], 'pass')
        self.assertEqual(report['status_scope'], 'requested_geometric_checks_only')
        self.assertEqual(report['interfaces'][0]['physical_strength']['status'], 'unverified')

    def test_declared_interference_is_not_silently_certified(self):
        manifest = json.loads(json.dumps(self.manifest))
        manifest['interfaces'][0]['allow_interference'] = True
        manifest['interfaces'][0]['expected_clearance_mm'] = 0.0
        with mock.patch.object(assembly, '_intersection_volume', return_value=0.5):
            with mock.patch.object(assembly, '_measure_clearance', return_value={
                'min_mm': 0.0, 'p05_mm': 0.0, 'mean_mm': 0.0,
                'sample_count_per_part': 200,
            }):
                with mock.patch.object(assembly, '_pullout_profile', return_value={'status': 'pass', 'curve': []}):
                    report = assembly.validate_assembly(manifest, self.manifest_path)
        self.assertEqual(report['status'], 'unverified')
        self.assertEqual(report['interfaces'][0]['interference']['status'], 'unverified')

    def test_invalid_transform_is_rejected(self):
        bad = json.loads(json.dumps(self.manifest))
        bad['parts'][1]['transform'][3] = [0, 0, 1, 1]
        with self.assertRaises(assembly.AssemblyValidationError):
            assembly.load_assembly_parts(bad, self.manifest_path)


class PreviewScene173Tests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('lxml'), 'lxml required for 3MF scene export')
    def test_scene_nodes_keep_world_transforms_and_repeated_instances(self):
        scene = trimesh.Scene()
        geometry = trimesh.creation.box((2, 4, 6))
        scene.add_geometry(geometry, geom_name='shared_box', node_name='instance_a')
        transform = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1])
        transform[:3, 3] = [30, 7, 0]
        scene.graph.update(frame_to='instance_b', matrix=transform, geometry='shared_box')
        path = Path(tempfile.mktemp(suffix='.3mf'))
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        scene.export(path)

        parts = read_scene_parts(path)
        self.assertEqual(len(parts), 2)
        by_name = {part['name']: part for part in parts}
        for name, expected in {
            'instance_a': np.array([[ -1, -2, -3], [1, 2, 3]]),
            'instance_b': np.array([[28, 6, -3], [32, 8, 3]]),
        }.items():
            vertices = np.asarray(by_name[name]['verts']).reshape(-1, 3)
            np.testing.assert_allclose(np.array([vertices.min(axis=0), vertices.max(axis=0)]), expected, atol=1e-5)

    @unittest.skipUnless(importlib.util.find_spec('lxml'), 'lxml required for 3MF scene export')
    def test_no_material_preview_label_does_not_claim_real_colors(self):
        scene = trimesh.Scene()
        scene.add_geometry(trimesh.creation.box(), geom_name='box', node_name='one')
        transform = np.eye(4); transform[0, 3] = 5
        scene.graph.update(frame_to='two', matrix=transform, geometry='box')
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'parts.3mf'
            output = Path(tmp) / 'preview.html'
            scene.export(source)
            result = subprocess.run(
                [sys.executable, str(SDF_SCRIPTS / 'make_preview.py'), str(source), '--out', str(output)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            page = output.read_text(encoding='utf-8')
            self.assertIn('对象区分色（2 个实例，非真实材料颜色）', page)
            self.assertNotIn('真实材料颜色（2 个对象', page)


class DownloadDetection173Tests(unittest.TestCase):
    def make_zip(self, name='model.stl', content=b'valid model bytes'):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr(name, content)
        return buffer.getvalue()

    def test_html_error_page_with_octet_stream_is_rejected(self):
        self.assertFalse(download_model.looks_like_file(
            'application/octet-stream', b'<!doctype html><html><body>error</body></html>'
        ))

    def test_json_error_page_with_octet_stream_is_rejected(self):
        self.assertFalse(download_model.looks_like_file(
            'application/octet-stream', b'{"code":500,"message":"failed"}'
        ))

    def test_bom_prefixed_json_error_is_rejected(self):
        self.assertFalse(download_model.looks_like_file(
            'application/octet-stream', b'\xef\xbb\xbf{"code":500,"message":"failed"}'
        ))

    def test_non_2xx_payload_is_rejected_even_if_zip(self):
        self.assertFalse(download_model.looks_like_file(
            'application/zip', self.make_zip(), status=500
        ))

    def test_valid_zip_is_accepted_but_corrupt_zip_is_rejected(self):
        raw = self.make_zip()
        self.assertTrue(download_model.looks_like_file('application/octet-stream', raw))
        self.assertFalse(download_model.looks_like_file('application/octet-stream', b'PK\x03\x04broken'))

    def test_zip_without_model_member_is_rejected(self):
        raw = self.make_zip(name='error.txt', content=b'not a model')
        self.assertFalse(download_model.looks_like_file('application/zip', raw))

    def test_binary_stl_is_recognized_by_length(self):
        raw = trimesh.creation.box().export(file_type='stl')
        self.assertEqual(download_model.detect_model_format(raw), 'stl')
        self.assertTrue(download_model.looks_like_file('application/octet-stream', raw))

    def test_unknown_application_payload_is_rejected(self):
        self.assertFalse(download_model.looks_like_file('application/x-download', b'not a model'))

    def test_3mf_zip_is_detected_as_3mf(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr('3D/3dmodel.model', b'<model/>')
        self.assertEqual(download_model.detect_model_format(buffer.getvalue()), '3mf')


class EnvironmentProbe173Tests(unittest.TestCase):
    def test_module_inventory_and_capability_matrix_are_reported(self):
        result = probe()
        for module in ('shapely', 'mapbox_earcut', 'manifold3d', 'networkx', 'PIL', 'rtree'):
            self.assertIn(module, result['modules'])
            self.assertIn('available', result['modules'][module])
            self.assertIn('version', result['modules'][module])
        for capability in (
            'exact_polygon_extrusion', 'mesh_boolean',
            'assembly_clearance_sampling', 'multi_object_3mf_export',
        ):
            self.assertIn(capability, result['capabilities'])
            self.assertIn('available', result['capabilities'][capability])
            self.assertEqual(
                result['capabilities'][capability]['verification_level'],
                'dependency_presence_only',
            )
        self.assertEqual(result['verification_level'], 'dependency_presence_only')


if __name__ == '__main__':
    unittest.main()
