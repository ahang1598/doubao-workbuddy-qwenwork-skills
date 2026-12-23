"""预设主题引擎：在色阶与角色系统（roles.Theme）上扩展「明快（vivid）」「低饱和（soft）」两类气质，
以及「多色（multi）」「单色（mono）」两种图表系列。

多色系列按每套预设各自的有序色板取色，单色系列沿用主色一个色相的深浅。
自定义品牌色取主色色相最近的一套预设色板补位，再按彩度配额压掉多余的高饱和色；低彩度主色改用邻近色。

    from excel_theme_engine.studio import make_theme
    t = make_theme('3370FF', '1CCEC0', 'FEC708', mode='light', series='multi', style='vivid')
    t.categorical(6), t.sequential(5), t.sequential_multi(3)
"""
from __future__ import annotations

import math

from .color import contrast, de, de_cvd, hue_diff, max_chroma, oklch, to_hex
from .roles import (
    ACHROMATIC,
    ACCENT_TEXT,
    DIV_END,
    FAMILY_SPAN,
    NEUTRAL_ROLES,
    SEQ_EMPTY_DE,
    SEQ_POWER,
    SEQ_STEP_DE,
    STATUS,
    STRONG_TEXT,
    Theme,
    WarmRamp,
    clean_hmax,
    fill_with_text,
    fit_lum,
    fit_on_ramp,
    hue_ramp,
    is_yellow,
    mud,
    saturated,
    text_on,
    tw_at,
    warm_floor,
)
from .scale import NEUTRAL_LEVEL, STEPS, Ramp, neutral_curves

STYLES = ('vivid', 'soft')
SERIES = ('multi', 'mono')

# 多色图表的有序色板：每套预设各有一套有序色板，按此顺序取，主色排第一。
# 0.0.9 起预设来自人工挑选的配色（《表格与图表配色规则》里留下的 9 套 + 森氧鲜绿、简约暖橙、石墨灰），
# 前 6 色是原配色，第 7 位起由 /palette-demo/v2 的扩色脚本按同一气质补：沿用前 6 色的色相，彩度不超过 0.085。
# 这批配色的共同点：1 个主色 + 至多 1 个高彩度跳色，其余是低彩度的中浅色，再配 1 个深色锚点，靠明度拉开。
SERIES_PRESETS = {
    'vivid': {
        'blue': ('317BB9', '559FDC', 'B9D5F1', 'C7EB73', '6F9C9C', '315578', 'ADC184', '89BDEB', '548181', '406C6C', '93C2C1', '8AA5BF', '366891', '6A90B6'),
        'navy': ('003F91', 'C7D66D', 'C3B6DE', 'C6DBF0', '93A79F', '7298C2', '685C80', '6A7C75', '5878A9', 'A79AC1', 'A9BDB5', '7E918A', '566861', '2F403A'),
        'teal': ('3C756F', 'C3DB5F', '00292D', 'C2D6C8', '91B2A3', 'A8BF54', '6D9499', 'D3E4A4', '6A7D70', '6F9C76', 'A0D8E8', '597688', '94B3C6'),
        'lagoon': ('1C6B83', '70A9B3', 'E76F51', '183E50', 'E5CDAA', 'A7C8C9', '8D5141', 'E8A493', '5F7E7F', 'A4E6FF', 'A36555', '4E97B1', '7AC3DE', 'B77C89'),
        'green': ('3D9F33', '2F4D94', 'F9B241', '9A89E8', '8EDDE1', '4ACFB5', 'F3DD9A', '42AB85', '84E87E', 'EDA382', '5DBFB8', '376E8B', '91A6D6', '6B5EB1'),
        'lilac': ('6559AA', '9C95CB', 'C3BCE0', '8DAFD0', 'A4C8C0', 'D6B9CD', '5E7F78', '745A6C', 'BEDFFF', '9E8396', '797293', '476684', '6F90B0', '87AAA2'),
        'caramel': ('A76326', 'FAC164', 'F28282', '87A8A1', 'F4C9C2', 'D39B68', '4B6B64', 'A9817B', '8D4E4E', 'B1D3CC', 'D6ACA5', 'A46262', '5F7F78', 'BF9690'),
        'graphite': ('C9C9C9', '3D3D3D', '6E8C92', 'A7AAC3', '968EA5', '87A6A8'),
    },
    'soft': {
        'simple': ('FFA847', '47586C', '9DA9D9', 'C3D0E3', 'FF908E', '7E6EAD', 'EAB0C9', '82B2B6', '8F7E86', 'E6CC91', 'B8BDA5', '686F4E', '7E9BB9', 'D38466'),
        'moss': ('596E50', '94B2C4', 'D9C982', '7D946D', '542D22', 'C0CDBA', 'C49587', '976B5E', '5F7C8D', 'FFCEC0', 'C1E0F3', '93AA89', '7491A2', '82574B'),
        'rose': ('A75050', 'EFC8C9', '9BC6D8', 'CDAFA4', 'E4D6CC', '735860', '6A93A4', 'BA7775', '81756C', '416A7A', 'B698A1', 'B7E3F5', '7FA9BA', '557E8F'),
        'ink': ('202039', '484E6A', '9E909C', 'CAACA8', 'DFD1CD', '77758B', '765C58', 'AEB6D6', '5F607E', 'D1D9FB', '7893AA', '846C5B', 'D8C5E4'),
    },
}
SERIES_BASE = {st: v[next(iter(v))] for st, v in SERIES_PRESETS.items()}
PRESET_PRIMARIES = {lst[0] for d in SERIES_PRESETS.values() for lst in d.values()}


def series_palette(primary, style):
    """主色正好是某套预设的主色就用那套；自定义颜色取主色色相最近的一套（明快在全部预设里找，低饱和只在低饱和里找），
    灰色走石墨灰。"""
    hx = primary.lstrip('#').upper()
    for d in SERIES_PRESETS.values():
        for lst in d.values():
            if lst[0] == hx:
                return lst
    lum_val, chr_val, hue_deg = oklch(hx)
    if chr_val < 0.03:
        return SERIES_PRESETS['vivid']['graphite']
    pool = [lst for st, d in SERIES_PRESETS.items() if style == 'vivid' or st == style
            for k, lst in d.items() if k != 'graphite']
    return min(pool, key=lambda lst: abs(hue_diff(oklch(lst[0])[2], hue_deg)))


SERIES_MIN_DE = 0.075
LOW_GRAY_DATA = '64748B'  # 灰色主色的数据色（石板灰）
LOW_CHROMA = 0.09  # 自定义主色彩度低于此值时，多色系列改用邻近色并补深色锚点（见 StudioTheme._tone_down）
# 彩度配额：自定义主色的多色系列里，彩度 ≥ HIGH_C 的颜色（含品牌色）至多 HIGH_BUDGET 个，其余压到 BUDGET_C。
# 留下来的参考配色都是「1 个主色 + 至多 1 个高彩度跳色 + 低彩度中浅色」，全是高饱和的那几套都被否了。
HIGH_C, HIGH_BUDGET, BUDGET_C = 0.12, 2, 0.085
# 大面积的浅色块不跟主色走高彩度：状态进度条、表头深色字的彩度上限。
STATUS_BAR_C = {'vivid': 0.075, 'soft': 0.06}
SUB_TEXT_C = 0.10

# 每种风格的 OKLCH 参数：抬高浅色亮度下限，告别 L=0.38 的发黑发脏，同时限制上限避免白底过淡。
STYLE_SPEC = {
    'vivid': {
        'cat_band': {'light': (0.52, 0.82), 'dark': (0.54, 0.87)},
        'cat_band_warm': {'light': (0.58, 0.90), 'dark': (0.56, 0.89)},
        'contrast_band': {'light': (0.56, 0.80), 'dark': (0.62, 0.84)},
        'cfactor': (1.00, 0.93, 0.88, 0.83, 0.78, 0.73, 0.68, 0.64),
        'cmax': {'light': 0.23, 'dark': 0.19},
        'contrast_cmax': {'light': 0.21, 'dark': 0.18},
        'fill_step': {'light': 5, 'dark': 4},
        'fill_c_mul': {'light': 0.98, 'dark': 0.96},
        'fill_l_lo': {'light': 0.44, 'dark': 0.54},
        'fill_l_cap': {'light': 0.88, 'dark': 0.76},
        'status_cmax': 0.145,
        'danger_frac': 0.82,
        'status_step': {'light': 500, 'dark': 400},
        'seq_range': {'light': (0.942, 0.560), 'dark': (0.310, 0.620)},
        'ladder_range': {'light': (0.46, 0.90), 'dark': (0.86, 0.44)},
        'subtle_l': {'light': 0.925, 'dark': 0.340},
        'subtle_cmax': {'light': 0.040, 'dark': 0.075},   # 表头 / 选中浅底：参考配色的表头底彩度都在 0.02–0.04
    },
    'soft': {
        # 莫兰迪 / 雾感低饱和：高明度 + 收敛彩度，轻盈清雅而不灰暗。
        'cat_band': {'light': (0.58, 0.84), 'dark': (0.58, 0.86)},
        'cat_band_warm': {'light': (0.68, 0.90), 'dark': (0.64, 0.88)},
        'contrast_band': {'light': (0.62, 0.83), 'dark': (0.64, 0.85)},
        'cfactor': (1.00, 0.95, 0.91, 0.87, 0.83, 0.79, 0.76, 0.73),
        'cmax': {'light': 0.088, 'dark': 0.095},
        'contrast_cmax': {'light': 0.088, 'dark': 0.095},
        'fill_step': {'light': 5, 'dark': 4},
        'fill_c_mul': {'light': 0.55, 'dark': 0.58},
        'fill_l_lo': {'light': 0.50, 'dark': 0.54},
        'fill_l_cap': {'light': 0.86, 'dark': 0.76},
        'status_cmax': 0.082,
        'danger_frac': 0.52,
        'status_step': {'light': 500, 'dark': 400},
        'seq_range': {'light': (0.948, 0.600), 'dark': (0.315, 0.620)},
        'ladder_range': {'light': (0.52, 0.91), 'dark': (0.86, 0.48)},
        'subtle_l': {'light': 0.938, 'dark': 0.320},
        'subtle_cmax': {'light': 0.042, 'dark': 0.068},
    },
}

# 明快与低饱和的版面中性色
STYLE_NEUTRALS = {
    'vivid': {
        'light': {
            'canvas': (0.968, 0.22), 'surface': (1.0, 0.0), 'surface-2': (0.982, 0.15),
            'surface-sunken': (0.952, 0.38), 'fill': (0.942, 0.35),
            'border': (0.916, 0.45), 'border-strong': (0.862, 0.55),
            'text': (0.220, 0.26), 'text-2': (0.450, 0.42), 'text-3': (0.550, 0.50),
        },
        'dark': NEUTRAL_ROLES['dark'],
    },
    'soft': {
        'light': {
            'canvas': (0.964, 0.28), 'surface': (1.0, 0.0), 'surface-2': (0.980, 0.20),
            'surface-sunken': (0.948, 0.42), 'fill': (0.938, 0.38),
            'border': (0.908, 0.48), 'border-strong': (0.856, 0.56),
            'text': (0.260, 0.28), 'text-2': (0.472, 0.42), 'text-3': (0.560, 0.48),
        },
        'dark': {
            'canvas': (0.195, 0.55), 'surface': (0.238, 0.72), 'surface-2': (0.258, 0.78),
            'surface-sunken': (0.296, 1.00), 'fill': (0.275, 0.82),
            'border': (0.322, 0.90), 'border-strong': (0.395, 0.95),
            'text': (0.918, 0.32), 'text-2': (0.745, 0.72), 'text-3': (0.665, 0.82),
        },
    },
}


def _temper_chroma(lum_val: float, chr_val: float, hue_deg: float, style: str, mode: str) -> tuple[float, float, float]:
    """按风格调校单个颜色的亮度与彩度，确保低饱和清透不发脏、明快通透不发暗。"""
    hue_deg = hue_deg % 360
    mc = max(max_chroma(lum_val, hue_deg), 1e-6)
    if style == 'soft':
        # 莫兰迪 / 雾感：保留清雅空气感，黄色带抬亮偏暖奶油金，绝不发土。
        if 64 <= hue_deg <= 114:
            hue_deg = min(hue_deg, 83.0)
            lum_val = max(lum_val, 0.66 if mode == 'light' else 0.64)
            cap = 0.092
        else:
            cap = 0.088 if (200 <= hue_deg <= 325) else 0.082
        if chr_val >= 0.025:
            if chr_val > cap:
                chr_val = cap * (0.82 + 0.18 * min(1.0, (chr_val - cap) / 0.14))
            chr_val = max(chr_val, 0.048)
        lum_val = min(max(lum_val, 0.58 if mode == 'light' else 0.56), 0.88)
        return lum_val, min(chr_val, max_chroma(lum_val, hue_deg) * 0.92), hue_deg
    # vivid
    cap = 0.23 if mode == 'light' else 0.19
    return lum_val, min(chr_val, cap, mc), hue_deg


class StudioTheme(Theme):
    """支持 vivid / soft 两种气质、单色 / 多色两种图表系列的主题引擎。"""

    def __init__(self, primary, secondary=None, tertiary=None, neutral='subtle', mode='light',
                 vividness=1.0, contrast='AA', overrides=None, negative=None,
                 series='multi', style='vivid'):
        if style not in STYLES:
            raise ValueError(f'style 只能是 {" / ".join(STYLES)}')
        if series not in SERIES:
            raise ValueError(f'series 只能是 {" / ".join(SERIES)}')
        self.style = style
        self.series = series
        # 低饱和参考色板里的颜色本身就是调好的，用作主色时不再二次降彩，强调色与图表系列 1 保持一致。
        self.curated = style == 'soft' and primary.lstrip('#').upper() in [l[0] for l in SERIES_PRESETS['soft'].values()] + list(SERIES_BASE['soft'])
        self.spec = STYLE_SPEC[style]
        self._ordered_cache = None
        # 低彩度主色（莫兰迪、雾感、灰）：热力、数据条、正负差额、强调色块的彩度跟主色走，不再按明快拉满；
        # 灰色主色的数据色用石板灰，不退回默认蓝。
        chr_0 = oklch(primary)[1]
        # 预设主色（青松、湖蓝这类本身彩度就低的）用预设自己的色板，只有自定义主色和石墨灰走邻近色。
        self.preset = primary.lstrip('#').upper() in PRESET_PRIMARIES
        self.low = style == 'vivid' and chr_0 < LOW_CHROMA and (chr_0 < ACHROMATIC or not self.preset)
        self.low_cmax = max(chr_0 * 1.7, 0.06 if chr_0 >= ACHROMATIC else 0.04) if self.low else 1.0
        if self.low and chr_0 < ACHROMATIC:
            self.default_data = LOW_GRAY_DATA
        # 表格颜色（热力、数据条、正负差额）的彩度上限：跟主色走，明快最高 0.12，不再拉到荧光。
        self.table_cmax = self.low_cmax if self.low else (min(max(chr_0, 0.07), 0.12) if style == 'vivid' else 0.09)
        super().__init__(
            primary, secondary=secondary, tertiary=tertiary, neutral=neutral, mode=mode,
            vividness=vividness, contrast=contrast, overrides=overrides, negative=negative,
            harmony='mono' if series == 'mono' else 'analogous',
        )

    def categorical(self, k=8, harmony=None):
        """图表系列色。多色：主色（及第二、三品牌色）打头，其余按参考色板顺序补齐；单色：主色一个色相分深浅。"""
        h = harmony or self.series
        if h == 'mono':
            return super().categorical(k, 'mono') if k <= 8 else self.ladder(k)
        if h != 'multi':
            raise ValueError(f'series 只能是 {" / ".join(SERIES)}')
        if k < 1:
            raise ValueError('系列数至少 1')
        out = list(self._ordered())
        i = 0
        while len(out) < k:
            # 超出色板长度时沿用同一顺序，逐轮压暗一档（深色模式提亮）；撞色就换一档明度。
            lum_val, chr_val, hue_deg = oklch(out[i % len(out)])
            sign = -1 if self.mode == 'light' else 1
            first = to_hex(lum_val + sign * 0.09, min(chr_val, max_chroma(lum_val + sign * 0.09, hue_deg)), hue_deg)
            if 0.30 <= lum_val + sign * 0.09 <= 0.93 and all(de(first, x) >= 0.05 for x in out):
                out.append(first)
            else:  # 这一档撞色：同色相里挑离已有颜色最远的明度
                cands = [to_hex(L2, min(chr_val, max_chroma(L2, hue_deg)), hue_deg) for L2 in (0.34 + 0.04 * j for j in range(15))]
                out.append(max(cands, key=lambda c: min(de(c, x) for x in out)))
            i += 1
        return out[:k]

    def _series_fit(self, hx, curated, anchor=False):
        """参考色板原色只做深色适配；用户自定义色先按当前气质调校，避免低饱和预设里冒出荧光色。
        预设色板里的近黑锚点（L 0.26 左右）浅色下原样保留；深色模式下 anchor=True 的深色锚点翻成浅色锚点，
        其余暗色按比例抬进 0.60–0.69，不再一律钳到 0.60 挤成一档。"""
        lum_val, chr_val, hue_deg = oklch(hx)
        if not curated:
            lum_val, chr_val, hue_deg = _temper_chroma(lum_val, chr_val, hue_deg, self.style, self.mode)
        if self.mode == 'light':
            lum_val = min(max(lum_val, 0.24 if curated else 0.40), 0.90)
        elif lum_val < 0.42 and anchor:
            lum_val, chr_val = 0.93 - (lum_val - 0.20) * 0.4, min(chr_val, 0.05)
        elif lum_val < 0.60:
            lum_val = 0.60 + max(lum_val - 0.42, 0) * 0.5
        else:
            lum_val = min(lum_val, 0.92)
        return to_hex(lum_val, min(chr_val, max_chroma(lum_val, hue_deg)), hue_deg)

    def _ordered(self):
        if self._ordered_cache is None:
            base = series_palette(self.primary, self.style)
            brand_in = [hx.upper() for hx in (self.primary, getattr(self, 'secondary', None),
                                              getattr(self, 'tertiary', None)) if hx]
            if self.preset and not self.low and all(hx in base for hx in brand_in):
                # 直接用预设：保持人工排好的顺序，只做深色适配，适配后撞色的那一档去掉。
                out = []
                for i, hx in enumerate(base):
                    c = self._series_fit(hx, True, anchor=i > 0)
                    if all(de(c, x) >= 0.045 for x in out):
                        out.append(c)
                self._ordered_cache = out
                return out
            picks = []
            for hx in (self.primary, getattr(self, 'secondary', None), getattr(self, 'tertiary', None)):
                if hx and hx.upper() not in [p for p, _ in picks]:
                    c = self._series_fit(hx, hx.upper() in base)
                    if all(de(c, x) >= SERIES_MIN_DE for _, x in picks):
                        picks.append((hx.upper(), c))
            brand = [c for hx, c in picks if hx not in base]
            hue_0, chr_0 = oklch(picks[0][1])[2], oklch(picks[0][1])[1]
            n_brand = len(picks)
            later = []
            for hx in base:
                # 参考色板内部的间距已经调好，只跳过品牌色本身和与自定义品牌色撞色的那一档。
                if hx in [p for p, _ in picks + later]:
                    continue
                c = self._series_fit(hx, True, anchor=True)
                if any(de(c, x) < SERIES_MIN_DE for x in brand) or any(de(c, x) < 0.045 for _, x in picks + later):
                    continue
                lum_val, chr_val, hue_deg = oklch(c)
                # 前三个系列要一眼分开：与主色色相相近的参考色往后放。
                if len(picks) < 3 and chr_val > 0.05 and chr_0 > 0.05 and abs(hue_diff(hue_deg, hue_0)) < 45:
                    later.append((hx, c))
                    continue
                picks.append((hx, c))
                if len(picks) >= 3 and later:
                    picks.extend(later)
                    later = []
            picks.extend(later)
            out = [c for _, c in picks]
            if self.low:
                out = self._tone_down(out, n_brand)
            elif self.style == 'vivid' and not self.preset:
                out = self._budget(out, n_brand)
            self._ordered_cache = out
        return self._ordered_cache

    def _budget(self, out, n_brand):
        """彩度配额：品牌色原样保留并计数，之后的高彩度色超出配额就压到 BUDGET_C（明度、色相不变），
        压完和前面撞色的去掉。"""
        used = sum(oklch(c)[1] >= HIGH_C for c in out[:n_brand])
        res = list(out[:n_brand])
        for c in out[n_brand:]:
            lum_val, chr_val, hue_deg = oklch(c)
            if chr_val >= HIGH_C:
                if used < HIGH_BUDGET:
                    used += 1
                else:
                    c = to_hex(lum_val, min(BUDGET_C, max_chroma(lum_val, hue_deg)), hue_deg)
            if all(de(c, x) >= 0.045 for x in res):
                res.append(c)
        return res

    def _tone_down(self, out, n_brand):
        """主色是莫兰迪、雾感这类低彩度色时改用邻近色：品牌色后面补一个主色同色系的深色锚点
        （参考图里的黑、藏青、茄紫），其余系列取主色色相 ±50° 内、彩度跟主色走的中浅色，
        每次挑与已选颜色差得最远的一个，前几个系列一眼能分开。"""
        lum_0, chr_0, hue_0 = oklch(self.primary)
        gray = chr_0 < 0.03
        if gray:  # 灰色没有色相，邻近色取冷灰蓝
            hue_0, chr_c = 250.0, 0.035
        else:
            chr_c = min(max(chr_0 * 1.1, 0.045), 0.085)
        lum_a = 0.36 if self.mode == 'light' else 0.92
        chr_a = 0.0 if gray else min(max(chr_0 * 0.9, 0.035), 0.055 if self.mode == 'light' else 0.035)
        head = list(out[:n_brand])
        anchor = to_hex(lum_a, min(chr_a, max_chroma(lum_a, hue_0)), hue_0)
        if all(de(anchor, x) >= SERIES_MIN_DE for x in head):
            head.append(anchor)
        cand = [to_hex(lum_val, min(chr_c, max_chroma(lum_val, (hue_0 + d) % 360)), (hue_0 + d) % 360)
                for d in range(-50, 51, 10) for lum_val in (0.62 + 0.25 * i / 6 for i in range(7))]
        while len(head) < 14 and cand:
            best = max(cand, key=lambda c: min(de(c, x) for x in head))
            if min(de(best, x) for x in head) < 0.035:
                break
            head.append(best)
            cand.remove(best)
        return head

    def sequential_multi(self, n=3):
        """多色相顺序色（热力图用）：浅端偏向黄 / 青，深端落在主色，亮度单调，类似 YlGnBu。"""
        src = self._ordered()[0]
        if oklch(src)[1] < ACHROMATIC:  # 灰色主色没有色相，热力改按石板灰走，不落到暖黄
            src = getattr(self, 'default_data', LOW_GRAY_DATA)
        lum_1, chr_1, hue_1 = oklch(src)
        light = self.mode == 'light'
        # 浅色：浅端偏黄（YlGnBu 式）；深色：暗端偏靛紫（magma / viridis 式），暗黄会发橄榄、发土。
        d = hue_diff(hue_1, 100.0 if light else 275.0)
        if abs(d) < 25:
            h_lo, h_hi = (hue_1, hue_1 - 45) if light else (hue_1 - 50, hue_1)
        else:
            h_lo, h_hi = hue_1 + max(-60.0, min(60.0, d)), hue_1
        lum_a, lum_b = (0.93, min(max(lum_1, 0.42), 0.58)) if light else (0.34, max(lum_1, 0.70))  # 近黑主色的热力深端不压到 0.42 以下，免得满屏黑块
        c_cap = min(0.09 if self.style == 'soft' else 0.20, self.table_cmax)
        out = []
        for i in range(n):
            t = i / max(n - 1, 1)
            lum_val = lum_a + (lum_b - lum_a) * t
            hue_deg = (h_lo + hue_diff(h_lo, h_hi) * t) % 360
            chr_val = min((0.05 + (max(chr_1, 0.10) - 0.05) * t), c_cap, max_chroma(lum_val, hue_deg) * 0.95)
            # 与单色热力同一套取字规则：必要时微调底色亮度，保证格内日期 ≥ 4.5:1。
            bg, fg, _ = fill_with_text(lum_val, chr_val, hue_deg, max(self.min_text, 4.5), prefer_light_below=0.64, max_shift=0.06)
            out.append({'bg': bg, 'fg': fg})
        return out

    def _neutral(self):
        lum_p, chr_p, hue_p = self.p_lch
        tbl = STYLE_NEUTRALS[self.style][self.mode]
        nv = self.neutral
        if nv in NEUTRAL_LEVEL:
            base = 0.018 * (NEUTRAL_LEVEL[nv] / NEUTRAL_LEVEL['subtle']) * min(1.0, chr_p / 0.12)
            if self.style == 'soft':
                base = max(base, 0.008)

            def hue_of(lum_val):
                return self.ramp.at_lum(lum_val)[2]
        else:
            nl = oklch(nv)
            lum_s, shape = neutral_curves(())
            kk = min(range(len(STEPS)), key=lambda i: abs(lum_s[i] - nl[0]))
            base = nl[1] / max(shape[kk], 1e-6) * 0.8

            def hue_of(_lum_val):
                return nl[2]
        self.neutral_c = base
        r = self.roles
        for name, (lum_val, f) in tbl.items():
            r[name] = to_hex(lum_val, base * f, hue_of(lum_val))
        if self.mode == 'light':
            r['surface'] = 'FFFFFF'
        surf = [r[k] for k in ('canvas', 'surface', 'surface-2', 'surface-sunken')]
        dark = self.mode == 'light'
        for name in ('text', 'text-2', 'text-3'):
            lum_val, f = tbl[name]
            bgs = surf + ([r['fill']] if name != 'text-3' else [])
            r[name] = fit_lum(lum_val, base * f, hue_of(lum_val), bgs, self.min_text, darker=dark)
        self.neutral_hue_of = hue_of
        lum_o = 0.82 if self.mode == 'light' else 0.48
        r['series-other'] = to_hex(lum_o, max(base, 0.006) * 1.1, hue_of(lum_o))

    def cap_chr(self, hue_deg):
        step = self.spec['fill_step'][self.mode]
        c = tw_at(hue_deg, step)[1] * self.spec['fill_c_mul'][self.mode]
        return min(c, self.spec['cmax'][self.mode], self.low_cmax)

    def zone(self, lum_val, chr_val, hue_deg, ramp):
        spec = self.spec
        mode = self.mode
        lum_tw, _ = tw_at(hue_deg, spec['fill_step'][mode])
        hi = min(lum_tw + (0.05 if mode == 'light' else 0.06), spec['fill_l_cap'][mode])
        lo = spec['fill_l_lo'][mode]
        lum_t = min(max(lum_val, lo), hi)
        chr_0 = chr_val
        if lum_t != lum_val:
            lum_val, chr_val, hue_deg = ramp.at_lum(lum_t)
            chr_val = min(chr_val, chr_0)
            if isinstance(ramp, WarmRamp):
                hue_deg = min(hue_deg, 74.0)
                if self.style != 'soft':
                    chr_val = max(chr_val, 0.86 * max_chroma(lum_val, hue_deg))
        lum_val, chr_val, hue_deg = _temper_chroma(lum_val, chr_val, hue_deg, self.style, mode)
        if mode == 'light':
            # 保持填充在大标题横幅/按钮上既明快又够读数
            lum_val = min(max(lum_val, lo), spec['fill_l_cap'][mode])
        return lum_val, min(chr_val, self.cap_chr(hue_deg), max_chroma(lum_val, hue_deg)), hue_deg

    def negative_hue(self):
        """正负差额的负端不再落到默认的暖棕 / 冷灰，改取正端色相 ±60–120° 里最近的一个，
        要求和正端色差 ≥ 0.09、红绿色弱下 ≥ 0.06；都达不到（灰色主色）就取色弱下最分得开的。"""
        if self.negative:
            return super().negative_hue()
        if getattr(self, '_neg_h', None) is not None:
            return self._neg_h
        lum_e = DIV_END[self.mode]
        pos = self.diverging_pos_end()
        hue_0 = oklch(pos)[2]
        cands = []
        for d in (60, -60, 70, -70, 80, -80, 90, -90, 100, -100, 110, -110, 120, -120):
            h = (hue_0 + d) % 360
            if 70 <= h <= 125:  # 橄榄、卡其在端点亮度上发脏
                continue
            c = to_hex(lum_e, min(self.negative_chroma(), max_chroma(lum_e, h)), h)
            cvd = min(de_cvd(pos, c, 'deutan'), de_cvd(pos, c, 'protan'))
            brown = 25 <= h <= 75  # 暖橙色相在端点亮度上就是棕
            cands.append((h, de(pos, c), cvd, brown))
        # 先找不发棕、色弱下 ≥ 0.06 的；再放宽到 0.05；还不行才接受棕色；都不行取色弱下最分得开的
        best = next((h for rule in ((0.06, False), (0.05, False), (0.06, True))
                     for h, delta_tmp, cvd, brown in cands if delta_tmp >= 0.09 and cvd >= rule[0] and (rule[1] or not brown)),
                    None)
        if best is None:
            best = max(cands, key=lambda x: x[2])[0]
        self._neg_h = best
        return self._neg_h

    def negative_chroma(self):
        if self.negative:
            return super().negative_chroma()
        return self.low_cmax if self.low else min(self.table_cmax, 0.10)

    def div_cap_chr(self, hue_deg):
        return min(self.cap_chr(hue_deg), self.table_cmax)

    def _accent(self):
        r, mode = self.roles, self.mode
        lum_p, chr_p, hue_p = self.p_lch
        r['brand'] = self.primary
        lum_acc, chr_acc, hue_acc = (lum_p, chr_p, hue_p) if self.curated else _temper_chroma(lum_p, chr_p, hue_p, self.style, mode)
        # 在中亮色上放白字时允许微调 0.055 亮度，避免 0D9488 / 6B8CAE 这类好看的中亮色被迫配黑字。
        free_sh = 0.055 if mode == 'light' else 0.045
        bg, fg, _ = fill_with_text(lum_acc, chr_acc, hue_acc, self.min_text, prefer_light_below=0.68, free_shift=free_sh)
        r['accent'], r['on-accent'] = bg, fg

        if chr_p < ACHROMATIC and mode == 'light' and lum_p > 0.80:
            fbg = r['text']
            ffg = text_on(fbg, oklch(fbg)[2], self.min_text, chr_val=0.01)
        else:
            zone_lum, zone_chr, zone_hue = (min(lum_p, self.spec['fill_l_cap'][mode]), chr_p, hue_p) if self.curated else self.zone(lum_p, chr_p, hue_p, self.ramp)
            is_bright_yellow = 65 <= (zone_hue % 360) <= 115 and zone_lum >= 0.72
            if is_bright_yellow:
                fbg, ffg, _ = fill_with_text(zone_lum, zone_chr, zone_hue, self.min_text, prefer_light_below=0.66, max_shift=0.06, free_shift=0.03)
            elif self.style == 'soft' and chr_p >= ACHROMATIC and mode == 'light':
                fbg, ffg, _ = fill_with_text(zone_lum, zone_chr, zone_hue, self.min_text, prefer_light_below=0.69, max_shift=0.14, free_shift=0.11)
            else:
                fbg, ffg, _ = fill_with_text(zone_lum, zone_chr, zone_hue, self.min_text, prefer_light_below=0.71, max_shift=0.11, free_shift=0.09)
        r['accent-fill'], r['on-accent-fill'] = fbg, ffg
        lum_a = oklch(fbg)[0]
        r['accent-strong'] = self.ramp.hex(lum_a - 0.05 if oklch(ffg)[0] > lum_a else lum_a + 0.05) if lum_a > 0.1 else fbg

        sub_l = self.spec['subtle_l'][mode]
        sub_cmax = self.spec['subtle_cmax'][mode]
        if mode == 'light':
            lum_s = max(sub_l, min(0.972, lum_p + 0.05))
        else:
            lum_s = min(sub_l, max(oklch(r['surface'])[0] + 0.05, lum_p - 0.22))
        if mode == 'light' and isinstance(self.ramp, WarmRamp):
            lum_s = max(lum_s, 0.962)
        lum_sub, chr_sub, hue_sub = self.ramp.at_lum(lum_s)
        r['accent-subtle'] = to_hex(lum_sub, min(chr_sub * (0.72 if self.style == 'soft' else 1.0), sub_cmax), hue_sub)
        lum_0, chr_0, hue_0 = self.ramp.at_lum(0.42 if mode == 'light' else 0.95)
        c_sub_txt = min(chr_0, 0.075 if self.style == 'soft' else SUB_TEXT_C)   # 表头字是深色低彩，不是第二个强调色
        r['on-accent-subtle'] = fit_lum(
            lum_0, c_sub_txt * (1 if mode == 'light' else 0.25), hue_0,
            [r['accent-subtle']], max(STRONG_TEXT, self.min_text), darker=mode == 'light',
        )

        target = max(ACCENT_TEXT[mode], self.min_text)
        bgs = [r[k] for k in ('canvas', 'surface', 'surface-2', 'surface-sunken')]
        lum_1 = min(lum_p, 0.62) if mode == 'light' else max(lum_p, 0.72)
        lum_1, chr_1, hue_1 = self.ramp.at_lum(lum_1)
        if self.style == 'soft':
            chr_1 = min(chr_1, 0.082)
        warm = isinstance(self.ramp, WarmRamp) and self.style != 'soft'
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

        if isinstance(self.data_ramp, WarmRamp) and self.style != 'soft':
            lum_bg = 0.92 if mode == 'light' else 0.40
            lum_bg, chr_bg, hue_bg = self.data_ramp.at_lum(lum_bg)
            r['databar'] = to_hex(lum_bg, min(self.data_ramp.floor(lum_bg, 0, hue_bg, self.vividness), 0.075), hue_bg)   # 黄色彩度看着低，比其他色相多给一点
        else:
            lum_bg, chr_bg, hue_bg = self.data_ramp.at_lum(0.885 if mode == 'light' else 0.40)
            bar_c = min(0.048 if self.style == 'soft' else 0.062, self.table_cmax)
            r['databar'] = to_hex(lum_bg, min(chr_bg * (1 if mode == 'light' else 0.65), bar_c), hue_bg)
        r['databar-strong'] = r['accent'] if self.data_seed == self.primary else self.data_seed
        r['focus'] = r['accent']

    def _status(self):
        r, mode = self.roles, self.mode
        self.status_hues = {}
        st_cmax = self.spec['status_cmax']
        danger_frac = self.spec['danger_frac']
        step_num = self.spec['status_step'][mode]
        for name, (base, band) in STATUS.items():
            hue_deg = self.harmonized_hue(base, band)
            self.status_hues[name] = hue_deg
            if self.style == 'soft':
                frac = 0.45 if name != 'danger' else danger_frac
                cap = 0.098 if name == 'danger' else st_cmax
            else:
                frac = danger_frac if name == 'danger' else (0.86 if self.style == 'vivid' else 0.76)
                cap = (0.20 if self.style == 'vivid' else 0.16) if name == 'danger' else st_cmax
            lch = hue_ramp(hue_deg, chroma_frac=frac)
            lch = [(lum_val, min(chr_val, cap), h) for lum_val, chr_val, h in lch]
            if name == 'warning':
                lch = [(lum_val, chr_val, min(h, band[1]) if lum_val < 0.95 else h) for lum_val, chr_val, h in lch]
            ramp = Ramp(lch)
            self.scales[name] = {s: to_hex(*p) for s, p in zip(STEPS, lch)}
            idx = STEPS.index(400) if name == 'warning' else STEPS.index(step_num)
            bg, fg, _ = fill_with_text(*lch[idx], self.min_text, prefer_light_below=0.66, free_shift=0.04)
            r[name] = bg
            r[f'on-{name}'] = fg
            sub_l = 0.964 if mode == 'light' else 0.275
            sub_cm = 0.48 if self.style == 'soft' else 0.60
            r[f'{name}-subtle'] = ramp.hex(sub_l, sub_cm)
            bgs = [r[k] for k in ('canvas', 'surface', 'surface-2')] + [r[f'{name}-subtle']]
            lum_0 = 0.50 if mode == 'light' else 0.80
            r[f'{name}-text'] = fit_lum(
                *ramp.at_lum(lum_0), bgs,
                max(ACCENT_TEXT[mode] if mode == 'light' else 6.0, self.min_text),
                darker=mode == 'light',
            )
            lum_r, chr_r, hue_r = ramp.at_lum(0.84 if mode == 'light' else 0.44)
            r[f'{name}-bar'] = to_hex(lum_r, min(chr_r, STATUS_BAR_C[self.style]), hue_r)   # 进度条 / 数据条是大面积色，压彩度

    def sequential(self, n=5, source='primary'):
        if not 2 <= n <= 7:
            raise ValueError('sequential 档数 2–7')
        key = (n, source)
        if key in self._seq_cache:
            return self._seq_cache[key]
        if source == 'primary':
            ramp = self.data_ramp
        else:
            ramp = self.ramp_of(oklch(getattr(self, source)))
        mode = self.mode
        lum_0, lum_1 = self.spec['seq_range'][mode]
        col_0, col_1 = (0.68, 1.0) if mode == 'light' else (0.65, 1.0)
        empty = self.roles['fill']
        light = mode == 'light'
        dark_txt = ramp.at_lum(0.38 if light else 0.97)
        c_cap = min(self.spec['cmax'][mode], self.table_cmax)

        def cells_at(lum_start, lum_end, param_tmp):
            out = []
            for i in range(n):
                t = i / (n - 1)
                lum_val = lum_start + (lum_end - lum_start) * (t ** param_tmp)
                lum_r, chr_val, hue_deg = ramp.at_lum(lum_val)
                chr_val = chr_val * (col_0 + (col_1 - col_0) * t)
                if self.style == 'soft':
                    _, chr_val, hue_deg = _temper_chroma(lum_r, chr_val, hue_deg, 'soft', mode)
                    chr_val = chr_val * (0.45 + 0.55 * t)
                else:
                    chr_val = warm_floor(ramp, lum_r, chr_val, hue_deg, 1.0)
                bg = to_hex(lum_r, min(chr_val, max_chroma(lum_r, hue_deg), c_cap), hue_deg)
                lum_b, chr_b, hue_b = oklch(bg)
                bg2, fg, _ = fill_with_text(lum_b, chr_b, hue_b, max(self.min_text, 4.5), prefer_light_below=0.64,
                                            max_shift=0.05, dark_chr=min(dark_txt[1], 0.11))
                out.append({'bg': bg2, 'fg': fg})
            return out

        def ok(cells):
            cols = [c['bg'] for c in cells]
            return de(cols[0], empty) >= SEQ_EMPTY_DE and min(de(a, b) for a, b in zip(cols, cols[1:])) >= SEQ_STEP_DE

        p = SEQ_POWER[mode]
        for _ in range(60):
            cells = cells_at(lum_0, lum_1, p)
            if ok(cells):
                break
            if de(cells[0]['bg'], empty) < SEQ_EMPTY_DE:
                lum_0 += -0.005 if light else 0.005
            elif p > 1.0:
                p -= 0.1
            elif (lum_1 > 0.42 if light else lum_1 < 0.78):
                lum_1 += -0.01 if light else 0.01
            else:
                break
        out = []
        for c in cells:
            bg2, fg = c['bg'], c['fg']
            lum_b = oklch(bg2)[0]
            if contrast(fg, bg2) < STRONG_TEXT and self.min_text < STRONG_TEXT:
                darker = oklch(fg)[0] < lum_b
                lum_t, chr_t, hue_t = ramp.at_lum(0.40 if darker else 0.97)
                if self.style == 'soft':
                    chr_t = min(chr_t, 0.075)
                fg2 = fit_lum(lum_t, chr_t if darker else min(chr_t, 0.03), hue_t, [bg2], STRONG_TEXT, darker=darker)
                if contrast(fg2, bg2) >= STRONG_TEXT and (oklch(fg2)[0] < oklch(bg2)[0]) == darker:
                    fg = fg2
            out.append({'bg': bg2, 'fg': fg})
        self._seq_cache[key] = out
        return out

    def ladder(self, n=10, lo=None, hi=None, ease=1.0):
        a, b = self.spec['ladder_range'][self.mode]
        a, b = (a if lo is None else lo), (b if hi is None else hi)
        c_cap = min(self.spec['cmax'][self.mode], self.low_cmax)
        out = []
        for i in range(n):
            lum_val = a + (b - a) * (i / max(n - 1, 1)) ** ease
            lum_r, chr_val, hue_deg = self.data_ramp.at_lum(lum_val)
            if self.style == 'soft':
                _, chr_val, hue_deg = _temper_chroma(lum_r, chr_val, hue_deg, 'soft', self.mode)
                # 越浅越柔和，保持层次
                chr_val = chr_val * (1.0 - 0.45 * (i / max(n - 1, 1)))
            else:
                chr_val = warm_floor(self.data_ramp, lum_r, chr_val, hue_deg, 1.0)
            out.append(to_hex(lum_r, min(chr_val, max_chroma(lum_r, hue_deg), c_cap), hue_deg))
        return out

    def _cat_seed(self, seed_hex, ramp, band):
        """把用户输入的品牌色适配到当前风格与明快亮度带内，不轻易压暗。"""
        lum_val, chr_val, hue_deg = oklch(seed_hex)
        lo, hi = band
        if not (lo <= lum_val <= hi and chr_val >= 0.045):
            lum_val, chr_val, hue_deg = ramp.at_lum(min(max(lum_val, lo + 0.03), hi - 0.03))
        lum_val, chr_val, hue_deg = _temper_chroma(lum_val, chr_val, hue_deg, self.style, self.mode)
        lum_val = min(max(lum_val, lo), hi)
        chr_val = min(chr_val, self.spec['cmax'][self.mode], max_chroma(lum_val, hue_deg) * 0.96)
        return (lum_val, chr_val, hue_deg)

    def _cat_family(self, mono=False):
        mode = self.mode
        spec = self.spec
        warm = isinstance(self.data_ramp, WarmRamp)
        lo, hi = (spec['cat_band_warm'] if warm else spec['cat_band'])[mode]
        if warm and mono and self.style != 'soft':
            lo = 0.50
        cmax = spec['cmax'][mode]
        cfactor = spec['cfactor']

        step_1 = self._cat_seed(self.data_seed, self.data_ramp, (lo + 0.04, hi - 0.04))
        fams = [{'ramp': self.data_ramp, 'H': step_1[2], 'C': step_1[1], 'n': 1, 'sat': saturated(self.d_lch)}]
        chosen = [step_1 + (0,)]

        # 多品牌色：色相已明显分开（≥ 28°）时忠实保留用户输入色的明快度，不再踢到极暗 L=0.38！
        if not mono:
            for key in ('secondary', 'tertiary'):
                hx = getattr(self, key)
                if not hx or hx == self.data_seed or oklch(hx)[1] < 0.035:
                    continue
                ramp = Ramp([oklch(v) for v in self.scales[key].values()])
                if is_yellow(oklch(hx)) and self.style != 'soft':
                    ramp = WarmRamp(ramp)
                lum_val, chr_val, hue_deg = self._cat_seed(hx, ramp, (lo, hi))
                hue_clear = all(abs(hue_diff(hue_deg, c[2])) >= 28.0 for c in chosen)
                if not hue_clear and min(abs(lum_val - c[0]) for c in chosen) < 0.095:
                    grid = [lo + i * 0.005 for i in range(int((hi - lo) / 0.005) + 1)]
                    lum_t = max(grid, key=lambda x: (min(abs(x - c[0]) for c in chosen), -abs(x - lum_val)))
                    lum_val, chr_val, hue_deg = ramp.at_lum(lum_t)
                    lum_val, chr_val, hue_deg = _temper_chroma(lum_val, chr_val, hue_deg, self.style, mode)
                same = [f for f in fams if abs(hue_diff(f['H'], hue_deg)) < 34]
                if same:
                    fi = fams.index(same[0])
                else:
                    fams.append({'ramp': ramp, 'H': hue_deg, 'C': min(chr_val, cmax), 'n': 0, 'sat': saturated(oklch(hx))})
                    fi = len(fams) - 1
                fams[fi]['n'] += 1
                chosen.append((lum_val, min(chr_val, cmax, max_chroma(lum_val, hue_deg) * 0.96), hue_deg, fi))

        danger_h = self.status_hues['danger']

        def bad_hue(hue_deg, fam, lum_val=0.65):
            hue_deg %= 360
            if 98 <= hue_deg <= 138 and not 98 <= fam['H'] % 360 <= 138:
                return True
            # 中暗档的 35°–72° 容易发褐/发泥，非本族或向褐漂移时避开
            if lum_val < 0.60 and 42 <= hue_deg <= 74 and not (42 <= fam['H'] % 360 <= 74):
                return True
            return abs(hue_diff(hue_deg, danger_h)) < 12 and abs(hue_diff(fam['H'], danger_h)) > 30

        for f in fams:
            f['dir'] = min((1, -1), key=lambda d: sum(bad_hue(f['H'] + d * o, f) for o in (12, 20, 30)))

        grid = [lo + i * 0.005 for i in range(int((hi - lo) / 0.005) + 1)]
        mid_lo, mid_hi = lo + 0.03, hi - 0.01

        def lab(lum_val, chr_val, hue_deg):
            return (lum_val, chr_val * math.cos(math.radians(hue_deg)), chr_val * math.sin(math.radians(hue_deg)))

        def sep(a, b):
            pa, pb = lab(*a[:3]), lab(*b[:3])
            return math.sqrt((1.35 * (pa[0] - pb[0])) ** 2 + (pa[1] - pb[1]) ** 2 + (pa[2] - pb[2]) ** 2)

        offsets4 = (0, 12, -12, 20)
        while len(chosen) < 8:
            i = len(chosen)
            fi = min(range(len(fams)), key=lambda j: (fams[j]['n'], j))
            f = fams[fi]
            same_fam = [c for c in chosen if c[3] == fi]
            all_lum = [c[0] for c in chosen]
            same_lum = [c[0] for c in same_fam]
            fw = isinstance(f['ramp'], WarmRamp)
            best = None
            pool = []

            for flip in ((1, -1) if i < 4 and not mono else (1,)):
                if best is not None:
                    break
                for lum_val in grid:
                    if same_lum and min(abs(lum_val - x) for x in same_lum) < (0.105 if len(same_lum) < 3 else 0.07):
                        continue
                    if len(fams) == 1 and i < 4 and min(abs(lum_val - x) for x in all_lum) < 0.09:
                        continue
                    lum_r, chr_r, hue_r = f['ramp'].at_lum(lum_val)
                    # 暖红/玫瑰/橙在偏暗档少往褐黄漂移，优先往清爽亮档或偏冷红/莓红走；
                    # 第 5+ 个系列在多族下紧贴本族色相（±18°），不漂成突兀的砖褐。
                    if not mono and lum_val < 0.62 and (0 <= f['H'] % 360 <= 64 or f['H'] % 360 >= 340):
                        offs = [0, -10, -16, 8]
                    elif mono:
                        offs = [0]
                    elif i < 4:
                        offs = [offsets4[i] * f['dir'] * flip]
                    else:
                        offs = range(-18, 19, 6) if len(fams) > 1 else range(-28, 29, 6)
                    for o in offs:
                        hue_deg = (hue_r + o) % 360
                        if not mono and bad_hue(hue_deg, f, lum_val):
                            continue
                        if fw:
                            if abs(hue_diff(hue_deg, f['H'])) > FAMILY_SPAN:
                                continue
                            hue_deg = min(hue_deg, clean_hmax(lum_val))
                        target_c = f['C'] * cfactor[i]
                        if self.style == 'vivid' and lum_val < 0.64 and f.get('sat'):
                            target_c = max(target_c, min(f['C'] * 0.78, max_chroma(lum_val, hue_deg) * 0.72))
                        lum_target, chr_target, hue_target = _temper_chroma(lum_val, target_c, hue_deg, self.style, mode)
                        if same_lum and min(abs(lum_target - x) for x in same_lum) < (0.065 if len(same_lum) < 3 else 0.04):
                            continue
                        chr_target = min(chr_target, max_chroma(lum_target, hue_target) * 0.94, cmax)
                        if fw and self.style != 'soft':
                            chr_target = min(f['ramp'].floor(lum_target, chr_target, hue_target, 1.0), max_chroma(lum_target, hue_target) * 0.95)
                        hx_cand = to_hex(lum_target, chr_target, hue_target)
                        if self.style != 'soft' and f.get('sat') and mud(*oklch(hx_cand)):
                            continue
                        c = (lum_target, chr_target, hue_target, fi)
                        sc = min(sep(c, x) for x in chosen) - 0.0007 * abs(o)
                        # 暖橙/琥珀族尽量留在 L≥0.60 的明快橙区间，不压成砖红或暗褐
                        if self.style == 'vivid' and 32 <= f['H'] % 360 <= 85 and lum_target < 0.61:
                            sc -= (0.61 - lum_target) * 0.75
                        if lum_target < mid_lo:
                            sc -= (mid_lo - lum_target) * 0.35
                        if lum_target > mid_hi:
                            sc -= (lum_target - mid_hi) * 0.20
                        # 同族之间有意识一亮一中交替，增强视觉呼吸感
                        if same_lum and len(same_lum) == 1:
                            # 第一支在 0.58 左右时，第二支优先往亮处（+0.15~+0.20）走，更清爽！
                            if same_lum[0] < 0.67 and lum_target > same_lum[0]:
                                sc += 0.025
                            elif same_lum[0] >= 0.72 and lum_target < same_lum[0]:
                                sc += 0.025
                        pool.append((sc, c))
                        if best is None or sc > best[0]:
                            best = (sc, c)

            if i == 4 and pool:
                hexes = [to_hex(*x[:3]) for x in chosen]

                def cvd_min(chr_tmp):
                    hue_tmp = to_hex(*chr_tmp[:3])
                    return min(min(de_cvd(hue_tmp, x, 'deutan'), de_cvd(hue_tmp, x, 'protan')) for x in hexes)

                top = sorted(pool, key=lambda x: -x[0])[:30]
                best = max(top, key=lambda x: x[0] + min(0.0, 1.5 * (cvd_min(x[1]) - 0.042)))

            if best is None:
                ref_lum = same_lum or all_lum
                grid_ok = max(grid, key=lambda x: min(abs(x - y) for y in ref_lum))
                lum_r, chr_r, hue_r = f['ramp'].at_lum(grid_ok)
                lum_target, chr_target, hue_target = _temper_chroma(grid_ok, f['C'] * cfactor[i], hue_r, self.style, mode)
                best = (0, (lum_target, min(chr_target, max_chroma(lum_target, hue_target) * 0.92, cmax), hue_target, fi))
            chosen.append(best[1])
            f['n'] += 1

        return [to_hex(lum_val, chr_val, hue_deg) for lum_val, chr_val, hue_deg, _ in chosen]


def make_theme(primary, secondary=None, tertiary=None, *, mode='light', series='multi', style='vivid') -> StudioTheme:
    return StudioTheme(primary, secondary=secondary, tertiary=tertiary, mode=mode, series=series, style=style)
