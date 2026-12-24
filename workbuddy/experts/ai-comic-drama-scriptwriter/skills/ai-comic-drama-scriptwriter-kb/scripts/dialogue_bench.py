#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""台词体检：AI 味检出、口语化率、口型友好度、金句提取。口径 2026-09。"""
import argparse, json, re

WRITTEN = ["因此", "然而", "尽管", "与此同时", "毋庸置疑", "既然如此", "综上所述", "换言之", "此外", "并且"]
EMO_DIRECT = ["我很生气", "我很愤怒", "我很难过", "我很伤心", "我很痛苦", "我好害怕"]
PARTICLES = ["啊", "呢", "吧", "嘛", "呀", "哦", "唉", "喂", "哎", "咯"]


def main():
    p = argparse.ArgumentParser(description="台词体检（AI 味 / 口型友好 / 金句）")
    p.add_argument("--file", help="台词文件（每行一句）")
    p.add_argument("--text", help="直接传入台词，用 ; 分隔")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.text:
        lines = [x.strip() for x in a.text.split(";") if x.strip()]
    elif a.file:
        try:
            lines = [l.strip() for l in open(a.file, encoding="utf-8") if l.strip()]
        except OSError as e:
            print("读取失败：" + str(e)); return
    else:
        print("请提供 --file 或 --text"); return
    results = []
    for ln in lines:
        wc = len(re.findall(r"[\u4e00-\u9fff]", ln))
        written = [w for w in WRITTEN if w in ln]
        direct = [w for w in EMO_DIRECT if w in ln]
        part = sum(1 for c in PARTICLES if c in ln)
        friendly = wc <= 12
        results.append({"line": ln, "cn_chars": wc, "written_words": written,
                        "emotion_direct": direct, "particle_hits": part, "lip_friendly": friendly})
    n = len(results)
    lip_ok = sum(1 for r in results if r["lip_friendly"])
    colloquial = sum(1 for r in results if r["particle_hits"] > 0 or r["cn_chars"] <= 10)
    write_cnt = sum(1 for r in results if r["written_words"])
    direct_cnt = sum(1 for r in results if r["emotion_direct"])
    score = 100 - int(20 * write_cnt / max(1, n)) - int(25 * direct_cnt / max(1, n)) - int(15 * (1 - colloquial / max(1, n)))
    score = max(0, min(100, score))
    out = {"lines": n, "lip_friendly_rate": round(lip_ok / max(1, n) * 100, 1),
           "colloquial_rate": round(colloquial / max(1, n) * 100, 1),
           "written_word_lines": write_cnt, "emotion_direct_lines": direct_cnt,
           "ai_flavor_score": score, "verdict": "无 AI 味" if score >= 90 else ("轻度" if score >= 70 else "必须重写"),
           "detail": results}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print(f"台词行数：{n}　口型友好率：{out['lip_friendly_rate']}%　口语化率：{out['colloquial_rate']}%")
    print(f"书面词行数：{write_cnt}　情绪直说行数：{direct_cnt}")
    print(f"AI 味反向得分：{score}（{out['verdict']}）")
    for r in results:
        flag = []
        if r["written_words"]:
            flag.append("书面词:" + ",".join(r["written_words"]))
        if r["emotion_direct"]:
            flag.append("情绪直说")
        if not r["lip_friendly"]:
            flag.append("口型超长")
        if flag:
            print(f"  ! {r['line']}  ->  {'; '.join(flag)}")


if __name__ == "__main__":
    main()
