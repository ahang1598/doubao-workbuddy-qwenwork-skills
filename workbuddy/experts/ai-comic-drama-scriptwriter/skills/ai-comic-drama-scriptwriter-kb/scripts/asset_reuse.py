#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""场景资产复用降本测算。口径 2026-09。"""
import argparse, json


def main():
    p = argparse.ArgumentParser(description="场景资产复用降本测算")
    p.add_argument("--episodes", type=int, default=10, help="集数")
    p.add_argument("--shots-per-ep", type=int, default=16, help="每集镜头数")
    p.add_argument("--variants-per-shot", type=int, default=5, help="每镜生成版本数")
    p.add_argument("--reuse-rate", type=float, default=0.5, help="资产复用比例 0-1")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    total_shots = a.episodes * a.shots_per_ep
    naive = total_shots * a.variants_per_shot
    saved = round(naive * a.reuse_rate)
    actual = naive - saved
    out = {"episodes": a.episodes, "shots_total": total_shots,
           "naive_generations": naive, "with_reuse": actual, "saved": saved,
           "reuse_rate_pct": round(a.reuse_rate * 100, 1),
           "cost_saved_pct": round(a.reuse_rate * 100, 1),
           "levers": ["角色三视图复用", "场景基准图多角度变体", "光线变体替代新场景", "群众剪影替代群像", "道具特写替代复杂动作", "通用空镜库"]}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"集数 {a.episodes}｜总镜头 {total_shots}")
    print(f"不复用生成量：{naive} 张")
    print(f"复用后生成量：{actual} 张（节省 {saved} 张，{out['cost_saved_pct']}%）")
    print("\n降本杠杆：")
    for l in out["levers"]:
        print("  - " + l)


if __name__ == "__main__":
    main()
