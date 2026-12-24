#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""平台推荐池与流量预判。口径 2026-09。"""
import argparse, json

PLATFORMS = {
    "douyin": {"cn": "抖音端原生", "sec": "60-90", "panels": "12-16", "metric": "完播率 + 互动", "metric2": "追读率", "traits": {"3秒留存": 62, "完播": 28, "互动": 4.2, "追读": 44}, "ctr": 5.8},
    "hongguo": {"cn": "红果", "sec": "90-120", "panels": "16-20", "metric": "追读率 + 留存", "metric2": "完播率", "traits": {"3秒留存": 66, "完播": 31, "互动": 3.6, "追读": 52}, "ctr": 5.2},
    "kuaishou": {"cn": "快手", "sec": "60-90", "panels": "12-16", "metric": "完播率 + 广告消耗", "metric2": "互动率", "traits": {"3秒留存": 58, "完播": 26, "互动": 4.8, "追读": 40}, "ctr": 5.5},
    "bilibili": {"cn": "B站", "sec": "120-300", "panels": "20-30", "metric": "收藏率 + 追番 + 完播", "metric2": "弹幕互动", "traits": {"3秒留存": 72, "完播": 38, "互动": 6.4, "追读": 58}, "ctr": 6.6},
}
FETCH = ["3秒留存", "完播", "互动", "追读"]


def main():
    p = argparse.ArgumentParser(description="平台推荐池与流量预判")
    p.add_argument("--platform", choices=sorted(PLATFORMS), help="平台 key")
    p.add_argument("--list", action="store_true")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.list or not a.platform:
        if a.json:
            print(json.dumps(PLATFORMS, ensure_ascii=False, indent=2)); return
        print(f"{'key':<12}{'平台':<12}{'时长s':<10}{'格数':<8}核心指标")
        for k, v in PLATFORMS.items():
            print(f"{k:<12}{v['cn']:<12}{v['sec']:<10}{v['panels']:<8}{v['metric']}")
        return
    v = PLATFORMS[a.platform]
    weakest = min(v["traits"], key=lambda k: v["traits"][k])
    fix = {"3秒留存": "重做首格为极端画面/炸裂台词", "完播": "压缩中段 + 提高冲突密度",
           "互动": "增加金句与共鸣点", "追读": "强化集尾钩 + 兑现旧悬念"}
    out = {"platform": v["cn"], "episode_sec": v["sec"], "panels": v["panels"],
           "primary_metric": v["metric"], "traits": v["traits"], "ctr": v["ctr"],
           "weakest": weakest, "fix": fix[weakest],
           "pool_chain": ["冷启动", "初级池", "中级池", "高级池", "爆款池"]}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# {v['cn']}（{v['sec']}s / {v['panels']} 格）")
    print(f"主指标：{v['metric']}")
    for k in FETCH:
        print(f"  {k}基准：{v['traits'][k]}")
    print(f"CTR 基准：{v['ctr']}%")
    print(f"\n最弱项：{weakest} -> 修正：{fix[weakest]}")
    print("推荐池链路：" + " -> ".join(out["pool_chain"]))


if __name__ == "__main__":
    main()
