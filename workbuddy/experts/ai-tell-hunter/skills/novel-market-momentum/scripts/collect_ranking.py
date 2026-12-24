#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""榜单采集执行 · novel-market-momentum 配套脚本（v0.1）

职责边界（硬，不得越）：
  本脚本只做「采集 + 机械统计」，产出**结构化快照**（带 asOf 与口径）。
  方向判定（上升/下降信号、加码·稳守·收紧三档）归 M8 题材动量研判正本。
  本脚本**不做研判、不猜结论、不写研判字段**。
  快照缺 asOf → **拒绝写出**（与 M8「缺 asOf 构建失败」同纪律）。

三个子命令：
  probe   可达性自检 —— 逐个数据源试连，只报状态，不写快照
  import  解析本地快照 —— 浏览器复制/另存的榜单文本或 HTML → 结构化 JSON
  fetch   在线抓取 —— 失败即明确报错并降级，**绝不伪造数据**

用法：
  python collect_ranking.py probe
  python collect_ranking.py import <原始文本文件> --platform 番茄 --board 新书榜 --asof 2026-09-18 [--outdir DIR]
  python collect_ranking.py fetch --url <榜单页> --platform 起点 --board 月票榜 --asof 2026-09-18 [--outdir DIR]

零依赖（仅标准库）。
"""

from __future__ import annotations

import argparse
import html as _html
import json
import re
import sys
import urllib.request
import urllib.error
import ssl
from datetime import datetime, date
from pathlib import Path

SCHEMA = "novel-momentum-snapshot/1"
DEFAULT_OUTDIR = str(Path("_题材数据") / "snapshots")

# 数据源候选（probe 用；import 模式不依赖网络）
SOURCES = [
    ("起点·榜单页", "https://www.qidian.com/rank/"),
    ("起点·首页", "https://www.qidian.com/"),
    ("番茄·首页", "https://fanqienovel.com/"),
    ("七猫·首页", "https://www.qimao.com/"),
    ("晋江·首页", "https://www.jjwxc.net/"),
]

# ---------- 通用 ----------

def today_str() -> str:
    return date.today().isoformat()


def norm_spaces(s: str) -> str:
    return re.sub(r"[\u3000\t ]+", " ", s).strip()


def strip_html(raw: str) -> str:
    """HTML → 纯文本行（保留表格行边界）。"""
    # 表格与块级标签转行
    s = re.sub(r"(?i)</(tr|div|p|li|h[1-6]|table|section)>", "\n", raw)
    s = re.sub(r"(?i)</t[dh]>", "\t", s)
    s = re.sub(r"(?s)<script.*?</script>", " ", s)
    s = re.sub(r"(?s)<style.*?</style>", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = _html.unescape(s)
    return s


def clean_lines(raw: str) -> list[str]:
    txt = strip_html(raw) if re.search(r"(?i)<(html|table|div|tr|td|body)\b", raw) else raw
    out = []
    for ln in txt.splitlines():
        ln = norm_spaces(ln)
        if not ln:
            continue
        if len(ln) > 400:  # 整页糊成一行的，切碎再判
            out.extend(x for x in re.split(r"(?<=[字集节名者]) +", ln) if x.strip())
            continue
        out.append(ln)
    return out


WORD_RE = re.compile(r"(\d+(?:\.\d+)?)\s*万?\s*字")
RANK_RE = re.compile(r"^\s*(?:第)?\s*(\d{1,3})\s*[.、,，:：)）]?\s+")
NUMWORD_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*万?\s*字\s*$")
CJK_RE = re.compile(r"[\u4e00-\u9fa5]")
# 页脚/导航/法务类噪声（抓首页时必现）
JUNK_RE = re.compile(
    r"(用户协议|隐私政策|ICP备|公网安备|举报邮箱|广告投放|版权|客服|下载|APP|营业执照|"
    r"网络文化经营|增值电信|Cookie|登录|注册|关于我们|联系我们|意见反馈|帮助中心|"
    r"未成年人|版权声明|免责声明|京ICP|沪ICP|粤ICP|浙ICP|京公网安)"
)


def parse_word_count(tok: str):
    m = WORD_RE.search(tok)
    if not m:
        m2 = NUMWORD_RE.match(tok)
        if not m2:
            return None
        num = float(m2.group(1))
        return int(num * 10000) if ("万" not in tok) is False else int(num * 10000)
    num = float(m.group(1))
    return int(num * 10000) if "万" in m.group(0) else int(num)


def guess_category(tokens: list[str], categories: list[str]) -> str:
    """在剩余 token 里找平台分类名（优先用 --categories 提供的口径表）。"""
    for t in tokens:
        for c in categories:
            if c and c in t:
                return c
    return ""


def parse_items(lines: list[str], categories: list[str]) -> tuple[list[dict], int]:
    items: list[dict] = []
    seen_titles: set[str] = set()
    dropped = 0
    rank_auto = 0
    for ln in lines:
        if re.match(r"^\s*(排名|序号|No|名次)\b", ln, re.I):
            continue  # 表头
        if JUNK_RE.search(ln):
            dropped += 1
            continue  # 页脚/导航/法务噪声
        rank = None
        m = RANK_RE.match(ln)
        body = ln
        if m:
            rank = int(m.group(1))
            body = ln[m.end():]
        # 字段切分：先 tab，再 2+ 空格，最后单空格
        parts = [p for p in re.split(r"\t+| {2,}", norm_spaces(body)) if p.strip()]
        if len(parts) < 2:
            parts = [p for p in body.split(" ") if p.strip()]
        if len(parts) < 2:
            dropped += 1
            continue

        words = None
        words_idx = None
        for i, p in enumerate(parts):
            wc = parse_word_count(p)
            if wc:
                words, words_idx = wc, i
                break

        title = ""
        author = ""
        cat = ""
        if words_idx is not None:
            left = [p for i, p in enumerate(parts) if i < words_idx]
            right = [p for i, p in enumerate(parts) if i > words_idx]
            cat = guess_category(right + left, categories)
            rest = [p for p in left if p != cat]
            if rest:
                title = rest[0]
            if len(rest) > 1:
                author = rest[1]
            if not cat and right:
                cat = guess_category(right, categories)
        else:
            rest = parts[:]
            cat = guess_category(rest, categories)
            rest = [p for p in rest if p != cat]
            if rest:
                title = rest[0]
            if len(rest) > 1:
                author = rest[1]

        title = title.strip()
        if not title or len(title) < 2:
            dropped += 1
            continue
        if len(CJK_RE.findall(title)) < 2:
            dropped += 1
            continue  # 书名至少要两个汉字（挡掉 "You need" 这类）
        if JUNK_RE.search(title):
            dropped += 1
            continue
        key = title
        if key in seen_titles:
            dropped += 1
            continue
        seen_titles.add(key)
        if rank is None:
            rank_auto += 1
            rank = len(items) + 1
        items.append({
            "rank": rank,
            "title": title,
            "author": author,
            "category": cat,
            "words": words,
            "raw": ln,
        })
    items.sort(key=lambda d: d["rank"])
    return items, dropped


def mech_stats(items: list[dict]) -> dict:
    """机械统计（计数与占比），**不作任何结论**。拿不到字段就留空并标注。"""
    total = len(items)
    by_cat: dict[str, int] = {}
    miss_cat = 0
    miss_words = 0
    for it in items:
        c = it.get("category") or ""
        if c:
            by_cat[c] = by_cat.get(c, 0) + 1
        else:
            miss_cat += 1
        if not it.get("words"):
            miss_words += 1
    share = {k: round(v / total, 4) for k, v in sorted(by_cat.items(), key=lambda x: -x[1])} if total else {}
    words_vals = [it["words"] for it in items if it.get("words")]
    return {
        "total": total,
        "by_category": by_cat,
        "category_share": share,
        "words_available": len(words_vals),
        "words_median": (sorted(words_vals)[len(words_vals) // 2] if words_vals else None),
        "missing_category": miss_cat,
        "missing_words": miss_words,
        "note": "机械计数与占比，供正本取用；本字段不含方向判定，也不等于 M8 的上升/下降信号。",
    }


def field_coverage(items: list[dict]) -> float:
    """条目里「带字数或带分类」的比例——用来判这份采集到底有没有字段价值。"""
    if not items:
        return 0.0
    good = sum(1 for it in items if it.get("words") or it.get("category"))
    return good / len(items)


def fetch_gate(items: list[dict], lines: list[str]) -> tuple[bool, str]:
    """在线抓取的准入闸：不达标就**不写出**（抓不到就没有数据，不拿噪声顶替）。"""
    ratio = len(items) / max(1, len(lines))
    cov = field_coverage(items)
    if len(items) < 5:
        return False, f"有效条目仅 {len(items)} 条（<5）"
    if cov < 0.5:
        return False, f"含字数或分类的条目只占 {cov:.0%}（<50%），字段基本没取到"
    if ratio < 0.2:
        return False, f"解析率 {ratio:.0%}（<20%），页面结构多半变了"
    return True, f"条目 {len(items)} / 字段覆盖 {cov:.0%} / 解析率 {ratio:.0%}"


def import_confidence(items: list[dict], lines: list[str], dropped: int) -> str:
    """手动导入的置信度：**不拦作者**（他是有意复制的），但按字段完整度降档报警。"""
    if not items:
        return "low"
    ratio = len(items) / max(1, len(lines))
    cov = field_coverage(items)
    if ratio >= 0.4 and cov >= 0.5 and dropped <= len(items):
        return "high"
    if cov >= 0.2:
        return "medium"
    return "low"


def write_snapshot(meta: dict, items: list[dict], scope: dict, confidence: str, outdir: str, tag: str = "") -> list[str]:
    if not meta.get("asOf"):
        raise SystemExit("ERROR: 缺 asOf —— 按 M8 纪律，缺时间戳的快照不写出。请用 --asof 指定榜单实际日期。")
    snap = {
        "schema": SCHEMA,
        "asOf": meta["asOf"],
        "capturedAt": datetime.now().isoformat(timespec="seconds"),
        "source": meta,
        "scope": scope,
        "confidence": confidence,
        "items": items,
        "mech_stats": mech_stats(items),
        "boundary": "本快照只含采集结果与机械统计；方向与动作由 M8 题材动量研判正本判定。",
    }
    d = Path(outdir)
    d.mkdir(parents=True, exist_ok=True)
    stem = f"{meta['platform']}-{meta['board']}-{meta['asOf']}" + (f"-{tag}" if tag else "")
    stem = re.sub(r"[\\/:*?\"<>|]", "_", stem)
    jp = d / f"{stem}.json"
    mp = d / f"{stem}.md"
    jp.write_text(json.dumps(snap, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# 榜单快照 · {meta['platform']} · {meta['board']}",
        "",
        f"- **asOf（榜单数据日期）**：{meta['asOf']}",
        f"- **抓取方式**：{meta['method']}",
        f"- **来源**：{meta.get('url') or meta.get('file') or '—'}",
        f"- **样本范围**：解析 {scope['parsed']} 条 ／ 原始 {scope['rawLines']} 行 ／ 丢弃 {scope['dropped']}",
        f"- **置信度**：{confidence}",
        "",
        "> 本件只含采集结果与机械统计。**方向与动作请取 M8 题材动量研判正本**，勿在此推断。",
        "",
        "| 排名 | 书名 | 作者 | 分类 | 字数 |",
        "|---|---|---|---|---|",
    ]
    for it in items:
        lines.append(
            "| {rank} | {title} | {author} | {cat} | {w} |".format(
                rank=it.get("rank", ""), title=it.get("title", ""), author=it.get("author", "") or "—",
                cat=it.get("category", "") or "—",
                w=(f"{it['words']:,}" if it.get("words") else "—"),
            )
        )
    ms = snap["mech_stats"]
    lines += ["", "## 机械统计（不作结论）", "",
              f"- 条目数：{ms['total']}",
              f"- 分类分布：{json.dumps(ms['by_category'], ensure_ascii=False)}",
              f"- 分类占比：{json.dumps(ms['category_share'], ensure_ascii=False)}",
              f"- 字数可得：{ms['words_available']} 条（缺 {ms['missing_words']}）／ 中位数：{ms['words_median']}",
              f"- 分类缺失：{ms['missing_category']} 条",
              ""]
    if ms["missing_category"]:
        lines.append("> 分类字段有缺失——分类占比据此计算会失真，**不得直接当供需缺口证据**。")
    mp.write_text("\n".join(lines), encoding="utf-8")
    return [str(jp), str(mp)]


# ---------- 子命令 ----------

def _refuse_no_asof() -> int:
    """缺 asOf 一律拒写（M8 纪律；SKILL.md「缺 asOf → 脚本拒绝写出」）。

    此前 CLI 给 --asof 设了「取当天」的默认值，写出口径被悄悄兜成抓取日，
    那句纪律**永远触发不到**——本轮补回硬守卫，与正本一致。
    """
    print("ERROR: 缺 --asof —— 按 M8 纪律，缺时间戳（榜单数据日期）的快照不写出。")
    print("请填榜单**实际数据日期**：日榜常滞后一天，不要填抓取当天。")
    return 6


def cmd_probe(args) -> int:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ok = 0
    for name, url in SOURCES:
        row = f"{name}\t{url}\t"
        for label, c in (("verify", ssl.create_default_context()), ("noverify", ctx)):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (snapshot-probe)"})
                with urllib.request.urlopen(req, timeout=10, context=c) as r:
                    body = r.read(2048)
                row += f"{label}=OK({r.status}, {len(body)}B)\t"
                ok += 1
                break
            except Exception as e:  # noqa
                row += f"{label}=FAIL({type(e).__name__}: {str(e)[:70]})\t"
        print(row.rstrip())
    print(f"\n[汇总] 可达 {ok} / 共试 {len(SOURCES)} 个入口")
    print("判读：任一入口 OK → fetch 模式有戏；全 FAIL → 只能走 import（浏览器复制/另存），"
          "这是常态，不是故障。**抓不到就不写出快照，绝不编数据。**")
    return 0


def cmd_import(args) -> int:
    if not args.asof:
        return _refuse_no_asof()
    p = Path(args.input)
    if not p.is_file():
        print(f"ERROR: 找不到输入文件：{p}")
        return 2
    raw = p.read_text(encoding="utf-8", errors="replace")
    lines = clean_lines(raw)
    cats = [c for c in (args.categories or "").split(",") if c.strip()]
    items, dropped = parse_items(lines, cats)
    if not items:
        print("ERROR: 一条都没解析出来。请检查复制内容是否含「排名 + 书名 + 作者/分类/字数」。")
        print("提示：从浏览器整页复制常带宣传语与推荐位，可先粘进文本编辑器删多余行。")
        return 3
    ratio = len(items) / max(1, len(lines))
    conf = import_confidence(items, lines, dropped)
    meta = {
        "platform": args.platform,
        "board": args.board,
        "url": None,
        "file": str(p),
        "method": "import",
        "asOf": args.asof,
        "lagNote": "如抓的是「昨日日榜」或「上周周榜」，请用 --asof 填榜单实际数据日期，不要填今天。",
    }
    scope = {"rawLines": len(lines), "parsed": len(items), "dropped": dropped,
             "note": args.scope_note or ""}
    files = write_snapshot(meta, items, scope, conf, args.outdir, tag=args.tag)
    print(f"[import] 解析 {len(items)} 条（原始 {len(lines)} 行，丢弃 {dropped}），"
          f"字段覆盖 {field_coverage(items):.0%}，置信度 {conf}")
    for f in files:
        print("  写出：" + f)
    if conf != "high":
        print("  ⚠ 置信度非 high：解析率偏低或丢弃偏多，用前先肉眼对一遍原始榜单。")
    return 0


def cmd_fetch(args) -> int:
    if not args.asof:
        return _refuse_no_asof()
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    raw = None
    err = None
    for c in (ssl.create_default_context(), ctx):
        try:
            req = urllib.request.Request(args.url, headers={"User-Agent": "Mozilla/5.0 (snapshot-fetch)"})
            with urllib.request.urlopen(req, timeout=20, context=c) as r:
                raw = r.read().decode("utf-8", errors="replace")
            break
        except Exception as e:  # noqa
            err = f"{type(e).__name__}: {e}"
    if raw is None:
        print(f"ERROR: 抓取失败 —— {err}")
        print("降级路径（推荐，最稳）：浏览器打开榜单页 → 全选复制 → 存成 txt → 用 import 模式解析。")
        print("**不写出任何快照**：抓不到就没有数据，不拿旧数据或估计值顶替。")
        return 4
    lines = clean_lines(raw)
    cats = [c for c in (args.categories or "").split(",") if c.strip()]
    items, dropped = parse_items(lines, cats)
    if not items:
        print(f"WARN: 页面取到 {len(raw)} 字节，但一条榜单条目都没解析出来。")
        print("多半是前端 JS 渲染（榜单在接口里、不在 HTML 里）→ 改用 import 模式。**不写出快照。**")
        return 3
    ok, why = fetch_gate(items, lines)
    if not ok:
        print(f"REFUSE: 抓到了 {len(items)} 条，但过不了准入闸 —— {why}")
        print("按纪律**不写出快照**：噪声数据写进快照目录，比没有数据更坏（下次会当成真读数用）。")
        print("降级路径（推荐）：浏览器打开榜单页 → 全选复制 → 存 txt → import 模式。")
        return 5
    _ratio = len(items) / max(1, len(lines))
    conf = "high" if (_ratio >= 0.5 and field_coverage(items) >= 0.7) else "medium"
    print(f"[gate] 通过 —— {why}")
    meta = {"platform": args.platform, "board": args.board, "url": args.url, "file": None,
            "method": "fetch", "asOf": args.asof,
            "lagNote": "榜单本身可能滞后（日榜常滞后一天）；asOf 请填榜单数据日期。"}
    scope = {"rawLines": len(lines), "parsed": len(items), "dropped": dropped, "note": args.scope_note or ""}
    files = write_snapshot(meta, items, scope, conf, args.outdir, tag=args.tag)
    print(f"[fetch] 解析 {len(items)} 条（原始 {len(lines)} 行），置信度 {conf}")
    for f in files:
        print("  写出：" + f)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="榜单采集执行（只采集与机械统计，不研判）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("probe", help="数据源可达性自检（不写快照）")

    pi = sub.add_parser("import", help="解析本地榜单文本/HTML → 结构化快照")
    pi.add_argument("input")
    pi.add_argument("--platform", required=True)
    pi.add_argument("--board", required=True)
    pi.add_argument("--asof", default=None, help="必填：榜单数据实际日期（日榜常滞后一天，勿填抓取当天）")
    pi.add_argument("--categories", default=None, help="平台分类口径，逗号分隔，用于识别分类字段")
    pi.add_argument("--scope-note", default=None, help="样本范围说明（写进快照口径）")
    pi.add_argument("--outdir", default=DEFAULT_OUTDIR)
    pi.add_argument("--tag", default="")

    pf = sub.add_parser("fetch", help="在线抓取（失败即降级，不伪造）")
    pf.add_argument("--url", required=True)
    pf.add_argument("--platform", required=True)
    pf.add_argument("--board", required=True)
    pf.add_argument("--asof", default=None, help="必填：榜单数据实际日期（日榜常滞后一天，勿填抓取当天）")
    pf.add_argument("--categories", default=None)
    pf.add_argument("--scope-note", default=None)
    pf.add_argument("--outdir", default=DEFAULT_OUTDIR)
    pf.add_argument("--tag", default="")

    args = ap.parse_args(argv)
    if args.cmd == "probe":
        return cmd_probe(args)
    if args.cmd == "import":
        return cmd_import(args)
    if args.cmd == "fetch":
        return cmd_fetch(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
