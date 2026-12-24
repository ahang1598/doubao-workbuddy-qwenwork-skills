#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""平台合规矩阵：各平台时长/画幅/标识/卡点要求对照。口径 2026-09。
以平台当月官方公告为准。"""
import argparse, json

MATRIX = {
    "douyin": {"cn": "抖音端原生", "ratio": "9:16", "sec": "60-90", "panels": "12-16",
               "aigc_label": "每集明显位置标识", "card": "剧情断点式，不得诱导消费",
               "note": "2026-04-01 起备案新规强制执行"},
    "hongguo": {"cn": "红果", "ratio": "9:16", "sec": "90-120", "panels": "16-20",
                "aigc_label": "每集明显位置标识", "card": "第 3/6/10 集末为常见卡点位",
                "note": "发布《动画微短剧（漫剧）内容创作建议》"},
    "kuaishou": {"cn": "快手 / 星芒", "ratio": "9:16", "sec": "60-90", "panels": "12-16",
                 "aigc_label": "每集明显位置标识", "card": "强预告式断点",
                 "note": "星芒分账需按平台规范投稿"},
    "bilibili": {"cn": "B站", "ratio": "16:9 为主", "sec": "120-300", "panels": "20-30",
                 "aigc_label": "建议标注 AI 生成", "card": "长弧线对应长期会员转化",
                 "note": "画风审美门槛高"},
    "tencent": {"cn": "腾讯视频漫剧", "ratio": "16:9 / 9:16", "sec": "120-300", "panels": "20-30",
                "aigc_label": "每集明显位置标识", "card": "自有 IP 改编为主",
                "note": "供给仍在追赶"},
}
COMMON = ["《微短剧发展管理办法》（令第 16 号，2026-09-01 施行）11 条红线",
          "AIGC 标识（第三十四条）",
          "编剧署名（第二十七条）",
          "卡点不得诱导过度消费（第三十七条）",
          "2026-07-01 广电总局《管理提示（AI微短剧分类分层标准）》",
          "2026-04-01 起 AI 漫剧备案新规强制执行"]


def main():
    p = argparse.ArgumentParser(description="平台合规矩阵")
    p.add_argument("--platform", choices=sorted(MATRIX), help="平台 key")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.platform:
        out = {"platform": MATRIX[a.platform], "common_requirements": COMMON}
        if a.json:
            print(json.dumps(out, ensure_ascii=False, indent=2)); return
        m = MATRIX[a.platform]
        print(f"# {m['cn']}")
        for k in ("ratio", "sec", "panels", "aigc_label", "card", "note"):
            print(f"  {k}：{m[k]}")
        print("\n通用要求：")
        for c in COMMON:
            print("  - " + c)
        return
    if a.json:
        print(json.dumps({"matrix": MATRIX, "common": COMMON}, ensure_ascii=False, indent=2)); return
    print(f"{'key':<12}{'平台':<16}{'画幅':<14}{'时长s':<10}{'格数':<8}")
    for k, m in MATRIX.items():
        print(f"{k:<12}{m['cn']:<16}{m['ratio']:<14}{m['sec']:<10}{m['panels']:<8}")
    print("\n通用合规要求：")
    for c in COMMON:
        print("  - " + c)
    print("\n备注：以上为 2026-09 口径，以平台当月官方公告为准。")


if __name__ == "__main__":
    main()
