# -*- coding: utf-8 -*-
"""把一张图的渲染结果包成统一的 <figure> 片段。

片段结构固定，贴图脚本只认 <figure class="fig">；图内交互由 runtime.js 接管。
图内不再提供“数据”按钮与数据表：数值一律通过悬停小窗读取，正文只留图。
"""
from .svg import esc
from .quant import render


def render_figure(spec, no):
    result = render(spec)
    title = str(spec.get("title", ""))
    src = str(spec.get("src", "本报告整理")).rstrip("。")
    unit = str(spec.get("unit", "") or "").strip()
    note = str(spec.get("note", "") or "").strip()
    caption = f"资料来源：{src}。"
    if unit:
        caption += f"单位：{unit}。"
    if note:
        caption += note
    cls = "fig ck-fig " + str(result.get("class", ""))
    return (
        f'<figure class="{cls}" data-kind="{esc(spec.get("kind", ""))}" '
        f'data-fig="{esc(spec.get("id", ""))}" aria-label="{esc(title)}">'
        f'<div class="fig-head"><span class="fig-no">图{no}</span>'
        f'<span class="fig-title">{esc(title)}</span></div>'
        f'<div class="fig-canvas">{result["html"]}</div>'
        f'<figcaption>{esc(caption)}</figcaption>'
        f'<div class="ck-tip" hidden></div>'
        f'</figure>'
    )
