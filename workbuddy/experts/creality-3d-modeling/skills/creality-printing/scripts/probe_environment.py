#!/usr/bin/env python3
"""Read-only local dependency/capability inventory.

This script never launches applications, installs packages, or accesses LAN.
Capability flags describe dependency presence only; they are not runtime tests.
"""
from __future__ import annotations

import importlib.metadata
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import sys


# Import module name -> distribution name. Keep this as the single inventory
# used for module reporting and capability derivation.
MODULES = {
    'numpy': ('numpy', 'numpy'),
    'scipy': ('scipy', 'scipy'),
    'skimage': ('skimage', 'scikit-image'),
    'trimesh': ('trimesh', 'trimesh'),
    'fast_simplification': ('fast_simplification', 'fast-simplification'),
    'matplotlib': ('matplotlib', 'matplotlib'),
    'cadquery': ('cadquery', 'cadquery'),
    'sand3d': ('sand3d', 'sand3d'),
    'lxml': ('lxml', 'lxml'),
    'lib3mf': ('lib3mf', 'lib3mf'),
    'shapely': ('shapely', 'shapely'),
    'mapbox_earcut': ('mapbox_earcut', 'mapbox-earcut'),
    'manifold3d': ('manifold3d', 'manifold3d'),
    'networkx': ('networkx', 'networkx'),
    'PIL': ('PIL', 'pillow'),
    'rtree': ('rtree', 'rtree'),
}


def _module_available(module_name: str) -> bool:
    try:
        return importlib.util.find_spec(module_name) is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        return False


def _probe_module(module_name: str, distribution: str) -> dict:
    available = _module_available(module_name)
    try:
        version = importlib.metadata.version(distribution)
    except importlib.metadata.PackageNotFoundError:
        version = None
    return {'available': available, 'version': version, 'distribution': distribution}


def _capability(modules: dict, required: tuple[str, ...]) -> dict:
    missing = [name for name in required if not modules.get(name, {}).get('available')]
    return {
        'available': not missing,
        'missing_modules': missing,
        'verification_level': 'dependency_presence_only',
    }


def probe() -> dict:
    modules = {
        module_name: _probe_module(module_name, distribution)
        for module_name, distribution in MODULES.values()
    }
    commands = {
        name: shutil.which(name)
        for name in (
            'openscad', 'blender', 'FreeCAD', 'freecad',
            'OrcaSlicer', 'orca-slicer', 'CrealityPrint'
        )
    }
    apps = {}
    if platform.system() == 'Darwin':
        for directory in (Path('/Applications'), Path.home() / 'Applications'):
            for name in (
                'Creality Print.app', 'OrcaSlicer.app', 'FreeCAD.app',
                'Blender.app', 'OpenSCAD.app'
            ):
                path = directory / name
                if path.exists():
                    apps[name] = str(path)

    capabilities = {
        'sdf_modeling': _capability(modules, ('numpy', 'scipy', 'skimage', 'trimesh')),
        'mesh_preview': _capability(modules, ('numpy', 'trimesh')),
        'mesh_simplification': _capability(modules, ('trimesh', 'fast_simplification')),
        'exact_polygon_extrusion': _capability(modules, ('shapely', 'mapbox_earcut')),
        'mesh_boolean': _capability(modules, ('trimesh', 'manifold3d')),
        'assembly_clearance_sampling': _capability(modules, ('trimesh', 'rtree')),
        'multi_object_3mf_export': _capability(modules, ('trimesh', 'lxml')),
        'colored_3mf_sdk': _capability(modules, ('lib3mf',)),
        'graph_algorithms': _capability(modules, ('networkx',)),
        'image_processing': _capability(modules, ('PIL', 'numpy')),
    }

    return {
        'os': platform.system(),
        'python': sys.version.split()[0],
        'executable': sys.executable,
        'modules': modules,
        'capabilities': capabilities,
        'commands': commands,
        'mac_apps': apps,
        'cli_support': 'unverified',
        'printer_connection': 'not_attempted',
        'verification_level': 'dependency_presence_only',
        'note': 'available=true only means required Python modules are discoverable; it does not prove runtime operation, precision, slicer compatibility, or printer connectivity.',
    }


if __name__ == '__main__':
    print(json.dumps(probe(), ensure_ascii=False, indent=2))
