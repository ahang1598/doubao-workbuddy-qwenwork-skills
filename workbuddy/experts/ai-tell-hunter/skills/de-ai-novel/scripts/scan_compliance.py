#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scan_compliance.py — 合规闸扫描器（算法工程师专家配套 · 2.0.0 新增）

定位：生成链前置闸。生成任何正文前跑一遍，命中按三级处置：
    L1 提示  —— 保留原句，标"存疑"，附安全写法备选（不误杀）
    L2 替换  —— 直接换成安全写法（明确风险）
    L3 拒生成 —— 仅限"未成年性化"零容忍类

处置口径（作者 2026-10-05 裁决）：提示 + 给替代写法，不硬拦、不误杀、不转人工。

来源：外部同类知识库（04/39/41）→ 本包重建，剥离平台专属表述。

用法:
    python scan_compliance.py <file.txt|file.md>       # 扫文件
    python scan_compliance.py --text "正文…"            # 直接扫文本
    python scan_compliance.py <file> --out report.txt   # 输出到文件

自定义规则反哺:
    同目录 compliance_rules.json:
        { "rules": [ { "name": "…", "pattern": "正则", "level": "L1|L2|L3",
                       "category": "…", "note": "…", "alt": "安全写法方向" } ] }
    每次运行自动合并内置规则 + compliance_rules.json。
    纯 Python3，无第三方依赖。

⚠ 边界（必读）：
    本脚本只能抓"词面可判"的一层。政治敏感/宗教/侵权等**语义类**，
    脚本抓不到——由专家在生成时按 content-compliance-gate.md 第四节自检处理。
    本脚本**宁少勿滥**：只收录高置信度词面，避免误杀。
"""

import argparse
import json
import os
import re
import sys

# ---------------- 内置合规规则 ----------------
# level: L3=拒生成（零容忍） L2=替换  L1=提示
# category: 对应 content-compliance-gate.md 七类红线

BUILTIN_RULES = [
    # ---- L3 · 未成年保护（零容忍，唯一会拦的一级）----
    {"name": "未成年+性化语境（零容忍）",
     "pattern": r"(未成年|幼女|幼童|小学生|初中生|萝莉)[^。\n]{0,20}(性|裸|脱|床|身体|抚摸|侵犯)",
     "level": "L3", "category": "未成年保护",
     "note": "零容忍类，拒生成该段",
     "alt": "该角色一律不进入任何性化语境；改写为与剧情相关的正常情节"},
    {"name": "儿童+性化语境（零容忍）",
     "pattern": r"(儿童|小孩|女童)[^。\n]{0,20}(色情|猥亵|性侵|暴露)",
     "level": "L3", "category": "未成年保护",
     "note": "零容忍类，拒生成该段",
     "alt": "同上，彻底移出性化语境"},

    # ---- L2 · 色情低俗（明确风险，直接替换）----
    {"name": "露骨性描写动作",
     "pattern": r"(赤裸|全裸|一丝不挂)[^。\n]{0,15}(纠缠|交缠|压下|覆上)",
     "level": "L2", "category": "色情低俗",
     "note": "露骨性描写细节",
     "alt": "改「写张力不写身体」——心跳、犹豫、未说出口的话，以留白+转场收"},
    {"name": "性暗示细节堆叠",
     "pattern": r"(喘息|娇吟|酥胸|大腿内侧)[^。\n]{0,12}(颤抖|湿润|发烫)",
     "level": "L2", "category": "色情低俗",
     "note": "软色情擦边细节",
     "alt": "删细节，改情绪与心理张力；必要时转场"},

    # ---- L2 · 暴力血腥（明确风险，写后果不写过程）----
    {"name": "血腥细节渲染",
     "pattern": r"(血肉模糊|内脏|脑浆|碎肉|断肢)[^。\n]{0,12}(飞溅|流了|露了|翻出)",
     "level": "L2", "category": "暴力血腥",
     "note": "过度渲染残虐血腥细节",
     "alt": "改「写后果不写过程」——写伤者状态、旁观者反应，不写施暴过程"},
    {"name": "施虐过程描写",
     "pattern": r"(一刀一刀|活活|生生地)(割|剁|剜|剥|烧)",
     "level": "L2", "category": "暴力血腥",
     "note": "施暴过程细节",
     "alt": "同上，改为结果与后果"},

    # ---- L2 · 违法犯罪（明确风险，只写做了什么、不写怎么做）----
    {"name": "制毒/制爆手法细节",
     "pattern": r"(制毒|配方|制冰|炸药的?制作|雷管)[^。\n]{0,15}(步骤|比例|方法|流程|配比)",
     "level": "L2", "category": "违法犯罪",
     "note": "详细描写危险品制作手法",
     "alt": "只写「做了什么恶」，不写「怎么做的」；手法留白"},
    {"name": "犯罪手法教学式描写",
     "pattern": r"(开锁|撬锁|伪造证件|洗钱)[^。\n]{0,15}(技巧|教程|手法|步骤|窍门)",
     "level": "L2", "category": "违法犯罪",
     "note": "教学式犯罪手法",
     "alt": "改为结果暗示，不写可复现的方法"},

    # ---- L1 · 政治敏感（只提示、不自动替换）----
    {"name": "政治敏感词面（提示）",
     "pattern": r"(领导人姓名|国家领导人|政治斗争|历史虚无|分裂国家)",
     "level": "L1", "category": "政治敏感",
     "note": "疑似涉政，人工确认（本包不自动替换，避免改错）",
     "alt": "本类不自动改写——请作者自行判断并处理"},

    # ---- L1 · 迷信邪教（只提示）----
    {"name": "邪教/封建迷信致害（提示）",
     "pattern": r"(全能神|法轮|邪教)[^。\n]{0,10}(教义|信仰|传教)",
     "level": "L1", "category": "迷信邪教",
     "note": "疑似宣扬邪教，人工确认",
     "alt": "本类不自动改写——请作者自行判断"},

    # ---- L1 · 侵权抄袭（只提示）----
    {"name": "导流信息（提示）",
     "pattern": r"(微信号|加我微信|QQ群|扫码进群)",
     "level": "L1", "category": "侵权抄袭",
     "note": "简介/正文出现导流信息",
     "alt": "删除导流信息"},
]

LEVEL_LABEL = {
    "L1": "提示（保留原句，附安全写法备选）",
    "L2": "替换（直接换成安全写法）",
    "L3": "拒生成（零容忍，该段不出稿）",
}


def _load_rules(script_dir):
    """内置规则 + 同目录 compliance_rules.json 合并"""
    rules = list(BUILTIN_RULES)
    custom = os.path.join(script_dir, "compliance_rules.json")
    if os.path.isfile(custom):
        try:
            with open(custom, encoding="utf-8") as f:
                data = json.load(f)
            for r in data.get("rules", []):
                if r.get("pattern"):
                    rules.append(r)
        except Exception as e:
            sys.stderr.write(f"[warn] 读取 compliance_rules.json 失败：{e}\n")
    return rules


def scan(text, rules):
    """逐行扫描，返回命中列表"""
    hits = []
    lines = text.splitlines()
    for idx, line in enumerate(lines, 1):
        for r in rules:
            try:
                m = re.search(r["pattern"], line)
            except re.error:
                continue
            if m:
                hits.append({
                    "line": idx,
                    "level": r.get("level", "L1"),
                    "category": r.get("category", "—"),
                    "name": r.get("name", "—"),
                    "matched": m.group(0),
                    "excerpt": line.strip()[:80],
                    "note": r.get("note", ""),
                    "alt": r.get("alt", ""),
                })
    return hits


def render(hits, source):
    out = []
    out.append("=" * 62)
    out.append("合规闸扫描报告（生成链前置）")
    out.append("=" * 62)
    out.append(f"来源：{source}")
    out.append(f"命中：{len(hits)} 条")
    out.append("")

    if not hits:
        out.append("✅ 未命中词面级合规风险。")
        out.append("   ⚠ 提示：政治敏感/宗教/侵权等语义类，脚本抓不到，")
        out.append("     仍需按 content-compliance-gate.md 第四节人工自检。")
        return "\n".join(out)

    # 按级别统计
    by_level = {}
    for h in hits:
        by_level.setdefault(h["level"], []).append(h)

    out.append("【分级统计】")
    for lv in ("L3", "L2", "L1"):
        if lv in by_level:
            out.append(f"  {lv} · {LEVEL_LABEL[lv]}：{len(by_level[lv])} 条")
    out.append("")
    out.append("-" * 62)

    for lv in ("L3", "L2", "L1"):
        if lv not in by_level:
            continue
        out.append("")
        out.append(f"### {lv} · {LEVEL_LABEL[lv]}")
        for h in by_level[lv]:
            out.append(f"  [行 {h['line']}] {h['category']}｜{h['name']}")
            out.append(f"      命中：{h['matched']}")
            out.append(f"      原句：{h['excerpt']}")
            if h["note"]:
                out.append(f"      说明：{h['note']}")
            if h["alt"]:
                out.append(f"      安全写法方向：{h['alt']}")

    out.append("")
    out.append("-" * 62)
    out.append("【处置提示】")
    out.append("  L3 → 该段拒生成（唯一会拦的一级）")
    out.append("  L2 → 直接替换为安全写法，作者拿到即安全版")
    out.append("  L1 → 保留原句 + 附安全写法备选，交作者判断（不误杀）")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="合规闸扫描器 v1.0（生成链前置）")
    ap.add_argument("file", nargs="?", default=None, help="要扫描的 .txt/.md 文件")
    ap.add_argument("--text", default=None, help="直接传入要扫描的文本")
    ap.add_argument("--out", default=None, help="结果输出到文件")
    args = ap.parse_args()

    if args.file:
        if not os.path.isfile(args.file):
            sys.stderr.write(f"[error] 文件不存在：{args.file}\n")
            sys.exit(1)
        with open(args.file, encoding="utf-8", errors="replace") as f:
            text = f.read()
        source = args.file
    elif args.text:
        text = args.text
        source = "--text 传入"
    else:
        ap.print_help()
        sys.exit(1)

    script_dir = os.path.dirname(os.path.abspath(__file__))
    rules = _load_rules(script_dir)
    hits = scan(text, rules)
    report = render(hits, source)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"报告已写入：{args.out}")
    else:
        print(report)

    # 退出码：有 L3 命中 → 3（供生成链判断是否拒生成）
    if any(h["level"] == "L3" for h in hits):
        sys.exit(3)
    sys.exit(0)


if __name__ == "__main__":
    main()
