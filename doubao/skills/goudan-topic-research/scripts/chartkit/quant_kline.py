# -*- coding: utf-8 -*-
"""K 线图：日线、四条均线、成交额，滚轮/双指缩放 + 拖动平移。

Python 只画默认窗口，作为无 JS 时的兜底；开启 JS 后由 runtime.js 接管，
按可视区间重算纵轴与横轴，不再预渲染几组固定窗口。
"""
import json
import math

from .series import floats, moving_average
from .svg import circle, fmt, fmt_axis, line, nice_ticks, rect, svg, txt
from .theme import (CYAN, DOWN, GRID, LINE, NAVY, SLATE, UP, WHITE)

MA_COLORS = ["#D98E04", CYAN, "#00478E", SLATE]
GEOM = {"left": 58, "right": 64, "top": 38, "pheight": 300,
        "vtop": 372, "vheight": 70, "width": 880, "height": 512}


def _json_block(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return ('<script type="application/json" class="ck-data">'
            + raw.replace("</", "<\\/") + "</script>")


def _date_label(d, span):
    s = str(d)
    if len(s) >= 10 and span > 260:
        return s[:7]
    if len(s) >= 10:
        return s[5:10]
    return s


def render_kline(spec):
    dates = [str(x) for x in spec.get("dates", [])]
    op = floats(spec.get("open", []))
    hi = floats(spec.get("high", []))
    lo = floats(spec.get("low", []))
    cl = floats(spec.get("close", []))
    vol = floats(spec.get("volume", []))
    amount = floats(spec.get("amount", []))
    n0 = min(len(dates), len(op), len(hi), len(lo), len(cl), len(vol))
    use_amount = len(amount) >= n0 and n0 > 0
    bars = amount[:n0] if use_amount else vol[:n0]
    vol_label = "成交额" if use_amount else "成交量"
    n = min(len(dates), len(op), len(hi), len(lo), len(cl))
    if n < 5:
        raise ValueError("K线图至少需要 5 个交易日")
    dates, op, hi, lo, cl = dates[:n], op[:n], hi[:n], lo[:n], cl[:n]
    vol = (vol + [0.0] * n)[:n]
    bars = (bars + [0.0] * n)[:n]
    ma_windows = [int(x) for x in (spec.get("ma") or [5, 20, 60, 250])]
    ma_series = {w: moving_average(cl, w) for w in ma_windows}
    market = str(spec.get("market", "CN")).upper()
    up_col, down_col = (UP, DOWN) if market != "US" else (DOWN, UP)

    width, height = GEOM["width"], GEOM["height"]
    left, right = GEOM["left"], GEOM["right"]
    ptop, pheight = GEOM["top"], GEOM["pheight"]
    vtop, vheight = GEOM["vtop"], GEOM["vheight"]
    plot_w = width - left - right
    label = f"{spec.get('name', '')} K线图，{spec.get('title', '')}"
    clip_id = "ck-clip-" + str(spec.get("id", "k")).replace("-", "")

    # 默认窗口：优先用 1 年，数据不足则全量。
    count = min(n, 250)
    start = n - count

    out = []
    out.append(f'<defs><clipPath id="{clip_id}"><rect x="{left}" y="{ptop}" '
               f'width="{plot_w}" height="{pheight}"/></clipPath></defs>')
    g = []
    sl = slice(start, n)
    pmin, pmax = min(lo[sl]), max(hi[sl])
    if pmax == pmin:
        pmax = pmin + 1
    pad = (pmax - pmin) * 0.06
    pmin, pmax = pmin - pad, pmax + pad
    ticks, _ = nice_ticks(pmin, pmax, 5)
    if ticks:
        pmin, pmax = min(pmin, ticks[0]), max(pmax, ticks[-1])
    span = pmax - pmin
    y = lambda v: ptop + pheight * (pmax - v) / span
    step = plot_w / max(1, count)
    bw = max(1.2, min(9.0, step * 0.62))
    for v in ticks or []:
        yy = y(v)
        g.append(line(left, yy, left + plot_w, yy, GRID))
        g.append(txt(left - 9, yy + 4, fmt(v), size=10.5, fill=SLATE, anchor="end"))
    tick_at = [0, count // 4, count // 2, count * 3 // 4, count - 1]
    seen = set()
    for t in tick_at:
        if t in seen or t < 0 or t >= count:
            continue
        seen.add(t)
        g.append(txt(left + step * (t + 0.5), vtop + vheight + 26,
                     _date_label(dates[start + t], count), size=10, fill=SLATE))
    vmax = max([v for v in bars[sl] if math.isfinite(v)] + [1e-9])
    for j, idx in enumerate(range(start, n)):
        v = bars[idx]
        if not math.isfinite(v):
            continue
        bh = vheight * v / vmax
        col = up_col if cl[idx] >= op[idx] else down_col
        g.append(rect(left + step * (j + 0.5) - bw / 2, vtop + vheight - bh,
                      bw, bh, col, 0, extra=' opacity=".55"'))
    g.append(txt(left - 9, vtop + 10, vol_label, size=9.5, fill=SLATE, anchor="end"))
    g.append(txt(left + plot_w, vtop + 10, fmt_axis(vmax), size=9.5, fill=SLATE,
                 anchor="end"))
    g.append(line(left, vtop + vheight, left + plot_w, vtop + vheight, LINE))
    kg = []
    for j, idx in enumerate(range(start, n)):
        x = left + step * (j + 0.5)
        col = up_col if cl[idx] >= op[idx] else down_col
        kg.append(line(x, y(hi[idx]), x, y(lo[idx]), col, max(0.8, bw * 0.12)))
        body_top, body_bot = y(max(op[idx], cl[idx])), y(min(op[idx], cl[idx]))
        kg.append(rect(x - bw / 2, body_top, bw, max(1.0, body_bot - body_top), col, 0))
    for k, w in enumerate(ma_windows):
        pts = []
        for j, idx in enumerate(range(start, n)):
            v = ma_series[w][idx]
            if v is not None and math.isfinite(v):
                pts.append((left + step * (j + 0.5), y(v)))
        if len(pts) >= 2:
            d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts)
            kg.append(f'<path d="{d}" fill="none" stroke="{MA_COLORS[k % len(MA_COLORS)]}" '
                      f'stroke-width="1.6" stroke-linejoin="round"/>')
    g.append(f'<g clip-path="url(#{clip_id})">' + "".join(kg) + "</g>")
    last = cl[-1]
    ly = y(last)
    g.append(rect(left + plot_w + 4, ly - 9, 56, 18, NAVY, 1))
    g.append(txt(left + plot_w + 32, ly + 4, fmt(last), size=10.5, fill=WHITE, weight="600"))
    out.append('<g class="ck-zdyn">' + "".join(g) + "</g>")

    # 十字光标与命中层
    out.append(f'<g class="ck-cross" style="display:none">'
               f'{line(left, ptop, left, vtop + vheight, NAVY, 1, "4 3", extra=" class=\"ck-cross-line\"")}'
               f'{circle(left, ptop, 3.5, NAVY, WHITE, 1.5, extra=" class=\"ck-cross-dot\"")}'
               f'</g>')
    out.append(f'<rect class="ck-hit" x="{left}" y="{ptop}" width="{plot_w}" '
               f'height="{vtop + vheight - ptop}" fill="transparent" '
               f'data-left="{left}" data-width="{plot_w}" data-count="{n}" '
               f'data-top="{ptop}" data-bottom="{vtop + vheight}"/>')
    svg_html = svg(width, height, "".join(out), label)

    stats = spec.get("stats") or []
    chips = []
    for st in stats:
        if isinstance(st, dict):
            k, v = st.get("label", ""), st.get("value", "")
        else:
            k, v = st[0], st[1]
        chips.append(f'<span class="ck-chip"><b>{k}</b>{v}</span>')
    stats_html = f'<div class="ck-stats">{"".join(chips)}</div>' if chips else ""
    ma_legend = "".join(
        f'<span class="ck-ma"><i style="background:{MA_COLORS[k % len(MA_COLORS)]}"></i>'
        f'MA{w}</span>' for k, w in enumerate(ma_windows))
    head_html = (f'<div class="ck-khead">{stats_html}'
                 f'<div class="ck-ktools"><span class="ck-zhint">滚轮或双指缩放 · 拖动平移 · 双击复位</span>'
                 f'<div class="ck-mal">{ma_legend}</div></div></div>')

    data = {
        "id": spec.get("id", ""), "name": spec.get("name", ""), "dates": dates,
        "open": op, "high": hi, "low": lo, "close": cl, "volume": vol, "bars": bars,
        "market": market, "unit": spec.get("unit", "元"), "volLabel": vol_label,
        "ma": [{"w": w, "values": ma_series[w]} for w in ma_windows],
        "colors": {"up": up_col, "down": down_col, "ma": MA_COLORS},
        "geom": GEOM, "default": count,
    }
    html = head_html + f'<div class="ck-canvas">{svg_html}</div>' + _json_block(data)
    table = {"headers": ["日期", "开盘", "最高", "最低", "收盘", vol_label],
             "rows": [[dates[i], fmt(op[i]), fmt(hi[i]), fmt(lo[i]), fmt(cl[i]),
                       fmt(bars[i])] for i in range(max(0, n - 20), n)]}
    return {"html": html, "table": table, "class": "ck-kline"}
