#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""钩子强度曲线：逐格钩子强度分布与缺口诊断。口径 2026-09。"""
import argparse, json

BARS = "▁▂▃▄▅▆▇█"


def main():
    p = argparse.ArgumentParser(description="钩子强度曲线与缺口诊断")
    p.add_argument("--values", required=True, help="逐格钩子强度 0-10，逗号分隔")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    try:
        v = [float(x) for x in a.values.split(",") if x.strip()]
    except ValueError:
        print("格式错误：应为逗号分隔 0-10 数字"); return
    if not v:
        print("无有效数值"); return
    n = len(v)
    curve = "".join(BARS[min(7, max(0, int(round(x / 10 * 7))))] for x in v)
    issues = []
    if v[0] < 8:
        issues.append(f"首格钩子强度 {v[0]} < 8：冷启动高风险")
    if v[-1] < 7:
        issues.append(f"末格钩子强度 {v[-1]} < 7：追读率风险")
    gap = cur = 0
    for x in v:
        cur = cur + 1 if x <= 3 else 0
        gap = max(gap, cur)
    if gap > 4:
        issues.append(f"最长低钩子段 {gap} 格：中段流失风险")
    lows = sum(1 for x in v if x <= 3)
    density = round(sum(1 for x in v if x >= 7) / n, 2)
    if density < 0.25:
        issues.append(f"高钩子密度 {density} < 0.25：钩子不足")
    out = {"panels": n, "curve": curve, "first": v[0], "last": v[-1],
           "max_low_run": gap, "high_hook_density": density,
           "issues": issues, "verdict": "钩子分布健康" if not issues else "需加密钩子"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print("钩子强度曲线：")
    print("  " + curve)
    print(f"  首格 {v[0]}｜末格 {v[-1]}｜高钩子密度 {density}")
    print("\n" + (out["verdict"] if not issues else "需修正：\n" + "\n".join("  ! " + i for i in issues)))


if __name__ == "__main__":
    main()
