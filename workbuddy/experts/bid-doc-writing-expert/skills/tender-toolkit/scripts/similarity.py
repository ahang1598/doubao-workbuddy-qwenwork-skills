#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compute pairwise text similarity among multiple bid documents.

Usage:
    python similarity.py <fileA.txt> <fileB.txt> [fileC.txt ...] [--threshold 0.4]

Uses difflib.SequenceMatcher to compute a 0-1 similarity ratio for every pair,
prints a matrix and lists pairs above the threshold (collusion / plagiarism clue).
"""
import sys
import os
import difflib


def main():
    args = sys.argv[1:]
    threshold = 0.4
    files = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--threshold":
            threshold = float(args[i + 1]); i += 2; continue
        files.append(a); i += 1

    if len(files) < 2:
        print("用法: python similarity.py <文件A.txt> <文件B.txt> [文件C.txt ...] [--threshold 0.4]")
        sys.exit(2)

    texts = {}
    for f in files:
        if not os.path.exists(f):
            print(f"[跳过] 不存在: {f}")
            continue
        try:
            with open(f, "r", encoding="utf-8", errors="ignore") as fh:
                texts[os.path.basename(f)] = fh.read()
        except Exception as e:
            print(f"[跳过] 读取失败 {f}: {e}")

    names = list(texts.keys())
    if len(names) < 2:
        print("需要至少两个可读取的文件。")
        sys.exit(2)

    print("相似度矩阵 (difflib ratio):")
    header = " " * 24 + "".join(f"{n[:8]:>10}" for n in names)
    print(header)
    flagged = []
    for a in names:
        row = f"{a[:22]:<24}"
        for b in names:
            if a == b:
                row += f"{'1.000':>10}"
            else:
                r = difflib.SequenceMatcher(None, texts[a], texts[b]).ratio()
                row += f"{r:>10.3f}"
                if a < b and r >= threshold:
                    flagged.append((a, b, r))
        print(row)

    print(f"\n超过阈值 {threshold} 的配对（疑似雷同）:")
    if flagged:
        for a, b, r in sorted(flagged, key=lambda x: -x[2]):
            print(f"  {a}  <->  {b}  :  {r:.3f}")
    else:
        print("  无（均在阈值以下）")


if __name__ == "__main__":
    main()
