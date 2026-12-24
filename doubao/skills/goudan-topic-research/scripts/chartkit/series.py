# -*- coding: utf-8 -*-
"""序列计算：均线、均值/标准差、最大回撤、最大上涨、分位、拐点。

这些函数只做数学，不碰 SVG；渲染器负责把结果映射到坐标。
"""
import math


def floats(values):
    out = []
    for v in values:
        try:
            out.append(float(v))
        except (TypeError, ValueError):
            out.append(float("nan"))
    return out


def moving_average(values, window):
    """简单移动平均；前 window-1 个点返回 None，避免用不完整的窗口冒充均线。"""
    vals = floats(values)
    out, acc = [], 0.0
    for i, v in enumerate(vals):
        if not math.isfinite(v):
            out.append(None)
            continue
        acc += v
        if i >= window:
            acc -= vals[i - window]
        out.append(acc / window if i >= window - 1 else None)
    return out


def mean_std(values):
    vals = [v for v in floats(values) if math.isfinite(v)]
    if not vals:
        return 0.0, 0.0
    mean = sum(vals) / len(vals)
    var = sum((v - mean) ** 2 for v in vals) / len(vals)
    return mean, math.sqrt(var)


def trend_strength(values):
    """线性拟合优度 R²（0–1）：越接近 1 越像单向趋势。

    用来判断“均值±σ 带”和“最大上涨区间”有没有信息量：GDP、M2 这类一路
    向上的绝对量，R² 通常 0.98 以上；CPI、猪价、PMI 这类区间波动指标，
    R² 一般低于 0.6。
    """
    pts = [(i, v) for i, v in enumerate(floats(values)) if math.isfinite(v)]
    n = len(pts)
    if n < 3:
        return 0.0
    mx = sum(i for i, _ in pts) / n
    my = sum(v for _, v in pts) / n
    sxx = sum((i - mx) ** 2 for i, _ in pts)
    ss_tot = sum((v - my) ** 2 for _, v in pts)
    if sxx == 0 or ss_tot == 0:
        return 1.0 if ss_tot == 0 else 0.0
    sxy = sum((i - mx) * (v - my) for i, v in pts)
    slope = sxy / sxx
    ss_res = sum((v - (my + slope * (i - mx))) ** 2 for i, v in pts)
    return max(0.0, min(1.0, 1 - ss_res / ss_tot))


def is_oneway(values, r2=0.90, net=0.65):
    """单向趋势：拟合优度高，且首尾净变动占全幅的大部分。

    两个条件都要满足——只看 R² 会把“台阶式上移后横盘”的序列误判成趋势，
    只看首尾净值会把“先跌一半再涨回来”的 V 形当成趋势。
    """
    vals = [v for v in floats(values) if math.isfinite(v)]
    if len(vals) < 8:
        return False
    span = max(vals) - min(vals)
    if span <= 0:
        return False
    if abs(vals[-1] - vals[0]) / span < net:
        return False
    return trend_strength(vals) >= r2


def max_drawdown_interval(values):
    """最大连续下跌区间：从区间内最高点到其后的最低点，返回 (peak, trough, pct)。"""
    vals = floats(values)
    peak = trough = 0
    best = 0.0
    cur_peak = 0
    for i, v in enumerate(vals):
        if not math.isfinite(v):
            continue
        if v > vals[cur_peak] or not math.isfinite(vals[cur_peak]):
            cur_peak = i
        if vals[cur_peak] != 0:
            dd = v / vals[cur_peak] - 1
            if dd < best:
                best, peak, trough = dd, cur_peak, i
    return peak, trough, best * 100


def max_rally_interval(values):
    """最大连续上涨区间：从区间内最低点到其后的最高点，返回 (trough, peak, pct)。"""
    vals = floats(values)
    trough = peak = 0
    best = 0.0
    cur_trough = 0
    for i, v in enumerate(vals):
        if not math.isfinite(v):
            continue
        if v < vals[cur_trough] or not math.isfinite(vals[cur_trough]):
            cur_trough = i
        if vals[cur_trough] != 0:
            rr = v / vals[cur_trough] - 1
            if rr > best:
                best, trough, peak = rr, cur_trough, i
    return trough, peak, best * 100


def percentile_rank(values, value):
    vals = sorted(v for v in floats(values) if math.isfinite(v))
    if not vals:
        return 0.0
    n = sum(1 for v in vals if v <= value)
    return n / len(vals) * 100


def local_extrema(values, order=5):
    """局部极值下标；用于双轴图的拐点标记。"""
    vals = floats(values)
    n = len(vals)
    out = []
    for i in range(n):
        if not math.isfinite(vals[i]):
            continue
        lo = max(0, i - order)
        hi = min(n, i + order + 1)
        window = [v for v in vals[lo:hi] if math.isfinite(v)]
        if not window:
            continue
        if vals[i] == max(window) or vals[i] == min(window):
            if out and i - out[-1] <= order:
                prev = out[-1]
                w2 = vals[max(0, prev - order)]
                if abs(vals[i] - w2) >= abs(vals[prev] - w2):
                    out[-1] = i
            else:
                out.append(i)
    return out


def quantile(values, q):
    vals = sorted(v for v in floats(values) if math.isfinite(v))
    if not vals:
        return 0.0
    if len(vals) == 1:
        return vals[0]
    pos = (len(vals) - 1) * q
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(vals) - 1)
    frac = pos - lo
    return vals[lo] * (1 - frac) + vals[hi] * frac


def nice_number(v):
    """把估值倍数修成 5/10/15… 这类好看的水平。"""
    if v <= 0:
        return 0.0
    mag = 10 ** math.floor(math.log10(v))
    for m in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if v <= m * mag:
            return m * mag
    return 10 * mag
