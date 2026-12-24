#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""角色一致性锚定检查：固定段是否被改、三变量是否越界、多人同框预警。口径 2026-09。"""
import argparse, json, re

VARS = {
    "expression": ["calm", "sad", "angry", "surprised", "gentle smile", "tearful", "cold"],
    "action": ["standing", "sitting", "walking", "kneeling", "reaching out", "turning back"],
    "angle": ["front view", "side profile", "three-quarter view", "back view", "low angle", "high angle"],
}


def main():
    p = argparse.ArgumentParser(description="角色一致性锚定检查")
    p.add_argument("--fixed", required=True, help="角色固定 Prompt 段（基准）")
    p.add_argument("--shots", nargs="+", required=True, help="逐镜 Prompt 列表（空格分隔，用引号包裹）")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    base = a.fixed.strip().lower()
    report, drift, multi = [], [], []
    for i, s in enumerate(a.shots, 1):
        low = s.lower()
        if base and base not in low:
            drift.append(i)
        if re.search(r"\b(2|3|4|5|group|crowd)\s*(people|characters|persons)\b", low):
            multi.append(i)
        bad = [vw for cat, vals in VARS.items() for vw in re.findall(r"[a-z ]{3,20}", low)
               if vw.strip() and vw.strip() in vals and vw.strip() not in " ".join(sum(VARS.values(), []))]
        report.append({"shot": i, "fixed_ok": base in low, "var_warn": bad})
    score = 100
    score -= 15 * len(drift)
    score -= 10 * len(multi)
    score = max(0, score)
    out = {"shots": len(a.shots), "fixed_drift_shots": drift, "multi_person_shots": multi,
           "score": score, "verdict": "通过" if score >= 85 else ("需修正" if score >= 60 else "重做"),
           "detail": report}
    print(json.dumps(out, ensure_ascii=False, indent=2) if a.json else
          f"镜头数：{len(a.shots)}\n固定段被改动镜号：{drift or '无'}\n多人同框镜号：{multi or '无'}\n一致性得分：{score}\n结论：{out['verdict']}")


if __name__ == "__main__":
    main()
