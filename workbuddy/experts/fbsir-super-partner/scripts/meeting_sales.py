"""Distinguish what happened to a sale from which documents the source has seen."""
import re


ACTIONS = {
    "签单": r"签单|签约|下单|(?:订货|销售|采购)?合同|订单|订货单|这单(?=(?:双方|还|尚|已|没|未|签))|单子(?=.{0,5}签)",
    "实物验收": r"实物验收|客户验收|验收(?:了)?(?:样品|实物)|验收|验货|货(?=(?:还|也|已|没有|没|未){1,4}验)",
    "付款": r"支付(?:了)?货款|付款|打款|付过款|货款|[款钱](?=(?:也|还|没有|没|尚|未|已|已经){1,4}付)",
    "成交": r"成交|交易|买卖|(?:这|那)笔生意|达成(?:了)?(?:这笔|这单)?交易",
}
ACTION = re.compile("|".join(f"(?P<a{i}>{expr})" for i,expr in enumerate(ACTIONS.values())))
NAMES = tuple(ACTIONS)
TOGETHER = re.compile(r"\s*(?:、|以及|或者|和|或|与|及|跟|并)\s*")
# A receipt or account credit can be uncertain even when the payer has sent money.
# Include those words in a compound subject without equating them to payment.
STATUS_ITEM = "(?:" + "|".join([*ACTIONS.values(), r"收款|回款|到账"]) + ")"
UNVERIFIED_ACTIONS = re.compile(
    r"(?P<items>" + STATUS_ITEM + "(?:" + TOGETHER.pattern + STATUS_ITEM + r")*)"
    r"(?:这(?:一|两|几)项)?(?:到底|是否|都|均|也|目前|暂时|还|尚|仍|都还)*"
    r"(?:没(?:有)?核(?:实|清)|未核实|待核(?:实|查)?|尚不清楚|不能确定)"
    r"(?=[了的啊呢”」』\"‘’\s，,。；;！!？?]|$)"
)
LOCAL_REPORT = re.compile(r"对账|交班|晨会|汇报|报一下|给.{0,8}(?:报|交代)|走到哪一步|到了哪一步|做到哪一步|进展怎么样")
DOC = re.compile(r"凭据|凭证|证据|单据|凭单|回执|复印件|扫描件|记录|流水|资料")
MISSING = re.compile(r"尚无|暂无|没有|不曾|没(?:有)?(?:能|再|查|看|找|收|取|拿)?|未(?:曾|取得|见到|拿到|出示|收到|提供|找到|留存|查到)|缺(?:少|失)?|查不到|找不到|未见|不在手边")
DOC_PRESENT = re.compile(r"(?:已(?:经)?|刚(?:刚)?)(?:经手|签收|拿到|收到|见到?|看到|取得|找到|提供|查到)|给了|(?:拿到|找到|看到|见到|收到)了|有据可查|在(?:我|我们)?手(?:里|中|上)?|在案|已归档|已附")
POSSESSION_END = re.compile(r"(?:未见(?:到)?|(?:还没(?:有)?|没(?:有)?|尚未|未|已(?:经)?|刚(?:刚)?)(?:看到|看见|见到|拿到|收到|查到|找到|取得)|(?:拿到|找到|看到|见到|收到)了)的?\s*$")
NON_ASSERTION = re.compile(r"能否|是否|是不是|有没有|未能证明|没有(?:任何)?(?:证据|凭据|材料)(?:显示|表明|能证明|证明)|无法(?:确认|判断|证明)|不能(?:断言|确认|说成|写成|说|判断|认定)|"
                           r"不(?:能|要)把|不(?:等于|代表|说明)|并非说|未必|不一定|如果|假如|假设|等到|等客户|若|待核|尚待核实|"
                           r"说不准|不清楚|不知道|没法判断|成交(?:了)?没(?:有)?成交|成没成|"
                           r"(?:这句|这种说法|这个说法|这一判断).{0,6}(?:没依据|无依据|不成立|不对|不是原件)")
NEGATIVE = re.compile(r"(?:确实|明确|至今|目前)?(?:尚无|并无|没有|没(?:有)?|还未|尚未|从未|还不曾|未曾|未)")
POSITIVE = re.compile(r"已(?:经)?(?:经双方|双方|由双方|实际|确认|完成|正式|经手|经办|办完|办理|收到|签回|支付|付清|付了|签了|经)?|签回|双方签署|确认(?:已|签)")
BEFORE_NEGATIVE = re.compile(NEGATIVE.pattern+r"(?:实际|正式|进行|完成|办过|做过|接受|办理|再)?$")
BEFORE_POSITIVE = re.compile(r"(?:"+POSITIVE.pattern+r")(?:签订|签署|签好|签|付清|验过)?(?:了|的)?$")
VERBS = {"签单":r"签(?:署|订|了|妥|完|字)?|下(?:了)?单","实物验收":r"验(?:收)?(?:过|完|了)?|做(?:过|了)?|完成",
         "付款":r"付(?:清|过|了|完)?|支(?:付)?|打款",
         "成交":r"发生|达成|谈成|做成|成交|成立|敲定|完成|落定"}
ENACTED = {"签单":r"签(?:了|妥|好|过|完|署了)|签回(?:的)?|下了单",
           "实物验收":r"做完(?:了)?|完成了|验收(?:过|了|完毕|合格|通过)|验完|验过",
           "付款":r"付(?:清|过|了|完)|已经打款|款项已付",
           "成交":r"成交了|交易(?:已)?达成|达成了.{0,4}交易|(?:这笔买卖|这笔生意)(?:已)?(?:做成|谈成)了"}
OTHER_PAYMENT = re.compile(r"垫资|报销|房租|租金|工资|工厂的费用|小试(?:材料)?费|材料(?:款|钱|费)|检测费")
CUSTOMER = re.compile(r"买方|客户|买家|顾客|对方|客人|销售|订单|货款|签单|签约|合同")
LEAD = re.compile(r"(?:可能|也许|有(?:可能|意向)|打算|愿意)(?:再来|还会|再|来)?(?:回访|来看看|回来了解)|(?:口头意向|回访线索)")
SOURCE_SALES = "销售原件记载"
QUOTATION = re.compile(r'“([^”\n]+)”|「([^」\n]+)」|『([^』\n]+)』|"([^"\n]+)"|‘([^’\n]+)’')
BOOK = r"(?:交班本|交接本|交班记录|台账|账本|交班簿|销售手记|原件|原单|旧单|原记录|旧记录|底稿|订单|合同)"
BOOK_PREFIX = re.compile(BOOK + r"(?:里|上|中|当时|原先|原来|以前|之前|曾经|曾|原本|还|的){0,5}")
BOOK_VERB = re.compile(r"(?:(?:记|写|标|载|登|说)(?:的|着|为|成|有|是|得|了|明){0,4}|(?:那|这)(?:一)?(?:行|句|条)|原文)?[：:\s]*$")
DISPUTED_RECORD = re.compile(r"对不上|不一致|不相符|有出入|不符|矛盾|冲突|不作数|作废|有误|写错|记错|旧口径|更正|纠正|不能当成.{0,5}(?:现状|事实)")
RETRACT_QUOTE = re.compile(r"^\s*(?:(?:这|那)(?:句|项|个说法))?(?:按现在看|现在|如今|已经|后来)?(?:是错的|错了|不对|不成立|有误|已被纠正|需要更正)")
DISCUSS_TEXT = re.compile(r"(?:我|我们)?(?:没(?:有)?(?:动|改)|未改|保留原文)|(?:那|这)(?:是|只是)(?:本上|原件|账上|原来)的?记载")
USE_OLD_ACCOUNT = re.compile(
    r"(?:照|按|依据|沿用|采用|仍用|以)(?:着|照)?(?:交班本|交接本|原记录|旧账本?|旧单|原件|原文|本上|旧说法|这句|这条记载|这个说法)"
    r"[^。！？；;，,\n]{0,12}(?:念|讲|读|报|为准|定|照办|作数|汇报)|这(?:句|一说法|条记载)(?:才|仍|就)是(?:现在|当前|本次)的?(?:结论|状态)")


def action_groups(part):
    matches=list(ACTION.finditer(part))
    index=0
    while index<len(matches):
        first=index
        while index+1<len(matches) and TOGETHER.fullmatch(part[matches[index].end():matches[index+1].start()]):
            index+=1
        group=matches[first:index+1]
        left=part[matches[first-1].end() if first else 0:group[0].start()]
        right=part[group[-1].end():matches[index+1].start() if index+1<len(matches) else len(part)]
        # A repeated predicate begins a new coordinated clause. A bare list shares its trailing noun.
        yield [NAMES[int(m.lastgroup[1:])] for m in group], re.split("[、]",left)[-1], re.split("[、]",right)[0], group
        index+=1


def unresolved_actions(part):
    for status in UNVERIFIED_ACTIONS.finditer(part):
        prefix = part[:status.start()]
        if NON_ASSERTION.search(prefix) or re.search(r"假设|要是|下一笔|下次|尚需独立|我方还要|不应说|别说|误写成",prefix):
            continue
        for action in ACTION.finditer(status["items"]):
            yield "销售动作/" + NAMES[int(action.lastgroup[1:])], "待核"


def observations(text):
    for sentence in re.split(r"[。；;！!\n]|(?<=[？?])",text.replace("**","")):
        if sentence.rstrip().endswith(("？","?")):
            continue
        for part in re.split(r"[，,：:]|不过|但是|然而",sentence):
            yield from unresolved_actions(part)
            if NON_ASSERTION.search(part) or not part.strip():
                continue
            for names,prefix,suffix,group in action_groups(part):
                phrase=prefix+part[group[0].start():group[-1].end()]+suffix
                document=(DOC.match(suffix.lstrip("的书面相应各项这笔相关实际")) or
                          ("实物验收" in names and re.match(r"(?:单|表)(?!位|态)",suffix)) or
                          re.search(r"(?:凭证|凭据|单据|证据|记录)(?:能|可|可以|能够)?(?:表明|证明|显示)?$",prefix)
                          or (re.search(r"(?:没有|未见|未找到).{0,5}(?:证明|表明)",prefix) and re.match(r"的(?:材料|记录|凭据|证据)",suffix))
                          or re.match(r"(?:暂时|还|尚|目前)*(?:没(?:有)?看[到见]|未见|查不到)(?:相应)?(?:凭据|流水|单据|记录)",suffix))
                if document:
                    if re.search(r"(?:还没|尚未|未曾|没有)(?:独立|亲自|另外|另行)(?:查验|核实|核验|复核|核对|验过)",prefix):
                        continue
                    status="未见" if MISSING.search(phrase) else "已见" if DOC_PRESENT.search(phrase) else None
                    if status:
                        for name in names:
                            yield "销售凭据/"+name,status
                    continue
                for name in names:
                    if name == "成交" and re.search(r"是否|有待|未定|未明|没有.{0,7}凭据(?:证明|显示)|没有证实|未(?:经)?证实|未确认|尚待", phrase):
                        continue
                    if name=="签单" and not re.search(r"签|下单|下了单|收到订单",phrase):
                        if MISSING.search(phrase) and re.search(r"手头|手里|见到|查到|找到|收到|提供",phrase):
                            yield "销售凭据/"+name,"未见"
                        continue
                    if name=="付款" and OTHER_PAYMENT.search(part) and not CUSTOMER.search(part):
                        continue
                    if name=="实物验收" and re.search(r"验收(?:对象|标准|口径|目的|方式|条件|人选|要求)",phrase):
                        continue
                    if re.search(r"以后|将来|准备|打算|预计|计划|可能|建议|考虑|要求|需要",phrase):
                        continue
                    verdict=None
                    if BEFORE_NEGATIVE.search(prefix) or re.match(r"(?:这件事)?(?:还|也)?(?:并未|尚未|未|没有|没)发生",suffix) or re.search(NEGATIVE.pattern+r"(?:再|正式|做过)?(?:"+VERBS[name]+r")",suffix):
                        verdict="未发生"
                    elif BEFORE_POSITIVE.search(prefix) or re.match(r"(?:这件事)?(?:已|已经|确已)发生",suffix) or re.search(r"(?:已(?:经)?)(?:正式|实际|双方)?(?:"+VERBS[name]+r")",suffix) or re.search(ENACTED[name],phrase):
                        verdict="已发生"
                    if verdict:
                        yield "销售动作/"+name,verdict


# Buyer and order are separate coordinates within one company's selected source.
# Historical unlabelled, single-sale facts retain their original two-part keys.
SURNAMES = "赵钱孙李周吴郑王冯陈蒋沈韩杨朱秦尤许何吕张孔曹严华金魏陶姜谢邹苏潘葛范彭鲁马方唐任袁柳鲍史费薛雷贺倪汤殷罗毕安常于傅皮齐康伍余黄顾孟尹姚邵汪毛戴宋庞熊纪舒梁杜阮蓝季贾江郭林钟徐邱高夏蔡胡洪田董程陆叶丁黄曾付肖麦邓黎卢温施刘周章向廖阎覃谭穆武梅段边文甘贲白莫庄祝汲凌高焦辛郝景樊侯龙万缪管韦包崔滕邢邝欧"
SURNAME = "[" + SURNAMES + "]"
LABEL = r"(?:客户|买家|顾客|客人|买方)"
BUYER = (r"(?:老|小|阿)" + SURNAME + "|" + SURNAME +
         r"(?:师傅|女士|先生|老板|经理|阿姨|大哥|大姐|叔|姐|哥|总)|" + LABEL +
         r"(?:[甲乙丙丁]|[A-Z]\d*)(?![A-Za-z0-9])|" + LABEL + r"\s*" + SURNAME +
         r"[\u4e00-\u9fff]{0,2}?(?=的|这|那|还|已|尚|没|未|刚|说|称|把|有|签|付款|订单|[，,。；;：:\s]|$)|"
         r"(?:^|(?<=和)|(?<=与)|(?<=而)|(?<=及)|(?<=、))(?!(?:周[一二三四五六日天末]|方才|万一|曾经))" + SURNAME +
         r"[\u4e00-\u9fff]{1,2}?(?=已经|还没|尚未|未曾|这次(?:还|已|没)|的(?:订单|合同|付款凭据)|(?:已|未)(?:签|付|验))")
ID = r"[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*"
# An ordinal that counts production data never identifies a sale in the next paragraph.
PRODUCTION_ITEM = r"(?:原始|实际|新增|推算的|算出的)?(?:产量|产出|读数|报产|产能|工时|工单|生产(?:记录|数据|数量|用时)|班次(?:记录|数据)|检测(?:记录|读数))"
ORDINAL = rf"第(?:[一二两三四五六七八九十]+|\d+)(?:笔|张|份|单)(?:订单|合同|(?!\s*{PRODUCTION_ITEM}))"
REFERENCE = re.compile(
    r"(?P<buyer>" + BUYER + r")|(?P<explicit>(?:订单号(?:码)?|合同号|单号|订单编号|订单|编号)\s*[：:#]?\s*(?P<id>" + ID +
    r"))|(?P<letter>(?<![A-Za-z0-9])(?:[A-Z][A-Za-z0-9_-]*|[甲乙丙丁]))\s*(?:号)?单(?!据)|(?P<ordinal>" + ORDINAL + r")")
OTHER = re.compile(r"另一(?:个|位|名|笔|张|家|单)|另有一(?:个|位|名|笔|单)|其中一(?:个|位|名|笔|家)|有一(?:个|位|名|笔)(?:客户|买家|订单|买卖)|^\s*一(?:位|笔|名)(?=说|称|还|已|没|尚|未|的|客人|买家|客户)")
COUNT = r"两|[二三四五六七八九十]|\d+"
ALL = re.compile(r"(?:" + COUNT + r"|几|所有|全部|每)(?:位|名|家|个|笔|张|份)?(?:客户|买家|顾客|客人|订单|单子|合同|交易|买卖|单)?(?:全都|全|均|都|皆)|双方都")
MULTIPLE = re.compile(r"(?P<count>" + COUNT + r"|多|几|数)(?:笔|位|名|个|家|张|份)(?P<items>买卖|订单|交易|客户|买家|顾客|单子|合同)")
CORRECTION = re.compile(r"更正|纠正|刚才.{0,5}说错|改口|以.{0,7}为准")
CHECK_BUYERS = re.compile(r"按(?:每(?:个|位|笔|张)?)?(?:客户|买家|顾客|订单|单号)|分清.{0,7}(?:订单|客户|买卖)|(?:这|那)(?:几|两|三|些)笔单.{0,8}分清|逐(?:个客户|笔|单).{0,8}(?:核对|说清|写|列)")
SPEAKING_ORDER = re.compile(r"(?:换|改|调|颠倒|对调|倒)(?:一?下|一?个|一下子|一?换)?(?:先后|顺序|次序)|倒过来.{0,6}(?:念|说|写|读|讲)|先(?:说|念|写|列|读|讲).{1,24}(?:再|后)(?:说|念|写|列|读|讲)")
PREVIOUS_WORDS = re.compile(r"(?:刚才|刚刚|前面|上面|原来|上一条|前一条|上回|之前|那|这)(?:写的|说的|交班的|汇报的|的|那|这|两|几|\d){0,8}(?:句|段|份晨会稿)|(?:晨会|交班)(?:的)?(?:原话|稿|本|那两句)")
ANY_SCOPE = ("", "")
UNIDENTIFIED = "?"


def label(buyer, order):
    return "的".join(value for value in (buyer, order) if value and not value.startswith(UNIDENTIFIED))


def anonymous(scope):
    return any(value.startswith(UNIDENTIFIED) for value in scope)


def count_value(word):
    if word.isdigit():
        return int(word)
    return {"两": 2, "双方": 2, **dict(zip("二三四五六七八九十", range(2, 11)))}.get(word, 0)


def field_key(field, scope):
    return "/".join((field, *scope)).rstrip("/")


def ledger(data):
    rows = {}
    for key, value in data.items():
        if not key.startswith(("销售凭据/", "销售动作/", "销售线索/")):
            continue
        kind, name, buyer, order = (key.split("/") + ["", ""])[:4]
        rows.setdefault((buyer, order), {})[kind + "/" + name] = value
    return rows


def buyer_name(value):
    short = re.sub("^" + LABEL + r"\s*", "", value)
    return "客户" + short if re.fullmatch(r"[甲乙丙丁A-Z]\d*", short) else short


def order_name(match):
    if match["ordinal"]:
        number = re.search(r"[一二两三四五六七八九十]+|\d+", match[0])[0]
        digit = "一二三四五六七八九".find(number)
        return "第" + (str(digit + 1) if digit >= 0 else number) + "笔"
    return "单号" + (match["id"] or match["letter"]).upper()


def scopes_for(scope, rows):
    """Never fill an identity from another buyer or from an anonymous row."""
    if scope in rows and scope != ANY_SCOPE:
        return [scope]
    buyer, order = scope
    return [row for row in rows if (not buyer or row[0] == buyer) and (not order or row[1] == order)]


def quote_attribution(before):
    """Identify the selected book and the subject of this quotation in its own paragraph."""
    for source in reversed(list(BOOK_PREFIX.finditer(before))):
        tail=before[source.end():]
        # The buyer can be the object of the reporting verb, as in 台账把王经理写成…
        without_names=REFERENCE.sub("",tail)
        if not BOOK_VERB.fullmatch(re.sub(r"^(?:将|把|的|给)?(?:的|那笔|这笔)?","",without_names)):
            continue
        for part in [tail, *reversed(re.split(r"[，,；;：:]",before[:source.start()]))]:
            refs=list(REFERENCE.finditer(part))
            buyers=list(dict.fromkeys(buyer_name(ref[0]) for ref in refs if ref['buyer']))
            orders=list(dict.fromkeys(order_name(ref) for ref in refs if not ref['buyer']))
            if buyers or orders:
                if len(buyers)>1 or len(orders)>1:
                    return True,""
                return True,"的".join([*buyers,*orders])
        return True,""
    return False,""


def quotation_context(text,match):
    before=re.split(r"[。！？!?\n]",text[:match.start()])[-1]
    after=re.split(r"[。；;！？!?\n]",text[match.end():])[0]
    source,subject=quote_attribution(before.replace("**",""))
    disputed=bool(source and (DISPUTED_RECORD.search(before+after) or DISCUSS_TEXT.search(after)))
    return source,subject,after,disputed or bool(RETRACT_QUOTE.search(after))


def current_wording(text):
    """Historical quotations in the user's own explanation do not reinstate the earlier facts."""
    def current(match):
        _,subject,after,historical=quotation_context(text,match)
        if not historical:
            return match[0]
        choice=USE_OLD_ACCOUNT.search(after)
        if choice and not re.search(r"(?:不能|不应|别|不要|不用|不再)(?:再|继续)?$",after[:choice.start()]):
            content=next(v for v in match.groups() if v is not None)
            return content if REFERENCE.search(content) else subject+content
        return " "
    return QUOTATION.sub(current,text)


def reorders_report(text, records):
    if not SPEAKING_ORDER.search(text):
        return False
    rows = [scope for data in records.values() for scope in ledger(data) if label(*scope)]
    if not rows:
        return False
    names = {v for scope in rows for v in scope if v and not v.startswith(UNIDENTIFIED)}
    mentions = {buyer_name(m[0]) if m["buyer"] else order_name(m) for m in REFERENCE.finditer(text)}
    if mentions - names:
        return False
    spoken = re.search(r"(?:先|再|照着|顺序|次序|倒过来)(?:念|说|写|列|读|讲)|晨会稿|发言|汇报|念稿|照读", text)
    return bool(PREVIOUS_WORDS.search(text) or mentions and spoken)


def coordinated(parts, refs, index, words):
    # A predicate after “甲和乙都…” applies to each explicitly named subject.
    subjects = [parts[index][0]]
    if not re.match(r"\s*(?:(?:两人|两笔|两位|双方|二人)(?:的)?)?(?:都|均|皆|全)", words):
        return subjects
    while index >= 2 and TOGETHER.fullmatch(parts[index-1][1]):
        if bool(refs[index-1]["buyer"]) != bool(refs[index-2]["buyer"]):
            break
        index -= 1
        subjects.append(parts[index][0])
    return subjects


EXPENSE_NOUN = re.compile(r"(?:本次|这次|本笔|这笔)?(?:材料(?:钱|费|款)|原料(?:钱|费|款)|检测费|试验费|房租|租金|费用报销|经费|材料支出)")
TRADE_OBJECT = re.compile(r"签单|签约|下单|订单|合同|订货|验收|货款|成交|买卖")
BOSS = re.compile(r"(?P<surname>" + SURNAME + r")?老板")


def expense_wording(text):
    # Speech often inserts a pause between the material cost and its signer.
    return re.sub(r"("+EXPENSE_NOUN.pattern+r")[，,]\s*(?=(?:"+SURNAME+r")?老板(?:已|刚|签|批))",r"\1",text)


def expense_signer(text):
    if not (EXPENSE_NOUN.search(text) and re.search(r"签|批|同意", text)) or TRADE_OBJECT.search(text):
        return None
    # In “材料钱老板已经签了”, 钱 belongs to the expense noun. In “材料费钱老板签了”, it is a surname.
    actor = BOSS.search(EXPENSE_NOUN.sub("费用", text))
    return actor[0] if actor else None


def statements(text):
    buyer = order = ""
    buyer_group = pending_buyer = pending_order = ""
    correction_pending = False
    for sentence in re.split(r"[。；;！!\n]|(?<=[？?])", expense_wording(text.replace("**", ""))):
        if sentence.rstrip().endswith(("？", "?")):
            continue
        for part in re.split(r"[，,：:](?!\s*[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*\b)|不过|(?<!不)但(?:是)?|然而|——", sentence):
            if not part.strip():
                continue
            if expense_signer(part) or (EXPENSE_NOUN.search(part) and not TRADE_OBJECT.search(part) and re.search(r"签字|签了|签批|批准",part)):
                buyer = order = buyer_group = pending_buyer = pending_order = ""
                continue
            if CORRECTION.search(part):
                correction_pending = True
            other = OTHER.search(part)
            if other and not (CUSTOMER.search(part) or ACTION.search(part) or DOC.search(part)):
                other = None
            if other:
                unnamed = UNIDENTIFIED + ("另一" if "另" in other[0] else "其一")
                if re.search(r"位|名|个|家", other[0]):
                    buyer, order = unnamed, ""
                    buyer_group = ""
                else:
                    order = unnamed
            references = list(REFERENCE.finditer(part))
            collective = ALL.search(part)
            parts = []
            start = 0
            explicit_order = ""
            named_buyer = False
            for ref in references:
                prefix = part[start:ref.start()]
                parts.append(((buyer, order), prefix))
                if ref["buyer"]:
                    new_buyer = buyer_name(ref[0])
                    if new_buyer != buyer:
                        order = (explicit_order or pending_order) if not list(observations(prefix)) else ""
                    if buyer_group != new_buyer:
                        buyer_group = ""
                    buyer = new_buyer
                    named_buyer = True
                else:
                    new_order = order_name(ref)
                    if new_order != order and not named_buyer:
                        # A new order with no owner does not inherit the previous order's buyer.
                        buyer = buyer_group or pending_buyer
                    order = explicit_order = new_order
                start = ref.end()
            if named_buyer and re.search(r"(?:名下|共有|有|有过|的)(?:两|[三四五六七八九]|\d+)(?:笔|张|份|单)(?:买卖|交易|订单|合同|单子)?", part):
                buyer_group = buyer
            parts.append(((buyer, order), part[start:]))
            observed = False
            for index, (scope, words) in enumerate(parts):
                if NON_ASSERTION.search(part) and not any(unresolved_actions(part)):
                    continue
                subjects = coordinated(parts, references, index, words)
                quantity = 0
                if collective and collective[0] in words:
                    by_order = re.search(r"笔|份|张|订单|合同|单", collective[0])
                    buyer_in_clause = any(ref["buyer"] for ref in references)
                    subjects = [(buyer if by_order and buyer_in_clause else "", "")]
                    mode = "all"
                    quantity = count_value(re.match(r"\d+|双方|.", collective[0])[0])
                else:
                    mode = "one" if other else "individual"
                # An order label can itself be the grammatical object of “已签”.
                short_sign = re.search(r"(?:还没|没(?:有)?|未|已经|已|都|均|刚|尚未)签(?:了|过|妥)?[啦了的]?\s*$", words)
                content = ("订单" if (scope[1] and re.match(r"\s*(?:的|这笔)?(?:还|尚|已|没|未|签了)", words)
                                     or scope[0] and short_sign) else "") + words
                if index and (possession := POSSESSION_END.search(parts[index-1][1])):
                    # “还没拿到老吴的付款回执” puts the observation before the buyer.
                    content = possession[0] + content
                if short_sign and index < len(references) and not references[index]["buyer"]:
                    # In "老吴已签第三笔订单" the ordinal follows the verb.
                    subjects=[(subject[0],order_name(references[index])) for subject in subjects]
                facts = list(observations(content))
                if (scope[0] and scope[1] and index and re.fullmatch(r"签(?:过|妥|好|了)?的(?:单)?", words.strip())
                        and not re.search(r"不是|并非|否认",parts[index-1][1])):
                    facts.append(("销售动作/签单","已发生"))
                if LEAD.search(words):
                    facts.append(("销售线索/回访", "意向"))
                for field, state in facts:
                    observed = True
                    for subject in subjects:
                        yield subject, field, state, mode, correction_pending, quantity
            if observed:
                correction_pending = False
            pending_buyer = buyer if named_buyer and not observed else ""
            pending_order = explicit_order if not observed else ""


def claims(text, prior=None):
    rows = ledger(prior or {})
    result = {}
    for scope, field, state, mode, corrected, _ in statements(text):
        if scope == ANY_SCOPE and mode == "individual" and MULTIPLE.search(text):
            scope = (UNIDENTIFIED, "")
        if prior and not anonymous(scope) and mode != "all":
            candidates = scopes_for(scope, rows)
            if len(candidates) == 1 and (scope != ANY_SCOPE or not MULTIPLE.search(text)):
                scope = candidates[0]
            elif scope == ANY_SCOPE and len(candidates) > 1:
                scope = (UNIDENTIFIED, "")
        key = field_key(field, scope)
        if key in result and result[key] != state and not corrected:
            state = "待核"
        result[key] = state
        if mode == "all":
            result["销售合称/" + key] = state
    if result:
        for match in MULTIPLE.finditer(text):
            noun = "买家" if match["items"] in ("客户", "买家", "顾客") else "订单"
            result["销售范围/" + noun] = count_value(match["count"]) or "多笔"
    return result


def local_status_report(text):
    if not LOCAL_REPORT.search(text) or not CUSTOMER.search(text):
        return False
    stages = {field.split("/")[1] for field in claims(text)
              if field.startswith(("销售动作/", "销售凭据/"))}
    return len(stages) >= 2


def guidance(data):
    notes = []
    for scope, row in ledger(data).items():
        subject = label(*scope)
        prefix = (subject + "，") if subject else ""
        if anonymous(scope):
            prefix += "原件未指明的那一笔，"
        for name in ACTIONS:
            fact, proof = row.get("销售动作/" + name), row.get("销售凭据/" + name)
            if fact in ("已发生", "未发生"):
                notes.append(prefix + name + "按原话" + fact)
            if proof in ("已见", "未见"):
                suffix = "，是否实际发生待核" if not fact else ""
                notes.append(prefix + ("尚未见到" if proof == "未见" else "已经见到") + name + "的凭据" + suffix)
            if "待核" in (fact, proof):
                notes.append(prefix + name + "目前仍待核实")
        if "销售动作/成交" not in row and (row.get("销售线索/回访") or any(k.startswith("销售凭据/") and v == "未见" for k,v in row.items())):
            notes.append(prefix + "能确认的是原件所记的销售进展，整笔买卖是否做成仍待核实")
    return "。".join(notes)


def validate(section, data, *, brief_draft=False):
    rows = ledger(data)
    if not rows:
        return
    recorded = data.get(SOURCE_SALES)
    if recorded:
        def check_quotation(match):
            source,subject,after,historical=quotation_context(section,match)
            if not historical:
                return match[0]
            quoted = next(value for value in match.groups() if value is not None)
            # A name or order can sit outside the quotation, as in “老吴的账本上写着…”.
            assertion = quoted if REFERENCE.search(quoted) else subject + quoted
            claims_in_quote = list(statements(assertion))
            if not claims_in_quote:
                return match[0]
            if source:
                source_rows = ledger(recorded)
                if any(not any(field in row for row in source_rows.values()) for _, field, *_ in claims_in_quote):
                    raise ValueError("引用旧记载时，请核对本次所选原件里的买家、订单和原话。")
                try:
                    validate(assertion, recorded)
                except ValueError as error:
                    raise ValueError("这句引自旧记载，请把原件中的买家和那一笔对上。当前状态仍按本人最近确认的事实。") from error
            else:
                # Calling a statement wrong is safe only when a known current fact contradicts it.
                for scope, field, status, *_ in claims_in_quote:
                    current = [rows[key].get(field) for key in scopes_for(scope, rows)]
                    contrary = {"已发生": "未发生", "未发生": "已发生", "已见": "未见", "未见": "已见"}.get(status)
                    if not contrary or not current or any(item != contrary for item in current):
                        raise ValueError("请核实被纠正的那句话是否确实与这位买家、这笔订单目前已知的情况相反。")
            subjects = {part for scope, *_ in claims_in_quote for part in scope if part}
            for instruction in re.split(r"[，,]", after):
                names = {buyer_name(r[0]) if r["buyer"] else order_name(r) for r in REFERENCE.finditer(instruction)}
                if names and names.isdisjoint(subjects):
                    break
                choice = USE_OLD_ACCOUNT.search(instruction)
                if choice and not re.search(r"(?:不能|不应|别|不要|不用|不再)(?:再|继续)?$", instruction[:choice.start()]):
                    current = {key: value for key, value in data.items() if key != SOURCE_SALES}
                    validate(assertion, current)
            # Only the documented quotation is historical. Check all other statements as current.
            return " "
        section = QUOTATION.sub(check_quotation, section)
    for scope, field, stated, mode, _, quantity in statements(section):
        name = field.split("/")[1]
        if field == "销售线索/回访":
            continue
        deal_claim = field == "销售动作/成交"
        if not deal_claim and not any(any(key.endswith("/" + name) for key in row) for row in rows.values()):
            continue
        candidates = scopes_for(scope, rows)
        if mode == "one" and anonymous(scope):
            candidates = [row for row in rows if not scope[0] or scope[0].startswith(UNIDENTIFIED) or scope[0] == row[0]]
        if not candidates:
            raise ValueError("这项" + name + "需要能对到所说买家和订单的原件。")
        if brief_draft and field.startswith("销售凭据/") and all(field not in rows[key] for key in candidates):
            # The constrained brief prints only current, sourced actions. Omit unprovided
            # documentary details in the model draft, then validate the actual printed lines.
            continue
        results = []
        for candidate in candidates:
            row = rows[candidate]
            known = row.get(field)
            if known is not None:
                results.append(known == stated)
            else:
                # Seeing a document and confirming an event are separate claims.
                results.append(stated == "待核" and field.startswith("销售动作/"))
        supported = any(results) if mode == "one" else all(results)
        collective_key = "销售合称/" + field_key(field, scope)
        if mode == "all" and data.get(collective_key) != stated:
            recorded = [v for k,v in data.items() if k.startswith("销售范围/") and isinstance(v, int)] if not any(scope) else []
            needed = max([quantity, *recorded])
            if len(candidates) < needed or len(candidates) == 1 and anonymous(candidates[0]):
                supported = False
        if supported:
            continue
        subject = label(*scope)
        if deal_claim and not any("销售动作/成交" in rows[candidate] for candidate in candidates):
            raise ValueError((subject + "的这笔买卖，" if subject else "这笔买卖，") +
                             "原件只支持其中分别写明的进展。整体是否成交仍待核实，可照实说明已知的动作和手头凭据。")
        raise ValueError((subject + "的" if subject else "这份材料的") + name + "请按买家、单据和所见凭据分别核对。" + guidance(data) + "。")
