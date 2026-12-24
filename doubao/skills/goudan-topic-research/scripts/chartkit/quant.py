# -*- coding: utf-8 -*-
"""图型分发：kind → 渲染函数。"""
from .qual import render_chain, render_geomap, render_relation, render_timeline
from .quant_basic import (render_bar, render_grouped_bar, render_pie, render_stacked_bar,
                          render_waterfall)
from .quant_bubble import render_bubble
from .quant_kline import render_kline
from .quant_series import render_dual, render_timeseries, render_valuation, render_yield

RENDERERS = {
    # 定量图
    "kline": render_kline,
    "timeseries": render_timeseries,
    "dual": render_dual,
    "yieldcurve": render_yield,
    "valuation": render_valuation,
    "bar": render_bar,
    "grouped_bar": render_grouped_bar,
    "stacked_bar": render_stacked_bar,
    "pie": render_pie,
    "waterfall": render_waterfall,
    "bubble": render_bubble,
    # 示意图
    "timeline": render_timeline,
    "chain": render_chain,
    "geomap": render_geomap,
    "relation": render_relation,
}

def kinds():
    return sorted(RENDERERS)


def render(spec):
    kind = str(spec.get("kind", ""))
    fn = RENDERERS.get(kind)
    if not fn:
        raise ValueError("不支持的 kind=%s；可用：%s" % (kind, "、".join(kinds())))
    result = fn(spec)
    if not result.get("html"):
        raise ValueError("kind=%s 没有产出 HTML" % kind)
    return result
