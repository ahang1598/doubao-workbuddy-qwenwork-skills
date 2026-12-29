#!/usr/bin/env python3
"""Export multiple part STLs as ONE multi-object model 3MF.

Why: STL has no object concept - a multi-part STL imports into the slicer as a
single unclickable blob. A multi-object 3MF keeps every part as a separately
selectable/movable/countable object (confirmed working in Creality Print).

Each input STL is validated first; the output 3MF is re-parsed and every object
is round-trip checked (name count, per-object bounds, watertight) before the
final file is published. A .3mf.validation.json with per-part artifact hashes
accompanies the output.

This is a geometry container, not a slicer project or a sliced print job.
"""
import argparse
import json
import os
import tempfile
from pathlib import Path
import numpy as np
import trimesh
from mesh_validation import validate_mesh, require_valid, artifact_hashes


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stls', nargs='+',
                    help='part STL files; each becomes one named object')
    ap.add_argument('--names',
                    help='comma-separated object names, same order as inputs '
                         '(default: file stems, deduplicated with _2, _3 ...)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--scale', type=float, default=1.0,
                    help='uniform scale for print-plate packing (default 1)')
    args = ap.parse_args()
    if not np.isfinite(args.scale) or args.scale <= 0:
        ap.error('--scale must be a positive finite number')
    try:
        import lxml  # noqa: F401
    except ImportError as e:
        ap.error('多对象 3MF 导出需要 lxml，请在隔离虚拟环境安装 requirements.txt。%s' % e)

    paths = [Path(p) for p in args.stls]
    names = args.names.split(',') if args.names is not None else [p.stem for p in paths]
    if len(names) != len(paths):
        ap.error('--names count must match STL count')
    names = [n.strip() for n in names]
    if any(not n for n in names):
        ap.error('object names must not be empty')
    # Reserve explicit names before generating suffixes, including later inputs.
    reserved, used, unique = set(names), set(), []
    for name in names:
        candidate, suffix = name, 2
        if candidate in used:
            candidate = f'{name}_{suffix}'
            while candidate in used or candidate in reserved:
                suffix += 1
                candidate = f'{name}_{suffix}'
        used.add(candidate)
        unique.append(candidate)

    report = {'parts': [], 'format': 'multi-object-3mf'}
    geoms = {}
    for name, path in zip(unique, paths):
        mesh = trimesh.load(path)
        mesh.units = 'mm'
        if mesh.volume < 0:
            mesh.invert()
        comps = len(mesh.split(only_watertight=False))
        if args.scale != 1.0:
            mesh.apply_scale(args.scale)
        rep = validate_mesh(mesh, expected_components=comps)
        require_valid(rep)
        geoms[name] = mesh
        report['parts'].append({'object': name, 'source': path.name,
                                'tris': len(mesh.faces),
                                'bounds_mm': [round(float(v), 3) for v in
                                              (mesh.bounds[1] - mesh.bounds[0])],
                                'validation': {'watertight': bool(mesh.is_watertight),
                                               'components': comps,
                                               'geometry_status': rep['geometry_status']}})
        print(f'{name}: {path.name}  {len(mesh.faces)} 面  '
              f'{(mesh.bounds[1]-mesh.bounds[0]).round(2).tolist()}')

    scene = trimesh.Scene(geoms)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    # Validate the actual exported scene before publishing the final path.
    fd, temporary = tempfile.mkstemp(suffix='.3mf', dir=out.parent)
    os.close(fd)
    checks = []
    try:
        scene.export(temporary)
        back = trimesh.load(temporary)
        if not isinstance(back, trimesh.Scene) or set(back.geometry) != set(unique):
            raise ValueError('round-trip object names/count mismatch')
        for name, mesh in geoms.items():
            obj = back.geometry[name]
            expected_components = len(mesh.split(only_watertight=False))
            rep = validate_mesh(obj, mesh.extents, tolerance=1e-4,
                                expected_components=expected_components)
            require_valid(rep)
            if not np.allclose(obj.bounds, mesh.bounds, atol=1e-4, rtol=0):
                raise ValueError(f'round-trip bounds mismatch for {name}')
            if len(obj.faces) != len(mesh.faces):
                raise ValueError(f'round-trip triangle count mismatch for {name}')
            for check in rep['checks']:
                checks.append(dict(check, name=f'{name}.{check["name"]}'))
        checks.append({'name': 'roundtrip_objects_and_bounds', 'status': 'pass',
                       'value': len(unique), 'expected': len(unique)})
        os.replace(temporary, out)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    report.update(schema_version=1, checks=checks,
                  roundtrip={'objects': len(unique), 'bounds_and_geometry': 'pass'},
                  artifacts=artifact_hashes([out]), status='unverified',
                  delivery_allowed=True, geometry_status='pass', scale=args.scale)
    report['unverified'] = ['slicer import', 'slicing', 'print fit']
    out.with_suffix('.3mf.validation.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    print(f'Exported multi-object 3MF ({len(unique)} selectable objects): {out}')


if __name__ == '__main__':
    main()
