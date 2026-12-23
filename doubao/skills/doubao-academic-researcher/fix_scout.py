import json, io
p = r".workflow/scout_handoff.json"
d = json.load(open(p, encoding="utf-8"))
core = [x for x in d["core_literature"] if x["source_quality"] in ("A","B") and x["authority_signal"] != "not_established"]
sup  = [x for x in d["core_literature"] if x not in core]
d["core_literature"] = core
d["supporting_literature"] = sup
d["literature_count"] = len(core)
json.dump(d, open(p,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print(len(core), len(sup))
