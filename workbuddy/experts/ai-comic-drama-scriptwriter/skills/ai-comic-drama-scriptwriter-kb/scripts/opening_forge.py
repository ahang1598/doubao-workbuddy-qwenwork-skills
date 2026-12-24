#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""开场钩锻造台（分格版，8 式）。口径 2026-09。"""
import argparse, json

PATTERNS = [
    ("1 结果前置", "先给最惨/最强的结果，再倒叙", "她跪在雨里，手里是烧掉的婚书"),
    ("2 反常识事件", "违背常理的一幕", "葬礼上，死者本人推门进来"),
    ("3 炸裂台词", "一句话点燃冲突", "这份遗嘱，把你们全家都排除在外。"),
    ("4 视觉冲击", "极致画面", "满屏鲜红，一滴血落在雪地上"),
    ("5 身份反差", "画面与身份冲突", "西装男跪在工地搬砖"),
    ("6 信息断层", "观众知道角色不知道", "她的丈夫正在签字转移财产"),
    ("7 时间锚点", "明确倒计时/限期", "日历上离婚倒计时 3 天被红笔圈住"),
    ("8 问题直给", "抛出必须回答的问题", "手机屏上：孩子不是他的"),
]


def main():
    p = argparse.ArgumentParser(description="开场钩锻造台（前 3 秒/前 3 格）")
    p.add_argument("--genre", help="题材，用于生成建议")
    p.add_argument("--pick", type=int, choices=range(1, 9), help="选定式号")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.pick:
        name, struct, ex = PATTERNS[a.pick - 1]
        out = {"pattern": name, "structure": struct, "example": ex,
               "frames": ["格1（3-4s）：钩子 - " + ex, "格2（4-5s）：情境建立（禁用旁白）", "格3（4-5s）：冲突引入"]}
        print(json.dumps(out, ensure_ascii=False, indent=2) if a.json else
              f"【{name}】\n结构：{struct}\n示例：{ex}\n\n开场三格：\n" + "\n".join(out["frames"])); return
    if a.json:
        print(json.dumps([{"id": i + 1, "name": n, "structure": s, "example": e} for i, (n, s, e) in enumerate(PATTERNS)], ensure_ascii=False, indent=2)); return
    print("开场八式（前 3 秒必炸）" + (f"（题材：{a.genre}）" if a.genre else ""))
    for i, (n, s, e) in enumerate(PATTERNS, 1):
        print(f"  {i}. {n}｜{s}｜例：{e}")
    print("\n开场三格：格1 钩子（3-4s）→ 格2 情境建立（禁用旁白）→ 格3 冲突引入")
    print("禁止：旁白铺垫 / 天气描写 / 背景介绍 / 人物自我介绍 / 慢镜氛围")


if __name__ == "__main__":
    main()
