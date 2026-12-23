"""角色层：主色（+ 第二、第三色）→ 表格用的整套语义角色，附守护报告。

角色的来源（参考 Radix 的档位用途：1–2 背景、3–5 组件底、6–8 描边、9–10 实色、11–12 文字）：
- 版面：中性色阶上按固定亮度取（亮度来自 DH07 两套手调稿，正好对应 Tailwind gray 的 100/200/600/900 用法），
  色相沿主色色阶的色相走（浅端偏暖、暗端偏冷这类 Tailwind 色相漂移一并继承），彩度按角色给系数。
- 强调：accent 就是主色本身；只有实色上的字过不了对比度时才微调亮度（brand 保留原色）。
- 数据：sequential / diverging 在色阶上按「相邻色差相等」取亮度；categorical 在 Tailwind 各色相的 500 档
  （深色模式 400 档）里贪心挑最分得开的，色差同时看正常视觉和红绿色弱模拟。
- 状态：四个语义色先向主色色相拉（Material 的 harmonize，≤ 15°，且不出语义色相带），再各自生成色阶取档。
"""
from __future__ import annotations

import math

from .color import contrast, de, de_cvd, hue_diff, max_chroma, norm, oklch, to_hex
from .scale import (CHROMATIC, NEUTRAL_LEVEL, STEPS, Ramp, _interp, _tables, neutral_curves, scale_lch,
                    tailwind)

TEXT_MIN = {'AA': 4.5, 'AAA': 7.0}
ACCENT_TEXT = {'light': 5.5, 'dark': 8.0}       # 强调文字留余量（DH07 手调稿：浅 5.4–5.9，深 8.5–9.3）
STRONG_TEXT = 6.5                               # 色块上的「强」文字（on-accent-subtle、热度格上的字；DH07 手调 6.6–7.0）
SEQ_EMPTY_DE = 0.045                            # sequential 第一档与「空」的 OKLab 色差下限
SEQ_STEP_DE = 0.040                             # sequential 相邻档色差下限
CAT_DE = 0.070                                  # categorical 两两色差下限（正常视觉；约 3.5 个 JND）
CAT_CVD_DE = 0.030                              # categorical 前 5 色在色弱模拟下的两两色差下限
DIV_CVD_DE = 0.10                               # diverging 两端在 deutan / protan 模拟下的色差下限

# 中性角色：(亮度, 彩度系数)。彩度 = 中性彩度 × 系数；系数从 DH07 手调稿反推（深色模式的灰要更「有色」）。
NEUTRAL_ROLES = {
    'light': {
        'canvas': (.971, .25), 'surface': (1.0, 0), 'surface-2': (.981, .18), 'surface-sunken': (.954, .45),
        'fill': (.942, .42), 'border': (.915, .55), 'border-strong': (.860, .65),
        'text': (.216, .30), 'text-2': (.444, .50), 'text-3': (.536, .65),
    },
    'dark': {
        'canvas': (.178, .65), 'surface': (.223, .90), 'surface-2': (.241, .98), 'surface-sunken': (.287, 1.4),
        'fill': (.261, 1.05), 'border': (.306, 1.2), 'border-strong': (.380, 1.25),
        'text': (.931, .42), 'text-2': (.746, 1.05), 'text-3': (.662, 1.25),
    },
}
NEUTRAL_C = 0.020                               # subtle 的中性彩度基准（再乘 neutral 档位、主色彩度系数）

# 数据色的亮度端点（DH07 手调热度三档：浅 .934 → .814 → .546，深 .305 → .415 → .557）
SEQ_RANGE = {'light': (.935, .540), 'dark': (.300, .580)}
SEQ_POWER = {'light': 1.6, 'dark': 1.2}         # 亮度按 t^p 分布：浅色模式多给浅档分辨率（手调稿的中档偏浅）
SEQ_CHROMA = {'light': (.70, 1.0), 'dark': (.62, 1.0)}   # 彩度系数：最浅 / 最深一档（中间线性），浅档不发荧光
HUE_DAMP = 0.5                                  # 角色层色阶的色相偏移只取 Tailwind 的一半……


def hue_damp(hue_deg):
    """……黄色系（60–115°）除外：黄压暗不往琥珀偏就发橄榄绿（palette.py 验证过的经验），这一段保留全部偏移。"""
    return 1.0 if 60 <= hue_deg % 360 <= 115 else HUE_DAMP


DIV_END = {'light': .560, 'dark': .600}
DIV_MIN_C = .11                                 # diverging 端点最低彩度
SUBTLE_L = {'light': .910, 'dark': .360}        # accent-subtle（DH07「已约」格）
SUBTLE_CMAX = {'light': .085, 'dark': .14}      # 浅底彩度上限（亮黄、荧光绿的浅底不再刺眼）
STATUS_FRAC = .80                               # 状态色占色域的比例（Tailwind 平均约 .95，表格里偏刺眼）
STATUS_SUBTLE_L = {'light': .955, 'dark': .300}
CAT_STEP = {'light': 5, 'dark': 4}              # categorical 取 Tailwind 色相表的 500 / 400 档
ACHROMATIC = 0.03                               # 主色彩度低于此视为无彩
DEFAULT_DATA = '2563EB'                         # 无彩主色、又没给 secondary 时的数据色
CAT_CMAX = {'light': .19, 'dark': .165}         # categorical 彩度上限（防荧光；深底上同彩度显得更艳）
CAT_LBAND = {'light': (.52, .80), 'dark': (.60, .82)}

# 状态色：基准色相（OKLCH，取 Tailwind green-600 / amber-500 / red-600 / blue-600），以及语义色相带
STATUS = {
    'success': (152.0, (146, 166)),
    'warning': (70.0, (58, 72)),                # 上限 72°：低彩的黄就是卡其，warning 停在琥珀
    'danger': (25.0, (17, 30)),
    'info': (255.0, (235, 266)),
}
HARMONIZE_MAX = 15.0
STATUS_CMAX = .11                               # success / warning / info 的彩度上限（低于色彩预算的 .12，不抢主色）
DANGER_FRAC = .72                               # danger 占色域比例（唯一允许的高饱和状态色）
STATUS_SUBTLE = {'light': (.966, .55), 'dark': (.270, .45)}   # 状态浅底 (亮度, 彩度系数)：比 v1 更淡

# 大面积填充（KPI 主卡、按钮、色带）的舒适区间，按种子色相插值 Tailwind：
#   亮度上限 = 600 档 + .03（深色模式 = 500 档 + .05，且 ≤ .72）；亮度下限只防「沉进底色」（深色模式 .50）；
#   彩度上限 = 600 档 × .92（深色 × .95）。蓝紫这类高彩低亮的色本来就不刺眼，上限够宽；荧光绿、亮黄会被收进来。
FILL_ZONE = {
    'light': {'step': 6, 'L_lo': 0.0, 'L_up': .03, 'L_cap': 1.0, 'C_mul': .92},
    'dark': {'step': 5, 'L_lo': .50, 'L_up': .05, 'L_cap': .72, 'C_mul': .95},
}
FILL_C_STEP = 6

# categorical 配色方式
HARMONY = ('analogous', 'mono', 'contrast')
FAMILY_SPAN = 35.0                              # analogous：色相离主色（或 secondary）最多 ±35°
CAT_FBAND = {'light': (.38, .86), 'dark': (.42, .90)}    # 同色系系列的亮度带（宽 .48：4 个系列按 .12 间距总能排开）
CAT_DL = .10                                    # 同色系前 4 个系列两两亮度差下限（色弱下天然可分）
CAT_DE_TAIL = .05                               # 第 6 个起低于此色差只警告（建议并入「其他」）
CAT_CFACTOR = (1.0, .80, .74, .66, .60, .54, .50, .46)  # 彩度分层：主系列最饱和，越往后越灰
CAT_OFFSET4 = (0, 12, -12, 22)                  # 前 4 个系列的色相偏移（×方向），亮度已拉开，色相只轻推
NEG_C = .08                                     # diverging 负端彩度上限（暖灰 / 冷灰）
NEG_HUES = list(range(24, 73, 3)) + list(range(222, 292, 3))
BUDGET_C = .12                                  # 色彩预算：彩度 > .12 算高饱和
BUDGET_N = 2                                    # 高饱和色相族 ≤ 2（主色族 + danger）


# ── 黄色族（琥珀、柠檬黄、芥末黄）──────────────────────────────────────
# 黄色压暗时色相不往琥珀转就进橄榄，降饱和就成卡其：蓝紫青降饱和是「石板色」，黄降饱和是「土」。
# 所以饱和的黄（色相 65–118°、种子占色域 ≥ .5）走单独的规则：色相不超过 Tailwind yellow 在同亮度的色相，
# 彩度守住色域的 88%，图表靠亮度 + 往琥珀、橙转色相区分，不做彩度分层。米色、卡其这类低彩品牌不受影响。
YELLOW_HUES = (65.0, 118.0)
YELLOW_MIN_FRAC = .50
WARM_FRAC = .88                                  # 黄色族彩度下限（占色域）
WARM_TOP_L = .97                                 # 黄色族规则管到这么亮（Tailwind 的浅黄到 .98 仍占色域 .9 以上，降饱和就成米色）
MUD_H_TOL = 6.0                                  # 守护：比干净黄的色相上限再高 6° 算橄榄
MUD_FRAC = .70                                   # 守护：黄色相带里占色域低于 .70 算发灰发土
FILL_YELLOW_H = 72.0                             # 黄色大面积填充收到琥珀金（不停在芥末）
CAT_FBAND_WARM = {'light': (.48, .94), 'dark': (.48, .92)}   # 黄色族系列的亮度带：多用浅档、中档


def clean_hmax(lum_val):
    """干净黄在亮度 L 处的色相上限：Tailwind yellow 各档 (L, H) 线性插值（暗处 54–66°，亮处 98–102°）。"""
    tw = tailwind()['yellow']
    pts = sorted((tw[k][0], tw[k][2]) for k in range(11))
    if lum_val <= pts[0][0]:
        return pts[0][1]
    for (lum_low, hue_low), (lum_high, hue_high) in zip(pts, pts[1:]):
        if lum_low <= lum_val <= lum_high:
            return hue_low + (hue_high - hue_low) * (lum_val - lum_low) / max(lum_high - lum_low, 1e-9)
    return pts[-1][1]


def saturated(lch):
    """饱和品牌：占色域 ≥ .5 且彩度 ≥ .10。低彩棕、米色这类的卡其是品牌本身，不按「土」处理。"""
    lum_val, chr_val, hue_deg = lch
    return chr_val >= .10 and chr_val >= max(max_chroma(lum_val, hue_deg), 1e-6) * YELLOW_MIN_FRAC


def is_yellow(lch):
    lum_val, chr_val, hue_deg = lch
    return YELLOW_HUES[0] <= hue_deg % 360 <= YELLOW_HUES[1] and chr_val >= max(max_chroma(lum_val, hue_deg), 1e-6) * YELLOW_MIN_FRAC


def mud(lum_val, chr_val, hue_deg):
    """「土」的口径：黄色相带（40–118°）里 L .20–.95、C ≥ .025 的颜色，色相高过干净黄上限 + 6° 是橄榄；
    色相 ≥ 75° 且 L < .92 时占色域 < .70 是卡其 / 土黄 / 米色。返回原因或 None。"""
    hue_deg %= 360
    if chr_val < .025 or not 40 <= hue_deg <= YELLOW_HUES[1] or not .2 <= lum_val < .95:
        return None                                  # 灰不算土（中性色本来就跟主色色相）
    if hue_deg > clean_hmax(lum_val) + MUD_H_TOL:
        return f'橄榄（L {lum_val:.2f} 色相 {hue_deg:.0f}° > {clean_hmax(lum_val) + MUD_H_TOL:.0f}°）'
    if hue_deg >= 75 and lum_val < .92 and chr_val < MUD_FRAC * max_chroma(lum_val, hue_deg):
        return f'土黄（L {lum_val:.2f} 色相 {hue_deg:.0f}° 占色域 {chr_val / max(max_chroma(lum_val, hue_deg), 1e-6):.2f} < {MUD_FRAC}）'
    return None


class WarmRamp(Ramp):
    """黄色族色阶：比 WARM_TOP_L 暗的档，色相压到干净黄上限以下（往琥珀、焦糖转），彩度守住色域的 88%。"""

    def __init__(self, base: Ramp):
        self.base = base
        self.pts = base.pts

    def at_lum(self, lum_val):
        lum_val, chr_val, hue_deg = self.base.at_lum(lum_val)
        if .2 <= lum_val < WARM_TOP_L:
            hue_deg = min(hue_deg, clean_hmax(lum_val))
            chr_val = max(chr_val, WARM_FRAC * max_chroma(lum_val, hue_deg))
        return lum_val, chr_val, hue_deg

    def floor(self, lum_val, chr_val, hue_deg, vividness=1.0):
        """乘过彩度系数（vividness、sequential 浅档系数）之后再托一次底；vividness 低时底也略低。"""
        if not .2 <= lum_val < WARM_TOP_L:
            return chr_val
        f = WARM_FRAC * (.75 + .25 * min(vividness, 1.0))
        return max(chr_val, min(f * max_chroma(lum_val, hue_deg), max_chroma(lum_val, hue_deg)))


def fit_on_ramp(ramp, lum_val, bgs, target, darker, limit=200):
    """沿色阶（而不是只沿亮度轴）找对比度达标的字色：黄色族压暗时色相跟着往琥珀转，不会停在橄榄上。"""
    step = -0.005 if darker else 0.005
    for _ in range(limit):
        h = to_hex(*ramp.at_lum(lum_val))
        if min(contrast(h, b) for b in bgs) >= target:
            return h
        lum_val += step
        if not 0 <= lum_val <= 1:
            break
    return '000000' if darker else 'FFFFFF'


def warm_floor(ramp, lum_val, chr_val, hue_deg, vividness=1.0):
    return ramp.floor(lum_val, chr_val, hue_deg, vividness) if isinstance(ramp, WarmRamp) else chr_val


def tw_at(hue_deg, k):
    """Tailwind 17 个彩色色阶第 k 档的 (L, C)，按各色阶在该档的色相做环形线性插值。"""
    tw = tailwind()
    pts = sorted((tw[n][k][2] % 360, tw[n][k][0], tw[n][k][1]) for n in CHROMATIC)
    hue_deg %= 360
    for (hue_low, lum_low, col_0), (hue_high, lum_high, col_1) in zip(pts, pts[1:] + [(pts[0][0] + 360, pts[0][1], pts[0][2])]):
        hh = hue_deg if hue_deg >= hue_low else hue_deg + 360
        if hue_low <= hh <= hue_high:
            t = (hh - hue_low) / max(hue_high - hue_low, 1e-9)
            return lum_low + (lum_high - lum_low) * t, col_0 + (col_1 - col_0) * t
    return pts[0][1], pts[0][2]


# ── 取色工具 ──────────────────────────────────────────────────────────


def lch_hex(lum_val, chr_val, hue_deg):
    return to_hex(lum_val, chr_val, hue_deg)


def hue_ramp(hue_deg, step_k=5, chroma_frac=None, exclude=()):
    """按色相直接生成一条 Tailwind 式色阶（不需要 seed hex）：用插值表在第 k 档的亮度和色域占比当 seed。"""
    lum_s, _, _, gs = _interp(_tables(step_k, tuple(exclude)), hue_deg)
    tw = tailwind()
    if chroma_frac is None:      # 各色相 Tailwind 原值在第 k 档的平均色域占比
        fr = [tw[n][step_k][1] / max_chroma(tw[n][step_k][0], tw[n][step_k][2]) for n in CHROMATIC]
        chroma_frac = min(1.0, sum(fr) / len(fr))
    lum_val = lum_s[step_k]
    seed = (lum_val, chroma_frac * max_chroma(lum_val, hue_deg), hue_deg)
    return scale_lch(seed, step=STEPS[step_k], hue_damp=hue_damp(hue_deg))[1]


def fit_lum(lum_val, chr_val, hue_deg, bgs, target, darker, limit=200):
    """沿亮度轴移动（保持色相，彩度随色域收），直到对所有 bgs 的对比度都 ≥ target。"""
    step = -0.005 if darker else 0.005
    for _ in range(limit):
        h = to_hex(lum_val, chr_val, hue_deg)
        if min(contrast(h, b) for b in bgs) >= target:
            return h
        lum_val += step
        if not 0 <= lum_val <= 1:
            break
    return '000000' if darker else 'FFFFFF'


def text_on(bg, hue_deg, target, chr_val=None):
    """色块上的文字：同色相的深字或浅字，取能达标且更「顺眼」的一边。"""
    lum_b = oklch(bg)[0]
    chr_d = .10 if chr_val is None else chr_val
    dark = fit_lum(min(lum_b - .25, .45), chr_d, hue_deg, [bg], target, darker=True)
    light = fit_lum(max(lum_b + .30, .99), .008, hue_deg, [bg], target, darker=False)
    ok_d, ok_l = contrast(dark, bg) >= target, contrast(light, bg) >= target
    if ok_l and (lum_b < .72 or not ok_d):
        return light
    if ok_d:
        return dark
    return light if contrast(light, bg) > contrast(dark, bg) else dark


def fill_with_text(lum_val, chr_val, hue_deg, target, prefer_light_below=.72, max_shift=.10, free_shift=.03, dark_chr=None):
    """一块要放字的实色：先试浅字；浅字要把底压暗 ≤ free_shift 就压；否则深字直接能用就用深字（底色不动）；
    再不行才把底压暗到 max_shift。返回 (底色, 字色, 底色亮度移动量)。

    中等亮度的高亮色（亮绿、亮青、飞书蓝）做填充时靠这一步：飞书蓝压暗 0.015 配白字，亮绿配深绿字。
    """
    bg = to_hex(lum_val, chr_val, hue_deg)
    light_at = None
    if lum_val < prefer_light_below:
        for i in range(int(max_shift / .005) + 1):
            b = to_hex(lum_val - i * .005, chr_val, hue_deg)
            fg = text_on(b, hue_deg, target, chr_val=dark_chr)
            if contrast(fg, b) >= target and oklch(fg)[0] > oklch(b)[0]:
                light_at = (b, fg, -i * .005)
                break
    if light_at and -light_at[2] <= free_shift + 1e-9:
        return light_at
    fg = text_on(bg, hue_deg, target, chr_val=dark_chr)
    if contrast(fg, bg) >= target:
        return bg, fg, 0.0
    if light_at:
        return light_at
    for i in range(1, 60):                         # 深浅字都不够：往远离字色的方向推底色
        dark_fg = oklch(fg)[0] < lum_val
        b = to_hex(lum_val + (i * .005 if dark_fg else -i * .005), chr_val, hue_deg)
        fg = text_on(b, hue_deg, target)
        if contrast(fg, b) >= target:
            return b, fg, (i if dark_fg else -i) * .005
    return bg, fg, 0.0


def even_de_positions(ramp, lum_0, lum_1, n, chroma_mul=1.0, samples=240):
    """在 ramp 上从 L0 到 L1 取 n 个亮度，使相邻两档 OKLab 色差相等。"""
    if n == 1:
        return [lum_1]
    lum_s = [lum_0 + (lum_1 - lum_0) * i / samples for i in range(samples + 1)]
    cols = [ramp.at_lum(lum_val) for lum_val in lum_s]
    cols = [(lum_val, min(chr_val * chroma_mul, max_chroma(lum_val, hue_deg)), hue_deg) for lum_val, chr_val, hue_deg in cols]
    from .color import de_lch
    acc = [0.0]
    for a, b in zip(cols, cols[1:]):
        acc.append(acc[-1] + de_lch(a, b))
    out = []
    for i in range(n):
        target = acc[-1] * i / (n - 1)
        j = min(range(len(acc)), key=lambda x: abs(acc[x] - target))
        out.append(lum_s[j])
    return out


# ── 主题 ─────────────────────────────────────────────────────────────


class Theme:
    """theme() 的返回值。像字典一样按角色名取 hex；sequential / diverging / categorical 是方法。"""

    def __init__(self, primary, secondary=None, tertiary=None, neutral='subtle', mode='light',
                 vividness=1.0, contrast='AA', overrides=None, negative=None, harmony='analogous'):
        if mode not in ('light', 'dark'):
            raise ValueError('mode 只能是 light / dark')
        if harmony not in HARMONY:
            raise ValueError(f'harmony 只能是 {" / ".join(HARMONY)}')
        self.harmony = harmony
        if contrast not in TEXT_MIN:
            raise ValueError('contrast 只能是 AA / AAA')
        self.primary = norm(primary)
        self.secondary = norm(secondary) if secondary else None
        self.tertiary = norm(tertiary) if tertiary else None
        self.neutral, self.mode, self.vividness, self.level = neutral, mode, float(vividness), contrast
        self.negative = norm(negative) if negative else None
        self.min_text = TEXT_MIN[contrast]
        self.overrides = {k: norm(v) for k, v in (overrides or {}).items()}
        self.notes: list[str] = []
        self.p_lch = oklch(self.primary)
        k, lch = scale_lch(self.p_lch)
        self.p_step = STEPS[k]
        self.ramp = self.ramp_of(self.p_lch)          # 角色取色用的连续色阶（饱和的黄走 WarmRamp）
        # 数据色的种子：主色无彩（黑、白、灰）时，热度、正负差异、图表第一色、数据条改用 secondary，没有就用默认蓝
        if self.p_lch[1] >= ACHROMATIC:
            self.data_seed = self.primary
        else:
            self.data_seed = self.secondary or getattr(self, 'default_data', DEFAULT_DATA)
            self.notes.append(f'主色无彩（彩度 {self.p_lch[1]:.3f}），数据色改用 #{self.data_seed}')
        self.d_lch = oklch(self.data_seed)
        self.data_ramp = self.ramp_of(self.d_lch)
        self.scales = {'primary': dict(zip(STEPS, (to_hex(*p) for p in lch)))}
        self.scales['primary'][self.p_step] = self.primary
        if self.secondary:
            self.scales['secondary'] = self._scale_of(self.secondary)
        if self.tertiary:
            self.scales['tertiary'] = self._scale_of(self.tertiary)
        self.roles: dict[str, str] = {}
        self._neutral()
        self._accent()
        self._status()
        self._highlight()
        self._seq_cache, self._div_cache, self._cat_cache = {}, {}, {}
        for key_tmp, v in self.overrides.items():
            if key_tmp not in self.roles:
                raise KeyError(f'overrides 里的角色不存在：{key_tmp}')
            self.roles[key_tmp] = v
        self.notes += [f'{key_tmp} 被 overrides 钉为 #{v}' for key_tmp, v in self.overrides.items()]

    # ── 字典接口 ──
    def __getitem__(self, k):
        return self.roles[k]

    def __contains__(self, k):
        return k in self.roles

    def keys(self):
        return self.roles.keys()

    @staticmethod
    def ramp_of(lch):
        r = Ramp(scale_lch(lch, hue_damp=hue_damp(lch[2]))[1])
        return WarmRamp(r) if is_yellow(lch) else r

    def _scale_of(self, seed):
        k, lch = scale_lch(oklch(seed))
        s = dict(zip(STEPS, (to_hex(*p) for p in lch)))
        s[STEPS[k]] = seed
        return s

    def _viv(self, chr_val):
        return chr_val * self.vividness

    # ── 版面 ──
    def _neutral(self):
        lum_p, chr_p, hue_p = self.p_lch
        nv = self.neutral
        if nv in NEUTRAL_LEVEL:
            base = NEUTRAL_C * (NEUTRAL_LEVEL[nv] / NEUTRAL_LEVEL['subtle']) * min(1.0, chr_p / 0.12)

            def hue_of(lum_val):
                return self.ramp.at_lum(lum_val)[2]
        else:                                   # 直接给了中性 seed：用它的色相和彩度（按中性彩度形状反推 500 档）
            nl = oklch(nv)
            lum_s, shape = neutral_curves(())
            kk = min(range(len(STEPS)), key=lambda i: abs(lum_s[i] - nl[0]))
            base = nl[1] / max(shape[kk], 1e-6) * 0.8

            def hue_of(_lum_val):
                return nl[2]
        base = self._viv(base) if self.vividness < 1 else base
        self.neutral_c = base
        tbl = NEUTRAL_ROLES[self.mode]
        r = self.roles
        for name, (lum_val, f) in tbl.items():
            r[name] = to_hex(lum_val, base * f, hue_of(lum_val))
        if self.mode == 'light':
            r['surface'] = 'FFFFFF'
        # 文字：对所有中性底（文字 3 不含 fill）达标
        surf = [r[k] for k in ('canvas', 'surface', 'surface-2', 'surface-sunken')]
        dark = self.mode == 'light'
        for name in ('text', 'text-2', 'text-3'):
            lum_val, f = tbl[name]
            bgs = surf + ([r['fill']] if name != 'text-3' else [])
            r[name] = fit_lum(lum_val, base * f, hue_of(lum_val), bgs, self.min_text, darker=dark)
        self.neutral_hue_of = hue_of
        # 图表里的「其他」类：固定中性灰，不占色相
        lum_o = .80 if self.mode == 'light' else .46
        r['series-other'] = to_hex(lum_o, max(base, .006) * 1.2, hue_of(lum_o))

    # ── 强调 ──
    def _accent(self):
        r, mode = self.roles, self.mode
        lum_p, chr_p, hue_p = self.p_lch
        r['brand'] = self.primary
        bg, fg, shift = fill_with_text(lum_p, chr_p, hue_p, self.min_text)
        if shift:
            self.notes.append(f'accent 由 #{self.primary} 调到 #{bg}（实色上的字要 ≥ {self.min_text}，亮度移动 {shift:+.3f}）')
        r['accent'], r['on-accent'] = bg, fg
        # 大面积填充：亮度、彩度收进舒适区间（荧光绿、亮黄做 KPI 卡、按钮、色带不刺眼），普通品牌色不动
        zone_lum, zone_chr, zone_hue = self.zone(lum_p, chr_p, hue_p, self.ramp)
        if chr_p < ACHROMATIC and mode == 'light' and lum_p > .80:     # 白、浅灰主色：大面积填充改用墨色
            fbg = r['text']
            fbg, ffg = fbg, text_on(fbg, oklch(fbg)[2], self.min_text, chr_val=.01)
            self.notes.append(f'accent-fill 用墨色 #{fbg}（主色 #{self.primary} 太浅，做不了填充）')
        elif (zone_lum, zone_chr) == (lum_p, chr_p):
            fbg, ffg = bg, fg
        else:
            fbg, ffg, _ = fill_with_text(zone_lum, zone_chr, zone_hue, self.min_text)
            self.notes.append(f'accent-fill 由 #{self.primary} 收到 #{fbg}（大面积填充的舒适区间）')
        r['accent-fill'], r['on-accent-fill'] = fbg, ffg
        # 实色悬停 / 按下：沿色阶往对比更强的方向走一点（跟大面积填充走）
        lum_a = oklch(fbg)[0]
        r['accent-strong'] = self.ramp.hex(lum_a - .06 if oklch(ffg)[0] > lum_a else lum_a + .06) if lum_a > .1 else fbg
        # 浅底 + 底上的强文字
        # 浅底一定比主色浅（深色模式更暗）：亮黄这类本身就很浅的主色，浅底要再往白端走
        if mode == 'light':
            lum_s = max(SUBTLE_L[mode], min(.972, lum_p + .05))
        else:
            lum_s = min(SUBTLE_L[mode], max(oklch(r['surface'])[0] + .05, lum_p - .22))
        if mode == 'light' and isinstance(self.ramp, WarmRamp):
            lum_s = max(lum_s, .96)                            # 黄色浅底：彩度上限内只有贴近白才是奶油黄，.91 一档就是米色
        lum_sub, chr_sub, hue_sub = self.ramp.at_lum(lum_s)
        r['accent-subtle'] = to_hex(
            lum_sub,
            min(chr_sub * self.vividness * (0.85 if mode == 'dark' else 1.0), SUBTLE_CMAX[mode]),
            hue_sub,
        )
        lum_0, chr_0, hue_0 = self.ramp.at_lum(.40 if mode == 'light' else .95)
        r['on-accent-subtle'] = fit_lum(
            lum_0, chr_0 * (1 if mode == 'light' else .25), hue_0, [r['accent-subtle']],
            max(STRONG_TEXT, self.min_text), darker=mode == 'light',
        )
        # 强调文字：对版面底和浅底都留余量
        target = max(ACCENT_TEXT[mode], self.min_text)
        bgs = [r[k] for k in ('canvas', 'surface', 'surface-2', 'surface-sunken')]
        lum_1 = min(lum_p, .62) if mode == 'light' else max(lum_p, .70)
        lum_1, chr_1, hue_1 = self.ramp.at_lum(lum_1)
        warm = isinstance(self.ramp, WarmRamp)
        if warm:
            r['accent-text'] = fit_on_ramp(self.ramp, lum_1, bgs, target, darker=mode == 'light')
        else:
            r['accent-text'] = fit_lum(lum_1, chr_1, hue_1, bgs, target, darker=mode == 'light')
        if contrast(r['accent-text'], r['accent-subtle']) < max(self.min_text, 5.0):
            if warm:
                r['accent-text'] = fit_on_ramp(self.ramp, oklch(r['accent-text'])[0], bgs + [r['accent-subtle']],
                                               self.min_text, darker=mode == 'light')
            else:
                r['accent-text'] = fit_lum(
                    *oklch(r['accent-text']), bgs + [r['accent-subtle']], self.min_text,
                    darker=mode == 'light',
                )
        # 数据条：浅一档的主色（数字压在条上仍可读）；只显示条、不显示数字时用 databar-strong
        if isinstance(self.data_ramp, WarmRamp):       # 黄色族：浅色用柠檬黄（Tailwind yellow-200 那一档），深色用深琥珀，都不降成米色、土棕
            lum_bg = .92 if mode == 'light' else .38
            lum_bg, chr_bg, hue_bg = self.data_ramp.at_lum(lum_bg)
            r['databar'] = to_hex(lum_bg, self.data_ramp.floor(lum_bg, 0, hue_bg, self.vividness), hue_bg)
        else:
            lum_bg, chr_bg, hue_bg = self.data_ramp.at_lum(.875 if mode == 'light' else .38)
            r['databar'] = to_hex(lum_bg, min(chr_bg * self.vividness * (1 if mode == 'light' else .6), .07), hue_bg)
        r['databar-strong'] = r['accent'] if self.data_seed == self.primary else self.data_seed
        r['focus'] = r['accent']

    def cap_chr(self, hue_deg):
        """成片的数据色（热力格、图表系列、正负差异端点）和大面积填充共用的彩度上限。"""
        return tw_at(hue_deg, FILL_C_STEP)[1] * FILL_ZONE[self.mode]['C_mul']

    def zone(self, lum_val, chr_val, hue_deg, ramp):
        """大面积填充的舒适区间：亮度 ≤ 该色相 Tailwind 600 档 + .03（深色：500 档 + .05，且 ≤ .72），
        彩度 ≤ 600 档彩度 × .92（深色 × .95）；深色模式亮度 ≥ .50。在区间内原样返回；
        出界时沿主色色阶取色（黄压暗往琥珀走），再按色相封顶彩度。"""
        z = FILL_ZONE[self.mode]
        lum_tw, _ = tw_at(hue_deg, z['step'])
        hi = min(lum_tw + z['L_up'], z['L_cap'])
        lum_t = min(max(lum_val, z['L_lo']), hi)
        chr_0 = chr_val
        if lum_t != lum_val:
            lum_val, chr_val, hue_deg = ramp.at_lum(lum_t)
            chr_val = min(chr_val, chr_0)                               # 挪亮度时彩度不超过种子本身（紫往深走不会变得更艳）
            if isinstance(ramp, WarmRamp):               # 黄色：不停在芥末，收到琥珀金
                hue_deg = min(hue_deg, FILL_YELLOW_H)
                chr_val = max(chr_val, WARM_FRAC * max_chroma(lum_val, hue_deg))
        return lum_val, min(chr_val, self.cap_chr(hue_deg), max_chroma(lum_val, hue_deg)), hue_deg

    # ── 高亮（今天 / 选中）──
    def _highlight(self):
        r = self.roles
        if self.secondary:
            lum_val, chr_val, hue_deg = oklch(self.secondary)
            if chr_val >= ACHROMATIC:          # 「今天」胶囊也是放字的色块，同样收进舒适区间
                lum_val, chr_val, hue_deg = self.zone(lum_val, chr_val, hue_deg, self.ramp_of((lum_val, chr_val, hue_deg)))
            bg, fg, shift = fill_with_text(lum_val, chr_val, hue_deg, self.min_text)
            if bg != self.secondary:
                self.notes.append(f'highlight 由 #{self.secondary} 调到 #{bg}（舒适区间 + 字要 ≥ {self.min_text}）')
        else:
            bg = r['text']
            fg = text_on(bg, oklch(bg)[2], self.min_text, chr_val=.01)
        r['highlight'], r['on-highlight'] = bg, fg

    # ── 状态 ──
    def harmonized_hue(self, base, band):
        lum_p, chr_p, hue_p = self.p_lch
        if chr_p < 0.03:
            return base
        d = hue_diff(base, hue_p)
        h = base + math.copysign(min(abs(d) * 0.5, HARMONIZE_MAX), d)
        lo, hi = band
        return min(max(h, lo), hi)

    def _status(self):
        r, mode = self.roles, self.mode
        self.status_hues = {}
        for name, (base, band) in STATUS.items():
            hue_deg = self.harmonized_hue(base, band)
            self.status_hues[name] = hue_deg
            # 降饱和：danger 是唯一保留高饱和的状态色；其余封顶 .11，标签靠字色 + 浅底表达，不抢主色
            lch = hue_ramp(hue_deg, chroma_frac=DANGER_FRAC if name == 'danger' else STATUS_FRAC)
            cap = 1.0 if name == 'danger' else STATUS_CMAX
            lch = [(lum_val, min(self._viv(chr_val), cap), h) for lum_val, chr_val, h in lch]
            if name == 'warning':                        # 低彩的黄就是卡其：warning 的实色、文字档色相不过 72°（琥珀）
                lch = [(lum_val, chr_val, min(h, band[1]) if lum_val < .95 else h) for lum_val, chr_val, h in lch]
            ramp = Ramp(lch)
            self.scales[name] = {s: to_hex(*p) for s, p in zip(STEPS, lch)}
            # 实色：浅色模式取 600 档、深色取 500 档（warning 取 400 / 400，配深字）
            i = (STEPS.index(400) if name == 'warning' else STEPS.index(600 if mode == 'light' else 500))
            bg, fg, _ = fill_with_text(*lch[i], self.min_text)
            r[f'{name}'] = bg
            r[f'on-{name}'] = fg
            r[f'{name}-subtle'] = ramp.hex(*STATUS_SUBTLE[mode])
            bgs = [r[k] for k in ('canvas', 'surface', 'surface-2')] + [r[f'{name}-subtle']]
            lum_0 = .50 if mode == 'light' else .80
            r[f'{name}-text'] = fit_lum(
                *ramp.at_lum(lum_0), bgs,
                max(ACCENT_TEXT[mode] if mode == 'light' else 6.0, self.min_text),
                darker=mode == 'light',
            )
            r[f'{name}-bar'] = ramp.hex(.84 if mode == 'light' else .42)

    # ── 数据：sequential ──
    def sequential(self, n=5, source='primary'):
        """n 档同色相深浅（2–7），返回 [{'bg':…, 'fg':…}]，由浅到深（深色模式由暗到亮）。"""
        if not 2 <= n <= 7:
            raise ValueError('sequential 档数 2–7')
        key = (n, source)
        if key in self._seq_cache:
            return self._seq_cache[key]
        if source == 'primary':
            ramp = self.data_ramp
        else:
            sl = oklch(getattr(self, source))
            ramp = self.ramp_of(sl)
        mode = self.mode
        lum_0, lum_1 = SEQ_RANGE[mode]
        col_0, col_1 = SEQ_CHROMA[mode]
        empty = self.roles['fill']
        light = mode == 'light'

        dark_txt = ramp.at_lum(.38 if light else .97)

        def cells_at(lum_0, lum_1, p):
            out = []
            for i in range(n):
                t = i / (n - 1)
                lum_val = lum_0 + (lum_1 - lum_0) * t ** p
                lum_r, chr_val, hue_deg = ramp.at_lum(lum_val)
                chr_val = warm_floor(ramp, lum_r, chr_val * self.vividness * (col_0 + (col_1 - col_0) * t), hue_deg, self.vividness)
                bg = to_hex(lum_r, min(chr_val, max_chroma(lum_r, hue_deg), self.cap_chr(hue_deg)), hue_deg)
                lum_b, chr_b, hue_b = oklch(bg)
                bg2, fg, _ = fill_with_text(lum_b, chr_b, hue_b, max(self.min_text, 4.5), prefer_light_below=.66,
                                            max_shift=.06, dark_chr=min(dark_txt[1], .13))
                if out and de(bg2, out[-1]['bg']) < SEQ_STEP_DE and bg2 != bg:
                    bg2, fg, _ = fill_with_text(lum_b, chr_b, hue_b, max(self.min_text, 4.5), prefer_light_below=.66,
                                                max_shift=.06, free_shift=0, dark_chr=min(dark_txt[1], .13))
                out.append({'bg': bg2, 'fg': fg, 'H': hue_b})
            return out

        def ok(cells):
            cols = [c['bg'] for c in cells]
            return (de(cols[0], empty) >= SEQ_EMPTY_DE
                    and min(de(a, b) for a, b in zip(cols, cols[1:])) >= SEQ_STEP_DE)

        # 先按手调稿的分布；第一档贴空格就整体推，相邻太近就把指数往 1 收、再把深端拉开
        p = SEQ_POWER[mode]
        for _ in range(80):
            cells = cells_at(lum_0, lum_1, p)
            if ok(cells):
                break
            if de(cells[0]['bg'], empty) < SEQ_EMPTY_DE:
                lum_0 += -.005 if light else .005
            elif p > 1.0:
                p -= .1
            elif (lum_1 > .30 if light else lum_1 < .80):
                lum_1 += -.01 if light else .01
            else:
                break
        out = []
        for c in cells:
            bg2, fg = c['bg'], c['fg']
            lum_b = oklch(bg2)[0]
            if contrast(fg, bg2) < STRONG_TEXT and self.min_text < STRONG_TEXT:   # 色块上的字给足余量
                darker = oklch(fg)[0] < lum_b
                lum_t, chr_t, hue_t = ramp.at_lum(.40 if darker else .97)
                fg2 = fit_lum(lum_t, chr_t if darker else min(chr_t, .03), hue_t, [bg2], STRONG_TEXT, darker=darker)
                if contrast(fg2, bg2) >= STRONG_TEXT and (oklch(fg2)[0] < oklch(bg2)[0]) == darker:
                    fg = fg2
            out.append({'bg': bg2, 'fg': fg})
        self._seq_cache[key] = out
        return out

    # ── 数据：名次阶梯 ──
    def ladder(self, n=10, lo=None, hi=None, ease=1.0):
        """主色一个色相从「最显眼」到「最淡」n 档（排名饼图、名次色点）：浅色模式由深到浅（L .38 → .92），
        深色模式由亮到暗（L .86 → .40）。彩度跟大面积填充同一上限。不放字，不做对比度拟合。
        lo / hi 改两端亮度；ease > 1 时越往浅端间距越大（浅色区彩度低，同样的亮度差看起来更近）。"""
        a, b = (.38, .92) if self.mode == 'light' else (.86, .40)
        a, b = (a if lo is None else lo), (b if hi is None else hi)
        out = []
        for i in range(n):
            lum_val = a + (b - a) * (i / max(n - 1, 1)) ** ease
            lum_r, chr_val, hue_deg = self.data_ramp.at_lum(lum_val)
            chr_val = warm_floor(self.data_ramp, lum_r, chr_val * self.vividness, hue_deg, self.vividness)
            out.append(to_hex(lum_r, min(chr_val, max_chroma(lum_r, hue_deg), self.cap_chr(hue_deg)), hue_deg))
        return out

    # ── 数据：diverging ──
    def negative_hue(self):
        """负端色相：给了 negative 就用；否则在全色相里找和正端在红绿色弱模拟下最分得开的，平手偏向对向色相。"""
        if self.negative:
            return oklch(self.negative)[2]
        lum_e = DIV_END[self.mode]
        pos = self.diverging_pos_end()
        hue_p = self.d_lch[2]
        best = None
        # 负端是低彩的暖灰（24–72°）或冷灰（222–291°）：不和正端两个高饱和色对撞；
        # 在这两段里挑和正端在红绿色弱模拟下最分得开的，平手偏向离主色远的
        for h in NEG_HUES:
            cand = to_hex(lum_e, min(NEG_C, max_chroma(lum_e, h)), h)
            score = min(de_cvd(pos, cand, 'deutan'), de_cvd(pos, cand, 'protan'), de(pos, cand) * .7)
            score += .0004 * abs(hue_diff(hue_p, h)) / 10
            if best is None or score > best[0]:
                best = (score, h)
        return best[1]

    def negative_chroma(self):
        """默认负端的彩度：从 NEG_C 起步；正端本身彩度低（浅青这类）时两端在色弱下分不开，逐步加到够为止（≤ .14）。"""
        if getattr(self, '_neg_c', None) is not None:
            return self._neg_c
        lum_e = DIV_END[self.mode]
        h = Ramp(hue_ramp(self.negative_hue())).at_lum(lum_e)[2]     # 负端色阶在端点亮度处的实际色相
        pos = self.diverging_pos_end()
        c = NEG_C
        while c < .14:
            cand = to_hex(lum_e, min(c, max_chroma(lum_e, h)), h)
            if min(de_cvd(pos, cand, 'deutan'), de_cvd(pos, cand, 'protan')) >= DIV_CVD_DE + .005:
                break
            c += .005
        self._neg_c = c
        if c > NEG_C:
            self.notes.append(f'diverging 负端彩度提到 {c:.3f}（正端彩度低，色弱下要分得开）')
        return c

    def diverging_pos_end(self):
        lum_e = DIV_END[self.mode]
        lum_r, chr_val, hue_deg = self.data_ramp.at_lum(lum_e)
        chr_val = warm_floor(self.data_ramp, lum_r, max(chr_val * self.vividness, DIV_MIN_C), hue_deg, self.vividness)
        return to_hex(lum_r, min(chr_val, .20, max_chroma(lum_r, hue_deg), self.div_cap_chr(hue_deg)), hue_deg)

    def div_cap_chr(self, hue_deg):
        """正负差额正端的彩度上限，子类可以收紧。"""
        return self.cap_chr(hue_deg)

    def diverging(self, n=5):
        """负 … 中点 … 正，n 为 3–9。奇数含中性中点。返回 [{'bg','fg'}]（从最负到最正）。"""
        if not 3 <= n <= 9:
            raise ValueError('diverging 档数 3–9')
        if n in self._div_cache:
            return self._div_cache[n]
        side = n // 2
        mid = self.roles['fill']
        lum_m = oklch(mid)[0]
        lum_e = DIV_END[self.mode]
        hue_n = self.negative_hue()
        neg_lch = hue_ramp(hue_n) if not self.negative else scale_lch(oklch(self.negative), hue_damp=hue_damp(hue_n))[1]
        neg_ramp = Ramp(neg_lch)
        out_side = {}
        for sign, ramp in ((1, self.data_ramp), (-1, neg_ramp)):
            # 从接近中点的浅色到端点，等色差取 side 档（不含中点）
            start = lum_m + (-.035 if self.mode == 'light' else .035)
            lum_s = even_de_positions(ramp, start, lum_e, side + 1, self.vividness)[1:]
            cells = []
            for j, lum_val in enumerate(lum_s):
                lum_r, chr_val, hue_deg = ramp.at_lum(lum_val)
                if sign > 0:
                    floor = DIV_MIN_C * (j + 1) / len(lum_s)      # 低彩主色：正端至少要有这么多彩度，否则正负分不开
                    chr_val = warm_floor(ramp, lum_r, max(chr_val * self.vividness, floor), hue_deg, self.vividness)
                    chr_val = min(chr_val, .20, max_chroma(lum_r, hue_deg), self.div_cap_chr(hue_deg))
                elif self.negative:                            # 用户指定的负端：照它的彩度走
                    chr_val = min(chr_val * self.vividness, .20, max_chroma(lum_r, hue_deg))
                else:                                          # 默认负端：暖灰 / 冷灰，越靠近端点越有色
                    chr_val = min(self.negative_chroma() * (j + 1) / len(lum_s), max_chroma(lum_r, hue_deg))
                bg, fg, _ = fill_with_text(lum_r, chr_val, hue_deg, self.min_text, prefer_light_below=.66, max_shift=.06)
                cells.append({'bg': bg, 'fg': fg})
            out_side[sign] = cells
        mid_cell = {'bg': mid, 'fg': self.roles['text']}
        out = list(reversed(out_side[-1])) + ([mid_cell] if n % 2 else []) + out_side[1]
        self._div_cache[n] = out
        return out

    # ── 数据：categorical ──
    def categorical(self, k=8, harmony=None):
        """图表系列色（≤ 8），第一个是主色（太浅 / 太暗 / 太灰时换成它色阶上的可用档）。

        harmony（默认取主题的设置）：
        - analogous：同色系。色相在主色 ±35° 内（有 secondary 时借它做第二族），靠亮度拉开、相邻系列一深一浅，
          彩度分层（主系列最饱和）。「其他」类用 series-other 灰。
        - mono：只用主色一个色相，纯深浅 + 彩度分层。
        - contrast：v1 的做法，等亮度带里贪心挑最分得开的色相（系列多、要一眼分开时用）。
        """
        if not 1 <= k <= 8:
            raise ValueError('categorical 最多 8 色')
        h = harmony or self.harmony
        if h not in HARMONY:
            raise ValueError(f'harmony 只能是 {" / ".join(HARMONY)}')
        if h not in self._cat_cache:
            self._cat_cache[h] = self._cat_contrast() if h == 'contrast' else self._cat_family(mono=h == 'mono')
        return self._cat_cache[h][:k]

    def _cat_usable(self, seed_hex, ramp, band):
        """系列 1 / secondary / tertiary 的可用色：在亮度带里就原样用，否则沿各自色阶挪进来。"""
        lum_val, chr_val, hue_deg = oklch(seed_hex)
        if band[0] <= lum_val <= band[1] and chr_val >= .06:
            return (lum_val, chr_val, hue_deg)
        return ramp.at_lum(min(max(lum_val, band[0]), band[1]))

    def _cat_family(self, mono=False):
        mode = self.mode
        warm = isinstance(self.data_ramp, WarmRamp)
        lo, hi = (CAT_FBAND_WARM if warm else CAT_FBAND)[mode]
        if warm and mono:
            lo = .40                                     # 黄色单色系只能靠亮度分：往下放到深琥珀
        viv = 0.6 + 0.4 * self.vividness
        cmax = CAT_CMAX[mode] + .03                    # 同色系只有一两个色相，主系列可以比 contrast 模式更饱和一点
        # 系列 1：主色（数据色）。亮度带两侧各留空间，好让后面的系列一深一浅地排开
        step_1 = self._cat_usable(self.data_seed, self.data_ramp, (lo + .12, hi - .12))
        if step_1 != self.d_lch or step_1[1] > self.cap_chr(step_1[2]):      # 品牌色本身在上限内就原样用
            step_1 = (step_1[0], min(step_1[1], cmax, self.cap_chr(step_1[2])), step_1[2])
        fams = [{'ramp': self.data_ramp, 'H': step_1[2], 'C': step_1[1], 'n': 1, 'sat': saturated(self.d_lch)}]
        chosen = [step_1 + (0,)]
        # secondary / tertiary：各自成一族，作为第 2、3 个系列（亮度和已选的拉开 ≥ CAT_DL）
        if not mono:
            for key in ('secondary', 'tertiary'):
                hx = getattr(self, key)
                if not hx or hx == self.data_seed or oklch(hx)[1] < .04:
                    continue
                ramp = Ramp([oklch(v) for v in self.scales[key].values()])
                if is_yellow(oklch(hx)):
                    ramp = WarmRamp(ramp)
                lum_val, chr_val, hue_deg = self._cat_usable(hx, ramp, (lo, hi))
                if min(abs(lum_val - c[0]) for c in chosen) < CAT_DL + .02:
                    grid = [lo + i * .005 for i in range(int((hi - lo) / .005) + 1)]
                    lum_t = max(grid, key=lambda x: (min(abs(x - c[0]) for c in chosen), -abs(x - lum_val)))
                    lum_val, chr_val, hue_deg = ramp.at_lum(lum_t)
                same = [f for f in fams if abs(hue_diff(f['H'], hue_deg)) < 40]
                if same:                                   # 和已有族同色相：并进去，不另立一族
                    fi = fams.index(same[0])
                else:
                    fams.append({'ramp': ramp, 'H': hue_deg, 'C': min(chr_val, cmax, self.cap_chr(hue_deg)), 'n': 0, 'sat': saturated(oklch(hx))})
                    fi = len(fams) - 1
                fams[fi]['n'] += 1
                chosen.append((lum_val, min(chr_val, cmax, self.cap_chr(hue_deg)), hue_deg, fi))
        danger_h = self.status_hues['danger']

        def bad_hue(hue_deg, fam):
            """族外的「脏」色相：黄绿（100–140°），以及非红色族里贴近 danger 的红。"""
            hue_deg %= 360
            if 100 <= hue_deg <= 140 and not 100 <= fam['H'] % 360 <= 140:
                return True
            return abs(hue_diff(hue_deg, danger_h)) < 12 and abs(hue_diff(fam['H'], danger_h)) > 30

        # 偏移方向：两个方向各算一遍，哪边撞到「脏」色相少用哪边
        for f in fams:
            f['dir'] = min((1, -1), key=lambda d: sum(bad_hue(f['H'] + d * o, f) for o in (12, 22, 35)))
        grid = [lo + i * .005 for i in range(int((hi - lo) / .005) + 1)]

        def lab(lum_val, chr_val, hue_deg):
            return (lum_val, chr_val * math.cos(math.radians(hue_deg)), chr_val * math.sin(math.radians(hue_deg)))

        def sep(a, b):                                   # 亮度加权的色差：同色系主要靠亮度分
            pa, pb = lab(*a[:3]), lab(*b[:3])
            return math.sqrt((1.5 * (pa[0] - pb[0])) ** 2 + (pa[1] - pb[1]) ** 2 + (pa[2] - pb[2]) ** 2)

        while len(chosen) < 8:
            i = len(chosen)
            # 族：轮流（有 secondary 时主色、secondary 交替），同数量时优先主色族
            fi = min(range(len(fams)), key=lambda j: (fams[j]['n'], j))
            f = fams[fi]
            prev = [c[0] for c in chosen]
            pool = []
            want = None
            if i >= 2:                                   # 相邻系列一深一浅：和上一步反方向
                want = -1 if prev[-1] > prev[-2] else 1
            best = None
            fw_ = isinstance(f['ramp'], WarmRamp)
            # 前 4 个的色相偏移方向固定；那个方向整条都落在「土」或脏色相里时，换另一边
            for flip in ((1, -1) if i < 4 and not mono else (1,)):
                if best is not None:
                    break
                for lum_val in grid:
                    delta_lum = min(abs(lum_val - x) for x in prev)
                    if i < 4 and delta_lum < CAT_DL + .02:
                        continue
                    if fw_ and i < 4 and f is fams[0] and abs(round((lum_val - prev[0]) / .12) * .12 - (lum_val - prev[0])) > .003:
                        continue                             # 黄色族前 4 个：亮度按 .12 间距贴着系列 1 排，浅档、中档先用满
                    lum_r, chr_r, hue_r = f['ramp'].at_lum(lum_val)
                    offs = [0] if mono else ([CAT_OFFSET4[i] * f['dir'] * flip] if i < 4 else range(-35, 36, 5))
                    for o in offs:
                        hue_deg = hue_r + o
                        if not mono and bad_hue(hue_deg, f):
                            continue
                        fw = isinstance(f['ramp'], WarmRamp)
                        if fw:                                   # 黄色族：色相封在干净黄以下、不出族 ±35°，不做彩度分层
                            if abs(hue_diff(hue_deg, f['H'])) > FAMILY_SPAN:
                                continue
                            hue_deg = min(hue_deg, clean_hmax(lum_val))
                        chr_val = min(f['C'] * viv * CAT_CFACTOR[i] if i else f['C'], max_chroma(lum_val, hue_deg) * .92)
                        if fw:
                            chr_val = min(f['ramp'].floor(lum_val, chr_val, hue_deg, self.vividness), max_chroma(lum_val, hue_deg) * .95)
                        c = (lum_val, chr_val, hue_deg, fi)
                        if f.get('sat') and mud(*oklch(to_hex(lum_val, chr_val, hue_deg))):   # 按落地的 hex 判，和守护同一口径
                            continue                             # 饱和的族（含橙色 secondary）不出卡其、橄榄
                        sc = min(sep(c, x) for x in chosen) - .0008 * abs(o)
                        if fw:                                   # 黄色族靠亮度分，实际色差先留出余量；都不够时按实际色差排
                            delta_tmp = min(de(to_hex(lum_val, chr_val, hue_deg), to_hex(*x[:3])) for x in chosen)
                            if delta_tmp < .08:
                                sc = delta_tmp - 1
                        if fw and lum_val < .58:                       # 少用深档：深了就是焦糖、咖啡
                            sc -= (.58 - lum_val) * 1.2
                        if want and (lum_val - prev[-1]) * want < 0:
                            sc -= .05
                        pool.append((sc, c))
                        if best is None or sc > best[0]:
                            best = (sc, c)
            if i == 4 and pool:                          # 第 5 个系列（守护要求色弱下也分得开）：前 30 个候选按色弱复评
                hexes = [to_hex(*x[:3]) for x in chosen]

                def cvd_min(c):
                    hue_tmp = to_hex(*c[:3])
                    return min(min(de_cvd(hue_tmp, x, 'deutan'), de_cvd(hue_tmp, x, 'protan')) for x in hexes)
                top = sorted(pool, key=lambda x: -x[0])[:30]
                best = max(top, key=lambda x: x[0] + min(0.0, 1.6 * (cvd_min(x[1]) - .045)))
            if best is None:                             # 前 4 个找不到满足亮度差的：放宽
                grid_ok = max(grid, key=lambda x: min(abs(x - y) for y in prev))
                lum_r, chr_r, hue_r = f['ramp'].at_lum(grid_ok)
                chr_f = min(f['C'] * viv * CAT_CFACTOR[i], max_chroma(grid_ok, hue_r) * .92)
                if isinstance(f['ramp'], WarmRamp):
                    chr_f = min(f['ramp'].floor(grid_ok, chr_f, hue_r, self.vividness), max_chroma(grid_ok, hue_r) * .95)
                best = (0, (grid_ok, chr_f, hue_r, fi))
            chosen.append(best[1])
            f['n'] += 1
        return [to_hex(lum_val, chr_val, hue_deg) for lum_val, chr_val, hue_deg, _ in chosen]

    def _cat_contrast(self):
        mode = self.mode
        step = CAT_STEP[mode]
        lum_band = (.52, .80) if mode == 'light' else (.60, .85)

        def usable(seed_hex, ramp):
            lum_val, chr_val, hue_deg = oklch(seed_hex)
            if lum_band[0] <= lum_val <= lum_band[1] and chr_val >= .06:
                return seed_hex
            lum_t = min(max(lum_val, lum_band[0] + .06), lum_band[1] - .06)
            return ramp.hex(lum_t)

        fixed = [usable(self.data_seed, self.data_ramp)]
        for key in ('secondary', 'tertiary'):
            if key in self.scales and getattr(self, key) != self.data_seed:
                fixed.append(usable(getattr(self, key), Ramp([oklch(h) for h in self.scales[key].values()])))
        # 候选：每 6° 一个色相，取该色相 Tailwind 式色阶的第 step 档
        # 彩度跟主色的「鲜艳程度」走：主色占色域多少，系列色也占多少（0.55–0.9），低彩品牌出低彩图表
        lum_p, chr_p, hue_p = self.d_lch
        frac = min(.90, max(.68, chr_p / max(max_chroma(lum_p, hue_p), 1e-6)))
        viv = 0.6 + 0.4 * self.vividness               # 图表色先保可分辨：vividness 只打四成折扣
        cands, alt = [], set()
        for h in range(0, 360, 6):
            lch = hue_ramp(h)
            for j, ii in enumerate((step, step + 1, step - 1)):   # 本档 + 深 / 浅半档：等亮度带分不开时允许拉开亮度
                lum_val, _, hue_deg = lch[ii]
                lum_val = (2 * lum_val + lch[step][0]) / 3 if j else lum_val
                lum_val = min(max(lum_val, CAT_LBAND[mode][0]), CAT_LBAND[mode][1])     # 等亮度带：黄、青柠不至于太亮
                chr_val = min(viv * frac * max_chroma(lum_val, hue_deg), CAT_CMAX[mode], max_chroma(lum_val, hue_deg))
                hx = to_hex(lum_val, chr_val, hue_deg)
                if mud(*oklch(hx)):                  # 黄色压在等亮度带里容易成芥末、橄榄：这种候选不要
                    continue
                cands.append(hx)
                if j:
                    alt.add(hx)
        # 和状态色同义的红、绿：降低优先级（不是禁止），让它们排在后面
        danger_h, success_h = self.status_hues['danger'], self.status_hues['success']

        def penalty(hx):
            _, chr_val, hue_deg = oklch(hx)
            p = .006 if hx in alt else 0.0
            if 95 <= hue_deg <= 145:                       # 黄绿 / 橄榄：放在图表里最显廉价，排到后面
                p += .025
            for sh in (danger_h, success_h):
                d = abs(hue_diff(sh, hue_deg))
                if d < 18:
                    p += .012 * (1 - d / 18)
            return p

        def sep(a, b):
            return min(de(a, b), 1.6 * min(de_cvd(a, b, 'deutan'), de_cvd(a, b, 'protan')))

        chosen = list(fixed)
        for f in fixed:                              # 和主色 / 第二第三色同色相的候选直接去掉
            if oklch(f)[1] > .04:
                cands = [c for c in cands if abs(hue_diff(oklch(c)[2], oklch(f)[2])) > 14]
        while len(chosen) < 8:
            best = max(cands, key=lambda c: min(sep(c, x) for x in chosen) - penalty(c))
            chosen.append(best)
            hue_b = oklch(best)[2]
            cands = [c for c in cands if abs(hue_diff(oklch(c)[2], hue_b)) > 14]   # 同一色相只用一次
        return chosen

    # ── 汇总 ──
    def to_dict(self):
        d = {
            'meta': {'primary': self.primary, 'secondary': self.secondary, 'tertiary': self.tertiary,
                     'neutral': self.neutral, 'mode': self.mode, 'vividness': self.vividness,
                     'contrast': self.level, 'harmony': self.harmony, 'primary_step': self.p_step,
                     'status_hues': {k: round(v, 1) for k, v in self.status_hues.items()}},
            'roles': dict(self.roles),
            'sequential': {n: self.sequential(n) for n in range(2, 8)},
            'diverging': {n: self.diverging(n) for n in (3, 5, 7)},
            'categorical': self.categorical(8),
            'scales': {k: {str(s): v for s, v in sc.items()} for k, sc in self.scales.items()},
        }
        return d


def theme(primary, secondary=None, tertiary=None, neutral='subtle', mode='light', vividness=1.0,
          contrast='AA', overrides=None, negative=None, harmony='analogous') -> Theme:
    return Theme(primary, secondary, tertiary, neutral, mode, vividness, contrast, overrides, negative, harmony)
