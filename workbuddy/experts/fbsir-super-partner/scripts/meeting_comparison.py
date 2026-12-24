"""Keep each comparison field tied to the source that established its status."""
from decimal import Decimal
import re
import meeting_entities
import meeting_dates

ALIASES = {"规格": ("规格",), "人员配置": ("人员配置", "人员配备", "人员安排", "配员", "人手", "人员", "配置", "人数"), "时长": ("时长",)}
LABEL = {"unknown": "同异待核", "same": "已证一致", "different": "已证不同"}
UNCALIBRATED = r"(?:尚|还|仍)?(?:未(?:经)?|没(?:有)?)(?:校准|校对|核对|核实|比对|对齐)|待(?:校准|核对|核实|比对)|尚无可比基准"
UNKNOWN = r"(?:是否一致|是否相同|是否不同|有无差异|同异|相同|一致|不同)?(?:尚|仍|还)?(?:未知|不明|未确定|未证实|待确认|待核)"
DIFFERENT = r"不完全一致|不相同|不一致|不一样|不相等|各不相同|各异|相异|有(?:明确)?差异|存在差异|出现差异|有差别|有区别|不同|有别"
SAME = r"并无差异|没有差异|无差异|完全一致|无区别|无差别|一致|相同|一样|相等|同为"
RELATION = re.compile(f"(?P<unknown>{UNCALIBRATED}|{UNKNOWN})|(?P<different>{DIFFERENT})|(?P<same>{SAME})")
EITHER = re.compile(r"(?:不一致|不相同|不一样|不同|相同|一致|一样)\s*(?:或(?:者|是)?|还是|抑或|[／/])\s*(?:不一致|不相同|不一样|不同|相同|一致|一样)")
FRAGMENTS = re.compile(r"[。，；！？,;\n]|但是|不过|却|而(?!且)|但|且(?=[\u4e00-\u9fff]{2,16}(?:已|未|仍|尚|相同|不同|一致))")
UNCERTAIN = re.compile(r"是否|有无|能否|吗(?:[？?]|$)|可能|未必|假如|如果|若|即使|有待核|仍需核|没有证据|无证据|没有凭据|无凭据|缺乏凭据|不成立|缺乏证据|(?:不能|不得|不宜)(?:据此)?(?:说|判断|判定|断言|认定|确认|把)|无法(?:确认|判断)|不代表|不等于|并非已证|未证实|尚无依据")
NO_PROOF = re.compile(r"没有证据|无证据|没有凭据|无凭据|没有依据|无依据|未证实|尚未证实|无法确认|无法判断")
COMPARISON_CONTEXT = re.compile(r"两(?:组|地|家|厂|店|处|批)|双方|这两项|同异|相同|一致|不同|差异|校准|比对|口径|配置|人员|规格|批号|折扣|方法|规则|用量|含量|重量|时长|含金量|单价|收率|单位")
MEASURE = r"毫米|厘米|千克|公斤|克|分钟|小时|元|人|批|%"
PAIR = re.compile(r"([\u4e00-\u9fff]{2,20}?)(?:实测)?分别(?:为|是)\s*(\d+(?:\.\d+)?)\s*("+MEASURE+r")?\s*(?:和|与|、)\s*(\d+(?:\.\d+)?)\s*("+MEASURE+r")")
QUALIFIER = re.compile(r"(?:均|都|尚|仍|还|实际|确实|完全|已经|已证|已|经|现|本轮|本次|此前|原先|核验|核实|核对|确认|证实|查明|复核|实测|明确|为|是)+$")
INTRO = re.compile(r"(?:台账显示|原件注明|台账确认|记录确认|记录显示|确已查明|现修订为|经核对|材料明确|现确认|已核实|已确认|经复核|经核实|确认为|更正为|两(?:家|组|店|厂|地|处|批|边|套|个工位|条线)|双方|甲乙|本题|的)")
LIST = re.compile(r"以及|[、与和及]")
PAIRED = re.compile(r"(?:两者|二者|两项|这两项)(?:均|都|也|其实|确实)*$")
NEGATED_USE = re.compile(r"(?:不能|不可|不宜|不得|不应|不要|不)(?:再|直接|据此|把它|将其|继续)*(?:当成|当作|当|作|按|作为|视为|算作|看成|用作)(?:一个|是|彼此)?$")


def mentions(prefix, field):
    for alias in ALIASES.get(field, (field,)):
        if alias == "配置":
            # A shortened personnel label in a recap, e.g. “班次与配置”, may also be an unrelated equipment configuration.
            if re.search(r"(?:^|[、与和及：:，\s]|两组|两边|双方)配置", prefix):
                return True
        elif alias in prefix:
            return True
    return False


def fields(prefix):
    tail = prefix.strip().rstrip("：:").strip()
    tail = re.split(r"[：:；;（）()“”]", tail)[-1]
    result = {field for field in ALIASES if mentions(tail, field)}
    for item in LIST.split(tail):
        label = QUALIFIER.sub("", item.strip())
        label = re.sub(r"两(?:家|个)[\u4e00-\u9fff]{1,12}?(?:门店|工厂|仓库|公司|集团|实验室|厂|店|站)(?=[\u4e00-\u9fff]{2})","", label)
        label = INTRO.split(label)[-1].strip()
        label = re.sub(r"^(?:其中|对照|这项|其)|(?:是否|有无|能否)$", "", label)
        if any(mentions(label, field) for field in ALIASES):
            continue
        if (re.fullmatch(r"[\u4e00-\u9fff]{2,12}", label)
                and not re.search(r"批准|成交|联络|提请|说明|因此|不能|依据|判断|情况|校准|两者|两项|时间未|有无|哪项|哪些|哪家", label)):
            result.add(label)
    return result


def observations(text, known=None):
    recent = set()
    # Keep the disposition of a quoted or reported claim in the same clause.
    text = re.sub(r"[，,]\s*(?:但)?(?=(?:此说法|该说法|目前)?(?:没有证据|无证据|没有凭据|无凭据|未证实|尚无依据))", "", text)
    for part in FRAGMENTS.split(text):
        if not part.strip() or meeting_dates.ALTERNATIVE.search(part):
            continue
        # “规格一致或不同” lists possibilities without asserting either one for the last firm.
        part = EITHER.sub("同异", part)
        # In a ticket the relation can precede the field, as in “使用同一规格”.
        part=re.sub(r"(?:不能|不可|不应|不宜|不得|无法)(?:再|直接)?按(?:照)?同一(?:种)?规格(?=(?:去|直接)?(?:比|算))","无法直接",part)
        part=re.sub(r"(?:不是|并非|不是用|没有使用)同一(?:种)?规格","规格不同",part)
        part=re.sub(r"(?:同一(?:种)?规格|规格虽同)","规格相同",part)
        part=re.sub(r"(规格|人员配置|人数|时长)(?:已)?齐(?=[、与和及\s]|$)", r"\1一致", part)
        for pair in PAIR.finditer(part):
            if UNCERTAIN.search(part) or (pair[3] and pair[3] != pair[5]):
                continue
            names = fields(pair[1])
            if known is not None:
                names = {field for field in known if mentions(pair[1], field)}
            yield names, "same" if Decimal(pair[2]) == Decimal(pair[4]) else "different"
        end = 0
        named = set()
        for match in RELATION.finditer(part):
            prefix = part[end:match.start()]
            end = match.end()
            # Rejecting a comparison premise does not assert that premise. Keep
            # earlier factual predicates in the same sentence independently.
            if NEGATED_USE.search(prefix) and re.match(r"(?:的)?(?:条件|前提|口径|规格|标准|基准)", part[end:]):
                continue
            names = fields(prefix) if known is None else {field for field in known if mentions(prefix, field)}
            if match.lastgroup == "unknown" and re.match(r"(?:之)?前", part[match.end():]):
                continue
            if not names and PAIRED.search(prefix.strip()):
                names = recent if len(recent) == 2 else set()
            named.update(names)
            uncertain = UNCERTAIN.search(part)
            if uncertain and match.lastgroup != "unknown":
                if known is None and NO_PROOF.search(part):
                    yield names, "unknown"
            elif known is not None or match.lastgroup != "unknown" or COMPARISON_CONTEXT.search(part):
                yield names, match.lastgroup
        recent = named


def subjects(states):
    return {key.split("/", 1)[0] for key in states if "/" in key}


def evidence(text, previous=(), aliases=None):
    states = {}
    # A condition can precede the company name. Keep it from becoming a fact when splitting by owner.
    text = re.sub(r"(?:如果|假如|假设|要是|若是|倘若)[^。，,；;！？?\n]*", "", text)
    owners = meeting_entities.names(text, subjects(previous))
    for owner, body in meeting_entities.sections(text, owners, aliases):
        scope = owner + "/" if owner else ""
        for fields_seen, relation in observations(body):
            states.update({scope + field: relation for field in fields_seen})
        dates=meeting_dates.evidence(body,scope+meeting_dates.FIELD in previous)
        if dates:
            states[scope+meeting_dates.FIELD]=dates
        if owner:
            stated = meeting_entities.measurements(body)
            states.update({scope + field: relation for field, relation in stated.items()})
    return states


def from_records(records):
    states = {}
    for record in records:
        for field, status in record.items():
            states[field] = status if states.get(field, status) == status else "unknown"
    return states


ONLY_LEFT = re.compile(r"(?:只|仅)(?:差|余下?|剩(?:下)?|有待(?:核|查)|需(?:要)?(?:再)?(?:补查|核对|回查))")
REST_DONE = re.compile(r"(?:其余|其餘|其他|其它|别的)(?:的|各项|几项|项目|项|条件|字段|资料|材料|口径)*"
                       r"(?:也|都|全(?:部)?|均|已(?:经)?|已经|可算)*"
                       r"(?:齐(?:全)?[了备]?|核(?:实|清|对完)|查(?:清|完)|确定|确认|没问题|有数)")
PENDING_WORD = re.compile(r"还[要得需差]|仍[需待]|待[核查补]|未[明核查证]|没(?:有)?[查核]|要[去补查核]|需[要补查核]|回查|缺|除了?|只[差剩]")
NOT_ASSERTED = re.compile(r"如果|假如|假设|要是|不能说|不能断言|(?:并非|并不|不是|并不是|不等于|不是说|未必|难道|是不是|是否|还不能认定)\s*$")
COLLECTIVE = re.compile(r"(?:这|那|所选的?)?(?:两|三|各|每)[家厂店]|双方|两边")
FIELD_TERMS = {meeting_dates.FIELD: ("日期", "哪一天", "哪天", "同日", "是否跨日"),
               "时长": ("时长", "用时", "工时", "耗时")}
RECORD_QUESTION = re.compile(r"哪些|哪一?项|还[差缺]|还[要需].{0,5}[核查]|能[否不能]*[对比]|可比|说不准|没查清|待核|核对|对[照比]")
SUMMARY = re.compile(r"^(?:总的(?:看|来说)|总之|综上|合(?:在|起来)|整体|最后总结|总结|停在这里|最后收尾)")
BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.、])\s+")


def mentioned_owners(text, scope):
    return {name for name, _ in meeting_entities.sections(text, scope.get("names", ()), scope.get("aliases")) if name}


def mentions_field(text, field):
    return mentions(text, field) or any(term in text for term in FIELD_TERMS.get(field, ()))


def turn_focus(prompt, scope, states):
    """Use the user's current question to limit which claims it could exhaust."""
    names = scope.get("names", ())
    clauses = [part for part in re.split(r"[。！？?；;\n]", prompt) if part.strip()]
    question = next((part for part in reversed(clauses) if RECORD_QUESTION.search(part) or re.search(r"[只仅](?:看|问|核|说)", part)), "")
    qualifiers = re.findall(r"(?:只|仅|单)(?:追问|核对|比较|说|问|看|谈)([^，,。！？?；;]{1,42})", question)
    focus = mentioned_owners(qualifiers[-1] if qualifiers else question, scope)
    if not focus or COLLECTIVE.search(qualifiers[-1] if qualifiers else question):
        focus = set(names)
    fields = {key.split("/", 1)[1] for key in states if "/" in key}
    limited = sorted(field for field in fields if qualifiers and mentions_field(qualifiers[-1], field))
    return {**scope, "focus": sorted(focus), "focus_fields": limited}


def covered_items(listing, scope, expected, exceptions=False):
    covered = set()
    for piece in COLLECTIVE.split(listing):
        named = set()
        for owner, body in meeting_entities.sections(piece, scope["names"], scope.get("aliases")):
            if owner:
                named.add(owner)
                if re.fullmatch(r"\s*(?:、|和|与|及|以及|同)\s*", body):
                    continue
            known = re.search(r"(?:已经|已|都)(?:查清|核清|核定|核实|确认|对过|对完|齐全)", body)
            if not exceptions or not known or PENDING_WORD.search(body):
                covered.update((name, field) for name, field in expected if (not named or name in named)
                               and mentions_field(body, field))
            named.clear()
    return covered


SUFFICIENT = re.compile(r"(?:只差|只剩|只需(?:再)?核|只要核(?:清|对)?)(.{0,22}?)(?:就|便|即可|就足以)(?:能|可以)?(?:判断|确定|认定|看出|比较).{0,18}(?:同口径|可比|效率|口径一致)")
EXCLUSIVE_BARRIER = re.compile(r"(?:唯一|最后)(?:的)?(?:一(?:个|项|处))?(?:关键项|障碍|待核项|未决项|缺口|门槛|必须核实的条件)")
NARROW_PRIORITY = re.compile(r"唯一(?:能|可|要)?(?:优先|先做)|(?:今天|本周|这次安排).{0,12}唯一|只(?:就|谈|看).{0,7}(?:这项|人员安排|排班安排)")
OTHER_PENDING = {"班次日期": r"日期|哪天", "用时": r"用时|时长", "是否跨日": r"跨日|跨天",
                 "人员配置": r"人数|人员|配置|人手", "产量": r"产量|产出", "规格": r"规格"}

PRIOR_ITEMS = re.compile(r"(?:上面|前面|上述|刚说的|前述|这|那)(?:的)?(?:[一二两三四五六七八九十\d几]个?|些|几个|各)?(?:项|件(?:事)?|个结果|点)")
SETTLED_COMPARISON = re.compile(r"(?:比较|对比|可比)(?:的)?(?:口径|基础|条件|标准).{0,10}(?:就能|便能|可以|就可|即可|就会|就算|便可|能)(?:定下来|定下|确定|明确|认定|定了|齐了)|(?:就能|便能|即可|就可以|足以)(?:定下|确定|敲定|明确)(?:两家|各自|双方|整体)?(?:的)?(?:比较|对比|可比)(?:的)?(?:口径|条件|标准)")
OBTAINED = re.compile(r"(?:一有|有了?|拿到|拿齐|出来|补齐|查清|核(?:实|对|准|清)|确认|查明|齐了|出齐)")
OPEN_JUDGMENT = re.compile(r"不能(?:说|保证|认定|断言|据此)|未必|不一定|难以|还不能|并不能|不能确定|是否(?:就)?能|能不能|不能因此|仍[要需待]|还[要需得]|不等于|没有依据|没有证据")


def named_conditions(text,scope,expected):
    """Bind a priority list to the owner of each item before evaluating its conclusion."""
    covered=set()
    for owner,body in meeting_entities.sections(text,scope["names"],scope.get("aliases")):
        for firm,field in expected:
            pattern=OTHER_PENDING.get(field,field)
            if (owner is None or not owner or owner==firm) and re.search(pattern,body):
                covered.add((firm,field))
    return covered


def promised_comparison(text,states,scope):
    if not SETTLED_COMPARISON.search(text):
        return ""
    focus=set(scope.get("focus") or scope["names"])
    expected={(key.split("/",1)[0],key.split("/",1)[1]) for key,status in states.items()
              if status=="unknown" and "/" in key and key.split("/",1)[0] in focus}
    for firm,fields in scope.get("shift_timing",{}).items():
        if firm in focus:
            expected.update((firm,field) for field,shifts in fields.items()
                            if len(shifts)<2 and states.get(firm+"/"+field,"unknown")=="unknown")
    limited=set(scope.get("focus_fields") or ())
    if limited:
        expected={(firm,field) for firm,field in expected if field in limited or field=="用时" and "时长" in limited}
    last=""
    prose=re.sub(r"“[^”]*”|「[^」]*」|『[^』]*』|\"[^\"\n]*\"","",text)
    for found in re.finditer(r"([^。；;！？!?\n]+)([。；;！？!?\n]|$)",prose):
        line=found[1].strip()
        decision=SETTLED_COMPARISON.search(line)
        if decision and found[2] not in ("?","？") and not OPEN_JUDGMENT.search(line):
            premise=line[:decision.start()]
            pointer=PRIOR_ITEMS.search(premise)
            if pointer and OBTAINED.search(premise):
                listed=last+"，"+premise[:pointer.start()]
                covered=named_conditions(listed,scope,expected)
                selected=mentioned_owners(line[pointer.end():],scope)
                owners=focus if COLLECTIVE.search(premise) or "各自" in line else selected or mentioned_owners(listed,scope) or focus
                missing=sorted((owner,field) for owner,field in expected-covered if owner in owners)
                if missing:
                    return "可保留先核的顺序。"+ "、".join(owner+"的"+field for owner,field in missing)+"仍待核；先列的项目有了结果，只能确认相应项目。"
        if line:
            last=line
    return ""


def sufficiency_issue(text, states, scope):
    if not (SUFFICIENT.search(text) or EXCLUSIVE_BARRIER.search(text)) or not scope.get("names"):
        return ""
    remaining = {name: set() for name in scope["names"]}
    for name, body in meeting_entities.sections(text, set(remaining), scope.get("aliases")):
        if not name:
            continue
        for line in re.split(r"[。；;！？?\n]", body):
            if (PENDING_WORD.search(line) or re.search(r"待查|没写|没给|未给|都没查实|未记录", line)) and not (SUFFICIENT.search(line) or EXCLUSIVE_BARRIER.search(line)):
                for field, pattern in OTHER_PENDING.items():
                    if re.search(pattern, line) and states.get(name + "/" + field, "unknown") == "unknown":
                        remaining[name].add(field)
    for name, body in meeting_entities.sections(text, set(remaining), scope.get("aliases")):
        if not name:
            continue
        for sentence in re.split(r"[。；;！？?\n]", body):
            claim = SUFFICIENT.search(sentence)
            barrier = EXCLUSIVE_BARRIER.search(sentence)
            marker = claim or barrier
            if not marker or NOT_ASSERTED.search(sentence[:marker.start()]) or NARROW_PRIORITY.search(sentence):
                continue
            if barrier and re.search(r"不是|并非|算不上|不能说是|未必是|谈不上",sentence[max(0,barrier.start()-10):barrier.start()]):
                continue
            subject = claim[1] if claim else sentence[:barrier.start()].split("——")[0]
            named = {field for field,pattern in OTHER_PENDING.items() if re.search(pattern,subject)}
            if claim and not named and re.search(r"这(?:一)?项|它|此项", claim[1]):
                before = sentence[:claim.start()].split("——")[0]
                named = {field for field,pattern in OTHER_PENDING.items() if re.search(pattern,before)}
            missing = remaining[name] - named
            if missing:
                return name + "的" + "、".join(sorted(missing)) + "在这份答复里也还待核。可以建议先查一项；整体能否比较要按其余条件分别判断。"
    return ""


def remaining_issue(text, states, scope):
    """Check only claims to have named *all* remaining gaps in the selected work orders."""
    if not scope or len(scope.get("names", ())) < 2:
        return ""
    issue = promised_comparison(text, states, scope) or sufficiency_issue(text, states, scope)
    if issue:
        return issue
    focus = set(scope.get("focus", scope["names"]))
    fields = scope.get("focus_fields")
    pending = {(owner, field) for key, status in states.items() if status == "unknown" and "/" in key
               for owner, field in [key.split("/", 1)] if owner in focus and (not fields or field in fields)}
    if not pending:
        return ""

    heading_owner = set()
    lines = text.splitlines()
    for index, line in enumerate(lines):
        clean = line.strip(" *#\t")
        if SUMMARY.search(clean) or (index and not lines[index - 1].strip() and not BULLET.match(line)):
            heading_owner = set()
        heading = re.match(r"^\s*(?:#{1,6}\s+([^。！？]+)$|\*\*([^*]+)\*\*)", line)
        if heading and (line.lstrip().startswith("#") or not line[heading.end():].strip() or line[heading.end():].lstrip().startswith(("：", ":"))):
            heading_owner = mentioned_owners(heading[1] or heading[2], scope)
        prior = ""
        for sentence in re.findall(r"[^。！？?]+[。！？?]?", clean):
            marks = sorted([*ONLY_LEFT.finditer(sentence), *REST_DONE.finditer(sentence)], key=lambda m: m.start())
            listed_owners = None
            for mark in marks:
                before, after = sentence[:mark.start()], sentence[mark.end():]
                if (sentence.endswith(("？", "?")) or NOT_ASSERTED.search(before)
                        or re.search(r"第[一二三\d]+步|(?:建议先|优先|下一步|这一步|先做).{0,8}$", before)):
                    continue
                if mark.re is ONLY_LEFT and not (PENDING_WORD.search(after) or
                        any(mentions_field(after, f) for _, f in pending) or
                        re.match(r"\s*(?:[：:]|[一二两三几\d]+(?:项|处)|这(?:些|项)|那(?:些|项)|下面)", after)):
                    continue
                # A subject before “只差” can limit that claim. A subject in its list is an item.
                owners = heading_owner or focus
                if COLLECTIVE.search(before) or COLLECTIVE.search(after):
                    owners = focus
                if mark.re is ONLY_LEFT:
                    lead = re.split(r"[：:]", before)[-1]
                    named = mentioned_owners(lead, scope)
                    if named and not COLLECTIVE.search(lead) and not PENDING_WORD.search(lead):
                        owners = named
                    listed_owners = owners
                    listing = after
                else:
                    # “白砾的日期还要查，其余都齐了” does not narrow the scope to 白砾.
                    if listed_owners is not None:
                        continue  # the very same list was checked by “只差”
                    if ONLY_LEFT.search(after):
                        continue  # the exception list follows this claim
                    listing = before if PENDING_WORD.search(before) else ""
                    preceding = prior or (lines[index - 1] if index and not BULLET.match(lines[index - 1]) else "")
                    if not listing and PENDING_WORD.search(preceding):
                        listing = preceding
                if not listing.strip(" ：:。；;") or listing.rstrip("。").endswith(("：", ":")):
                    direction = 1 if mark.re is ONLY_LEFT else -1
                    i = index + direction
                    bullets = []
                    while 0 <= i < len(lines) and BULLET.match(lines[i]):
                        if direction == 1 or PENDING_WORD.search(lines[i]):
                            bullets.append(lines[i])
                        i += direction
                    listing += "\n" + "\n".join(bullets[::direction])
                expected = {(owner, field) for owner, field in pending if owner in owners}
                if not expected:
                    continue
                missing = expected - covered_items(listing, scope, expected, exceptions=mark.re is REST_DONE)
                if missing:
                    return "所选工单里，" + "、".join(name + "的" + field for name, field in sorted(missing)) + "也还要核对。请在收尾写全其所指范围的待核项，或只说建议先查哪一项。"
            prior = sentence
    return ""


def validate(text, states, scope=None):
    scope = scope or {}
    if len(scope.get("names",()))==2 and scope.get("cross_spec") not in (None,"按原型号核对"):
        if any(claim!=scope["cross_spec"] for claim in meeting_entities.cross_spec_claims(text)):
            raise ValueError("各家的工单说明各自两条记录的规格。两厂之间有没有共同型号，按原件中明确的跨厂对照或型号判断。")
    issue = meeting_entities.count_claim_issue(text, scope)
    if issue:
        raise ValueError(issue + scope_answer(states, scope, scope.get("focus")))
    if meeting_entities.wrong_total(text, scope) or meeting_entities.wrong_record_count(text, scope):
        raise ValueError(scope_answer(states, scope))
    missing = remaining_issue(text, states, scope)
    if missing:
        raise ValueError(missing)
    owners = subjects(states)
    plain = {k:v for k,v in states.items() if "/" not in k}
    for owner, body in meeting_entities.sections(text, owners, scope.get("aliases")):
        subset = dict(plain)
        if owner:
            subset.update({k.split("/", 1)[1]:v for k,v in states.items() if k.startswith(owner + "/")})
        if owners and not owner and re.search(r"各(?:厂|家|店)|两(?:厂|家|店).{0,16}(?:均|都|一律|全部)", body):
            scoped = {key for key in states if "/" in key}
            shared = list(observations(body, {key.split("/",1)[1] for key in scoped}))
            if meeting_dates.SHIFT_PAIR.search(body):
                shared.extend(({meeting_dates.FIELD}, relation) for relation in meeting_dates.relations(body))
            for found, claim in shared:
                for key in sorted(scoped):
                    name, field = key.split("/", 1)
                    if field in found and states[key] != claim:
                        raise ValueError("两份原件须分别核对。"+name+"的"+field+"目前"+LABEL[states[key]]+"。")
        checks = list(observations(body, subset))
        if meeting_dates.FIELD in subset:
            checks.extend(({meeting_dates.FIELD},relation) for relation in meeting_dates.relations(body))
        if owner:
            checks.extend(({field}, status) for field, status in meeting_entities.measurements(body).items() if field in subset)
        for fields_seen, claim in checks:
            for field in sorted(fields_seen):
                if subset[field] != claim:
                    who = owner + "的" if owner else ""
                    raise ValueError("请按本题原件分别写各项比较依据。"+who+field+"目前"+LABEL[subset[field]]+"。")


def scope_answer(states, scope, focus=None):
    owners = focus or scope["names"]
    if set(owners) == set(scope["names"]):
        sentences = ["本次选中的工单来自" + "、".join(owners) + "，共" + str(len(owners)) + "家。"]
    else:
        sentences = ["这轮问到" + "、".join(owners) + "的工单。"]
    for name in owners:
        facts = [field.split("/", 1)[1] + LABEL[status] for field, status in sorted(states.items())
                 if field.startswith(name + "/")]
        if facts:
            sentences.append(name + "的" + "，".join(facts) + "。")
        counts = scope.get("counts", {}).get(name, {})
        figures = []
        for unit, values in sorted(counts.items()):
            if len(values) == 1:
                measure = "个" if unit == "班次" else "条" if unit.endswith("记录") else "张"
                figures.append(str(values[0]) + measure + unit)
        if figures:
            sentences.append(name + "的原件写了" + "、".join(figures) + "。")
    return "".join(sentences)


def guidance(states, scope=None):
    if scope:
        return " 读完所选工单后，按本人这轮问到的范围回答哪些能比、哪些要核。建议先查的项目只解决对应问题。说这些项目足以定比较口径前，逐家对照其余仍待核的条件。每个数量只属于原件写到的那家和那种记录；班次和单据分别列数，同类数量均有依据时可以比较。" + scope_answer(states, scope, scope.get("focus")) + "建议先核某一项时可以直接说。若要概括全部缺口，逐家带上原件仍未查实的项。"
    return " 本题比较依据为"+"、".join(field.replace("/", "的")+LABEL[state] for field, state in sorted(states.items()))+"。只把有凭据的差额写成已知。" if states else ""
