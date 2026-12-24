#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""chinese-essay-review v1.0：语文作文可复算批改 + 渐进升格引擎
命令: scorecard(输出评分框架) / framework(60分制分项) / upgrade(升格要点) / search(引用方法库)
评分依据来自本包内置「语文学科学习方法速查」真实数据(初中/高中语文方法库)。
"""
import gzip, json, os, re, sys

REF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "references")

def _load_method_lib():
    """加载语言方法库中与写作/作文相关的方法，作为评分与升格依据"""
    lib = []
    for fn in os.listdir(REF):
        if fn.endswith(".json.gz"):
            fp = os.path.join(REF, fn)
            with gzip.open(fp, "rt", encoding="utf-8") as fh:
                try:
                    d = json.load(fh)
                except Exception:
                    continue
            src = os.path.basename(REF)
            for m in d.get("modules", []):
                mod = m.get("module", "")
                for meth in m.get("methods", []):
                    lib.append({"subject": d.get("subject", ""), "module": mod,
                                "name": meth.get("name", ""), "steps": meth.get("steps", []),
                                "tips": meth.get("tips", [])})
    return lib

_WRITING_KW = ["作文", "写作", "审题", "立意", "素材", "开头", "结尾", "结构", "表达", "语言", "记叙文", "议论文", "演讲稿"]

def _writing_methods():
    lib = _load_method_lib()
    return [m for m in lib if any(k in (m["module"] + m["name"]) for k in _WRITING_KW)]

# 60分制框架（中高考作文口径，小学30分制兼容见 scorecard stage）
_DIM = [
    {"key": "content", "name": "内容", "full": 30, "desc": "切题、立意、中心、选材、详略、情感真实",
     "kw": ["切题", "立意", "中心", "选材", "详略", "情感", "材料"]},
    {"key": "structure", "name": "结构", "full": 15, "desc": "层次、条理、过渡、首尾呼应、谋篇布局",
     "kw": ["结构", "层次", "过渡", "首尾", "布局", "条理"]},
    {"key": "language", "name": "语言", "full": 15, "desc": "辞藻、句式、表达、修辞、错别字病句、卷面",
     "kw": ["语言", "辞藻", "句式", "表达", "修辞", "错别字", "卷面", "病句"]},
]

def scorecard(stage):
    """输出评分框架与依据（评分不凭感觉，每维给出方法库依据）"""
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
    return {"subject": "语文(作文)", "stage": stage or "非小学", "total_full": 60 if stage != "小学" else 30,
            "note": "可复算分项评分：每维给区间而非点数，每项附原文证据；硬性扣分(错别字/卷面/字数)先算。",
            "dimensions": dims}

def framework():
    return scorecard(None)

def search(keyword, limit=8):
    """搜索可用于批改/升格指导的写作方法"""
    kw = keyword or ""
    methods = _writing_methods()
    hit = [m for m in methods if kw.lower() in (m["module"] + m["name"] + " ".join(m["steps"])).lower()]
    return {"keyword": kw, "count": min(len(hit), limit),
            "methods": [{"name": m["name"], "module": m["module"], "steps": m["steps"], "tips": m["tips"]}
                        for m in hit[:limit]]}

def upgrade():
    """渐进式升格要点：只动最拉分的2-3处，升到下一档，保留原作文风"""
    return {
        "principle": "渐进式升格：只动最拉分的2-3处、改到下一档、保留原作文风，做原文→升格段落级对照。",
        "steps": ["先定位最拉分维度(通常语言或结构)", "挑最具代表性的一段", "说明改了三件事",
                  "给出2-3条可直接套用的素材 + 2-3个再写方向"],
        "rules": ["一次最多3条必改(P0), 其余给P1/P2", "分数估算，以当地官方考试说明为准",
                  "不替学生写整篇，只做段落级示范与改写思路"],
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
