#!/usr/bin/env python3
"""Export a millimeter model 3MF, with escaped metadata and a linked thumbnail.

This is a geometry container, not a slicer project or a sliced print job.
"""
import argparse
import datetime
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile
import xml.etree.ElementTree as ET
import numpy as np
from mesh_io import load_mesh
from mesh_validation import validate_mesh, require_valid, artifact_hashes

CORE = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'
THUMB_REL = REL + '/metadata/thumbnail'
THUMB = 'Metadata/thumbnail.png'


def render_thumbnail(mesh):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(4.8, 4.8), dpi=110)
    try:
        ax = fig.add_subplot(111, projection='3d')
        ax.set_axis_off()
        shade = np.clip(mesh.face_normals @ np.array([.4, -.5, .76]), 0, 1) * .72 + .28
        colors = np.c_[shade * .30, shade * .62, shade, np.ones(len(shade))]
        ax.add_collection3d(Poly3DCollection(mesh.vertices[mesh.faces], facecolors=colors, edgecolor='none'))
        center = mesh.bounds.mean(axis=0)
        radius = float(mesh.extents.max()) / 2
        for i, axis in enumerate('xyz'):
            getattr(ax, f'set_{axis}lim')(center[i] - radius, center[i] + radius)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=22, azim=-55)
        out = io.BytesIO()
        fig.savefig(out, format='png', transparent=True, bbox_inches='tight', pad_inches=0)
        return out.getvalue()
    finally:
        plt.close(fig)


def _xml(root):
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def validate_archive(data):
    """Parse XML and check required parts and thumbnail relationship resolution."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if archive.testzip():
            raise ValueError('3MF ZIP CRC failure')
        entries = {n: archive.read(n) for n in archive.namelist()}
    for name, content in entries.items():
        if name.endswith(('.xml', '.model', '.rels')):
            ET.fromstring(content)
    rels = ET.fromstring(entries['_rels/.rels'])
    models = [r.attrib['Target'].lstrip('/') for r in rels
              if r.attrib.get('Type', '').endswith('/3dmodel')]
    if len(models) != 1 or models[0] not in entries:
        raise ValueError('3MF must reference exactly one root model part')
    model = ET.fromstring(entries[models[0]])
    if model.attrib.get('unit') != 'millimeter':
        raise ValueError('3MF does not declare millimeters')
    if model.find(f'{{{CORE}}}resources') is None or model.find(f'{{{CORE}}}build') is None:
        raise ValueError('3MF lacks resources/build')
    if THUMB in entries and not any(r.attrib.get('Type') == THUMB_REL and
                                    r.attrib.get('Target', '').lstrip('/') == THUMB for r in rels):
        raise ValueError('Thumbnail relationship missing')
    return entries


def export_3mf(stl, out, title=None, author=None, desc=None, thumbnail=True):
    mesh = load_mesh(stl)
    # STL has no unit declaration. Input is explicitly assumed to be millimeters.
    mesh.units = 'mm'
    if mesh.volume < 0:
        mesh.invert()
    report = validate_mesh(mesh, expected_components=len(mesh.split(only_watertight=False)))
    require_valid(report)
    mesh.apply_translation([-mesh.bounds.mean(axis=0)[0], -mesh.bounds.mean(axis=0)[1], -mesh.bounds[0, 2]])
    entries = {n: b for n, b in validate_archive(mesh.export(file_type='3mf')).items()}
    model_key = next(n for n in entries if n.endswith('.model'))
    root = ET.fromstring(entries[model_key])
    resources = root.find(f'{{{CORE}}}resources')
    metadata = {
        'Title': title or Path(stl).stem, 'Designer': author or 'WorkBuddy',
        'Description': desc or '', 'CreationDate': datetime.date.today().isoformat(),
        'Application': 'WorkBuddy creality-3d-modeling',
    }
    for key, value in metadata.items():
        if value:
            node = ET.Element(f'{{{CORE}}}metadata', {'name': key})
            node.text = value
            root.insert(list(root).index(resources), node)
    entries[model_key] = _xml(root)
    if thumbnail:
        entries[THUMB] = render_thumbnail(mesh)
        types = ET.fromstring(entries['[Content_Types].xml'])
        if not any(e.attrib.get('Extension') == 'png' for e in types):
            ET.SubElement(types, f'{{{CT}}}Default', Extension='png', ContentType='image/png')
        entries['[Content_Types].xml'] = _xml(types)
        rels = ET.fromstring(entries['_rels/.rels'])
        used_ids = {e.attrib.get('Id') for e in rels}
        ident = 'thumbnail'
        while ident in used_ids:
            ident += '_'
        ET.SubElement(rels, f'{{{REL}}}Relationship', Id=ident, Type=THUMB_REL, Target='/' + THUMB)
        entries['_rels/.rels'] = _xml(rels)
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    validate_archive(data.getvalue())
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    # Parse exported bytes again before publishing the final path.
    fd, temporary = tempfile.mkstemp(suffix='.3mf', dir=out.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data.getvalue())
        roundtrip = load_mesh(temporary)
        if len(roundtrip.faces) != len(mesh.faces) or not np.allclose(roundtrip.bounds, mesh.bounds, atol=1e-4):
            raise ValueError('3MF round-trip geometry mismatch')
        report = validate_mesh(roundtrip, expected_components=len(mesh.split(only_watertight=False)))
        require_valid(report)
        os.replace(temporary, out)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    report['artifacts'] = artifact_hashes([out])
    report['format_validation'] = {'xml_and_relationships': 'pass', 'geometry_roundtrip': 'pass'}
    out.with_suffix('.3mf.validation.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stl')
    ap.add_argument('--out')
    ap.add_argument('--title')
    ap.add_argument('--author')
    ap.add_argument('--desc')
    ap.add_argument('--no-thumb', action='store_true')
    args = ap.parse_args()
    try:
        import lxml  # noqa: F401
    except ImportError:
        ap.error('模型 3MF 导出需要 lxml（trimesh 的 3MF 写入器依赖）。'
                 '请在隔离虚拟环境执行 python -m pip install -r "$PLUGIN/requirements.txt"，'
                 '或本次仅交付 STL/OBJ/预览与校验报告。')
    result = export_3mf(args.stl, args.out or str(Path(args.stl).with_suffix('.3mf')),
                        args.title, args.author, args.desc, not args.no_thumb)
    print('Exported and round-trip verified model 3MF:', result)
    print('Slicing, material mapping and target-slicer import remain unverified.')


if __name__ == '__main__':
    main()
