#!/usr/bin/env python3
"""在渲染前校验锁定字段与来源结构，不替代医学原文核验。"""
import argparse, datetime, json, re
from urllib.parse import urlsplit

def validate(content, profile, locked=None):
    errors, warnings = [], []
    if content.get("type", "news") not in ("news","research","education","greeting","card"): errors.append("未知物料类型")
    if content.get("gen_date"):
        try: datetime.date.fromisoformat(content["gen_date"])
        except (ValueError,TypeError): errors.append("生成日期须为ISO日期")
    if profile.get("brandColor") and not re.fullmatch(r"#[0-9A-Fa-f]{6}", profile["brandColor"]): errors.append("品牌色须为6位十六进制")
    for path, expected in (locked or {}).items():
        parts=path.split("."); obj={"content":content,"profile":profile}
        for part in parts:
            obj=obj.get(part) if isinstance(obj,dict) else None
        if obj != expected: errors.append("已给锁定字段改变："+path)
    items=[i for s in content.get("sections",[]) for i in s.get("items",[])] if content.get("sections") else content.get("items",[])
    for i, item in enumerate(items,1):
        if content.get("type", "news") in ("news","research","education"):
            if not item.get("src") or not item.get("source_locator"): errors.append(f"条目{i}缺来源标题或定位")
            if not item.get("source_url") and item.get("source_kind")!="attachment": errors.append(f"条目{i}须提供已核URL或明确source_kind=attachment")
        if item.get("source_url"):
            try:
                u=urlsplit(item["source_url"])
                if u.scheme not in ("https","http") or not u.hostname or u.username or u.password or any(ord(c)<32 for c in item["source_url"]): raise ValueError()
            except (ValueError,TypeError): errors.append(f"条目{i}来源URL无效")
        if item.get("source_kind")=="attachment" and not item.get("src"): errors.append(f"条目{i}附件身份缺失")
    warnings.append("结构校验不证明数据正确或URL已真实访问；须核所引用原文与本次采用资料")
    return {"ok":not errors,"errors":errors,"warnings":warnings}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--content",required=True);p.add_argument("--profile",required=True);p.add_argument("--locked");a=p.parse_args()
    read=lambda path:json.load(open(path,encoding="utf-8"))
    r=validate(read(a.content),read(a.profile),read(a.locked) if a.locked else None);print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(0 if r["ok"] else 1)
