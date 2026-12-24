# -*- coding: utf-8 -*-
"""序列型定量图：单指标时间序列、双轴序列、利率曲线、估值区间。"""
import json
import math

from .series import (floats, is_oneway, local_extrema, max_drawdown_interval,
                     max_rally_interval, mean_std, nice_number, percentile_rank, quantile,
                     trend_strength)
from .svg import (circle, fmt, legend, line, nice_ticks, path, rect, svg, text_width,
                  txt)
from .theme import (BLUE3, BLUE4, CYAN, DARK, DOWN, DOWN_BG, GRID, LINE, MUTE, NAVY,
                    SLATE, UP, UP_BG, WHITE)


def _json_block(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return ('<script type="application/json" class="ck-data">'
            + raw.replace("</", "<\\/") + "</script>")


def _date_label(s, span):
    """跨年时显示年月，年内显示月日；按实际日期跨度判断，不按观测个数。"""
    s = str(s)
    if len(s) >= 10 and span > 1:
        return s[:7]
    if len(s) >= 10:
        return s[5:10]
    return s


def _year_span(dates):
    if len(dates) < 2:
        return 0
    a, b = str(dates[0]), str(dates[-1])
    if len(a) >= 4 and len(b) >= 4 and a[:4].isdigit() and b[:4].isdigit():
        try:
            return int(b[:4]) - int(a[:4])
        except ValueError:
            return 0
    return 0


def _end_label(out, x, y, text, color, width=None, limit=None):
    w = width or max(64, text_width(text, 10) + 14)
    if limit is not None:
        x = min(x, limit - w)
    out.append(rect(x, y - 9, w, 18, WHITE, 1, LINE, 0.6))
    out.append(txt(x + 6, y + 4, text, size=10, fill=color, anchor="start", weight="600"))


def _band_label(out, cx, cy, text, color):
    """区间幅度标签压白底，避免和折线、均线标签叠在一起。"""
    w = text_width(text, 9.5) + 10
    out.append(rect(cx - w / 2, cy - 10, w, 16, WHITE, 2, LINE, 0.5,
                    extra=' opacity=".88"'))
    out.append(txt(cx, cy + 2, text, size=9.5, fill=color, weight="600"))


def _flag(v, field="字段"):
    """宽松布尔：接受 true/false、1/0、是/否，其余报错，不做猜测。"""
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    if s in ("1", "true", "yes", "on", "是", "开"):
        return True
    if s in ("0", "false", "no", "off", "否", "关"):
        return False
    raise ValueError("%s 只接受 true/false，收到 %r" % (field, v))


# 标注哪些区间：dd=最大回撤（浅绿），rr=最大上涨（浅红）。缺省不标，由作者决定。
_SHADE_MODES = {
    "both": ("dd", "rr"), "all": ("dd", "rr"), "dd+rr": ("dd", "rr"),
    "回撤+上涨": ("dd", "rr"), "都标": ("dd", "rr"),
    "drawdown": ("dd",), "dd": ("dd",), "down": ("dd",),
    "回撤": ("dd",), "最大回撤": ("dd",),
    "rally": ("rr",), "rr": ("rr",), "up": ("rr",),
    "上涨": ("rr",), "最大上涨": ("rr",),
    "none": (), "off": (), "no": (), "不标": (),
}


def _shade_modes(v):
    """shade 解析：false 什么都不标，true 标两个，也可以只标回撤或只标上涨。"""
    if v is None:
        return ()
    if isinstance(v, bool):
        return ("dd", "rr") if v else ()
    s = str(v).strip().lower()
    if s in _SHADE_MODES:
        return _SHADE_MODES[s]
    raise ValueError("shade 只接受 true/false、both/drawdown/rally，收到 %r" % (v,))


def render_timeseries(spec):
    dates = [str(d) for d in spec.get("dates", [])]
    vals = floats(spec.get("values", []))
    n = min(len(dates), len(vals))
    if n < 8:
        raise ValueError("时间序列至少需要 8 个观测")
    dates, vals = dates[:n], vals[:n]
    mean, std = mean_std(vals)
    band = float(spec.get("band", 2) or 2)
    unit = str(spec.get("unit", ""))
    label_name = str(spec.get("label", "指标"))

    # 均值带与涨跌区间都不默认画：它们只在特定数据形态下有信息量，由作者在
    # charts.json 里显式打开（mean / shade），不靠渲染器替人做决定。
    # 下面两道是“明显没意义”的兜底，不是替作者判断——只在数据自己否掉标注时拦。
    oneway = is_oneway(vals)
    r2 = trend_strength(vals)
    share = abs(vals[-1] - vals[0]) / (max(vals) - min(vals) or 1)
    show_mean = _flag(spec.get("mean"), "mean")
    if show_mean and oneway:
        raise ValueError(
            "该序列是单向趋势（线性拟合 R²=%.2f，首尾净变动占全幅 %.0f%%），"
            "均值±%gσ 带会横着切过整条趋势线，读不出“正常水平”；"
            "趋势型指标看增速不看绝对水平，请写 mean:false 或不写该字段"
            "（只有区间波动的指标才标注均值带）" % (r2, share * 100, band))
    shades = _shade_modes(spec.get("shade"))
    if "rr" in shades:
        rr0 = max_rally_interval(vals)
        cover = (rr0[1] - rr0[0]) / max(1, n - 1)
        if cover >= 0.85:
            raise ValueError(
                "最大上涨区间覆盖了 %.0f%% 的观测，整张图会被涂红，等于没标；"
                "天然持续增长的数据（GDP、M2 这类绝对量）不看上涨区间，要看增速就换同比口径再画。"
                "改 shade:\"drawdown\" 只标回撤，或 false 不标" % (cover * 100))

    dd = max_drawdown_interval(vals) if "dd" in shades else (0, 0, 0)
    rr = max_rally_interval(vals) if "rr" in shades else (0, 0, 0)
    lo_v, hi_v = min(vals), max(vals)
    lo = min(lo_v, mean - band * std) if show_mean else lo_v
    hi = max(hi_v, mean + band * std) if show_mean else hi_v
    pad = (hi - lo) * 0.07 or 1
    lo, hi = lo - pad, hi + pad
    span = hi - lo or 1

    width, height = 880, 424
    left, right, top, bottom = 64, 86, 48, 46
    pw, ph = width - left - right, height - top - bottom
    x = lambda i: left + (pw * i / max(1, n - 1))
    y = lambda v: top + ph * (hi - v) / span
    out = []
    for t in nice_ticks(lo, hi, 5)[0]:
        out.append(line(left, y(t), left + pw, y(t), GRID))
        out.append(txt(left - 9, y(t) + 4, fmt(t), size=10.5, fill=SLATE, anchor="end"))
    out.append(txt(left, 24, unit, size=10, fill=SLATE, anchor="start"))
    # 均值与 ±band 标准差是水平带，横向缩放时形状不变，留在静态层。
    if show_mean:
        upper = mean + band * std
        lower = mean - band * std
        band_pts = [(x(i), y(upper)) for i in range(n)] + [(x(i), y(lower)) for i in range(n - 1, -1, -1)]
        out.append(f'<path d="M{" L".join(f"{px:.1f},{py:.1f}" for px, py in band_pts)} Z" '
                   f'fill="rgba(0,169,244,.07)" stroke="none"/>')
        out.append(line(left, y(mean), left + pw, y(mean), CYAN, 1, "5 4"))
        for v in (upper, lower):
            out.append(line(left, y(v), left + pw, y(v), "rgba(0,169,244,.36)", 0.9, "2 3"))
        out.append(txt(left, 38, f"虚线：均值与±{band:g}σ", size=9.5, fill=SLATE,
                       anchor="start"))
    # 横向相关的一切放进 ck-zdyn：缩放时由 runtime.js 整层重画。
    dyn = []
    if "dd" in shades and dd[2] < -0.5:
        x0, x1 = x(dd[0]), x(dd[1])
        dyn.append(rect(x0, top, max(2, x1 - x0), ph, DOWN_BG))
        if x1 - x0 > 46:
            _band_label(dyn, (x0 + x1) / 2, top + 15, f"最大回撤 {dd[2]:.1f}%", DOWN)
    if "rr" in shades and rr[2] > 0.5:
        x0, x1 = x(rr[0]), x(rr[1])
        dyn.append(rect(x0, top, max(2, x1 - x0), ph, UP_BG))
        if x1 - x0 > 46:
            _band_label(dyn, (x0 + x1) / 2, top + 34, f"最大上涨 {rr[2]:.1f}%", UP)
    pts = [(x(i), y(v)) for i, v in enumerate(vals) if math.isfinite(v)]
    dyn.append(path("M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts),
                    stroke=NAVY, sw=2.0,
                    extra=' stroke-linejoin="round" stroke-linecap="round"'))
    last = next((v for v in reversed(vals) if math.isfinite(v)), None)
    if last is not None:
        _end_label(dyn, left + pw + 6, y(last), f"{fmt(last)}{unit}", NAVY, limit=width - 2)
    for i in sorted({0, n // 4, n // 2, n * 3 // 4, n - 1}):
        dyn.append(txt(x(i), height - 20, _date_label(dates[i], _year_span(dates)),
                       size=10, fill=SLATE))
    out.append('<g class="ck-zdyn">' + "".join(dyn) + "</g>")
    out.append(f'<line class="ck-cross-line" x1="{left}" y1="{top}" x2="{left}" '
               f'y2="{top + ph}" stroke="{NAVY}" stroke-width="1" stroke-dasharray="4 3" '
               f'style="display:none"/>')
    out.append(f'<circle class="ck-cross-dot" cx="{left}" cy="{top}" r="3.5" fill="{NAVY}" '
               f'stroke="{WHITE}" stroke-width="1.5" style="display:none"/>')
    out.append(f'<rect class="ck-hit" x="{left}" y="{top}" width="{pw}" height="{ph}" '
               f'fill="transparent" data-left="{left}" data-width="{pw}" data-count="{n}"/>')
    # 单向趋势里“偏离均值”没有参照意义，读数改成“较起点”。
    base = vals[0] if oneway else mean
    bands = []
    if "dd" in shades and dd[2] < -0.5:
        bands.append({"i0": dd[0], "i1": dd[1], "fill": DOWN_BG,
                      "label": f"最大回撤 {dd[2]:.1f}%", "color": DOWN, "slot": 0})
    if "rr" in shades and rr[2] > 0.5:
        bands.append({"i0": rr[0], "i1": rr[1], "fill": UP_BG,
                      "label": f"最大上涨 {rr[2]:.1f}%", "color": UP, "slot": 1})
    data = {"dates": dates, "values": vals, "mean": mean, "std": std, "band": band,
            "unit": unit, "label": label_name,
            "devBase": base, "devLabel": "较起点" if oneway else "偏离均值",
            "geom": {"left": left, "top": top, "width": pw, "height": ph,
                     "ymin": lo, "ymax": hi},
            "zoom": {"dates": dates, "yearSpan": _year_span(dates), "bands": bands,
                     "series": [{"values": vals, "color": NAVY, "width": 2.0,
                                 "suffix": unit, "endLabel": True, "axis": "left"}]}}
    html = (f'<div class="ck-canvas">{svg(width, height, "".join(out), label_name)}</div>'
            + _json_block(data))
    rows = [[dates[i], fmt(vals[i]), f"{percentile_rank(vals, vals[i]):.0f}%"]
            for i in range(n)]
    return {"html": html,
            "table": {"headers": ["日期", label_name + (f"（{unit}）" if unit else ""), "历史分位"],
                      "rows": rows[-24:]},
            "class": "ck-ts"}


def render_dual(spec):
    dates = [str(d) for d in spec.get("dates", [])]
    raw = spec.get("series") or []
    if len(raw) < 2:
        raise ValueError("双轴图至少需要两条序列")
    series = []
    n = len(dates)
    for i, s in enumerate(raw):
        vals = floats(s.get("values", []))
        n = min(n, len(vals))
        series.append({"name": str(s.get("name", f"序列{i+1}")), "values": vals,
                       "axis": str(s.get("axis", "left" if i == 0 else "right")),
                       "core": bool(s.get("core", i == 0)),
                       "unit": str(s.get("unit", "")),
                       "color": s.get("color") or [NAVY, CYAN, BLUE3, BLUE4][i % 4]})
    dates = dates[:n]
    for s in series:
        s["values"] = s["values"][:n]
    lefts = [s for s in series if s["axis"] != "right"] or [series[0]]
    rights = [s for s in series if s["axis"] == "right"]
    width, height = 880, 452
    left, right, top, bottom = 66, 82, 74, 46
    pw, ph = width - left - right, height - top - bottom

    def rng(group):
        vs = [v for s in group for v in s["values"] if math.isfinite(v)]
        if not vs:
            return 0.0, 1.0
        lo, hi = min(vs), max(vs)
        if hi == lo:
            return lo - 1, hi + 1
        pad = (hi - lo) * 0.10
        return lo - pad, hi + pad

    llo, lhi = rng(lefts)
    rlo, rhi = rng(rights) if rights else (llo, lhi)
    yl = lambda v: top + ph * (lhi - v) / (lhi - llo or 1)
    yr = lambda v: top + ph * (rhi - v) / (rhi - rlo or 1)
    out = []
    for t in nice_ticks(llo, lhi, 5)[0]:
        out.append(line(left, yl(t), left + pw, yl(t), GRID))
        out.append(txt(left - 9, yl(t) + 4, fmt(t), size=10.5, fill=lefts[0]["color"],
                       anchor="end"))
    if rights:
        for t in nice_ticks(rlo, rhi, 5)[0]:
            out.append(txt(left + pw + 9, yr(t) + 4, fmt(t), size=10.5,
                           fill=rights[0]["color"], anchor="start"))
    out.append(txt(left, 26, lefts[0]["unit"], size=10, fill=lefts[0]["color"], anchor="start"))
    if rights:
        out.append(txt(left + pw, 26, rights[0]["unit"], size=10, fill=rights[0]["color"],
                       anchor="end"))
    # 拐点：规格里给了就用给的，没给再按局部极值挑最显著的几个。
    inflection = set(int(i) for i in (spec.get("inflections") or [])
                     if isinstance(i, (int, float)) and 0 <= int(i) < n)
    if not inflection:
        for s in series:
            ext = local_extrema(s["values"], max(4, n // 45))
            ext = [i for i in ext if math.isfinite(s["values"][i])]
            # 只保留变化最显著的若干个，避免满图圆点
            scored = sorted(ext, key=lambda i: abs(s["values"][i] - s["values"][max(0, i - 3)]),
                            reverse=True)[:5]
            inflection.update(scored)
    out.append(legend([(s["name"] + ("（右）" if s["axis"] == "right" else ""), s["color"])
                       for s in series], left, 48))
    # 横向相关的一切放进 ck-zdyn：缩放时由 runtime.js 整层重画。
    dyn = []
    for s in series:
        for i in sorted(inflection):
            if not math.isfinite(s["values"][i]):
                continue
            yy = yr(s["values"][i]) if s["axis"] == "right" else yl(s["values"][i])
            dyn.append(circle(left + pw * i / max(1, n - 1), yy, 3.0, s["color"], WHITE, 1.0))
    for s in series:
        pts = []
        for i, v in enumerate(s["values"]):
            if not math.isfinite(v):
                continue
            yy = yr(v) if s["axis"] == "right" else yl(v)
            pts.append((left + pw * i / max(1, n - 1), yy))
        dash = "" if s["axis"] != "right" else "5 3"
        dyn.append(path("M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts),
                        stroke=s["color"], sw=2.4 if s["core"] else 1.7, dash=dash,
                        extra=' stroke-linejoin="round" stroke-linecap="round"'))
    for i in sorted({0, n // 4, n // 2, n * 3 // 4, n - 1}):
        dyn.append(txt(left + pw * i / max(1, n - 1), height - 18,
                       _date_label(dates[i], _year_span(dates)), size=10, fill=SLATE))
    out.append('<g class="ck-zdyn">' + "".join(dyn) + "</g>")
    out.append(f'<line class="ck-cross-line" x1="{left}" y1="{top}" x2="{left}" '
               f'y2="{top + ph}" stroke="{NAVY}" stroke-width="1" stroke-dasharray="4 3" '
               f'style="display:none"/>')
    out.append(f'<rect class="ck-hit" x="{left}" y="{top}" width="{pw}" height="{ph}" '
               f'fill="transparent" data-left="{left}" data-width="{pw}" data-count="{n}"/>')
    data = {"dates": dates, "series": series, "inflections": sorted(inflection),
            "leftUnit": lefts[0]["unit"], "rightUnit": rights[0]["unit"] if rights else "",
            "geom": {"left": left, "top": top, "width": pw, "height": ph,
                     "leftMin": llo, "leftMax": lhi, "rightMin": rlo, "rightMax": rhi},
            "zoom": {"dates": dates, "yearSpan": _year_span(dates), "bands": [],
                     "inflections": sorted(inflection),
                     "series": [{"values": s["values"], "color": s["color"],
                                 "width": 2.4 if s["core"] else 1.7,
                                 "dash": "" if s["axis"] != "right" else "5 3",
                                 "axis": s["axis"], "endLabel": False} for s in series]}}
    html = (f'<div class="ck-canvas">{svg(width, height, "".join(out), "双轴时间序列")}</div>'
            + _json_block(data))
    table = {"headers": ["日期"] + [f"{s['name']}（{s['unit']}）" for s in series],
             "rows": [[dates[i]] + [fmt(s["values"][i]) for s in series]
                      for i in range(max(0, n - 20), n)]}
    return {"html": html, "table": table, "class": "ck-dual"}


def render_yield(spec):
    tenors = [str(t) for t in spec.get("tenors", [])]
    raw = spec.get("curves") or []
    if len(tenors) < 2 or not raw:
        raise ValueError("利率曲线需要至少 2 个期限和 1 条曲线")
    curves = []
    for i, c in enumerate(raw):
        vals = floats(c.get("values", []))[:len(tenors)]
        # 默认配色按对比度排：深蓝 vs 青蓝能一眼分开，三条以上才用到中间色调。
        curves.append({"name": str(c.get("name", f"曲线{i+1}")), "values": vals,
                       "color": c.get("color") or [NAVY, CYAN, BLUE3][i % 3]})
    allv = [v for c in curves for v in c["values"] if math.isfinite(v)]
    lo, hi = min(allv), max(allv)
    pad = (hi - lo) * 0.16 or 0.2
    lo, hi = lo - pad, hi + pad
    width, height = 880, 448
    left, right, top, bottom = 66, 112, 74, 48
    pw, ph = width - left - right, height - top - bottom
    x = lambda i: left + pw * (i + 0.5) / len(tenors)
    y = lambda v: top + ph * (hi - v) / (hi - lo or 1)
    out = []
    for t in nice_ticks(lo, hi, 5)[0]:
        out.append(line(left, y(t), left + pw, y(t), GRID))
        out.append(txt(left - 9, y(t) + 4, f"{fmt(t)}%", size=10.5, fill=SLATE, anchor="end"))
    out.append(txt(left, 24, "到期收益率", size=10, fill=SLATE, anchor="start"))
    for i, t in enumerate(tenors):
        out.append(txt(x(i), height - 20, t, size=11, fill=SLATE))
    # 箭头
    arrows = spec.get("arrows")
    if not arrows:
        arrows = [{"at": min(1, len(tenors) - 1), "from": 0, "to": len(curves) - 1},
                  {"at": len(tenors) // 2, "from": 0, "to": len(curves) - 1},
                  {"at": len(tenors) - 1, "from": 0, "to": len(curves) - 1}]
    aid = "ck-arr-" + str(spec.get("id", "x")).replace("-", "")
    out.insert(0, f'<defs><marker id="{aid}" markerWidth="7" markerHeight="7" refX="6" '
                  f'refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7 Z" fill="{SLATE}"/>'
                  f'</marker></defs>')
    for a in arrows:
        i = int(a.get("at", len(tenors) - 1))
        if i < 0 or i >= len(tenors):
            continue
        c0, c1 = curves[int(a.get("from", 0))], curves[int(a.get("to", len(curves) - 1))]
        v0, v1 = c0["values"][i], c1["values"][i]
        if not (math.isfinite(v0) and math.isfinite(v1)):
            continue
        xx = x(i) + 10
        if i >= len(tenors) - 1:
            # 最后一个期限的右侧留给曲线名标签，箭头挪到左侧，bp 标在左边。
            xx = x(i) - 10
        out.append(f'<line x1="{xx:.1f}" y1="{y(v0):.1f}" x2="{xx:.1f}" y2="{y(v1):.1f}" '
                   f'stroke="{SLATE}" stroke-width="1.2" marker-end="url(#{aid})"/>')
        bp = (v1 - v0) * 100
        last_tenor = i >= len(tenors) - 1
        label = f"{bp:+.0f}bp"
        bw = text_width(label, 10) + 8
        bx = xx - 7 - bw if last_tenor else xx + 5
        by = (y(v0) + y(v1)) / 2
        out.append(rect(bx, by - 8, bw, 15, WHITE, 2, LINE, 0.5, extra=' opacity=".92"'))
        out.append(txt(bx + bw / 2, by + 3.5, label, size=10, fill=DARK, weight="600"))
    # 曲线
    for c in curves:
        pts = [(x(i), y(v)) for i, v in enumerate(c["values"]) if math.isfinite(v)]
        out.append(path("M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts),
                        stroke=c["color"], sw=2.2, extra=' stroke-linejoin="round"'))
        for px, py in pts:
            out.append(circle(px, py, 3.2, c["color"], WHITE, 1.2))
    # 右端标签，按 y 排开
    ends = []
    for c in curves:
        idx = max((i for i, v in enumerate(c["values"]) if math.isfinite(v)), default=0)
        ends.append([y(c["values"][idx]), c])
    ends.sort(key=lambda t: t[0])
    for k in range(1, len(ends)):
        if ends[k][0] - ends[k - 1][0] < 16:
            ends[k][0] = ends[k - 1][0] + 16
    for yy, c in ends:
        _end_label(out, left + pw + 8, yy, c["name"], c["color"], limit=width - 2)
    out.append(legend([(c["name"], c["color"]) for c in curves], left, 48))
    out.append(f'<line class="ck-cross-line" x1="{left}" y1="{top}" x2="{left}" '
               f'y2="{top + ph}" stroke="{NAVY}" stroke-width="1" stroke-dasharray="4 3" '
               f'style="display:none"/>')
    out.append(f'<rect class="ck-hit" x="{left}" y="{top}" width="{pw}" height="{ph}" '
               f'fill="transparent" data-left="{left}" data-width="{pw}" data-count="{len(tenors)}" '
               f'data-cats="1"/>')
    data = {"tenors": tenors, "curves": curves,
            "geom": {"left": left, "top": top, "width": pw, "height": ph,
                     "ymin": lo, "ymax": hi, "count": len(tenors)}}
    html = (f'<div class="ck-canvas">{svg(width, height, "".join(out), "利率曲线")}</div>'
            + _json_block(data))
    table = {"headers": ["期限"] + [c["name"] for c in curves],
             "rows": [[t] + [f"{fmt(c['values'][i])}%" for c in curves]
                      for i, t in enumerate(tenors)]}
    return {"html": html, "table": table, "class": "ck-yield"}


def render_valuation(spec):
    dates = [str(d) for d in spec.get("dates", [])]
    close = floats(spec.get("close", []))
    basis = spec.get("basis")
    if isinstance(basis, dict):
        bname = str(basis.get("name", "EPS"))
        bvals = floats(basis.get("values", []))
    else:
        bname = str(spec.get("basis_name", "EPS"))
        bvals = floats(basis or [])
    n = min(len(dates), len(close), len(bvals))
    if n < 20:
        raise ValueError("估值区间至少需要 20 个交易日")
    dates, close, bvals = dates[:n], close[:n], bvals[:n]
    mult_label = str(spec.get("multiple_label", "PE"))
    unit = str(spec.get("unit", "元"))
    raw_m = spec.get("multiples")
    if raw_m:
        mults = []
        for m in raw_m:
            if isinstance(m, dict):
                mults.append((float(m.get("value", m.get("multiple", 0))),
                              str(m.get("label", ""))))
            else:
                mults.append((float(m), ""))
    else:
        ratios = [c / b for c, b in zip(close, bvals) if b and math.isfinite(c)]
        qs = [quantile(ratios, q) for q in (0.05, 0.25, 0.5, 0.75, 0.95)]
        vals = []
        for q in qs:
            v = nice_number(q)
            if v not in vals:
                vals.append(v)
        while len(vals) < 5:
            vals.append(nice_number((vals[-1] if vals else 10) * 1.25))
        mults = [(v, "") for v in vals[:5]]
    bands = []
    for m, lab in mults:
        vals = [b * m if math.isfinite(b) else float("nan") for b in bvals]
        bands.append({"multiple": m, "label": lab or f"{fmt(m)}×", "values": vals})
    allv = [v for v in close if math.isfinite(v)] + [
        v for b in bands for v in b["values"] if math.isfinite(v)]
    lo, hi = min(allv), max(allv)
    pad = (hi - lo) * 0.05 or 1
    lo, hi = lo - pad, hi + pad
    width, height = 880, 456
    # 右侧标签宽度按最长的一条算，避免“40× 232.96”被右边界切掉。
    lab_w = max([text_width(f"{b['label']}  {fmt(b['values'][-1])}", 10) for b in bands] +
                [text_width(f"收盘 {fmt(close[-1])}", 10)]) + 16
    lab_w = max(96, min(150, lab_w))
    # 右侧留白比标签框再宽一点，末端标签才不会顶到画布边。
    right = lab_w + 20
    left, top, bottom = 64, 50, 46
    pw, ph = width - left - right, height - top - bottom
    x = lambda i: left + pw * i / max(1, n - 1)
    y = lambda v: top + ph * (hi - v) / (hi - lo or 1)
    out = []
    for t in nice_ticks(lo, hi, 5)[0]:
        out.append(line(left, y(t), left + pw, y(t), GRID))
        out.append(txt(left - 9, y(t) + 4, fmt(t), size=10.5, fill=SLATE, anchor="end"))
    out.append(txt(left, 24, unit, size=10, fill=SLATE, anchor="start"))
    out.append(txt(left, 40, f"虚线：{mult_label}倍数对应的隐含股价", size=9.5, fill=SLATE,
                   anchor="start"))
    band_cols = [MUTE, "#7FA6C8", BLUE4, BLUE3, NAVY]
    dyn = []
    ends = []
    for k, b in enumerate(bands):
        pts = [(x(i), y(v)) for i, v in enumerate(b["values"]) if math.isfinite(v)]
        if len(pts) < 2:
            continue
        dyn.append(path("M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts),
                        stroke=band_cols[k % len(band_cols)], sw=1.2, dash="5 4"))
        idx = max((i for i, v in enumerate(b["values"]) if math.isfinite(v)), default=0)
        ends.append([y(b["values"][idx]), f"{b['label']}  {fmt(b['values'][idx])}",
                     band_cols[k % len(band_cols)]])
    pts = [(x(i), y(v)) for i, v in enumerate(close) if math.isfinite(v)]
    dyn.append(path("M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts),
                    stroke=NAVY, sw=2.4,
                    extra=' stroke-linejoin="round" stroke-linecap="round"'))
    ends.append([y(close[-1]), f"收盘 {fmt(close[-1])}", NAVY])
    ends.sort(key=lambda t: t[0])
    for k in range(1, len(ends)):
        if ends[k][0] - ends[k - 1][0] < 24:
            ends[k][0] = ends[k - 1][0] + 24
    if ends:
        over = ends[-1][0] - (top + ph - 6)
        if over > 0:
            for e in ends:
                e[0] -= over
        under = (top + 6) - ends[0][0]
        if under > 0:
            for e in ends:
                e[0] += under
    for yy, lab, col in ends:
        _end_label(dyn, left + pw + 8, yy, lab, col, width=lab_w, limit=width - 10)
    for i in sorted({0, n // 4, n // 2, n * 3 // 4, n - 1}):
        dyn.append(txt(x(i), height - 18, _date_label(dates[i], _year_span(dates)),
                       size=10, fill=SLATE))
    out.append('<g class="ck-zdyn">' + "".join(dyn) + "</g>")
    out.append(f'<line class="ck-cross-line" x1="{left}" y1="{top}" x2="{left}" '
               f'y2="{top + ph}" stroke="{NAVY}" stroke-width="1" stroke-dasharray="4 3" '
               f'style="display:none"/>')
    out.append(f'<rect class="ck-hit" x="{left}" y="{top}" width="{pw}" height="{ph}" '
               f'fill="transparent" data-left="{left}" data-width="{pw}" data-count="{n}"/>')
    data = {"dates": dates, "close": close, "basis": bvals, "basisName": bname,
            "multiples": [b["multiple"] for b in bands],
            "labels": [b["label"] for b in bands],
            "implied": [b["values"] for b in bands], "unit": unit,
            "multipleLabel": mult_label,
            "geom": {"left": left, "top": top, "width": pw, "height": ph,
                     "ymin": lo, "ymax": hi},
            "zoom": {"dates": dates, "yearSpan": _year_span(dates), "bands": [],
                     "endGap": 24, "endWidth": lab_w, "endX": left + pw + 8,
                     "endLimit": width - 10,
                     "series": [{"values": b["values"], "color": band_cols[k % len(band_cols)],
                                 "width": 1.2, "dash": "5 4", "axis": "left",
                                 "prefix": b["label"] + "  ", "endLabel": True}
                                for k, b in enumerate(bands)] +
                               [{"values": close, "color": NAVY, "width": 2.4,
                                 "axis": "left", "prefix": "收盘 ", "endLabel": True}]}}
    html = (f'<div class="ck-canvas">{svg(width, height, "".join(out), f"{mult_label}估值区间")}</div>'
            + _json_block(data))
    table = {"headers": ["日期", "收盘价", bname] + [b["label"] for b in bands],
             "rows": [[dates[i], fmt(close[i]), fmt(bvals[i])] +
                      [fmt(b["values"][i]) for b in bands]
                      for i in range(max(0, n - 16), n)]}
    return {"html": html, "table": table, "class": "ck-val"}
