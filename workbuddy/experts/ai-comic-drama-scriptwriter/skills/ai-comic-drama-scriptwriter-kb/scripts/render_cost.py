#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生图成本与工时估算（含重生成率）。口径 2026-09。"""
import argparse, json


def main():
    p = argparse.ArgumentParser(description="生图成本与工时估算")
    p.add_argument("--episodes", type=int, default=10)
    p.add_argument("--shots-per-ep", type=int, default=16)
    p.add_argument("--variants", type=int, default=5, help="每镜版本数")
    p.add_argument("--reuse-rate", type=float, default=0.5, help="资产复用率 0-1")
    p.add_argument("--regen-rate", type=float, default=0.25, help="重生成率 0-1")
    p.add_argument("--cost-per-image", type=float, default=0.15, help="单张生成成本（元）")
    p.add_argument("--sec-per-image", type=float, default=45, help="单张平均耗时（秒）")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    shots = a.episodes * a.shots_per_ep
    base = shots * a.variants
    after_reuse = base * (1 - a.reuse_rate)
    with_regen = after_reuse * (1 + a.regen_rate)
    cost = with_regen * a.cost_per_image
    hours = with_regen * a.sec_per_image / 3600
    out = {"episodes": a.episodes, "shots_total": shots,
           "base_images": int(base), "after_reuse": int(after_reuse),
           "with_regen": int(with_regen), "regen_rate_pct": int(a.regen_rate * 100),
           "cost_yuan": round(cost, 2), "hours": round(hours, 1),
           "cost_per_episode": round(cost / a.episodes, 2),
           "levers": ["提高复用率", "降低重生成率（固定段 + 参考图）",
                      "限定图生视频范围", "道具特写替代复杂动作", "剪影替代群像"]}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"集数 {a.episodes}｜总镜头 {shots}")
    print(f"基础生成量 {int(base)} → 复用后 {int(after_reuse)} → 含重生成 {int(with_regen)}")
    print(f"生成成本：{cost:.2f} 元（单集 {out['cost_per_episode']:.2f} 元）")
    print(f"生成工时：约 {hours:.1f} 小时")
    print("\n降本杠杆：" + "、".join(out["levers"]))
    print("\n提示：重生成率从 25% 降到 10%，生成成本可再降约 12%。")


if __name__ == "__main__":
    main()
