"""Regression: preview shading must not average normals across hard edges.

Before this fix the parts path wrote welded vertices into an indexed
BufferGeometry and called computeVertexNormals(), so 90-degree steps bled
into flat panels as diagonal shading stripes. split_sharp_edges() duplicates
vertices across creases larger than CREASE_ANGLE_DEG.
"""
from __future__ import annotations

import collections
import math
import sys
import unittest
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills' / 'sdf-modeling' / 'scripts'
sys.path.insert(0, str(SCRIPTS))

from make_preview import CREASE_ANGLE_DEG, split_sharp_edges  # noqa: E402


def sharp_vertex_clusters(verts, idx, angle_deg=CREASE_ANGLE_DEG):
    """Count vertices whose incident face normals differ by more than the crease angle."""
    v = np.asarray(verts, dtype=float).reshape(-1, 3)
    f = np.asarray(idx, dtype=np.int64).reshape(-1, 3)
    if not len(f):
        return 0
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    norm = np.linalg.norm(n, axis=1)
    n = n / np.where(norm > 0, norm, 1.0)[:, None]
    incident = collections.defaultdict(list)
    for fi, face in enumerate(f):
        for vi in face:
            incident[int(vi)].append(fi)
    cos_t = math.cos(math.radians(angle_deg))
    count = 0
    for faces in incident.values():
        for i in range(len(faces)):
            for j in range(i + 1, len(faces)):
                if float(np.dot(n[faces[i]], n[faces[j]])) < cos_t - 1e-6:
                    count += 1
                    break
            else:
                continue
            break
    return count


class PreviewCrease174Tests(unittest.TestCase):
    def test_welded_box_is_split_at_hard_edges(self):
        box = trimesh.creation.box(extents=(10, 20, 30))
        verts, idx = split_sharp_edges(box.vertices, box.faces)
        self.assertEqual(len(idx), len(box.faces) * 3)
        self.assertGreater(len(verts) // 3, len(box.vertices))
        self.assertEqual(sharp_vertex_clusters(verts, idx), 0)

    def test_geometry_is_unchanged(self):
        box = trimesh.creation.box(extents=(10, 20, 30))
        verts, idx = split_sharp_edges(box.vertices, box.faces)
        before = sorted(tuple(np.round(t, 5)) for t in box.triangles.mean(axis=1))
        f = np.asarray(idx, dtype=np.int64).reshape(-1, 3)
        after = sorted(tuple(np.round(t, 5)) for t in
                       np.asarray(verts, dtype=float).reshape(-1, 3)[f].mean(axis=1))
        self.assertEqual(before, after)
        self.assertAlmostEqual(box.volume, 6000.0, places=4)

    def test_smooth_sphere_is_not_over_split(self):
        sphere = trimesh.creation.icosphere(subdivisions=3)
        verts, idx = split_sharp_edges(sphere.vertices, sphere.faces)
        # Adjacent facets on an icosphere differ by far less than the crease
        # angle, so the vertex count should stay essentially unchanged.
        self.assertEqual(len(verts) // 3, len(sphere.vertices))
        self.assertEqual(len(idx), len(sphere.faces) * 3)

    def test_flat_input_is_accepted(self):
        verts, idx = split_sharp_edges([0, 0, 0, 1, 0, 0, 0, 1, 0], [0, 1, 2])
        self.assertEqual(len(verts), 9)
        self.assertEqual(idx, [0, 1, 2])
        self.assertEqual(sharp_vertex_clusters(verts, idx), 0)

    def test_empty_mesh_is_accepted(self):
        verts, idx = split_sharp_edges([], [])
        self.assertEqual(verts, [])
        self.assertEqual(idx, [])

    def test_all_part_sources_get_crease_split(self):
        """The fix lives at the main() convergence point, not only in one reader.

        Colored 3MF (read_3mf_parts), object-palette 3MF and scene-node parts
        must all be creased; otherwise colored models keep the stripes.
        """
        src = (ROOT / 'skills' / 'sdf-modeling' / 'scripts' / 'make_preview.py').read_text()
        self.assertIn('if parts:', src)
        # The split must be called in main(), after the three sources merge,
        # and before rebuild_from_parts() consumes the same parts list.
        main_pos = src.index('def main(')
        split_pos = src.index('split_sharp_edges(part[', main_pos)
        rebuild_pos = src.index('rebuild_from_parts(parts)', split_pos)
        self.assertLess(split_pos, rebuild_pos)
        # Only one call site in main: no source-specific duplicate left behind.
        self.assertEqual(src.count('split_sharp_edges(part['), 1)
        self.assertNotIn('split_sharp_edges(instance.', src)

    def test_rebuild_from_parts_still_watertight_after_split(self):
        """The validation fallback re-welds vertices via process=True."""
        box = trimesh.creation.box(extents=(10, 20, 30))
        verts, idx = split_sharp_edges(box.vertices, box.faces)
        mesh = trimesh.Trimesh(vertices=np.asarray(verts).reshape(-1, 3),
                               faces=np.asarray(idx).reshape(-1, 3), process=True)
        self.assertTrue(mesh.is_watertight)
        self.assertAlmostEqual(mesh.volume, 6000.0, places=4)
        self.assertEqual(len(mesh.split(only_watertight=False)), 1)

    def test_real_world_complex_body_has_no_welded_hard_edges(self):
        """The enclosure body that exposed the bug: 91% of vertices were hard-edge clusters."""
        import os
        candidate = Path(os.environ.get(
            'PREVIEW_CREASE_SAMPLE_STL',
            str(Path.home() / 'WorkBuddy' / '2026-11-28-00-26-34' /
                'en588d_enclosure' / 'out' / 'case_base.stl')))
        if not candidate.exists():
            self.skipTest(f'sample STL not available: {candidate}')
        mesh = trimesh.load(str(candidate))
        before = sharp_vertex_clusters(mesh.vertices, mesh.faces)
        self.assertGreater(before, 0, 'sample should exhibit the pre-fix condition')
        verts, idx = split_sharp_edges(mesh.vertices, mesh.faces)
        self.assertEqual(len(idx), len(mesh.faces) * 3)
        self.assertEqual(sharp_vertex_clusters(verts, idx), 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
