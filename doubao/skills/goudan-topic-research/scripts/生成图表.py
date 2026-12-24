#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 charts.json 渲染成可贴进单文件网页的图表片段。

用法：
    python 生成图表.py charts.json [figures目录] [--check]

产物：
    figures/fig-<id>.html   一张图一个片段
    figures/index.json      id、文件名、图号、章号的对照
    figures/runtime.css    图表运行时样式（由 贴图.py 注入一次）
    figures/runtime.js     图表运行时脚本（由 贴图.py 注入一次）

本脚本只出图，不碰报告网页。贴图由 贴图.py 完成。
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from chartkit.figure import render_figure  # noqa: E402
from chartkit.quant import kinds  # noqa: E402

ASSETS = os.path.join(HERE, "chartkit", "assets")


def fail(msg):
    print("[ERROR] " + msg)
    return 1


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    check_only = "--check" in argv
    if not args:
        print(__doc__)
        return 2
    charts_path = args[0]
    outdir = args[1] if len(args) > 1 else "figures"
    if not os.path.exists(charts_path):
        return fail("找不到 %s" % charts_path)
    try:
        charts = json.load(open(charts_path, encoding="utf-8"))
    except Exception as exc:
        return fail("charts.json 解析失败：%s" % exc)
    if not isinstance(charts, dict):
        return fail("charts.json 顶层必须是 {章号: [图规格]}")

    os.makedirs(outdir, exist_ok=True)
    index, seen, n, errors = [], set(), 0, []
    for ch in sorted(charts):
        specs = charts[ch]
        if not isinstance(specs, list):
            errors.append("第%s章的值必须是数组" % ch)
            continue
        if ch == "00":
            print("[WARN] 摘要章 00 不挂图，已跳过")
            continue
        for spec in specs:
            cid = str(spec.get("id", "") or "")
            kind = str(spec.get("kind", "") or "")
            if not cid:
                errors.append("第%s章有一张图缺 id" % ch)
                continue
            if cid in seen:
                errors.append("id 重复：%s" % cid)
                continue
            seen.add(cid)
            if kind not in kinds():
                errors.append("%s：不支持的 kind=%s（可用 %s）" % (cid, kind, "、".join(kinds())))
                continue
            if not str(spec.get("title", "")).strip():
                errors.append("%s：缺 title" % cid)
            if not str(spec.get("src", "")).strip():
                errors.append("%s：缺 src（资料来源）" % cid)
            if not isinstance(spec.get("after", -1), int):
                errors.append("%s：after 必须是整数" % cid)
            n += 1
            spec["no"] = n
            spec.setdefault("after", -1)
            spec.setdefault("anchor", "")
            if check_only:
                continue
            try:
                html = render_figure(spec, n)
            except Exception as exc:
                errors.append("%s（%s）：%s" % (cid, kind, exc))
                continue
            fn = "fig-%s.html" % cid
            with open(os.path.join(outdir, fn), "w", encoding="utf-8") as fh:
                fh.write(html)
            index.append({"id": cid, "file": fn, "no": n, "ch": ch, "kind": kind})
            print("  图%-3d %-10s %-12s %s" % (n, cid, kind, str(spec.get("title", ""))[:30]))

    if errors:
        print("\n发现 %d 个问题：" % len(errors))
        for e in errors:
            print("  - " + e)
        return 1
    if check_only:
        print("charts.json 结构检查通过，共 %d 张图" % n)
        return 0

    json.dump(charts, open(charts_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(index, open(os.path.join(outdir, "index.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for name in ("runtime.css", "runtime.js"):
        src = os.path.join(ASSETS, name)
        if not os.path.exists(src):
            return fail("缺少运行时资源 %s" % src)
        shutil.copyfile(src, os.path.join(outdir, name))
    print("\n已生成 %d 张图到 %s；charts.json 已回写 no。" % (n, outdir))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
