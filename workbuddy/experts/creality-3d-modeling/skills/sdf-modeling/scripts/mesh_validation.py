#!/usr/bin/env python3
"""Machine-readable geometric gates; deliberately do not certify printability."""
import argparse
import json
import hashlib
from pathlib import Path
import numpy as np


def validate_mesh(mesh, expected_dims=None, tolerance=0.5, expected_components=1):
    if not np.isfinite(tolerance) or tolerance < 0 or expected_components < 1:
        raise ValueError('Invalid tolerance or expected component count')
    checks = []

    def add(name, ok, value, expected):
        checks.append(dict(name=name, status='pass' if ok else 'fail', value=value, expected=expected))

    finite = bool(len(mesh.vertices) and len(mesh.faces) and np.isfinite(mesh.vertices).all())
    add('finite_nonempty_geometry', finite,
        {'vertices': len(mesh.vertices), 'faces': len(mesh.faces)}, 'nonempty and finite')
    if finite:
        add('watertight', bool(mesh.is_watertight), bool(mesh.is_watertight), True)
        add('consistent_winding', bool(mesh.is_winding_consistent), bool(mesh.is_winding_consistent), True)
        volume = float(mesh.volume)
        add('positive_volume', bool(np.isfinite(volume) and volume > 0), volume, '> 0 mm³')
        count = len(mesh.split(only_watertight=False))
        add('connected_components', count == expected_components, count, expected_components)
        if expected_dims is not None:
            target = np.asarray(expected_dims, float)
            if target.shape != (3,) or not np.isfinite(target).all() or (target <= 0).any():
                raise ValueError('Expected dimensions must be three positive finite numbers')
            actual = np.asarray(mesh.extents)
            add('design_dimensions', bool(np.all(np.abs(actual - target) <= tolerance)),
                actual.tolist(), {'dimensions_mm': target.tolist(), 'tolerance_mm': tolerance})
        else:
            checks.append(dict(name='design_dimensions', status='unverified',
                               reason='No design dimensions supplied for comparison'))
    else:
        checks.append(dict(name='mesh_topology', status='unverified', reason='Invalid geometry'))
    for name in ('minimum_wall_thickness', 'self_intersections', 'supports_and_bridging',
                 'assembly_clearances', 'structural_strength', 'target_slicer_import'):
        checks.append(dict(name=name, status='unverified',
                           reason='Requires a separate measurement or target-environment check'))
    failed = any(c['status'] == 'fail' for c in checks)
    return dict(schema_version=1, status='fail' if failed else 'unverified',
                geometry_status='fail' if failed else 'pass', delivery_allowed=not failed, checks=checks)


def require_valid(report):
    failed = [c['name'] for c in report['checks'] if c['status'] == 'fail']
    if failed:
        raise ValueError('Geometry validation failed: ' + ', '.join(failed))


def artifact_hashes(paths):
    return {Path(p).name: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('model')
    ap.add_argument('--out', required=True)
    ap.add_argument('--expected-dims', nargs=3, type=float)
    ap.add_argument('--tolerance', type=float, default=0.5)
    ap.add_argument('--components', type=int, default=1)
    args = ap.parse_args()
    from mesh_io import load_mesh
    result = validate_mesh(load_mesh(args.model), args.expected_dims, args.tolerance, args.components)
    result['artifacts'] = artifact_hashes([args.model])
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
    print(result['geometry_status'], 'engineering checks remain unverified; report:', args.out)
    require_valid(result)


if __name__ == '__main__':
    main()
