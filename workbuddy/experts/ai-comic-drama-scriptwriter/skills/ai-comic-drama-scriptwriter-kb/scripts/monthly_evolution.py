#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""月度自动进化检查：时效检查 + 十路核验清单 + 变更报告。口径 2026-09。
每月 1 号 0:00-1:00 由自动化任务触发。"""
import argparse, json, os
from datetime import datetime

KB = "2026-09"
CHECKLIST = [
    ("行业数据", "平台日耗 / 规模 / 用户数是否变化"),
    ("平台机制", "推荐池规则 / 时长规范 / 分成政策是否调整"),
    ("政策法规", "广电总局最新公告 / AIGC 标识要求是否更新"),
    ("工具生态", "生图 / 视频 / 配音 / 音乐工具能力与价格"),
    ("竞品玩法", "新爆款的分格 / 钩子 / 画风新打法"),
    ("驳回案例", "新增驳回理由与规避方法"),
    ("出海动态", "海外平台渗透与新区域机会"),
    ("分账政策", "各平台分账比例与结算规则"),
    ("指标基准", "完播 / 追读 / CTR 健康区间是否漂移"),
    ("剧作工艺", "新方法论 / 新范式"),
]
FILES_UPDATE = ["references/01-industry-data-and-market-YYYY-MM.md", "references/35-douyin-comic-distribution-and-algorithm-YYYY-MM.md"]


def main():
    p = argparse.ArgumentParser(description="月度自动进化检查")
    p.add_argument("--check", action="store_true", help="执行时效检查")
    p.add_argument("--report", help="输出进化报告 Markdown 路径")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    now = datetime.now()
    stale_months = (now.year - 2026) * 12 + (now.month - 9)
    stale = stale_months > 0
    md = [f"# AI漫剧编剧知识库进化报告（{now.strftime('%Y-%m-%d %H:%M')}）", "",
          f"- 知识库口径：{KB}",
          f"- 距口径月份：{'已滞后 ' + str(stale_months) + ' 个月' if stale else '在时效内'}",
          f"- 结论：{'需立即联网核验并更新' if stale else '时效正常，按清单例行核验'}", "",
          "## 十路核验清单", ""]
    for i, (k, v) in enumerate(CHECKLIST, 1):
        md.append(f"{i}. **{k}**：{v}")
    md += ["", "## 更新动作", "",
           "1. 运行 `python scripts/live_research.py --json` 采集十路情报；",
           "2. 按清单核验并更新 references/ 对应文件；",
           "3. 追加 changelog.md 新条目；",
           "4. 重新执行 validate -> register -> package；",
           "5. 交付新版本 zip 与本报告。"]
    text = "\n".join(md)
    if a.report:
        with open(a.report, "w", encoding="utf-8") as f:
            f.write(text)
        print("已写入：" + a.report)
    if a.json:
        print(json.dumps({"kb_version": KB, "stale": stale, "stale_months": max(0, stale_months),
                          "checklist": [k for k, _ in CHECKLIST]}, ensure_ascii=False, indent=2))
    elif not a.report:
        print(text)


if __name__ == "__main__":
    main()
