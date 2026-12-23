import json, io
p = ".workflow/scout_handoff.json"
d = json.load(open(p, encoding="utf-8"))
core = [x for x in d["core_literature"] if x.get("source_quality") in ("A","B")]
supp = [x for x in d["core_literature"] if x.get("source_quality") not in ("A","B")]
d["core_literature"] = core
d["supplementary_literature"] = supp
d["note_supplementary"] = "C/grey 级（预印本）仅作背景线索与最新进展提示，不支撑核心判断"
json.dump(d, open(p,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print(len(core), len(supp))
