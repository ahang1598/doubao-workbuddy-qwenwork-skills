#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AIGC 标识建议与 AI 味反向打分。口径 2026-09（《微短剧发展管理办法》第三十四条）。"""
import argparse, json

DISCLOSURE = {
    "full_ai": "本作品由人工智能技术生成",
    "partial_ai": "本作品部分画面由人工智能技术生成",
    "voice_ai": "本作品配音由人工智能语音合成技术生成",
    "adapt": "本作品改编自 XXX，画面由人工智能技术生成",
}


def main():
    p = argparse.ArgumentParser(description="AIGC 标识建议与 AI 味反向打分")
    p.add_argument("--mode", choices=sorted(DISCLOSURE), default="partial_ai")
    p.add_argument("--text", help="待检文本（可选，用于 AI 味反向打分）")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    label = {
        "位置": "每集片头右下角（第 0:01-0:04）",
        "话术": DISCLOSURE[a.mode],
        "规格": "字号不低于正文字幕的 70%；白色 + 30% 黑底半透明底衬；停留 >=3 秒",
        "署名建议": "末集片尾：编剧 XXX（依《办法》第二十七条）",
        "备注": "以平台当月最新要求为准；如平台另有模板，从其规定。",
    }
    flavor = None
    if a.text:
        vagues = ["总之", "综上", "与此同时", "毫无疑问", "毋庸置疑", "不言而喻"]
        hits = [w for w in vagues if w in a.text]
        flavor = {"vague_markers": hits, "score": max(0, 100 - 15 * len(hits))}
    out = {"label": label, "ai_flavor": flavor, "legal_basis": "《微短剧发展管理办法》第三十四条（AIGC 标识）/ 第二十七条（编剧署名）"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print("# AIGC 标识方案")
    for k, v in label.items():
        print(f"  {k}：{v}")
    if flavor:
        print(f"\nAI 味反向打分：{flavor['score']}" + (f"（空话标记：{', '.join(flavor['vague_markers'])}）" if flavor["vague_markers"] else ""))
    print("\n依据：" + out["legal_basis"])


if __name__ == "__main__":
    main()
