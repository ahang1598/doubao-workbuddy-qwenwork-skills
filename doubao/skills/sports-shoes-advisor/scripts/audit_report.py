#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_report.py - 报告反夸大审计（零第三方依赖）

只标记、不自动改写。命中项须人工确认后修改。

用法：
    python audit_report.py report.md
    python audit_report.py report.html --strict    # 有问题时返回退出码 1

检查五项：
    1. 禁用词命中（须为 0）
    2. 评分项来源标注覆盖率（须为 100%）
    3. 「未获取到公开数据」出现次数（供人工核对是否合理）
    4. 图片是否均带出处标注 + 是否疑似 AI 生成图
    5. 必备声明段是否存在

词表与 references/anti-hype-rules.md 严格对齐，改动须两处同步。
"""

import os
import re
import sys

BANNED = {
    "绝对化排名": ["最强", "最好的鞋", "最强王者", "天花板", "一哥", "全网第一",
                   "无敌", "独一无二", "唯一选择", "遥遥领先"],
    "贬他抬己": ["碾压", "吊打", "完胜", "秒杀", "血虐", "完虐", "屠杀"],
    "营销煽动": ["神鞋", "神器", "必买", "必入", "闭眼入", "无脑买", "买它",
                 "冲就完了", "错过后悔", "史低必抢", "稳赚不亏"],
    "无瑕断言": ["无短板", "毫无缺点", "完美无缺", "零差评", "全能王", "万能",
                 "通杀所有场景"],
    "功效越界": ["治疗", "矫正扁平足", "治好", "根治", "绝对不伤膝", "100%防崴脚",
                 "永不崴脚", "保证不受伤", "医学认证"],
}

# 疑似 AI 生图的标记（红线）
AI_IMG = ["ai生成", "ai-generated", "aigc", "midjourney", "stable diffusion",
          "dall-e", "dalle", "文生图", "生成图片"]

# 来源等级标签（任一出现即视为该评分有来源）
SRC_TAGS = ["官方规格", "实验室实测", "用户聚合", "模型推断", "二手引用"]

REQUIRED_DECLS = [
    ("无商业推广声明", ["无商业推广", "无返佣", "无商业关系"]),
    ("查询日期声明", ["查询日期", "截至", "检索日"]),
    ("非医疗建议声明", ["非医疗建议"]),
]

# 评分表述：匹配 "4/5"、"4 / 5"、"评分：4"、"抗扭 4/5" 等
SCORE_PAT = re.compile(r"(\d(?:\.\d)?)\s*/\s*5(?!\d)")


def strip_html(t):
    t = re.sub(r"<script.*?</script>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<style.*?</style>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<svg.*?</svg>", " ", t, flags=re.S | re.I)  # 图表内文字不参与审计
    return re.sub(r"<[^>]+>", " ", t)


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def audit(path):
    raw = open(path, "r", encoding="utf-8", errors="replace").read()
    text = strip_html(raw) if path.lower().endswith((".html", ".htm")) else raw
    low = text.lower()
    problems, warnings = [], []

    # ---- 1. 禁用词 ----
    hits = []
    for cat, words in BANNED.items():
        for w in words:
            for m in re.finditer(re.escape(w), text):
                s = max(0, m.start() - 26)
                ctx = text[s:m.end() + 26].replace("\n", " ").strip()
                hits.append((cat, w, line_of(text, m.start()), ctx))
    if hits:
        problems.append(f"禁用词命中 {len(hits)} 处（要求 0 处）")

    # ---- 2. 评分来源覆盖率 ----
    scores = list(SCORE_PAT.finditer(text))
    uncited = []
    for m in scores:
        # 该评分之后 160 字符内须出现来源等级标签
        window = text[m.end(): m.end() + 160]
        if not any(t in window for t in SRC_TAGS):
            uncited.append((line_of(text, m.start()),
                            text[max(0, m.start() - 30): m.end() + 40]
                            .replace("\n", " ").strip()))
    total = len(scores)
    cited = total - len(uncited)
    cov = (cited / total * 100) if total else 0.0
    if total == 0:
        warnings.append("未检测到 x/5 形式的评分项，请确认评分格式是否符合规范")
    elif uncited:
        problems.append(f"{len(uncited)} 处评分缺来源标注（覆盖率 {cov:.1f}%，要求 100%）")

    # ---- 3. 未获取到公开数据 ----
    nodata = len(re.findall(r"未获取到公开数据", text))

    # ---- 4. 图片检查 ----
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", raw)
    imgs += re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', raw, flags=re.I)
    img_nosrc = []
    for u in imgs:
        seg = raw[max(0, raw.find(u) - 220): raw.find(u) + 320]
        if not any(k in seg for k in ("图源", "来源", "出处", "获取日期")):
            img_nosrc.append(u)
    if img_nosrc:
        problems.append(f"{len(img_nosrc)} 张图片缺出处标注")
    ai_hit = [k for k in AI_IMG if k in low]
    if ai_hit:
        problems.append(f"疑似 AI 生成图痕迹（红线）：{', '.join(ai_hit)}")

    # ---- 5. 必备声明 ----
    missing = [n for n, kws in REQUIRED_DECLS if not any(k in text for k in kws)]
    if missing:
        problems.append(f"缺必备声明：{'、'.join(missing)}")

    # ---------------- 输出 ----------------
    W = 66
    print("=" * W)
    print(f"反夸大审计报告  |  {os.path.basename(path)}")
    print("=" * W)
    print(f"[1] 禁用词命中        : {len(hits)} 处   （要求 0）")
    print(f"[2] 评分来源覆盖率    : {cited}/{total} = {cov:.1f}%   （要求 100%）")
    print(f"[3] 「未获取到公开数据」: {nodata} 处   （供人工核对合理性）")
    print(f"[4] 图片             : 共 {len(imgs)} 张，缺出处 {len(img_nosrc)} 张")
    print(f"[5] 必备声明         : {'齐全' if not missing else '缺 ' + '、'.join(missing)}")

    if hits:
        print("\n--- 禁用词明细（需人工改写，脚本不自动修改）---")
        for cat, w, ln, ctx in hits[:40]:
            print(f"  L{ln:<5} [{cat}] 「{w}」 … {ctx}")
        if len(hits) > 40:
            print(f"  （其余 {len(hits) - 40} 处略）")

    if uncited:
        print("\n--- 缺来源标注的评分（须补 (来源等级: 出处, 查询日期)）---")
        for ln, ctx in uncited[:25]:
            print(f"  L{ln:<5} … {ctx}")
        if len(uncited) > 25:
            print(f"  （其余 {len(uncited) - 25} 处略）")

    if img_nosrc:
        print("\n--- 缺出处标注的图片 ---")
        for u in img_nosrc[:15]:
            print(f"  {u}")

    if warnings:
        print("\n--- 提示 ---")
        for w in warnings:
            print(f"  ! {w}")

    print("\n" + "=" * W)
    if problems:
        print("审计结论：不通过，禁止输出。待处理：")
        for p in problems:
            print(f"  × {p}")
    else:
        print("审计结论：通过。")
    print("=" * W)
    return len(problems)


def main():
    argv = [a for a in sys.argv[1:]]
    strict = "--strict" in argv
    files = [a for a in argv if not a.startswith("--")]
    if not files:
        sys.stderr.write(__doc__)
        return 2
    if not os.path.isfile(files[0]):
        sys.stderr.write(f"错误：找不到文件 {files[0]}\n")
        return 2
    n = audit(files[0])
    return 1 if (strict and n) else 0


if __name__ == "__main__":
    sys.exit(main())
