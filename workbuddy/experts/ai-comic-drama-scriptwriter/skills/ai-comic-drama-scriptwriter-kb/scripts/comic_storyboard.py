#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分格分镜脚本生成器：把分格脚本结构化为标准分镜表。资源库口径：2026-09。"""
import argparse, json

SHOT_CYCLE = ["大特写", "特写", "近景", "中景", "全景", "远景"]
TARGET_RATIO = {"特写": 0.25, "近景": 0.30, "中景": 0.30, "全景": 0.10, "远景": 0.05}


def main():
    p = argparse.ArgumentParser(description="生成标准十二栏分镜表（Markdown/JSON）")
    p.add_argument("--panels", type=int, default=16, help="格数，默认 16")
    p.add_argument("--total", type=float, default=90.0, help="总时长秒，默认 90")
    p.add_argument("--format", choices=["md", "json"], default="md")
    a = p.parse_args()
    if a.panels <= 0:
        print("格数必须为正整数"); return
    per = round(a.total / a.panels, 1)
    rows = []
    for i in range(1, a.panels + 1):
        rows.append({
            "no": f"S01E01-{i:02d}", "dur": per,
            "shot": SHOT_CYCLE[(i - 1) % 5], "comp": "__", "light": "__",
            "action": "__", "emotion": "__", "line": "__", "sfx": "__",
            "camera": "Scale 100%->108% 缓入缓出", "prompt": "[前缀] + __",
            "slice": "是" if i in (5, 12) else "否",
        })
    if a.format == "json":
        print(json.dumps({"per_panel": per, "panels": rows}, ensure_ascii=False, indent=2)); return
    print(f"# 分镜表（{a.panels} 格 / {a.total:.0f}s / 单格 {per}s）\n")
    print("| 镜号 | 时长 | 景别 | 画面构图 | 光线 | 动作 | 情绪 | 台词 | 音效 | 运镜 | 生图Prompt | 切片 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['no']} | {r['dur']}s | {r['shot']} | {r['comp']} | {r['light']} | {r['action']} | {r['emotion']} | {r['line']} | {r['sfx']} | {r['camera']} | {r['prompt']} | {r['slice']} |")
    print("\n目标景别占比：" + ", ".join(f"{k} {int(v*100)}%" for k, v in TARGET_RATIO.items()))


if __name__ == "__main__":
    main()
