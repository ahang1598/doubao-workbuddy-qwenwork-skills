#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 charts.json 与生成出来的图表片段。

用法：
    python 校验图表.py charts.json figures [报告.html] [--json 报告.json] [--summary]

检查分三层：
1. 规格层：kind 是否受支持、必填字段、序列长度、数值合法性、示意文字长度；
2. 片段层：SVG 是否有 viewBox、是否混入 NaN/None、是否引用外链、是否缺数据表；
3. 网页层（可选）：图号是否连续、运行时是否注入、是否残留 mermaid/图片链接。
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from chartkit.quant import RENDERERS  # noqa: E402

# 时间线/传导链是语义化 HTML，既没有 SVG 也没有交互数据块；其余图型都是内联 SVG + ck-data。
SVG_KINDS = set(RENDERERS) - {"timeline", "chain"}


def num(v):
    try:
        f = float(v)
        return f
    except (TypeError, ValueError):
        return None


def check_spec(spec, where):
    e, w = [], []
    cid = str(spec.get("id", "") or "")
    if not cid:
        e.append(f"{where}：缺 id")
    kind = str(spec.get("kind", "") or "")
    if kind not in RENDERERS:
        e.append(f"{cid or where}：不支持的 kind={kind}（可用 {'、'.join(sorted(RENDERERS))}）")
        return e, w
    for key in ("title", "src"):
        if not str(spec.get(key, "")).strip():
            e.append(f"{cid}：缺 {key}")
    if not isinstance(spec.get("after", -1), int):
        e.append(f"{cid}：after 必须是整数")

    def need(key):
        v = spec.get(key)
        if not v:
            e.append(f"{cid}：缺 {key}")
        return v

    if kind == "kline":
        dates = need("dates") or []
        for key in ("open", "high", "low", "close", "volume"):
            arr = spec.get(key) or []
            if len(arr) != len(dates):
                e.append(f"{cid}：{key} 长度 {len(arr)} 与 dates {len(dates)} 不一致")
        if len(dates) < 5:
            e.append(f"{cid}：K线至少 5 个交易日")
        for i in range(min(len(dates), len(spec.get("open") or []), len(spec.get("high") or []),
                           len(spec.get("low") or []), len(spec.get("close") or []))):
            o, h, l, c = (num(spec["open"][i]), num(spec["high"][i]),
                          num(spec["low"][i]), num(spec["close"][i]))
            if None in (o, h, l, c):
                e.append(f"{cid}：第{i}行 OHLC 含非数值")
                break
            if h < max(o, c) - 1e-9 or l > min(o, c) + 1e-9 or h < l:
                e.append(f"{cid}：第{i}行 OHLC 关系不合法（高/低/开/收）")
                break
    elif kind == "timeseries":
        dates, vals = need("dates") or [], need("values") or []
        if len(dates) != len(vals):
            e.append(f"{cid}：dates 与 values 长度不一致")
        if len(dates) < 8:
            e.append(f"{cid}：时间序列至少 8 个观测")
    elif kind == "dual":
        dates = need("dates") or []
        series = need("series") or []
        if len(series) < 2:
            e.append(f"{cid}：双轴图至少 2 条序列")
        for s in series:
            if len(s.get("values") or []) != len(dates):
                e.append(f"{cid}：序列「{s.get('name','')}」长度与 dates 不一致")
    elif kind == "yieldcurve":
        tenors = need("tenors") or []
        curves = need("curves") or []
        if len(tenors) < 2:
            e.append(f"{cid}：利率曲线至少 2 个期限")
        for c in curves:
            if len(c.get("values") or []) != len(tenors):
                e.append(f"{cid}：曲线「{c.get('name','')}」长度与 tenors 不一致")
    elif kind == "valuation":
        dates, close = need("dates") or [], need("close") or []
        basis = spec.get("basis")
        bvals = (basis.get("values") if isinstance(basis, dict) else basis) or []
        if not (len(dates) == len(close) == len(bvals)):
            e.append(f"{cid}：dates / close / basis 长度不一致")
        if len(dates) < 20:
            e.append(f"{cid}：估值区间至少 20 个交易日")
        if spec.get("multiples") and len(spec["multiples"]) != 5:
            w.append(f"{cid}：建议给 5 档估值倍数，当前 {len(spec['multiples'])} 档")
    elif kind in ("bar",):
        items = need("items") or []
        for it in items:
            if num(it.get("value")) is None:
                e.append(f"{cid}：{it.get('name','')} 的 value 不是数值")
    elif kind in ("grouped_bar", "stacked_bar"):
        cats = need("cats") or []
        series = need("series") or []
        if not series:
            e.append(f"{cid}：缺 series")
        for s in series:
            if len(s[1] if len(s) > 1 else []) != len(cats):
                e.append(f"{cid}：系列「{s[0]}」长度与 cats 不一致")
    elif kind == "pie":
        parts = need("parts") or []
        if sum(max(0, num(p.get("value")) or 0) for p in parts) <= 0:
            e.append(f"{cid}：饼图数值合计必须大于 0")
    elif kind == "waterfall":
        need("items")
    elif kind == "bubble":
        items = need("items") or []
        dims = int(spec.get("dims", 2))
        if dims not in (1, 2, 3):
            e.append(f"{cid}：dims 只能是 1/2/3")
        for it in items:
            if num(it.get("x")) is None:
                e.append(f"{cid}：{it.get('name','')} 缺少数值 x")
            if dims >= 2 and num(it.get("y")) is None:
                e.append(f"{cid}：{it.get('name','')} 缺少数值 y")
            if dims >= 3 and num(it.get("z")) is None:
                e.append(f"{cid}：{it.get('name','')} 缺少数值 z")
    elif kind == "timeline":
        items = need("items") or []
        for it in items:
            if len(str(it.get("detail", ""))) > 220:
                w.append(f"{cid}：时间线「{it.get('title','')}」说明超过 220 字，渲染时截断")
    elif kind == "chain":
        nodes = need("nodes") or []
        for it in nodes:
            if len(str(it.get("title", ""))) > 20:
                w.append(f"{cid}：传导链节点标题超过 20 字，渲染时截断")
            if len(str(it.get("detail", ""))) > 100:
                w.append(f"{cid}：传导链「{it.get('title','')}」说明超过 100 字，渲染时截断")
    elif kind == "geomap":
        points = need("points") or []
        for p in points:
            lon, lat = num(p.get("lon")), num(p.get("lat"))
            if lon is None or lat is None or not (-180 <= lon <= 180) or not (-90 <= lat <= 90):
                e.append(f"{cid}：地点「{p.get('name','')}」经纬度不合法")
    elif kind == "relation":
        nodes = need("nodes") or []
        edges = spec.get("edges") or []
        ids = {n.get("id") for n in nodes}
        if len(nodes) < 2:
            e.append(f"{cid}：关系图至少 2 个节点")
        for ed in edges:
            if ed.get("source") not in ids or ed.get("target") not in ids:
                e.append(f"{cid}：关系边引用了不存在的节点")
    return e, w


def check_figure(path, spec, no):
    e, w = [], []
    html = open(path, encoding="utf-8").read()
    if not html.lstrip().startswith("<figure"):
        e.append(f"{os.path.basename(path)}：不是 <figure> 片段")
    if 'class="fig' not in html:
        e.append(f"{os.path.basename(path)}：缺 fig 类名")
    if f"图{no}" not in html and f">图{no}<" not in html and f"图{no}</span>" not in html:
        e.append(f"{os.path.basename(path)}：图号不是 图{no}")
    if 'class="fig-title"' not in html:
        e.append(f"{os.path.basename(path)}：缺图题")
    kind = spec.get("kind")
    is3d = kind == "bubble" and int(spec.get("dims", 2)) == 3
    if kind in SVG_KINDS and not is3d and "<svg" not in html:
        e.append(f"{os.path.basename(path)}：缺 SVG")
    if kind in SVG_KINDS and not is3d and "viewBox=" not in html:
        e.append(f"{os.path.basename(path)}：SVG 缺 viewBox")
    if is3d and 'class="ck-3d"' not in html:
        e.append(f"{os.path.basename(path)}：三维气泡缺 ck-3d 容器")
    if kind in SVG_KINDS and 'class="ck-data"' not in html:
        e.append(f"{os.path.basename(path)}：缺 ck-data 交互数据")
    for bad in ('="NaN"', '="Infinity"', '="None"', ">None<", ">NaN<"):
        if bad in html:
            e.append(f"{os.path.basename(path)}：出现非法值 {bad}")
    if re.search(r'(?:width|height)="-\d', html):
        e.append(f"{os.path.basename(path)}：出现负的 width/height")
    for m in re.finditer(r'https?://[^"\s>]+', html):
        url = m.group(0)
        if url != "http://www.w3.org/2000/svg":
            e.append(f"{os.path.basename(path)}：引用外链 {url}")
    if html.count("<text") < 2 and kind not in ("timeline", "chain") and not is3d:
        w.append(f"{os.path.basename(path)}：文字元素过少，检查是否空白图")
    # 数据表与“数据”按钮已停用，数值只走悬停小窗；残留即视为旧版片段。
    if 'class="fig-table"' in html or 'data-act="table"' in html:
        e.append(f"{os.path.basename(path)}：残留数据表/数据按钮，请重新生成")
    return e, w


def check_report(path, index):
    e, w = [], []
    html = open(path, encoding="utf-8").read()
    if 'id="ck-runtime-css"' not in html:
        e.append("报告未注入 runtime.css")
    if 'id="ck-runtime-js"' not in html:
        e.append("报告未注入 runtime.js")
    if "mermaid" in html.lower():
        e.append("报告残留 mermaid")
    figs = re.findall(r'<figure class="fig[^"]*"[^>]*>', html)
    if len(figs) != len(index):
        e.append(f"报告图表数 {len(figs)} 与 index.json {len(index)} 不一致")
    nos = [int(x) for x in re.findall(r'<span class="fig-no">图(\d+)</span>', html)]
    if nos != list(range(1, len(index) + 1)):
        e.append(f"图号不连续：{nos[:12]}{'…' if len(nos) > 12 else ''}")
    if re.search(r'<img[^>]+src=', html):
        w.append("报告里有 <img>，确认不是图表位图")
    return e, w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("charts")
    ap.add_argument("figures")
    ap.add_argument("report", nargs="?")
    ap.add_argument("--json", dest="json_path")
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()

    errors, warnings = [], []
    charts = json.load(open(args.charts, encoding="utf-8"))
    if not isinstance(charts, dict):
        errors.append("charts.json 顶层必须是对象")
        charts = {}
    index_path = os.path.join(args.figures, "index.json")
    index = json.load(open(index_path, encoding="utf-8")) if os.path.exists(index_path) else []
    by_id = {it["id"]: it for it in index}
    seen = set()
    n = 0
    counts = {}
    for ch in sorted(charts):
        if ch == "00":
            warnings.append("摘要章 00 不挂图")
            continue
        for spec in charts[ch]:
            n += 1
            cid = str(spec.get("id", ""))
            if cid in seen:
                errors.append(f"id 重复：{cid}")
            seen.add(cid)
            e, w = check_spec(spec, f"第{ch}章第{n}张")
            errors.extend(e)
            warnings.extend(w)
            counts[spec.get("kind")] = counts.get(spec.get("kind"), 0) + 1
            if cid in by_id:
                fp = os.path.join(args.figures, by_id[cid]["file"])
                if not os.path.exists(fp):
                    errors.append(f"{cid}：片段文件不存在 {fp}")
                else:
                    e2, w2 = check_figure(fp, spec, by_id[cid]["no"])
                    errors.extend(e2)
                    warnings.extend(w2)
            else:
                errors.append(f"{cid}：index.json 里没有这张图")

    if args.report:
        e, w = check_report(args.report, index)
        errors.extend(e)
        warnings.extend(w)

    result = {"status": "fail" if errors else "pass", "figures": n,
              "kinds": counts, "errors": errors, "warnings": warnings}
    if args.json_path:
        json.dump(result, open(args.json_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if args.summary or not args.json_path:
        print("图表校验：%s｜%d 张图｜%d 类图型" % (
            "通过" if not errors else "失败", n, len(counts)))
        for k in sorted(counts):
            print("  %-12s %d" % (k, counts[k]))
        if warnings:
            print("提示 %d 条：" % len(warnings))
            for x in warnings[:20]:
                print("  - " + x)
        if errors:
            print("错误 %d 条：" % len(errors))
            for x in errors:
                print("  - " + x)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
