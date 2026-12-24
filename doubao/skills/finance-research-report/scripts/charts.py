# -*- coding: utf-8 -*-
"""
券商研报数据图生成库（matplotlib）。版式按头部券商深度报告的图表习惯固化：

- 主色红 #BC131B（柱/主线），辅色橙 #F85208、米 #D7BB95、浅橙 #F79646、浅粉 #FBE4D5；
- 图内不放标题、不放来源行（标题"图表N："与"资料来源"由 Word 模板的图表框承担）；
- 图例在图上方居中横排、无边框；坐标轴只留左/下两条浅灰线，无网格；
- 规模+增速 = 柱（左轴）+ 折线（右轴，百分比刻度）是标配；
- 柱宽固定 0.5（单系列）/ 0.72（分组总宽），不随数据点多少变瘦变胖；
- 数据标签默认全开：柱顶/线点都标数字，能填的数字都填上；
- 尺寸只有两档：half（双图并排，7.5cm 宽）与 full（单栏通栏，15cm 宽），300dpi 输出。

用法：
    import sys; sys.path.insert(0, "<skill>/scripts")
    import charts
    charts.bar_line(["2021","2022","2023","2024","2025"], [314, 395, 401, 418, 426],
                    "营业总收入（亿元）", growth=True, path="rev.png")          # 增速自动按环比算
    charts.bar_line(x, [5.9, 4.9, 4.6, 8.2, 5.5], "归母净利润（亿元）",
                    line=[-0.1, -0.17, -0.06, 0.78, -0.33], line_label="同比增速（右轴）", path="np.png")
    charts.bars(x, {"300系": [..], "400系": [..], "其他": [..]}, stacked=True, pct100=True, path="mix.png")
    charts.lines(x, {"毛利率": [..], "净利率": [..]}, pct=True, path="margin.png")
    charts.hbar(["公司A", "公司B", ...], [..], path="share.png", highlight="公司B")
    charts.pie({"业务A": 68, "业务B": 20, "业务C": 10, "其他": 2}, path="pie.png")
    charts.combo(x, bars={"收入": [..], "成本": [..]}, lines={"毛利率（右轴）": [..]}, path="combo.png")
    # 画圈标注（讲故事的图）：annotations=[(x标签, "文字"), ...]，传给任何函数

所有函数返回保存路径；size="half"/"full"；labels=True/False 控制数据标签；
pct=True 表示传入的是比例（0.312 → 显示 31.2%），增速/毛利率/份额一律传比例不要传百分数；
fmt 控制数字格式（默认按量级自动：>=100 取整，>=10 一位小数，否则两位）。
"""
import os
import math

import re
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.ticker import FuncFormatter, PercentFormatter  # noqa: E402

# 三处出图（charts.py PNG / Word 原生图表 / 底稿 Excel 图表）共用一套配色与系列顺序：红、深灰、橙、浅灰、浅橙、中灰
RED = "#BC131B"
GREY = "#4D4D4F"
ORANGE = "#ED7D31"
TAN = "#A6A6A6"
LIGHT_ORANGE = "#F4B183"
PINK = "#FBE4D5"
DARK = "#262626"
AXIS = "#BFBFBF"
PALETTE = [RED, GREY, ORANGE, TAN, LIGHT_ORANGE, "#7F7F7F", "#8B1A1A", "#FABE00"]

# 尺寸（英寸）：half 对应 Word 模板双图并排单格 75mm，full 对应通栏 150mm
SIZES = {"half": (3.6, 2.45), "full": (7.2, 2.9), "tall": (3.6, 3.2)}
DPI = 300
# 所有 PNG 图里的文字统一印出 9.5pt（比正文 10.5pt 小一档）：full 画布 7.2in 排进 Word 是 150mm（5.9in），
# 缩放 0.82，所以画布上用 11.6pt；half 画布 3.6in 排 75mm 同样是 0.82。数据图与示意图都用这一个字号。
PRINT_SCALE = (150 / 25.4) / SIZES["full"][0]
BODY_PT = 10.5
IMG_PT = 9.5                             # 所有图片里的文字统一比正文小一点，印出来 9.5pt
DIAG_PT = IMG_PT / PRINT_SCALE           # ≈ 11.6，画布字号
MIN_PT = IMG_PT * 0.9 / PRINT_SCALE      # 实在放不下时的下限（印出 8.5pt），只给表格类兜底
EM_IN = DIAG_PT / 72 * 1.05              # 一个汉字在画布上的宽度（英寸，含 5% 余量）
LINE_IN = DIAG_PT / 72 * 1.35            # 行高（英寸）


def _wrap(text, width_in, fs=None):
    """按可用宽度（英寸）把文本折行，返回行列表；fs 指定字号时按该字号算字宽。
    按字符宽度累加（汉字 1 em、ASCII 0.55 em），可在任意汉字处断行，数字/英文单词不拆开，标点不落行首。"""
    em = (fs or DIAG_PT) / 72 * 1.05
    cap = max(2.0, width_in / em)
    lines = []
    for seg in str(text).split("\n"):
        cur = ""; w = 0.0; i = 0
        while i < len(seg):
            ch = seg[i]
            if ch.isascii() and (ch.isalnum() or ch in ".%,-"):
                j = i
                while j < len(seg) and seg[j].isascii() and (seg[j].isalnum() or seg[j] in ".%,-"):
                    j += 1
                tok = seg[i:j]; tw = 0.55 * len(tok); i = j
            else:
                tok = ch; tw = 1.0 if not ch.isascii() else 0.55; i += 1
            if cur and w + tw > cap and tok not in "，。、；：）》」%":
                lines.append(cur.rstrip()); cur = tok.lstrip(); w = tw
            else:
                cur += tok; w += tw
        lines.append(cur.rstrip() if cur else "")
    return lines


def _fit_pt(width_in, nchars, max_pt=None):
    """让 nchars 个字排进 width_in 英寸所需的最大字号（不超过 max_pt，不低于 8pt）。"""
    max_pt = max_pt or DIAG_PT
    if nchars <= 0:
        return max_pt
    return max(MIN_PT, min(max_pt, width_in * 72 / (nchars * 1.05)))


def _inch_axes(width_in, height_in):
    """返回一张画布和一个坐标系：y 轴单位=英寸（0 在中间），x 轴由调用方设；无留白，示意图专用。"""
    fig = plt.figure(figsize=(width_in, height_in))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.set_ylim(-height_in / 2, height_in / 2)
    return fig, ax

_FONT_PREF = ["Microsoft YaHei", "微软雅黑", "DengXian", "等线", "PingFang SC", "Hiragino Sans GB",
              "Noto Sans CJK SC", "Source Han Sans SC", "WenQuanYi Zen Hei", "SimHei", "Arial Unicode MS"]


_FONT_FILE_HINTS = ("yahei", "msyh", "dengxian", "pingfang", "notosanscjk", "sourcehansans", "wqy", "simhei", "kaiti", "simsun")


def _register_system_cjk_fonts():
    """matplotlib 的字体缓存常常漏掉 .ttc 中文字体，这里按文件名把系统里的中文字体直接注册进来。"""
    import glob
    roots = ["/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.fonts"),
             os.path.expanduser("~/.local/share/fonts"), "C:/Windows/Fonts", "/Library/Fonts", "/System/Library/Fonts"]
    for root in roots:
        for f in glob.glob(os.path.join(root, "**", "*"), recursive=True):
            low = os.path.basename(f).lower()
            if low.endswith((".ttf", ".ttc", ".otf")) and any(h in low for h in _FONT_FILE_HINTS):
                try:
                    font_manager.fontManager.addfont(f)
                except Exception:
                    pass


def _pick_font():
    names = {f.name for f in font_manager.fontManager.ttflist}
    for n in _FONT_PREF:
        if n in names:
            return n
    _register_system_cjk_fonts()
    names = {f.name for f in font_manager.fontManager.ttflist}
    for n in _FONT_PREF:
        if n in names:
            return n
    cjk = [f.name for f in font_manager.fontManager.ttflist if any(h in os.path.basename(f.fname).lower() for h in _FONT_FILE_HINTS)]
    return cjk[0] if cjk else None


FONT = _pick_font()
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ([FONT] if FONT else []) + ["DejaVu Sans"],
    "axes.unicode_minus": False,
    "font.size": DIAG_PT,
    "axes.edgecolor": AXIS,
    "axes.linewidth": 0.6,
    "xtick.color": DARK, "ytick.color": DARK,
    "xtick.labelsize": DIAG_PT, "ytick.labelsize": DIAG_PT,
    "legend.fontsize": DIAG_PT,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
})


# ---------- 内部工具 ----------
def _auto_fmt(vals):
    m = max((abs(v) for v in vals if v is not None and not (isinstance(v, float) and math.isnan(v))), default=0)
    if m >= 100:
        return "{:,.0f}"
    if m >= 10:
        return "{:,.1f}"
    return "{:,.2f}"


def _fmt_val(v, fmt, pct=False):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    if pct:
        return ("{:+.1f}%" if v < 0 else "{:.1f}%").format(v * 100)
    return fmt.format(v)


HALF_MAX, FULL_MAX = 6, 12     # 半栏最多 6 期、通栏最多 12 期（11.6pt 画布字号下刻度与标签不撞的上限）


def _size_for(size, n):
    """按期数决定画布档位：半栏放不下 6 期以上，自动升通栏并提示；通栏超过 12 期提示拆图或改表。"""
    if n > HALF_MAX and size == "half":
        print(f"[charts] {n} 期超过半栏上限 {HALF_MAX}，自动改为通栏（请用 figure 单放，不要 figure_pair）")
        size = "full"
    if n > FULL_MAX:
        print(f"[charts] {n} 期超过通栏上限 {FULL_MAX}，刻度会挤：请拆成两张图、改成年度口径或用 data_table")
    return size


def _new_fig(size, n=None):
    if n is not None:
        size = _size_for(size, n)
    fig, ax = plt.subplots(figsize=SIZES.get(size, SIZES["half"]), layout="constrained")
    _clean_axes(ax)
    return fig, ax


def _clean_axes(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(axis="both", length=2, width=0.5, color=AXIS, pad=2)
    ax.grid(False)
    ax.set_axisbelow(True)


def _legend(ax, handles=None, labels=None, ncol=None):
    if handles is None:
        handles, labels = ax.get_legend_handles_labels()
    if not handles:
        return
    n = len(handles)
    fig = ax.figure
    cands = [ncol] if ncol else sorted({n, math.ceil(n / 2), math.ceil(n / 3), 1}, reverse=True)
    for nc in cands:                       # 实测图例宽度，放不下就换更多行，保证不挤压图区、不出框
        leg = ax.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=nc,
                        frameon=False, handlelength=1.6, handleheight=0.8, columnspacing=1.2,
                        borderaxespad=0.2, borderpad=0)
        fig.canvas.draw()
        if leg.get_window_extent().width <= fig.get_window_extent().width * 0.96:
            break


def _pct_axis(ax, which="y"):
    axis = ax.yaxis if which == "y" else ax.xaxis
    axis.set_major_formatter(PercentFormatter(xmax=1.0, decimals=0))


def _num_axis(ax, which="y"):
    axis = ax.yaxis if which == "y" else ax.xaxis
    axis.set_major_formatter(FuncFormatter(lambda v, _: ("{:,.0f}" if abs(v) >= 10 or v == 0 else "{:,.1f}").format(v)))


def _bar_labels(ax, rects, vals, fmt, pct=False, color=DARK, inside=False, fontsize=DIAG_PT, inside_top=False):
    """inside=True 写在柱子正中（堆叠柱）；inside_top=True 时足够高的柱子把数字写在柱内顶部（白字），
    避免与右轴折线的标签打架（柱线双轴图默认开启）。"""
    lo, hi = ax.get_ylim()
    span = (hi - lo) or 1
    for r, v in zip(rects, vals):
        if v is None:
            continue
        txt = _fmt_val(v, fmt, pct)
        h = r.get_height()
        x = r.get_x() + r.get_width() / 2
        if inside:
            ax.text(x, r.get_y() + h / 2, txt, ha="center", va="center", fontsize=fontsize, color="white")
        elif inside_top and h > 0 and h / span > 0.16:
            ax.annotate(txt, (x, r.get_y() + h), xytext=(0, -2), textcoords="offset points",
                        ha="center", va="top", fontsize=fontsize, color="white")
        elif h >= 0:
            ax.annotate(txt, (x, r.get_y() + h), xytext=(0, 1.5), textcoords="offset points",
                        ha="center", va="bottom", fontsize=fontsize, color=color)
        else:
            ax.annotate(txt, (x, r.get_y() + h), xytext=(0, -1.5), textcoords="offset points",
                        ha="center", va="top", fontsize=fontsize, color=color)


def _line_labels(ax, xs, vals, fmt, pct=False, color=ORANGE, fontsize=DIAG_PT, above=True):
    """折线点标签。相邻两点数值接近时上下交错，避免标签互相压住。"""
    lo, hi = ax.get_ylim(); span = (hi - lo) or 1
    prev = None; flip = False
    keep = None
    valid = [(k, v) for k, v in enumerate(vals) if v is not None]
    if len(valid) > 8:                                        # 点太密：只标首、尾、最高、最低，其余不标
        ks = {valid[0][0], valid[-1][0], max(valid, key=lambda kv: kv[1])[0], min(valid, key=lambda kv: kv[1])[0]}
        keep = ks
    for k, (x, v) in enumerate(zip(xs, vals)):
        if v is None:
            prev = None; continue
        if keep is not None and k not in keep:
            prev = v; continue
        if prev is not None and abs(v - prev) / span < 0.06:
            flip = not flip
        else:
            flip = False
        up = above != flip
        ax.annotate(_fmt_val(v, fmt, pct), (x, v), xytext=(0, fontsize * 0.45 if up else -fontsize * 0.45), textcoords="offset points",
                    ha="center", va="bottom" if up else "top", fontsize=fontsize, color=color,
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.75))
        prev = v


def _headroom(ax, frac=0.18, bottom_frac=0.0):
    lo, hi = ax.get_ylim()
    span = hi - lo
    ax.set_ylim(lo - span * bottom_frac, hi + span * frac)


def _annotate(ax, x_labels, annotations, series_y=None, color=GREY):
    """annotations: [(x标签或索引, 文字) 或 (x, 文字, y)]。画圈 + 引线 + 文字。"""
    if not annotations:
        return
    ylo, yhi = ax.get_ylim()
    for i, a in enumerate(annotations):
        xk, text = a[0], a[1]
        xi = x_labels.index(xk) if xk in x_labels else int(xk)
        y = a[2] if len(a) > 2 else (series_y[xi] if series_y else (ylo + yhi) / 2)
        ax.plot([xi], [y], marker="o", ms=11, mfc="none", mec=color, mew=0.8, zorder=5)
        # 文字框固定放在图区顶部留白带的对侧角落（点在右半区放左上角，反之右上角），用引线指到圈；
        # 顶部 22% 留白是 _headroom 留出来的，那里没有柱顶/折线标签，不会压字
        right = xi <= (len(x_labels) - 1) / 2
        slot = i % 2
        ax.annotate(text, (xi, y), xytext=(0.97 if right else 0.03, 0.97 - 0.11 * slot), textcoords="axes fraction",
                    ha="right" if right else "left", va="top", fontsize=DIAG_PT, color=DARK,
                    bbox=dict(boxstyle="round,pad=0.25", fc="#FFF7F2", ec=TAN, lw=0.5),
                    arrowprops=dict(arrowstyle="-", color=color, lw=0.6, shrinkB=6), zorder=6)


def _resolve_overlaps(fig):
    """出图前最后一道：数据标签 / 注释两两检查像素包围盒，重叠的隐藏后画的那个（保留字号不变，宁可少一个标签也不缩字、不叠字）。
    刻度、图例、坐标轴标题不参与。返回隐藏数量。"""
    try:
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
    except Exception:
        return 0
    texts = []
    for ax in fig.axes:
        for t in ax.texts:
            if t.get_visible() and t.get_text().strip():
                try:
                    texts.append((t, t.get_window_extent(renderer)))
                except Exception:
                    pass
    hidden = 0
    for i in range(len(texts)):
        ti, bi = texts[i]
        if not ti.get_visible():
            continue
        for j in range(i + 1, len(texts)):
            tj, bj = texts[j]
            if not tj.get_visible():
                continue
            # 允许 10% 的轻微贴边，超过才算重叠
            ix = min(bi.x1, bj.x1) - max(bi.x0, bj.x0); iy = min(bi.y1, bj.y1) - max(bi.y0, bj.y0)
            if ix > 0 and iy > 0 and ix * iy > 0.10 * min(bi.width * bi.height, bj.width * bj.height):
                tj.set_visible(False); hidden += 1
    return hidden


def _save(fig, path):
    """固定画布输出：不按内容裁边，同一档（half/full）的所有图像素尺寸完全一致，排进 Word 后大小统一。
    保存前先消除标签重叠（隐藏重叠的标签，不缩字号）。"""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    n = _resolve_overlaps(fig)
    if n:
        print(f"[charts] {os.path.basename(path)}: 隐藏了 {n} 个与别的标签重叠的数据标签")
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    return path


def _growth(vals):
    out = [None]
    for a, b in zip(vals[:-1], vals[1:]):
        out.append(None if (a in (None, 0) or b is None) else b / a - 1)
    return out


# ---------- 公开函数 ----------
def bar_line(x, bars, bar_label, line=None, line_label="同比增速（右轴）", growth=False, path="chart.png",
             size="half", labels=True, fmt=None, line_pct=True, line_fmt=None, bar_color=RED,
             line_color=ORANGE, annotations=None, ylim=None):
    """规模+增速标配图：柱（左轴）+ 折线（右轴）。growth=True 时增速自动按柱子序列环比计算。"""
    x = [str(v) for v in x]
    xs = list(range(len(x)))
    fmt = fmt or _auto_fmt(bars)
    fig, ax = _new_fig(size, len(x))
    rects = ax.bar(xs, [0 if v is None else v for v in bars], width=0.5, color=bar_color, label=bar_label, zorder=3)
    ax.set_xticks(xs, x)
    _num_axis(ax)
    if ylim:
        ax.set_ylim(*ylim)
    if min(v for v in bars if v is not None) >= 0:
        ax.set_ylim(bottom=0)
    has_line = (line is not None) or growth
    has_neg = any(v is not None and v < 0 for v in bars)
    _headroom(ax, 1.2 if has_line else 0.30, 0.28 if has_neg else 0.0)   # 有增速线时柱子只占下 45%，折线走上区；有负柱给底部标签留位
    if labels:
        _bar_labels(ax, rects, bars, fmt)
    handles, lbls = ax.get_legend_handles_labels()
    if growth and line is None:
        line = _growth(bars)
    if line is not None:
        ax2 = ax.twinx()
        _clean_axes(ax2)
        ax2.spines["right"].set_visible(True)
        ax2.spines["left"].set_visible(False)
        ln, = ax2.plot(xs, [float("nan") if v is None else v for v in line], color=line_color, lw=1.3,
                       marker="o", ms=2.6, label=line_label, zorder=4)
        if line_pct:
            _pct_axis(ax2)
        else:
            _num_axis(ax2)
        _headroom(ax2, 0.4, 1.6)                     # 右轴下方留 1.6 倍跨度，折线落在上面 35% 的区域；顶部再留位给标签，不顶到图例
        if labels:
            _line_labels(ax2, xs, line, line_fmt or "{:.1f}", pct=line_pct, color=line_color)
        handles.append(ln)
        lbls.append(line_label)
    _legend(ax, handles, lbls)
    _annotate(ax, x, annotations, series_y=bars)
    return _save(fig, path)


def combo(x, bars=None, lines=None, path="chart.png", size="half", labels=True, fmt=None, stacked=False,
          lines_pct=True, line_fmt=None, annotations=None):
    """自由组合：多组柱（左轴，分组或堆叠）+ 多条线（右轴）。信息量大的"一张图讲清楚"用它。"""
    x = [str(v) for v in x]
    xs = list(range(len(x)))
    bars = bars or {}
    lines = lines or {}
    fig, ax = _new_fig(size, len(x))
    handles, lbls = [], []
    n = len(bars)
    all_vals = [v for s in bars.values() for v in s if v is not None]
    fmt = fmt or _auto_fmt(all_vals or [1])
    if bars:
        if stacked:
            bottom = [0.0] * len(x)
            for i, (name, vals) in enumerate(bars.items()):
                vv = [0 if v is None else v for v in vals]
                r = ax.bar(xs, vv, width=0.5, bottom=bottom, color=PALETTE[i % len(PALETTE)], label=name, zorder=3)
                if labels:
                    _bar_labels(ax, r, vals, fmt, inside=True, fontsize=DIAG_PT)
                bottom = [b + v for b, v in zip(bottom, vv)]
                handles.append(r); lbls.append(name)
            if labels:
                for xi, tot in zip(xs, bottom):
                    ax.text(xi, tot, fmt.format(tot), ha="center", va="bottom", fontsize=DIAG_PT, color=DARK)
        else:
            total_w = 0.72
            w = total_w / n
            for i, (name, vals) in enumerate(bars.items()):
                off = -total_w / 2 + w * (i + 0.5)
                r = ax.bar([xi + off for xi in xs], [0 if v is None else v for v in vals], width=w * 0.92,
                           color=PALETTE[i % len(PALETTE)], label=name, zorder=3)
                handles.append(r); lbls.append(name)
            if all_vals and min(all_vals) >= 0:
                ax.set_ylim(bottom=0)
            _headroom(ax, 0.30)
            if labels:
                for r, vals in zip(handles, bars.values()):
                    _bar_labels(ax, r, vals, fmt, fontsize=DIAG_PT, inside=bool(lines))
        _num_axis(ax)
        if all_vals and min(all_vals) >= 0:
            ax.set_ylim(bottom=0)
    ax.set_xticks(xs, x)
    if lines:
        ax2 = ax.twinx() if bars else ax
        if bars:
            _clean_axes(ax2)
            ax2.spines["right"].set_visible(True)
            ax2.spines["left"].set_visible(False)
        for j, (name, vals) in enumerate(lines.items()):
            col = [ORANGE, RED, TAN, LIGHT_ORANGE, GREY][j % 5] if bars else PALETTE[j % len(PALETTE)]
            ln, = ax2.plot(xs, [float("nan") if v is None else v for v in vals], color=col, lw=1.3, marker="o",
                           ms=2.6, label=name, zorder=4)
            if labels:
                _line_labels(ax2, xs, vals, line_fmt or "{:.1f}", pct=lines_pct, color=col)
            handles.append(ln); lbls.append(name)
        if lines_pct:
            _pct_axis(ax2)
        else:
            _num_axis(ax2)
        _headroom(ax2, 0.30, 0.08)
    _legend(ax, handles, lbls)
    _annotate(ax, x, annotations)
    return _save(fig, path)


def bars(x, series, path="chart.png", size="half", stacked=False, pct100=False, labels=True, fmt=None,
         annotations=None, pct=False):
    """分组柱 / 堆叠柱 / 百分比堆叠柱（结构变化）。series: {系列名: [值...]}（按 x 顺序）。
    pct=True 表示数值本身是比例（0.3 → 30%），轴与标签按百分比显示。"""
    x = [str(v) for v in x]
    xs = list(range(len(x)))
    fig, ax = _new_fig(size, len(x))
    names = list(series.keys())
    data = [[0 if v is None else v for v in series[k]] for k in names]
    if pct100:
        tot = [sum(col) for col in zip(*data)]
        data = [[(v / t if t else 0) for v, t in zip(row, tot)] for row in data]
        pct = True
    all_vals = [v for row in data for v in row]
    fmt = fmt or _auto_fmt(all_vals or [1])
    handles, lbls = [], []
    if stacked or pct100:
        bottom = [0.0] * len(x)
        for i, (name, vals) in enumerate(zip(names, data)):
            r = ax.bar(xs, vals, width=0.5, bottom=bottom, color=PALETTE[i % len(PALETTE)], label=name, zorder=3)
            if labels:
                for rect, v in zip(r, vals):
                    if (pct and v >= 0.06) or (not pct and v > 0.08 * max(sum(c) for c in zip(*data))):
                        ax.text(rect.get_x() + rect.get_width() / 2, rect.get_y() + rect.get_height() / 2,
                                _fmt_val(v, fmt, pct), ha="center", va="center", fontsize=DIAG_PT,
                                color="white" if i in (0, 1) else DARK)
            bottom = [b + v for b, v in zip(bottom, vals)]
            handles.append(r); lbls.append(name)
        if labels and not pct100:
            for xi, tot in zip(xs, bottom):
                ax.text(xi, tot, _fmt_val(tot, fmt, pct), ha="center", va="bottom", fontsize=DIAG_PT, color=DARK)
        if pct100:
            ax.set_ylim(0, 1.0)
            ax.set_yticks([i / 10 for i in range(0, 11, 2)])
    else:
        n = len(names)
        total_w = 0.72 if n > 1 else 0.5
        w = total_w / n
        for i, (name, vals) in enumerate(zip(names, data)):
            off = -total_w / 2 + w * (i + 0.5)
            r = ax.bar([xi + off for xi in xs], vals, width=w * 0.92, color=PALETTE[i % len(PALETTE)],
                       label=name, zorder=3)
            if labels:
                _bar_labels(ax, r, vals, fmt, pct=pct, fontsize=DIAG_PT if n > 1 else 6.5)
            handles.append(r); lbls.append(name)
        if all_vals and min(all_vals) >= 0:
            ax.set_ylim(bottom=0)
        _headroom(ax, 0.30)
    ax.set_xticks(xs, x)
    if pct:
        _pct_axis(ax)
    else:
        _num_axis(ax)
    _legend(ax, handles, lbls)
    _annotate(ax, x, annotations)
    return _save(fig, path)


def lines(x, series, path="chart.png", size="half", pct=False, labels=True, fmt=None, markers=True,
          annotations=None, label_mode="all"):
    """多折线（毛利率/净利率、份额走势、价格走势）。pct=True 按百分比轴。
    label_mode: "all" 每点标数 / "ends" 只标首尾 / "last" 只标最后一点。"""
    x = [str(v) for v in x]
    xs = list(range(len(x)))
    fig, ax = _new_fig(size, len(x))
    all_vals = [v for s in series.values() for v in s if v is not None]
    fmt = fmt or ("{:.1f}" if pct else _auto_fmt(all_vals or [1]))
    for i, (name, vals) in enumerate(series.items()):
        col = PALETTE[i % len(PALETTE)]
        ax.plot(xs, [float("nan") if v is None else v for v in vals], color=col, lw=1.4,
                marker=("D" if i == 0 else "o") if markers else None, ms=2.8, label=name, zorder=3)
        if labels:
            idx = range(len(xs)) if label_mode == "all" else ([0, len(xs) - 1] if label_mode == "ends" else [len(xs) - 1])
            _line_labels(ax, [xs[k] for k in idx], [vals[k] for k in idx], fmt, pct=pct, color=col,
                         above=(i % 2 == 0))
    ax.set_xticks(xs, x)
    if pct:
        _pct_axis(ax)
    else:
        _num_axis(ax)
    _headroom(ax, 0.30, 0.20)
    _legend(ax)
    _annotate(ax, x, annotations)
    return _save(fig, path)


def hbar(categories, values, path="chart.png", size="half", labels=True, fmt=None, pct=False, highlight=None,
         sort=True):
    """横向条形图（排名/份额/可比公司对照）。highlight=某个类别名 → 该条用主色，其余用米色。"""
    pairs = list(zip(categories, values))
    if sort:
        pairs.sort(key=lambda p: (p[1] is None, p[1]))
    cats = [p[0] for p in pairs]
    vals = [0 if p[1] is None else p[1] for p in pairs]
    fmt = fmt or ("{:.1f}" if pct else _auto_fmt(vals))
    fig, ax = _new_fig(size if size != "half" or len(cats) <= 6 else "tall")
    colors = [RED if (highlight is None or c == highlight) else TAN for c in cats]
    rects = ax.barh(range(len(cats)), vals, height=0.55, color=colors, zorder=3)
    ax.set_yticks(range(len(cats)), cats)
    ax.spines["bottom"].set_visible(False)
    ax.set_xticks([])
    if labels:
        for r, v in zip(rects, vals):
            ax.text(r.get_width(), r.get_y() + r.get_height() / 2, " " + _fmt_val(v, fmt, pct), va="center",
                    ha="left", fontsize=DIAG_PT, color=DARK)
    lo, hi = ax.get_xlim()
    ax.set_xlim(lo, hi + (hi - lo) * 0.15)
    return _save(fig, path)


def pie(parts, path="chart.png", size="half", donut=True, labels=True, fmt="{:.0f}%", center_text=None):
    """饼/环图（结构占比）。parts: {名称: 值}。标签写在图例里，数值标在扇区外。"""
    names = list(parts.keys())
    vals = [parts[k] for k in names]
    tot = sum(vals) or 1
    fig, ax = plt.subplots(figsize=SIZES.get(size, SIZES["half"]), layout="constrained")
    wedges, _ = ax.pie(vals, colors=[PALETTE[i % len(PALETTE)] for i in range(len(vals))], startangle=90,
                       counterclock=False, wedgeprops=dict(width=0.42 if donut else 1, edgecolor="white", linewidth=1))
    if labels:
        for w, v in zip(wedges, vals):
            ang = (w.theta2 + w.theta1) / 2
            xr, yr = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            rad = 0.79 if donut else 0.65
            ax.text(xr * rad, yr * rad, fmt.format(v / tot * 100), ha="center", va="center", fontsize=DIAG_PT,
                    color="white" if v / tot > 0.07 else DARK)
    if center_text and donut:
        ax.text(0, 0, center_text, ha="center", va="center", fontsize=DIAG_PT, color=DARK)
    ax.legend(wedges, [f"{n}" for n in names], loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False,
              handlelength=1.0, handleheight=1.0, fontsize=DIAG_PT)
    ax.set_aspect("equal")
    return _save(fig, path)


def waterfall(steps, path="chart.png", size="half", fmt=None, labels=True, total_label="合计"):
    """瀑布图（利润拆解/价值链分配）。steps: [(名称, 增量), ...]，末尾自动加合计柱。"""
    names = [s[0] for s in steps] + [total_label]
    deltas = [s[1] for s in steps]
    fmt = fmt or _auto_fmt(deltas)
    fig, ax = _new_fig(size, len(steps))
    cum = 0
    for i, d in enumerate(deltas):
        bottom = cum if d >= 0 else cum + d
        ax.bar(i, abs(d), bottom=bottom, width=0.5, color=RED if d >= 0 else TAN, zorder=3)
        if labels:
            ax.text(i, bottom + abs(d), _fmt_val(d, "{:+}" if fmt == "{:,.0f}" else fmt), ha="center", va="bottom",
                    fontsize=DIAG_PT, color=DARK)
        if i > 0:
            ax.plot([i - 1 + 0.25, i - 0.25], [cum, cum], color=AXIS, lw=0.6, ls="--", zorder=2)
        cum += d
    ax.bar(len(deltas), cum, width=0.5, color=ORANGE, zorder=3)
    if labels:
        ax.text(len(deltas), cum, fmt.format(cum), ha="center", va="bottom", fontsize=DIAG_PT, color=DARK)
    ax.set_xticks(range(len(names)), names)
    _num_axis(ax)
    _headroom(ax, 0.30)
    return _save(fig, path)


def table_image(headers, rows, path="chart.png", size="full", col_widths=None, highlight_rows=()):
    """把小表画成图（用于必须放进图表框的对比表）；大表仍应走 deep_report.data_table。
    文字与正文同大；按各列最长文本定列宽和字号（放不下时整体缩小，最低 8pt 画布字号），画布高度随行数自动调整。"""
    W_in = SIZES.get(size, SIZES["full"])[0]
    cells = [list(map(str, headers))] + [list(map(str, r)) for r in rows]
    nc = len(headers)
    maxlen = [max(len(c[j]) for c in cells) for j in range(nc)]
    total = sum(maxlen) + 2 * nc
    fs = _fit_pt(W_in, total)
    cw = col_widths or [(m + 2) / total for m in maxlen]
    row_h = fs / 72 * 1.9
    H = row_h * len(cells) + 0.1
    fig = plt.figure(figsize=(W_in, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    tbl = ax.table(cellText=cells[1:], colLabels=cells[0], loc="center", cellLoc="center", colWidths=cw, bbox=[0, 0, 1, 1])
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(fs)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("white")
        if r == 0:
            cell.set_facecolor(RED); cell.set_text_props(color="white", weight="bold")
        elif r in highlight_rows:
            cell.set_facecolor(PINK)
        elif r % 2 == 0:
            cell.set_facecolor("#F2F2F2")
    return _save(fig, path)



# ---------- 非数据类图：时间轴 / 股权结构 / 产业链 / 对比热力表 / 散点 / 面积 ----------
def _box(ax, x, y, w, h, text, fc="white", ec=RED, tc=DARK, fontsize=DIAG_PT, lw=0.8, bold=False):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.02",
                                fc=fc, ec=ec, lw=lw, zorder=3))
    ax.text(x, y, text, ha="center", va="center", fontsize=fontsize, color=tc, zorder=4,
            fontweight="bold" if bold else "normal", wrap=True)


def timeline(events, path="chart.png", size="full", title_year_color=RED, stages=None):
    """发展历程时间轴。events: [(年份/时间, 一句话事件), ...]，上下交错排列，主轴红色带箭头。
    文字与正文同大（印出来 10.5pt）；每条说明按可用宽度自动折行，画布高度按行数自动加高，不会重叠。
    事件超过 10 条时字号按宽度自动缩小（最低 8pt 画布字号），建议拆成两张图。"""
    n = max(len(events), 1)
    W = SIZES.get(size, SIZES["full"])[0]
    slot = W / n
    avail = min(2 * slot, 2.8) * 0.9                 # 上下交错，每条说明可用两格宽
    fs = _fit_pt(avail, 4)                            # 至少一行放得下 4 个字
    wrapped = [_wrap(txt, avail, fs) for _, txt in events]
    lh = fs / 72 * 1.35
    up_lines = max([len(w) for i, w in enumerate(wrapped) if i % 2 == 0] or [1])
    dn_lines = max([len(w) for i, w in enumerate(wrapped) if i % 2 == 1] or [1])
    year_h = fs / 72 * 1.2
    stem = 0.28
    H = 2 * (stem + year_h + 0.08 + max(up_lines, dn_lines) * lh + 0.12)
    stage_h = (fs / 72 * 1.5 + 0.1) if stages else 0
    H += stage_h
    fig, ax = _inch_axes(W, H)
    pad = max(0.6, avail / 2 / slot + 0.08)             # 首尾说明文字也要完整留在画布里
    ax.set_xlim(-pad, n - 1 + pad)
    if stages:
        # 泳道：每个阶段一条底色带 + 顶部阶段名，节点按年份落在各自泳道里（正文说分几段，图就分几段）
        years = []
        for yr, _ in events:
            m = re.search(r"\d{4}", str(yr)); years.append(int(m.group()) if m else None)
        lane_cols = ["#FBE4D5", "#F2F2F2", "#FDF0E6", "#EDEDED", "#FBE4D5"]
        y_top = H / 2 - stage_h / 2            # 阶段名放在画布最上方加出来的那条带里
        for si, st in enumerate(stages):
            name, a, b = st[0], int(re.search(r"\d{4}", str(st[1])).group()), int(re.search(r"\d{4}", str(st[2])).group())
            idx = [i for i, y in enumerate(years) if y is not None and a <= y <= b]
            if idx:
                x0, x1 = min(idx) - 0.5, max(idx) + 0.5
            else:
                x0 = x1 = None
            if si == 0 and x0 is not None: x0 = -pad + 0.02
            if si == len(stages) - 1 and x1 is not None: x1 = n - 1 + pad - 0.02
            if x0 is None: continue
            ax.add_patch(plt.Rectangle((x0, -(H - stage_h) / 2), x1 - x0, H + 0.04, facecolor=lane_cols[si % len(lane_cols)], edgecolor="none", zorder=0, alpha=0.9))
            ax.text((x0 + x1) / 2, y_top, f"{name}（{a}–{b}）", ha="center", va="center", fontsize=fs, color=RED, fontweight="bold", zorder=4)
            if si > 0:
                ax.plot([x0, x0], [-(H - stage_h) / 2, (H - stage_h) / 2 + stage_h], color=RED, lw=0.8, ls=(0, (4, 3)), zorder=1)
    if stages:
        ax.set_ylim(-(H - stage_h) / 2 - 0.02, (H - stage_h) / 2 + stage_h + 0.02)   # 主轴仍居中于事件区，阶段带在最上面
        y_top = (H - stage_h) / 2 + stage_h / 2
        for t in list(ax.texts):
            if t.get_color() == RED and "（" in t.get_text() and "–" in t.get_text():
                t.set_y(y_top)
    ax.plot([-pad + 0.05, n - 1 + pad - 0.12], [0, 0], color=RED, lw=1.8, solid_capstyle="round", zorder=2, clip_on=False)
    ax.plot([n - 1 + pad - 0.12], [0], marker=">", ms=8, color=RED, zorder=3, clip_on=False)
    for i, ((yr, _), lines) in enumerate(zip(events, wrapped)):
        up = i % 2 == 0
        sgn = 1 if up else -1
        ax.plot([i, i], [0, sgn * stem], color=RED, lw=0.9, zorder=2)
        ax.plot(i, 0, marker="o", ms=6, color=RED, mec="white", mew=0.9, zorder=3)
        ax.text(i, sgn * (stem + 0.05), str(yr), ha="center", va="bottom" if up else "top", fontsize=fs,
                color=title_year_color, fontweight="bold")
        ax.text(i, sgn * (stem + 0.08 + year_h), "\n".join(lines), ha="center", va="bottom" if up else "top",
                fontsize=fs, color=DARK, linespacing=1.3)
    return _save(fig, path)


def structure(center, parents=(), children=(), path="chart.png", size="full", parent_title="控股股东、实际控制人及一致行动人",
              child_title="主要子公司", parent_total=None):
    """股权/组织结构图。parents: [(名称, 持股比例字符串), ...] 在上；center 公司在中；children: [(名称, 持股), ...] 在下。
    文字与正文同大；名称按格宽自动折行，框高和画布高度随行数自动调整。"""
    parents, children = list(parents), list(children)
    W_in = SIZES.get(size, SIZES["full"])[0]
    Wn = max(len(parents), len(children), 1)
    slot = W_in / Wn
    box_w = min(slot * 0.86, 2.4)
    fs = _fit_pt(box_w * 0.92, 4)
    lh = fs / 72 * 1.3

    def prep(items):
        out = []
        for nm, pct in items:
            lines = _wrap(nm, box_w * 0.92, fs); out.append((lines, pct))
        return out
    P, C = prep(parents), prep(children)
    hp = (max([len(l) for l, _ in P] or [1]) * lh + 0.14) if P else 0
    hc = (max([len(l) for l, _ in C] or [1]) * lh + 0.14) if C else 0
    c0 = str(center)
    if "（" in c0 and len(c0) > 12:
        a_, b_ = c0.split("（", 1); clines = [a_, "（" + b_]
    else:
        clines = _wrap(c0, min(W_in * 0.6, 3.2), fs)
    cw = min(W_in * 0.6, max(1.6, max(len(x) for x in clines) * fs / 72 * 1.05 + 0.3))
    ch = len(clines) * lh + 0.18
    gap = 0.42; pct_h = fs / 72 * 1.2 + 0.04; title_h = fs / 72 * 1.3
    y_c = 0
    y_p = y_c + ch / 2 + gap + pct_h + hp / 2
    y_k = y_c - ch / 2 - gap - pct_h - hc / 2
    top = (y_p + hp / 2 + title_h + 0.12) if P else ch / 2 + 0.1
    bot = (y_k - hc / 2 - title_h - 0.14) if C else -ch / 2 - 0.1
    H = top - bot
    fig, ax = _inch_axes(W_in, H)
    shift = -(top + bot) / 2
    ax.set_xlim(-0.6, Wn - 0.4)
    cx = (Wn - 1) / 2
    slot_data = 1.0; box_w_d = box_w / slot
    def row(items, y, h, fc, ec, tc, label, above):
        if not items:
            return
        off = (Wn - len(items)) / 2
        ax.text(-0.55, y + shift + (h / 2 + 0.05 if above else -h / 2 - 0.06), label, fontsize=fs, color=RED, ha="left",
                va="bottom" if above else "top")
        for i, (lines, pct) in enumerate(items):
            x = off + i
            _box(ax, x, y + shift, box_w_d, h, "\n".join(lines), fc=fc, ec=ec, tc=tc, fontsize=fs)
            ax.text(x, y + shift - h / 2 - 0.03 if above else y + shift + h / 2 + 0.03, pct, ha="center",
                    va="top" if above else "bottom", fontsize=fs, color=DARK, fontweight="bold")
            if above:
                ax.plot([x, x], [y + shift - h / 2 - pct_h, ch / 2 + shift + gap / 2], color=GREY, lw=0.7, zorder=1)
            else:
                ax.plot([x, x], [y + shift + h / 2 + pct_h, -ch / 2 + shift - gap / 2], color=GREY, lw=0.7, zorder=1)
        ys = (ch / 2 + gap / 2) if above else (-ch / 2 - gap / 2)
        ax.plot([off, off + len(items) - 1], [ys + shift, ys + shift], color=GREY, lw=0.7, zorder=1)
        ax.plot([cx, cx], [ys + shift, (ch / 2 if above else -ch / 2) + shift], color=GREY, lw=0.7, zorder=1)
    row(P, y_p, hp, PINK, ORANGE, DARK, parent_title + (f"　合计 {parent_total}" if parent_total else ""), True)
    _box(ax, cx, y_c + shift, cw / slot, ch, "\n".join(clines), fc=RED, ec=RED, tc="white", fontsize=fs, bold=True)
    row(C, y_k, hc, "#F2F2F2", TAN, DARK, child_title, False)
    return _save(fig, path)


def chain(stages, path="chart.png", size="full", highlight=None):
    """产业链/价值链示意：stages: [(环节名, [参与方或要点...]), ...]，上游→下游横向箭头；highlight=环节名 用主色标出本公司所在环节。
    文字与正文同大，要点按格宽折行，画布高度随行数自动加高。"""
    n = max(len(stages), 1)
    W_in = SIZES.get(size, SIZES["full"])[0]
    slot = W_in / n
    fs = _fit_pt(slot * 0.86, 4)
    lh = fs / 72 * 1.35
    names = [_wrap(nm, slot * 0.8, fs) for nm, _ in stages]
    bodies = []
    for _, items in stages:
        ls = []
        for t in items:
            w = _wrap(t, slot * 0.86 - fs / 72 * 1.2, fs)
            ls.append("· " + w[0]); ls.extend("  " + x for x in w[1:])
        bodies.append(ls)
    name_h = max(len(x) for x in names) * lh + 0.14
    body_h = max([len(x) for x in bodies] or [1]) * lh
    H = 0.1 + name_h + 0.12 + body_h + 0.12
    fig, ax = _inch_axes(W_in, H)
    ax.set_xlim(-0.55, n - 0.45)
    y_name = H / 2 - 0.1 - name_h / 2
    for i, (name, items) in enumerate(stages):
        hot = (name == highlight)
        _box(ax, i, y_name, 0.86, name_h, "\n".join(names[i]), fc=RED if hot else PINK, ec=RED, tc="white" if hot else DARK, fontsize=fs, bold=True)
        if i < n - 1:
            ax.annotate("", xy=(i + 0.56, y_name), xytext=(i + 0.44, y_name), arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.3))
        ax.text(i - 0.43, y_name - name_h / 2 - 0.12, "\n".join(bodies[i]), ha="left", va="top", fontsize=fs, color=DARK, linespacing=1.35)
    return _save(fig, path)


def heat_table(row_labels, col_labels, values, path="chart.png", size="full", fmt="{:.1f}", pct=False,
               highlight_row=None, higher_is_better=True, col_widths=None, col_formats=None):
    """对比热力表（竞对格局/可比公司）：按列着色（深红=最好、浅粉=最差），数字写在格子里；highlight_row 加粗。
    col_formats: 每列格式，如 ["{:,.0f}", "pct", "pct", "{:.1f}x"]，"pct" 表示该列是 0-1 比例按百分比显示；
    higher_is_better 可传 bool 或每列的 bool 列表（PE 越低越好就传 False）。"""
    import numpy as np
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("gs", ["#FFFFFF", PINK, "#F4A582", RED])
    arr = np.array([[float("nan") if v is None else float(v) for v in r] for r in values])
    nr, nc = arr.shape
    cw = col_widths or [1.0] * nc
    W_in = SIZES.get(size, SIZES["full"])[0]
    unit_in = W_in / (1.3 + sum(cw))
    texts = [[("" if (v is None) else str(v)) for v in r] for r in values] + [list(map(str, col_labels))]
    longest_cell = max([len(t) for r in texts for t in r] + [1])
    longest_row = max([len(str(r)) for r in row_labels] + [1])
    fs = min(_fit_pt(unit_in * min(cw) * 0.92, longest_cell), _fit_pt(unit_in * 1.3 * 0.92, longest_row))
    row_in = max(fs / 72 * 1.9, 0.26)
    H = row_in * (nr + 1) + 0.05
    fig = plt.figure(figsize=(W_in, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    xs = np.cumsum([0] + cw[:-1]) + np.array(cw) / 2
    ax.set_xlim(-1.3, sum(cw))
    ax.set_ylim(-nr - 0.05, 1.05)
    for j, c in enumerate(col_labels):
        ax.add_patch(plt.Rectangle((xs[j] - cw[j] / 2, 0), cw[j], 1, fc=RED, ec="white", lw=1))
        ax.text(xs[j], 0.5, c, ha="center", va="center", fontsize=fs, color="white", fontweight="bold")
    ax.add_patch(plt.Rectangle((-1.3, 0), 1.3, 1, fc=RED, ec="white", lw=1))
    for i, r in enumerate(row_labels):
        y = -i - 1
        hot = (r == highlight_row)
        ax.add_patch(plt.Rectangle((-1.3, y), 1.3, 1, fc="#F2F2F2" if hot else "white", ec="#E0E0E0", lw=0.6))
        ax.text(-1.22, y + 0.5, r, ha="left", va="center", fontsize=fs, color=DARK, fontweight="bold" if hot else "normal")
        for j in range(nc):
            v = arr[i, j]
            col = np.array(arr[:, j])
            if np.isnan(v) or np.nanmax(col) == np.nanmin(col):
                t = 0.0
            else:
                t = (v - np.nanmin(col)) / (np.nanmax(col) - np.nanmin(col))
                hib = higher_is_better[j] if isinstance(higher_is_better, (list, tuple)) else higher_is_better
                if not hib:
                    t = 1 - t
            ax.add_patch(plt.Rectangle((xs[j] - cw[j] / 2, y), cw[j], 1, fc=cmap(0.15 + 0.85 * t) if not np.isnan(v) else "white", ec="white", lw=1))
            cf = (col_formats[j] if col_formats else fmt)
            txt = "" if np.isnan(v) else (_fmt_val(v, "{:.1f}", True) if cf == "pct" else _fmt_val(v, cf, pct))
            ax.text(xs[j], y + 0.5, txt, ha="center", va="center", fontsize=fs,
                    color="white" if t > 0.6 else DARK, fontweight="bold" if hot else "normal")
    return _save(fig, path)


def scatter(points, path="chart.png", size="half", xlabel="", ylabel="", x_pct=False, y_pct=False, highlight=None,
            bubble=None, fmt="{:.1f}"):
    """散点/气泡图（可比公司：估值 vs 增速、市占 vs 毛利率）。points: {名称: (x, y)}；bubble: {名称: 大小}；highlight 用主色。"""
    fig, ax = _new_fig(size)
    names = list(points.keys())
    xs = [points[n][0] for n in names]
    ys = [points[n][1] for n in names]
    sz = [max(18, (bubble or {}).get(n, 1) * 18) for n in names] if bubble else [26] * len(names)
    cols = [RED if (n == highlight) else TAN for n in names]
    ax.scatter(xs, ys, s=sz, c=cols, edgecolors="white", linewidths=0.6, zorder=3)
    for n, x, y in zip(names, xs, ys):
        ax.annotate(n, (x, y), xytext=(4, 3), textcoords="offset points", fontsize=DIAG_PT,
                    color=RED if n == highlight else DARK, fontweight="bold" if n == highlight else "normal")
    ax.axhline(sum(ys) / len(ys), color=AXIS, lw=0.6, ls="--", zorder=1)
    ax.axvline(sum(xs) / len(xs), color=AXIS, lw=0.6, ls="--", zorder=1)
    ax.set_xlabel(xlabel, fontsize=DIAG_PT, color=DARK)
    ax.set_ylabel(ylabel, fontsize=DIAG_PT, color=DARK)
    if x_pct:
        _pct_axis(ax, "x")
    if y_pct:
        _pct_axis(ax, "y")
    _headroom(ax, 0.12, 0.08)
    return _save(fig, path)


def area(x, series, path="chart.png", size="half", pct100=False, labels=True, fmt=None):
    """堆叠面积图（结构随时间的变化、多品类规模演进）。pct100=True 按占比。"""
    x = [str(v) for v in x]
    xs = list(range(len(x)))
    names = list(series.keys())
    data = [[0 if v is None else v for v in series[k]] for k in names]
    if pct100:
        tot = [sum(c) for c in zip(*data)]
        data = [[v / t if t else 0 for v, t in zip(row, tot)] for row in data]
    fmt = fmt or ("{:.0f}" if pct100 else _auto_fmt([v for r in data for v in r] or [1]))
    fig, ax = _new_fig(size, len(x))
    ax.stackplot(xs, data, labels=names, colors=[PALETTE[i % len(PALETTE)] for i in range(len(names))], alpha=0.95, zorder=3)
    ax.set_xticks(xs, x)
    if pct100:
        _pct_axis(ax); ax.set_ylim(0, 1)
    else:
        _num_axis(ax); ax.set_ylim(bottom=0); _headroom(ax, 0.30)
    if labels:
        bottom = [0.0] * len(x)
        for i, vals in enumerate(data):
            k = len(xs) - 1
            mid = bottom[k] + vals[k] / 2
            if (pct100 and vals[k] >= 0.05) or (not pct100 and vals[k] > 0):
                ax.text(xs[k] + 0.08, mid, _fmt_val(vals[k], fmt, pct100), ha="left", va="center", fontsize=DIAG_PT,
                        color=PALETTE[i % len(PALETTE)])
            bottom = [b + v for b, v in zip(bottom, vals)]
        ax.set_xlim(-0.4, len(x) - 0.3)
    _legend(ax)
    return _save(fig, path)


def dumbbell(categories, before, after, path="chart.png", size="half", labels=("2021", "2025"), pct=False, fmt=None):
    """哑铃图：两个时点的对比（如各业务毛利率 2021 vs 2025），一眼看出谁升谁降。"""
    fmt = fmt or ("{:.1f}" if pct else _auto_fmt(list(before) + list(after)))
    fig, ax = _new_fig(size if len(categories) <= 6 else "tall")
    ys = range(len(categories))
    for y, b, a in zip(ys, before, after):
        ax.plot([b, a], [y, y], color=AXIS, lw=1.6, zorder=2)
        ax.plot(b, y, "o", color=TAN, ms=5.5, zorder=3)
        ax.plot(a, y, "o", color=RED, ms=5.5, zorder=3)
        ax.text(a, y + 0.28, _fmt_val(a, fmt, pct), ha="center", va="bottom", fontsize=DIAG_PT, color=RED)
        ax.text(b, y - 0.28, _fmt_val(b, fmt, pct), ha="center", va="top", fontsize=DIAG_PT, color=GREY)
    ax.set_yticks(list(ys), categories)
    ax.spines["bottom"].set_visible(False); ax.set_xticks([])
    from matplotlib.lines import Line2D
    _legend(ax, [Line2D([], [], marker="o", color=TAN, ls=""), Line2D([], [], marker="o", color=RED, ls="")], list(labels))
    lo, hi = ax.get_xlim(); ax.set_xlim(lo - (hi - lo) * 0.08, hi + (hi - lo) * 0.12)
    ax.set_ylim(-0.7, len(categories) - 0.3)
    return _save(fig, path)


CATALOG = {
    "bar_line": "规模+增速（柱+右轴折线）", "combo": "多柱+多线组合（收入/成本/毛利率）", "bars": "分组柱 / 堆叠柱 / 100% 堆叠（结构）",
    "lines": "多折线（利润率、价格、份额走势）", "area": "堆叠面积（结构随时间演变）", "hbar": "横条排名（市占率、可比指标）",
    "dumbbell": "两时点对比（各业务毛利率升降）", "pie": "饼/环（收入结构快照）", "waterfall": "瀑布（利润拆解、价值链分配）",
    "scatter": "散点/气泡（可比估值 vs 增速）", "heat_table": "对比热力表（竞对格局、可比公司）", "timeline": "发展历程时间轴",
    "structure": "股权/组织结构图", "chain": "产业链上中下游示意", "table_image": "小表成图",
}

if __name__ == "__main__":  # 自检：生成一套样例到 ./_charts_demo
    out = "_charts_demo"
    x = ["2021", "2022", "2023", "2024", "2025", "2026H1"]
    bar_line(x, [314, 395, 401, 418, 426, 227.5], "营业总收入（亿元）", growth=True, path=f"{out}/rev.png")
    bar_line(x, [5.9, 4.9, 4.6, 8.2, 5.5, 3.6], "归母净利润（亿元）",
             line=[0.51, -0.17, -0.06, 0.78, -0.33, 0.18], path=f"{out}/np.png",
             annotations=[("2024", "海外产能释放，利润翻倍")])
    bars(x, {"A 产品": [88, 91, 89, 85, 82, 84], "B 产品": [9, 6, 7, 9, 9, 10],
             "其他产品": [2, 2, 3, 5, 8, 6], "其他业务": [1, 1, 1, 1, 1, 0]}, pct100=True, path=f"{out}/mix.png")
    lines(x, {"毛利率": [.333, .282, .310, .305, .303, .266], "净利率": [.018, .015, .013, .019, .016, .022]},
          pct=True, path=f"{out}/margin.png")
    combo(x, bars={"收入（亿元）": [479, 507, 712, 1385, 1253, 640], "成本（亿元）": [440, 449, 579, 1208, 1089, 560]},
          lines={"毛利率（右轴）": [.083, .114, .187, .128, .132, .125]}, path=f"{out}/combo.png", size="full")
    hbar(["XX公司", "可比公司A", "可比公司B", "可比公司C", "其他"], [.312, .185, .121, .098, .284], pct=True,
         highlight="XX公司", path=f"{out}/share.png")
    pie({"业务A": 68.2, "业务B": 23.5, "业务C": 7.1, "其他": 1.2}, path=f"{out}/pie.png", center_text="2025H1\n收入结构")
    waterfall([("收入", 1253), ("营业成本", -1089), ("费用", -98), ("其他", 12)], path=f"{out}/wf.png", total_label="营业利润")
    timeline([("1996", "公司前身成立"), ("2011", "完成股份制改造"), ("2015", "交易所上市"),
              ("2017", "设立子公司拓展海外"), ("2023", "发行可转债，扩产高端产品"), ("2024", "收购同业公司 100% 股权")],
             path=f"{out}/timeline.png")
    structure("XX股份有限公司（000000.SZ）", parents=[("实际控制人甲", "24.00%"), ("一致行动人乙", "19.50%"), ("一致行动人丙", "1.98%")],
              children=[("子公司A", "70%"), ("子公司B", "70%"), ("子公司C", "75%"), ("海外子公司D", "72%"), ("子公司E", "56%")],
              parent_total="48.57%", path=f"{out}/structure.png")
    chain([("上游：原材料", ["原料A / 原料B", "半成品（供应商甲、乙）"]), ("中游：加工制造", ["XX公司", "可比公司A", "可比公司C"]),
           ("下游：应用", ["应用领域A", "应用领域B", "应用领域C"])], highlight="中游：加工制造", path=f"{out}/chain.png")
    heat_table(["XX公司", "可比公司A", "可比公司B", "可比公司C"], ["2025 营收（亿元）", "毛利率", "ROE", "PE（TTM）"],
               [[426, .083, .102, 12.5], [1120, .071, .041, 18.2], [210, .092, .088, 15.1], [160, .066, .052, 22.4]],
               highlight_row="XX公司", col_formats=["{:,.0f}", "pct", "pct", "{:.1f}"], higher_is_better=[True, True, True, False], path=f"{out}/heat.png")
    scatter({"XX公司": (12.5, .18), "可比公司A": (18.2, .04), "可比公司B": (15.1, .11), "可比公司C": (22.4, .07), "可比公司D": (14.0, .15)},
            xlabel="PE（TTM，倍）", ylabel="2025E 净利润增速", y_pct=True, highlight="XX公司", path=f"{out}/scatter.png")
    area(x, {"业务A": [849, 850, 855, 750, 720, 360], "业务B": [162, 262, 276, 297, 310, 160], "业务C": [71, 95, 107, 87, 85, 50]},
         path=f"{out}/area.png")
    dumbbell(["业务A", "业务B", "业务C", "其他"], [.31, .41, .37, .24], [.32, .44, .39, .24], labels=("2024", "2025H1"), pct=True,
             path=f"{out}/dumbbell.png")
    print("demo charts written to", out, "font =", FONT)
