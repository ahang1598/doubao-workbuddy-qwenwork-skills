"""色彩基础：sRGB ↔ OKLCH、超色域降彩度、WCAG 对比度、OKLab 色差、色弱模拟。

只用标准库。hex 一律是 6 位大写、不带 #。
"""
from __future__ import annotations

import math

# ── sRGB 传递函数 ─────────────────────────────────────────────────────


def _lin(c: float) -> float:
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gam(c: float) -> float:
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def norm(h: str) -> str:
    h = h.strip().lstrip('#').upper()
    if len(h) == 3:
        h = ''.join(ch * 2 for ch in h)
    if len(h) != 6 or any(ch not in '0123456789ABCDEF' for ch in h):
        raise ValueError(f'不是 6 位 hex 颜色：{h!r}')
    return h


def hex_to_rgb(h: str):
    h = norm(h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb) -> str:
    return '%02X%02X%02X' % tuple(max(0, min(255, round(x))) for x in rgb)


# ── OKLab / OKLCH ────────────────────────────────────────────────────


def lin_to_oklab(r, g, b):
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(x) ** (1 / 3), x) for x in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklab(h: str):
    return lin_to_oklab(*(_lin(x) for x in hex_to_rgb(h)))


def oklch(h: str):
    lum_val, a, b = oklab(h)
    return lum_val, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def _oklch_to_lin(lum_val, chr_val, hue_deg):
    a, b = chr_val * math.cos(math.radians(hue_deg)), chr_val * math.sin(math.radians(hue_deg))
    l = (lum_val + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (lum_val - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (lum_val - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def in_gamut(lum_val, chr_val, hue_deg, eps=1e-4) -> bool:
    return all(-eps <= x <= 1 + eps for x in _oklch_to_lin(lum_val, chr_val, hue_deg))


def max_chroma(lum_val, hue_deg) -> float:
    """该亮度、色相下 sRGB 能表示的最大彩度。"""
    if lum_val <= 0 or lum_val >= 1:
        return 0.0
    lo, hi = 0.0, 0.4
    for _ in range(24):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if in_gamut(lum_val, mid, hue_deg) else (lo, mid)
    return lo


def to_hex(lum_val, chr_val, hue_deg) -> str:
    """OKLCH → hex。超出 sRGB 时保持 L、H，二分降低 C。"""
    lum_val = min(max(lum_val, 0.0), 1.0)
    chr_val = max(chr_val, 0.0)
    if not in_gamut(lum_val, chr_val, hue_deg):
        chr_val = max_chroma(lum_val, hue_deg)
    return rgb_to_hex(min(max(_gam(x), 0), 1) * 255 for x in _oklch_to_lin(lum_val, chr_val, hue_deg))


# ── 对比度、色差 ──────────────────────────────────────────────────────


def lum(h: str) -> float:
    r, g, b = (_lin(x) for x in hex_to_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def _distance(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def de(a: str, b: str) -> float:
    """OKLab 欧氏色差（0.02 左右肉眼刚能分辨）。"""
    return _distance(oklab(a), oklab(b))


def de_lch(p, q) -> float:
    """两组 OKLCH 之间的 OKLab 色差（不经过 sRGB）。"""
    def ab(lum_val, chr_val, hue_deg):
        return lum_val, chr_val * math.cos(math.radians(hue_deg)), chr_val * math.sin(math.radians(hue_deg))
    return _distance(ab(*p), ab(*q))


def hue_diff(a: float, b: float) -> float:
    """b - a，取 (-180, 180]。"""
    d = (b - a) % 360
    return d - 360 if d > 180 else d


# ── 色弱模拟：Machado, Oliveira & Fernandes 2009，严重度 1.0，线性 RGB 上作用 ─────
MACHADO = {
    'protan': ((0.152286, 1.052583, -0.204868),
               (0.114503, 0.786281, 0.099216),
               (-0.003882, -0.048116, 1.051998)),
    'deutan': ((0.367322, 0.860646, -0.227968),
               (0.280085, 0.672501, 0.047413),
               (-0.011820, 0.042940, 0.968881)),
    'tritan': ((1.255528, -0.076749, -0.178779),
               (-0.078411, 0.930809, 0.147602),
               (0.004733, 0.691367, 0.303900)),
}


def simulate(h: str, kind: str) -> str:
    m = MACHADO[kind]
    rgb = [_lin(x) for x in hex_to_rgb(h)]
    out = [sum(m[i][j] * rgb[j] for j in range(3)) for i in range(3)]
    return rgb_to_hex(min(max(_gam(min(max(x, 0), 1)), 0), 1) * 255 for x in out)


def de_cvd(a: str, b: str, kind: str) -> float:
    return de(simulate(a, kind), simulate(b, kind))
