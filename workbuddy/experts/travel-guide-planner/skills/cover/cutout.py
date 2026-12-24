#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cover 组件抠图流水线

把 AI 生成的「纯品红背景」图抠成透明底组件。

用法：
    python cutout.py <输入图> <输出.webp> [--maxw 520] [--label 名称]

前置：AI 生图时 prompt 必须要求「背景为纯品红色 #FF00FF」，否则抠不干净。
      红色主体（火锅等）容易让 AI 画红色背景，需在 prompt 里强调「不是红色、不是暗红」。

流程：
    1. 品红判据 + 四边连通域 BFS（只删与边缘连通的品红，保留组件内部的品红）
    2. 强制清掉右下角水印区
    3. 腐蚀 2px，切掉带色溢的最外圈
    4. despill：边缘带去掉品红溢出
    5. 裁到内容包围盒，按 --maxw 等比缩小
    6. 存 webp（体积约为 png 的 1/3）
"""
import sys
import io
import os
import argparse

try:
    from PIL import Image, ImageFilter
    import numpy as np
except ImportError:
    sys.stderr.write("需要 Pillow 与 numpy：pip install pillow numpy\n")
    sys.exit(2)


def cutout(src, dst, maxw=520, label=None):
    name = label or os.path.splitext(os.path.basename(dst))[0]
    im = Image.open(src).convert("RGB")
    a = np.array(im).astype(np.float32)
    h, w, _ = a.shape
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]

    # 1) 品红判据。阈值放宽到 B>95：实测有的图品红是 #E6007E（B=126），卡太严会整张抠不出来
    mag = (R > 150) & (B > 95) & (G < 110) & ((R - G) > 70) & ((B - G) > 70)
    pct = mag.sum() / (h * w) * 100
    if pct < 3:
        sys.stderr.write(
            "[%s] 警告：品红像素只占 %.1f%%，背景可能不是纯品红。\n"
            "       请重新生图，prompt 里强调「背景必须是纯品红色 #FF00FF，不是红色、不是暗红」。\n"
            % (name, pct)
        )

    # 2) 连通域 BFS。起点用「所有边缘上的品红像素」而不是四角——
    #    门楼这类图有石板地面盖住四角，只从四角起会完全不生效
    bg = np.zeros((h, w), bool)
    vis = np.zeros((h, w), bool)
    starts = [(y, x) for y in (0, h - 1) for x in range(0, w, 2) if mag[y, x]]
    starts += [(y, x) for x in (0, w - 1) for y in range(0, h, 2) if mag[y, x]]
    for y, x in starts:
        vis[y, x] = True
    stack = list(starts)
    while stack:
        y, x = stack.pop()
        bg[y, x] = True
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not vis[ny, nx] and mag[ny, nx]:
                vis[ny, nx] = True
                stack.append((ny, nx))

    # 3) 右下角水印区强制透明
    bg[int(h * 0.905):h, int(w * 0.81):w] = True

    alpha = np.where(bg, 0, 255).astype(np.uint8)

    # 4) 腐蚀 2px，切掉带品红色溢的最外圈
    er = np.array(Image.fromarray(alpha).filter(ImageFilter.MinFilter(5)))
    alpha2 = np.maximum(np.array(Image.fromarray(er).filter(ImageFilter.GaussianBlur(1.0))), er)

    # 5) despill：只处理紧贴透明区的边缘带
    trans = Image.fromarray((alpha2 == 0).astype(np.uint8) * 255)
    edge = (np.array(trans.filter(ImageFilter.MaxFilter(11))) > 0) & (alpha2 > 0)
    spill = np.clip((R + B) / 2.0 - G, 0, 255)
    spill = np.where(edge, spill, 0)
    rgb = np.dstack([
        np.clip(R - spill * 0.7, 0, 255),
        np.clip(G + spill * 0.95, 0, 255),
        np.clip(B - spill * 0.7, 0, 255),
    ]).astype(np.uint8)

    out = Image.fromarray(np.dstack([rgb, alpha2]), "RGBA")
    bbox = out.getbbox()
    if bbox is None:
        sys.stderr.write("[%s] 抠图失败：整张都被判成背景。检查原图背景色。\n" % name)
        return None
    out = out.crop(bbox)

    # 6) 等比缩小 + 存 webp
    if out.width > maxw:
        r = maxw / out.width
        out = out.resize((maxw, int(out.height * r)), Image.LANCZOS)
    out.save(dst, "WEBP", quality=86, method=6)

    kb = os.path.getsize(dst) // 1024
    print("[%s] 背景 %.0f%% | 输出 %dx%d | %d KB" % (name, bg.sum() / (h * w) * 100, out.width, out.height, kb))
    return out


def main():
    ap = argparse.ArgumentParser(description="cover 组件抠图（品红色键）")
    ap.add_argument("src", help="AI 生成的品红背景图")
    ap.add_argument("dst", help="输出 webp 路径")
    ap.add_argument("--maxw", type=int, default=520, help="最大宽度，默认 520")
    ap.add_argument("--label", default=None, help="日志里的名称")
    args = ap.parse_args()
    if not os.path.isfile(args.src):
        sys.stderr.write("找不到输入文件：%s\n" % args.src)
        sys.exit(1)
    os.makedirs(os.path.dirname(os.path.abspath(args.dst)), exist_ok=True)
    if cutout(args.src, args.dst, args.maxw, args.label) is None:
        sys.exit(1)


if __name__ == "__main__":
    main()
