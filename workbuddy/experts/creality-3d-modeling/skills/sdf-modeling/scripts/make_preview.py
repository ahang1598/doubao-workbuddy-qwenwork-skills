#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STL → 模型数据内嵌的交互式三维预览页（three.js + OrbitControls）

特点：
  - 模型以 base64 STL 内嵌；Three.js 从 CDN 加载，需要网络与 WebGL
  - 输入支持 .stl / .3mf / .obj / .ply 等（非 STL 经 trimesh 转一手，Scene 会先合并）
  - 包围盒尺寸与三角面数在**运行时从模型解析**，不依赖外部 spec，按输入几何与单位假设显示
  - 支持轨道旋转/缩放/平移、自动旋转、线框、多视角、网格与坐标轴、
    「📐 尺寸标注」开关（X/Y/Z 工程标注线与数值标签）
  - 右侧菜单栏可一键收起/展开，默认展开；折叠逻辑独立于 three.js，CDN/WebGL 失败时仍可用
  - 可选 --spec 附加关键尺寸表，可选 --note 附加说明文字
  - 多材质着色：输入 .3mf 且文件确有 base materials 时，按每个 (对象 × 材质)
    分组渲染真实颜色。优先用官方 lib3mf 解析，未安装时退回内置纯 Python 解析。
  - 无 base materials 的多对象 3MF 使用对象区分色并明确标注非材料颜色；单对象或无法解析时退回单色。
  - 不可信对象名称以 HTML raw-text 安全 JSON 编码嵌入；模板使用单次替换，防止数据重入。

用法：
    python3 make_preview.py model.stl
    python3 make_preview.py multi.3mf --out preview.html     # 自动着色
    python3 make_preview.py model.3mf --out preview.html --title "增高台"
    python3 make_preview.py model.stl --spec model.spec.json --note "需树状支撑"
    python3 make_preview.py model.stl --dims      # 尺寸标注层默认展开
"""

import argparse
import base64
import html
import json
import os
import re
import sys


def load_stl_bytes(path):
    """读入模型并统一转成二进制 STL 字节。

    应用场景节点变换并展开实例，再统一导出 STL。
    """
    from mesh_io import load_mesh
    return load_mesh(path).export(file_type='stl')


def safe_json_for_html_script(value):
    """Serialize JSON for an HTML raw-text script element safely.

    HTML parsers recognize a literal ``</script`` even when the element has
    type="text/plain". Escaping angle brackets prevents untrusted model names
    or metadata from terminating the element before JSON.parse sees it.
    """
    payload = json.dumps(
        value, ensure_ascii=False, separators=(',', ':'), allow_nan=False
    )
    return (payload
            .replace('&', r'\u0026')
            .replace('<', r'\u003c')
            .replace('>', r'\u003e')
            .replace('\u2028', r'\u2028')
            .replace('\u2029', r'\u2029'))


def render_template(template, replacements):
    """Replace template tokens in one pass; inserted data is never re-scanned."""
    token_pattern = re.compile(r'__[A-Z0-9_]+__')
    tokens = set(token_pattern.findall(template))
    missing = tokens.difference(replacements)
    if missing:
        raise ValueError('missing template replacements: ' + ', '.join(sorted(missing)))
    return token_pattern.sub(lambda match: str(replacements[match.group(0)]), template)


CREASE_ANGLE_DEG = 32.0


def split_sharp_edges(vertices, faces, angle_deg=CREASE_ANGLE_DEG):
    """Duplicate vertices across hard edges so three.js can shade correctly.

    The parts path builds an INDEXED BufferGeometry and calls
    computeVertexNormals(). STL exports weld coincident vertices, so a 90°
    step and a flat panel share vertices; averaging their normals paints a
    soft wedge along the seam. Because triangulation diagonals run obliquely,
    those wedges show up as diagonal stripes across otherwise flat panels.

    Splitting by dihedral angle (like a slicer's auto-smooth) fixes it:
    faces within ``angle_deg`` keep sharing vertices (round surfaces stay
    round), steeper junctions get their own vertices (hard edges stay sharp).
    Triangulation is unchanged -- same faces, same positions, more vertices.

    Args:
        vertices: flat iterable of x,y,z floats, or an (N,3) array.
        faces: flat iterable of vertex indices, or an (M,3) array.

    Returns:
        (verts_flat, idx_flat) with the same number of triangles.
    """
    import numpy as np

    v = np.asarray(vertices, dtype=float)
    if v.ndim == 1:
        v = v.reshape(-1, 3)
    f = np.asarray(faces, dtype=np.int64)
    if f.ndim == 1:
        f = f.reshape(-1, 3)
    if not len(f):
        return v.reshape(-1).tolist(), f.reshape(-1).tolist()

    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    norm = np.linalg.norm(n, axis=1)
    safe = np.where(norm > 0, norm, 1.0)
    fn = n / safe[:, None]
    cos_t = np.cos(np.radians(angle_deg))

    # vertex -> incident faces
    incident = {}
    for fi, face in enumerate(f):
        for vi in face:
            vi = int(vi)
            incident.setdefault(vi, []).append(fi)

    def face_groups(vlist):
        """Union-find over faces around one vertex by dihedral angle."""
        parent = {fi: fi for fi in vlist}

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        for i in range(len(vlist)):
            for j in range(i + 1, len(vlist)):
                a, b = vlist[i], vlist[j]
                if float(np.dot(fn[a], fn[b])) >= cos_t:
                    ra, rb = find(a), find(b)
                    if ra != rb:
                        parent[ra] = rb
        roots = {}
        groups = {}
        for fi in vlist:
            r = find(fi)
            if r not in roots:
                roots[r] = len(roots)
            groups[fi] = roots[r]
        return groups

    new_verts = []
    new_idx = []
    cache = {}
    for fi, face in enumerate(f):
        for vi in face:
            vi = int(vi)
            if vi not in cache:
                cache[vi] = {}
            g = cache[vi]
            if not g:
                g.update(face_groups(incident[vi]))
            key = (vi, g[fi])
            if key not in cache:
                cache[key] = len(new_verts)
                new_verts.append(v[vi])
            new_idx.append(cache[key])
    return np.asarray(new_verts, dtype=float).reshape(-1).tolist(), \
        np.asarray(new_idx, dtype=np.int64).reshape(-1).tolist()


def read_scene_parts(path):
    """Read multi-object scene instances and bake each world transform.

    Returns parts list [{'name','color','verts','idx'}], or None when there
    are fewer than two geometry instances or the scene cannot be read. The
    palette is only an object-disambiguation aid; it is not material data.
    """
    try:
        import trimesh
        scene = trimesh.load(path, force='scene', process=False)
    except Exception:
        return None

    # Geometry keys are resources, not scene instances. A single geometry can
    # be referenced by several nodes with different transforms, so iterate
    # nodes_geometry and bake each node's world transform into a copy.
    try:
        nodes = list(scene.graph.nodes_geometry)
    except Exception:
        return None
    if len(nodes) < 2:
        return None

    palette = ['#4d7fd6', '#e08a3c', '#4db6a0', '#c96fb5',
               '#8bc34a', '#b39ddb', '#ef6c6c', '#64b5f6']
    parts = []
    for i, node_name in enumerate(nodes):
        try:
            transform, geometry_name = scene.graph[node_name]
            geometry = scene.geometry[geometry_name]
            if not isinstance(geometry, trimesh.Trimesh):
                continue
            instance = geometry.copy()
            instance.apply_transform(transform)
            units = getattr(scene, 'units', None)
            if units and str(units).lower() not in ('mm', 'millimeter', 'millimeters'):
                instance.convert_units('mm')
            if instance.is_empty or not len(instance.vertices) or not len(instance.faces):
                continue
            parts.append({
                'name': str(node_name),
                'color': palette[i % len(palette)],
                'verts': instance.vertices.astype(float).reshape(-1).tolist(),
                'idx': instance.faces.astype(int).reshape(-1).tolist(),
            })
        except Exception as exc:
            print(f'note: skipped scene node {node_name!r}: {exc}', file=sys.stderr)

    return parts or None

TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__ · 三维预览</title>
<style>
  :root{
    --bg:#0f1115; --panel:#171a21; --panel2:#1e222b; --line:#2a2f3a;
    --txt:#e8ecf3; --dim:#8a94a6; --acc:#4da3ff; --ok:#3ecf8e; --warn:#ffb84d;
  }
  *{box-sizing:border-box;margin:0;padding:0}
  html,body{height:100%}
  body{background:var(--bg);color:var(--txt);
       font:14px/1.55 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;
       display:flex;flex-direction:column;overflow:hidden}
  header{padding:12px 18px;border-bottom:1px solid var(--line);
         display:flex;flex-wrap:wrap;gap:14px;align-items:baseline;
         background:var(--panel)}
  header h1{font-size:16px;font-weight:600}
  header .meta{font-size:12.5px;color:var(--dim)}
  header .meta b{color:var(--acc);font-weight:600}
  main{flex:1;display:flex;min-height:0;position:relative}
  #view{flex:1;position:relative;min-width:0}
  canvas{display:block}
  aside{width:268px;flex:none;border-left:1px solid var(--line);
        background:var(--panel);padding:14px;overflow:auto;
        transition:width .18s ease,padding .18s ease,border-left-width .18s ease}
  aside.collapsed{width:0;padding-left:0;padding-right:0;
                  border-left-width:0;overflow:hidden}
  #panel-toggle{position:absolute;z-index:6;top:50%;right:268px;
        transform:translateY(-50%);width:20px;height:54px;margin:0;padding:0;
        border:1px solid var(--line);border-right:none;
        border-radius:8px 0 0 8px;background:var(--panel2);color:var(--dim);
        font-size:16px;line-height:1;display:flex;align-items:center;
        justify-content:center;cursor:pointer;transition:right .18s ease}
  #panel-toggle:hover{color:var(--acc);border-color:var(--acc)}
  #panel-toggle.collapsed{right:0}
  aside h2{font-size:12px;letter-spacing:.06em;color:var(--dim);
           text-transform:uppercase;margin:16px 0 8px}
  aside h2:first-child{margin-top:0}
  table{width:100%;border-collapse:collapse;font-size:12.5px}
  td{padding:4px 0;border-bottom:1px solid var(--line)}
  td:last-child{text-align:right;color:var(--acc);font-variant-numeric:tabular-nums}
  button{width:100%;padding:8px 10px;margin:3px 0;border-radius:8px;
         border:1px solid var(--line);background:var(--panel2);color:var(--txt);
         font-size:13px;cursor:pointer;text-align:left}
  button:hover{border-color:var(--acc)}
  button.on{border-color:var(--acc);color:var(--acc)}
  .part-row{display:flex;align-items:center;gap:6px;margin:4px 0}
  .part-row .nm{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;
       white-space:nowrap;font-size:12.5px;cursor:pointer}
  .part-row .nm:hover{color:var(--acc)}
  .part-row.sel .nm{color:var(--acc);font-weight:600}
  .part-row.hov{background:var(--panel2);border-radius:6px;padding-left:4px}
  .part-row.hov .nm{color:var(--acc)}
  .part-row.hidden .nm{color:var(--dim);text-decoration:line-through}
  .mini{width:auto;flex:none;padding:3px 7px;margin:0;font-size:11.5px;
        border:1px solid var(--line);border-radius:6px;background:var(--panel2);
        color:var(--dim);cursor:pointer}
  .mini:hover{border-color:var(--acc);color:var(--acc)}
  .mini.act{border-color:var(--acc);color:var(--acc)}
  .note{font-size:12px;color:var(--dim);line-height:1.6}
  #tip{position:absolute;left:14px;bottom:14px;font-size:11.5px;
       color:var(--dim);background:rgba(15,17,21,.72);padding:5px 9px;
       border-radius:8px;pointer-events:none}
</style>
</head>
<body>
<header>
  <h1>__TITLE__</h1>
  <div class="meta">
    包围盒 <b id="meta-dims">…</b> ·
    三角面 <b id="meta-tris">…</b> ·
    封闭体积 <b id="meta-vol">…</b> · __VALIDATION__ · __COLORNOTE__
  </div>
</header>
<main>
  <div id="view"><div id="load-status" style="position:absolute;top:14px;left:14px;z-index:2">正在加载三维预览，需要网络访问 CDN 和 WebGL。</div><div id="tip">悬停高亮 · 拖动旋转 · 单击抬高(自动透明)/复位 · Ctrl+单击单独切换透明 · Shift+单击隐藏</div></div>
  <button id="panel-toggle" type="button" aria-label="收起或展开右侧菜单栏" aria-expanded="true" title="收起菜单栏">›</button>
  <aside id="panel">
    __SPECBLOCK__
    <div id="parts-section" style="display:none">
      <h2>零件 · 直接在模型上点击</h2>
      <p class="note" style="margin-bottom:8px">悬停高亮 · 单击 = 抬高(自动透明)/复位 · Ctrl/⌘+单击 = 单独切换透明 · Shift+单击 = 隐藏 · Alt+双击 = 恢复全部</p>
      <div id="parts-list"></div>
      <button id="b-explode">拆分抬高（选中件）</button>
      <button id="b-explode-all">全部零件分层抬高</button>
      <button id="b-collapse-all">全部复位</button>
    </div>
    <h2>视角</h2>
    <button id="b-front">正面 (X)</button>
    <button id="b-side">侧面 (Y)</button>
    <button id="b-top">俯视 (Z)</button>
    <button id="b-iso">等轴测</button>
    <h2>显示</h2>
    <button id="b-rot">▶ 自动旋转</button>
    <button id="b-wire">线框</button>
    <button id="b-grid">网格 / 坐标轴</button>
    <button id="b-dims">📐 尺寸标注</button>
    <button id="b-reset">重置视角</button>
    __NOTEBLOCK__
  </aside>
</main>

<script>
// 右侧菜单栏收起/展开：独立脚本，不依赖 three.js 或 WebGL。默认展开。
(function(){
  var panel = document.getElementById('panel');
  var btn = document.getElementById('panel-toggle');
  var collapsed = false;
  function apply(){
    panel.classList.toggle('collapsed', collapsed);
    btn.classList.toggle('collapsed', collapsed);
    btn.textContent = collapsed ? '‹' : '›';
    btn.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
    btn.title = collapsed ? '展开菜单栏' : '收起菜单栏';
    // 过渡结束后再兜底触发一次，兼容不支持 ResizeObserver 的浏览器
    setTimeout(function(){ window.dispatchEvent(new Event('resize')); }, 220);
  }
  btn.addEventListener('click', function(){ collapsed = !collapsed; apply(); });
  apply();
})();
</script>

<script type="importmap">
{"imports":{
  "three":"https://unpkg.com/three@0.160.0/build/three.module.js",
  "three/addons/":"https://unpkg.com/three@0.160.0/examples/jsm/"
}}
</script>
<script type="text/plain" id="stl-data">__B64__</script>
<script type="text/plain" id="parts-data">__PARTS__</script>

<script type="module">
try {
const THREE = await import('three');
const { OrbitControls } = await import('three/addons/controls/OrbitControls.js');
const { STLLoader } = await import('three/addons/loaders/STLLoader.js');

const host = document.getElementById('view');
const scene = new THREE.Scene();
const modelGroup = new THREE.Group();
scene.add(modelGroup);
scene.background = new THREE.Color(0x0f1115);

const camera = new THREE.PerspectiveCamera(42, 1, 1, 4000);
const renderer = new THREE.WebGLRenderer({antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
host.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

scene.add(new THREE.HemisphereLight(0xbcd6ff, 0x20242e, 1.0));
const key = new THREE.DirectionalLight(0xffffff, 1.5);
key.position.set(160, 240, 200); scene.add(key);
const fill = new THREE.DirectionalLight(0x88aaff, 0.6);
fill.position.set(-180, -60, -140); scene.add(fill);

const grid = new THREE.GridHelper(500, 25, 0x2a2f3a, 0x1c2029);
scene.add(grid);
const axes = new THREE.AxesHelper(80);
axes.position.y = 0.2; scene.add(axes);

// ---- 模型加载：多材质分组模式 / 单色 STL 模式 ----
const solidMeshes = [];
const wireMeshes = [];
const size = new THREE.Vector3();
let tris;

if (__ISPARTS__) {
  const parts = JSON.parse(document.getElementById('parts-data').textContent.trim());
  const box = new THREE.Box3();
  const built = parts.map(p => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p.verts, 3));
    g.setIndex(p.idx);
    g.rotateX(-Math.PI / 2);            // Z-up → three.js 的 Y-up
    g.computeBoundingBox();
    box.union(g.boundingBox);
    return { g: g, color: p.color };
  });
  const ctr = box.getCenter(new THREE.Vector3());
  const wholeSize = box.getSize(new THREE.Vector3()).length();
  built.forEach(o => {
    // 以装配中心为原点，记录本零件中心的径向方向（爆炸/抬高的移动方向）
    const pc = o.g.boundingBox.getCenter(new THREE.Vector3());
    const dir = pc.clone().sub(ctr);
    // 中心几乎与装配中心重合的件（如主体底座）记为参考件：保持实心作为
    // 视觉基准，但也要能被点击抬高。原来给零向量会让 setLift() 的
    // position.copy(dir).multiplyScalar(d) 乘出零位移，表现为“点了没反应”。
    o.isReference = dir.length() < wholeSize * 0.06;
    o.explodeDir = o.isReference
      ? new THREE.Vector3(0, 1, 0)   // 兜底：参考件沿 +Y（three.js 上）抬起
      : dir.normalize().clone();
    o.g.translate(-ctr.x, -box.min.y, -ctr.z);  // 整体居中，底面贴网格
    o.g.computeVertexNormals();
    const m = new THREE.Mesh(o.g, new THREE.MeshStandardMaterial({
      color: new THREE.Color(o.color), metalness: 0.06, roughness: 0.55, flatShading: false
    }));
    m.userData.explodeDir = o.explodeDir;
    m.userData.isReference = o.isReference;
    modelGroup.add(m); solidMeshes.push(m);
    const w = new THREE.Mesh(o.g, new THREE.MeshBasicMaterial({
      color: 0x4da3ff, wireframe: true, transparent: true, opacity: 0.35
    }));
    w.visible = false; modelGroup.add(w); wireMeshes.push(w);
  });
  box.getSize(size);
  tris = built.reduce((n, o) => n + o.g.index.count / 3, 0);
} else {
  const b64 = document.getElementById('stl-data').textContent.trim();
  const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer;
  const geo = new STLLoader().parse(bin);
  geo.rotateX(-Math.PI / 2);              // STL 为 Z-up，转 three.js 的 Y-up
  geo.computeBoundingBox();
  const bb = geo.boundingBox;
  const c0 = bb.getCenter(new THREE.Vector3());
  geo.translate(-c0.x, -bb.min.y, -c0.z); // 居中，底面贴网格
  geo.computeVertexNormals();
  const mesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({
    color: 0x4d7fd6, metalness: 0.06, roughness: 0.55, flatShading: false
  }));
  modelGroup.add(mesh); solidMeshes.push(mesh);
  const wf = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({
    color: 0x4da3ff, wireframe: true, transparent: true, opacity: 0.35
  }));
  wf.visible = false; modelGroup.add(wf); wireMeshes.push(wf);
  geo.computeBoundingBox();
  geo.boundingBox.getSize(size);
  tris = geo.attributes.position.count / 3;
}
// 按原 STL 的 X/Y/Z 顺序显示。Three.js 的 size.y 已经是原 Z。
document.getElementById('meta-dims').textContent =
  size.x.toFixed(1) + ' × ' + size.z.toFixed(1) + ' × ' + size.y.toFixed(1) + ' mm (X/Y/Z)';
document.getElementById('meta-tris').textContent = tris.toLocaleString();
document.getElementById('meta-vol').textContent =
  '__VOLUME__';

// ---- 尺寸标注层（开关控制，默认按 __DIMSON__ 决定是否展开）----
const dimsGroup = new THREE.Group();
modelGroup.add(dimsGroup);
const DIMC = 0xffb84d;
const DIMC_CSS = '#ffb84d';
const OFF = Math.max(size.x, size.y, size.z) * 0.10;
const dimMat = new THREE.LineBasicMaterial({
  color: DIMC, depthTest: false, transparent: true, opacity: 0.95
});

function dimLabel(text){
  const pad = 14, fs = 46;
  const c = document.createElement('canvas');
  let g = c.getContext('2d');
  g.font = '600 ' + fs + 'px system-ui, -apple-system, sans-serif';
  const w = Math.ceil(g.measureText(text).width) + pad * 2;
  const h = fs + pad * 2;
  c.width = w; c.height = h;
  g = c.getContext('2d');
  g.font = '600 ' + fs + 'px system-ui, -apple-system, sans-serif';
  g.fillStyle = 'rgba(15,17,21,0.85)';
  g.fillRect(0, 0, w, h);
  g.strokeStyle = DIMC_CSS; g.lineWidth = 3;
  g.strokeRect(1.5, 1.5, w - 3, h - 3);
  g.fillStyle = '#ffd08a';
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(text, w / 2, h / 2 + 2);
  const tex = new THREE.CanvasTexture(c);
  tex.minFilter = THREE.LinearFilter;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({
    map: tex, depthTest: false, transparent: true
  }));
  const s = Math.max(size.x, size.y, size.z) * 0.055;
  sp.scale.set(s * w / h, s, 1);
  sp.renderOrder = 999;
  return sp;
}

function dimLine(p1, p2, text, tickDir){
  const pts = [p1, p2];
  const geo = new THREE.BufferGeometry().setFromPoints(pts);
  const line = new THREE.Line(geo, dimMat);
  line.renderOrder = 998;
  dimsGroup.add(line);
  const t = tickDir.clone().normalize().multiplyScalar(OFF * 0.3);
  [p1, p2].forEach(p => {
    const g2 = new THREE.BufferGeometry().setFromPoints(
      [p.clone().sub(t), p.clone().add(t)]);
    const tk = new THREE.Line(g2, dimMat);
    tk.renderOrder = 998;
    dimsGroup.add(tk);
  });
  const lb = dimLabel(text);
  lb.position.copy(p1.clone().add(p2).multiplyScalar(0.5)
    .add(tickDir.clone().normalize().multiplyScalar(OFF * 0.55)));
  dimsGroup.add(lb);
}

// 包围盒（已平移到底面贴网格、居中）
const hx = size.x / 2, hz = size.z / 2, H = size.y;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
dimLine(V(-hx, 0, -hz - OFF), V(hx, 0, -hz - OFF),
        'X ' + size.x.toFixed(1) + ' mm', V(0, 0, -1));           // 长度
dimLine(V(hx + OFF, 0, -hz), V(hx + OFF, 0, hz),
        'Y ' + size.z.toFixed(1) + ' mm', V(1, 0, 0));            // 宽度
dimLine(V(hx + OFF, 0, -hz - OFF), V(hx + OFF, H, -hz - OFF),
        'Z ' + size.y.toFixed(1) + ' mm', V(1, 0, -1));           // 高度
dimsGroup.visible = __DIMSON__;

function fit(){
  modelGroup.rotation.set(0, 0, 0);
  const r = Math.max(size.x, size.y * 3, size.z) * 1.35;
  camera.position.set(r * 0.75, r * 0.62, r * 0.95);
  controls.target.set(0, size.y * 0.42, 0);
}
function resize(){
  const w = host.clientWidth, h = host.clientHeight;
  renderer.setSize(w, h);
  camera.aspect = w / h; camera.updateProjectionMatrix();
}
addEventListener('resize', resize); resize(); fit();
// 侧栏收起/展开会改变 #view 宽度，需在过渡期间持续重算画布
if (window.ResizeObserver) new ResizeObserver(resize).observe(host);

const $ = id => document.getElementById(id);
let auto = false;
$('b-rot').onclick = e => { auto = !auto;
  e.target.classList.toggle('on', auto);
  e.target.textContent = auto ? '⏸ 停止旋转' : '▶ 自动旋转'; };
let wire = false;
$('b-wire').onclick = e => { wire = !wire;
  e.target.classList.toggle('on', wire);
  wireMeshes.forEach(w => w.visible = wire);
  solidMeshes.forEach(m => m.visible = !wire); };
let gshow = true;
$('b-grid').onclick = e => { gshow = !gshow;
  e.target.classList.toggle('on', !gshow);
  grid.visible = axes.visible = gshow; };
let dims = __DIMSON__;
$('b-dims').classList.toggle('on', dims);
$('b-dims').onclick = e => { dims = !dims;
  e.target.classList.toggle('on', dims);
  dimsGroup.visible = dims; };
$('b-reset').onclick = () => fit();
const views = {
  'b-front': [1, 0.25, 0], 'b-side': [0, 0.25, 1],
  'b-top':  [0.001, 1, 0.001], 'b-iso': [0.8, 0.62, 1]
};
for (const id in views){
  $(id).onclick = () => {
    const [x, y, z] = views[id];
    const r = Math.max(size.x, size.y * 3, size.z) * 1.5;
    camera.position.set(x * r, y * r, z * r);
    controls.target.set(0, size.y * 0.42, 0);
  };
}
// ---- 零件级控制：选中 / 显隐 / 抬高（仅多零件时可用）----
const partMeshes = [];   // {mesh, wire, name, dir, lifted, ghost}
if (__ISPARTS__) {
  const parts = JSON.parse(document.getElementById('parts-data').textContent.trim());
  solidMeshes.forEach((m, i) => {
    const w = wireMeshes[i];
    let dir = (m.userData && m.userData.explodeDir) ? m.userData.explodeDir : new THREE.Vector3(0, 1, 0);
    // Guard against a zero direction from any source: every part must move.
    if (dir.length() < 1e-6) dir = new THREE.Vector3(0, 1, 0);
    const isReference = !!(m.userData && m.userData.isReference);
    partMeshes.push({ mesh: m, wire: w,
      name: (parts[i] && parts[i].name) ? parts[i].name : ('零件 ' + (i+1)),
      dir: dir, isReference: isReference,
      lifted: false, ghost: false });
  });
  document.getElementById('parts-section').style.display = 'block';
  const list = document.getElementById('parts-list');
  let lastTouched = -1;   // 仅用于连点切换的内部记忆，不驱动高亮
  let hovered = -1;
  function refresh(){
    partMeshes.forEach((p, i) => {
      const row = document.getElementById('prow-' + i);
      if (!row) return;
      row.classList.toggle('hov', i === hovered);
      row.classList.toggle('hidden', !p.mesh.visible);
      // 高亮完全由悬停驱动：移开即取消；抬高/复位状态独立保留
      p.mesh.material.emissive.setHex(i === hovered ? 0x2f6db5 : 0x000000);
      const up = document.getElementById('lift-' + i);
      if (up) up.classList.toggle('act', p.lifted);
      const gh = document.getElementById('ghost-' + i);
      if (gh) gh.classList.toggle('act', p.ghost);
    });
  }
  function setHover(i){
    if (hovered === i) return;
    hovered = i;
    renderer.domElement.style.cursor = i >= 0 ? 'pointer' : 'grab';
    refresh();
  }
  // 只读调试出口：便于在浏览器控制台核对零件状态与移动方向
  window.__previewParts = partMeshes;
  const LIFT_DIST = () => Math.max(size.x, size.y, size.z) * 0.45;
  // 只改材质，不刷新（由 setLift / setGhost 统一刷新）
  function applyGhost(p, ghost){
    p.ghost = ghost;
    p.mesh.material.transparent = ghost;
    p.mesh.material.opacity = ghost ? 0.28 : 1.0;
    p.mesh.material.depthWrite = !ghost;
    p.mesh.material.needsUpdate = true;
  }
  function setLift(i, lifted){
    const p = partMeshes[i];
    p.lifted = lifted;
    const d = lifted ? LIFT_DIST() : 0;
    p.mesh.position.copy(p.dir).multiplyScalar(d);
    if (p.wire) p.wire.position.copy(p.mesh.position);
    // 抬高即半透明，复位即恢复不透明；参考件保持实心作为基准
    if (!p.isReference) applyGhost(p, lifted);
    refresh();
  }
  function setVisible(i, v){
    const p = partMeshes[i];
    p.mesh.visible = v;
    if (p.wire) p.wire.visible = v && wire;
    refresh();
  }
  function setGhost(i, ghost){
    applyGhost(partMeshes[i], ghost);
    refresh();
  }
  partMeshes.forEach((p, i) => {
    const row = document.createElement('div');
    row.className = 'part-row'; row.id = 'prow-' + i;
    const nm = document.createElement('span');
    nm.className = 'nm'; nm.textContent = p.name;
    nm.title = '悬停高亮；点击抬高/复位';
    nm.onclick = () => { lastTouched = i; setLift(i, !p.lifted); };
    row.onmouseenter = () => setHover(i);
    row.onmouseleave = () => setHover(-1);
    const eye = document.createElement('button');
    eye.className = 'mini'; eye.textContent = '显/隐'; eye.title = '切换可见性';
    eye.onclick = () => setVisible(i, !p.mesh.visible);
    const up = document.createElement('button');
    up.className = 'mini'; up.id = 'lift-' + i; up.textContent = '↑';
    up.title = '抬高/复位该零件';
    up.onclick = () => setLift(i, !p.lifted);
    const dn = document.createElement('button');
    dn.className = 'mini'; dn.textContent = '↓'; dn.title = '复位该零件';
    dn.onclick = () => setLift(i, false);
    const gh = document.createElement('button');
    gh.className = 'mini'; gh.id = 'ghost-' + i; gh.textContent = '透';
    gh.title = '半透明/不透明切换';
    gh.onclick = () => setGhost(i, !p.ghost);
    row.appendChild(nm); row.appendChild(eye); row.appendChild(gh);
    row.appendChild(up); row.appendChild(dn);
    list.appendChild(row);
  });
  $('b-explode').onclick = () => {
    const target = hovered >= 0 ? hovered : lastTouched;
    if (target < 0) { alert('请先把鼠标移到要抬高的零件上'); return; }
    lastTouched = target;
    setLift(target, true);
  };
  $('b-explode-all').onclick = () => {
    partMeshes.forEach((p, i) => {
      p.lifted = true;
      const d = (i + 1) * LIFT_DIST() * 0.7;
      p.mesh.position.copy(p.dir).multiplyScalar(d);
      if (p.wire) p.wire.position.copy(p.mesh.position);
      if (!p.isReference) applyGhost(p, true);   // 抬高即半透明，参考件保持实心
    });
    refresh();
  };
  $('b-collapse-all').onclick = () => {
    partMeshes.forEach((p, i) => setLift(i, false));
  };
  // 直接点击模型：单击抬高/复位，Shift+单击显隐，点击空白取消选中。
  // 用 pointerdown/up 的位移阈值区分点击与轨道旋转拖拽。
  const raycaster = new THREE.Raycaster();
  const mouse = new THREE.Vector2();
  let downXY = null;
  // 单一拾取入口：只返回射线实际命中的零件，绝不被 lastTouched 覆盖
  function pick(ev){
    const r = renderer.domElement.getBoundingClientRect();
    mouse.x = ((ev.clientX - r.left) / r.width) * 2 - 1;
    mouse.y = -((ev.clientY - r.top) / r.height) * 2 + 1;
    raycaster.setFromCamera(mouse, camera);
    const hits = raycaster.intersectObjects(
      partMeshes.filter(p => p.mesh.visible).map(p => p.mesh), false);
    return hits.length ? partMeshes.findIndex(p => p.mesh === hits[0].object) : -1;
  }
  renderer.domElement.addEventListener('pointerdown', ev => {
    downXY = [ev.clientX, ev.clientY];
    setHover(-1);
  });
  // 悬停高亮：raycast 命中即高亮，移开恢复
  renderer.domElement.addEventListener('pointermove', ev => {
    if (downXY) return;                 // 拖拽旋转中不更新悬停
    setHover(pick(ev));
  });
  renderer.domElement.addEventListener('pointerleave', () => { downXY = null; setHover(-1); });
  renderer.domElement.addEventListener('pointercancel', () => { downXY = null; setHover(-1); });
  renderer.domElement.addEventListener('pointerup', ev => {
    if (ev.button !== 0 || !downXY) return;
    const dx = ev.clientX - downXY[0], dy = ev.clientY - downXY[1];
    downXY = null;
    if (dx * dx + dy * dy > 25){        // 拖拽：不操作零件，仅恢复悬停
      setHover(pick(ev));
      return;
    }
    const idx = pick(ev);               // 点击：永远作用于实际命中的零件
    if (idx >= 0){
      if (ev.ctrlKey || ev.metaKey) setGhost(idx, !partMeshes[idx].ghost);
      else if (ev.shiftKey) setVisible(idx, false);
      else setLift(idx, !partMeshes[idx].lifted);
      lastTouched = idx;                // 仅供侧栏按钮 fallback，不改变点击目标
      setHover(idx);
    } else {
      lastTouched = -1;                 // 点空白：清理残留目标
      setHover(-1);
    }
  });
  // 隐藏/透明后一键恢复：Alt+双击画布显示全部且不透明
  renderer.domElement.addEventListener('dblclick', ev => {
    if (!ev.altKey) return;
    partMeshes.forEach((p, i) => { setVisible(i, true); setGhost(i, false); });
  });
}

(function loop(){
  requestAnimationFrame(loop);
  if (auto) modelGroup.rotation.y += 0.005;
  controls.update();
  renderer.render(scene, camera);
})();
document.getElementById('load-status').hidden = true;
} catch (error) {
  document.getElementById('load-status').textContent =
    '预览加载失败。请检查 CDN 网络访问与 WebGL，或将模型导入切片软件查看。' + String(error);
}
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model', help='模型文件路径（.stl / .3mf / .obj / .ply 等）')
    ap.add_argument('--out', default=None, help='输出 HTML 路径，默认与 STL 同目录')
    ap.add_argument('--title', default='三维模型预览')
    ap.add_argument('--spec', default=None, help='可选：spec.json，渲染关键尺寸表')
    ap.add_argument('--note', default=None, help='可选：附加纯文本说明，支持换行')
    ap.add_argument('--dims', action='store_true',
                    help='尺寸标注层默认展开（默认关闭，页面内可随时开关）')
    args = ap.parse_args()

    from mesh_io import load_mesh
    from mesh_validation import validate_mesh

    def rebuild_from_parts(colored_parts):
        import numpy as np
        import trimesh
        vertices, faces, offset = [], [], 0
        for part in colored_parts:
            verts = np.asarray(part['verts'], dtype=float).reshape(-1, 3)
            tris = np.asarray(part['idx'], dtype=np.int64).reshape(-1, 3) + offset
            vertices.append(verts)
            faces.append(tris)
            offset += len(verts)
        return trimesh.Trimesh(vertices=np.vstack(vertices), faces=np.vstack(faces), process=True)

    # 多材质着色：3MF 且确有 base materials 即启用（官方 lib3mf 优先，纯 Python 兜底）
    is_3mf = os.path.splitext(args.model)[1].lower() == '.3mf'
    parts = None
    render_mode = 'single_color'
    if is_3mf:
        try:
            from three_mf_color import read_3mf_parts
            parts = read_3mf_parts(args.model)
        except Exception:
            parts = None
        if parts:
            render_mode = 'base_materials'
        else:
            # 无 base materials 时仍按场景节点分件，默认色只用于区分对象，
            # 不得将其描述为真实材料颜色。
            parts = read_scene_parts(args.model)
            if parts:
                render_mode = 'object_palette'
            else:
                print('note: this 3MF has no renderable base materials and fewer than two scene instances; falling back to single-color preview',
                      file=sys.stderr)

    # The viewer builds an indexed BufferGeometry and averages vertex normals
    # across every part source below. Welded hard edges would otherwise bleed
    # into flat panels as diagonal shading stripes. Apply the crease split ONCE
    # here, after all three sources have converged, so colored 3MF (base
    # materials), plain object-palette 3MF and scene-node parts are all fixed.
    # The geometry used for validation is loaded independently from the model
    # file below, so it never sees the duplicated render vertices.
    if parts:
        creased = []
        for part in parts:
            try:
                verts, idx = split_sharp_edges(part['verts'], part['idx'])
                creased.append(dict(part, verts=verts, idx=idx))
            except Exception as exc:
                # Never lose a part over a preview-only shading tweak.
                print(f'note: crease split skipped for {part.get("name", "?")!r}: {exc}',
                      file=sys.stderr)
                creased.append(part)
        parts = creased

    rebuilt = False
    mesh = None
    if parts:
        try:
            mesh = load_mesh(args.model)
        except Exception as exc:
            # trimesh's 3MF loader needs lxml, while colored parts already carry geometry.
            print('note: 3MF loader unavailable (%s); rebuilding geometry from color groups' % exc,
                  file=sys.stderr)
            mesh = rebuild_from_parts(parts)
            rebuilt = True
    if mesh is None:
        mesh = load_mesh(args.model)

    if rebuilt:
        result = {'geometry_status': 'unverified'}
        volume = '未验证'
        validation_text = '彩色分组重建预览；几何门槛以交付校验报告为准'
    else:
        result = validate_mesh(mesh, expected_components=len(mesh.split(only_watertight=False)))
        volume = f'{mesh.volume / 1000:.1f} cm³' if result['geometry_status'] == 'pass' else '未验证'
        validation_text = '几何基础检查通过；工程可打印性待验证' if result['geometry_status'] == 'pass' else '几何检查失败；仅供问题诊断'

    if parts:
        b64 = ''
        parts_json = safe_json_for_html_script(parts)
        color_count = len({str(p.get('color', '')).lower() for p in parts})
        if render_mode == 'base_materials':
            object_count = len({str(p.get('name', '')) for p in parts})
            color_note = (
                f'真实材料颜色（{object_count} 个对象 · '
                f'{len(parts)} 个材质分组 · {color_count} 色）'
            )
        else:
            color_note = (
                f'对象区分色（{len(parts)} 个实例，非真实材料颜色）'
            )
    else:
        b64 = base64.b64encode(mesh.export(file_type='stl')).decode()
        parts_json = '[]'
        color_note = '颜色未渲染（无 base materials）' if is_3mf else '单色预览'

    spec_rows = []
    if args.spec and os.path.exists(args.spec):
        spec = json.load(open(args.spec))
        for k, v in spec.items():
            if isinstance(v, list):
                v = ' × '.join(f'{x:g}' for x in v)
            spec_rows.append((html.escape(str(k)), html.escape(str(v))))

    if spec_rows:
        rows = ''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k, v in spec_rows)
        specblock = f'<h2>规格</h2>\n    <table>{rows}</table>'
    else:
        specblock = ''

    safe_note = html.escape(args.note or '').replace('\n', '<br>')
    noteblock = (f'<h2>说明</h2>\n    <p class="note">{safe_note}</p>'
                 if args.note else '')

    page = render_template(TEMPLATE, {
        '__B64__': b64,
        '__PARTS__': parts_json,
        '__ISPARTS__': 'true' if parts else 'false',
        '__COLORNOTE__': html.escape(color_note),
        '__TITLE__': html.escape(args.title),
        '__SPECBLOCK__': specblock,
        '__NOTEBLOCK__': noteblock,
        '__VALIDATION__': html.escape(validation_text),
        '__VOLUME__': html.escape(volume),
        '__DIMSON__': 'true' if args.dims else 'false',
    })

    out = args.out or os.path.splitext(args.model)[0] + '_preview.html'
    with open(out, 'w', encoding='utf-8') as f:
        f.write(page)
    print('written', out, f'{os.path.getsize(out)/1e6:.2f} MB')


if __name__ == '__main__':
    main()
