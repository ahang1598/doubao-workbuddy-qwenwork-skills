#!/usr/bin/env python3
"""信号层 + 关键词层：从逐字稿中扫描高光候选，输出候选清单供 AI 语义层评审。

语义层判断（卖点是否完整、是否够格做钩子、是否中控旁白）由 AI Agent 读取本脚本输出后完成，
本脚本不做语义结论，只做可复现的机械扫描与打分。

用法:
  python3 scan_candidates.py transcript.json --config clip_config.json --out candidates.json
"""
import argparse
import json
import re
import sys


def hit_keywords(text: str, kws: list[str]) -> list[str]:
    return [k for k in kws if k and k in text]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("transcript")
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    tr = json.load(open(args.transcript, encoding="utf-8"))
    cfg = json.load(open(args.config, encoding="utf-8"))
    hs = cfg["highlight_scoring"]
    seg_cfg = cfg["segments"]

    hook_kw = hs.get("hook_keywords", [])
    sp_kw = hs.get("selling_point_keywords", [])
    ex_kw = hs.get("exclude_keywords", [])
    risk_kw = hs.get("risk_keywords", [])
    min_len = seg_cfg.get("min_seconds", 2.0)
    max_len = seg_cfg.get("max_seconds", 3.0)

    candidates = []
    for s in tr.get("segments", []):
        text = s["text"]
        dur = s["end"] - s["start"]
        hooks = hit_keywords(text, hook_kw)
        sps = hit_keywords(text, sp_kw)
        excluded = hit_keywords(text, ex_kw)
        risky = hit_keywords(text, risk_kw)

        # 机械分：价格钩子权重最高；纯互动引导词降权；风险词只标注不减分（语义层定夺）
        score = 0
        score += 3 * len(hooks)
        score += 1.5 * len(sps)
        score -= 2 * len(excluded)
        if min_len <= dur <= max_len + 0.5:
            score += 0.5

        role_hint = "anchor"
        if seg_cfg.get("drop_voiceover", True):
            # 中控常见话术特征（启发式，最终由语义层确认）：短促报数/上链接/库存口播
            if re.search(r"(上链接|改价|库存还有|拍下了吗|运营|中控|切链接|号链接)", text) and not sps:
                role_hint = "voiceover_suspected"
                score -= 2

        candidates.append({
            "start": s["start"],
            "end": s["end"],
            "duration": round(dur, 3),
            "text": text,
            "text_corrected": None,
            "hook_hits": hooks,
            "selling_point_hits": sps,
            "exclude_hits": excluded,
            "risk_hits": risky,
            "risk_flag": bool(risky),
            "keyword_score": round(score, 2),
            "role_hint": role_hint,
            "role_confirmed_by_ai": None,
            "ai_confidence": None,
            "ai_role": None,   # hook / selling_point / drop
            "ai_reason": None,
        })

    ranked = sorted(candidates, key=lambda x: x["keyword_score"], reverse=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(
            {
                "source": args.transcript,
                "config_used": {
                    "hook_keywords": hook_kw,
                    "selling_point_keywords": sp_kw,
                    "exclude_keywords": ex_kw,
                    "risk_keywords": risk_kw,
                },
                "instruction_for_ai": (
                    "逐条评审：1) role_confirmed_by_ai 填 anchor/voiceover；"
                    "2) ai_role 填 hook(前3秒价格/利益点钩子) / selling_point(讲款卖点) / drop；"
                    "3) ai_confidence 填 0~1；4) 过滤掉闲聊、互动引导、中控旁白；"
                    "5) 保证一个子切片只讲一个卖点，钩子段与讲款段最终总时长遵守成片结构约束；"
                    "6) risk_flag 为 true 的段：只要卖点完整且有营销价值，就标注 risk_flag 保留进候选（不要因含风险词静默过滤），确认节点由用户拍板；"
                    "7) 入选段必须做字幕勘误：商品名/面料名/价格数字/品牌系列名的同音错别字（如'岛民棉'->'海岛棉'）写回 text_corrected，渲染字幕以勘误文本为准。"
                ),
                "candidates_ranked": ranked,
            },
            f, ensure_ascii=False, indent=2,
        )
    print(f"OK: {len(ranked)} candidates -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
