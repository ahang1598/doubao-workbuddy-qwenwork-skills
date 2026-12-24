#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图标一致性审计：外框占比 / 墨迹覆盖率 / 视觉中心偏移。

把一套图标渲成同尺寸、透明底 PNG 放进一个目录，然后：

    python icon-audit.py <dir>

三个指标（判据见 references/icon-production.md §6）：

    外框占比    = 不透明像素外接框面积 / 画布面积     同组极差 <= 8%
    墨迹覆盖率  = 不透明像素数 / 外接框面积            同组极差 <= 12pp（> 20pp 判失败）
    中心偏移    = 外接框中心与画布中心的偏移 / 画布边长  <= 3%

为什么三个都要量：外框管"光学大小"，墨量管"有没有混用描边与面性"，
中心管"放进网格会不会歪"。只量外框会漏掉"同外框但一张实心一张细线"。

退出码：0 通过 / 1 参数错误 / 2 文件或依赖问题 / 3 有不合规项
依赖：Python 3.8+ 与 Pillow。缺依赖时按文档手算，不要伪造"通过"。
"""

import argparse
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

try:
    from PIL import Image
except ImportError:
    sys.stderr.write("缺少依赖 Pillow：pip install Pillow\n")
    sys.exit(2)

IMG_EXTS = (".png", ".webp")
EXIT_OK, EXIT_ARGS, EXIT_IO, EXIT_FAIL = 0, 1, 2, 3


def out(msg=""):
    sys.stdout.write("%s\n" % msg)


def err(msg):
    sys.stderr.write("%s\n" % msg)


def measure(path, alpha_threshold):
    """返回单个图标的三个指标；无透明通道时抛 ValueError。"""
    with Image.open(path) as src:
        im = src.convert("RGBA")
        alpha = im.getchannel("A")
        w, h = im.size
        hist = alpha.histogram()

    if hist[255] == w * h:
        raise ValueError("整图不透明（无透明通道），无法量墨迹占比；请导出透明底 PNG")

    ink = sum(hist[alpha_threshold + 1:])
    if ink == 0:
        raise ValueError("整图全透明")

    box = alpha.point(lambda v: 255 if v > alpha_threshold else 0).getbbox()
    if box is None:
        raise ValueError("整图全透明")
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    cx = (x0 + x1) / 2.0 / w
    cy = (y0 + y1) / 2.0 / h

    return {
        "name": os.path.basename(path),
        "w": w,
        "h": h,
        "bw": bw,
        "bh": bh,
        "bbox_ratio": (bw * bh) / float(w * h),
        "ink_ratio": ink / float(bw * bh),
        "offset": max(abs(cx - 0.5), abs(cy - 0.5)),
    }


def spread(values):
    return max(values) - min(values)


def collect(directory):
    if not os.path.isdir(directory):
        return None
    names = sorted(
        n for n in os.listdir(directory)
        if os.path.splitext(n)[1].lower() in IMG_EXTS
        and os.path.isfile(os.path.join(directory, n))
    )
    return [os.path.join(directory, n) for n in names]


def build_parser():
    p = argparse.ArgumentParser(
        prog="icon-audit.py",
        description="图标家族一致性审计（外框 / 墨量 / 中心）",
    )
    p.add_argument("dir", help="存放同尺寸透明底 PNG 的目录（整目录视为同一套）")
    p.add_argument("--bbox-spread", type=float, default=0.08,
                   help="外框占比极差上限，默认 0.08")
    p.add_argument("--ink-spread", type=float, default=0.12,
                   help="墨迹覆盖率极差告警线（百分比点），默认 0.12")
    p.add_argument("--ink-fail", type=float, default=0.20,
                   help="墨迹覆盖率极差失败线，默认 0.20")
    p.add_argument("--center-max", type=float, default=0.03,
                   help="中心偏移上限，默认 0.03")
    p.add_argument("--alpha-threshold", type=int, default=8,
                   help="判定为不透明的 alpha 阈值，默认 8")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)

    if args.ink_fail < args.ink_spread:
        err("参数矛盾：--ink-fail 不能小于 --ink-spread")
        return EXIT_ARGS

    files = collect(args.dir)
    if files is None:
        err("目录不存在：%s" % args.dir)
        return EXIT_IO
    if not files:
        err("目录下没有 PNG / WebP 图片：%s" % args.dir)
        return EXIT_IO

    rows, unreadable = [], []
    for path in files:
        try:
            rows.append(measure(path, args.alpha_threshold))
        except Exception as exc:
            unreadable.append((os.path.basename(path), str(exc)))

    if not rows:
        err("没有可测量的图标：")
        for name, why in unreadable:
            err("  ! %s: %s" % (name, why))
        return EXIT_IO

    out("图标一致性审计 · %d 个文件" % len(rows))
    out()
    out("  %-38s %-10s %-10s %-10s %s"
        % ("文件", "画布", "外框占比", "墨迹覆盖", "中心偏移"))
    for r in rows:
        out("  %-38s %-10s %-10s %-10s %s"
            % (r["name"], "%dx%d" % (r["w"], r["h"]),
               "%.0f%%" % (r["bbox_ratio"] * 100),
               "%.0f%%" % (r["ink_ratio"] * 100),
               "%.1f%%" % (r["offset"] * 100)))
    out()

    problems, warnings = [], []

    if len(rows) >= 2:
        bbox_values = [r["bbox_ratio"] for r in rows]
        ink_values = [r["ink_ratio"] for r in rows]

        bbox_delta = spread(bbox_values)
        ink_delta = spread(ink_values)

        out("外框占比：%.0f%% – %.0f%%（极差 %.1fpp，上限 %.1fpp）"
            % (min(bbox_values) * 100, max(bbox_values) * 100,
               bbox_delta * 100, args.bbox_spread * 100))
        out("墨迹覆盖：%.0f%% – %.0f%%（极差 %.1fpp，告警 %.1fpp / 失败 %.1fpp）"
            % (min(ink_values) * 100, max(ink_values) * 100,
               ink_delta * 100, args.ink_spread * 100, args.ink_fail * 100))
        out()

        if bbox_delta > args.bbox_spread:
            worst = max(rows, key=lambda r: abs(r["bbox_ratio"] - sum(bbox_values) / len(rows)))
            problems.append(
                "外框占比极差 %.1fpp 超上限 %.1fpp —— 光学大小不齐；跳出项：%s（%.0f%%）"
                % (bbox_delta * 100, args.bbox_spread * 100,
                   worst["name"], worst["bbox_ratio"] * 100))

        if ink_delta > args.ink_fail:
            problems.append(
                "墨迹覆盖极差 %.1fpp 超失败线 %.1fpp —— 极可能混用了描边与面性，或有图标过重"
                "（若本组含同一图标的描边/面性双态，请分目录再测：实心必然更重）"
                % (ink_delta * 100, args.ink_fail * 100))
        elif ink_delta > args.ink_spread:
            warnings.append(
                "墨迹覆盖极差 %.1fpp 超告警线 %.1fpp —— 建议逐张比对，确认不是风格混用"
                % (ink_delta * 100, args.ink_spread * 100))

    for r in rows:
        if r["offset"] > args.center_max:
            problems.append(
                "%s 中心偏移 %.1f%% 超上限 %.1f%% —— 放进网格会歪"
                % (r["name"], r["offset"] * 100, args.center_max * 100))
        if r["bbox_ratio"] >= 0.92:
            warnings.append(
                "%s 外框占画布 %.0f%% —— 接近顶边，留白（呼吸区）不足"
                % (r["name"], r["bbox_ratio"] * 100))

    if warnings:
        out("告警 %d 项：" % len(warnings))
        for msg in warnings:
            out("  ~ %s" % msg)
        out()

    if problems:
        out("需修 %d 项：" % len(problems))
        for msg in problems:
            out("  ! %s" % msg)
        out()
    else:
        out("量化验收通过：外框、墨量、中心均在阈值内。")
        out("（人眼三测仍需做：缩略 / 剪影 / 成排，见 icon-production.md §7）")
        out()

    if unreadable:
        err("无法读取 %d 个文件（上述结论未包含）：" % len(unreadable))
        for name, why in unreadable:
            err("  ! %s: %s" % (name, why))
        return EXIT_IO

    return EXIT_FAIL if problems else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
