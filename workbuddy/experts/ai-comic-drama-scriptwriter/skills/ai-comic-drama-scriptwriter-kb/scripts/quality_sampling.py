#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抽检计划与一致性抽检：按集数生成抽检清单与判据。口径 2026-09。"""
import argparse, json

GATES = [
    ("闸 1 剧本与分镜", 1.0, ["十道写作关", "分镜十二栏齐备", "每集 >=1 切片点"]),
    ("闸 2 画面", 0.2, ["崩脸 0 处", "画风统一", "色温偏差 <=200K", "无多指/畸变", "无文字污染"]),
    ("闸 3 声音", 1.0, ["声画同步", "音量分层正确", "口型序列齐备"]),
    ("闸 4 成片", 1.0, ["100 分制终审 >=95", "AIGC 标识齐备", "署名建议齐备"]),
]


def main():
    p = argparse.ArgumentParser(description="抽检计划与一致性抽检")
    p.add_argument("--episodes", type=int, default=10)
    p.add_argument("--shots-per-ep", type=int, default=16)
    p.add_argument("--key-episodes", help="关键集（全检），逗号分隔，默认前 3 集")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    key = [int(x) for x in a.key_episodes.split(",")] if a.key_episodes else [1, 2, 3]
    plan = []
    for ep in range(1, a.episodes + 1):
        shots = a.shots_per_ep
        full = ep in key
        gate2_n = shots if full else max(1, round(shots * 0.2))
        plan.append({"episode": ep, "key": full,
                     "shots": shots, "image_sample": gate2_n,
                     "check_image": ["崩脸", "画风", "色温", "多指/畸变", "文字污染"]})
    total_checked = sum(p["image_sample"] for p in plan)
    total_shots = a.episodes * a.shots_per_ep
    out = {"episodes": a.episodes, "shots_total": total_shots,
           "image_samples": total_checked,
           "coverage_pct": round(total_checked / max(1, total_shots) * 100, 1),
           "key_episodes": key, "gates": [{"gate": g, "ratio": r, "judge": j} for g, r, j in GATES],
           "plan": plan,
           "consistency_sample": "同一角色跨集抽 5 张并排比对；同场景跨集抽 3 张比对"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# 抽检计划（{a.episodes} 集 / {total_shots} 镜）\n")
    print(f"{'集':>3} {'关键集':<8}{'画面抽检数':>10}")
    for p_ in plan:
        print(f"{p_['episode']:>3} {'是' if p_['key'] else '否':<8}{p_['image_sample']:>10}")
    print(f"\n画面抽检 {total_checked} 张，覆盖率 {out['coverage_pct']}%")
    print("\n质检四闸：")
    for g, r, j in GATES:
        print(f"  {g}（抽检 {int(r*100)}%）：" + "；".join(j))
    print("\n" + out["consistency_sample"])


if __name__ == "__main__":
    main()
