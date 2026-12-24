#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cover 封面拼装脚本（v2 · 30 套布局）

把「AI 组件 + 文字层」拼成一张 3:4 封面单文件 HTML（零外链）。

用法：
    python build_cover.py --city chengdu --cityname 成都 --cityen CHENGDU \
        --title "巴适得板" --title2 "在成都慢慢耍" --hook "巴适得板" \
        --list "宽窄巷子喝盖碗茶,熊猫基地赶早,吃一顿牛油火锅,人民公园掏耳朵" \
        --days 4 --nights 3 --people 2 --budget 3200 \
        --comps panda,hotpot,gate,tea --palette hotpot --layout L01 \
        --out cover.html

两个维度决定版式：
    --layout   L01..L30 共 30 套构图；同城两次不要落在同一族（见 --list-layouts）
    --comps    有组件 → 照片版；无组件 → 通用版（拍立得/符号 + 文字主导）

通用版不是降级版，是另一种风格（文字主导 + 城市配色），任何城市都能出。
"""
import os
import sys
import io
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import layouts as LY  # noqa: E402


def collect_comps(args):
    out = []
    if args.comps:
        for name in [x.strip() for x in args.comps.split(",") if x.strip()]:
            p = os.path.join(HERE, "assets", "city", args.city, name + ".webp")
            if os.path.isfile(p):
                out.append(p)
            else:
                sys.stderr.write("提示：组件 %s 不存在，跳过\n" % name)
    return out


def pick_layout(args, ncomp):
    """自动选布局。

    只挑「元素少、字大」的布局：封面在手机上会缩到约 390px 宽（原尺寸 900），
    满版小格（L26）这类密集布局缩完就糊成一团，不适合当攻略第一屏。
    """
    import json
    import random
    tlen = len(args.title or "")
    if ncomp >= 3:
        pool = ["L07", "L08", "L05", "L30", "L03", "L09"]
    elif ncomp >= 1:
        pool = ["L01", "L06", "L10", "L14", "L02", "L22"]
    else:
        pool = ["L20", "L21", "L23", "L24", "L25", "L12", "L15",
                "L11", "L28", "L27", "L17", "L18", "L01"]
    if tlen >= 6:
        pool = [x for x in pool if x not in ("L04", "L17")]
    if not pool:
        pool = ["L01"]
    state = os.path.join(os.path.dirname(os.path.abspath(args.out)), ".cover_last.json")
    try:
        with io.open(state, encoding="utf-8") as f:
            last = json.load(f)
    except Exception:
        last = {}
    prev = last.get(args.city)
    if not isinstance(prev, list):
        prev = [prev] if prev else []
    prev = [p for p in prev if p in pool]
    if prev and len(pool) - len(prev) >= 2:
        pool = [x for x in pool if x not in prev]
    # 全局去重：连续生成不同城市时，也不要撞最近一次用过的布局
    glob = last.get("__global__")
    if not isinstance(glob, list):
        glob = [glob] if glob else []
    if len(pool) > 1 and glob:
        pool = [x for x in pool if x not in glob[-3:]] or pool
    choice = random.choice(pool)
    try:
        last[args.city] = (prev + [choice])[-3:]
        last["__global__"] = (glob + [choice])[-3:]
        with io.open(state, "w", encoding="utf-8") as f:
            json.dump(last, f, ensure_ascii=False)
    except Exception:
        pass
    return choice


def build(args):
    comps = collect_comps(args)
    ctx = LY.Ctx(args, comps)
    layout = args.layout
    if layout == "auto":
        layout = pick_layout(args, len(comps))
    body = LY.render(ctx, layout)
    if args.fragment:
        html = LY.fragment(ctx, body, LY.ALIAS.get(layout, layout))
        kind = "片段（可直接嵌进攻略 HTML 第一屏）"
    else:
        html = LY.page(ctx, LY.ALIAS.get(layout, layout), body)
        kind = "独立页面"

    with io.open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    mode = "照片版（%d 组件）" % len(comps) if comps else "通用版（文字主导）"
    print("封面已生成：%s" % args.out)
    print("布局：%s %s | 模式：%s | 配色：%s | 底纸：%s | 形态：%s | 体积：%d KB"
          % (layout, LY.LAYOUTS[LY.ALIAS.get(layout, layout)][0],
             mode, args.palette, ctx.paper, kind, os.path.getsize(args.out) // 1024))
    return 0


def show_layouts():
    print("30 套布局（同名带 * 的是旧参数别名）\n")
    fam = {}
    for k in sorted(LY.LAYOUTS):
        name, _fn, fit = LY.LAYOUTS[k]
        fam.setdefault(LY.FAMILY.get(k, "-"), []).append(k)
        print("  %s  %-22s %s" % (k, name, fit))
    print("\n族群（同城两次不要落在同一族）：")
    for f, ks in sorted(fam.items()):
        print("  %-9s %s" % (f, " ".join(ks)))
    print("\n旧别名：top→L01  bottom→L02  center→L03")
    return 0


def main():
    if "--list-layouts" in sys.argv:
        sys.exit(show_layouts())
    ap = argparse.ArgumentParser(description="cover 封面拼装（30 套布局）")
    ap.add_argument("--city", required=True, help="城市 key（查组件用，如 chengdu）")
    ap.add_argument("--cityname", default=None, help="显示用城市名，如 成都")
    ap.add_argument("--cityen", default=None, help="英文名，如 CHENGDU")
    ap.add_argument("--layout", default="auto",
                    help="构图：auto（默认，按组件数与标题长度自动选并避开该城上次用过的）"
                         "或 L01..L30（旧参数 top/bottom/center 仍可用）。用 --list-layouts 查看全部")
    ap.add_argument("--title", required=True, help="主标题（建议用方言）")
    ap.add_argument("--title2", default="", help="副标题")
    ap.add_argument("--hook", default="", help="气泡文案，可留空")
    ap.add_argument("--list", default="", help="清单，逗号分隔，最多 5 条")
    ap.add_argument("--list-title", default="这趟一定要做的")
    ap.add_argument("--days", default="", help="天数")
    ap.add_argument("--nights", default="", help="晚数")
    ap.add_argument("--people", default="", help="人数")
    ap.add_argument("--budget", type=int, default=0, help="人均预算（数字）")
    ap.add_argument("--comps", default="", help="组件名，逗号分隔；留空走通用版")
    ap.add_argument("--symbols", default="sun,cloud,wave",
                    help="通用版符号，逗号分隔。可用：" + "/".join(LY.SYMBOLS))
    ap.add_argument("--palette", default="sun", help="配色预设：" + "/".join(LY.PALETTES))
    ap.add_argument("--c1", default=None, help="自定义主色")
    ap.add_argument("--c2", default=None, help="自定义辅色")
    ap.add_argument("--font", default="xingkai", help="字体：" + "/".join(LY.FONTS))
    ap.add_argument("--postmark", default="", help="邮戳日期，如 2026.12")
    ap.add_argument("--no-note", action="store_true", help="不加「示例数据」字样")
    ap.add_argument("--out", default="cover.html", help="输出路径")
    ap.add_argument("--fragment", action="store_true",
                    help="输出片段而非独立页面：作用域 CSS + 自适应缩放，直接放进攻略 HTML 第一屏")
    ap.add_argument("--list-layouts", action="store_true", help="列出 30 套布局后退出")
    args = ap.parse_args()
    sys.exit(build(args))


if __name__ == "__main__":
    main()
