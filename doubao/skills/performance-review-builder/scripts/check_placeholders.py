#!/usr/bin/env python3
"""占位预算校验：统计初稿中的占位数量，检查是否超预算与是否是空壳占位。

用法：
    python3 check_placeholders.py draft.md
    python3 check_placeholders.py draft.md --max-per-section 1 --max-total 10
    python3 check_placeholders.py draft.md --strict

退出码：0 通过 / 1 存在问题 / 2 用法错误
"""
import argparse
import re
import sys
from pathlib import Path

# 占位标记：待补 / 待补充 / 待填 / 待确认数据 / TODO / 【待X】
PLACEHOLDER = re.compile(r"待补(?:充)?|待填(?:充)?|TODO|【待[^】]{0,12}】")

# 空壳判定：占位标记后整行说明不足 8 个有效字符（去标点、去空白）
SHELL_MIN = 8


def shell_count(text):
    n = 0
    for line in text.splitlines():
        for m in re.finditer(r"(?:待补(?:充)?|待填(?:充)?|TODO)", line):
            tail = line[m.end():]
            tail = re.sub(r"[：:，,、；;。.\s|*【】\[\]（）()]|-+", "", tail)
            if len(tail) < SHELL_MIN:
                n += 1
    return n

HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


def parse_sections(text):
    sections, cur, level = [], "（文首）", 0
    for line in text.splitlines():
        m = HEADING.match(line.strip())
        if m:
            sections.append((cur, level, 0))
            cur, level = m.group(2).strip(), len(m.group(1))
        else:
            if sections:
                name, lv, n = sections[-1]
                sections[-1] = (name, lv, n + 1)
            else:
                sections.append((cur, level, 1))
    counts = {}
    for name, lv, _ in sections:
        key = name
        body_count = 0
        counts[key] = body_count
    return counts


def count_by_section(text):
    """按标题切段，返回 {章节名: 占位数}。"""
    lines = text.splitlines()
    cur, res = "（文首）", {}
    for line in lines:
        m = HEADING.match(line.strip())
        if m:
            cur = m.group(2).strip()
            res.setdefault(cur, 0)
        res[cur] = res.get(cur, 0) + len(PLACEHOLDER.findall(line))
    return {k: v for k, v in res.items() if v > 0}


def main():
    ap = argparse.ArgumentParser(description="占位预算校验")
    ap.add_argument("draft", help="初稿 markdown 路径")
    ap.add_argument("--max-per-section", type=int, default=1, help="单节占位上限，默认 1")
    ap.add_argument("--max-total", type=int, default=10, help="全篇占位上限，默认 10")
    ap.add_argument("--strict", action="store_true", help="把空壳占位也判为失败")
    a = ap.parse_args()

    p = Path(a.draft)
    if not p.exists():
        print(f"ERROR: 文件不存在: {p}")
        return 2
    text = p.read_text(encoding="utf-8")

    total = len(PLACEHOLDER.findall(text))
    by_sec = count_by_section(text)
    shell_n = shell_count(text)
    informative = total - shell_n

    print(f"文件：{p.name}")
    print(f"占位总数：{total}（预算 {a.max_total}）")
    print(f"带「从哪取」说明的占位：{informative}")
    print(f"空壳占位（仅「待补」无说明）：{shell_n}")

    over_sec = [(k, v) for k, v in by_sec.items() if v > a.max_per_section]
    problems = []
    if total > a.max_total:
        problems.append(f"全篇占位 {total} 超过预算 {a.max_total}，超出部分应并入数据缺口清单")
    for k, v in over_sec:
        problems.append(f"章节「{k}」占位 {v} 处，超过单节上限 {a.max_per_section}")
    if a.strict and shell_n > 0:
        problems.append(f"存在 {shell_n} 处空壳占位（只写「待补」未写「从哪取」）")

    if by_sec:
        print("\n各节占位分布：")
        for k, v in sorted(by_sec.items(), key=lambda x: -x[1]):
            flag = " ← 超单节上限" if v > a.max_per_section else ""
            print(f"  {v:>2}  {k}{flag}")

    if problems:
        print("\n[未通过]")
        for i, msg in enumerate(problems, 1):
            print(f"  {i}. {msg}")
        print("\n改法：每节合并为 1 处占位并写「缺什么 + 从哪取」；其余缺口移入 数据缺口清单.md，正文对应位置只留「见数据缺口清单」。")
        return 1
    print("\n[通过] 占位预算符合要求")
    return 0


if __name__ == "__main__":
    sys.exit(main())
