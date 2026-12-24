#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_charts.py - 为运动鞋分析报告生成自包含静态 SVG 图表（零第三方依赖）

用途：生成可直接内联进 HTML 的 SVG，确保离线可看、headless 转 PDF 不掉图。

用法：
    python render_charts.py < scores.json > charts.svg
    python render_charts.py scores.json > charts.svg
    python render_charts.py --demo > demo.svg          # 用内置示例数据自检

输入 JSON 结构（radar 必填，bars / prices 可选）：
{
  "title": "羽毛球鞋对比",
  "category": "羽毛球鞋",
  "radar": [
    {"name": "型号A", "scores": {"抓地力": 4, "包覆锁定": 4, "保护性": 3,
                                 "抗扭支撑": 5, "避震性": 3, "弹性回弹": 4,
                                 "透气性": 2, "防水性": 1}},
    {"name": "型号B", "scores": {...}}
  ],
  "weights": {"抓地力": 20, "包覆锁定": 15, "保护性": 10, "抗扭支撑": 25,
              "避震性": 10, "弹性回弹": 15, "透气性": 5, "防水性": 0},
  "bars": [                                  # 可选：加权总分对比
    {"name": "型号A", "value": 76.4},
    {"name": "型号B", "value": 68.0}
  ],
  "prices": [                                # 可选：价格区间
    {"name": "型号A", "low": 420, "high": 560, "currency": "¥"},
    {"name": "型号B", "low": 300, "high": 380, "currency": "¥"}
  ]
}

设计约束：
- 只用 Python 标准库（math / json / sys / xml.sax.saxutils）
- 输出纯静态 SVG，无 JS、无外链字体、无 CDN
- 权重为 0 的维度在雷达图上标灰并加"(不计分)"标记，不静默隐藏
"""

import json
import math
import sys
from xml.sax.saxutils import escape

# ---------- 配色（浅色主题，确保打印与浅色背景下可读） ----------
SERIES_COLORS = [
    ("#2563eb", "rgba(37,99,235,0.16)"),    # 蓝
    ("#dc2626", "rgba(220,38,38,0.14)"),    # 红
    ("#059669", "rgba(5,150,105,0.14)"),    # 绿
    ("#d97706", "rgba(217,119,6,0.14)"),    # 橙
    ("#7c3aed", "rgba(124,58,237,0.14)"),   # 紫
]
INK = "#1f2937"
MUTED = "#6b7280"
GRID = "#d1d5db"
GRID_SOFT = "#e5e7eb"
ZERO_W = "#9ca3af"
FONT = ("-apple-system,BlinkMacSystemFont,'Segoe UI','Microsoft YaHei',"
        "'PingFang SC','Hiragino Sans GB',sans-serif")

DEFAULT_DIMS = ["抓地力", "包覆锁定", "保护性", "抗扭支撑",
                "避震性", "弹性回弹", "透气性", "防水性"]
MAX_SCORE = 5


def esc(t):
    return escape(str(t), {'"': "&quot;"})


def txt(x, y, s, size=12, fill=INK, anchor="start", weight="normal", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" '
            f'font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}"{extra}>{esc(s)}</text>')


# ---------------------------------------------------------------- 雷达图
def radar(series, dims, weights, cx, cy, radius):
    """八维雷达图。dims 为维度顺序，weights 用于标注权重与灰显 0 权重维度。"""
    n = len(dims)
    out = [f'<g class="radar">']
    # 角度：从正上方开始，顺时针
    angs = [(-math.pi / 2) + (2 * math.pi * i / n) for i in range(n)]

    def pt(i, frac):
        return (cx + radius * frac * math.cos(angs[i]),
                cy + radius * frac * math.sin(angs[i]))

    # 同心网格（5 环）
    for ring in range(1, MAX_SCORE + 1):
        frac = ring / MAX_SCORE
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, frac) for i in range(n)))
        is_out = ring == MAX_SCORE
        out.append(f'<polygon points="{pts}" fill="none" '
                   f'stroke="{GRID if is_out else GRID_SOFT}" '
                   f'stroke-width="{1.2 if is_out else 0.8}"/>')
    # 轴线 + 刻度
    for i in range(n):
        x, y = pt(i, 1.0)
        out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x:.1f}" y2="{y:.1f}" '
                   f'stroke="{GRID_SOFT}" stroke-width="0.8"/>')
    for ring in range(1, MAX_SCORE + 1):
        out.append(txt(cx + 4, cy - radius * ring / MAX_SCORE + 4,
                       str(ring), 9, MUTED))

    # 数据多边形
    for si, s in enumerate(series):
        stroke, fill = SERIES_COLORS[si % len(SERIES_COLORS)]
        sc = s.get("scores", {})
        pts = []
        for i, d in enumerate(dims):
            v = sc.get(d)
            v = 0 if v is None else max(0, min(MAX_SCORE, float(v)))
            pts.append(pt(i, v / MAX_SCORE))
        pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<polygon points="{pstr}" fill="{fill}" stroke="{stroke}" '
                   f'stroke-width="2" stroke-linejoin="round"/>')
        for x, y in pts:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{stroke}"/>')

    # 维度标签（含权重；权重 0 灰显并标注不计分）
    for i, d in enumerate(dims):
        lx, ly = pt(i, 1.20)
        w = weights.get(d) if weights else None
        zero = (w == 0)
        color = ZERO_W if zero else INK
        if lx > cx + 6:
            anchor = "start"
        elif lx < cx - 6:
            anchor = "end"
        else:
            anchor = "middle"
        out.append(txt(lx, ly, d, 12, color, anchor,
                       "normal" if zero else "600"))
        if w is not None:
            sub = "权重0·不计分" if zero else f"权重{w}"
            out.append(txt(lx, ly + 14, sub, 9.5, ZERO_W if zero else MUTED, anchor))
    out.append("</g>")
    return "\n".join(out)


# ------------------------------------------------------- 分组条形（加权总分）
def bars_chart(items, x, y, w, h, note=None):
    if not items:
        return ""
    out = ['<g class="bars">']
    vmax = max(100.0, max(float(i.get("value", 0)) for i in items))
    n = len(items)
    row_h = h / n
    bar_h = min(26.0, row_h * 0.52)
    label_w = 132.0
    track_x = x + label_w
    track_w = max(60.0, w - label_w - 56)

    # 参考刻度 0/25/50/75/100
    for tick in (0, 25, 50, 75, 100):
        tx = track_x + track_w * tick / vmax
        out.append(f'<line x1="{tx:.1f}" y1="{y:.1f}" x2="{tx:.1f}" '
                   f'y2="{y + h:.1f}" stroke="{GRID_SOFT}" stroke-width="0.8"/>')
        out.append(txt(tx, y + h + 14, str(tick), 9.5, MUTED, "middle"))

    for i, it in enumerate(items):
        stroke, _ = SERIES_COLORS[i % len(SERIES_COLORS)]
        v = float(it.get("value", 0))
        cy = y + row_h * i + row_h / 2
        out.append(txt(x, cy + 4, it.get("name", "-"), 11.5, INK, "start", "600"))
        out.append(f'<rect x="{track_x:.1f}" y="{cy - bar_h / 2:.1f}" '
                   f'width="{track_w:.1f}" height="{bar_h:.1f}" rx="3" '
                   f'fill="#f3f4f6"/>')
        bw = max(1.0, track_w * v / vmax)
        out.append(f'<rect x="{track_x:.1f}" y="{cy - bar_h / 2:.1f}" '
                   f'width="{bw:.1f}" height="{bar_h:.1f}" rx="3" '
                   f'fill="{stroke}" fill-opacity="0.85"/>')
        out.append(txt(track_x + bw + 8, cy + 4, f"{v:.1f}", 11.5, stroke,
                       "start", "700"))
    if note:
        out.append(txt(x, y + h + 32, note, 9.5, MUTED))
    out.append("</g>")
    return "\n".join(out)


# ----------------------------------------------------------- 价格区间条
def price_chart(items, x, y, w, h):
    if not items:
        return ""
    lo = min(float(i.get("low", 0)) for i in items)
    hi = max(float(i.get("high", 0)) for i in items)
    if hi <= lo:
        hi = lo + 100.0
    pad = (hi - lo) * 0.12 or 50.0
    lo, hi = max(0.0, lo - pad), hi + pad
    cur = items[0].get("currency", "¥")

    out = ['<g class="prices">']
    label_w = 132.0
    track_x = x + label_w
    track_w = max(60.0, w - label_w - 76)
    n = len(items)
    row_h = h / n

    for k in range(5):
        val = lo + (hi - lo) * k / 4
        tx = track_x + track_w * k / 4
        out.append(f'<line x1="{tx:.1f}" y1="{y:.1f}" x2="{tx:.1f}" '
                   f'y2="{y + h:.1f}" stroke="{GRID_SOFT}" stroke-width="0.8"/>')
        out.append(txt(tx, y + h + 14, f"{cur}{val:.0f}", 9.5, MUTED, "middle"))

    for i, it in enumerate(items):
        stroke, _ = SERIES_COLORS[i % len(SERIES_COLORS)]
        a, b = float(it.get("low", 0)), float(it.get("high", 0))
        cy = y + row_h * i + row_h / 2
        ax = track_x + track_w * (a - lo) / (hi - lo)
        bx = track_x + track_w * (b - lo) / (hi - lo)
        out.append(txt(x, cy + 4, it.get("name", "-"), 11.5, INK, "start", "600"))
        out.append(f'<line x1="{ax:.1f}" y1="{cy:.1f}" x2="{bx:.1f}" y2="{cy:.1f}" '
                   f'stroke="{stroke}" stroke-width="6" stroke-linecap="round" '
                   f'stroke-opacity="0.85"/>')
        for px in (ax, bx):
            out.append(f'<circle cx="{px:.1f}" cy="{cy:.1f}" r="4.5" '
                       f'fill="#ffffff" stroke="{stroke}" stroke-width="2"/>')
        out.append(txt(bx + 10, cy + 4, f"{cur}{a:.0f}–{cur}{b:.0f}", 11, stroke,
                       "start", "600"))
    out.append(txt(x, y + h + 32,
                   "价格为检索日区间，促销与配色差价常见，以实际页面为准", 9.5, MUTED))
    out.append("</g>")
    return "\n".join(out)


def legend(series, x, y):
    out = ['<g class="legend">']
    cx = x
    for i, s in enumerate(series):
        stroke, _ = SERIES_COLORS[i % len(SERIES_COLORS)]
        name = s.get("name", f"系列{i + 1}")
        out.append(f'<rect x="{cx:.1f}" y="{y - 9:.1f}" width="11" height="11" '
                   f'rx="2.5" fill="{stroke}"/>')
        out.append(txt(cx + 17, y, name, 11.5, INK))
        cx += 17 + max(58.0, len(name) * 12.2) + 16
    out.append("</g>")
    return "\n".join(out)


def build(data):
    title = data.get("title", "运动鞋性能分析")
    category = data.get("category", "")
    series = data.get("radar", []) or []
    weights = data.get("weights", {}) or {}
    bars = data.get("bars", []) or []
    prices = data.get("prices", []) or []

    # 维度顺序：优先 weights 的键序，其次首个系列，最后默认
    if weights:
        dims = list(weights.keys())
    elif series:
        dims = list(series[0].get("scores", {}).keys())
    else:
        dims = list(DEFAULT_DIMS)

    W = 680.0
    y = 0.0
    parts = []

    # 标题区
    y += 30
    parts.append(txt(24, y, title, 17, INK, "start", "700"))
    if category:
        y += 20
        parts.append(txt(24, y, f"品类：{category}　（评分 1–5，权重合计 100，"
                                f"总分不可跨品类比较）", 10.5, MUTED))
    y += 14

    # 雷达
    if series:
        y += 16
        parts.append(txt(24, y, "八维性能雷达", 13, INK, "start", "700"))
        y += 10
        radius = 132.0
        cy = y + radius + 34
        parts.append(radar(series, dims, weights, W / 2, cy, radius))
        y = cy + radius + 46
        parts.append(legend(series, 24, y))
        y += 16

    # 加权总分
    if bars:
        y += 26
        parts.append(txt(24, y, "加权总分对比（百分制）", 13, INK, "start", "700"))
        y += 16
        h = max(56.0, 40.0 * len(bars))
        parts.append(bars_chart(bars, 24, y, W - 48, h,
                                "总分已按品类权重加权；请同时查看雷达图确认单项短板"))
        y += h + 44

    # 价格
    if prices:
        y += 22
        parts.append(txt(24, y, "价格区间", 13, INK, "start", "700"))
        y += 16
        h = max(50.0, 38.0 * len(prices))
        parts.append(price_chart(prices, 24, y, W - 48, h))
        y += h + 44

    H = max(240.0, y + 16)
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" '
            f'height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}" '
            f'role="img" aria-label="{esc(title)}">')
    bg = f'<rect x="0" y="0" width="{W:.0f}" height="{H:.0f}" fill="#ffffff"/>'
    return "\n".join([head, bg] + parts + ["</svg>"])


DEMO = {
    "title": "羽毛球鞋横向对比（示例数据·自检用）",
    "category": "羽毛球鞋",
    "weights": {"抓地力": 20, "包覆锁定": 15, "保护性": 10, "抗扭支撑": 25,
                "避震性": 10, "弹性回弹": 15, "透气性": 5, "防水性": 0},
    "radar": [
        {"name": "型号 A", "scores": {"抓地力": 4, "包覆锁定": 4, "保护性": 3,
                                      "抗扭支撑": 5, "避震性": 3, "弹性回弹": 4,
                                      "透气性": 2, "防水性": 1}},
        {"name": "型号 B", "scores": {"抓地力": 5, "包覆锁定": 3, "保护性": 2,
                                      "抗扭支撑": 3, "避震性": 4, "弹性回弹": 3,
                                      "透气性": 4, "防水性": 1}},
    ],
    "bars": [{"name": "型号 A", "value": 78.0}, {"name": "型号 B", "value": 70.0}],
    "prices": [{"name": "型号 A", "low": 420, "high": 560, "currency": "¥"},
               {"name": "型号 B", "low": 300, "high": 380, "currency": "¥"}],
}


def main():
    args = [a for a in sys.argv[1:]]
    if "--demo" in args:
        data = DEMO
    elif args:
        with open(args[0], "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        raw = sys.stdin.read()
        if not raw.strip():
            sys.stderr.write("错误：未提供输入。用 --demo 自检，或从 stdin 传入 JSON。\n")
            return 2
        data = json.loads(raw)
    sys.stdout.write(build(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
