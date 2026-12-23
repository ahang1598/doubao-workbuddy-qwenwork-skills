"""色阶层：一个 seed → 11 档色阶（50–950），以及同亮度曲线的中性色阶。

模型全部从 Tailwind v4 的 26 个色阶统计（tailwind-v4.json）：
- 彩色（17 个）：每个色阶在「seed 所在档」的色相上做键，按色相插值出三张表——
  逐档亮度 L(i)、逐档彩度相对 seed 档的比值 r(i)、逐档色相偏移 dH(i)。
  黄色系越暗越往琥珀偏、蓝色越暗越偏紫这类规律都在 dH 表里。
- seed 放在亮度最接近的那一档（不强制 500），这一档原样输出 seed；
  其余档的亮度 = 插值曲线 + seed 与曲线的偏差 × 权重（离 seed 越远、越接近白 / 黑端，权重越小）。
- 彩度 = ½ × seed 彩度 × r(i) + ½ × seed 色域占比 × g(i) × 该处 sRGB 最大彩度（留一法验证两者各半最好）。
- 超出 sRGB 时保持 L、H，只降 C。
- 中性色阶：9 个灰阶（slate…taupe）的平均亮度曲线 + 平均彩度形状，彩度大小和色相由参数决定。
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .color import hue_diff, max_chroma, oklch, to_hex

STEPS = (50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950)
DATA = Path(__file__).resolve().parents[2] / 'assets/designer-tailwind-v4.json'
CHROMATIC = ('red', 'orange', 'amber', 'yellow', 'lime', 'green', 'emerald', 'teal', 'cyan', 'sky',
             'blue', 'indigo', 'violet', 'purple', 'fuchsia', 'pink', 'rose')
NEUTRALS = ('slate', 'gray', 'zinc', 'neutral', 'stone', 'mauve', 'olive', 'mist', 'taupe')
L_WHITE, L_BLACK = 1.0, 0.10       # 亮度偏差权重在这两端衰减到 0


@lru_cache(maxsize=None)
def tailwind():
    raw = json.loads(DATA.read_text(encoding='utf-8'))
    return {name: [tuple(raw[name][str(s)]) for s in STEPS] for name in raw}


# ── 彩色色阶 ─────────────────────────────────────────────────────────


@lru_cache(maxsize=None)
def _tables(k: int, exclude=()):
    """以第 k 档色相为键的表：[(键色相, L[11], r[11], dH[11], g[11])]，按键色相排序。

    r 是彩度相对第 k 档的比值；g 是「彩度占该处 sRGB 最大彩度的比例」相对第 k 档的比值。
    """
    tw = tailwind()
    rows = []
    for name in CHROMATIC:
        if name in exclude:
            continue
        sc = tw[name]
        lum_k, chr_k, hue_k = sc[k]
        fk = chr_k / max_chroma(lum_k, hue_k)
        rows.append((hue_k, [p[0] for p in sc], [p[1] / chr_k for p in sc], [hue_diff(hue_k, p[2]) for p in sc],
                     [p[1] / max_chroma(p[0], p[2]) / fk for p in sc]))
    rows.sort(key=lambda r: r[0])
    return tuple(rows)


def _interp(rows, hue_deg):
    """按色相在相邻两个色阶之间线性插值（环形）。返回 (L, r, dH, g) 四个 11 元列表。"""
    n = len(rows)
    for j in range(n):
        hue_low, hue_high = rows[j][0], rows[(j + 1) % n][0]
        span = (hue_high - hue_low) % 360
        off = (hue_deg - hue_low) % 360
        if off <= span:
            t = off / span if span else 0
            a, b = rows[j], rows[(j + 1) % n]
            return tuple([(1 - t) * x + t * y for x, y in zip(a[m], b[m])] for m in (1, 2, 3, 4))
    raise AssertionError


def _weights(lum_s, k, lum_0, lum_k):
    """亮度偏差在各档的权重：seed 档为 1，向白端（L=1）、黑端（L=0.1）线性衰减。"""
    w = []
    for i, lum_val in enumerate(lum_s):
        if i == k:
            w.append(1.0)
        elif i < k:
            w.append(max(0.0, (L_WHITE - lum_val) / max(L_WHITE - lum_k, 1e-6)))
        else:
            w.append(max(0.0, (lum_val - L_BLACK) / max(lum_k - L_BLACK, 1e-6)))
    return w


def place(seed_lch, exclude=()):
    """seed 落在哪一档：插值亮度曲线上和 seed 亮度最接近的那一档。"""
    lum_0, _, hue_0 = seed_lch
    best = None
    for k in range(len(STEPS)):
        lum_s = _interp(_tables(k, tuple(exclude)), hue_0)[0]
        d = abs(lum_s[k] - lum_0)
        if best is None or d < best[0]:
            best = (d, k)
    return best[1]


def scale_lch(seed_lch, *, vividness=1.0, exclude=(), step=None, hue_damp=1.0):
    """返回 (k, [(L, C, H)] × 11)。step 指定 seed 所在档（默认按亮度就近）。

    hue_damp：色相偏移的倍数。色阶输出用 1（忠实于 Tailwind）；角色层用 0.5，
    浅底、热度格不至于漂到别的色相（陶土的浅档漂成杏黄，DH07 手调稿只偏了一半）。
    """
    lum_0, chr_0, hue_0 = seed_lch
    k = STEPS.index(step) if step is not None else place(seed_lch, exclude)
    lum_s, rs, delta_hues, gs = _interp(_tables(k, tuple(exclude)), hue_0)
    w = _weights(lum_s, k, lum_0, lum_s[k])
    gamut_0 = chr_0 / max(max_chroma(lum_0, hue_0), 1e-6)       # seed 占色域的比例
    out = []
    for i in range(len(STEPS)):
        lum_val = lum_s[i] + (lum_0 - lum_s[k]) * w[i]
        hue_deg = (hue_0 + delta_hues[i] * hue_damp) % 360
        # 彩度两种估计各取一半：按 seed 彩度等比（低彩 seed 保持低彩），按色域占比（黄绿亮档、蓝紫暗档的色域形状）
        chr_val = 0.5 * chr_0 * rs[i] + 0.5 * gamut_0 * gs[i] * max_chroma(lum_val, hue_deg)
        out.append((lum_val, chr_val * (1 if i == k else vividness), hue_deg))
    out[k] = (lum_0, chr_0, hue_0)
    return k, out


def scale(seed: str, *, vividness: float = 1.0, exclude=(), step=None) -> dict:
    """seed hex → {50: hex, …, 950: hex}。seed 原样出现在亮度最接近的那一档。"""
    from .color import norm
    seed = norm(seed)
    k, lch = scale_lch(oklch(seed), vividness=vividness, exclude=exclude, step=step)
    out = {s: to_hex(*p) for s, p in zip(STEPS, lch)}
    out[STEPS[k]] = seed
    return out


def seed_step(seed: str) -> int:
    return STEPS[place(oklch(seed))]


# ── 连续取色：在色阶上按任意亮度取同色相的颜色（角色层用）─────────────────


class Ramp:
    """一条色阶的连续版本：at_L(L) 返回该亮度处的 (L, C, H)，彩度、色相按相邻档线性插值。"""

    def __init__(self, lch_steps):
        self.pts = sorted(lch_steps, key=lambda p: -p[0])     # 亮 → 暗

    def at_lum(self, lum_val):
        pts = self.pts
        if lum_val >= pts[0][0]:                         # 比 50 还亮：彩度向白端线性收到 0
            lum_0, chr_0, hue_0 = pts[0]
            t = (1 - lum_val) / max(1 - lum_0, 1e-6)
            return lum_val, chr_0 * max(0.0, min(1.0, t)), hue_0
        if lum_val <= pts[-1][0]:                        # 比 950 还暗：彩度向黑端线性收
            lum_1, chr_1, hue_1 = pts[-1]
            t = lum_val / max(lum_1, 1e-6)
            return lum_val, chr_1 * max(0.0, min(1.0, t)), hue_1
        for a, b in zip(pts, pts[1:]):
            if b[0] <= lum_val <= a[0]:
                t = (a[0] - lum_val) / max(a[0] - b[0], 1e-9)
                return lum_val, a[1] + (b[1] - a[1]) * t, (a[2] + hue_diff(a[2], b[2]) * t) % 360
        raise AssertionError

    def hex(self, lum_val, chroma_mul=1.0):
        lum_val, chr_val, hue_deg = self.at_lum(lum_val)
        return to_hex(lum_val, chr_val * chroma_mul, hue_deg)


# ── 中性色阶 ─────────────────────────────────────────────────────────

NEUTRAL_LEVEL = {'pure': 0.0, 'subtle': 0.020, 'tinted': 0.040}   # 500 档彩度（再乘主色彩度系数）


@lru_cache(maxsize=None)
def neutral_curves(exclude=()):
    """灰阶的平均亮度曲线和平均彩度形状（形状以 500 档为 1）。"""
    tw = tailwind()
    names = [n for n in NEUTRALS if n not in exclude]
    lum_s = [sum(tw[n][i][0] for n in names) / len(names) for i in range(len(STEPS))]
    shaped = [n for n in names if tw[n][5][1] > 0.005]
    shape = [sum(tw[n][i][1] / tw[n][5][1] for n in shaped) / len(shaped) for i in range(len(STEPS))]
    return lum_s, shape


def neutral_lch(hue, c500, *, exclude=(), seed_lch=None):
    """中性色阶 11 档 (L, C, H)。给了 seed_lch 就把它放到亮度最近的档并据此定彩度。"""
    lum_s, shape = neutral_curves(tuple(exclude))
    if seed_lch is None:
        return [(lum_val, c500 * s, hue) for lum_val, s in zip(lum_s, shape)]
    lum_0, chr_0, hue_0 = seed_lch
    k = min(range(len(STEPS)), key=lambda i: abs(lum_s[i] - lum_0))
    c500 = chr_0 / max(shape[k], 1e-6)
    w = _weights(lum_s, k, lum_0, lum_s[k])
    out = [(lum_s[i] + (lum_0 - lum_s[k]) * w[i], c500 * shape[i], hue_0) for i in range(len(STEPS))]
    out[k] = seed_lch
    return out


def neutral_scale(primary=None, neutral='subtle', *, exclude=()) -> dict:
    """中性色阶。neutral：pure / subtle / tinted，或一个中性 seed hex；色相跟主色。"""
    if neutral in NEUTRAL_LEVEL:
        hue_deg, c = 0.0, 0.0
        if primary:
            _, chr_p, hue_deg = oklch(primary)
            c = NEUTRAL_LEVEL[neutral] * min(1.0, chr_p / 0.12)
        lch = neutral_lch(hue_deg, c, exclude=exclude)
    else:
        lch = neutral_lch(0, 0, exclude=exclude, seed_lch=oklch(neutral))
    return {s: to_hex(*p) for s, p in zip(STEPS, lch)}
