#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""镜头清单与景别规划：景别比例校验 + 运镜分配。口径 2026-09。"""
import argparse, json

TARGET = {"特写": 0.25, "近景": 0.30, "中景": 0.30, "全景": 0.10, "远景": 0.05}
CAMERAS = ["极慢推近", "缓慢横摇", "微震抖动", "焦点转移", "视差飘移"]


def main():
    p = argparse.ArgumentParser(description="镜头清单与景别规划")
    p.add_argument("--panels", type=int, default=16, help="镜头数")
    p.add_argument("--shots", help="已有景别序列，逗号分隔（可选，用于校验）")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.shots:
        seq = [x.strip() for x in a.shots.split(",") if x.strip()]
    else:
        seq = []
        for name, ratio in TARGET.items():
            seq += [name] * max(1, round(a.panels * ratio))
        seq = seq[:a.panels]
        while len(seq) < a.panels:
            seq.append("中景")
    cnt = {}
    for s in seq:
        cnt[s] = cnt.get(s, 0) + 1
    n = len(seq)
    rows = []
    for name in TARGET:
        got = cnt.get(name, 0) / n * 100
        rows.append({"shot": name, "count": cnt.get(name, 0), "pct": round(got, 1), "target_pct": int(TARGET[name] * 100)})
    issues = [f"{r['shot']} 实际 {r['pct']}% vs 目标 {r['target_pct']}%（偏差 >8%）" for r in rows if abs(r["pct"] - r["target_pct"]) > 8]
    cam = [{"panel": i + 1, "shot": s, "camera": CAMERAS[i % 5] if i % 10 < 7 else CAMERAS[2]} for i, s in enumerate(seq)]
    out = {"panels": n, "distribution": rows, "issues": issues, "camera_plan": cam,
           "rule": "70% 简单运镜（推近/固定），30% 复杂运镜"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# 镜头清单（{n} 镜）\n")
    print(f"{'景别':<8}{'数量':>5}{'占比':>8}{'目标':>8}")
    for r in rows:
        print(f"{r['shot']:<8}{r['count']:>5}{r['pct']:>7}%{r['target_pct']:>7}%")
    print("\n运镜规则：" + out["rule"])
    print("\n" + ("景别分布合理" if not issues else "需调整：\n" + "\n".join("  ! " + i for i in issues)))


if __name__ == "__main__":
    main()
