#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""标题 / 封面 A/B 实验室：生成候选并规划测试。口径 2026-09。"""
import argparse, json

FORMULAS = {
    "悬念钩子型": "大婚当日，她撕碎婚书转身跳下城楼，三军将士齐刷刷下跪……",
    "冲突对立型": "绝世神医 vs 废柴嫡女：她的银针能杀人也能救人",
    "反转型": "全宗门都以为她是废物，直到上古神兽跪在她脚边叫主人",
    "情感共鸣型": "母妃被打入冷宫那天，6 岁的她学会了自己擦眼泪",
    "设定新奇型": "转生为皇后第 3 天，我发现皇上能听到我的心声",
}
COVER = {
    "bilibili": ("1146x717（16:10）/ 1920x1080", ["核心画面", "5-10 字标题", "漫画边框"]),
    "douyin": ("1080x1920（9:16）/ 视频首帧", ["情绪张力画面", "5-10 字标题", "光束或边框"]),
    "xiaohongshu": ("1080x1440（3:4）", ["画风展示", "钩子文字", "人物特写"]),
}


def main():
    p = argparse.ArgumentParser(description="标题与封面 A/B 实验室")
    p.add_argument("--theme", required=True, help="剧集主题，用于生成候选标题")
    p.add_argument("--platform", choices=sorted(COVER), default="douyin")
    p.add_argument("--variants", type=int, default=2, help="每个公式生成候选数")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    cands = []
    for i, (k, tpl) in enumerate(FORMULAS.items(), 1):
        for j in range(1, a.variants + 1):
            cands.append({"id": f"T{i}-{j}", "formula": k,
                          "title": f"【{a.theme}】" + tpl.split("：")[-1] if "：" in tpl else f"【{a.theme}】" + tpl})
    size, elems = COVER[a.platform]
    plan = {
        "test_items": ["首格版本 x2", "封面 x2", "标题 x2", "集尾钩版本 x2"],
        "windows": {"封面/标题": "4 小时", "首格": "24 小时", "集尾钩": "48 小时"},
        "rule": "每次只测一个变量，否则无法归因",
        "keep": "CTR / 3 秒留存 / 追读率高者",
    }
    out = {"theme": a.theme, "candidates": cands, "cover": {"platform": a.platform, "size": size, "elements": elems},
           "plan": plan}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# 标题候选（{len(cands)} 条）\n")
    for c in cands:
        print(f"  [{c['id']}]（{c['formula']}）{c['title']}")
    print(f"\n封面（{a.platform}）：尺寸 {size}")
    print("  必备元素：" + " / ".join(elems))
    print("\nA/B 计划：")
    for k, v in plan["windows"].items():
        print(f"  {k}：判读窗口 {v}")
    print("  " + plan["rule"])
    print("  保留：" + plan["keep"])


if __name__ == "__main__":
    main()
