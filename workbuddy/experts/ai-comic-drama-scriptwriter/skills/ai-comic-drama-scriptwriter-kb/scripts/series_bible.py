#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""系列圣经：世界观规则台账与跨季一致性校验。口径 2026-09。"""
import argparse, json

SECTIONS = {
    "world_rules": "世界观规则（一条一行，累计 <= 12 条）",
    "factions": "势力与阵营（名称 / 目标 / 与主角关系）",
    "power_system": "能力体系（等级 / 代价 / 上限）",
    "timeline": "时间线（关键事件与年份）",
    "protagonist_desire": "主角核心欲望（跨季不得改变）",
    "visual_anchors": "角色视觉锚点（跨季不得改变）",
    "antagonist_layers": "反派层次（打手 / 中层 / 幕后）",
    "long_suspense": "长悬念台账（跨季，未兑现 <= 3 季）",
}


def main():
    p = argparse.ArgumentParser(description="系列圣经与一致性校验")
    p.add_argument("--seasons", type=int, default=1, help="已规划季数")
    p.add_argument("--world-rules", type=int, default=0, help="已设世界观规则条数")
    p.add_argument("--open-suspense", type=int, default=0, help="未兑现的长悬念数")
    p.add_argument("--template", action="store_true", help="输出可填写的圣经模板")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    issues = []
    if a.world_rules > 12:
        issues.append(f"世界观规则 {a.world_rules} 条 > 12：观众记忆负担过重")
    if a.open_suspense > 3:
        issues.append(f"未兑现长悬念 {a.open_suspense} 个 > 3：观众信任流失")
    if a.seasons >= 2 and a.world_rules == 0:
        issues.append("多季作品但未建立世界观规则台账")
    if a.template or not a.json:
        print("# 系列圣经模板\n")
        for k, v in SECTIONS.items():
            print(f"## {k}\n> {v}\n")
    out = {"seasons": a.seasons, "world_rules": a.world_rules,
           "open_long_suspense": a.open_suspense, "sections": list(SECTIONS),
           "issues": issues, "verdict": "台账一致" if not issues else "需整备"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print("\n校验：" + (out["verdict"] if not issues else "\n".join("  ! " + i for i in issues)))
        print("\n铁律：世界观规则只补充不推翻；主角核心欲望与角色视觉锚点跨季不得改变。")


if __name__ == "__main__":
    main()
