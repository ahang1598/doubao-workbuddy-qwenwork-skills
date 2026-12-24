#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分格网格布局规划：一集的格页排布与阅读流。口径 2026-09。
注：本工具规划的是「生产排布」（每格在分镜表中的分组与阅读顺序），
与平台展示形态无关；漫剧以逐格播放为主。"""
import argparse, json

LAYOUTS = {
    "3x4": (3, 4, "竖屏经典 12 格（抖音/快手）"),
    "4x4": (4, 4, "竖屏 16 格（红果标准）"),
    "4x5": (4, 5, "竖屏 20 格（红果长版）"),
    "5x6": (5, 6, "竖屏/横屏 30 格（B站长弧线）"),
}


def main():
    p = argparse.ArgumentParser(description="分格网格布局规划")
    p.add_argument("--layout", choices=sorted(LAYOUTS), default="4x4")
    p.add_argument("--json", action="store_true")
    p.add_argument("--list", action="store_true")
    a = p.parse_args()
    if a.list:
        for k, (c, r, d) in LAYOUTS.items():
            print(f"  {k}  {c}x{r}={c*r} 格  {d}")
        return
    cols, rows, desc = LAYOUTS[a.layout]
    total = cols * rows
    beat = []
    for i in range(1, total + 1):
        r = (i - 1) // cols + 1
        c = (i - 1) % cols + 1
        zone = "钩子" if i <= 2 else ("人设" if i <= 4 else ("冲突" if i <= max(5, int(total*0.75)) else "反转/悬念"))
        beat.append({"panel": i, "row": r, "col": c, "zone": zone, "reading_order": i})
    out = {"layout": a.layout, "grid": f"{cols}x{rows}", "total_panels": total,
           "desc": desc, "panels": beat,
           "note": "漫剧以逐格播放为主，本布局用于分镜表分组与阅读流管理"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# {desc}｜{cols}x{rows} = {total} 格\n")
    for r in range(1, rows + 1):
        line = []
        for c in range(1, cols + 1):
            idx = (r - 1) * cols + c
            line.append(f"{idx:>3}")
        print("  " + " ".join(line))
    print("\n分区：" + " | ".join(f"{z}:{sum(1 for b in beat if b['zone']==z)} 格"
                                  for z in ["钩子", "人设", "冲突", "反转/悬念"]))


if __name__ == "__main__":
    main()
