#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分格节奏与留白诊断。资源库口径：2026-09。"""
import argparse, json


def main():
    p = argparse.ArgumentParser(description="分格节奏与留白诊断")
    p.add_argument("--durations", required=True, help="各格时长秒，逗号分隔，如 3,4,5,4,3")
    p.add_argument("--shots", help="各格景别，逗号分隔（可选）")
    p.add_argument("--silent", type=int, default=0, help="无声格数量")
    a = p.parse_args()
    try:
        d = [float(x) for x in a.durations.split(",") if x.strip()]
    except ValueError:
        print("时长格式错误，应为逗号分隔数字"); return
    if not d:
        print("无有效时长"); return
    avg = sum(d) / len(d)
    issues = []
    if avg < 3.0:
        issues.append(f"单格平均 {avg:.1f}s < 3s：太碎，观众来不及看")
    if avg > 6.0:
        issues.append(f"单格平均 {avg:.1f}s > 6s：太拖，观众易划走")
    mx = max(d)
    if mx > 8.0:
        issues.append(f"存在 {mx}s 超长格：建议拆格")
    if a.silent < 2:
        issues.append(f"无声格 {a.silent} 个 < 2：留白不足（每集需 >=2 处）")
    if a.shots:
        s = [x.strip() for x in a.shots.split(",")]
        run = 1
        for i in range(1, len(s)):
            run = run + 1 if s[i] == s[i - 1] else 1
            if run >= 4:
                issues.append(f"第 {i-2}-{i+1} 格连续同景别（{s[i]}）：建议插不同景别")
                break
    peak = max(d)
    peak_pos = (d.index(peak) + 1) / len(d)
    if not (0.70 <= peak_pos <= 0.87):
        issues.append(f"最长格位于 {peak_pos*100:.0f}%：情绪最高点建议落在 70-85%")
    out = {"panels": len(d), "avg_sec": round(avg, 2), "max_sec": mx,
           "peak_pos_pct": round(peak_pos * 100, 1), "silent_panels": a.silent,
           "score": max(0, 100 - 12 * len(issues)), "issues": issues}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("\n结论：" + ("节奏健康" if not issues else "需修正 " + str(len(issues)) + " 项"))


if __name__ == "__main__":
    main()
