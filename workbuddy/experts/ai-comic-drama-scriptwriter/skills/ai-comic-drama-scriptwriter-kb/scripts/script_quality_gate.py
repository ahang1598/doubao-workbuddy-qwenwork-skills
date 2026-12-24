#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""100 分制六维质检门禁（漫剧版）。口径 2026-09。>=95 才准交付。"""
import argparse, json

DIMS = [("官方合规", 15), ("需求契合", 20), ("领域深度", 20),
        ("天花板性", 20), ("可执行性", 15), ("交付完整", 10)]


def main():
    p = argparse.ArgumentParser(description="100 分制六维质检门禁")
    p.add_argument("--compliance", type=float, default=0, help="官方合规 (0-15)")
    p.add_argument("--fit", type=float, default=0, help="需求契合 (0-20)")
    p.add_argument("--depth", type=float, default=0, help="领域深度 (0-20)")
    p.add_argument("--ceiling", type=float, default=0, help="天花板性 (0-20)")
    p.add_argument("--executable", type=float, default=0, help="可执行性 (0-15)")
    p.add_argument("--delivery", type=float, default=0, help="交付完整 (0-10)")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    scores = [a.compliance, a.fit, a.depth, a.ceiling, a.executable, a.delivery]
    caps = [c for _, c in DIMS]
    total = 0.0; rows = []
    for (name, cap), sc in zip(DIMS, scores):
        sc = max(0.0, min(cap, sc))
        total += sc
        rows.append({"dim": name, "score": sc, "cap": cap, "ratio": round(sc / cap * 100, 1)})
    total = round(total, 1)
    passed = total >= 95
    out = {"total": total, "passed": passed, "threshold": 95, "dimensions": rows,
           "verdict": "通过，可交付" if passed else "未通过，需迭代"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print("六维质检（100 分制，>=95 才准交付）")
    for r in rows:
        print(f"  {r['dim']:<10}{r['score']:>6} / {r['cap']:<3}（{r['ratio']}%）")
    print(f"\n总分：{total} / 100")
    print("结论：" + out["verdict"])
    if not passed:
        weak = [r["dim"] for r in rows if r["ratio"] < 80]
        print("优先补强：" + "、".join(weak))


if __name__ == "__main__":
    main()
