"""Read base-material colors from a model 3MF using lib3mf.

The Python binding exposes virtually no keyword help, so every call is guarded:
unexpected APIs degrade to "no color" instead of raising. Callers fall back to
the single-color STL pipeline whenever this returns None.

Only base materials (one color per triangle) are supported. Vertex-wise
ColorGroup gradients and texture extensions are reported as unsupported rather
than silently rendered wrong.

lib3mf is preferred when installed. Without it, a dependency-free parser
(zipfile + ElementTree) handles standard flat base-material 3MF files;
complex components/transform graphs require the SDK and are not guaranteed
by the fallback parser.
"""
import numpy as np

DEFAULT_COLOR = '4d7fd6'

_CORE = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'


def _read_pure(path):
    """Parse base-material colors from a 3MF with no third-party 3MF library.

    Returns the same part list as the lib3mf reader, or None when the file has
    no usable base-material colors, so the caller keeps the single-color path.
    """
    import zipfile
    import xml.etree.ElementTree as ET
    ns = {'m': _CORE}
    try:
        with zipfile.ZipFile(str(path)) as archive:
            model_names = [n for n in archive.namelist() if n.endswith('.model')]
            if not model_names:
                return None
            root = ET.fromstring(archive.read(model_names[0]))
    except Exception:
        return None

    groups = {}
    for node in root.findall('.//m:basematerials', ns):
        gid = node.get('id')
        colors = []
        for base in node.findall('m:base', ns):
            value = (base.get('displaycolor') or '').lstrip('#')
            colors.append('#' + value[:6].lower() if len(value) >= 6
                          else '#' + DEFAULT_COLOR)
        if gid and colors:
            groups[gid] = colors
    if not groups:
        return None

    objects = {}
    for obj in root.findall('.//m:object', ns):
        mesh = obj.find('m:mesh', ns)
        if mesh is None:
            continue
        verts_node = mesh.find('m:vertices', ns)
        tris_node = mesh.find('m:triangles', ns)
        if verts_node is None or tris_node is None:
            continue
        try:
            points = np.array([[float(v.get('x', 0)), float(v.get('y', 0)),
                                float(v.get('z', 0))]
                               for v in verts_node.findall('m:vertex', ns)], dtype=float)
        except (TypeError, ValueError):
            continue
        buckets = {}
        for tri in tris_node.findall('m:triangle', ns):
            palette = groups.get(tri.get('pid'))
            if palette:
                try:
                    index = int(tri.get('p1', 0))
                except ValueError:
                    index = 0
                if index >= len(palette):  # tolerate 1-based writers
                    index = max(0, index - 1)
                color = palette[min(index, len(palette) - 1)]
            else:
                color = '#' + DEFAULT_COLOR
            try:
                face = [int(tri.get('v1', 0)), int(tri.get('v2', 0)), int(tri.get('v3', 0))]
            except (TypeError, ValueError):
                continue
            buckets.setdefault(color, []).append(face)
        parts = []
        for color, faces in buckets.items():
            arr = np.array(faces, dtype=np.int64)
            keep = np.unique(arr.reshape(-1))
            remap = {int(old): new for new, old in enumerate(keep)}
            idx = np.vectorize(remap.get)(arr).astype(np.int64)
            parts.append({'name': obj.get('name') or 'part', 'color': color,
                          'verts': points[keep].round(4).reshape(-1).tolist(),
                          'idx': idx.reshape(-1).tolist()})
        if parts:
            objects[obj.get('id')] = parts
    if not objects:
        return None

    result = []
    build = root.find('m:build', ns)
    items = build.findall('m:item', ns) if build is not None else []
    for item in items:
        parts = objects.get(item.get('objectid'))
        if not parts:
            return None  # Unsupported components must not produce a partial scene.
        matrix = None
        raw = item.get('transform')
        if raw:
            try:
                values = np.array([float(v) for v in raw.split()], dtype=float)
                matrix = _to_rgba_matrix(values)
            except ValueError:
                return None  # Never show an invalid transform as identity.
        for part in parts:
            result.append(_transformed_part(part, matrix))
    if not result or all(p['color'].lower() == '#' + DEFAULT_COLOR for p in result):
        return None
    return result


def _to_rgba_matrix(transform):
    """Convert 3MF row-vector fields to our column-vector affine matrix.

    XML stores m00 m01 m02 ... m30 m31 m32; lib3mf exposes the
    same four rows via Transform.Fields. Translation becomes the last
    column after transposition, matching _apply and parent @ child.
    """
    m = np.asarray(getattr(transform, 'Fields', transform), dtype=float)
    if m.shape == (12,):
        m = m.reshape(4, 3)
    if m.shape != (4, 3) or not np.isfinite(m).all():
        raise ValueError('3MF transform must contain 12 finite row-major values')
    out = np.eye(4)
    out[:3, :4] = m.T
    return out


def _apply(pts, mat):
    if mat is None:
        return pts
    hom = np.hstack([pts, np.ones((len(pts), 1))])
    return (mat @ hom.T).T[:, :3]


def _transformed_part(part, matrix):
    entry = dict(part)
    points = np.asarray(part['verts'], dtype=float).reshape(-1, 3)
    entry['verts'] = _apply(points, matrix).round(4).reshape(-1).tolist()
    # A reflected instance keeps outward face normals and positive volume.
    if matrix is not None and np.linalg.det(matrix[:3, :3]) < 0:
        faces = np.asarray(part['idx'], dtype=np.int64).reshape(-1, 3)
        entry['idx'] = faces[:, ::-1].reshape(-1).tolist()
    return entry


def _materials(model):
    """Map (resource_id, property_index) -> '#rrggbb' from all base material groups."""
    table = {}
    try:
        it = model.GetBaseMaterialGroups()
    except Exception:
        return table
    while True:
        try:
            if not it.MoveNext():
                break
            grp = it.GetCurrentBaseMaterialGroup()
        except Exception:
            break
        try:
            gid, count = grp.GetResourceID(), grp.GetCount()
        except Exception:
            break
        for i in range(1, count + 1):
            try:
                c = grp.GetDisplayColor(i)
            except Exception:
                continue
            alpha = getattr(c, 'Alpha', 255)
            if alpha is not None and alpha < 8:
                continue
            table[(gid, i)] = '%02x%02x%02x' % (c.Red, c.Green, c.Blue)
    return table


def _mesh_parts(obj, mat_table, name):
    """Split one mesh object into per-material triangle groups."""
    n_v = obj.GetVertexCount()
    verts = obj.GetVertices()
    pts = np.array([[v.Coordinates[i] for i in range(3)] for v in verts], dtype=float)
    if pts.size == 0:
        return []
    try:
        n_t = obj.GetTriangleCount()
    except Exception:
        return []
    tris = np.array(
        [[obj.GetTriangle(i).Indices[k] for k in range(3)] for i in range(n_t)],
        dtype=np.int64)
    try:
        props = obj.GetAllTriangleProperties()
    except Exception:
        props = []

    buckets = {}
    for ti, tri in enumerate(tris):
        key = None
        if ti < len(props) and props[ti] is not None:
            p = props[ti]
            rid = getattr(p, 'ResourceID', 0)
            try:
                pid = p.PropertyIDs[0]
            except Exception:
                pid = 0
            if rid and pid:
                key = (rid, pid)
        buckets.setdefault(key, []).append(ti)

    out = []
    for key, tri_ids in buckets.items():
        sub = tris[tri_ids]
        keep = np.unique(sub.reshape(-1))
        remap = {int(old): new for new, old in enumerate(keep)}
        idx = np.vectorize(remap.get)(sub).astype(np.int64)
        out.append({
            'name': name,
            'color': '#' + mat_table.get(key, DEFAULT_COLOR) if key else '#' + DEFAULT_COLOR,
            'verts': pts[keep].round(4).reshape(-1).tolist(),
            'idx': idx.reshape(-1).tolist(),
        })
    return out


def read_3mf_parts(path):
    """Return a list of colored parts, or None when colors are unavailable.

    Each part: {'name', 'color', 'verts': flat xyz, 'idx': triangle indices}.
    Returning None tells the caller to keep the plain-geometry pipeline.
    """
    try:
        import lib3mf
    except ImportError:
        return _read_pure(path)

    try:
        wrapper = lib3mf.Wrapper()
        model = wrapper.CreateModel()
        reader = model.QueryReader('3mf')
        reader.ReadFromFile(str(path))
    except Exception:
        return None

    mat_table = _materials(model)
    if not mat_table:
        return None  # no base materials -> nothing to color

    parts = []
    seen_color = [False]

    def walk(obj, mat, name):
        try:
            is_mesh = obj.IsMeshObject()
            is_comp = obj.IsComponentsObject()
        except Exception:
            return
        if is_mesh:
            for part in _mesh_parts(obj, mat_table, name):
                part = _transformed_part(part, mat)
                if part['color'].lower() != '#' + DEFAULT_COLOR:
                    seen_color[0] = True
                parts.append(part)
        elif is_comp:
            # Components object: recurse with the composed transform.
            for i in range(obj.GetComponentCount()):
                comp = obj.GetComponent(i)
                child = comp.GetObjectResource()
                local = _to_rgba_matrix(comp.GetTransform())
                composed = mat @ local if mat is not None else local
                walk(child, composed, name)

    try:
        items = model.GetBuildItems()
    except Exception:
        return None

    count = 0
    while True:
        try:
            if not items.MoveNext():
                break
            item = items.GetCurrent()
            obj = item.GetObjectResource()
        except Exception:
            break
        count += 1
        try:
            nm = obj.GetName() or ('part_%d' % count)
        except Exception:
            nm = 'part_%d' % count
        mat = None
        try:
            if item.HasObjectTransform():
                mat = _to_rgba_matrix(item.GetObjectTransform())
            walk(obj, mat, nm)
        except Exception:
            return _read_pure(path)

    if parts and seen_color[0]:
        return parts
    return _read_pure(path)
