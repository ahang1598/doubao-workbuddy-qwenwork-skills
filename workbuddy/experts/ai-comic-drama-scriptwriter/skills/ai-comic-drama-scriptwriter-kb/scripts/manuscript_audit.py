#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全稿六维体检：画质/一致性/叙事/声音/节奏/合规。口径 2026-09。"""
import argparse, json

CHECKS = {
    "画质": ["分辨率>=1080P", "无模糊", "无畸变"],
    "一致性": ["角色脸一致", "画风统一", "色温偏差<=200K"],
    "叙事完整": ["分格连贯", "信息不缺", "钩子有效"],
    "声音": ["声画同步", "音量分层", "音效设计"],
    "节奏": ["单格3-6s", "快慢交替", "留白>=2处"],
    "合规": ["无红线", "AIGC标识", "署名建议"],
}


def main():
    p = argparse.ArgumentParser(description="全稿六维体检")
    p.add_argument("--episode", default="E01", help="集号")
    p.add_argument("--passed", help="已通过项，逗号分隔，如 画质,一致性")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    ok = set(x.strip() for x in (a.passed or "").split(",") if x.strip())
    rows = []; score = 0; total_items = 0
    for k, items in CHECKS.items():
        hit = 1 if k in ok else 0
        total_items += 1
        score += hit
        rows.append({"dim": k, "ok": bool(hit), "items": items})
    pct = round(score / total_items * 100, 1)
    out = {"episode": a.episode, "dims_passed": score, "dims_total": total_items,
           "pct": pct, "verdict": "可交付" if pct >= 95 else "需补做", "detail": rows}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# 全稿体检 {a.episode}　通过 {score}/{total_items} 维（{pct}%）")
    for r in rows:
        mark = "[x]" if r["ok"] else "[ ]"
        print(f"  {mark} {r['dim']}：" + "；".join(r["items"]))
    print("\n结论：" + out["verdict"])


if __name__ == "__main__":
    main()
