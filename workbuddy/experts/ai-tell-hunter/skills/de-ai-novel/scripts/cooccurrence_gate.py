# -*- coding: utf-8 -*-
"""同段共现闸 · 只移植判定逻辑，不引入外部脚本。

判据：单件命中率高的特征词，必须同段至少 N 件共现才进候选；
单件只在末尾留计数，既不静默吞掉，也不误导改写。

用法：
  python -B cooccurrence_gate.py --text "一段文字" --pattern 真正的 --pattern 钉死
  from cooccurrence_gate import filter_by_cooccurrence
"""
import argparse
import io
import re


def paragraph_spans(text):
    out, start = [], 0
    for m in re.finditer(r"\n\s*\n", text):
        out.append((start, m.start()))
        start = m.end()
    out.append((start, len(text)))
    return out


def para_id(pos, spans):
    for i, (a, b) in enumerate(spans):
        if a <= pos < b:
            return i
    return -1


def filter_by_cooccurrence(text, patterns, nmin=2):
    """返回 (可报命中位置列表, 被滤掉的单件数)。"""
    spans = paragraph_spans(text)
    groups, orphan, positions = {}, 0, []
    for pat in patterns:
        try:
            ms = list(re.finditer(pat, text))
        except re.error:
            continue
        for m in ms:
            pid = para_id(m.start(), spans)
            if pid < 0:
                pid = -(10000 + orphan)
                orphan += 1
            groups.setdefault(pid, []).append((m.start(), m.end(), pat))
    kept = []
    for pid in sorted(groups):
        g = groups[pid]
        if len(g) >= nmin:
            kept.extend(g)
    kept.sort()
    return kept, sum(len(g) for g in groups.values()) - len(kept)


def main():
    ap = argparse.ArgumentParser(description="同段共现闸")
    ap.add_argument("--file", help="待检文本（utf-8）")
    ap.add_argument("--text", help="直接给一段文本")
    ap.add_argument("--pattern", action="append", default=[], help="特征正则，可重复给")
    ap.add_argument("--min", type=int, default=2, help="同段共现件数下限")
    a = ap.parse_args()
    text = io.open(a.file, encoding="utf-8").read() if a.file else (a.text or "")
    kept, filtered = filter_by_cooccurrence(text, a.pattern, a.min)
    print("同段共现命中 %d 处；单件已滤 %d 处（保留计数，不进候选）" % (len(kept), filtered))
    for s, e, p in kept[:20]:
        print("  [%d:%d] %s -> %s" % (s, e, p, text[s:e]))


if __name__ == "__main__":
    main()
