#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""角色-音色-口型映射表：一次性输出全员声音方案。口径 2026-09。"""
import argparse, json

DEFAULT = {
    "主角": ("低沉磁性男主 / 清冷柔和女主", "克制 -> 爆发", "锚点：重音落开档"),
    "对手": ("平缓无起伏，尾音下沉", "阴冷 / 压迫", "锚点：慢速匀速"),
    "旁白": ("中性有质感，娓娓道来", "讲述感", "锚点：句末留 1s"),
    "支线": ("明亮偏尖，语速快", "灵动 / 冲动", "锚点：快档交替"),
}
LEVELS = {"对白": "-6 ~ -3dB", "旁白": "-6 ~ -3dB", "音效": "-8 ~ -15dB", "BGM": "-15 ~ -20dB"}


def main():
    p = argparse.ArgumentParser(description="角色-音色-口型映射表")
    p.add_argument("--roles", required=True, help="角色与定位，逗号分隔，如 沈砚:主角,陆氏:对手,旁白:旁白")
    p.add_argument("--cps", type=float, default=5.0, help="语速 字/秒")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    rows = []
    for item in [x.strip() for x in a.roles.split(",") if x.strip()]:
        if ":" in item:
            name, kind = item.split(":", 1)
        else:
            name, kind = item, "支线"
        kind = kind.strip()
        req, tone, anchor = DEFAULT.get(kind, DEFAULT["支线"])
        rows.append({"role": name.strip(), "kind": kind, "voice": req, "tone": tone,
                     "lip_anchor": anchor, "speed_cps": a.cps})
    out = {"roles": rows, "volume_levels": LEVELS, "speed_global": f"{a.cps} 字/秒（全片 x1.1-1.2）",
           "rule": "先配音后定格；每句后留 >=0.3s 静音；口型重音落开档"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# 角色-音色-口型映射表（语速 {a.cps} 字/秒）\n")
    print(f"{'角色':<12}{'定位':<8}{'音色要求':<28}{'情绪基调':<16}{'口型锚点'}")
    for r in rows:
        print(f"{r['role']:<12}{r['kind']:<8}{r['voice']:<28}{r['tone']:<16}{r['lip_anchor']}")
    print("\n音量分层：" + "｜".join(f"{k} {v}" for k, v in LEVELS.items()))
    print("\n" + out["rule"])


if __name__ == "__main__":
    main()
