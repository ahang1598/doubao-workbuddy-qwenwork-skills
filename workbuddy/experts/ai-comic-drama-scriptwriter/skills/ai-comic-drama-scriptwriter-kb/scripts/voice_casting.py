#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 配音音色导演：音色-人设对照 + 情绪四维校准 + 音量分层。口径 2026-09。"""
import argparse, json

TYPES = {
    "cold_female": ("清冷女主", "清澈柔和，略低", "隐忍 -> 爆发"),
    "deep_male": ("低沉男主", "磁性低沉，气息稳", "克制 -> 温柔"),
    "youth": ("少年角色", "明亮偏尖，语速快", "灵动 / 冲动"),
    "elder": ("长辈", "沙哑稳重，语速慢", "威严 / 慈祥"),
    "villain": ("反派", "平缓无起伏，尾音下沉", "阴冷 / 压迫"),
    "narration": ("旁白", "中性有质感，娓娓道来", "讲述感"),
}
EMO = {
    "悲伤": ("偏慢", "偏低", "断续", "句中多处"),
    "愤怒": ("偏快", "偏高", "急促有力", "少"),
    "温柔": ("正常偏慢", "偏低柔和", "平稳绵长", "句末"),
    "紧张": ("快", "偏高", "短促", "无"),
    "冷漠": ("正常", "偏低平淡", "稳定", "均匀"),
    "释然": ("慢->快", "低->正常", "先重后轻", "先多后少"),
}
LEVELS = {"对白": "-6 ~ -3dB", "旁白": "-6 ~ -3dB", "音效": "-8 ~ -15dB", "BGM": "-15 ~ -20dB"}


def main():
    p = argparse.ArgumentParser(description="AI 配音音色导演")
    p.add_argument("--role", choices=sorted(TYPES), help="角色类型 key")
    p.add_argument("--emotion", choices=sorted(EMO), help="情绪")
    p.add_argument("--list", action="store_true")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.list or not a.role:
        if a.json:
            print(json.dumps({"types": TYPES, "emotions": EMO, "levels": LEVELS}, ensure_ascii=False, indent=2)); return
        print("音色-人设对照")
        for k, (n, req, tone) in TYPES.items():
            print(f"  {k:<14}{n:<10}音色：{req}｜基调：{tone}")
        print("\n情绪四维校准：")
        for k, (sp, pt, br, pa) in EMO.items():
            print(f"  {k}：语速 {sp}｜音调 {pt}｜气息 {br}｜停顿 {pa}")
        print("\n音量分层：" + "｜".join(f"{k} {v}" for k, v in LEVELS.items()))
        return
    n, req, tone = TYPES[a.role]
    out = {"role_type": n, "voice_requirement": req, "tone": tone,
           "emotion_calibration": EMO.get(a.emotion) if a.emotion else EMO,
           "volume_levels": LEVELS, "speed": "全片语速统一 x1.1-1.2", "note": "先配音，后定镜头时长"}
    print(json.dumps(out, ensure_ascii=False, indent=2) if a.json else
          f"角色：{n}\n音色要求：{req}\n情绪基调：{tone}\n"
          f"情绪校准：{'语速 '+EMO[a.emotion][0]+'｜音调 '+EMO[a.emotion][1] if a.emotion else '见全表'}\n"
          f"音量：{'｜'.join(k+' '+v for k,v in LEVELS.items())}\n语速：全片 x1.1-1.2\n铁律：先配音、后定镜头时长")


if __name__ == "__main__":
    main()
