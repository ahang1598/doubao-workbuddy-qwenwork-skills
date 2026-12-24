#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""口型驱动规划：按台词生成开合档位序列与时间轴。口径 2026-09。"""
import argparse, json

VOWELS = set("aoeiuvao")


def open_seq(text: str):
    seq = ["0"]
    for ch in text:
        if ch in "，。！？、；：,.!?;: ":
            seq.append("0")
        elif ch in "的地了着是在和与":
            seq.append("1")
        else:
            seq.append("2" if len(seq) % 3 == 0 else "1")
    if seq[-1] != "0":
        seq.append("0")
    return "-".join(seq)


def main():
    p = argparse.ArgumentParser(description="口型驱动规划")
    p.add_argument("--lines", required=True, help="台词列表，用 ; 分隔")
    p.add_argument("--cps", type=float, default=5.0, help="语速 字/秒，默认 5.0")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    lines = [x.strip() for x in a.lines.split(";") if x.strip()]
    rows = []
    for i, ln in enumerate(lines, 1):
        chars = len([c for c in ln if "\u4e00" <= c <= "\u9fff"])
        dur = round(chars / a.cps, 2) if a.cps else 0
        rows.append({"no": i, "line": ln, "chars": chars, "audio_sec": dur,
                     "panel_sec": round(dur + 0.3, 2), "open_seq": open_seq(ln),
                     "note": "重音落 2 档，虚词 1 档，标点回 0 档；尾静音 0.3s"})
    out = {"lines": len(rows), "speed_cps": a.cps, "timeline": rows,
           "rule": "先配音后定格；每句后留 >=0.3s 静音；对话格优先侧脸"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"# 口型时间轴表（{len(rows)} 句，语速 {a.cps} 字/秒）\n")
    print(f"{'#':>2} {'台词':<20}{'字数':>4}{'音频':>7}{'格长':>7}  {'开合序列'}")
    for r in rows:
        print(f"{r['no']:>2} {r['line']:<20}{r['chars']:>4}{r['audio_sec']:>6}s{r['panel_sec']:>6}s  {r['open_seq']}")
    print("\n" + out["rule"])


if __name__ == "__main__":
    main()
