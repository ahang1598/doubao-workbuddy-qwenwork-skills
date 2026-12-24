#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""冲突密度计算与审计：C = 有效冲突数 / (总格数 x 冲突时长占比)。口径 2026-09。"""
import argparse, json


def main():
    p = argparse.ArgumentParser(description="冲突密度审计")
    p.add_argument("--panels", type=int, required=True, help="总格数")
    p.add_argument("--conflicts", required=True, help="各格是否有有效冲突，1/0 逗号分隔")
    p.add_argument("--avg-conflict-sec", type=float, default=4.0, help="单次冲突平均时长秒")
    p.add_argument("--avg-panel-sec", type=float, default=4.0, help="单格平均时长秒")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    try:
        flags = [int(x) for x in a.conflicts.split(",") if x.strip()]
    except ValueError:
        print("格式错误：应为 1/0 逗号分隔"); return
    n = len(flags)
    eff = sum(1 for f in flags if f == 1)
    total_sec = a.panels * a.avg_panel_sec
    conflict_sec = eff * a.avg_conflict_sec
    ratio = conflict_sec / total_sec if total_sec else 0
    C = eff / (a.panels * (ratio if ratio else 1)) if a.panels else 0
    issues = []
    if eff < 2:
        issues.append(f"本集有效冲突 {eff} 次 < 2 次")
    if ratio < 0.12:
        issues.append(f"冲突时长占比 {ratio*100:.0f}% 偏低（建议 >=12%）")
    gap = cur = 0
    for f in flags:
        cur = cur + 1 if f == 0 else 0
        gap = max(gap, cur)
    if gap > 4:
        issues.append(f"最长无冲突连续 {gap} 格：中段易流失")
    out = {"panels": a.panels, "effective_conflicts": eff, "conflict_sec": round(conflict_sec, 1),
           "conflict_ratio_pct": round(ratio * 100, 1), "C_index": round(C, 3),
           "max_gap_panels": gap, "issues": issues,
           "verdict": "合格" if not issues else "需增加冲突"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"格数 {a.panels}｜有效冲突 {eff} 次｜冲突时长占比 {out['conflict_ratio_pct']}%｜C={out['C_index']}")
    print(f"最长无冲突连续 {gap} 格")
    print("\n" + ("结论：合格" if not issues else "需增加冲突：\n" + "\n".join("  ! " + i for i in issues)))


if __name__ == "__main__":
    main()
