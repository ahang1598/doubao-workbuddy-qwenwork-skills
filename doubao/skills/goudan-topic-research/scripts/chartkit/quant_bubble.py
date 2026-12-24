# -*- coding: utf-8 -*-
"""气泡分布图：一维标尺、二维散点、三维可旋转。

二维及以下在 Python 里排好版；三维把数据交给 runtime.js，用等距投影绘制，
拖动旋转，避免引入任何 3D 库。
"""
import json
import math

from .svg import circle, fmt, legend, line, nice_ticks, svg, text_width, txt
from .theme import (BLUE4, CATEGORICAL, CYAN, DARK, GRID, MUTE, NAVY, SLATE, WHITE)


def _json_block(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return ('<script type="application/json" class="ck-data">'
            + raw.replace("</", "<\\/") + "</script>")


def _radius(item, max_size, lo=5.5, hi=18):
    raw = item.get("size")
    if raw is None:
        return (lo + hi) / 2
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return (lo + hi) / 2
    if max_size <= 0:
        return (lo + hi) / 2
    return lo + (hi - lo) * math.sqrt(max(0.0, min(1.0, v / max_size)))


def _pack_rows(items, radii, x_positions, rows, min_gap=8):
    """一维气泡避让：按 x 排序，轮流从不同行起放，既避免重叠又铺满画布高度。"""
    order = sorted(range(len(items)), key=lambda i: x_positions[i])
    row_end = [None] * rows
    out = [0] * len(items)
    for n, idx in enumerate(order):
        r = radii[idx]
        best, best_gap = (n % rows), -1e9
        for k in range(rows):
            row = (n + k) % rows
            if row_end[row] is None:
                best = row
                break
            gap = x_positions[idx] - r - row_end[row]
            if gap >= 0:
                best, best_gap = row, gap
                break
            if gap > best_gap:
                best, best_gap = row, gap
        out[idx] = best
        row_end[best] = x_positions[idx] + r + min_gap
    return out


def _hits(box, circles, rects):
    x, y, w, h = box
    for cx, cy, r in circles:
        if x < cx + r and cx - r < x + w and y < cy + r and cy - r < y + h:
            return True
    for rx, ry, rw, rh in rects:
        if x < rx + rw and rx < x + w and y < ry + rh and ry < y + h:
            return True
    return False


def _place_label(cx, cy, r, w, h, circles, rects, bounds):
    """标签优先放气泡上方，不行依次放右下、左上，保证不出画布、不压其他气泡。"""
    x0, y0, x1, y1 = bounds
    cands = [
        (cx - w / 2, cy - r - h - 4),
        (cx - w / 2, cy + r + 4),
        (cx + r + 5, cy - h / 2),
        (cx - r - w - 5, cy - h / 2),
        (cx - w / 2, cy - r - h - 20),
        (cx - w / 2, cy + r + 20),
    ]
    for bx, by in cands:
        if bx < x0 or by < y0 or bx + w > x1 or by + h > y1:
            continue
        if not _hits((bx, by, w, h), circles, rects):
            return bx, by
    return cx - w / 2, cy - r - h - 4


def render_bubble(spec):
    items = spec.get("items") or []
    if not items:
        raise ValueError("气泡图 items 不能为空")
    dims = int(spec.get("dims", 2))
    xmeta = spec.get("x") or {"label": "指标X", "unit": ""}
    ymeta = spec.get("y") or {"label": "指标Y", "unit": ""}
    zmeta = spec.get("z") or {"label": "指标Z", "unit": ""}
    smeta = spec.get("size") or {"label": "规模", "unit": ""}
    max_size = max((float(it.get("size", 0) or 0) for it in items), default=1)
    width = 880

    if dims == 1:
        height = 392
        left, right, top, bottom = 70, 36, 62, 56
        pw, ph = width - left - right, height - top - bottom
        xs = [float(it.get("x", 0)) for it in items]
        lo, hi = min(xs), max(xs)
        if hi == lo:
            hi = lo + 1
        pad = (hi - lo) * 0.10
        lo, hi = lo - pad, hi + pad
        x = lambda v: left + pw * (v - lo) / (hi - lo)
        radii = [_radius(it, max_size) for it in items]
        rows = 3 if len(items) <= 14 else 4
        xpos = [x(v) for v in xs]
        rowidx = _pack_rows(items, radii, xpos, rows)
        # 三行均匀铺在绘图区内，最后一行与基线留出气泡半径的空间。
        baseline = top + ph - 6
        row_top = top + 34
        row_bottom = baseline - 26
        row_y = [row_top + (row_bottom - row_top) * r / max(1, rows - 1)
                 for r in range(rows)]
        out = []
        for t in nice_ticks(lo, hi, 5)[0]:
            out.append(line(x(t), top + 14, x(t), baseline - 8, GRID))
            out.append(txt(x(t), top + ph + 8, fmt(t), size=10.5, fill=SLATE))
        out.append(line(left, baseline, left + pw, baseline, DARK, 1.1))
        out.append(txt(left, 26, f"{xmeta.get('label','')}{('（' + xmeta.get('unit','') + '）') if xmeta.get('unit') else ''}",
                       size=10, fill=SLATE, anchor="start"))
        circles = [(xpos[i], row_y[rowidx[i]], radii[i]) for i in range(len(items))]
        label_rects = []
        for i, it in enumerate(items):
            cx, cy, r = circles[i]
            col = NAVY if it.get("important") else (BLUE4 if i % 2 else CYAN)
            out.append(circle(cx, cy, r, col, WHITE, 1.4,
                              extra=f' class="ck-bub" data-i="{i}" tabindex="0" role="img" '
                                    f'aria-label="{it.get("name","")}"'))
            if it.get("important"):
                w = text_width(it.get("name", ""), 10.5) + 4
                bx, by = _place_label(cx, cy, r, w, 15, circles, label_rects,
                                      (left, 30, left + pw, top + ph - 6))
                label_rects.append((bx, by, w, 15))
                out.append(txt(bx + w / 2, by + 12, it.get("name", ""), size=10.5,
                               fill=DARK, weight="600"))
        out.append(txt(left, height - 8,
                       f"气泡大小：{smeta.get('label','规模')}", size=9.5, fill=SLATE,
                       anchor="start"))
        data = {"dims": 1, "items": items, "x": xmeta, "size": smeta, "unit": xmeta.get("unit", "")}
        html = (f'<div class="ck-canvas">{svg(width, height, "".join(out), "一维气泡分布")}</div>'
                + _json_block(data))
        table = {"headers": ["对象", xmeta.get("label", "指标X"), smeta.get("label", "规模")],
                 "rows": [[it.get("name", ""), fmt(it.get("x", "")), fmt(it.get("size", ""))]
                          for it in items]}
        return {"html": html, "table": table, "class": "ck-bubble ck-bubble1"}

    if dims == 2:
        height = 474
        left, right, top, bottom = 72, 34, 58, 60
        pw, ph = width - left - right, height - top - bottom
        xs = [float(it.get("x", 0)) for it in items]
        ys = [float(it.get("y", 0)) for it in items]
        xlo, xhi = min(xs), max(xs)
        ylo, yhi = min(ys), max(ys)
        if xhi == xlo:
            xhi = xlo + 1
        if yhi == ylo:
            yhi = ylo + 1
        xpad, ypad = (xhi - xlo) * 0.10, (yhi - ylo) * 0.12
        xlo, xhi = xlo - xpad, xhi + xpad
        ylo, yhi = ylo - ypad, yhi + ypad
        x = lambda v: left + pw * (v - xlo) / (xhi - xlo)
        y = lambda v: top + ph * (yhi - v) / (yhi - ylo)
        out = []
        for t in nice_ticks(xlo, xhi, 5)[0]:
            out.append(line(x(t), top, x(t), top + ph, GRID))
            out.append(txt(x(t), top + ph + 20, fmt(t), size=10.5, fill=SLATE))
        for t in nice_ticks(ylo, yhi, 5)[0]:
            out.append(line(left, y(t), left + pw, y(t), GRID))
            out.append(txt(left - 9, y(t) + 4, fmt(t), size=10.5, fill=SLATE, anchor="end"))
        # 中位数参考线
        xm, ym = sorted(xs)[len(xs) // 2], sorted(ys)[len(ys) // 2]
        out.append(line(x(xm), top, x(xm), top + ph, MUTE, 0.9, "4 4"))
        out.append(line(left, y(ym), left + pw, y(ym), MUTE, 0.9, "4 4"))
        out.append(txt(left + pw - 2, top + 12, "右上：双高", size=9, fill=SLATE, anchor="end"))
        out.append(txt(left + 2, top + ph - 6, "左下：双低", size=9, fill=SLATE, anchor="start"))
        out.append(txt(left + pw / 2, height - 14,
                       f"{xmeta.get('label','')}{('（' + xmeta.get('unit','') + '）') if xmeta.get('unit') else ''}",
                       size=10.5, fill=SLATE))
        out.append(txt(18, top + ph / 2, ymeta.get("label", ""), size=10.5, fill=SLATE,
                       anchor="middle", extra=f' transform="rotate(-90 18 {top + ph / 2:.1f})"'))
        groups = []
        for it in items:
            g = it.get("group")
            if g and g not in groups:
                groups.append(g)
        gcol = {g: CATEGORICAL[k % len(CATEGORICAL)] for k, g in enumerate(groups)}
        circles = []
        for i, it in enumerate(items):
            cx, cy = x(float(it.get("x", 0))), y(float(it.get("y", 0)))
            circles.append((cx, cy, _radius(it, max_size)))
        label_rects = []
        for i, it in enumerate(items):
            cx, cy, r = circles[i]
            if groups:
                col = gcol.get(it.get("group"), NAVY)
            else:
                col = NAVY if it.get("important") else (BLUE4 if i % 2 else CYAN)
            out.append(circle(cx, cy, r, col, WHITE, 2.2 if it.get("important") else 1.4,
                              extra=f' class="ck-bub" data-i="{i}" tabindex="0" role="img" '
                                    f'aria-label="{it.get("name","")}"'))
            if it.get("important"):
                w = text_width(it.get("name", ""), 10.5) + 4
                bx, by = _place_label(cx, cy, r, w, 15, circles, label_rects,
                                      (left, top + 4, left + pw, top + ph - 4))
                label_rects.append((bx, by, w, 15))
                out.append(txt(bx + w / 2, by + 12, it.get("name", ""), size=10.5,
                               fill=DARK, weight="600"))
        if groups:
            out.append(legend([(g, gcol[g]) for g in groups], left, 24))
        out.append(txt(left + pw, 24, f"气泡大小：{smeta.get('label','规模')}", size=9.5,
                       fill=SLATE, anchor="end"))
        data = {"dims": 2, "items": items, "x": xmeta, "y": ymeta, "size": smeta}
        html = (f'<div class="ck-canvas">{svg(width, height, "".join(out), "二维气泡分布")}</div>'
                + _json_block(data))
        table = {"headers": ["对象", xmeta.get("label", "X"), ymeta.get("label", "Y"),
                             smeta.get("label", "规模")],
                 "rows": [[it.get("name", ""), fmt(it.get("x", "")), fmt(it.get("y", "")),
                           fmt(it.get("size", ""))] for it in items]}
        return {"html": html, "table": table, "class": "ck-bubble ck-bubble2"}

    # 三维：容器 + 数据，由 runtime.js 绘制
    height = 500
    data = {"dims": 3, "items": items, "x": xmeta, "y": ymeta, "z": zmeta, "size": smeta}
    html = (f'<div class="ck-canvas ck-3dwrap">'
            f'<div class="ck-3d" data-height="{height}"></div>'
            f'<div class="ck-3dhint">拖动旋转 · 悬停读数</div></div>' + _json_block(data))
    table = {"headers": ["对象", xmeta.get("label", "X"), ymeta.get("label", "Y"),
                         zmeta.get("label", "Z"), smeta.get("label", "规模")],
             "rows": [[it.get("name", ""), fmt(it.get("x", "")), fmt(it.get("y", "")),
                       fmt(it.get("z", "")), fmt(it.get("size", ""))] for it in items]}
    return {"html": html, "table": table, "class": "ck-bubble ck-bubble3"}
