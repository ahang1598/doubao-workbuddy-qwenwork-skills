"""Keep a buyer's correction in the current task and print an explicitly requested short report."""
import re

import meeting_sales as sales

PAPER_KIND = re.compile(
    r"(?P<label>(?:(?:今天|昨天|昨晚|上午|下午|先前|早上|刚才))?(?:这|那|手上这|手里那)(?:一)?(?:张|份)(?:单子|单据|纸|单)?)(?:实际|其实|原来)?(?:只是|是|才是)"
    r"(?:一张|一份)?(?P<kind>报价单?|询价单?|意向书|意向单|合同草稿|正式合同|订单确认书)"
)
UNDO = re.compile(r"(?:撤回|收回|取消|作废)[^，,。；;！？?\n]{0,24}?(?:更正|纠正|改口|改动)|(?:更正|改口)(?:我)?(?:收回|撤回|取消|作废)")
DENY_UNDO = re.compile(r"(?:不(?:要|用|能|会|想|打算)?|没(?:有)?|别|不要替我|不必|无需)(?:再|先)?$")
BRIEF = re.compile(r"(?:各|每(?:笔|位|家|个)(?:订单|客户|买家)?|一人|一笔)(?:只|给我|帮我)?(?:留|写|说|念|讲|出|用|列|给)?(?:一|1)句")
RETRY = re.compile(r"(?:再|重新|重做|重办|重排|重试|接着|继续|刚才).{0,17}(?:会议稿|晨会稿|一页|打印|出件|PDF|Word)",re.I)

def scopes_in(text):
    buyers=[];orders=[]
    for ref in sales.REFERENCE.finditer(text):
        values=buyers if ref["buyer"] else orders
        name=sales.buyer_name(ref[0]) if ref["buyer"] else sales.order_name(ref)
        if name not in values:
            values.append(name)
    return buyers,orders

def retraction(text):
    for match in UNDO.finditer(text):
        clause=re.split(r"[，,。；;！？?\n]",text[:match.start()])[-1]
        after=text[match.end():]
        if DENY_UNDO.search(clause) or re.search(r"如果|要是|假设|是否|能否|并不是说|有人建议",clause) or re.match(r"(?:了吗|吗|么|[？?])",after):
            continue
        return match
    return None

def update(data,text):
    previous=data.get("销售最近更正",{})
    undo=retraction(text)
    if previous and undo:
        clause=re.split(r"[，,。；;！？?\n]",text[:undo.start()])[-1]+undo[0]
        clause+=re.split(r"[，,。；;！？?\n]",text[undo.end():])[0]
        buyers,orders=scopes_in(clause)
        last=data.get("销售上一回更正",list(previous))
        remaining=dict(previous)
        for key,value in previous.items():
            parts=(key.split("/")+["",""])[:4]
            if (buyers and parts[2] not in buyers or orders and parts[3] not in orders or
                    not buyers and not orders and key not in last):
                continue
            del remaining[key]
            if value is None:
                data.pop(key,None)
            else:
                data[key]=value
        data["销售最近更正"]=remaining
        data["销售上一回更正"]=[key for key in last if key in remaining]
        # A quotation of the retracted statement is not a fresh assertion.
        text=re.sub(r"^[^。；;！？?\n]*(?:[。；;！？?\n]|$)","",text[undo.end():])
    if not undo and UNDO.search(text):
        text="。".join(clause for clause in re.split(r"[。；;！？?\n]",text) if not UNDO.search(clause))
    text=sales.current_wording(text)
    updates=sales.claims(text,data)
    rows=sales.ledger(data)
    for match in PAPER_KIND.finditer(text):
        line=re.split(r"[。！？?\n]",text[:match.start()])[-1]
        if re.search(r"(?:否认|并不是|不确定|假如|如果|可能)",line):
            continue
        for clause in reversed(re.split(r"[，,；;：:]",line)):
            buyers,orders=scopes_in(clause)
            if buyers or orders:
                break
        if len(buyers)>1 or len(orders)>1:
            continue
        candidates=sales.scopes_for((buyers[0] if buyers else "",orders[0] if orders else ""),rows)
        if len(candidates)==1 and (buyers or orders):
            kind=match["kind"]
            updates[sales.field_key("销售单据/说明",candidates[0])]=match["label"]+"是"+(kind+"单" if kind in ("报价","询价") else kind)
    changed={k:data.get(k) for k,v in updates.items()
             if data.get(k)!=v and (k in data or k.startswith("销售单据/说明/")) and k.startswith(("销售动作/","销售单据/","销售凭据/"))}
    if changed:
        affected={tuple(k.split("/")[2:]) for k in changed}
        data["销售最近更正"]={**{k:v for k,v in data.get("销售最近更正",{}).items() if tuple(k.split("/")[2:]) not in affected},**changed}
        data["销售上一回更正"]=list(changed)
    data.update(updates)

def speaking_order(text, prior):
    if re.search(r"(?:按|照|恢复|回到)(?:原件|交班本|原单|原来)(?:上|里|中|原有)?的?(?:顺序|次序)|(?:不分|不用管|取消)(?:刚才的)?(?:先后|顺序)",text):
        return []
    if not sales.SPEAKING_ORDER.search(text):
        return prior
    ordered=re.search(r"先(?:说|念|写|列|读|讲)[^。；;！？?\n]{1,30}?(?:再|后)(?:说|念|写|列|读|讲)[^。；;！？?\n，,]+",text)
    named=[sales.buyer_name(ref[0]) if ref["buyer"] else sales.order_name(ref) for ref in sales.REFERENCE.finditer(ordered[0] if ordered else text)]
    if not named and len(prior)==2 and re.search(r"倒过来|颠倒|对调|反过来|换个顺序",text):
        return list(reversed(prior))
    return list(dict.fromkeys(named)) or prior


def continues_sales(text, records):
    books=[data for data in records.values() if sales.ledger(data)]
    if not books:
        return False
    if UNDO.search(text) and any(book.get("销售最近更正") for book in books):
        return True
    for scope,field,*_ in sales.statements(text):
        if not any(scope):
            continue
        for book in books:
            rows=sales.ledger(book)
            if any(field in rows[known] for known in sales.scopes_for(scope,rows)):
                return True
    return False

def plan(records, words, order, previous, asked_for_files, directly_selected, *, spoken=False):
    if len(records)!=1:
        return None
    if spoken:
        if (asked_for_files or directly_selected or len(order)<2
                or re.search(r"(?:只(?:说|讲|念|提)(?!两|这两|这几)|不提|略过|跳过|暂不说|不用说|别提)",words)
                or not re.search(r"怎么(?:跟.{1,12})?(?:说|讲|念|汇报)|照(?:着)?(?:说|读|念)|(?:跟|给).{1,10}(?:怎么说|怎么讲|汇报)|各.{0,3}一句|换个顺序",words)):
            return None
    elif not asked_for_files or not (BRIEF.search(words) or previous and not directly_selected and RETRY.search(words)):
        return None
    if re.search(r"原样|照印|逐字|手改|另加|加一段|另写|按我写的|原文|原稿|只列.{0,15}(?:金额|交期|付款)|只要.{0,12}(?:金额|交期|付款)",words):
        return None
    owner,data=next(iter(records.items()))
    rows=sales.ledger(data)
    if len(rows)<2 or any(not sales.label(*scope) or sales.anonymous(scope) for scope in rows):
        return None
    if any(key.startswith("销售范围/") and (not isinstance(count,int) or count>len(rows)) for key,count in data.items()):
        return None
    selected={part for group in scopes_in(words) for part in group}
    if selected and any(not selected.intersection(scope) for scope in rows):
        return None
    # A brief can be built from one factual action per customer. More complex reports retain the normal drafting path.
    if any(row.get("销售动作/签单") not in ("已发生","未发生") for row in rows.values()):
        return None
    if any(k.startswith("销售动作/") and k!="销售动作/签单" for row in rows.values() for k in row):
        return None
    if any(k in words for k in ("付款","验收","交期","金额","费用","报价多少","凭据","单据详情","收据","怎么选")):
        return None
    sequence=sorted(rows,key=lambda scope:min((order.index(part) for part in scope if part in order),default=len(order)))
    lines=[]
    for scope in sequence:
        current="已经签单" if rows[scope]["销售动作/签单"]=="已发生" else "还没有签单"
        paper=data.get(sales.field_key("销售单据/说明",scope))
        detail="，"+paper if paper else ""
        lines.append(sales.label(*scope)+"这笔"+current+detail+"。")
    return {"owner":owner,"subjects":[list(scope) for scope in sequence],"lines":lines}


def spoken_order_matches(text, report):
    """Compare the speaking lines, allowing a list of names in the introduction."""
    wanted=[tuple(scope) for scope in report["subjects"]]
    found=[]
    for sentence in re.split(r"[。；;！？!?\n]",text):
        if not re.search(r"签|订单|报价|询价|意向书|合同|收款|验收",sentence):
            continue
        names,orders=scopes_in(sentence)
        for name in (*names,*orders):
            matches=[scope for scope in wanted if name in scope]
            if len(matches)==1 and matches[0] not in found:
                found.append(matches[0])
    return found==wanted


def paragraphs_for(title, paragraphs, report, data):
    """Reuse a valid drafted line for each buyer, otherwise print the requested factual summary."""
    sales.validate("\n".join([title,*paragraphs]),data,brief_draft=True)
    if len(paragraphs)!=len(report["subjects"]):
        return report["lines"]
    per_buyer={}
    for line in paragraphs:
        buyers,orders=scopes_in(line)
        matches=[tuple(scope) for scope in report["subjects"] if (buyers or orders)
                 and (not buyers or buyers==[scope[0]]) and (not orders or orders==[scope[1]])]
        if len(matches)!=1 or matches[0] in per_buyer:
            return report["lines"]
        try:
            sales.validate(line,data)
        except ValueError:
            return report["lines"]
        # Bare headings and newly asserted holdings cannot replace the confirmed action.
        if not any(field=="销售动作/签单" for _,field,*_ in sales.statements(line)):
            return report["lines"]
        per_buyer[matches[0]]=line
    return [per_buyer[tuple(scope)] for scope in report["subjects"]]
