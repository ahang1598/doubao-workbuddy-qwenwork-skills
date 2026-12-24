#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""english-essay-review v1.0：英语作文可复算批改 + 渐进升格引擎
命令: scorecard(输出评分框架) / framework(100分制) / upgrade(升格要点) / search(引用方法库)
评分依据来自本包内置「英语学科学习方法速查」真实数据(初中/高中英语方法库)。
"""
import gzip, json, os, sys

REF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "references")

def _load_method_lib():
    lib = []
    for fn in os.listdir(REF):
        if fn.endswith(".json.gz"):
            with gzip.open(os.path.join(REF, fn), "rt", encoding="utf-8") as fh:
                try:
                    d = json.load(fh)
                except Exception:
                    continue
            for m in d.get("modules", []):
                mod = m.get("module", "")
                for meth in m.get("methods", []):
                    lib.append({"subject": d.get("subject", ""), "module": mod,
                                "name": meth.get("name", ""), "steps": meth.get("steps", []),
                                "tips": meth.get("tips", [])})
    return lib

_WRITING_KW = ["写作", "作文", "英语写作", "书面表达", "完形", "词汇", "语法", "衔接", "句型"]

def _writing_methods():
    lib = _load_method_lib()
    return [m for m in lib if any(k in (m["module"] + m["name"]) for k in _WRITING_KW)]

# 英语100分制框架（中高考英语作文口径，可配用户指定满分；小学/初中难度分级见评分）
_DIM = [
    {"key": "content", "name": "Content 内容", "full": 30, "desc": "要点齐全、切题、内容完整、逻辑连贯",
     "kw": ["内容", "要点", "切题", "完整", "写作"]},
    {"key": "language", "name": "Language 语言", "full": 30, "desc": "语法、时态、语态、单复数、用词地道、无中式英语",
     "kw": ["语法", "时态", "语态", "单复数", "用词", "句型", "词汇"]},
    {"key": "structure", "name": "Structure 结构", "full": 20, "desc": "段落层次、衔接过渡、开头结尾、行文组织",
     "kw": ["结构", "衔接", "过渡", "段落", "组织", "层次"]},
    {"key": "mechanics", "name": "Mechanics 规范", "full": 20, "desc": "拼写、标点、大小写、格式、卷面（硬性扣分先算）",
     "kw": ["拼写", "标点", "大小写", "格式", "卷面", "规范"]},
]

def scorecard(stage):
    methods = _writing_methods()
    dims = []
    for d in _DIM:
        rules = []
        for m in methods:
            t = m["module"] + m["name"]
            if any(k in t for k in d["kw"]):
                rules.append({"method": m["name"], "source": m["subject"] + "/" + m["module"],
                              "steps": m["steps"], "tips": m["tips"]})
        div = 2 if stage == "小学" else 1
        dims.append({"dimension": d["name"], "full": d["full"] // div, "desc": d["desc"],
                     "rubric_rules": rules[:6]})
    total = 100 if stage != "小学" else 50
    return {"subject": "英语(作文)", "stage": stage or "默认", "total_full": total,
            "note": "可复算：Content30/Language30/Structure20/Mechanics20；硬性扣分(拼写-0.5/处上限5、时态语态单复数-1/处、字数不足)先算，给区间不给点数，每项附原文证据。",
            "dimensions": dims}

def framework():
    return scorecard(None)

def search(keyword, limit=8):
    kw = keyword or ""
    methods = _writing_methods()
    hit = [m for m in methods if kw.lower() in (m["module"] + m["name"] + " ".join(m["steps"])).lower()]
    return {"keyword": kw, "count": min(len(hit), limit),
            "methods": [{"name": m["name"], "module": m["module"], "steps": m["steps"], "tips": m["tips"]}
                        for m in hit[:limit]]}

def upgrade():
    return {
        "principle": "渐进式升格：只动最拉分的2-3处、保留学生原表达风格、改到下一档，做原文→升格句子级/段落级对照。",
        "steps": ["先定位最拉分维度(通常Language或Structure)", "挑最具代表性的一句/一段",
                  "说明改了三件事(如时态修正/衔接补入/地道替换)", "给出2-3条可套用的高级句型/衔接词 + 2-3个再写方向"],
        "rules": ["一次最多3条必改(P0), 其余P1/P2", "拼写/时态等硬性错误先生成，避免中式英语",
                  "分数估算，以当地官方评分标准为准；不替学生写整篇"],
    }

def _print(o):
    print(json.dumps(o, ensure_ascii=False, indent=1))

def main():
    import argparse
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("scorecard"); p.add_argument("--stage")
    sub.add_parser("framework")
    p = sub.add_parser("search"); p.add_argument("--keyword"); p.add_argument("--limit", type=int)
    sub.add_parser("upgrade")
    a = ap.parse_args()
    if a.cmd == "scorecard": _print(scorecard(a.stage))
    elif a.cmd == "framework": _print(framework())
    elif a.cmd == "search": _print(search(a.keyword, a.limit or 8))
    elif a.cmd == "upgrade": _print(upgrade())
    else: _print({"error": "未知命令", "help": "scorecard/framework/search/upgrade"})

if __name__ == "__main__":
    main()
