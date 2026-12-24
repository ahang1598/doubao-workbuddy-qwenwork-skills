#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""审核模拟器：11 条红线扫描 + 驳回风险评分。口径 2026-09。"""
import argparse, json

REDLINES = [
    ("色情低俗", ["擦边", "暧昧", "情色", "肉体", "内衣", "强行"]),
    ("暴力血腥", ["碎尸", "割喉", "血流成河", "虐杀", "开膛", "断肢"]),
    ("犯罪方法", ["制毒", "配方", "制作炸弹", "诈骗流程", "开锁教程"]),
    ("拜金炫富", ["几个亿", "钞能力", "用钱砸", "炫富", "奢侈品墙"]),
    ("歧视", ["乡巴佬", "土包子", "女人就该", "外地人都是", "穷鬼"]),
    ("涉未成年人", ["小学生谈恋爱", "未成年", "儿童受虐"]),
    ("宗教民族", ["宗教教义", "神棍", "作法驱邪"]),
    ("敏感题材", ["公安局长包庇", "军演", "外交", "统战"]),
    ("封建迷信", ["算命改命", "风水定生死", "命中注定改不了", "法术治病"]),
    ("诱导消费", ["必须充值", "不付钱就", "逼单话术"]),
    ("侵权风险", ["迪士尼", "皮卡丘", "葫芦娃", "明星肖像"]),
]


def main():
    p = argparse.ArgumentParser(description="审核模拟器（红线扫描 + 驳回风险评分）")
    p.add_argument("--file", help="剧本文件")
    p.add_argument("--text", help="直接传入文本")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.text:
        txt = a.text
    elif a.file:
        try:
            txt = open(a.file, encoding="utf-8").read()
        except OSError as e:
            print("读取失败：" + str(e)); return
    else:
        print("请提供 --file 或 --text"); return
    hits = []
    for name, kws in REDLINES:
        found = [k for k in kws if k in txt]
        if found:
            hits.append({"redline": name, "matched": found})
    has_aigc = ("AIGC" in txt.upper() or "人工智能技术生成" in txt or "AI 生成" in txt)
    risk = min(100, 22 * len(hits) + (0 if has_aigc else 12))
    out = {"redline_hits": hits, "hit_count": len(hits), "aigc_label_present": has_aigc,
           "risk_score": risk,
           "verdict": "通过" if risk == 0 else ("低风险，修正后可提交" if risk <= 22 else "高风险，须修改"),
           "fix_hint": "对照 references/43-content-compliance-redlines-and-rejection-cases-2026-09.md 逐条修正；补齐 AIGC 标识。"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"红线命中：{len(hits)} 类｜驳回风险分：{risk}｜AIGC 标识：{'有' if has_aigc else '缺失'}")
    for h in hits:
        print(f"  ! {h['redline']}：命中 {', '.join(h['matched'])}")
    print("\n结论：" + out["verdict"])
    print("修正提示：" + out["fix_hint"])


if __name__ == "__main__":
    main()
