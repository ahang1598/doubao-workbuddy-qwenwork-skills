#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""选题赛道拥挤度与爆款预判。资源库口径：2026-09。"""
import argparse, json

TRACKS = {
    "rebirth": ("重生改命", 92, "high", 0.72),
    "counterattack": ("打脸虐渣/逆袭", 95, "high", 0.68),
    "transmigration": ("穿越系统", 88, "high", 0.70),
    "xianxia": ("修仙玄幻", 85, "high", 0.75),
    "urban_emotion": ("都市情感", 78, "high", 0.73),
    "guofeng_romance": ("古言甜宠", 70, "mid_high", 0.71),
    "suspense": ("悬疑反转", 62, "mid", 0.77),
    "big_hero": ("大男主", 38, "low", 0.81),
    "fake_identity": ("马甲", 41, "low", 0.80),
    "flash_marriage": ("闪婚", 44, "low", 0.79),
    "family_glory": ("家国励志", 26, "scarce", 0.83),
    "sandiao": ("沙雕搞笑", 58, "mid", 0.69),
    "overseas_romance": ("出海甜宠虐恋", 47, "mid_low", 0.78),
}

PLATFORM_FOCUS = ["都市高武", "玄幻脑洞", "玄幻仙侠", "历史古代", "西游", "洪荒"]


def main():
    p = argparse.ArgumentParser(description="AI漫剧选题赛道拥挤度与爆款预判")
    p.add_argument("--track", help="赛道 key，如 big_hero")
    p.add_argument("--list", action="store_true", help="列出全部赛道")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    a = p.parse_args()
    if a.list or not a.track:
        rows = []
        for k, (name, crowd, level, ceiling) in sorted(TRACKS.items(), key=lambda x: x[1][3], reverse=True):
            rows.append({"key": k, "name": name, "crowd_index": crowd, "level": level, "ceiling": ceiling})
        if a.json:
            print(json.dumps({"tracks": rows, "platform_focus": PLATFORM_FOCUS}, ensure_ascii=False, indent=2))
        else:
            print("赛道拥挤度与爆款天花板（口径 2026-09）")
            print(f"{'key':<18}{'赛道':<16}{'拥挤度':>7}{'等级':<10}{'天花板':>7}")
            for r in rows:
                print(f"{r['key']:<18}{r['name']:<16}{r['crowd_index']:>7}{r['level']:<10}{r['ceiling']:>7}")
            print("\n平台重点征集方向：" + "、".join(PLATFORM_FOCUS))
            print("建议：天花板>=0.78 且拥挤度<=50 的赛道优先立项。")
        return
    if a.track not in TRACKS:
        print("未知赛道：" + a.track + "；用 --list 查看全部。")
        return
    name, crowd, level, ceiling = TRACKS[a.track]
    verdict = "优先立项" if (ceiling >= 0.78 and crowd <= 50) else ("可尝试（需强差异化）" if ceiling >= 0.70 else "慎入")
    out = {"track": name, "crowd_index": crowd, "level": level, "ceiling": ceiling, "verdict": verdict}
    print(json.dumps(out, ensure_ascii=False, indent=2) if a.json else
          f"赛道：{name}\n拥挤度：{crowd}（{level}）\n爆款天花板：{ceiling}\n结论：{verdict}")


if __name__ == "__main__":
    main()
