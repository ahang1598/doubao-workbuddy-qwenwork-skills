#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""集尾钩与续看设计器（8 型）。口径 2026-09。"""
import argparse, json

HOOKS = [
    ("物件揭示", "一件不属于此处的物品出现", "桌角露出一枚不属于这个家的耳钉"),
    ("人物登场", "新角色只露一角", "一只手搭上肩膀，只看到袖口"),
    ("台词炸点", "一句话炸出信息", "这份亲子鉴定，是你自己做的吧。"),
    ("身份揭露", "观众看到真相", "他的手机屏亮起：任务完成"),
    ("生死悬念", "极端处境戛然而止", "车轮擦地声，画面骤黑"),
    ("反转预告", "关系反转", "她摘下面具，是反派的脸"),
    ("时间倒计时", "明确期限", "日历上红笔圈住的日期只剩一天"),
    ("选择题", "强行让观众参与", "两条路，她必须选一条"),
]


def main():
    p = argparse.ArgumentParser(description="集尾钩设计器")
    p.add_argument("--pick", type=int, choices=range(1, 9))
    p.add_argument("--list", action="store_true")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.pick:
        n, s, e = HOOKS[a.pick - 1]
        out = {"type": n, "structure": s, "example": e,
               "spec": {"末格时长": "4-6s", "兑现窗口": "下一集前 30 秒", "听觉钩": "音效骤停或 BGM 断", "节奏": "先给满足，再抛新悬念"}}
        print(json.dumps(out, ensure_ascii=False, indent=2) if a.json else
              f"【{n}】{s}\n示例：{e}\n\n规格：末格 4-6s｜下一集前 30s 兑现｜音效骤停｜先满足再抛悬念"); return
    if a.json:
        print(json.dumps([{"id": i+1, "type": n, "structure": s, "example": e} for i, (n, s, e) in enumerate(HOOKS)], ensure_ascii=False, indent=2)); return
    print("集尾钩八型")
    for i, (n, s, e) in enumerate(HOOKS, 1):
        print(f"  {i}. {n}｜{s}｜例：{e}")
    print("\n铁律：末格关联具体物件/事件；下一集前 30 秒兑现；先给满足再抛悬念；末格配音效骤停。")


if __name__ == "__main__":
    main()
