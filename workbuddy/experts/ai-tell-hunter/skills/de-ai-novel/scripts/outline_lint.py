#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""细纲自检器 —— 读九列细纲表，报「必填缺失 / 章号断档 / 钩子单调 / 节奏断档」。

只读不改：本器不修改细纲文件，只输出报告。
判据出处：references/outline-build.md 第五节、references/chapter-pacing.md 第五节。
落点五类枚举与 references/mainline-tables.md 的钩子矩阵同源。

用法：
    python outline_lint.py <细纲.md> [--max-gap 10] [--json] [--quiet] [--version]

退出码：0 通过 ／ 1 有告警 ／ 2 有硬伤 ／ 3 输入不可用
（--max-gap 由作者按本作自定；本器不带任何平台阈值。）
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

VERSION = "1.0.0"

COLUMNS = ["章", "卷", "部", "本章目标", "阻力", "代价", "落点", "爽点", "情绪相位"]

ALIAS = {
    "章": ["章", "章号", "章节", "章次"],
    "卷": ["卷", "卷次", "所属卷"],
    "部": ["部", "部次", "所属部"],
    "本章目标": ["本章目标", "目标", "本章推进", "本章任务", "推进"],
    "阻力": ["阻力", "阻碍", "对手", "挡路的"],
    "代价": ["代价", "付出", "风险", "失去"],
    "落点": ["落点", "落点(钩子)", "落点（钩子）", "钩子", "章末", "章末钩子"],
    "爽点": ["爽点", "爽点类型", "情绪点", "爽感"],
    "情绪相位": ["情绪相位", "相位", "情绪", "压放", "相位(压放)"],
}

SEP = re.compile(r"^:?-{2,}:?$")
NONE_WORDS = {"", "-", "—", "无", "否", "none", "null", "n/a", "不设", "无爽点"}
EMPTY_HEADER_HINTS = ("章", "章号", "章节")


# ----------------------------------------------------------------- 解析


def split_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def is_sep(cells: list[str]) -> bool:
    return bool(cells) and all(SEP.match(c) or c == "" for c in cells)


def match_columns(cells: list[str]) -> dict[int, str] | None:
    mapping: dict[int, str] = {}
    used: set[str] = set()
    for idx, cell in enumerate(cells):
        key = cell.strip()
        for col, names in ALIAS.items():
            if col in used:
                continue
            if key in names:
                mapping[idx] = col
                used.add(col)
                break
    if "章" in used and "本章目标" in used:
        return mapping
    return None


def parse_rows(text: str) -> tuple[list[dict], str | None]:
    """返回 (行列表, 错误说明)。"""
    lines = text.splitlines()
    rows: list[dict] = []
    colmap: dict[int, str] | None = None
    order: list[str] = []
    header_done = False

    for line in lines:
        s = line.strip()
        if not s.startswith("|"):
            if header_done and rows:
                break
            continue
        cells = split_row(s)
        if not cells or is_sep(cells):
            continue
        if not header_done:
            m = match_columns(cells)
            if m:
                colmap = m
                order = [m[i] for i in sorted(m)]
                header_done = True
                continue
            if any(h in cells[0] for h in EMPTY_HEADER_HINTS):
                continue
            if len(cells) >= len(COLUMNS):
                colmap = {i: COLUMNS[i] for i in range(len(COLUMNS))}
                order = list(COLUMNS)
                header_done = True
            else:
                continue

        row: dict[str, str] = {}
        for i, col in enumerate(order):
            row[col] = cells[i] if i < len(cells) else ""
        if any(v for v in row.values()):
            rows.append(row)

    if not rows:
        return [], "没解析到任何章行——细纲需为 Markdown 表，且含「章」与「本章目标」两列"
    return rows, None


# ----------------------------------------------------------------- 检查


def chapter_no(raw: str) -> int | None:
    m = re.search(r"\d+", raw)
    return int(m.group()) if m else None


def has_sweet(raw: str) -> bool:
    return raw.strip().lower() not in NONE_WORDS


def run_checks(rows: list[dict], max_gap: int) -> tuple[list[dict], list[dict], dict]:
    hard: list[dict] = []
    warn: list[dict] = []

    # 1. 必填缺失
    for i, row in enumerate(rows, 1):
        miss = [c for c in COLUMNS if not (row.get(c) or "").strip()]
        if miss:
            hard.append({
                "kind": "必填缺失",
                "where": f"第 {i} 行（章：{row.get('章') or '?'}）",
                "detail": "缺列：" + "、".join(miss),
            })

    # 2. 章号断档
    nums = [chapter_no(row.get("章", "")) for row in rows]
    seq = [(i, n) for i, n in enumerate(nums, 1) if n is not None]
    seen: dict[int, int] = {}
    for i, n in seq:
        if n in seen:
            hard.append({
                "kind": "章号重复",
                "where": f"第 {i} 行",
                "detail": f"章号 {n} 已在第 {seen[n]} 行出现",
            })
        else:
            seen[n] = i
    for (i1, n1), (i2, n2) in zip(seq, seq[1:]):
        if n2 != n1 + 1 and n2 != n1:
            hard.append({
                "kind": "章号断档",
                "where": f"第 {i1} 行 → 第 {i2} 行",
                "detail": f"章号 {n1} 直接跳到 {n2}",
            })

    # 3. 钩子单调（连续 >=3 章同型）
    hooks = [(i, (row.get("落点") or "").strip()) for i, row in enumerate(rows, 1)]
    for run in consecutive_runs(hooks):
        if len(run) >= 3:
            warn.append({
                "kind": "钩子单调",
                "where": f"第 {run[0][1]}–{run[-1][1]} 行",
                "detail": f"连续 {len(run)} 章落点同型：「{run[0][0]}」",
            })

    # 4. 情绪相位连排（连续 >=3 章同相位）
    phases = [(i, (row.get("情绪相位") or "").strip()) for i, row in enumerate(rows, 1)]
    for run in consecutive_runs(phases):
        if len(run) >= 3:
            warn.append({
                "kind": "相位连排",
                "where": f"第 {run[0][1]}–{run[-1][1]} 行",
                "detail": f"连续 {len(run)} 章情绪相位同为「{run[0][0]}」",
            })

    # 5. 爽点间隔
    sweet_rows = [(i, chapter_no(row.get("章", "")), row.get("爽点", ""))
                  for i, row in enumerate(rows, 1) if has_sweet(row.get("爽点", ""))]
    gaps: list[int] = []
    prev = 0
    for _, n, _raw in sweet_rows:
        if n is None:
            continue
        gap = n - prev
        gaps.append(gap)
        if gap > max_gap:
            warn.append({
                "kind": "节奏断档",
                "where": f"章 {n}",
                "detail": f"距上一个爽点 {gap} 章，超过上限 {max_gap} 章（首个爽点计入）",
            })
        prev = n

    stats = {
        "章行数": len(rows),
        "章号范围": f"{min(seen) if seen else 0}–{max(seen) if seen else 0}",
        "爽点数": len(sweet_rows),
        "爽点间隔均值": round(sum(gaps) / len(gaps), 2) if gaps else 0,
        "爽点最大间隔": max(gaps) if gaps else 0,
        "落点类型数": len({h for _, h in hooks if h}),
        "相位取值": sorted({p for _, p in phases if p}),
    }
    return hard, warn, stats


def consecutive_runs(pairs: list[tuple[int, str]]):
    run: list[tuple[str, int]] = []
    prev = object()
    for i, v in pairs:
        if v and v == prev:
            run.append((v, i))
        else:
            if run:
                yield run
            run = [(v, i)] if v else []
        prev = v
    if run:
        yield run


# ----------------------------------------------------------------- 输出


def render(path: Path, hard: list[dict], warn: list[dict], stats: dict, quiet: bool) -> str:
    if quiet:
        head = f"{path.name}：硬伤 {len(hard)} ／ 告警 {len(warn)}"
        if hard:
            head += "\n" + "\n".join(f"  ✗ {h['kind']}｜{h['where']}｜{h['detail']}" for h in hard)
        if warn:
            head += "\n" + "\n".join(f"  ! {w['kind']}｜{w['where']}｜{w['detail']}" for w in warn)
        return head

    out = [f"细纲自检 · {path.name}", "=" * 46,
           f"章行数 {stats['章行数']}　章号 {stats['章号范围']}　"
           f"爽点 {stats['爽点数']}（间隔均值 {stats['爽点间隔均值']} / 最大 {stats['爽点最大间隔']}）",
           ""]
    if hard:
        out.append(f"【硬伤】{len(hard)} 条")
        out.extend(f"  ✗ {h['kind']}｜{h['where']}｜{h['detail']}" for h in hard)
    else:
        out.append("【硬伤】无")
    out.append("")
    if warn:
        out.append(f"【告警】{len(warn)} 条")
        out.extend(f"  ! {w['kind']}｜{w['where']}｜{w['detail']}" for w in warn)
    else:
        out.append("【告警】无")
    out.append("")
    out.append("【结论】" + ("不通过（有硬伤）" if hard else ("有条件通过（有告警）" if warn else "通过")))
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="outline_lint",
        description="细纲自检：必填缺失 / 章号断档 / 钩子单调 / 节奏断档",
    )
    p.add_argument("outline", nargs="?", help="九列细纲 Markdown 文件")
    p.add_argument("--max-gap", type=int, default=10,
                   help="爽点最大间隔（章），默认 10；由作者按本作自定")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    p.add_argument("--quiet", action="store_true", help="只报问题行")
    p.add_argument("--version", action="version", version=f"outline_lint {VERSION}")
    args = p.parse_args(argv)

    if not args.outline:
        p.print_help()
        return 3

    path = Path(args.outline)
    if not path.exists() or not path.is_file():
        print(f"[输入不可用] 找不到文件：{args.outline}", file=sys.stderr)
        return 3
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = path.read_text(encoding="gbk")
        except (OSError, UnicodeDecodeError) as e:
            print(f"[输入不可用] 读不了文件（编码）：{e}", file=sys.stderr)
            return 3
    except OSError as e:
        print(f"[输入不可用] 读不了文件：{e}", file=sys.stderr)
        return 3

    rows, err = parse_rows(text)
    if err:
        print(f"[输入不可用] {err}", file=sys.stderr)
        return 3

    hard, warn, stats = run_checks(rows, max(1, args.max_gap))

    if args.json:
        print(json.dumps({
            "file": str(path),
            "version": VERSION,
            "stats": stats,
            "hard": hard,
            "warn": warn,
            "verdict": "fail" if hard else ("conditional" if warn else "pass"),
        }, ensure_ascii=False, indent=2))
    else:
        print(render(path, hard, warn, stats, args.quiet))

    return 2 if hard else (1 if warn else 0)


if __name__ == "__main__":
    sys.exit(main())
