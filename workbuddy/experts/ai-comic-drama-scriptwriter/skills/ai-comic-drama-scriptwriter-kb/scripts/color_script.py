#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""色彩脚本与画面情绪：逐格色彩规划 + 统一调色方案。口径 2026-09。"""
import argparse, json

MOOD_MAP = {
    "calm": ("暖米白", "浅木色", "高", "低"),
    "suppress": ("灰蓝", "暗绿", "中低", "低"),
    "tense": ("冷青", "血红点缀", "低", "中高"),
    "rage": ("深红", "橙", "中", "极高"),
    "sorrow": ("灰紫", "冷灰", "低", "极低"),
    "hope": ("暖金", "天青", "高", "中"),
    "eerie": ("暗绿紫", "惨白", "低", "低"),
    "divine": ("金紫", "青白", "高", "高"),
}
LUT = {"guofeng": "青橙/复古胶片", "anime": "日系清新", "korean": "冷色电影感", "suspense": "暗调蓝绿"}


def main():
    p = argparse.ArgumentParser(description="色彩脚本与画面情绪")
    p.add_argument("--moods", required=True, help="各格情绪 key，逗号分隔，如 suppress,tense,rage,hope")
    p.add_argument("--lut", default="guofeng", choices=sorted(LUT))
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    keys = [x.strip() for x in a.moods.split(",") if x.strip()]
    bad = [k for k in keys if k not in MOOD_MAP]
    if bad:
        print("未知情绪 key：" + ",".join(bad) + "；可选：" + ",".join(MOOD_MAP)); return
    rows = [{"panel": i + 1, "mood": k, "main": MOOD_MAP[k][0], "aux": MOOD_MAP[k][1],
             "value": MOOD_MAP[k][2], "sat": MOOD_MAP[k][3]} for i, k in enumerate(keys)]
    out = {"panels": len(keys), "color_script": rows, "lut": LUT[a.lut],
           "tolerance": {"色温": "±200K", "亮度": "±5%", "饱和度": "±5%"}}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# 色彩脚本（{len(keys)} 格）　统一 LUT：{LUT[a.lut]}\n")
    print(f"{'格':>3} {'情绪':<10}{'主色':<10}{'辅色':<10}{'明度':<6}{'饱和度':<6}")
    for r in rows:
        print(f"{r['panel']:>3} {r['mood']:<10}{r['main']:<10}{r['aux']:<10}{r['value']:<6}{r['sat']:<6}")
    print("\n统一容差：色温 ±200K｜亮度 ±5%｜饱和度 ±5%")


if __name__ == "__main__":
    main()
