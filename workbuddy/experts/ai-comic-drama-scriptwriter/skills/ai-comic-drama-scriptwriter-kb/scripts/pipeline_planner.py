#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""工业化流水线排期：九阶段工时与角色分工。口径 2026-09。"""
import argparse, json

STAGES = [
    ("选题立项", 0.5, 0.5, 0.5), ("剧本创作", 2.5, 1.0, 0.5), ("分镜脚本", 1.5, 0.5, 0.5),
    ("提示词工程", 1.5, 0.5, 0.5), ("画面生成", 4.0, 1.5, 1.0), ("配音制作", 1.0, 0.5, 0.5),
    ("动态与后期", 2.5, 1.0, 0.5), ("成片终审", 0.5, 0.5, 0.5), ("分发运营", 0.5, 0.5, 0.5),
]


def main():
    p = argparse.ArgumentParser(description="工业化流水线排期")
    p.add_argument("--mode", choices=["solo_new", "solo_pro", "team"], default="solo_pro")
    p.add_argument("--episodes", type=int, default=10)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    idx = {"solo_new": 1, "solo_pro": 2, "team": 3}[a.mode]
    rows = [{"stage": n, "days_per_ep": t[idx - 1]} for n, t in
            [(n, (a1, b, c)) for n, a1, b, c in STAGES]]
    per_ep = round(sum(r["days_per_ep"] for r in rows), 1)
    total = round(per_ep * a.episodes, 1)
    roles = {"编剧": "选题 / 剧本 / 分镜 / Prompt", "美术": "生图 / 一致性 / 筛选",
             "声音": "配音 / 口型 / 音效配乐", "后期": "运镜 / 剪辑 / 字幕 / 调色"}
    out = {"mode": a.mode, "episodes": a.episodes, "per_episode_days": per_ep,
           "total_days": total, "stages": rows, "roles": roles,
           "levers": ["模板化", "资产复用", "批量生成", "前置编剧", "并行推进"]}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# 流水线排期（模式 {a.mode}｜{a.episodes} 集）\n")
    print(f"{'阶段':<12}{'天/集':>7}")
    for r in rows:
        print(f"{r['stage']:<12}{r['days_per_ep']:>7}")
    print(f"\n单集合计：{per_ep} 天｜{a.episodes} 集合计：{total} 天")
    print("\n角色分工：")
    for k, v in roles.items():
        print(f"  {k}：{v}")
    print("\n产能杠杆：" + "、".join(out["levers"]))


if __name__ == "__main__":
    main()
