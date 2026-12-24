#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""人物弧光与关系网设计器：三层人设 + 三记忆符号 + 弧光四阶 + 关系张力网。口径 2026-09。"""
import argparse, json

STAGES = ["初始状态", "触发事件", "新模式建立", "终极验证"]


def main():
    p = argparse.ArgumentParser(description="人物弧光与关系网设计器")
    p.add_argument("--name", required=True, help="角色名")
    p.add_argument("--desire", required=True, help="欲望层（可拍出的具体目标）")
    p.add_argument("--flaw", required=True, help="缺陷层（源于何种创伤）")
    p.add_argument("--secret", default="__", help="秘密层（观众知、剧中人不知）")
    p.add_argument("--symbols", default="动作/语言/视觉", help="三个记忆符号，斜杠分隔")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    syms = [s.strip() for s in a.symbols.split("/") if s.strip()]
    out = {
        "character": a.name,
        "three_layers": {"desire": a.desire, "flaw": a.flaw, "secret": a.secret},
        "memory_symbols": {"action": syms[0] if len(syms) > 0 else "__",
                           "speech": syms[1] if len(syms) > 1 else "__",
                           "visual": syms[2] if len(syms) > 2 else "__"},
        "arc_four_stages": {s: "__" for s in STAGES},
        "relationship_web": {"interest": "__", "emotion": "__", "secret": "__"},
        "check": {"blind_test_target": "<20%", "note": "去掉人名随机排序，陌生人判错归属比例须 <20%"},
    }
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# 角色设计：{a.name}\n")
    print("【三层人设】")
    print(f"  欲望：{a.desire}\n  缺陷：{a.flaw}\n  秘密：{a.secret}")
    print("\n【三个记忆符号】")
    print(f"  标志性动作：{out['memory_symbols']['action']}\n  语言指纹：{out['memory_symbols']['speech']}\n  视觉锚点：{out['memory_symbols']['visual']}")
    print("\n【弧光四阶】")
    for s in STAGES:
        print(f"  {s}：__")
    print("\n【关系张力网】利益：__｜情感：__｜秘密：__")
    print("\n验收：去掉人名随机排序，陌生人判错归属比例须 <20%")


if __name__ == "__main__":
    main()
