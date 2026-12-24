# -*- coding: utf-8 -*-
"""基础定量图：柱状图、饼图、瀑布图。

这三类图不依赖时间轴，布局在 Python 里一次算完。图内不写字：数值全部放进
悬停小窗，鼠标移上去高亮对应图形再读，图面保持干净。
"""
import json
import math

from .svg import esc, fmt, legend, line, nice_ticks, path, rect, svg, text_width, txt
from .theme import (BLUE3, CATEGORICAL, DARK, DOWN, GRID, MUTE, NAVY, RAMP, SLATE, UP,
                    WHITE)


def _wrap_svg(inner, width, height, label):
    return svg(width, height, inner, label)


def _data_block(payload):
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return ('<script type="application/json" class="ck-data">'
            + raw.replace("</", "<\\/") + "</script>")


def _el(i, tip, rows):
    return f' class="ck-el" data-el="{i}" tabindex="0" role="img" aria-label="{esc(tip)}"'


def render_bar(spec):
    items = spec.get("items") or []
    if not items:
        raise ValueError("柱状图 items 不能为空")
    names = [str(it["name"]) for it in items]
    vals = [float(it["value"]) for it in items]
    unit = str(spec.get("unit", ""))
    horizontal = spec.get("orientation") == "h" or len(items) > 8 or max(
        (text_width(n, 11.5) for n in names), default=0) > 92
    highlight = set(spec.get("highlight") or [])
    pnl = spec.get("color_mode") == "pnl"
    width, height = 880, 430 if not horizontal else max(300, 64 + 42 * len(items))
    label = f"{spec.get('title', '')}，柱状图"
    total = sum(abs(v) for v in vals) or 1
    els = [{"t": n, "rows": [["数值", f"{fmt(v)}{unit}"],
                             ["占比", f"{abs(v) / total * 100:.1f}%"]]}
           for n, v in zip(names, vals)]

    if horizontal:
        left = min(210, max(96, max(text_width(n, 12) for n in names) + 24))
        # 图内不再写数值，但必须留一条横轴刻度，否则读者没有尺度可依。
        right, top, bottom = 26, 34, 42
        pw, ph = width - left - right, height - top - bottom
        lo, hi = min(vals + [0]), max(vals + [0])
        if hi == lo:
            hi = lo + 1
        zero = left if lo >= 0 else left + pw * (abs(lo) / (abs(lo) + abs(hi)))
        scale = pw / (abs(lo) + abs(hi) or 1)
        out = []
        for t in nice_ticks(lo, hi, 5)[0]:
            gx = zero + t * scale
            if gx < left - 1 or gx > left + pw + 1:
                continue
            out.append(line(gx, top - 6, gx, top + ph, GRID))
            out.append(txt(gx, top + ph + 21, fmt(t), size=10.5, fill=SLATE))
        rowh = ph / len(items)
        bh = min(24, rowh * 0.56)
        for i, (n, v) in enumerate(zip(names, vals)):
            y = top + rowh * i + (rowh - bh) / 2
            col = (UP if v >= 0 else DOWN) if pnl else (
                (NAVY if i in highlight else MUTE) if highlight else NAVY)
            x = zero if v >= 0 else zero + v * scale
            out.append(rect(x, y, abs(v) * scale, bh, col, 2, extra=_el(i, n, els[i]["rows"])))
            out.append(txt(left - 10, y + bh * 0.72, n,
                           size=11.5, fill=DARK, anchor="end"))
        out.append(line(zero, top - 4, zero, top + ph + 4, DARK, 1.1))
        # 基线比最后一条柱低 5px，避免柱底和轴线粘在一起。
        out.append(line(left, top + ph + 5, left + pw, top + ph + 5, DARK, 1.1))
        out.append(txt(left, 18, unit, size=10, fill=SLATE, anchor="start"))
        return {"html": _wrap_svg("".join(out), width, height, label) + _data_block({"els": els}),
                "table": {"headers": ["项目", unit or "数值"],
                          "rows": [[n, fmt(v)] for n, v in zip(names, vals)]},
                "class": "ck-bar"}

    left, right, top, bottom = 60, 26, 48, 58
    pw, ph = width - left - right, height - top - bottom
    lo, hi = min(vals + [0]), max(vals + [0])
    if hi == lo:
        hi = lo + 1
    ticks, step = nice_ticks(lo, hi, 5)
    # 上下各留一格余量，柱顶不至于顶到画布外。
    while ticks and ticks[-1] < hi - 1e-9:
        ticks.append(round(ticks[-1] + step, 10))
    while ticks and ticks[0] > lo + 1e-9:
        ticks.insert(0, round(ticks[0] - step, 10))
    if ticks:
        lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    span = hi - lo or 1
    y = lambda v: top + ph * (hi - v) / span
    out = []
    for t in ticks:
        out.append(line(left, y(t), left + pw, y(t), GRID))
        out.append(txt(left - 9, y(t) + 4, fmt(t), size=10.5, fill=SLATE, anchor="end"))
    out.append(txt(left, 24, unit, size=10, fill=SLATE, anchor="start"))
    gw = pw / len(items)
    bw = min(54, gw * 0.58)
    for i, (n, v) in enumerate(zip(names, vals)):
        cx = left + gw * (i + 0.5)
        col = (UP if v >= 0 else DOWN) if pnl else (
            (NAVY if i in highlight else MUTE) if highlight else NAVY)
        out.append(rect(cx - bw / 2, y(0), bw, y(v) - y(0), col, 2,
                        extra=_el(i, n, els[i]["rows"])))
        # 名称过长时折两行
        lines = [n] if text_width(n, 11) <= gw * 0.9 else [
            n[:max(1, len(n) // 2)], n[max(1, len(n) // 2):]]
        for k, ln in enumerate(lines):
            out.append(txt(cx, top + ph + 20 + k * 14, ln, size=11, fill=SLATE))
    out.append(line(left, y(0), left + pw, y(0), DARK, 1.1))
    return {"html": _wrap_svg("".join(out), width, height, label) + _data_block({"els": els}),
            "table": {"headers": ["项目", unit or "数值"],
                      "rows": [[n, fmt(v)] for n, v in zip(names, vals)]},
            "class": "ck-bar"}


def _ring_sector(cx, cy, r0, r1, a0, a1):
    """环形扇区：外弧 + 内弧回程。只画扇形再盖白圆会在小扇区上露出缺口。"""
    large = 1 if (a1 - a0) > math.pi else 0
    ox0, oy0 = cx + r1 * math.sin(a0), cy - r1 * math.cos(a0)
    ox1, oy1 = cx + r1 * math.sin(a1), cy - r1 * math.cos(a1)
    ix1, iy1 = cx + r0 * math.sin(a1), cy - r0 * math.cos(a1)
    ix0, iy0 = cx + r0 * math.sin(a0), cy - r0 * math.cos(a0)
    return (f"M{ox0:.1f},{oy0:.1f} A{r1:.1f},{r1:.1f} 0 {large} 1 {ox1:.1f},{oy1:.1f} "
            f"L{ix1:.1f},{iy1:.1f} A{r0:.1f},{r0:.1f} 0 {large} 0 {ix0:.1f},{iy0:.1f} Z")


def render_pie(spec):
    parts = [(str(p["name"]), max(0.0, float(p["value"]))) for p in (spec.get("parts") or [])]
    if not parts:
        raise ValueError("饼图 parts 不能为空")
    total = sum(v for _, v in parts) or 1
    # 小于 3% 的项并入"其他"，避免标签打架；超过 6 段时把最小的并进去。
    small = [(n, v) for n, v in parts if v / total < 0.03 and n != "其他"]
    if len(small) >= 2:
        merged = sum(v for _, v in small)
        parts = [(n, v) for n, v in parts if n not in {s[0] for s in small}]
        parts.append(("其他", merged))
    if len(parts) > 6:
        kept = sorted(parts, key=lambda t: -t[1])[:5]
        kept_names = {n for n, _ in kept}
        rest = sum(v for n, v in parts if n not in kept_names)
        parts = [(n, v) for n, v in parts if n in kept_names]
        if rest > 0:
            parts.append(("其他", rest))
    height = max(380, 120 + 27 * len(parts) + 40)
    cx, cy, r, inner = 292, 186, 126, 74
    unit = str(spec.get("unit", "") or "").strip()
    out = []
    # 单位已经写进图注，图内不再单独放一个悬空的单位符号。
    ang = 0.0
    for i, (name, v) in enumerate(parts):
        a0, a1 = ang, ang + 2 * math.pi * v / total
        ang = a1
        col = RAMP[i % len(RAMP)]
        if a1 - a0 >= 2 * math.pi - 1e-6:
            # 单段 100%：两个半环拼成整圈，避免起止点重合画不出来。
            out.append(path(_ring_sector(cx, cy, inner, r, 0, math.pi), fill=col,
                            extra=_el(i, name, [])))
            out.append(path(_ring_sector(cx, cy, inner, r, math.pi, 2 * math.pi), fill=col,
                            extra=_el(i, name, [])))
        else:
            out.append(path(_ring_sector(cx, cy, inner, r, a0, a1), fill=col,
                            stroke=WHITE, sw=1.2, extra=_el(i, name, [])))
    # 扇区上不再写数值：名称在右侧图例里，数值与占比走悬停小窗。
    center = spec.get("center")
    if center:
        out.append(txt(cx, cy - 2, center, size=12, fill=SLATE))
        if spec.get("center_value"):
            out.append(txt(cx, cy + 20, spec.get("center_value", ""), size=19, fill=NAVY,
                           weight="600"))
    # 右侧图例：名称左对齐，数值列取消，留白按最长名称算。
    lx, ly = 540, 96
    for i, (name, v) in enumerate(parts):
        col = RAMP[i % len(RAMP)]
        out.append(rect(lx, ly - 10, 10, 10, col, 1))
        out.append(txt(lx + 17, ly - 1, name, size=11.5, fill=DARK, anchor="start"))
        ly += 27
    note = spec.get("note")
    if note:
        out.append(txt(36, height - 12, note, size=10, fill=SLATE, anchor="start"))
    els = [{"t": n, "rows": [["数值", f"{fmt(v)}{unit}"], ["占比", f"{v / total * 100:.1f}%"]]}
           for n, v in parts]
    return {"html": _wrap_svg("".join(out), 880, height, spec.get("title", "占比图"))
            + _data_block({"els": els}),
            "table": {"headers": ["类别", "数值", "占比"],
                      "rows": [[n, fmt(v), f"{v / total * 100:.1f}%"] for n, v in parts]},
            "class": "ck-pie"}


def render_waterfall(spec):
    items = spec.get("items") or []
    if not items:
        raise ValueError("瀑布图 items 不能为空")
    unit = str(spec.get("unit", ""))
    # 最后一项标 total=true（写在条目里或写在顶层都认），作为终点水平，不参与累计。
    last = items[-1] if isinstance(items[-1], dict) else {}
    total_mode = bool(last.get("total") or spec.get("total")) and str(
        last.get("name", "")).strip() in ("合计", "总计", "净额", "Total", "total")
    deltas = [float(it["value"]) for it in items]
    names = [str(it["name"]) for it in items]
    cum, points = 0.0, []
    for i, v in enumerate(deltas):
        if i == 0:
            # 首项是“起点水平”，不是一次上涨；画成中性色，从轴底起。
            cum = v
            points.append((0.0, v, "base"))
        elif total_mode and i == len(deltas) - 1:
            points.append((0.0, v, "total"))
            cum = v
        else:
            start = cum
            cum += v
            points.append((start, cum, "delta"))
    width, height = 880, 440
    left, right, top, bottom = 62, 26, 54, 62
    pw, ph = width - left - right, height - top - bottom
    # 纵轴只覆盖实际发生的水位与增量，不强行包含 0；否则几个点的增量会被压成一条线。
    ys = []
    for a, b, kind in points:
        if kind == "delta":
            ys.extend([a, b])
        else:
            ys.append(b)
    lo, hi = min(ys), max(ys)
    if hi == lo:
        hi = lo + 1
    pad = (hi - lo) * 0.18 or 1
    lo, hi = lo - pad, hi + pad
    ticks, step = nice_ticks(lo, hi, 5)
    if ticks:
        lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    span = hi - lo or 1
    y = lambda v: top + ph * (hi - v) / span
    floor = top + ph
    out = []
    trunc = lo > 0
    for t in ticks:
        out.append(line(left, y(t), left + pw, y(t), GRID))
        # 截断时最低刻度和双斜线会叠在一起，这个刻度值本来也不可信，直接不标。
        if trunc and t == ticks[0]:
            continue
        out.append(txt(left - 9, y(t) + 4, fmt(t), size=10.5, fill=SLATE, anchor="end"))
    out.append(txt(left, 24, unit, size=10, fill=SLATE, anchor="start"))
    # 纵轴截断标记：两根短斜线，提示读者这不是从零起；文字放到图下，不压柱子。
    if trunc:
        out.append(line(left - 5, floor - 6, left + 5, floor - 12, SLATE, 1.1))
        out.append(line(left - 5, floor - 1, left + 5, floor - 7, SLATE, 1.1))
    gw = pw / len(points)
    bw = min(58, gw * 0.56)
    prev_end = None
    for i, ((a, b, kind), v) in enumerate(zip(points, deltas)):
        cx = left + gw * (i + 0.5)
        if kind == "delta":
            col = UP if b >= a else DOWN
            y0, y1 = y(a), y(b)
        else:
            col = NAVY if kind == "total" else BLUE3
            y0, y1 = floor, y(b)
        out.append(rect(cx - bw / 2, min(y0, y1), bw, abs(y1 - y0), col, 2,
                        extra=_el(i, names[i], [])))
        if prev_end is not None and kind == "delta":
            out.append(line(left + gw * (i - 0.5) + bw / 2, y(prev_end),
                            cx - bw / 2, y(prev_end), MUTE, 0.9, "3 3"))
        out.append(txt(cx, top + ph + 22, names[i], size=10.8, fill=SLATE))
        prev_end = b
    out.append(line(left, floor, left + pw, floor, DARK, 1.1))
    els = []
    for i, ((a, b, kind), v) in enumerate(zip(points, deltas)):
        if kind == "delta":
            rows = [["本段变动", ("+" if v > 0 else "") + fmt(v) + unit],
                    ["累计水位", fmt(b) + unit]]
        elif kind == "total":
            rows = [["合计", fmt(b) + unit]]
        else:
            rows = [["起点", fmt(b) + unit]]
        els.append({"t": names[i], "rows": rows})
    note = (f'注：纵轴自 {fmt(lo)} 起，刻度已截断。' if lo > 0 else "")
    body = _wrap_svg("".join(out), width, height, spec.get("title", "瀑布图"))
    if note:
        body += f'<div class="ck-axis-note">{note}</div>'
    return {"html": body + _data_block({"els": els}),
            "table": {"headers": ["项目", "变动", "累计"],
                      "rows": [[names[i], fmt(deltas[i]), fmt(points[i][1])]
                               for i in range(len(points))]},
            "class": "ck-waterfall"}


def render_grouped_bar(spec):
    """分组柱：同一批类别比较多个系列。"""
    cats = [str(c) for c in spec.get("cats", [])]
    series = spec.get("series") or []
    if not cats or not series:
        raise ValueError("分组柱需要 cats 与 series")
    names = [str(s[0]) for s in series]
    values = [[float(v) for v in s[1]] for s in series]
    unit = str(spec.get("unit", ""))
    height = 460
    left, right, top, bottom = 62, 26, 74, 62
    pw, ph = 880 - left - right, height - top - bottom
    allv = [v for row in values for v in row] + [0]
    lo, hi = min(allv), max(allv)
    if hi == lo:
        hi = lo + 1
    ticks, step = nice_ticks(lo, hi, 5)
    while ticks and ticks[-1] < hi - 1e-9:
        ticks.append(round(ticks[-1] + step, 10))
    while ticks and ticks[0] > lo + 1e-9:
        ticks.insert(0, round(ticks[0] - step, 10))
    if ticks:
        lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    span = hi - lo or 1
    y = lambda v: top + ph * (hi - v) / span
    out = []
    for t in ticks:
        out.append(line(left, y(t), left + pw, y(t), GRID))
        out.append(txt(left - 9, y(t) + 4, fmt(t), size=10.5, fill=SLATE, anchor="end"))
    out.append(txt(left, 24, unit, size=10, fill=SLATE, anchor="start"))
    gw = pw / len(cats)
    n = len(series)
    bw = min(34, gw * 0.78 / n)
    gap = min(6, gw * 0.06)
    els = []
    for i, cat in enumerate(cats):
        els.append({"t": cat, "rows": [[names[j], fmt(values[j][i]) + unit]
                                       for j in range(n)]})
    for i, cat in enumerate(cats):
        cx = left + gw * (i + 0.5)
        for j, vals in enumerate(values):
            x = cx - (n * bw + (n - 1) * gap) / 2 + j * (bw + gap)
            v = vals[i]
            out.append(rect(x, y(0), bw, y(v) - y(0), CATEGORICAL[j % len(CATEGORICAL)], 1,
                            extra=_el(i, cat, [])))
    for i, cat in enumerate(cats):
        cx = left + gw * (i + 0.5)
        out.append(txt(cx, top + ph + 22, cat, size=11, fill=SLATE))
    out.append(line(left, y(0), left + pw, y(0), DARK, 1.1))
    out.append(legend([(names[j], CATEGORICAL[j % len(CATEGORICAL)]) for j in range(n)], left, 46))
    table = {"headers": ["类别"] + names,
             "rows": [[cats[i]] + [fmt(values[j][i]) for j in range(n)] for i in range(len(cats))]}
    return {"html": svg(880, height, "".join(out), spec.get("title", "分组柱状图"))
            + _data_block({"els": els}),
            "table": table, "class": "ck-groupbar"}


def render_stacked_bar(spec):
    """堆叠柱：构成随类别变化，重点看总量与结构。"""
    cats = [str(c) for c in spec.get("cats", [])]
    series = spec.get("series") or []
    if not cats or not series:
        raise ValueError("堆叠柱需要 cats 与 series")
    names = [str(s[0]) for s in series]
    values = [[max(0.0, float(v)) for v in s[1]] for s in series]
    unit = str(spec.get("unit", ""))
    height = 460
    left, right, top, bottom = 62, 26, 74, 62
    pw, ph = 880 - left - right, height - top - bottom
    totals = [sum(values[j][i] for j in range(len(series))) for i in range(len(cats))]
    hi = max(totals + [1])
    ticks, _ = nice_ticks(0, hi, 5)
    step0 = ticks[1] - ticks[0] if len(ticks) > 1 else hi
    while ticks and ticks[-1] < hi - 1e-9:
        ticks.append(round(ticks[-1] + step0, 10))
    hi = ticks[-1] if ticks else hi
    y = lambda v: top + ph * (hi - v) / (hi or 1)
    out = []
    for t in ticks:
        out.append(line(left, y(t), left + pw, y(t), GRID))
        out.append(txt(left - 9, y(t) + 4, fmt(t), size=10.5, fill=SLATE, anchor="end"))
    out.append(txt(left, 24, unit, size=10, fill=SLATE, anchor="start"))
    gw = pw / len(cats)
    bw = min(56, gw * 0.6)
    els = []
    for i, cat in enumerate(cats):
        rows = [[names[j], fmt(values[j][i]) + unit] for j in range(len(series))]
        rows.append(["合计", fmt(totals[i]) + unit])
        els.append({"t": cat, "rows": rows})
    for i, cat in enumerate(cats):
        cx = left + gw * (i + 0.5)
        base = 0.0
        for j in range(len(series)):
            v = values[j][i]
            if v <= 0:
                continue
            col = RAMP[j % len(RAMP)]
            out.append(rect(cx - bw / 2, y(base + v), bw, y(base) - y(base + v), col, 0,
                            stroke=WHITE, sw=0.8, extra=_el(i, cat, [])))
            base += v
        out.append(txt(cx, top + ph + 22, cat, size=11, fill=SLATE))
    out.append(line(left, y(0), left + pw, y(0), DARK, 1.1))
    out.append(legend([(names[j], RAMP[j % len(RAMP)]) for j in range(len(series))], left, 46))
    table = {"headers": ["类别"] + names + ["合计"],
             "rows": [[cats[i]] + [fmt(values[j][i]) for j in range(len(series))] +
                      [fmt(totals[i])] for i in range(len(cats))]}
    return {"html": svg(880, height, "".join(out), spec.get("title", "堆叠柱状图"))
            + _data_block({"els": els}),
            "table": table, "class": "ck-stackbar"}
