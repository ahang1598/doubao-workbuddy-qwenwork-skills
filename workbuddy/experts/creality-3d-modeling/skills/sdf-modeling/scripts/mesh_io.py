"""Load scene instances in their actual positions, preserving repeated geometry."""
import numpy as np
import trimesh


def load_mesh(path):
    obj = trimesh.load(path)
    if isinstance(obj, trimesh.Scene):
        obj = obj.to_mesh()
    if not isinstance(obj, trimesh.Trimesh) or obj.is_empty:
        raise ValueError('Input contains no triangle mesh')
    if not np.isfinite(obj.vertices).all():
        raise ValueError('Input mesh contains non-finite coordinates')
    units = obj.units
    if units and units not in ('mm', 'millimeter', 'millimeters'):
        obj.convert_units('mm')
    return obj
