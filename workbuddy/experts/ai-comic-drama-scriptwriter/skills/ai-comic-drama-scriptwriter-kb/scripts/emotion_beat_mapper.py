#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""情绪曲线绘制与节奏诊断（ASCII 折线）。口径 2026-09。"""
import argparse, json

BARS = "▁▂▃▄▅▆▇█"


def main():
    p = argparse.ArgumentParser(description="情绪曲线与节奏诊断")
    p.add_argument("--values", required=True, help="各格情绪值 0-10，逗号分隔")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    try:
        v = [float(x) for x in a.values.split(",") if x.strip()]
    except ValueError:
        print("格式错误：应为逗号分隔 0-10 数字"); return
    if not v:
        print("无有效数值"); return
    n = len(v)
    line = "".join(BARS[min(7, max(0, int(round(x / 10 * 7))))] for x in v)
    peak = max(v); peak_i = v.index(peak) + 1; peak_pos = peak_i / n
    issues = []
    if not (0.70 <= peak_pos <= 0.87):
        issues.append(f"情绪最高点位于 {peak_pos*100:.0f}%（建议 70-85%）")
    low_run = cur = 0
    for x in v:
        cur = cur + 1 if x <= 3 else 0
        low_run = max(low_run, cur)
    if low_run * 4 > 60:
        issues.append(f"憋屈段约 {low_run*4}s（按 4s/格估算）> 60s")
    if v[-1] < 6:
        issues.append("集尾情绪值偏低：建议末格给余韵 + 新钩（>=6）")
    out = {"panels": n, "peak": peak, "peak_panel": peak_i, "peak_pos_pct": round(peak_pos * 100, 1),
           "curve": line, "longest_suppress_panels": low_run, "issues": issues,
           "verdict": "曲线健康" if not issues else "需调整"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print("情绪曲线：")
    print("  " + line)
    print(f"  格数 {n}　最高点 {peak}（第 {peak_i} 格，{out['peak_pos_pct']}%）")
    print(f"  最长憋屈段 {low_run} 格")
    print("\n" + ("结论：曲线健康" if not issues else "需调整：\n" + "\n".join("  ! " + i for i in issues)))


if __name__ == "__main__":
    main()
