#!/usr/bin/env python3
"""校验述职初稿中的数字是否都能溯源到抽取稿。

用法:
    python3 scripts/verify_traceability.py 述职材料/draft.md 述职材料/抽取/ [--strict] [--allow 正则 ...]

检查三件事:
1. 每个数字所在的段落里必须有 `<!-- src: YYYY-MM-DD[,YYYY-MM-DD] -->` 注释;
2. 注释里的日期必须在抽取目录下存在对应 YYYY-MM-DD.md;
3. 该数字必须能在对应抽取稿正文中找到（忽略千分位、百分号等分隔符差异）;
4. 段落内如出现 `<!-- ok: 理由 -->`，跳过该段（用于周期、编号等非数据数字）。

退出码: 0 全部通过 / 1 存在问题（--strict 下）、或存在警告 / 2 用法错误
"""
import argparse
import re
import sys
from pathlib import Path

SRC_RE = re.compile(
    r"<!--\s*src:\s*([0-9]{4}-[0-9]{2}-[0-9]{2}(?:\s*,\s*[0-9]{4}-[0-9]{2}-[0-9]{2})*)\s*-->"
)
OK_RE = re.compile(r"<!--\s*ok:\s*[^>]*-->")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
YEAR_RE = re.compile(r"(19|20)[0-9]{2}\s*年")
URL_RE = re.compile(r"https?://\S+")
LIST_RE = re.compile(r"^\s*(?:[-*+>]|[0-9]+[.、)]|#{1,6})\s*")

# 允许紧跟在数字后的英文单位，其余英文字母紧邻视为标识符（P99、H1、Q3、3D）
NUM_RE = re.compile(
    r"(?<![A-Za-z0-9])[0-9]+(?:[,.][0-9]+)*"
    r"(?:ms|us|ns|bps|qps|tps|MB|GB|TB|KB|pt|px|ms\b)?"
    r"(?![A-Za-z0-9])"
)


def split_blocks(text):
    """把正文切成检查块: 段落 / 标题行 / 表格行各成一块。"""
    blocks = []
    cur, start = [], 1
    for idx, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if not stripped:
            if cur:
                blocks.append((start, "\n".join(cur)))
                cur = []
            continue
        if stripped.startswith("|") or stripped.startswith("#"):
            if cur:
                blocks.append((start, "\n".join(cur)))
                cur = []
            blocks.append((idx, line))
            continue
        if not cur:
            start = idx
        cur.append(line)
    if cur:
        blocks.append((start, "\n".join(cur)))
    return blocks


def digits_only(value):
    return re.sub(r"[^0-9]", "", value)


def find_numbers(block_text):
    text = SRC_RE.sub(" ", block_text)
    text = OK_RE.sub(" ", text)
    text = URL_RE.sub(" ", text)
    text = DATE_RE.sub(" ", text)
    text = YEAR_RE.sub(" ", text)
    text = LIST_RE.sub("", text)
    tokens = []
    for match in NUM_RE.finditer(text):
        token = match.group(0)
        if re.fullmatch(r"(19|20)[0-9]{2}", token):
            continue
        tokens.append(token)
    return tokens


def load_sources(extract_dir):
    """读取抽取目录下所有 YYYY-MM-DD.md，返回 {date: digits-only text}。"""
    sources = {}
    if extract_dir.is_dir():
        for path in extract_dir.rglob("*.md"):
            date = path.stem
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", date):
                continue
            sources[date] = digits_only(path.read_text(encoding="utf-8", errors="ignore"))
    return sources


def main():
    parser = argparse.ArgumentParser(description="校验述职初稿数字溯源")
    parser.add_argument("draft", help="初稿路径，如 述职材料/draft.md")
    parser.add_argument("extract_dir", help="抽取稿目录，如 述职材料/抽取/")
    parser.add_argument("--strict", action="store_true", help="存在问题时返回退出码 1")
    parser.add_argument(
        "--allow",
        action="append",
        default=[],
        help="正则白名单，命中的数字跳过（可重复传入），如 --allow '^[1-9]$'",
    )
    args = parser.parse_args()

    draft_path = Path(args.draft)
    extract_dir = Path(args.extract_dir)
    if not draft_path.is_file():
        print(f"[错误] 找不到初稿文件: {draft_path}")
        return 2
    if not extract_dir.is_dir():
        print(f"[错误] 找不到抽取目录: {extract_dir}")
        return 2

    allow_patterns = [re.compile(p) for p in args.allow]
    sources = load_sources(extract_dir)
    if not sources:
        print(f"[警告] 抽取目录下没有任何 YYYY-MM-DD.md，仅检查 src 注释格式: {extract_dir}")

    blocks = split_blocks(draft_path.read_text(encoding="utf-8", errors="ignore"))
    errors, warnings, checked = [], [], 0

    for line_no, block in blocks:
        if OK_RE.search(block):
            continue
        numbers = find_numbers(block)
        if not numbers:
            continue
        numbers = [n for n in numbers if not any(p.search(n) for p in allow_patterns)]
        if not numbers:
            continue

        src_match = SRC_RE.search(block)
        snippet = re.sub(r"\s+", " ", block).strip()[:70]
        dates = []
        if src_match:
            dates = [d.strip() for d in src_match.group(1).split(",")]

        for number in numbers:
            checked += 1
            if not dates:
                warnings.append((line_no, number, "缺少 src 注释", snippet))
                continue
            missing = [d for d in dates if d not in sources]
            if missing:
                errors.append(
                    (line_no, number, f"src 日期无对应抽取稿: {', '.join(missing)}", snippet)
                )
                continue
            digits = digits_only(number)
            if not any(digits in sources[d] for d in dates):
                errors.append((line_no, number, "该数字在 src 抽取稿中找不到", snippet))

    print(f"初稿: {draft_path}")
    print(f"抽取稿: {len(sources)} 篇 ({extract_dir})")
    print(f"检查数字: {checked} 个 | 问题: {len(errors)} 处 | 待补 src: {len(warnings)} 处\n")

    def render(title, rows):
        if not rows:
            return
        print(title)
        for line_no, number, reason, snippet in rows:
            print(f"  第 {line_no} 行 | {number} | {reason}")
            print(f"            > {snippet}")
        print()

    render("【错误】必须修复", errors)
    render("【警告】需补 src 或确认口径", warnings)

    if not errors and not warnings:
        print("全部通过：每个数字都能溯源。")
        return 0
    if errors:
        print("结论：存在无法溯源或 src 失效的数字，请修改后重跑，或把缺数据的表述移入「数据缺口清单」。")
        return 1 if args.strict else 0
    print("结论：无错误，但仍有段落数字缺 src 注释。")
    return 1 if args.strict else 0


if __name__ == "__main__":
    sys.exit(main())
