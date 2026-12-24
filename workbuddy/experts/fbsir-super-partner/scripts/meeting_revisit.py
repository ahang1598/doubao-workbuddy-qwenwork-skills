"""Bind a meeting option's printed review schedule to what the participants actually agreed."""
import re
from meeting_context import discussion_terms


REVIEW = r"(?:再议|重议|复议|重新讨论|再讨论|再次讨论)"
FIELD = re.compile(REVIEW + r"(?:的)?(?:触发(?:条件|点)?|条件|时间|时点|安排|门槛)\s*[：:]|何时" + REVIEW + r"\s*[：:]")
OPTION = re.compile(r"(?:选项|选择|方案)\s*([一二三四五六七八九十1-9])(?:[：:、，,·]|(?=[。；;\s]|在|要|须|约|等|时|的))")
NAMED = re.compile(r"(?:若选|如果选|选择|采用)(?:择)?[“「]([^”」\n]{1,36})[”」]")
CHOICE_NAME = re.compile(r"^\s*([^，,。；;：:\n]{1,24})")
SUGGESTION = re.compile(r"建议|可考虑|可以考虑|可在会上|可由会上|请会上定|会上商定|会上再定|由会上(?:约定|决定)|会上(?:可|再)(?:约定|商定)|尚待商定|待定|未定|供讨论|不妨|我宁愿|我倾向")
AGREEMENT = re.compile(r"已约定|已经约好|会上约定|会议约定|双方约定|明确约定|约好了|已定|规定|明确要求|定为|必须|须先|才能|才可|方可|(?:到|齐|清|完|后|时|再)[，, ]*" + REVIEW)
REVOKED = re.compile(r"取消|撤回|作废|不再要求|不再以|没有约定|没(?:有)?定|不设")
QUOTED = re.compile(r"“[^”\n]*”|「[^」\n]*」|『[^』\n]*』|\"[^\"\n]*\"")
OPEN = "何时再议，可由会上商定"


def option_at(text, prior=()):
    keys=prior
    for number in OPTION.finditer(text):
        key=number[1].translate(str.maketrans("一二三四五六七八九", "123456789"))
        name=CHOICE_NAME.match(text[number.end():]) if number[0].endswith(("：",":")) else None
        keys=(key, name[1].strip()) if name else (key,)
    for name in NAMED.finditer(text):
        keys=(name[1],)
    return keys


def collect(data, text):
    by_option=dict(data.get("再议原约", {}))
    option=()
    for item in re.split(r"[。；;！!\n]",text):
        option=option_at(item,option)
        if not re.search(REVIEW,item) or re.search(r"[？?]|是否|能否|要不要",item):
            continue
        if QUOTED.search(item) and re.search(r"说法|误写|原话不对|不是约定",item):
            continue
        key=option[0] if option else ""
        if REVOKED.search(item):
            by_option[key]=[]
        elif not SUGGESTION.search(item) and (FIELD.search(item) or AGREEMENT.search(item)):
            # Retain the wording, including “或” versus “并且”, and its option.
            clause=OPTION.sub("",item,count=1).strip(" ：:，,")
            if clause and clause not in by_option.get(key,[]):
                by_option[key]=[*by_option.get(key,[]),clause]
    if by_option:
        data["再议原约"]=by_option


def ground(text, data, keep=(), option=()):
    if not FIELD.search(text):
        return text
    protected=[m.span() for m in QUOTED.finditer(text)]
    agreed=data.get("再议原约",{})
    changes=[]
    for field in FIELD.finditer(text):
        end=field.end()+re.match(r"[^。；;！？?\n]*",text[field.end():]).end()
        # End at the next named field when the author laid two options on one line.
        rest=text[field.end():end]
        next_field=re.search(r"[，,]\s*(?=(?:选择|选项|方案)[一二三四五六七八九十1-9]|(?:顾虑|理由|谁来拍板)[：:])",rest)
        if next_field:
            end=field.end()+next_field.start()
        value=text[field.end():end].strip()
        before=re.split(r"[。，,；;：:！？?\n]",text[:field.start()])[-1]
        original=text[field.start():end]
        if (not value or any(a<=field.start()<b for a,b in protected)
                or any(p and (p in original or original in p) for p in keep)
                or SUGGESTION.search(before+value) or REVOKED.search(before+value)):
            continue
        keys=option_at(text[:field.start()],option)
        if not any(agreed) and discussion_terms(value):
            # Explicit clauses such as “签单后再提” already go through the normal
            # source-specific approval check. This pass also covers the heading alone.
            continue
        local=next((agreed[k] for k in keys if k in agreed),agreed.get("",[]))
        if any((FIELD.split(statement, maxsplit=1)[-1] if FIELD.search(statement) else statement).strip()==value
               for statement in local):
            continue
        replacement="。".join(local) if local else OPEN
        if original!=replacement:
            changes.append((field.start(),end,replacement))
    for start,end,replacement in reversed(changes):
        text=text[:start]+replacement+text[end:]
    return text
