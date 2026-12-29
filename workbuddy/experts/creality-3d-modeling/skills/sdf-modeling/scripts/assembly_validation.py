#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate geometric relationships in a multi-part assembly.

This tool performs geometry-only checks. It does not estimate insertion force,
retention force, fatigue, creep, material strength, or printability.

Manifest schema (version 1):
{
  "schema_version": 1,
  "units": "mm",
  "parts": [
    {"name": "base", "mesh": "base.stl", "transform": [[...], ...]},
    {"name": "lid", "mesh": "lid.stl"}
  ],
  "interfaces": [
    {
      "part_pair": ["lid", "base"],
      "expected_clearance_mm": 0.3,
      "clearance_tolerance_mm": 0.1,
      "sample_count": 2000,
      "pull_direction": [0, 0, 1],
      "pull_step_mm": 0.2,
      "pull_distance_mm": 5.0
    }
  ]
}

Transforms are 4x4 homogeneous matrices from each part's local coordinates to
assembly coordinates. Mesh files are interpreted in millimetres.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np


class AssemblyValidationError(ValueError):
    """Invalid assembly manifest or geometry input."""


class BackendUnavailable(RuntimeError):
    """An optional geometry backend required for a check is unavailable."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_transform(value: Any, part_name: str) -> np.ndarray:
    if value is None:
        return np.eye(4, dtype=float)
    matrix = np.asarray(value, dtype=float)
    if matrix.shape != (4, 4) or not np.isfinite(matrix).all():
        raise AssemblyValidationError(
            f"part {part_name!r}: transform must be a finite 4x4 matrix"
        )
    if not np.allclose(matrix[3], [0, 0, 0, 1], atol=1e-9):
        raise AssemblyValidationError(
            f"part {part_name!r}: transform last row must be [0, 0, 0, 1]"
        )
    if abs(float(np.linalg.det(matrix[:3, :3]))) < 1e-12:
        raise AssemblyValidationError(
            f"part {part_name!r}: transform linear component must be invertible"
        )
    return matrix


def load_assembly_parts(manifest: dict[str, Any], manifest_path: Path) -> dict[str, dict[str, Any]]:
    """Load each mesh, flatten any source scene transforms, then apply assembly transform."""
    import trimesh

    if manifest.get('schema_version') != 1:
        raise AssemblyValidationError('schema_version must be 1')
    if str(manifest.get('units', '')).lower() not in ('mm', 'millimeter', 'millimeters'):
        raise AssemblyValidationError("manifest units must be 'mm'")

    raw_parts = manifest.get('parts')
    if not isinstance(raw_parts, list) or len(raw_parts) < 2:
        raise AssemblyValidationError('parts must contain at least two entries')

    loaded: dict[str, dict[str, Any]] = {}
    base_dir = manifest_path.resolve().parent
    for item in raw_parts:
        if not isinstance(item, dict):
            raise AssemblyValidationError('each part must be an object')
        name = str(item.get('name', '')).strip()
        mesh_value = str(item.get('mesh', '')).strip()
        if not name or not mesh_value:
            raise AssemblyValidationError('each part requires non-empty name and mesh')
        if name in loaded:
            raise AssemblyValidationError(f'duplicate part name: {name}')

        mesh_path = Path(mesh_value).expanduser()
        if not mesh_path.is_absolute():
            mesh_path = base_dir / mesh_path
        mesh_path = mesh_path.resolve()
        if not mesh_path.is_file():
            raise AssemblyValidationError(f'part {name!r}: mesh file not found: {mesh_path}')

        try:
            source = trimesh.load(mesh_path, force='scene', process=False)
            if isinstance(source, trimesh.Scene):
                mesh = source.to_mesh()
                source_units = source.units
            elif isinstance(source, trimesh.Trimesh):
                mesh = source.copy()
                source_units = getattr(source, 'units', None)
            else:
                raise AssemblyValidationError(
                    f'part {name!r}: unsupported mesh object {type(source).__name__}'
                )
        except AssemblyValidationError:
            raise
        except Exception as exc:
            raise AssemblyValidationError(
                f'part {name!r}: failed to load mesh: {exc}'
            ) from exc

        if source_units and str(source_units).lower() not in ('mm', 'millimeter', 'millimeters'):
            try:
                mesh.convert_units('mm')
            except Exception as exc:
                raise AssemblyValidationError(
                    f"part {name!r}: cannot convert source units {source_units!r} to mm: {exc}"
                ) from exc
        if mesh.is_empty or len(mesh.vertices) == 0 or len(mesh.faces) == 0:
            raise AssemblyValidationError(f'part {name!r}: mesh is empty')
        if not np.isfinite(mesh.vertices).all():
            raise AssemblyValidationError(f'part {name!r}: mesh has non-finite vertices')

        transform = _validate_transform(item.get('transform'), name)
        mesh.apply_transform(transform)
        loaded[name] = {
            'mesh': mesh,
            'path': str(mesh_path),
            'sha256': _sha256(mesh_path),
            'transform': transform.tolist(),
        }
    return loaded


def _intersection_volume(mesh_a, mesh_b) -> float:
    import trimesh

    if 'manifold' not in trimesh.boolean.engines_available:
        raise BackendUnavailable('manifold3d is not installed or unavailable')
    if not mesh_a.is_watertight or not mesh_b.is_watertight:
        raise BackendUnavailable('boolean intersection requires watertight input meshes')
    result = trimesh.boolean.intersection(
        [mesh_a, mesh_b], engine='manifold', check_volume=True
    )
    if result is None:
        return 0.0
    if isinstance(result, trimesh.Scene):
        result = result.to_mesh()
    if not isinstance(result, trimesh.Trimesh) or result.is_empty:
        return 0.0
    volume = float(abs(result.volume))
    if not math.isfinite(volume):
        raise RuntimeError('boolean intersection returned a non-finite volume')
    return volume


def _measure_clearance(mesh_a, mesh_b, sample_count: int) -> dict[str, float]:
    import trimesh

    if sample_count < 100 or sample_count > 100_000:
        raise AssemblyValidationError('sample_count must be between 100 and 100000')
    try:
        points_a, _ = trimesh.sample.sample_surface(mesh_a, sample_count, seed=0)
        points_b, _ = trimesh.sample.sample_surface(mesh_b, sample_count, seed=1)
        _, dist_a, _ = trimesh.proximity.closest_point(mesh_b, points_a)
        _, dist_b, _ = trimesh.proximity.closest_point(mesh_a, points_b)
    except (ImportError, ModuleNotFoundError) as exc:
        raise BackendUnavailable('rtree is required for nearest-surface queries') from exc
    except Exception as exc:
        if 'rtree' in str(exc).lower() or 'spatialindex' in str(exc).lower():
            raise BackendUnavailable('rtree is required for nearest-surface queries') from exc
        raise

    distances = np.concatenate([np.asarray(dist_a), np.asarray(dist_b)])
    if not len(distances) or not np.isfinite(distances).all():
        raise RuntimeError('nearest-surface query returned invalid distances')
    return {
        'min_mm': float(distances.min()),
        'p05_mm': float(np.percentile(distances, 5)),
        'mean_mm': float(distances.mean()),
        'sample_count_per_part': int(sample_count),
    }


def _pullout_profile(moving_mesh, fixed_mesh, direction, step_mm, distance_mm) -> dict[str, Any]:
    vector = np.asarray(direction, dtype=float)
    if vector.shape != (3,) or not np.isfinite(vector).all():
        raise AssemblyValidationError('pull_direction must contain three finite numbers')
    norm = float(np.linalg.norm(vector))
    if norm <= 1e-12:
        raise AssemblyValidationError('pull_direction must be non-zero')
    if not math.isfinite(step_mm) or step_mm <= 0:
        raise AssemblyValidationError('pull_step_mm must be positive and finite')
    if not math.isfinite(distance_mm) or distance_mm <= 0:
        raise AssemblyValidationError('pull_distance_mm must be positive and finite')
    steps = int(math.ceil(distance_mm / step_mm))
    if steps > 1000:
        raise AssemblyValidationError('pullout profile is limited to 1000 intervals')
    vector /= norm

    curve = []
    for index in range(steps + 1):
        offset = min(index * step_mm, distance_mm)
        moved = moving_mesh.copy()
        moved.apply_translation(vector * offset)
        volume = _intersection_volume(moved, fixed_mesh)
        curve.append({
            'offset_mm': float(offset),
            'intersection_volume_mm3': float(volume),
        })

    volumes = np.asarray([point['intersection_volume_mm3'] for point in curve])
    delta = np.diff(volumes)
    epsilon = max(1e-7, float(volumes.max(initial=0.0)) * 1e-6)
    non_monotonic = bool(np.any(delta > epsilon))
    return {
        'status': 'pass',
        'curve': curve,
        'profile_interpretation': (
            'non_monotonic_intersection_profile; inspect for geometric interlock'
            if non_monotonic else
            'monotonic_or_zero_intersection_profile; does_not_establish_retention_strength'
        ),
        'physical_pullout_force': {
            'status': 'unverified',
            'reason': 'geometry-only profile cannot determine force, fatigue, creep, or material failure',
        },
    }


def validate_assembly(manifest: dict[str, Any], manifest_path: Path) -> dict[str, Any]:
    """Run requested assembly checks; unavailable optional backends stay unverified."""
    parts = load_assembly_parts(manifest, manifest_path)
    interfaces = manifest.get('interfaces', [])
    if not isinstance(interfaces, list):
        raise AssemblyValidationError('interfaces must be a list')

    report_interfaces = []
    for index, interface in enumerate(interfaces):
        if not isinstance(interface, dict):
            raise AssemblyValidationError(f'interface #{index + 1} must be an object')
        pair = interface.get('part_pair')
        if not isinstance(pair, list) or len(pair) != 2:
            raise AssemblyValidationError(f'interface #{index + 1}: part_pair must contain two names')
        a_name, b_name = (str(pair[0]), str(pair[1]))
        if a_name == b_name or a_name not in parts or b_name not in parts:
            raise AssemblyValidationError(
                f'interface #{index + 1}: part_pair references invalid or identical parts'
            )
        mesh_a, mesh_b = parts[a_name]['mesh'], parts[b_name]['mesh']
        item: dict[str, Any] = {'part_pair': [a_name, b_name]}

        tolerance_volume = float(interface.get('interference_tolerance_mm3', 1e-6))
        if not math.isfinite(tolerance_volume) or tolerance_volume < 0:
            raise AssemblyValidationError('interference_tolerance_mm3 must be non-negative')
        allow_interference = interface.get('allow_interference', False)
        if not isinstance(allow_interference, bool):
            raise AssemblyValidationError('allow_interference must be a boolean')
        try:
            volume = _intersection_volume(mesh_a, mesh_b)
            has_overlap = volume > tolerance_volume
            item['interference'] = {
                'status': ('unverified' if allow_interference and has_overlap else
                           'fail' if has_overlap else 'pass'),
                'intersection_volume_mm3': volume,
                'tolerance_mm3': tolerance_volume,
                'intended_interference_declared': allow_interference,
                'reason': (
                    'declared intended interference still requires interface-specific engineering review'
                    if allow_interference and has_overlap else None
                ),
                'meaning': 'positive volume indicates geometric overlap; intended press-fit must be explicitly declared and separately reviewed',
            }
        except BackendUnavailable as exc:
            item['interference'] = {'status': 'unverified', 'reason': str(exc)}
        except Exception as exc:
            item['interference'] = {'status': 'unverified', 'reason': f'boolean check failed: {exc}'}

        if 'expected_clearance_mm' in interface:
            try:
                expected = float(interface['expected_clearance_mm'])
                tolerance = float(interface.get('clearance_tolerance_mm', 0.1))
                if not math.isfinite(expected) or expected < 0:
                    raise AssemblyValidationError('expected_clearance_mm must be non-negative')
                if not math.isfinite(tolerance) or tolerance < 0:
                    raise AssemblyValidationError('clearance_tolerance_mm must be non-negative')
                measured = _measure_clearance(
                    mesh_a, mesh_b, int(interface.get('sample_count', 2000))
                )
                delta = abs(measured['min_mm'] - expected)
                item['clearance'] = {
                    'status': 'pass' if delta <= tolerance else 'fail',
                    **measured,
                    'expected_min_mm': expected,
                    'tolerance_mm': tolerance,
                    'method': 'bidirectional surface sampling; approximate and whole-part, not interface-region-specific',
                }
            except BackendUnavailable as exc:
                item['clearance'] = {'status': 'unverified', 'reason': str(exc)}
            except Exception as exc:
                item['clearance'] = {'status': 'unverified', 'reason': f'clearance check failed: {exc}'}
        else:
            item['clearance'] = {
                'status': 'unverified',
                'reason': 'expected_clearance_mm was not supplied',
            }

        if 'pull_direction' in interface:
            try:
                item['pullout_geometry'] = _pullout_profile(
                    moving_mesh=mesh_a,
                    fixed_mesh=mesh_b,
                    direction=interface['pull_direction'],
                    step_mm=float(interface.get('pull_step_mm', 0.2)),
                    distance_mm=float(interface.get('pull_distance_mm', 5.0)),
                )
            except BackendUnavailable as exc:
                item['pullout_geometry'] = {'status': 'unverified', 'reason': str(exc)}
            except Exception as exc:
                item['pullout_geometry'] = {'status': 'unverified', 'reason': f'pullout profile failed: {exc}'}
        else:
            item['pullout_geometry'] = {
                'status': 'unverified',
                'reason': 'pull_direction was not supplied',
            }

        item['physical_strength'] = {
            'status': 'unverified',
            'reason': 'requires material data and physical testing; geometric checks do not establish strength',
        }
        report_interfaces.append(item)

    geometry_statuses = [
        interface[key].get('status')
        for interface in report_interfaces
        for key in ('interference', 'clearance', 'pullout_geometry')
        if isinstance(interface.get(key), dict) and 'status' in interface[key]
    ]
    overall = (
        'fail' if 'fail' in geometry_statuses else
        'pass' if geometry_statuses and all(s == 'pass' for s in geometry_statuses) else
        'unverified'
    )

    return {
        'schema_version': 1,
        'status': overall,
        'status_scope': 'requested_geometric_checks_only',
        'geometry_only': True,
        'units': 'mm',
        'parts': {
            name: {
                'mesh': data['path'],
                'sha256': data['sha256'],
                'transform': data['transform'],
                'watertight': bool(data['mesh'].is_watertight),
                'winding_consistent': bool(data['mesh'].is_winding_consistent),
            }
            for name, data in parts.items()
        },
        'interfaces': report_interfaces,
        'limitations': [
            'No insertion, retention, or pullout force is calculated.',
            'No fatigue, creep, material strength, shrinkage, or print-process validation is performed.',
            'Clearance is sampled over whole-part surfaces unless the user separately isolates interface geometry.',
            'A successful geometric check is not a physical assembly or printability certification.',
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, help='assembly.json manifest')
    parser.add_argument('--out', required=True, help='output validation JSON')
    args = parser.parse_args()

    manifest_path = Path(args.manifest).expanduser().resolve()
    output_path = Path(args.out).expanduser().resolve()
    try:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        report = validate_assembly(manifest, manifest_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n',
            encoding='utf-8',
        )
    except Exception as exc:
        print(f'assembly validation error: {exc}', file=__import__('sys').stderr)
        return 2

    print(f"{report['status']}: assembly report written to {output_path}")
    return 1 if report['status'] == 'fail' else 0


if __name__ == '__main__':
    raise SystemExit(main())
