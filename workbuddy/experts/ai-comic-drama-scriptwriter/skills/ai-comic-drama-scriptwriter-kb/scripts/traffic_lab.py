#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""投流素材与切片实验室：切片点位表 + 素材标题库。口径 2026-09。"""
import argparse, json

TITLE_FORMULAS = {
    "悬念钩子型": "大婚当日，她撕碎婚书转身跳下城楼，三军将士齐刷刷下跪……",
    "冲突对立型": "绝世神医 vs 废柴嫡女：她的银针能杀人也能救人",
    "反转型": "全宗门都以为她是废物，直到上古神兽跪在她脚边叫主人",
    "情感共鸣型": "母妃被打入冷宫那天，6 岁的她学会了自己擦眼泪",
    "设定新奇型": "转生为皇后第 3 天，我发现皇上能听到我的心声",
}
COVER = {"bilibili": ("1146x717 或 1920x1080", "核心画面 + 标题字 + 边框"),
         "douyin": ("1080x1920 或视频首帧", "情绪张力 + 5-10 字标题"),
         "xiaohongshu": ("1080x1440", "画风展示 + 钩子文字")}


def main():
    p = argparse.ArgumentParser(description="投流切片与素材实验室")
    p.add_argument("--episodes", type=int, default=3, help="前 N 集")
    p.add_argument("--slices-per-ep", type=int, default=2, help="每集切片数")
    p.add_argument("--platform", choices=sorted(COVER), default="douyin")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    rows = []
    for e in range(1, a.episodes + 1):
        density = a.slices_per_ep * 2 if e <= 3 else a.slices_per_ep
        for i in range(density):
            rows.append({"ep": e, "code": f"E{e:02d}-S{i+1}", "duration": "15s",
                         "theme": "__", "key_line": "__", "mood": "__", "title": "__"})
    sizes, elems = COVER[a.platform]
    out = {"slices": rows, "slice_count": len(rows), "title_formulas": TITLE_FORMULAS,
           "cover": {"platform": a.platform, "size": sizes, "elements": elems},
           "rule": "每集 >=1 个 15 秒可独立成立切片；前 3 集密度翻倍（70% 投流素材来自前 3 集）"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# 切片点位表（{len(rows)} 个切片）\n")
    print(f"{'集':>3} {'编号':<12}{'时长':<6}{'主题':<12}{'核心台词':<14}{'建议标题'}")
    for r in rows:
        print(f"{r['ep']:>3} {r['code']:<12}{r['duration']:<6}{r['theme']:<12}{r['key_line']:<14}{r['title']}")
    print("\n素材标题五公式：")
    for k, v in TITLE_FORMULAS.items():
        print(f"  {k}：{v}")
    print(f"\n封面（{a.platform}）：尺寸 {sizes}｜必备元素 {elems}")
    print("\n" + out["rule"])


if __name__ == "__main__":
    main()
