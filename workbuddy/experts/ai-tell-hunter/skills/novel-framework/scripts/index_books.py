# -*- coding: utf-8 -*-
"""
书库结构索引器（novel-framework）

用途：为小说文本生成「章名 + 字数 + 首句 + 末句」索引，
      让"抽可枚举维度"（D6 节奏单元 / D9 章末功能）不必通读全书。

用法：
    python index_books.py <书库目录或文件> [更多路径...] -o 输出文件.txt
    python index_books.py "<整书目录>" -o book_index.txt
    python index_books.py "<整书目录>/<书名>.txt" -o sw.txt

特性：
    - 编码自适应（utf-8 / utf-8-sig / gbk / gb18030 / big5）
    - 支持「分章文件目录」与「单文件整书」两种输入
    - 章标题识别覆盖三种常见格式：
        ① 第X章　名称（含全角空格）
        ② 第X章_名称 / 第X章 名称（分章文件名）
        ③ NN 标题(N)  /  NN. 标题  （职场/博客体，如杜拉拉）
    - 大文件不整读进内存也安全（本脚本整读，单本 ≤ 20MB 无压力）

输出格式：
    - [章名] N字
       首> 前 68 字
       末> 后 88 字      ← 这一行就是「章末功能」维度的原始数据
"""
import os
import re
import io
import sys
import argparse

# --- 章标题正则（按优先级尝试）---
CH_PATTERNS = [
    r"第[一二三四五六七八九十百千零〇两\d]+[章回]\s*[_\u3000\s]\s*[^\n（(]{0,40}",   # 第X章　名称 / 第X章 名称
    r"^\s*(?:引子|楔子|序章|尾声|后记|终章)\s*(?:\(\d+\))?\s*$",                  # 引子 / 尾声
    r"^\s*\d{1,2}\s*[\.．]{1,2}\s*\S[^\n]{0,60}$",                                # NN. 标题
    r"^\s*\d{1,2}\s+\S[^\n]{0,60}?\(\d+\)\s*$",                                  # NN 标题(N)
]


def load(path):
    """编码自适应读取。"""
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8", "utf-8-sig", "gbk", "gb18030", "big5"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", "ignore")


def clean(t):
    t = t.replace("\u3000", " ").replace("\xa0", " ")
    t = re.sub(r"[ \t\r]+", " ", t)
    t = re.sub(r"\n{2,}", "\n", t)
    return t.strip()


def head(s, n=68):
    return clean(s)[:n].replace("\n", " / ")


def tail(s, n=88):
    return clean(s)[-n:].replace("\n", " / ")


def pick_pattern(text):
    """在候选正则里挑命中章数最多的那个（最少 2 章）。

    注意：不能"取第一个能用的"。例如《杜拉拉升职记》含「引子(1)(2)(3)」，
    会先命中楔子类正则而只切出 3 章；真正的主结构是「NN 标题(N)」。
    因此按命中数取最大值。
    """
    best, best_n = None, 1
    for pat in CH_PATTERNS:
        n = len(list(re.finditer(pat, text, re.M)))
        if n > best_n:
            best, best_n = pat, n
    return best


def split_by(text, pat):
    """按正则切章，返回 [(章名, 正文)]。"""
    marks = [(m.start(), m.group(0).strip()) for m in re.finditer(pat, text, re.M)]
    out = []
    for i, (pos, name) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        out.append((name, text[pos + len(name):end]))
    return out


CN_DIGIT = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
            "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
CN_UNIT = {"十": 10, "百": 100, "千": 1000}


def cn2int(s):
    """中文数词 → int。支持 十／百／千 与「零」占位（第一百零五回 → 105）。

    解析失败（含非数词字符、空串）返回 None —— 调用方兜底，本函数不抛异常。
    """
    s = (s or "").strip()
    if not s:
        return None
    if s.isdigit():
        return int(s)
    total = 0        # 已结算的单位段
    number = 0       # 待结算的数字
    for ch in s:
        if ch in CN_DIGIT:
            number = CN_DIGIT[ch]
        elif ch in CN_UNIT:
            number = number or 1          # 「十一」「一百」的隐含 1
            total += number * CN_UNIT[ch]
            number = 0
        else:
            return None                   # 混入非数词字符 → 判失败
    return total + number


def chapter_key(fn):
    """分章文件名排序键：第1章 < 第2章 < 第十章 < 第一百回 …

    排序键**绝不抛异常**：解析不出章号时退化为 (1, 0, fn)，排到末尾。
    （旧实现在「第一百回」这类含 百／千 的章名上抛 ValueError，
     崩点在 files.sort()，发生在解析之前，会让整本书索引零产出。）
    """
    m = re.search(r"第([0-9〇零一二三四五六七八九十百千两]+)[章回]", fn)
    if not m:
        return (1, 0, fn)
    n = cn2int(m.group(1))
    if n is None:
        return (1, 0, fn)
    return (0, n, fn)


def collect(paths, custom_pat=None):
    """把输入路径展开成 [(显示名, [章节...])]。"""
    books = []
    for p in paths:
        if os.path.isfile(p):
            text = load(p)
            pat = custom_pat or pick_pattern(text)
            if pat:
                rows = split_by(text, pat)
            else:
                rows = [("(全文)", text)]
            books.append((os.path.basename(p), rows))
        elif os.path.isdir(p):
            files = [f for f in os.listdir(p) if f.lower().endswith(".txt")]
            if not files:
                print("[skip] 目录内没有 .txt 文件：%s（本索引器只读 .txt，其它格式请先转码）" % p,
                      file=sys.stderr)
                continue
            files.sort(key=chapter_key)
            rows = [(os.path.splitext(f)[0], load(os.path.join(p, f))) for f in files]
            books.append((os.path.basename(p.rstrip("/\\")) + "（分章文件）", rows))
        else:
            print("[skip] 不存在：%s" % p, file=sys.stderr)
    return books


def main():
    ap = argparse.ArgumentParser(description="书库结构索引器")
    ap.add_argument("paths", nargs="+", help="书库目录 / 单本 txt / 分章目录")
    ap.add_argument("-o", "--out", default="book_index.txt", help="输出文件")
    ap.add_argument("--no-merge-parts", action="store_true",
                    help="不合并同名章（默认合并，如「第一章 灭门（1）（2）（3）」合成一章）")
    ap.add_argument("--pattern", default=None,
                    help="自定义章标题正则（源码混乱时用；需用引号包裹）")
    a = ap.parse_args()

    lines = []
    books = collect(a.paths, a.pattern)
    if not books:
        print("ERROR: 没有可索引的内容 —— 路径不存在，或目录内没有 .txt 文件"
              "（本索引器只读 .txt，.md 等格式请先转码）。不写出空文件。", file=sys.stderr)
        return 1
    for title, rows in books:
        if not a.no_merge_parts:
            mg = []
            for name, body in rows:
                nm = re.sub(r"[（(]\d+[）)]\s*$", "", name).strip()
                if mg and mg[-1][0] == nm:
                    mg[-1][1] += body
                else:
                    mg.append([nm, body])
            rows = [(n, b) for n, b in mg]
        lines.append("")
        lines.append("=" * 78)
        lines.append("### " + title)
        lines.append("=" * 78)
        total = 0
        for name, body in rows:
            n = len(clean(body))
            total += n
            lines.append("- [%s] %d字" % (name, n))
            lines.append("   首> " + head(body, 68))
            lines.append("   末> " + tail(body, 88))
        lines.append("")
        lines.append(">> 合计 %d 章 / %d 字" % (len(rows), total))
        avg = total // max(len(rows), 1)
        if avg > 25000:
            lines.append(">> [WARN] 平均每章 %d 字，偏大 —— 章标题可能有未识别处，" % avg)
            lines.append(">>        建议核对源文件标题格式，或用 --pattern 指定正则。")
            print("[WARN] %s：平均每章 %d 字，章标题可能未全识别" % (title, avg), file=sys.stderr)

    with io.open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("OK -> %s  (%d 本)" % (a.out, len(books)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
