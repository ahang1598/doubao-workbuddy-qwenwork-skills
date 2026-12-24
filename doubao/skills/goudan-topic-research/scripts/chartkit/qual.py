# -*- coding: utf-8 -*-
"""定性示意图：时间线、传导链、地理关系图、人物关系图。

时间线与传导链用语义化 HTML（details/button），地理图和关系图用 SVG；
弹窗与展开逻辑统一交给 runtime.js。
"""
import json
import math
import os

from .svg import circle, esc, fmt, legend, line, path, rect, svg, text_width, txt
from .theme import BLUE4, CYAN, DARK, MUTE, NAVY, SLATE, WHITE

BASE = os.path.dirname(os.path.abspath(__file__))
WORLD_TOPO = os.path.join(BASE, "data", "land110m.json")
_world_cache = None


def _json_block(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return ('<script type="application/json" class="ck-data">'
            + raw.replace("</", "<\\/") + "</script>")


def _clip(s, n):
    s = str(s or "")
    return s if len(s) <= n else s[: n - 1] + "…"


def render_timeline(spec):
    items = spec.get("items") or []
    if not items:
        raise ValueError("时间线 items 不能为空")
    open_first = bool(spec.get("open_first", False))
    rows = []
    for i, it in enumerate(items):
        date = _clip(it.get("date", ""), 12)
        title = _clip(it.get("title", ""), 40)
        detail = _clip(it.get("detail", ""), 220)
        opened = " open" if (open_first and i == 0) else ""
        rows.append(
            f'<details class="ck-tl-item"{opened}>'
            f'<summary><span class="ck-tl-dot" aria-hidden="true"></span>'
            f'<span class="ck-tl-date">{esc(date)}</span>'
            f'<span class="ck-tl-title">{esc(title)}</span>'
            f'<span class="ck-tl-ico" aria-hidden="true"></span></summary>'
            f'<div class="ck-tl-detail"><p>{esc(detail)}</p></div></details>')
    html = f'<div class="ck-timeline">{"".join(rows)}</div>'
    table = {"headers": ["时间", "事件", "说明"],
             "rows": [[it.get("date", ""), it.get("title", ""), it.get("detail", "")]
                      for it in items]}
    return {"html": html, "table": table, "class": "ck-timeline-wrap"}


def render_chain(spec):
    """传导链：横向阶段条 + 下方详情面板。

    报告里一条链最多 6 环，横滑卡片既占高度又读不出先后；
    改成“阶段条 + 详情”后，读者一眼看到全链路，点某一环再读解释。
    """
    nodes = spec.get("nodes") or []
    if not nodes:
        raise ValueError("传导链 nodes 不能为空")
    rows = []
    for i, nd in enumerate(nodes):
        title = _clip(nd.get("title", ""), 20)
        detail = _clip(nd.get("detail", ""), 100)
        on = " on" if i == 0 else ""
        rows.append(
            f'<div class="ckflow-step{on}" role="listitem">'
            f'<button type="button" class="ckflow-hd" aria-expanded="{"true" if i == 0 else "false"}" '
            f'data-i="{i}" data-num="{i + 1:02d}" data-title="{esc(title)}" '
            f'data-detail="{esc(detail)}">'
            f'<span class="ckflow-num">{i + 1:02d}</span>'
            f'<span class="ckflow-title">{esc(title)}</span></button></div>')
    first = nodes[0]
    html = (f'<div class="ckflow" role="list">{"".join(rows)}</div>'
            f'<div class="ckflow-panel"><p class="ckflow-panel-h">'
            f'01　{esc(_clip(first.get("title", ""), 20))}</p>'
            f'<p class="ckflow-panel-b">{esc(_clip(first.get("detail", ""), 100))}</p></div>')
    if spec.get("note"):
        html += f'<p class="ck-chain-note">{esc(spec["note"])}</p>'
    table = {"headers": ["环节", "说明"],
             "rows": [[nd.get("title", ""), nd.get("detail", "")] for nd in nodes]}
    return {"html": html, "table": table, "class": "ck-chain-wrap"}


# ------------------------------------------------------------------ 地理图
def _load_world():
    global _world_cache
    if _world_cache is not None:
        return _world_cache
    if not os.path.exists(WORLD_TOPO):
        _world_cache = []
        return _world_cache
    raw = open(WORLD_TOPO, encoding="utf-8").read()
    topo = json.loads(raw[raw.find("{"):])
    tr = topo.get("transform", {"scale": [1, 1], "translate": [0, 0]})
    sx, sy = tr["scale"]
    tx, ty = tr["translate"]
    arcs = []
    for arc in topo["arcs"]:
        pts, x, y = [], 0.0, 0.0
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)
    out = []
    for geom in topo["objects"]["land"]["geometries"]:
        typ = geom.get("type")
        if typ == "Polygon":
            polygons = [geom.get("arcs") or []]
        elif typ == "MultiPolygon":
            polygons = geom.get("arcs") or []
        else:
            continue
        rings = []
        for poly in polygons:
            for ring_arcs in poly:
                ring = []
                for idx in ring_arcs:
                    seg = arcs[idx] if idx >= 0 else list(reversed(arcs[~idx]))
                    if ring and seg:
                        ring.extend(seg[1:])
                    else:
                        ring.extend(seg)
                if len(ring) >= 3:
                    rings.append(ring)
        if rings:
            out.append(("陆地", rings))
    _world_cache = out
    return _world_cache


def _miller(lon, lat):
    lat = max(-58.0, min(84.0, lat))
    y = math.log(math.tan(math.pi / 4 + 0.4 * math.radians(lat))) / 0.4
    return lon, y


def render_geomap(spec):
    points = spec.get("points") or []
    if not points:
        raise ValueError("地理图 points 不能为空")
    width, height = 880, 486
    left, right, top, bottom = 20, 20, 26, 20
    pw, ph = width - left - right, height - top - bottom
    # 经纬度范围：经度 -180..180，纬度 -58..84（Miller 投影后）
    ymin = _miller(0, -58)[1]
    ymax = _miller(0, 84)[1]
    x = lambda lon: left + (lon + 180) / 360 * pw
    y = lambda lat: top + (ymax - _miller(0, lat)[1]) / (ymax - ymin) * ph
    out = []
    # 经纬网
    for lon in range(-120, 181, 60):
        out.append(line(x(lon), top, x(lon), top + ph, "#EDF1F4", 0.6, "3 4"))
    for lat in range(-30, 81, 30):
        out.append(line(left, y(lat), left + pw, y(lat), "#EDF1F4", 0.6, "3 4"))
    # 陆地
    world = _load_world()
    if not world:
        out.append(txt(width / 2, height / 2, "缺少世界地图底图", size=12, fill=SLATE))
    for name, rings in world:
        ds = []
        for ring in rings:
            pts = []
            prev = None
            for lon, lat in ring:
                px, py = x(lon), y(lat)
                if prev is not None and abs(px - prev[0]) > pw * 0.5:
                    # 跨 180 度经线，断开
                    if len(pts) >= 3:
                        ds.append("M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts) + " Z")
                    pts = []
                pts.append((px, py))
                prev = (px, py)
            if len(pts) >= 3:
                ds.append("M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts) + " Z")
        if ds:
            out.append(path(" ".join(ds), fill="#F4F7FA", stroke="#DCE3EA", sw=0.55,
                            extra=' fill-rule="evenodd"'))
    # 航线
    by_name = {p.get("name"): p for p in points}
    for route in spec.get("routes") or []:
        a, b = by_name.get(route.get("from")), by_name.get(route.get("to"))
        if not a or not b:
            continue
        x1, y1 = x(float(a.get("lon", 0))), y(float(a.get("lat", 0)))
        x2, y2 = x(float(b.get("lon", 0))), y(float(b.get("lat", 0)))
        cx, cy = (x1 + x2) / 2, min(y1, y2) - 34
        out.append(path(f"M{x1:.1f},{y1:.1f} Q{cx:.1f},{cy:.1f} {x2:.1f},{y2:.1f}",
                        stroke=CYAN, sw=1.4, dash="5 4"))
    # 点位
    coords = [(x(float(p.get("lon", 0))), y(float(p.get("lat", 0)))) for p in points]
    for i, p in enumerate(points):
        px, py = coords[i]
        important = bool(p.get("important"))
        r = 5.2 if important else 3.8
        out.append(circle(px, py, r + 3, "rgba(0,169,244,.18)"))
        out.append(circle(px, py, r, NAVY if important else BLUE4, WHITE, 1.4,
                          extra=f' class="ck-geo" data-i="{i}" tabindex="0" role="img" '
                                f'aria-label="{esc(p.get("name",""))}"'))
    # 重要点位标签：四向 × 四档距离逐个打分，取遮挡最少的位置，再用引线接回。
    placed = []
    dots = [(coords[i][0], coords[i][1], 6.4 if points[i].get("important") else 5.0)
            for i in range(len(points))]
    for i, p in enumerate(points):
        if not p.get("important"):
            continue
        px, py = coords[i]
        name = str(p.get("name", ""))
        w = text_width(name, 10.8) + 6
        h = 14
        cands = []
        for gap in (10, 22, 36, 52):
            cands += [(px + gap, py - 8, "start"), (px - gap - w, py - 8, "end"),
                      (px - w / 2, py - gap - 14, "middle"),
                      (px - w / 2, py + gap, "middle")]
        best, best_score = None, 1e9
        for bx, by, anc in cands:
            if bx < 4 or by < 22 or bx + w > width - 4 or by + h > height - 26:
                continue
            box = (bx, by, bx + w, by + h)
            score = 0.0
            for cxx, cyy, rr in dots:
                nx = max(box[0], min(cxx, box[2]))
                ny = max(box[1], min(cyy, box[3]))
                if (nx - cxx) ** 2 + (ny - cyy) ** 2 < (rr + 3) ** 2:
                    score += 2
            for pb in placed:
                if not (box[2] < pb[0] - 2 or pb[2] < box[0] - 2 or
                        box[3] < pb[1] - 2 or pb[3] < box[1] - 2):
                    score += 5
            if score < best_score:
                best_score = score
                best = (bx, by, anc)
                if score <= 0:
                    break
        if best is None:
            bx = min(max(4, px + 9), width - w - 4)
            by = max(22, min(height - 26 - h, py - 8))
            best = (bx, by, "start")
        bx, by, anc = best
        placed.append((bx, by, bx + w, by + h))
        nx = max(bx, min(px, bx + w))
        ny = max(by, min(py, by + h))
        out.append(line(px, py, nx, ny, MUTE, 0.7))
        tx = bx + (1 if anc == "start" else (w - 1 if anc == "end" else w / 2))
        out.append(txt(tx, by + 10.5, name, size=10.8, fill=DARK, anchor=anc, weight="600",
                       extra=' stroke="#FFFFFF" stroke-width="2.6" '
                             'stroke-linejoin="round" paint-order="stroke"'))
    out.append(txt(left, 16, "世界地图（Miller 投影，示意）", size=9.5, fill=SLATE,
                   anchor="start"))
    data = {"points": points}
    html = (f'<div class="ck-figwrap ck-geomap"><div class="ck-canvas">'
            f'{svg(width, height, "".join(out), "地理关系示意图")}</div>'
            f'<div class="ck-pop" hidden><button type="button" class="ck-pop-x" '
            f'aria-label="关闭">×</button><div class="ck-pop-body"></div></div>'
            + _json_block(data) + "</div>")
    table = {"headers": ["地点", "经度", "纬度", "说明"],
             "rows": [[p.get("name", ""), fmt(p.get("lon", "")), fmt(p.get("lat", "")),
                       p.get("detail", "")] for p in points]}
    return {"html": html, "table": table, "class": "ck-geomap-wrap"}


# ------------------------------------------------------------------ 关系图
def _relation_layers(nodes, edges):
    """按有向边做最长路径分层：左上游、右下游，读起来像产业链而不是蜘蛛网。"""
    ids = [str(nd["id"]) for nd in nodes]
    out_adj = {i: [] for i in ids}
    in_adj = {i: [] for i in ids}
    indeg = {i: 0 for i in ids}
    for e in edges:
        s, t = str(e["source"]), str(e["target"])
        if s == t:
            continue
        out_adj[s].append(t)
        in_adj[t].append(s)
        indeg[t] += 1
    layer = {i: 0 for i in ids}
    deg = dict(indeg)
    queue = [i for i in ids if deg[i] == 0]
    seen = set()
    while queue:
        n = queue.pop(0)
        seen.add(n)
        for t in out_adj[n]:
            if layer[t] < layer[n] + 1:
                layer[t] = layer[n] + 1
            deg[t] -= 1
            if deg[t] == 0:
                queue.append(t)
    # 环上的节点拿不到拓扑序，按已知前驱顺延一层，避免全堆在左端。
    for i in ids:
        if i in seen:
            continue
        preds = [p for p in in_adj[i] if p in seen]
        layer[i] = max([layer[p] + 1 for p in preds] or [0])
    return layer, in_adj, out_adj


def _relation_layout(nodes, edges, width):
    layer, in_adj, out_adj = _relation_layers(nodes, edges)
    by_id = {str(nd["id"]): nd for nd in nodes}
    ncol = max(layer.values()) + 1 if layer else 1
    cols = [[] for _ in range(ncol)]
    for i, li in layer.items():
        cols[li].append(i)
    # 同一列内按“上游邻居的平均位置”排序，减少连线交叉。
    order = {}
    for li in range(ncol):
        def key(i):
            ups = [order[p] for p in in_adj[i] if p in order]
            return (sum(ups) / len(ups)) if ups else 0.5
        cols[li].sort(key=key)
        for k, i in enumerate(cols[li]):
            order[i] = (k + 0.5) / max(1, len(cols[li]))
    rows = max((len(c) for c in cols), default=1)
    height = int(max(400, 78 + 76 * rows))
    top, bottom = 60, 30
    margin = 16
    col_w = (width - margin * 2) / ncol
    pos, size = {}, {}
    for li, col in enumerate(cols):
        cx = margin + col_w * (li + 0.5)
        avail = height - top - bottom
        for k, i in enumerate(col):
            nd = by_id[i]
            name, role = str(nd.get("name", "")), str(nd.get("role", ""))
            w = max(text_width(name, 11.5), text_width(role, 9.5)) + 34
            w = max(108, min(min(186, col_w - 14), w))
            h = 46 if role else 36
            cy = top + avail * (k + 0.5) / len(col)
            pos[i] = (cx, cy)
            size[i] = (w, h)
    return pos, size, layer, height


TYPE_STYLE = {
    "person": ("#002960", "#FFFFFF", "人物"),
    "org": ("#00478E", "#FFFFFF", "机构"),
    "capital": ("#00A9F4", "#062435", "资本"),
    "concept": ("#E6EFF8", "#15324F", "概念"),
    "risk": ("#B3272D", "#FFFFFF", "风险"),
}


def render_relation(spec):
    nodes = spec.get("nodes") or []
    edges = spec.get("edges") or []
    if len(nodes) < 2:
        raise ValueError("关系图至少需要 2 个节点")
    ids = {str(nd["id"]) for nd in nodes}
    edges = [e for e in edges
             if str(e.get("source")) in ids and str(e.get("target")) in ids]
    width = 880
    pos, size, layer, height = _relation_layout(nodes, edges, width)

    deg = {}
    for nd in nodes:
        i = str(nd["id"])
        deg[i] = sum(1 for e in edges if i in (str(e["source"]), str(e["target"])))
    hub_id = next((str(nd["id"]) for nd in nodes if nd.get("center")),
                  max(deg, key=lambda k: deg.get(k, 0)) if deg else None)

    rects = {}
    for nd in nodes:
        i = str(nd["id"])
        cx, cy = pos[i]
        w, h = size[i]
        rects[i] = (cx - w / 2, cy - h / 2, w, h)

    def overlap(a, b, pad=0):
        return (a[0] < b[0] + b[2] + pad and b[0] < a[0] + a[2] + pad and
                a[1] < b[1] + b[3] + pad and b[1] < a[1] + a[3] + pad)

    aid = "ck-rel-" + str(spec.get("id", "r")).replace("-", "")
    out = [f'<defs><marker id="{aid}" markerWidth="7" markerHeight="7" refX="6" refY="3.5" '
           f'orient="auto"><path d="M0,0 L7,3.5 L0,7 Z" fill="#8EA3B7"/></marker></defs>']

    def path_of(si, ti):
        x1, y1 = pos[si]
        x2, y2 = pos[ti]
        w1, h1 = size[si]
        w2, h2 = size[ti]
        back = layer[ti] <= layer[si]
        if back:
            # 回流/同列：从卡片下沿出，绕到目标下沿，避免穿过中间节点。
            ax, ay = x1, y1 + h1 / 2
            bx, by = x2, y2 + h2 / 2
            dy = 26 + 12 * (1 + abs(x2 - x1) / 220)
            c1, c2 = (ax, ay + dy), (bx, by + dy)
            back = True
        else:
            ax, ay = x1 + w1 / 2, y1
            bx, by = x2 - w2 / 2, y2
            dx = max(24, (bx - ax) * 0.45)
            c1, c2 = (ax + dx, ay), (bx - dx, by)
            back = False
        d = (f'M{ax:.1f},{ay:.1f} C{c1[0]:.1f},{c1[1]:.1f} '
             f'{c2[0]:.1f},{c2[1]:.1f} {bx:.1f},{by:.1f}')
        # 关系词要落在曲线上，而不是两端点的连线上。
        mx = (ax + 3 * c1[0] + 3 * c2[0] + bx) / 8
        my = (ay + 3 * c1[1] + 3 * c2[1] + by) / 8
        return d, back, (mx, my)

    for k, e in enumerate(edges):
        si, ti = str(e["source"]), str(e["target"])
        d, back, _ = path_of(si, ti)
        col = "#C3CED9" if back else "#9DB2C6"
        dash = ' stroke-dasharray="4 4"' if back else ''
        out.append(f'<path class="ck-edge" d="{d}" fill="none" stroke="{col}" '
                   f'stroke-width="1.3"{dash} marker-end="url(#{aid})" data-edge="{k}"/>')
        out.append(f'<path class="ck-edge-hit" d="{d}" fill="none" stroke="transparent" '
                   f'stroke-width="12" data-edge="{k}" style="cursor:pointer"/>')

    # 关系词：贴着连线中段写，遇到节点或已有标签就让位。
    elabels = []
    for e in edges:
        lab = e.get("label")
        if not lab:
            continue
        si, ti = str(e["source"]), str(e["target"])
        _, _, (lx, my) = path_of(si, ti)
        ly = my - 7
        tw = text_width(str(lab), 9.5)
        box = (lx - tw / 2 - 3, ly - 8, tw + 6, 14)
        if any(overlap(box, r, 4) for r in rects.values()):
            continue
        if any(overlap(box, r, 3) for r in elabels):
            continue
        elabels.append(box)
        out.append(f'<text x="{lx:.1f}" y="{ly + 3:.1f}" font-size="9.5" fill="#7C8B9A" '
                   f'text-anchor="middle" stroke="#FFFFFF" stroke-width="3" '
                   f'stroke-linejoin="round" paint-order="stroke">{esc(str(lab))}</text>')

    for nd in nodes:
        i = str(nd["id"])
        cx, cy = pos[i]
        w, h = size[i]
        fill, fg, _ = TYPE_STYLE.get(nd.get("type", "org"), TYPE_STYLE["org"])
        is_hub = i == hub_id
        name = str(nd.get("name", ""))
        role = str(nd.get("role", ""))
        out.append(f'<g class="ck-node" data-node="{esc(i)}" tabindex="0" role="button" '
                   f'aria-label="{esc(name)}">')
        if is_hub:
            out.append(rect(cx - w / 2, cy - h / 2, w, h, "#002960", 2, "#002960", 0,
                            extra=' class="ck-node-box"'))
            out.append(txt(cx - w / 2 + 13, cy - (3 if role else -4), name, size=12,
                           fill="#FFFFFF", weight="600", anchor="start"))
            if role:
                out.append(txt(cx - w / 2 + 13, cy + 13, role, size=9, fill="#BFD3E6",
                               anchor="start"))
        else:
            out.append(rect(cx - w / 2, cy - h / 2, w, h, "#FFFFFF", 2, "#DCE2E8", 1,
                            extra=' class="ck-node-box"'))
            out.append(rect(cx - w / 2, cy - h / 2 + 1, 2.5, h - 2, fill, 0, "none", 0))
            out.append(txt(cx - w / 2 + 12, cy - (3 if role else -4), name, size=11.5,
                           fill=DARK, weight="600", anchor="start"))
            if role:
                out.append(txt(cx - w / 2 + 12, cy + 13, role, size=9, fill=SLATE,
                               anchor="start"))
        out.append("</g>")

    present = []
    for nd in nodes:
        t = nd.get("type", "org")
        if t not in [p[0] for p in present]:
            present.append((t, TYPE_STYLE.get(t, TYPE_STYLE["org"])[0]))
    out.append(legend([(TYPE_STYLE.get(t, TYPE_STYLE["org"])[2], c) for t, c in present],
                      22, 24))
    out.append(txt(width - 22, 24, "按箭头方向自左向右排列｜悬停看关联，点击读角色", size=9.5,
                   fill=SLATE, anchor="end"))
    data = {"nodes": nodes, "edges": edges}
    html = (f'<div class="ck-figwrap ck-relation"><div class="ck-canvas">'
            f'{svg(width, height, "".join(out), "关系示意图")}</div>'
            f'<div class="ck-pop" hidden><button type="button" class="ck-pop-x" '
            f'aria-label="关闭">×</button><div class="ck-pop-body"></div></div>'
            + _json_block(data) + "</div>")
    table = {"headers": ["主体", "关系", "客体", "说明"],
             "rows": [[e.get("source", ""), e.get("label", ""), e.get("target", ""),
                       e.get("detail", "")] for e in edges]}
    return {"html": html, "table": table, "class": "ck-relation-wrap"}
