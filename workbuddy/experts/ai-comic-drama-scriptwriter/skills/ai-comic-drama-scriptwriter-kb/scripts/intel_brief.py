#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""行业情报简报生成器。口径 2026-09。"""
import argparse, json
from datetime import datetime

FACTS = [
    ("市场规模", "2026 年 AI 漫剧预计突破 400 亿元（同比 +138%），前 5 个月已达 220 亿元", "DataEye/行业研报"),
    ("投流日耗", "字节端日耗 7000-8000 万（2026-03/04）；快手 1000-2000 万；腾讯近 1000 万", "行业研报"),
    ("用户规模", "2025 年 1.2 亿 -> 2026 上半年破 6 亿", "艾媒咨询/行业统计"),
    ("内容供给", "抖音端原生 2026 上半年上新 22.19 万部；6 月单月 23746 部", "DataEye"),
    ("爆款独占", "6 月播放增量 TOP50 中 AI 漫剧占 29 席（58%），TOP10 独占 7 部", "DataEye"),
    ("成本结构", "单集成本 2000-6000 元，为传统短剧的 10%-30%", "行业统计"),
    ("平台扶持", "红果投入数百亿流量扶持，2026 年月活超 3 亿，人均单日 125 分钟", "公开报道"),
    ("治理信号", "2026 Q1 红果下架违规漫剧 1718 部，减量提质成共识", "公开报道"),
]
FOCUS = ["都市高武", "玄幻脑洞", "玄幻仙侠", "历史古代", "西游", "洪荒"]


def main():
    p = argparse.ArgumentParser(description="行业情报简报生成器")
    p.add_argument("--out", help="输出 Markdown 文件路径")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    today = datetime.now().strftime("%Y-%m-%d")
    md = [f"# AI漫剧行业情报简报（{today}）",
          "", "> 资源库口径：2026-09。引用时标注来源与检索日期；联网不可用时标注「未联网校验」。", ""]
    for k, v, src in FACTS:
        md.append(f"- **{k}**：{v}　（来源：{src}）")
    md += ["", "## 平台重点征集方向", "、".join(FOCUS), "",
           "## 编辑提示", "1. 拥挤赛道（重生逆袭/穿越系统/修仙玄幻）需强差异化；",
           "2. 低供给高投产比赛道（大男主/马甲/闪婚）优先级高；",
           "3. 家国励志题材政策友好且稀缺。"]
    text = "\n".join(md)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
        print("已写入：" + a.out)
    if a.json:
        print(json.dumps({"date": today, "facts": [{"k": k, "v": v, "src": s} for k, v, s in FACTS], "focus": FOCUS}, ensure_ascii=False, indent=2))
    elif not a.out:
        print(text)


if __name__ == "__main__":
    main()
