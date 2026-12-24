"""Keep appointment options separate from holds for a single undecided visit."""
import re

DAY = r"(?:(?:周|星期|礼拜)[一二三四五六日天]|\d{1,2}[日号]|上午|下午)"
CAPACITY = re.compile(r"自提|提货|取货|预约|可约|取件|接待|上门|试车|档期|空档|时段")
ONE = re.compile(r"(?:只|就|仅).{0,10}(?:一[次趟回]|一个(?:时段|档|位))|(?:只|就|仅).{0,4}(?:来|到店|上门|取货|提货)一[次趟回]|"
                 r"(?:来|到店|上门|取货|自提|接待|取件|试车)一[次趟回]|只(?:需|用|约|提|选)一(?:天|次|档)")
UNDECIDED = re.compile(r"(?:哪(?:一)?(?:天|日|档|个)|日期|日子|时间|时段).{0,8}(?:还没|没|未|待|没想好|说不准)|"
                       r"(?:还没|尚未|没|未)(?:有)?(?:定|确定|选|指定|敲定).{0,4}(?:日[子期]|哪天|时间|时段|哪档)|(?:两天|两档)(?:都行|任选)")
TWO = re.compile(r"(?:两|俩|2)(?:天|档|日|个(?:自提位|提货位|时段|空档|选项|位置|名额))|二选一")
HOLD = r"(?:暂留|预留|保留|锁(?:住|定|上|档|位)?|占(?:着|住|用|位)?|留(?:着|住|给他|给她|给这位客户))"
BOTH = r"(?:(?:这|那|这两)?(?:两|二|2)(?:天|日|个|档|段|处|边)(?:的)?(?:自提位|提货位|位置|时段|名额|空档|位)?|两个(?:日期|时段|位))"
DOUBLE = re.compile(BOTH+r"(?:先|也|暂时|都|全|均|一起|一并|同时|各){0,4}"+HOLD+r"|"
                    +HOLD+r"(?:下|住|好|着)?(?:这|那)?"+BOTH+r"|"+DAY+r"(?:和|与|、|及)"+DAY+r"(?:各|都|一并)(?:先)?(?:留|锁|占)")
HAS_TWO_VISITS = re.compile(r"分(?:别|两次).{0,12}(?:来|到店|提货|取货|上门)|(?:来|到店|上门|提货|取货)两[次趟]|两位客户(?:各|分别)")
NO_HOLD = re.compile(r"不用|不要|不必|不应|不能|不宜|不准|不再|并非|不等于|若把|如果把|浪费|空耗|会挤占|并未|没有")
OPEN = re.compile(r"都可(?:供|选|约)|(?:保持|照常|对外|仍然?|向其他(?:客人|客户))开放|给(?:大家|其他(?:客人|客户))选|保留为(?:可选|备选)")
CONFIRMED = re.compile(r"(?:客户|客人|对方|他|她).{0,6}(?:已(?:经)?(?:选|定|确认)|选定|确定选|决定选|改选|选了|就选).{0,4}"+DAY)
ASSIGN = re.compile(r"(?:替(?:他|她|客户|客人)|帮(?:他|她|客户|客人)|给(?:他|她|客户|客人)|就|先|直接)(?:先|暂时|已经|把)?"
                    r"(?:定|订|约|选|排|留|锁)(?:在|到|下|了|好)?"+DAY+r"|"
                    +DAY+r"(?:这(?:个|一)?(?:档|位))?(?:就|先)?(?:给|替)(?:他|她|客户)(?:留|占|锁|定)")
AFTER_CHOICE = re.compile(r"(?:如果|要是|假如|若|一旦|等|待).{0,14}(?:选|确认|回复|答复)|(?:选定|确认)(?:后|了再|以后)")
ONE_HOLD = re.compile(r"(?:先|暂|预|可以暂)(?:只)?(?:留|锁|占)(?:着|下|住|定)?(?:其中)?一(?:个|档|天|段|位)")
REPLY_TIME = re.compile(r"截止|期限|最迟|到期|逾期|约定.{0,8}(?:时间|时点)|[日前点时]前.{0,8}(?:答复|回复|确认|选)")
RELEASE = re.compile(r"释放|放回|放开|开放|取消(?:暂留|预留)|还给|让给其他")
DONE = re.compile(r"(?:我(?:已经?|刚才)|已(?:经)?(?:替|为|帮)).{0,10}(?:约好|订好|预订|预约|订下|锁定|占位|联系(?:了)?客户)")
AGAINST = re.compile(r"(?:不要|别|不能|不必|不用|不宜|不应|不准|不再|避免|无需|尚未|没有)(?:先|替他|为他|给他|把|给客户|同时|一并|都|将|对他|给这位客户)*$")
LOSS = re.compile(r"(?:只会|反而会|会|容易)(?:白白)?(?:空耗|挤占|浪费)|只是描述|不合适")


def reservation(text):
    """True for one undecided visit, False for a later choice or explicit double hold."""
    for part in re.split(r"[。；;！？，,\n]",text):
        if not re.search(r"没(?:有)?|未|暂不|不再|如果|假如|是否",part) and (CONFIRMED.search(part) or HAS_TWO_VISITS.search(part)):
            return False
        granted=re.search(r"(?:双方|我们两边|店里和客户)(?:已经?|明确)?(?:约定|同意|说好)|(?:店方|店主|店里|本人|我)(?:明确|已经|已)?(?:要求|同意|决定)|店规(?:要求|规定)",part)
        if granted and DOUBLE.search(part) and not (NO_HOLD.search(part) or re.search(r"还没|尚未|未同意|是否|能否|要不要|该不该|若|如果",part)):
            return False
    if CAPACITY.search(text) and ONE.search(text) and UNDECIDED.search(text) and (TWO.search(text) or len(set(re.findall(DAY,text)))>=2):
        return True
    return None


def validate(text, pending):
    if not pending:
        return
    for sentence in re.split(r"[。；;！？\n]",text):
        parts = re.split(r"[，,]",sentence)
        for i, part in enumerate(parts):
            if OPEN.search(part):
                continue
            if DONE.search(part) and not re.search(r"没有|并未|尚未|不会|请勿",part):
                raise ValueError("本人会处理联络和排期。只交可行的建议，预约和联系结果须有本次真实办理依据。")
            dual = DOUBLE.search(part)
            agreed_option=(re.search(r"(?:若|如|如果|只有|假如)(?:店里和客户|双方|你和客人|店方也)(?:都|也)?(?:同意|约定|愿意)",sentence)
                           and REPLY_TIME.search(text) and RELEASE.search(text))
            if dual and not (AGAINST.search(part[:dual.start()]) or LOSS.search("，".join(parts[i:i+2])) or agreed_option):
                raise ValueError("客户只来一次，尚未选日。两档目前都可供选择，给其他客户照常开放。客户确认后只排所选的一档。")
            if NO_HOLD.search(part):
                continue
            conditional = AFTER_CHOICE.search("，".join(parts[max(0,i-1):i+1]))
            if ASSIGN.search(part) and not conditional:
                raise ValueError("具体日期由客户选定。可以现在给出可选时间，待客户确认后排入所选的一档。")
            if ONE_HOLD.search(part) and not conditional and not (REPLY_TIME.search(text) and RELEASE.search(text)):
                raise ValueError("建议临时留一档时，先说明由谁确认、怎样约定答复期限、逾期如何放回。也可让两档持续开放，客户选定后再排。")


GUIDANCE = " 客户只来一次且未选日时，列出可选时段，让店里继续对其他人开放。客户确认日期后再排相应的一档。如双方确要临时留一档，由本人约定答复期限和届时释放的办法。按原话说明排期，不代订、不代联系。"
