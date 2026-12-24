# -*- coding: utf-8 -*-
"""SVG 基元与数值格式化。

约定：
- 所有坐标先算好再进来，这里不做布局；
- rect 允许负宽高，内部换算成左上角，避免柱状图出现负高度被钳成 0；
- 文本一律转义，数值一律先过 fmt，禁止把 None / NaN 写进属性。
"""
import math

from .theme import LINE, SLATE, SW_GRID


def esc(value):
    return (str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def fmt(value, digits=2):
    """常规数值：整数不带小数点，小数最多 digits 位并去尾零。"""
    if isinstance(value, str):
        return value
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)
    if not math.isfinite(v):
        return "—"
    if abs(v - round(v)) < 1e-9:
        return f"{int(round(v)):,}"
    s = f"{v:,.{digits}f}".rstrip("0").rstrip(".")
    return s


def fmt_axis(value):
    """坐标轴标签：大数用万/亿，小数保留必要位数。"""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)
    if not math.isfinite(v):
        return "—"
    sign = "-" if v < 0 else ""
    a = abs(v)
    if a >= 1e8:
        return f"{sign}{a / 1e8:.2f}".rstrip("0").rstrip(".") + "亿"
    if a >= 1e4:
        return f"{sign}{a / 1e4:.2f}".rstrip("0").rstrip(".") + "万"
    if a >= 100:
        return f"{sign}{a:,.0f}"
    if a >= 1:
        return f"{sign}{a:.2f}".rstrip("0").rstrip(".")
    if a == 0:
        return "0"
    return f"{sign}{a:.3g}"


def txt(x, y, s, size=11, fill=SLATE, anchor="middle", weight="400", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}"{extra}>{esc(s)}</text>')


def rect(x, y, w, h, fill, rx=0, stroke="none", sw=0, extra=""):
    if w < 0:
        x, w = x + w, -w
    if h < 0:
        y, h = y + h, -h
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke != "none" and sw else ""
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'fill="{fill}" rx="{rx}"{st}{extra}/>')


def line(x1, y1, x2, y2, stroke=LINE, sw=SW_GRID, dash="", extra=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{sw}"{d}{extra}/>')


def circle(cx, cy, r, fill, stroke="none", sw=0, extra=""):
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke != "none" and sw else ""
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}"{st}{extra}/>'


def path(d, fill="none", stroke="none", sw=0, dash="", extra=""):
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke != "none" and sw else ""
    da = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{d}" fill="{fill}"{st}{da}{extra}/>'


def svg(width, height, inner, label="", viewbox=None):
    aria = f' role="img" aria-label="{esc(label)}"' if label else ' role="img"'
    vb = viewbox if viewbox else f"0 0 {width} {height}"
    return (f'<svg viewBox="{vb}" width="{width}" height="{height}" '
            f'preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg"{aria}>'
            f"{inner}</svg>")


def nice_ticks(lo, hi, target=5):
    """返回覆盖 [lo, hi] 的整齐刻度，步长取 1/2/2.5/5/10 × 10^k。"""
    if not math.isfinite(lo) or not math.isfinite(hi):
        return [0.0, 1.0], 1.0
    if hi <= lo:
        hi = lo + (abs(lo) * 0.1 or 1.0)
    span = hi - lo
    raw = span / max(target, 2)
    mag = 10 ** math.floor(math.log10(raw))
    step = mag * 10
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            step = m * mag
            break
    start = math.ceil(lo / step - 1e-9) * step
    end = math.floor(hi / step + 1e-9) * step
    ticks = []
    v = start
    while v <= end + step * 1e-6:
        ticks.append(round(v, 10))
        v += step
    if not ticks:
        ticks = [lo, hi]
    return ticks, step


def text_width(s, size=11):
    """粗略估宽：中文按 1 个字号，西文按 0.56 个字号。"""
    w = 0.0
    for ch in str(s):
        w += size if ord(ch) > 127 else size * 0.56
    return w


def legend(items, x, y, size=10, gap=26):
    """横向图例，items = [(label, color), ...]。"""
    out, cx = [], x
    for name, col in items:
        out.append(rect(cx, y - 8, 10, 10, col, 1))
        out.append(txt(cx + 15, y, name, size=size, fill=SLATE, anchor="start"))
        cx += gap + text_width(name, size)
    return "".join(out)
