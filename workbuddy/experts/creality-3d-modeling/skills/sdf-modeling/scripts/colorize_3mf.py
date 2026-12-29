#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Colorize a mesh and export a 3MF with per-triangle base materials.

Requires the core modeling dependencies. lib3mf is preferred for writing;
standard base-material output falls back to pure Python without lxml/lib3mf.

Colors here are MATERIAL INDICES, not printed RGB. Creality Print, OrcaSlicer
and Bambu-family slicers read the 3MF Materials Extension and map each base
material to a physical CFS / AMS slot; the loaded spool decides the real color.
Always verify the color-to-slot mapping in the slicer before printing.

Multi-component meshes (e.g. a plate plus separate feet in one STL) are
exported as one 3MF object + build item per connected component, so slicers
treat each body as independently selectable — you can move/rotate a single
part on the plate. Material indices are preserved per triangle. A
single-component mesh keeps the previous single-object format. Note this is
geometric connectivity, NOT semantic part recognition.

Usage:
    python colorize_3mf.py model.stl --colors 红,白,蓝 --out colored.3mf
    python colorize_3mf.py model.stl --auto --out colored.3mf
    python colorize_3mf.py model.stl --colors "#FF2020,#F5F5F0" --mode bands --regions 2 --out colored.3mf
    python colorize_3mf.py model.stl --colors 白,蓝,黑 --mode axis --axis y --cuts 30,55 --out colored.3mf
    python colorize_3mf.py model.stl --colors 白,蓝,黑 --mode zones --zones zones.json --out colored.3mf

zones.json format (spatial functional zoning for a single fused body, e.g.
base plate / backrest / lip): triangles are split along every rule boundary
before matching their centroids; first hit wins; unmatched faces fall to
default_group (0). Axis cuts and Z bands also split crossing triangles.

    {"default_group": 0,
     "zones": [
       {"group": 1, "all": [{"axis": "z", "min": 6.0},
                            {"box": [-60, -40, 0, 60, 40, 90]}]},
       {"group": 2, "all": [{"axis": "z", "min": 4.0, "max": 14.0},
                            {"axis": "x", "min": 40.0}]}
     ]}

Conditions: {"box": [xmin,ymin,zmin,xmax,ymax,zmax]} (axis-aligned, inclusive)
or {"axis": "x|y|z", "min": v, "max": v} (either bound optional). Rule-level
"all" intersects its conditions. This is still geometry, not semantics: the
expert derives the boxes from the design spec and confirms with the user.
For strongly tilted features an axis-aligned box can only approximate; a
dedicated classify function feeding build_archive() (see any project-local
colorize script) is the fallback.
"""
import argparse
import io
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesh_io import load_mesh
from mesh_validation import validate_mesh, require_valid, artifact_hashes
from stl_to_3mf import validate_archive, CORE, REL, CT

MODEL_REL = 'http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel'
MODEL_PART = '3D/3dmodel.model'

# name -> hex RGB. Chinese and English spellings both accepted.
NAMED = {
    '红': ('Red', 'E83030'), '绿': ('Green', '28A850'), '蓝': ('Blue', '2050D0'),
    '黑': ('Black', '202020'), '白': ('White', 'F5F5F0'), '黄': ('Yellow', 'F0C020'),
    '橙': ('Orange', 'F08020'), '紫': ('Purple', '8040C0'), '灰': ('Gray', '909090'),
    '粉': ('Pink', 'F060A0'),
    'red': ('Red', 'E83030'), 'green': ('Green', '28A850'), 'blue': ('Blue', '2050D0'),
    'black': ('Black', '202020'), 'white': ('White', 'F5F5F0'),
    'yellow': ('Yellow', 'F0C020'), 'orange': ('Orange', 'F08020'),
    'purple': ('Purple', '8040C0'), 'gray': ('Gray', '909090'),
    'grey': ('Gray', '909090'), 'pink': ('Pink', 'F060A0'),
}
AUTO_PALETTE = [('White', 'F5F5F0'), ('Red', 'E83030'),
                ('Blue', '2050D0'), ('Green', '28A850'),
                ('Black', '202020'), ('Yellow', 'F0C020')]
DEFAULT_MAX_COLORS = 4  # one CFS unit holds 4 spools; chaining adds more

CONTENT_TYPES = '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
<Default Extension="png" ContentType="image/png"/>
</Types>'''

RELS = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel" Target="/3D/3dmodel.model"/>
</Relationships>'''


def parse_colors(spec, max_colors):
    """Return [(name, hexRGB)] from a comma/space separated color list."""
    if not spec:
        return None
    out = []
    for token in re.split(r'[,，、\s]+', spec.strip()):
        if not token:
            continue
        key = token.lower().lstrip('#')
        if key in NAMED:
            out.append(NAMED[key])
        elif re.fullmatch(r'[0-9a-fA-F]{6}', key):
            out.append(('#' + key.upper(), key.upper()))
        elif re.fullmatch(r'[0-9a-fA-F]{8}', key):
            out.append(('#' + key.upper(), key.upper()[:6]))
        else:
            raise ValueError('未知颜色 %r；可用：红/绿/蓝/黑/白/黄/橙/紫/灰/粉 或 #RRGGBB' % token)
    if not out:
        raise ValueError('颜色列表为空')
    if len(out) > max_colors:
        raise ValueError('颜色数 %d 超过上限 %d（单台 CFS 为 4 个料位）；请减少颜色或显式提高 --max-colors'
                         % (len(out), max_colors))
    return out


def auto_colors(count, max_colors):
    count = max(2, min(count, max_colors, len(AUTO_PALETTE)))
    return AUTO_PALETTE[:count]


def face_components(mesh):
    """Connected components over the face-adjacency graph."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    adjacency = mesh.face_adjacency
    n_faces = len(mesh.faces)
    if len(adjacency) == 0:
        return 1, np.zeros(n_faces, dtype=np.int64)
    rows = np.r_[adjacency[:, 0], adjacency[:, 1]]
    cols = np.r_[adjacency[:, 1], adjacency[:, 0]]
    graph = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n_faces, n_faces))
    count, labels = connected_components(graph, directed=False)
    return int(count), labels


def parse_zones(path):
    """Load ordered spatial zone rules. Returns (rules, default_group)."""
    import json
    spec = json.loads(Path(path).read_text(encoding='utf-8'))
    rules = spec.get('zones') if isinstance(spec, dict) else spec
    default_group = int(spec.get('default_group', 0)) if isinstance(spec, dict) else 0
    if not isinstance(rules, list) or not rules:
        raise ValueError('zones 文件需为规则数组，或含 {"zones": [...]} 的对象')
    parsed = []
    for rule in rules:
        group = int(rule.get('group', 0))
        conds = rule.get('all')
        if conds is None and ('box' in rule or 'axis' in rule):
            conds = [rule]
        if not conds:
            raise ValueError('zone 规则缺少条件（需要 all / box / axis）: %r' % rule)
        parsed_conds = []
        for cond in conds:
            if 'box' in cond:
                box = [float(x) for x in cond['box']]
                if (len(box) != 6 or not np.isfinite(box).all()
                        or box[0] > box[3] or box[1] > box[4] or box[2] > box[5]):
                    raise ValueError('box 需为 6 个数 [xmin,ymin,zmin,xmax,ymax,zmax] 且 min<=max')
                parsed_conds.append(('box', box))
            elif 'axis' in cond:
                name = str(cond['axis']).lower()
                if name not in ('x', 'y', 'z'):
                    raise ValueError('axis 只支持 x/y/z: %r' % cond)
                if cond.get('min') is None and cond.get('max') is None:
                    raise ValueError('axis 条件至少要有 min 或 max: %r' % cond)
                lo = float(cond['min']) if cond.get('min') is not None else None
                hi = float(cond['max']) if cond.get('max') is not None else None
                if (any(v is not None and not np.isfinite(v) for v in (lo, hi))
                        or (lo is not None and hi is not None and lo > hi)):
                    raise ValueError('axis bounds must be finite and min<=max')
                parsed_conds.append(('axis', 'xyz'.index(name), lo, hi))
            else:
                raise ValueError('无法识别的条件（支持 box / axis）: %r' % cond)
        parsed.append((group, parsed_conds))
    return parsed, default_group


def assign_zone_groups(mesh, rules, default_group=0):
    """Match per-face centroids against ordered rules; first hit wins."""
    centroids = mesh.vertices[mesh.faces].mean(axis=1)
    groups = np.full(len(centroids), -1, dtype=np.int64)
    for group, conds in rules:
        mask = groups < 0
        for cond in conds:
            if cond[0] == 'box':
                box = np.asarray(cond[1], dtype=float)
                mask &= np.all((centroids >= box[:3]) & (centroids <= box[3:]), axis=1)
            else:
                _, axis, lo, hi = cond
                if lo is not None:
                    mask &= centroids[:, axis] >= float(lo)
                if hi is not None:
                    mask &= centroids[:, axis] <= float(hi)
        groups[mask] = group
    groups[groups < 0] = default_group
    return groups


def split_color_boundaries(mesh, planes):
    """Subdivide surface triangles on axis-aligned planes without capping.

    Shared cut edges reuse vertex IDs so adjacent faces stay watertight.
    Each clipped polygon is convex; fan triangulation preserves winding.
    This changes the surface tessellation, not the solid or object count.
    """
    import trimesh
    vertices = np.array(mesh.vertices, dtype=float, copy=True)
    faces = np.asarray(mesh.faces, dtype=np.int64)
    for axis, value in sorted(set(planes)):
        if axis not in (0, 1, 2) or not np.isfinite(value):
            raise ValueError('Color boundary must be a finite axis-aligned plane')
        distance = vertices[:, axis] - value
        # Snap only round-off-level coincidences, including rotated vertices.
        epsilon = 32 * np.finfo(float).eps * max(1.0, abs(value), np.abs(vertices).max())
        on_plane = np.abs(distance) <= epsilon
        vertices[on_plane, axis] = value
        distance[on_plane] = 0.0
        face_distance = distance[faces]
        crossing = (face_distance.min(axis=1) < 0) & (face_distance.max(axis=1) > 0)
        if not crossing.any():
            continue
        points = list(vertices)
        new_faces = faces[~crossing].tolist()
        intersections = {}

        def intersect(a, b):
            if distance[a] == 0:
                return int(a)
            if distance[b] == 0:
                return int(b)
            edge = tuple(sorted((int(a), int(b))))
            if edge not in intersections:
                i, j = edge
                ratio = distance[i] / (distance[i] - distance[j])
                point = vertices[i] + ratio * (vertices[j] - vertices[i])
                point[axis] = value
                intersections[edge] = len(points)
                points.append(point)
            return intersections[edge]

        for face in faces[crossing]:
            for sign in (-1, 1):
                polygon = []
                for a, b in zip(face, np.roll(face, -1)):
                    if sign * distance[a] >= 0:
                        polygon.append(int(a))
                    if (distance[a] < 0 < distance[b]) or (distance[b] < 0 < distance[a]):
                        polygon.append(intersect(a, b))
                for i in range(1, len(polygon) - 1):
                    new_faces.append([polygon[0], polygon[i], polygon[i + 1]])
        vertices = np.asarray(points, dtype=float)
        faces = np.asarray(new_faces, dtype=np.int64)
    return trimesh.Trimesh(vertices=vertices, faces=faces, process=False)


def prepare_color_mesh(mesh, n_colors, mode, regions, axis='z', cuts=None, zone_rules=None):
    """Align triangles with color boundaries, then classify the refined faces."""
    count, _ = face_components(mesh)
    if count > 1 and mode in ('auto', 'parts'):
        groups, strategy = assign_groups(mesh, n_colors, mode, regions)
        return mesh, groups, strategy
    if mode == 'zones':
        if not zone_rules:
            raise ValueError('zones 模式需要 --zones <zones.json>（空间分区规则）')
        planes = []
        for _, conditions in zone_rules[0]:
            for condition in conditions:
                if condition[0] == 'box':
                    box = condition[1]
                    planes.extend((i, box[i + offset]) for i in range(3) for offset in (0, 3))
                else:
                    _, i, lo, hi = condition
                    planes.extend((i, v) for v in (lo, hi) if v is not None)
        refined = split_color_boundaries(mesh, planes)
        groups, strategy = assign_groups(refined, n_colors, mode, regions, zone_rules=zone_rules)
    else:
        if mode == 'axis':
            if axis not in ('x', 'y', 'z') or cuts is None or len(cuts) == 0:
                raise ValueError('axis 模式需要有效的 --axis 和非空 --cuts')
            values = np.asarray(cuts, dtype=float)
            if not np.isfinite(values).all() or np.any(np.diff(values) <= 0):
                raise ValueError('cuts must be finite and strictly increasing')
            if len(values) > n_colors - 1:
                raise ValueError('分段数超过颜色数；请减少分界值或增加颜色')
        else:
            # Preserve the original quantile thresholds; subdivision must not
            # change the quantiles by increasing the number of faces.
            axis = 'z'
            bands = max(2, min(regions or n_colors, n_colors))
            z = mesh.triangles_center[:, 2]
            values = np.unique(np.quantile(z, np.linspace(0, 1, bands + 1)[1:-1]))
        refined = split_color_boundaries(mesh, [('xyz'.index(axis), float(v)) for v in values])
        groups, strategy = assign_groups(refined, n_colors, 'axis', None, axis=axis, cuts=list(values))
        if mode != 'axis':
            strategy = '按 Z 高度分 %d 段（原网格分位边界，非语义识别）' % (len(values) + 1)
    return refined, groups, strategy + '；已沿颜色边界切分三角形'


def assign_groups(mesh, n_colors, mode, regions, axis='z', cuts=None, zone_rules=None):
    """Return (per-face material index, human readable strategy note).

    This is a geometric heuristic, NOT semantic part recognition. A multi-part
    model is colored per connected component; a single fused body supports
    axis cuts (--mode axis) or ordered spatial zone rules (--mode zones), and
    falls back to Z-height bands otherwise. None of these understand what the
    shape represents.
    """
    count, labels = face_components(mesh)
    if count > 1 and mode in ('auto', 'parts'):
        sizes = np.bincount(labels, minlength=count)
        order = np.argsort(-sizes)
        remap = {int(component): rank % n_colors for rank, component in enumerate(order)}
        groups = np.array([remap[int(label)] for label in labels], dtype=np.int64)
        return groups, '按 %d 个连通体分色（几何连通，非语义识别）' % count
    if mode == 'zones':
        if not zone_rules:
            raise ValueError('zones 模式需要 --zones <zones.json>（空间分区规则）')
        rules, default_group = zone_rules
        zone_groups = assign_zone_groups(mesh, rules, default_group)
        return zone_groups, '按 zones 空间规则分 %d 个功能组（%d 条规则、按序首中、未命中归组 %d；非语义识别）' % (
            len(np.unique(zone_groups)), len(rules), default_group)
    if mode == 'axis':
        if not cuts:
            raise ValueError('axis 模式需要 --cuts c1,c2,...（沿 %s 轴的升序分界值）' % axis)
        values = sorted(float(c) for c in cuts)
        if len(values) > n_colors - 1:
            raise ValueError('分段数 %d 超过颜色数 %d；请减少分界值或增加颜色'
                             % (len(values) + 1, n_colors))
        vals = mesh.vertices[mesh.faces][:, :, 'xyz'.index(axis)].mean(axis=1)
        groups = np.clip(np.searchsorted(np.asarray(values), vals, side='right'),
                         0, n_colors - 1).astype(np.int64)
        return groups, '按 %s 轴分 %d 段（分界值 %s；空间区域，非语义识别）' % (
            axis, len(values) + 1, ', '.join('%.1f' % c for c in values))
    bands = max(2, min(regions or n_colors, n_colors))
    z = mesh.vertices[mesh.faces][:, :, 2].mean(axis=1)
    quantiles = np.quantile(z, np.linspace(0.0, 1.0, bands + 1)[1:-1])
    groups = np.clip(np.searchsorted(quantiles, z, side='right'), 0, bands - 1).astype(np.int64)
    note = ('（单连通体无部件可分，parts 退化为 Z 分带）' if mode == 'parts'
            else '（几何启发式，非语义识别）')
    return groups, '按 Z 高度分 %d 段 %s' % (bands, note)


def component_parts(mesh, groups):
    """Split (mesh, per-face groups) into one (submesh, sub_groups) per component.

    Vertices are reindexed per part and face winding order is preserved. A
    single-component mesh returns one part holding the original arrays, so the
    exported 3MF keeps the previous single-object format.
    """
    import trimesh
    count, labels = face_components(mesh)
    groups = np.asarray(groups, dtype=np.int64)
    if count <= 1:
        return [(mesh, groups)]
    parts = []
    for cid in range(count):
        face_ids = np.nonzero(labels == cid)[0]
        sub_faces = mesh.faces[face_ids]
        keep, inverse = np.unique(sub_faces, return_inverse=True)
        sub = trimesh.Trimesh(vertices=mesh.vertices[keep],
                              faces=np.asarray(inverse).reshape(sub_faces.shape),
                              process=False)
        parts.append((sub, groups[face_ids]))
    return parts


def build_model_xml(parts, colors, title):
    ET.register_namespace('', CORE)
    root = ET.Element('{%s}model' % CORE, {'unit': 'millimeter', 'xml:lang': 'en-US'})
    ET.SubElement(root, '{%s}metadata' % CORE, {'name': 'Title'}).text = title
    ET.SubElement(root, '{%s}metadata' % CORE, {
        'name': 'Application'}).text = 'WorkBuddy creality-3d-modeling colorize_3mf'
    resources = ET.SubElement(root, '{%s}resources' % CORE)
    base_materials = ET.SubElement(resources, '{%s}basematerials' % CORE, {'id': '1'})
    for name, rgb in colors:
        ET.SubElement(base_materials, '{%s}base' % CORE,
                      {'name': name, 'displaycolor': '#' + rgb.upper() + 'FF'})
    for index, (part_mesh, part_groups) in enumerate(parts):
        name = title if len(parts) == 1 else '%s_part%d' % (title, index + 1)
        obj = ET.SubElement(resources, '{%s}object' % CORE,
                            {'id': str(index + 2), 'type': 'model', 'name': name})
        mesh_node = ET.SubElement(obj, '{%s}mesh' % CORE)
        vertices = ET.SubElement(mesh_node, '{%s}vertices' % CORE)
        for vertex in part_mesh.vertices:
            ET.SubElement(vertices, '{%s}vertex' % CORE, {
                'x': '%.6f' % vertex[0], 'y': '%.6f' % vertex[1], 'z': '%.6f' % vertex[2]})
        triangles = ET.SubElement(mesh_node, '{%s}triangles' % CORE)
        for face, group in zip(part_mesh.faces, part_groups):
            ET.SubElement(triangles, '{%s}triangle' % CORE, {
                'v1': str(int(face[0])), 'v2': str(int(face[1])), 'v3': str(int(face[2])),
                'pid': '1', 'p1': str(int(group))})
    build = ET.SubElement(root, '{%s}build' % CORE)
    for index in range(len(parts)):
        ET.SubElement(build, '{%s}item' % CORE, {'objectid': str(index + 2)})
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def build_pure(parts, colors, title):
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('[Content_Types].xml', CONTENT_TYPES.encode('utf-8'))
        archive.writestr('_rels/.rels', RELS.encode('utf-8'))
        archive.writestr(MODEL_PART, build_model_xml(parts, colors, title))
    data = payload.getvalue()
    validate_archive(data)
    return data


def _build_archive_lib3mf(parts, colors, title):
    """Write base materials with the official 3MF SDK (preferred backend)."""
    import tempfile
    import lib3mf
    wrapper = lib3mf.Wrapper()
    model = wrapper.CreateModel()
    group = model.AddBaseMaterialGroup()
    indices = []
    for name, rgb in colors:
        indices.append(group.AddMaterial(name, lib3mf.Color(
            int(rgb[0:2], 16), int(rgb[2:4], 16), int(rgb[4:6], 16), 255)))
    resource_id = group.GetResourceID()
    for index, (part_mesh, part_groups) in enumerate(parts):
        mesh_object = model.AddMeshObject()
        mesh_object.SetName(title if len(parts) == 1 else '%s_part%d' % (title, index + 1))
        for vertex in part_mesh.vertices:
            position = lib3mf.Position()
            for axis in range(3):
                position.Coordinates[axis] = float(vertex[axis])
            mesh_object.AddVertex(position)
        for face in part_mesh.faces:
            triangle = lib3mf.Triangle()
            for axis in range(3):
                triangle.Indices[axis] = int(face[axis])
            mesh_object.AddTriangle(triangle)
        properties = []
        for group_index in part_groups:
            prop = lib3mf.TriangleProperties()
            prop.ResourceID = resource_id
            material_index = indices[int(group_index)]
            for axis in range(3):
                prop.PropertyIDs[axis] = material_index
            properties.append(prop)
        mesh_object.SetAllTriangleProperties(properties)
        identity = lib3mf.Transform()
        for axis in range(3):
            identity.Fields[axis][axis] = 1.0
        model.AddBuildItem(mesh_object, identity)
    with tempfile.TemporaryDirectory() as directory:
        temporary = Path(directory) / 'colored.3mf'
        model.QueryWriter('3mf').WriteToFile(str(temporary))
        data = temporary.read_bytes()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if archive.testzip():
            raise ValueError('3MF ZIP CRC failure')
        model_parts = [n for n in archive.namelist() if n.endswith('.model')]
        if not model_parts:
            raise ValueError('3MF lacks a model part')
        ET.fromstring(archive.read(model_parts[0]))
    return data


def build_archive(mesh, groups, colors, title):
    """Prefer the official SDK; fall back to the dependency-free writer.

    Multi-component meshes become one object + build item per component so
    slicers treat each body as independently selectable; per-triangle material
    indices are preserved across all objects via the shared basematerials group.
    """
    try:
        import lib3mf  # noqa: F401
    except ImportError:
        lib3mf = None
    parts = component_parts(mesh, groups)
    if lib3mf is not None:
        try:
            return _build_archive_lib3mf(parts, colors, title), 'lib3mf'
        except Exception as exc:
            print('lib3mf backend failed (%s); falling back to pure Python' % exc,
                  file=sys.stderr)
    return build_pure(parts, colors, title), 'pure-python'


def validate_colored_output(data, expected_parts, colors):
    """Strictly verify our flat multi-object output, including every material index."""
    entries = validate_archive(data)
    rels = ET.fromstring(entries['_rels/.rels'])
    model_path = next(e.attrib['Target'].lstrip('/') for e in rels
                      if e.attrib.get('Type', '').endswith('/3dmodel'))
    root = ET.fromstring(entries[model_path])
    ns = {'m': CORE}
    resources = root.find('m:resources', ns)
    materials = {}
    for group in resources.findall('m:basematerials', ns):
        materials[group.attrib['id']] = [b.attrib['displaycolor'][1:7].upper()
                                        for b in group.findall('m:base', ns)]
    objects = {o.attrib['id']: o for o in resources.findall('m:object', ns)}
    items = root.findall('m:build/m:item', ns)
    if len(items) != len(expected_parts) or len(objects) != len(expected_parts):
        raise ValueError('Colored 3MF object count mismatch')
    checks = []
    for number, (item, (expected_mesh, expected_groups)) in enumerate(zip(items, expected_parts)):
        obj = objects[item.attrib['objectid']]
        transform = item.get('transform')
        if transform:
            values = np.array([float(v) for v in transform.split()])
            if values.shape != (12,) or not np.allclose(values,
                    [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0], atol=1e-8, rtol=0):
                raise ValueError('Unexpected transform in generated colored 3MF')
        if obj.find('m:components', ns) is not None:
            raise ValueError('Unexpected components in generated colored 3MF')
        mesh = obj.find('m:mesh', ns)
        vertices = np.array([[float(v.attrib[a]) for a in ('x', 'y', 'z')]
                             for v in mesh.findall('m:vertices/m:vertex', ns)])
        triangles = mesh.findall('m:triangles/m:triangle', ns)
        faces = np.array([[int(t.attrib[a]) for a in ('v1', 'v2', 'v3')]
                          for t in triangles])
        if (vertices.shape != expected_mesh.vertices.shape or
                not np.allclose(vertices, expected_mesh.vertices, atol=1e-5, rtol=0) or
                not np.array_equal(faces, expected_mesh.faces)):
            raise ValueError('Colored 3MF geometry round-trip mismatch')
        for triangle, group in zip(triangles, expected_groups):
            pid = triangle.get('pid', obj.get('pid'))
            index = int(triangle.get('p1', obj.get('pindex', '0')))
            palette = materials.get(pid, [])
            if index < 0 or index >= len(palette):
                raise ValueError('Colored 3MF material index out of range')
            if any(int(triangle.get(key, str(index))) != index for key in ('p2', 'p3')):
                raise ValueError('Unexpected per-vertex material gradient')
            if palette[index] != colors[int(group)][1].upper():
                raise ValueError('Colored 3MF material round-trip mismatch')
        reloaded = __import__('trimesh').Trimesh(vertices=vertices, faces=faces, process=True)
        report = validate_mesh(reloaded, expected_mesh.extents, tolerance=1e-4,
                              expected_components=len(expected_mesh.split(only_watertight=False)))
        require_valid(report)
        checks.extend(dict(c, name=f'object_{number + 1}.{c["name"]}') for c in report['checks'])
    checks.append({'name': 'color_material_roundtrip', 'status': 'pass',
                   'value': len(items), 'expected': len(expected_parts)})
    return dict(schema_version=1, status='unverified', geometry_status='pass',
                delivery_allowed=True, checks=checks,
                format_validation={'geometry_roundtrip': 'pass', 'materials_roundtrip': 'pass'})


def colorize(model, out, colors, mode, regions, max_colors, title,
             axis='z', cuts=None, zones=None):
    mesh = load_mesh(model)
    mesh.units = 'mm'
    report = validate_mesh(mesh, expected_components=len(mesh.split(only_watertight=False)))
    require_valid(report)
    if colors is None:
        _, probe = face_components(mesh)
        n = max(2, min(len(np.unique(probe)) if len(np.unique(probe)) > 1 else 3, max_colors))
        colors = auto_colors(n, max_colors)
    zone_rules = parse_zones(zones) if zones else None
    original = mesh
    mesh, groups, strategy = prepare_color_mesh(mesh, len(colors), mode, regions,
                                               axis=axis, cuts=cuts, zone_rules=zone_rules)
    refined_report = validate_mesh(mesh, original.extents, tolerance=1e-6,
                                  expected_components=len(original.split(only_watertight=False)))
    require_valid(refined_report)
    if (not np.allclose(mesh.bounds, original.bounds, atol=1e-6, rtol=0)
            or not np.isclose(mesh.volume, original.volume, atol=1e-6, rtol=1e-9)
            or not np.isclose(mesh.area, original.area, atol=1e-6, rtol=1e-9)):
        raise ValueError('Color boundary refinement changed the input surface geometry')
    if int(groups.max()) >= len(colors) or int(groups.min()) < 0:
        raise ValueError('分区组号 %d..%d 超出颜色范围（%d 色）；请核对 cuts/zones 与 --colors'
                         % (int(groups.min()), int(groups.max()), len(colors)))
    used = sorted(int(g) for g in np.unique(groups))
    colors = [colors[i] for i in used]
    remap = {old: new for new, old in enumerate(used)}
    groups = np.array([remap[int(g)] for g in groups], dtype=np.int64)
    data, backend = build_archive(mesh, groups, colors, title or Path(model).stem)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(suffix='.3mf', dir=out.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        report = validate_colored_output(Path(temporary).read_bytes(),
                                         component_parts(mesh, groups), colors)
        os.replace(temporary, out)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    object_count = len(component_parts(mesh, groups))
    multi_note = ('已按连通体导出为 %d 个独立对象，可在切片器中单独选中/移动/旋转；' % object_count
                  if object_count > 1 else '')
    report['artifacts'] = artifact_hashes([out])
    report['color'] = {
        'backend': backend,
        'strategy': strategy,
        'objects': object_count,
        'groups': len(colors),
        'palette': [{'name': name, 'rgb': '#' + rgb} for name, rgb in colors],
        'triangles_per_group': {str(i): int((groups == i).sum()) for i in range(len(colors))},
        'note': ('Colors are material indices. Verify the CFS slot mapping in '
                 'Creality Print before printing. ' + multi_note),
        'status': 'pass',
    }
    Path(str(out) + '.validation.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    Path(str(out) + '.palette.json').write_text(
        json.dumps({'strategy': strategy, 'palette': report['color']['palette']},
                   ensure_ascii=False, indent=2), encoding='utf-8')
    return out, report['color']


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('model', help='STL / OBJ / PLY mesh in millimeters')
    parser.add_argument('--out', help='output .3mf (default: <model>.colored.3mf)')
    parser.add_argument('--colors', help='comma separated colors, e.g. 红,白,蓝 or #FF2020,#F5F5F0')
    parser.add_argument('--auto', action='store_true', help='let the expert pick a palette')
    parser.add_argument('--mode', choices=('auto', 'parts', 'bands', 'axis', 'zones'), default='auto',
                        help='auto: parts when multi-body, else Z bands; '
                             'axis: --axis + --cuts; zones: --zones json (functional zoning)')
    parser.add_argument('--regions', type=int, help='number of Z bands (default: number of colors)')
    parser.add_argument('--axis', choices=('x', 'y', 'z'), default='z',
                        help='axis mode: which axis the cuts apply to')
    parser.add_argument('--cuts', help='axis mode: ascending cut values, e.g. 5,30')
    parser.add_argument('--zones', help='zones mode: spatial zone-rules JSON file (see docstring)')
    parser.add_argument('--max-colors', type=int, default=DEFAULT_MAX_COLORS)
    parser.add_argument('--title')
    args = parser.parse_args()
    if not args.colors and not args.auto:
        parser.error('必须先与用户确认配色：传 --colors "红,白" 或 --auto（专家自动配色）')
    if args.colors and args.auto:
        parser.error('--colors 与 --auto 只能选一个')
    colors = parse_colors(args.colors, args.max_colors) if args.colors else None
    cuts = None
    if args.cuts:
        cuts = [float(s) for s in re.split(r'[,，\s]+', args.cuts.strip()) if s]
        if not cuts:
            parser.error('--cuts 为空')
        if cuts != sorted(cuts):
            parser.error('--cuts 必须是升序分界值')
    out = args.out or str(Path(args.model).with_suffix('')) + '.colored.3mf'
    result, color = colorize(args.model, out, colors, args.mode, args.regions,
                             args.max_colors, args.title,
                             axis=args.axis, cuts=cuts, zones=args.zones)
    print('已导出彩色模型 3MF:', result)
    print('写入后端:', color['backend'], '| 配色策略:', color['strategy'],
          '| 颜色组:', color['groups'], '| 独立对象数:', color['objects'])
    print('调色板:', ', '.join(c['rgb'] for c in color['palette']))
    print('注意: 颜色是材料索引，最终颜色由 Creality Print 中 CFS 料槽映射决定；打印前请核对。')


if __name__ == '__main__':
    main()
