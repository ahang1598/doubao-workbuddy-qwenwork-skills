#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""简历百分制评分计算器（仅做算术与报告骨架，分值由专家判定）

用法:
  python3 resume_score.py --content 22 --structure 18 --language 15 --ats 10 --impact 7
  python3 resume_score.py --content 18 ... --after-content 28 ...      # 改前/改后对比
  python3 resume_score.py --content 22 ... --report                    # 输出 Markdown 报告骨架
"""

import argparse
import sys

MAX = {"content": 30, "structure": 25, "language": 20, "ats": 15, "impact": 10}
LABEL = {
    "content": "内容质量",
    "structure": "结构与排版",
    "language": "语言与语法",
    "ats": "ATS 优化",
    "impact": "影响力与印象",
}

LEVELS = [
    (95, "A+", "可直接冲刺头部岗位"),
    (88, "A", "竞争力强，微调即可投递"),
    (80, "B+", "可用，建议针对性优化"),
    (70, "B", "需要结构性改写"),
    (60, "C", "需要重写核心经历"),
    (50, "D", "基本不可用"),
    (0, "F", "推倒重来"),
]


def grade(total: float):
    for threshold, letter, note in LEVELS:
        if total >= threshold:
            return letter, note
    return "F", "推倒重来"


def validate(scores: dict) -> bool:
    ok = True
    for key, value in scores.items():
        if not (0 <= value <= MAX[key]):
            print(f"[错误] {LABEL[key]} 得分 {value} 超出范围 0-{MAX[key]}", file=sys.stderr)
            ok = False
    return ok


def render(scores: dict, title: str = "当前评分") -> str:
    total = sum(scores.values())
    letter, note = grade(total)
    lines = [f"## {title}", "", "| 维度 | 得分 | 满分 | 占比 | 诊断 |", "|------|------|------|------|------|"]
    for key in MAX:
        value = scores[key]
        pct = value / MAX[key] * 100
        lines.append(f"| {LABEL[key]} | {value} | {MAX[key]} | {pct:.0f}% | （待填写） |")
    lines.append(f"| **总分** | **{total}** | **100** | **{total}%** | **{letter} 级：{note}** |")
    return "\n".join(lines)


def build_report(scores: dict) -> str:
    total = sum(scores.values())
    letter, note = grade(total)
    return f"""# 简历诊断报告

## 一、总览

- 总分：**{total} / 100**
- 等级：**{letter}**
- 判断：{note}

{render(scores)}

## 二、Top 3 优势

1. （待填写）
2. （待填写）
3. （待填写）

## 三、优先级改进项

### 🔴 1. （问题标题）
- 现状：（引用原文）
- 问题：（为什么扣分）
- **Before**：（原句）
- **After**：（改写后）

### 🟡 2. （问题标题）
- **Before**：
- **After**：

### 🟢 3. （问题标题）
- **Before**：
- **After**：

## 四、5 步行动计划

1. （第 1 步，最高优先级）
2. （第 2 步）
3. （第 3 步）
4. （第 4 步）
5. （第 5 步，投递前终检）
"""


def main():
    parser = argparse.ArgumentParser(description="简历百分制评分计算器")
    for key, limit in MAX.items():
        parser.add_argument(f"--{key}", type=float, required=True, help=f"{LABEL[key]}（0-{limit}）")
    for key in MAX:
        parser.add_argument(f"--after-{key}", type=float, help=f"优化后{LABEL[key]}（0-{MAX[key]}）")
    parser.add_argument("--report", action="store_true", help="输出 Markdown 报告骨架")
    args = parser.parse_args()

    scores = {key: getattr(args, key) for key in MAX}
    if not validate(scores):
        sys.exit(1)

    total = sum(scores.values())
    letter, note = grade(total)
    print(render(scores))
    print(f"\n等级：{letter} — {note}")

    if any(getattr(args, f"after_{key}") is not None for key in MAX):
        after = {}
        for key in MAX:
            value = getattr(args, f"after_{key}")
            if value is None:
                print(f"[错误] 使用 --after-* 时必须提供全部五个维度，缺少 --after-{key}", file=sys.stderr)
                sys.exit(1)
            after[key] = value
        if not validate(after):
            sys.exit(1)
        before_total, after_total = total, sum(after.values())
        print("\n" + render(after, "优化后评分"))
        print(f"\n提升幅度：{before_total} → {after_total}（+{after_total - before_total}），"
              f"等级 {letter} → {grade(after_total)[0]}")

    if args.report:
        print("\n" + "=" * 60 + "\n")
        print(build_report(scores))


if __name__ == "__main__":
    main()
