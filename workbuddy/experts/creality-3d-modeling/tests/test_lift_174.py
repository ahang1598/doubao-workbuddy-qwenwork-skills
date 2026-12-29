"""Regression: every part must actually move when clicked, including the
reference part whose centre coincides with the assembly centre.

Previously explodeDir was set to (0,0,0) for such parts. setLift() then did
position.copy(dir).multiplyScalar(distance), which is still zero, so clicking
the main body produced no visible lift while the sidebar still offered it.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / 'skills' / 'sdf-modeling' / 'scripts' /
            'make_preview.py').read_text(encoding='utf-8')


class PreviewLift174Tests(unittest.TestCase):
    def test_reference_part_gets_a_nonzero_fallback_direction(self):
        self.assertIn('o.isReference = dir.length() < wholeSize * 0.06;', TEMPLATE)
        self.assertIn('new THREE.Vector3(0, 1, 0)', TEMPLATE)
        self.assertNotIn('? new THREE.Vector3(0, 0, 0)', TEMPLATE)
        # The reference flag must be carried through, so it can still stay
        # solid while moving (it is the visual datum).
        self.assertIn('m.userData.isReference = o.isReference;', TEMPLATE)
        self.assertIn('m.userData.isReference);', TEMPLATE)

    def test_zero_direction_is_guarded_at_part_construction(self):
        """Even a zero dir coming from other data sources must be replaced."""
        self.assertIn('if (dir.length() < 1e-6) dir = new THREE.Vector3(0, 1, 0);', TEMPLATE)
        # isReference must no longer be inferred from dir length.
        self.assertNotIn('isReference: dir.length()', TEMPLATE)

    def test_lift_uses_direction_times_distance(self):
        self.assertIn('p.mesh.position.copy(p.dir).multiplyScalar(d);', TEMPLATE)
        self.assertIn('if (p.wire) p.wire.position.copy(p.mesh.position);', TEMPLATE)

    def test_generated_html_contains_the_fixes(self):
        """End-to-end: generate a preview from a real multi-part 3MF and
        confirm the shipped HTML carries the corrected JS."""
        import os
        import subprocess
        import tempfile

        model = Path(os.environ.get(
            'PREVIEW_LIFT_SAMPLE_3MF',
            str(Path.home() / 'WorkBuddy' / '2026-11-28-00-26-34' /
                'en588d_enclosure' / 'out' / 'enclosure_all_in_one.3mf')))
        if not model.exists():
            self.skipTest(f'sample 3MF not available: {model}')
        script = ROOT / 'skills' / 'sdf-modeling' / 'scripts' / 'make_preview.py'
        with tempfile.TemporaryDirectory(prefix='preview-lift-') as td:
            out = Path(td) / 'preview.html'
            proc = subprocess.run([sys.executable, str(script), str(model),
                                   '--out', str(out), '--title', 'lift test'],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            html = out.read_text(encoding='utf-8')
            self.assertIn('new THREE.Vector3(0, 1, 0)', html)
            self.assertIn('if (dir.length() < 1e-6) dir = new THREE.Vector3(0, 1, 0);', html)
            self.assertIn('m.userData.isReference = o.isReference;', html)


if __name__ == '__main__':
    unittest.main(verbosity=2)
