#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分账与合同条款顾问。口径 2026-09。本工具仅为测算与提示，不构成法律或财务意见。"""
import argparse, json

CLAUSES = ["署名（位置+样式）", "报酬（定金/节点/尾款）", "分账（比例/有效播放定义/结算周期）",
           "修改边界", "免费修改轮次上限", "著作权归属", "独家性与期限", "违约情形", "争议解决"]


def main():
    p = argparse.ArgumentParser(description="分账与合同条款顾问（不构成法律/财务意见）")
    p.add_argument("--cost-per-ep", type=float, default=4000.0, help="单集成本元")
    p.add_argument("--episodes", type=int, default=30)
    p.add_argument("--price-per-k", type=float, default=8.0, help="每千次有效播放分成（元）")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    total_cost = a.cost_per_ep * a.episodes
    be_views = (total_cost / a.price_per_k * 1000) if a.price_per_k else 0
    scenarios = []
    for mult, name in [(0.5, "悲观"), (1.5, "中性"), (4.0, "乐观")]:
        views = be_views * mult
        revenue = views / 1000 * a.price_per_k
        scenarios.append({"scenario": name, "views": int(views), "revenue": round(revenue, 2),
                          "profit": round(revenue - total_cost, 2)})
    out = {"cost_per_ep": a.cost_per_ep, "episodes": a.episodes, "total_cost": round(total_cost, 2),
           "price_per_k": a.price_per_k, "break_even_views": int(be_views),
           "scenarios": scenarios, "required_clauses": CLAUSES,
           "disclaimer": "本内容不构成法律或财务意见；具体条款请咨询专业人士；平台单价以当月官方政策为准。"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"总成本：{total_cost:.0f} 元（{a.episodes} 集 x {a.cost_per_ep:.0f}）")
    print(f"每千次有效播放分成：{a.price_per_k} 元")
    print(f"盈亏平衡有效播放量：{int(be_views):,} 次\n")
    print(f"{'情景':<8}{'有效播放':>14}{'收入':>12}{'盈亏':>12}")
    for s in scenarios:
        print(f"{s['scenario']:<8}{s['views']:>14,}{s['revenue']:>12.0f}{s['profit']:>12.0f}")
    print("\n必谈九条：" + "、".join(CLAUSES))
    print("\n" + out["disclaimer"])


if __name__ == "__main__":
    main()
