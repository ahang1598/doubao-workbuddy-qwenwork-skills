#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""竖屏/横屏与平台格式适配器。口径 2026-09。"""
import argparse, json

PLATFORM = {
    "douyin": {"ratio": "9:16", "sec": 75, "panels": 14, "sub_area": "底部 15%", "same_frame": 2, "camera": "纵向推拉/上下摇"},
    "kuaishou": {"ratio": "9:16", "sec": 75, "panels": 14, "sub_area": "底部 15%", "same_frame": 2, "camera": "纵向推拉"},
    "hongguo": {"ratio": "9:16", "sec": 105, "panels": 18, "sub_area": "底部 15%", "same_frame": 2, "camera": "纵向推拉 + 视差"},
    "bilibili": {"ratio": "16:9", "sec": 180, "panels": 26, "sub_area": "底部 10%", "same_frame": 4, "camera": "横向摇移"},
    "tencent": {"ratio": "16:9", "sec": 180, "panels": 26, "sub_area": "底部 10%", "same_frame": 4, "camera": "横向摇移"},
}


def main():
    p = argparse.ArgumentParser(description="竖屏/横屏与平台格式适配器")
    p.add_argument("--from", dest="src", required=True, choices=sorted(PLATFORM))
    p.add_argument("--to", dest="dst", required=True, choices=sorted(PLATFORM))
    p.add_argument("--panels", type=int, help="原格数（可选，默认取源的基准）")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    s, d = PLATFORM[a.src], PLATFORM[a.dst]
    panels = a.panels or s["panels"]
    scale = d["sec"] / s["sec"]
    new_panels = max(8, round(panels * scale))
    steps = [
        f"画幅：{s['ratio']} -> {d['ratio']}（生图参数同步改）",
        f"格数：{panels} -> {new_panels}（{'拆镜' if new_panels > panels else '合镜'}）",
        f"单格时长：{round(s['sec']/panels,1)}s -> {round(d['sec']/new_panels,1)}s",
        f"同框人数上限：{s['same_frame']} -> {d['same_frame']}",
        f"字幕区：{s['sub_area']} -> {d['sub_area']}",
        f"运镜偏好：{s['camera']} -> {d['camera']}",
        "重写构图（不可只改比例参数）",
    ]
    out = {"from": a.src, "to": a.dst, "target_ratio": d["ratio"], "target_sec": d["sec"],
           "target_panels": new_panels, "steps": steps}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# 画幅/平台适配：{a.src} -> {a.dst}\n")
    for i, st in enumerate(steps, 1):
        print(f"  {i}. {st}")
    print("\n铁律：不可只改比例参数——构图 / 拆镜 / 字幕位置 / 单格时长必须同步重排。")


if __name__ == "__main__":
    main()
