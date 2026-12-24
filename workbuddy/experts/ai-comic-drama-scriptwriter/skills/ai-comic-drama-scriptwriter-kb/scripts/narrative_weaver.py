#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""多线叙事交织编织器：主线/支线/暗线占比与交叉点校验。口径 2026-09。"""
import argparse, json


def main():
    p = argparse.ArgumentParser(description="多线叙事交织编织器")
    p.add_argument("--episodes", type=int, default=30, help="总集数")
    p.add_argument("--main", type=float, default=55, help="主线占比 %")
    p.add_argument("--sub", type=float, default=30, help="支线占比 %")
    p.add_argument("--dark", type=float, default=15, help="暗线占比 %")
    p.add_argument("--dark-interval", type=int, default=3, help="暗线提示间隔集数")
    p.add_argument("--converge-pct", type=float, default=83, help="支线向主线收敛的集数百分比")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    total = a.main + a.sub + a.dark
    issues = []
    if abs(total - 100) > 0.5:
        issues.append(f"三线占比合计 {total}% != 100%")
    if not (50 <= a.main <= 60):
        issues.append(f"主线占比 {a.main}% 超出建议 50-60%")
    if not (25 <= a.sub <= 35):
        issues.append(f"支线占比 {a.sub}% 超出建议 25-35%")
    if not (10 <= a.dark <= 20):
        issues.append(f"暗线占比 {a.dark}% 超出建议 10-20%")
    converge_ep = round(a.episodes * a.converge_pct / 100)
    dark_points = list(range(3, a.episodes + 1, a.dark_interval))
    out = {"episodes": a.episodes, "ratio": {"main": a.main, "sub": a.sub, "dark": a.dark},
           "dark_hint_episodes": dark_points, "sub_converge_episode": converge_ep,
           "issues": issues, "verdict": "通过" if not issues else "需修正"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"总集数：{a.episodes}　三线占比：主 {a.main}% / 支 {a.sub}% / 暗 {a.dark}%")
    print(f"暗线提示集号：{dark_points}")
    print(f"支线必须在此集前收敛：第 {converge_ep} 集（{a.converge_pct}%）")
    print("交叉点铁律：必须产生状态改变（结盟/决裂/信息泄露），否则无效交叉")
    print("\n校验：" + (out["verdict"] if not issues else "\n".join("  ! " + i for i in issues)))


if __name__ == "__main__":
    main()
