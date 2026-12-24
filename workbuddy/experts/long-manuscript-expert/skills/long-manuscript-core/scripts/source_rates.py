"""Keep each original count, unit and denominator attached to the group that supplied it."""
from dataclasses import dataclass
from itertools import combinations
import re

from source_math import AFTER, BEFORE, NUMBER, UNITS, display, value


@dataclass(frozen=True)
class Group:
    label: str
    part: object
    total: object
    unit: str = ""
    unobserved: bool = False
    part_unit: str = ""
    part_line: int = 0
    total_line: int = 0
    table_line: int = 0
    part_header: str = ""
    total_header: str = ""

    @property
    def different_units(self):
        return bool(self.part_unit and self.unit and self.part_unit != self.unit)


DEN = re.compile(r"分母|总(?:数|量|计|件|笔|人|户|例|次|样本|箱|份|单|批|宗|台)|样本量|样本数|共计|合计|抽(?:查|检|样(?!单|表|凭证)|取|审|阅|核|验|看|读|到|出)|抽(?:了|得)?\s*$|核查|复核|核验总|受检|受理量|接单量|完成量|接待量|入库量|送检量|登记量|受理总|登记总|全部|总共|共")
MISSING = re.compile(r"未[记填报给知测统列登载抄留录齐]|不详|未知|待[核补]|缺(?:少|失|分母|总数)|没有(?:记录|统计|登记)|只[记计]")
ASK = re.compile(r"率|占比|比例|分母|百分点|百分比|几成")
POOL = re.compile(r"合并|合计|总体|总计|整体|总率|加权|汇总|全体|合起来|合在一起|放在一起|混在一起|两组合|总的|全部样本")
NO_SAMPLE = re.compile(r"(?:尚?未|没有|并无)(?:作|做|参与|开展|接受|被)?(?:抽|送检|开卷|发出|发放|验收|受检|借出|入组|送来|纳入)|无(?:本期|当期|有效)?样本|没有(?:任何)?样本")
DEFINITION = re.compile(r"(?:仍未|逾期未|超时未|若未|如未|凡未).{0,18}(?:登记为|记为|计为|算作|视作|视为)|(?:则|即|一律)(?:登记|记入|标为)")
SAMPLE_DESIGN = re.compile(r"分层|分组抽|各(?:类|组|层).{0,7}抽|(?:[占构]比|占多少|权重|构成|规模|存量|业务量|数量占|实际份额|总量分布|比例分布|各有多少).{0,15}(?:未知|未|不详|不清|没有|待)|(?:未知|未|不详|不清|没有|待).{0,15}(?:占比|构成|权重|份额|规模|各有多少)")
WEIGHT = re.compile(rf"(?:占(?:全部|全体|总体|全月(?:总量)?)|(?:在总体中的|的)?(?:总体权重|总体占比|总体份额|总体中的权重|在总体中占))\s*(?:是|为|约为|占)?\s*({NUMBER})\s*[%％]")
POPULATION = re.compile(r"总体|全体|全(?:月|周|天|年|站|馆|库|厂|域|部|盘)|整体|所有|推广|推及|代表")
CMP = re.compile(r"比较|相比|参照|为准|对照|高低|孰[高低]|谁.{0,3}[高低多少]|哪(?:个|一|组|边|处|班)|更[高低多少省]|变化|相差|差(?:了|多少|几|距|值|异|额|别)|[多少高低]了多少|[多少高低]几个点|拉开|几(?:个)?点|百分点|增幅|降幅|高于|低于|比.{1,16}(?:[高低多少]|如何|怎样)")
ONLY_RATES = re.compile(r"(?:不用|不要|不必|无需|不做|不作)(?:比较|对比|组间差|差值)|(?:仅|只)(?:列出?|报|要|给出?)(?:各|每|两).{0,12}(?:比率|占比|比例|百分比)[。，。；;？?]?$")
RECORD_MARKER = re.compile(r"只登记|只记录|只计|仅记|只记|共计|共有|共|抽查|抽检|抽取|抽样|复核|复查|检验|巡检|抽验|检查|登记|受理|收件|接单|接待|处理|记录|纳入|样本|送检|核验|计数|发生|总数|总量|分子|分母|合计|本轮|本期|有据可核|应统|台账显示")
COUNT_UNIT = "|".join(sorted(set(UNITS.split("|")) | {"个百分点","册","人次","台次","例","宗","起","个","包","票","户次","批次","名","格","面","处","页","块","片","项","台套","根","盏","盘","盒","栏","行","列","组","份","道"}, key=lambda u: (-len(u), u)))
COUNT_VALUE = re.compile(rf"(?P<n>{NUMBER})\s*(?P<u>{COUNT_UNIT})?")
GROUP_END = re.compile(r"^([A-Za-z一-鿿0-9·-]{1,10}?(?:组|班次|班|区|队|柜|岗|站|厂|段|馆|店|线|库|场|点|批|期|卷|册|台|工序|通道|窗口|车间|区域|时段|架|簿|单元|侧|列|排|排班|队列|批次|表单)|周[一二三四五六日天]|星期[一二三四五六日天])")
CONTINUATION = re.compile(r"^(?:该|此|本组|这(?:个|一|组|批|段|班)|其(?:中|余|总)|相应|上述|对应|分母|分子|总数|总量|总件数|总人数|样本|抽检|抽查|登记总|合计|未记|尚未)")
SKIP_LABEL = re.compile(r"全体|合计|合并|总计|其中|说明|注释|附注|备注|引文|举例|分别记录|盘点全部|按.*登记|原件|用户|主管|两组|交集|重叠|重合|重复")
NON_COUNT_UNITS = {"%","％","百分点","个百分点","万元","元","千元","亿元","小时","分钟","秒","毫秒","分","公斤","千克","吨","米","公里","厘米","毫米"}
TOTAL_HEADER = re.compile(r"总|样本|应验|应检|受检|送检|受理|受试|登记|入场|人数|在册|到期|抽取|抽样|基数|分母|检查量|检查数|复核数|发出|进入")
COUNT_END = re.compile(r"(?:的)?(?:数量|件数|人数|批数|次数|台数|笔数|户数|份数|数目|数|率|比例|占比)$")
METRIC_FILL = re.compile(r"其中|分别|累计|共计|本期|只记录|只登记|已登记|记录为|登记为|发现|计有|记有|发生|只有|有|为|共")


def metric_score(words, question):
    words = re.sub(r"第[一二三四五六七八九十百零〇\d]+(?:批|期|班|组|轮|次|周|段|天)(?:次)?","",words)
    clean = re.sub(r"[（(].*?[)）]|[^一-鿿A-Za-z]", "", words)
    clean = COUNT_END.sub("", METRIC_FILL.sub("", clean))
    if not clean:
        return 0
    foremost = re.findall(r"(?:只用|选用|使用|选取|以|把|将)([^，。；;？?]{1,13}?)(?:作(?:为)?|当作|定为|设为|为)(?:本次|本题|本轮)?(?:主(?:要)?指标|主项|主要口径)",question)
    if foremost and any(len(w)>=2 and w in clean for w in foremost):
        return 100+max(len(w) for w in foremost if w in clean)
    focused = re.findall(r"(?:主(?:要)?(?:看|指标(?:是|为|用)?)|重点(?:比较|看|算)|只(?:用|算|看|比|取|关注)|以|按)([^，。；;？?]{2,20})",question)
    texts = [" ".join(focused), question]
    for k, q in enumerate(texts):
        for size in range(min(8,len(clean)),1,-1):
            if any(clean[i:i+size] in q for i in range(len(clean)-size+1)):
                return size + (20 if k==0 else 0)
    return 0


def choose_metric(options, question):
    scored = [(metric_score(name,question), idx) for idx, name in options]
    high = max((s for s,_ in scored), default=0)
    return [i for s,i in scored if high and s==high]


def bare_number(cell):
    if not isinstance(cell, str):
        return None
    match = re.fullmatch(rf"\s*({NUMBER})\s*(?:{COUNT_UNIT})?\s*", cell)
    return value(match[1]) if match else None


def table_blocks(source):
    """Keep independent tables and their physical source lines together."""
    block = []
    for number, line in enumerate(source.splitlines(), 1):
        line = line.strip().replace("｜", "|").replace("\t", "|")
        if re.fullmatch(r"[\s|:\-]+", line) and "|" in line:
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 3 or line.startswith("#") or (block and len(cells) != len(block[0][1])):
            if len(block) >= 2:
                yield block
            block = []
        if len(cells) >= 3 and not line.startswith("#"):
            block.append((number, cells))
    if len(block) >= 2:
        yield block


def table_rows(source, question):
    tables = [groups for block in table_blocks(source) if (groups := read_table(block, question))]
    return tables[0] if len(tables) == 1 else []


def read_table(block, question):
    line_numbers, rows = zip(*block)
    header = rows[0]
    transposed = False
    if len(header) < 3 or not all(len(row) == len(header) for row in rows):
        return []
    if not any(DEN.search(s) or TOTAL_HEADER.search(s) for s in header[1:]) and any(DEN.search(r[0]) or TOTAL_HEADER.search(r[0]) for r in rows[1:]):
        rows = list(map(list,zip(*rows)))
        header = rows[0]
        transposed = True
    den = [i for i,h in enumerate(header[1:],1) if DEN.search(h) and not ASK.search(h.replace("分母",""))]
    if len(den)!=1:
        possible = [i for i,h in enumerate(header[1:],1) if TOTAL_HEADER.search(h) and not ASK.search(h.replace("分母",""))]
        strong = [i for i in possible if re.search(r"总|分母|基数|样本",header[i])]
        den = strong if len(strong)==1 else possible
    if len(den)>1:
        faint = [i for i in den if not metric_score(header[i],question)]
        if len(faint)==1:
            den=faint
    if len(den) != 1:
        return []
    candidates = [i for i,h in enumerate(header[1:],1) if i not in den and not ASK.search(h)]
    if len(candidates) != 1:
        candidates = choose_metric([(i,header[i]) for i in candidates],question)
    if len(candidates) != 1:
        return []
    result = []
    for index_in_table, row in enumerate(rows[1:], 1):
        if not row[0] or SKIP_LABEL.search(row[0]):
            continue
        part, total = bare_number(row[candidates[0]]), bare_number(row[den[0]])
        if part is None and total is None and any(NO_SAMPLE.search(cell) for cell in row):
            result.append(Group(row[0], None, None, unobserved=True))
        if part is not None or total is not None:
            units = []
            for index in (candidates[0], den[0]):
                match = COUNT_VALUE.fullmatch(row[index])
                from_header = re.search(rf"[（(]({COUNT_UNIT})[)）]|({COUNT_UNIT})数$", header[index])
                found = match["u"] if match else ""
                if not found and from_header:
                    found = from_header[1] or from_header[2]
                units.append(found or "")
            part_unit,total_unit=units
            part_line = line_numbers[candidates[0] if transposed else index_in_table]
            total_line = line_numbers[den[0] if transposed else index_in_table]
            result.append(Group(row[0], part, total, total_unit or part_unit, part_unit=part_unit,
                                part_line=part_line, total_line=total_line, table_line=line_numbers[0],
                                part_header=header[candidates[0]], total_header=header[den[0]]))
    return result



def named_record(line, labels):
    scoped = re.search(r"(?:先做|先查|先验|先看|先选|先试|先复核|选定)([一-鿿A-Za-z0-9]{1,6}?(?:排|架|册|簿|组|批|班|站|柜|线|区|台))(?=[，,：:]|$)",line)
    if scoped:
        return scoped[1],line[scoped.end():].lstrip(" ，,：:")
    ordinal=re.match(r"^([^，,：:。；;\d]{0,14}?第[一二三四五六七八九十百零〇\d]+(?:批次|批|轮|期|班|组))\s*(?=共|总|抽|复|试|有|查|[，,：:])",line)
    if ordinal:
        return ordinal[1],line[ordinal.end():].lstrip(" ，,：:")
    for label in sorted(labels, key=len, reverse=True):
        if line.startswith(label):
            return label, line[len(label):].lstrip(" ，,：:的")
    if CONTINUATION.search(line):
        return None, line
    bracket = re.match(r"^[【\[]([^】\]]{1,20})[】\]]\s*(.*)$",line)
    if bracket:
        return bracket[1],bracket[2]
    explicit = re.match(r"([^：:，,。；;]{1,18})[：:]\s*(.*)", line)
    if explicit:
        return explicit[1].strip(), explicit[2]
    head = re.match(r"([^，,：:。；;]{1,22})[，,]\s*(.+)", line)
    ending = GROUP_END.match(line)
    if head and not re.search(rf"(?:{NUMBER})\s*(?:{COUNT_UNIT})",head[1]) and COUNT_VALUE.search(head[2]) and not ending:
        return head[1].strip(), head[2]
    if ending and not any(ch in ending[1] for ch in "的在将需"):
        return ending[1], line[ending.end():].lstrip(" ，,：:的")
    phase = re.match(rf"^({BEFORE}|{AFTER})(?:[，,:：]|(?=\D))",line)
    if phase:
        return phase[1],line[phase.end():]
    marker = RECORD_MARKER.search(line)
    if marker and 1 <= marker.start() <= 15:
        return line[:marker.start()].strip(" ，,：:"), line[marker.start():]
    first=COUNT_VALUE.search(line)
    if first and 1<=first.start()<=22 and first["u"] and first["u"] not in NON_COUNT_UNITS:
        prefix=line[:first.start()].strip(" ，,：:")
        estate=re.match(r"(.{1,16}?)(?:的)?(?:有|留下|发现|纳入|统计|办理|验证|查出|检查了?|登记了?|一共|总共|共|发出|借出|报来|录入|检验了?|送来|实收|送到|接到)$",prefix)
        if estate:
            return estate[1],line[len(estate[1]):]
    return None, line


def bind_named_fields(label, data, counts, question):
    """Select one question-named event and its scoped denominator, independently of number order."""
    if not question:
        return None
    fields = []
    split = r"[，,、。；;：:\n]"
    for i, match in enumerate(counts):
        left = re.split(split, data[counts[i-1].end() if i else 0:match.start()])[-1]
        right = re.split(split, data[match.end():counts[i+1].start() if i+1<len(counts) else None])[0]
        hunit=re.search(rf"({COUNT_UNIT})(?:数|量)(?:为|是|共|计|合计|一共)?\s*$",left)
        unit = match["u"] or (hunit[1] if hunit else "")
        if not unit or unit in NON_COUNT_UNITS:
            continue
        fields.append((value(match["n"]),unit,left,right))
    if not fields:
        return None
    scores = [(metric_score(left,question),metric_score(right,question)) for _,_,left,right in fields]
    strongest = max((max(s) for s in scores),default=0)
    selected = [i for i,s in enumerate(scores) if strongest and max(s)==strongest]
    if len(selected)!=1:
        return None
    part_index,=selected
    part,part_unit,_,_=fields[part_index]
    if len(fields)==1:
        if MISSING.search(data) or re.search(r"只[录记计存]|仅[录记计存]|尚未|不清楚",data):
            return Group(label,part,None,part_unit)
        return None
    others=[i for i in range(len(fields)) if i!=part_index]
    denominator_words=re.compile(r"分母|总(?:计|数|量)|一共|合计|共|全部|[抽复核巡送检]检|复核|核验|检验|抽[取查验审]|纳入|受理|收件|发出|盘点|应检|查验|处理|入库|点验|检查|巡视|清点|验过|过手|样本|分派|审阅|在册")
    den=[i for i in others if denominator_words.search(fields[i][2]+" "+fields[i][3])]
    if len(den)!=1:
        den=others if len(others)==1 else []
    if len(den)!=1:
        return None
    total,unit,_,_=fields[den[0]]
    return Group(label,part,total,unit,part_unit=part_unit)


def count_record(label, clauses, question=""):
    data = "，".join(clauses)
    fraction = re.search(rf"(?<![\d./-])({NUMBER})\s*/\s*({NUMBER})(?![\d./-])", data)
    if fraction and not COUNT_VALUE.search(data[:fraction.start()] + data[fraction.end():]):
        return Group(label, value(fraction[1]), value(fraction[2]))
    clean_data = re.sub(r"(?:型号|货号|编号|代码|第)\s*[-A-Za-z\d.]+(?:型|号|序)?", "", data)
    clean_data = re.sub(r"(?<![A-Za-z0-9])(?=[A-Za-z0-9-]*[A-Za-z])(?=[A-Za-z0-9-]*\d)[A-Za-z0-9-]{3,}(?![A-Za-z0-9])", "", clean_data)
    counts = list(COUNT_VALUE.finditer(clean_data))
    named=bind_named_fields(label,clean_data,counts,question)
    if named is not None:
        return named
    if not counts and NO_SAMPLE.search(data) and not DEFINITION.search(data):
        return Group(label, None, None, unobserved=True)
    if len(counts) > 2:
        counts = [m for m in counts if m["u"]]
    if len(counts) > 2:
        segments = []
        for i,m in enumerate(counts):
            before = clean_data[counts[i-1].end() if i else 0:m.start()].rsplit("，",1)[-1].rsplit(",",1)[-1]
            after = re.split(r"[，,]",clean_data[m.end():counts[i+1].start() if i+1<len(counts) else None])[0]
            segments.append((before,after))
        eligible=[i for i,m in enumerate(counts) if m["u"] not in NON_COUNT_UNITS]
        denominator=[i for i in eligible if DEN.search(segments[i][0]) or TOTAL_HEADER.search(segments[i][0])]
        if len(denominator)==1:
            di=denominator[0]
            options=[i for i in eligible if i!=di and counts[i]["u"]==counts[di]["u"]]
            selected=choose_metric([(i," ".join(segments[i])) for i in options],question)
            if len(selected)==1:
                part=counts[selected[0]]
                return Group(label,value(part["n"]),value(counts[di]["n"]),part["u"])
    if not 1 <= len(counts) <= 2 or any(m["u"] in NON_COUNT_UNITS for m in counts):
        return None
    readings = []
    for i, m in enumerate(counts):
        start = counts[i-1].end() if i else 0
        context = re.split(r"[，,]", clean_data[start:m.start()])[-1]
        readings.append((value(m["n"]), m["u"] or "", bool(DEN.search(context))))
    if len(readings) == 1:
        count, unit, denominator = readings[0]
        if not unit and not MISSING.search(data):
            return None
        if re.search(r"找到|发现|查出|检出|漏|错|缺项|异样|瑕疵",data) and not re.search(r"分母|应检|总(?:数|量)",data):
            denominator=False
        return Group(label, None if denominator else count, count if denominator else None, unit)
    (num1, unit1, den1), (num2, unit2, den2) = readings
    if unit1 and unit2 and unit1 != unit2:
        if den1!=den2:
            return Group(label,num2 if den1 else num1,num1 if den1 else num2,
                         unit1 if den1 else unit2,part_unit=unit2 if den1 else unit1)
        event_units={"处","起","次"}
        if (unit1 in event_units)!=(unit2 in event_units) and re.search(r"核|查|点|检|查看|巡视|覆盖|发现|找到",clean_data):
            first_event=unit1 in event_units
            return Group(label,num1 if first_event else num2,num2 if first_event else num1,
                         unit2 if first_event else unit1,part_unit=unit1 if first_event else unit2)
        return None
    if den1 == den2:
        between=clean_data[counts[0].end():counts[1].start()]
        if re.search(r"其中|内有|中有|中[，,]|里[，,]|内[，,]",between):
            den1,den2=True,False
        else:
            first=clean_data[:counts[0].start()]
            second=re.split(r"[，,]",between)[-1]
            if not (unit1 or unit2) and not re.search(r"分子|分母|其中|总数|总量|合计|共计",first+second):
                return None
            conventional = re.compile(r"分母|总(?:数|量|计|件|笔|人|户|例|次|样本|箱|份|单|批|宗|台)|样本量|共计|合计|抽[检查]|受检|受理量|接单量|登记量|全部|总共|共")
            if bool(conventional.search(first)) != bool(conventional.search(second)):
                den1=bool(conventional.search(first))
                return Group(label,num2 if den1 else num1,num1 if den1 else num2,unit1 or unit2)
            scores=(metric_score(first,question),metric_score(second,question))
            if scores[0] == scores[1]:
                return None
            den1=scores[0]<scores[1]
    return Group(label, num2 if den1 else num1, num1 if den1 else num2, unit1 or unit2)


def text_rows(source, question=""):
    # Bind clauses before interpreting the numbers, including later mentions by the same group.
    text = re.sub(r"[，,]\s*(?=[A-Za-z一-鿿]{1,9}[：:])", "；", source)
    records = {}
    active = None
    for sentence in re.split(r"[。；;\n]+", text):
        line = sentence.strip(" \t-*•")
        if not line or "|" in line:
            active = None
            continue
        if crosscheck_note(line):
            active = None
            continue
        if WEIGHT.search(line):
            line = "，".join(c for c in re.split(r"[，,]", line) if not WEIGHT.search(c))
            if not line:
                continue
        label, data = named_record(line, records)
        if label and not SKIP_LABEL.search(label):
            active = label
            records.setdefault(label, []).append(data)
        elif active and (CONTINUATION.search(line) or (not label and COUNT_VALUE.search(line)
                and not re.search(r"原件|全体|总的来看|参照|背景|附注|另有|别处|另一项|旧稿|例如",line)
                and (metric_score(line,question) or re.match(rf"(?:{NUMBER})\s*(?:{COUNT_UNIT})",line)
                     or re.match(r"合格|达标|返修|错|漏|异常|实际|登记|共计|送检",line)))):
            records[active].append(line)
        else:
            active = None
    return [row for label, clauses in records.items() if (row := count_record(label, clauses, question))]


def rate(group):
    if group.different_units or group.part is None or group.total is None or group.total <= 0 or not 0 <= group.part <= group.total:
        return None
    return group.part * 100 / group.total


def crosscheck_note(sentence):
    """A reconciliation across lists belongs to the intersection, never to a third cohort."""
    checking = re.search(r"(?:对照|按|比对|核对|核验|核查|逐一对|逐项对|逐条对).{0,14}(?:编号|[一-鿿]号|单号|档号|编码|标识|号码|序列号|户号|账号|批号|两(?:册|表|组|份|张))",sentence)
    relation = re.search(r"交集|重[合叠]|组间重复|重复对象|两[边册表单组簿份张班批站栏页排].{0,9}(?:都|同时|共同|重复|相同|同一个)|同时.{0,9}(?:两[张份个册组班批边栏排]|出现)|(?:同一|同个)[对象人户件].{0,12}两",sentence)
    return bool(relation or checking and re.search(r"两|同时|相同|同一|共有|共同|交集|重[合复叠]|两次出现",sentence))


def disjoint_statement(clause):
    unique=re.compile(r"(?:各(?:库|组|仓|店|批|部门|单位)|组间|库间|各组之间)(?:相互|互相|互|彼此|均)?(?:不重复|不重叠|互斥)|两组(?:完全)?互斥|各(?:自)?只计入一组|(?:只|仅)(?:归|计|入)(?:入)?一组|(?:两组|两册|组间|跨组).{0,4}(?:不重叠|没有交集|已(?:经)?去重)|(?:经|已).{0,9}(?:比对|核对|核实|复核).{0,9}(?:无|没有)重复")
    uncertain=re.compile(r"是否|假定|假设|不知|若|无法|不能|可能|未确认|未核|未知|待核|不清|尚待|无法证明")
    return bool(unique.search(clause) and not uncertain.search(clause))


def overlap_status(source, question=""):
    clauses = re.split(r"[。，；;\n]", source)
    unresolved = re.search(r"(?:可能|允许|发现|仍有|尚有|存在|未排除|是否).{0,9}(?:重复|重叠|交叉)|非互斥|不互斥", source)
    if unresolved:
        return "unknown"
    if any(disjoint_statement(clause) for clause in clauses):
        return None
    if re.search(r"(?:未|待|需|再|要|尚|得|须|没有).{0,8}去重|去重.{0,10}(?:前|未|待|不清)|非互斥|不互斥|(?:可能|是否|允许|存在|有|有无).{0,8}(?:同一|同名|重复|重[合叠]|交[叉叠])|(?:同一|重复|重叠|重合|交叉).{0,18}(?:未知|待|未|不清|不详|难以)|允许跨组|重复[计登纳]|重复入组|组间重[合叠复]|两组(?:有)?(?:交集|重合|重复|重叠)|(?:未|缺|无|没有).{0,12}(?:逐[份条笔件]标识|唯一标识|重复(?:通过|合格|命中|件数|个数)|重合(?:总数|部分|数量))", source):
        return "unknown"
    if re.search(r"去重|按(?:唯一|不同的?|独立的?)(?:人|对象|档案|账户|个体|户|份数)|是否(?:跨组)?重复",question) and not re.search(r"(?:两组之间|跨组|合并后|全量)(?:均|都)?(?:已(?:经)?)去重|每(?:人|件|户)只(?:归|计|入)一组",source):
        return "unknown"
    # A unique-person/object estimate or an unresolved cross-register identity requires positive evidence.
    if re.search(r"唯一|独立(?:人|户|档|个体|对象)|不同(?:的)?(?:人|户|档案|对象)|同(?:一|个|份|本|件)(?:个)?(?:人|户|档|对象|卷|封套|样本)|重复|重[合叠号]|去重|交集|交叉|对码|逐条(?:查|对|核)|匹配号|重编|尚.{0,12}核对",source+"\n"+question):
        return "unknown"
    registers=re.search(r"名册|名簿|清册|底册|台[账帐]|账本|登记簿|清单|名单|两册|两本|两个名录|档案|档号|流水号|两张表|两份表|两个季度|两季",source+"\n"+question)
    if registers and (POOL.search(question) or re.search(r"全年|跨.{0,4}期|不同档案|每个档|总的|总率",question)) and not re.search(r"仅(?:按|算|计).{0,6}(?:登记|观察|记录)(?:条|行|次)数",question):
        return "unknown"
    return None


def intersection_counts(source):
    total = re.search(rf"(?:两组(?:的)?(?:交集|重合|重复|重叠)(?:对象)?|组间重复对象|重合对象)(?:总数|人数|个数|数)?\s*(?:共有|共|为|有|是)?\s*({NUMBER})", source)
    hits = re.search(rf"(?:重复(?:达标|命中|通过|合格|退单)(?:对象|者)?|(?:重合|重复)对象中(?:达标|命中|通过|合格)(?:者)?)(?:总数|人数|个数|数)?\s*(?:共有|共|为|有|是)?\s*({NUMBER})", source)
    counted = value(total[1]) if total else None
    overlap_hits = value(hits[1]) if hits else None
    seen_crosscheck=False
    for segment in re.split(r"[。；;\n]+",source):
        segment=segment.strip()
        follow=seen_crosscheck and re.match(r"其中|这(?:些|部分)|交集内|重复(?:对象)?中|两边都|重合者中",segment)
        seen_crosscheck=bool(crosscheck_note(segment) or follow)
        if not seen_crosscheck:
            continue
        for clause in re.split(r"[，,、]",segment):
            if re.search(r"多少|尚未|未核|不详|没有.{0,8}记录|没人记录|未知|未统计|未登记",clause):
                continue
            numerical=[m for m in COUNT_VALUE.finditer(clause) if m["u"] and m["u"] not in NON_COUNT_UNITS]
            for i,m in enumerate(numerical):
                preceding=clause[:m.start()]
                following=clause[m.end():numerical[i+1].start() if i+1<len(numerical) else None]
                contextual=preceding+" "+following
                subset = bool(re.search(r"其中|当中|交集(?:里|中|内)|重(?:合|叠|复)(?:对象|者)?(?:里|中|内)|重复(?:命中|通过|合格|达标|记为)|均(?:被)?标|都(?:被)?(?:标|记为|判)|两边都(?:合格|[标记])",contextual))
                if subset and (counted is not None or re.search(r"重复(?:命中|通过|合格|达标)",contextual)):
                    if overlap_hits is None:overlap_hits=value(m["n"])
                elif counted is None:
                    counted=value(m["n"])
    return counted,overlap_hits


def population_weights(source, groups):
    weights = {}
    for clause in re.split(r"[。，,；;\n]+", source):
        weight = WEIGHT.search(clause)
        if not weight:
            continue
        labels = [g.label for g in groups if g.label in clause[:weight.start()]]
        if len(labels) != 1 or labels[0] in weights:
            return {}
        weights[labels[0]] = value(weight[1])
    if len(weights) != len(groups) or sum(weights.values()) != 100 or any(v < 0 for v in weights.values()):
        return {}
    return weights


def reference_group(groups, question):
    for group in groups:
        label = re.escape(group.label)
        if re.search(rf"(?:以|拿|用|把)\s*{label}(?:的(?:比例|占比|比率))?\s*(?:作为|作|当作|为|当)(?:参照|参考|基准|基数|基线|对照|标准|准)|(?:相对(?:于)?|相较(?:于)?|相比于)\s*{label}|(?:与|跟|和|同)\s*{label}\s*相比|{label}\s*(?:作为|作|为|是)(?:参照|基准|基数|对照)", question):
            return group
    return None


def comparison_pairs(groups, question):
    if ONLY_RATES.search(question):
        return []
    named = [g for g in groups if g.label in question]
    if len(named) < 2:
        for a, b in combinations(groups, 2):
            if len(a.label) < 2 or len(b.label) < 2 or a.label[-1] != b.label[-1]:
                continue
            left, right = re.escape(a.label[:-1]), re.escape(b.label[:-1])
            if re.search(rf"(?:{left}\s*[、与和]?\s*{right}|{right}\s*[、与和]?\s*{left})(?:两|两者|两地)?(?:{re.escape(a.label[-1])}|差|比|相)", question):
                named = [a, b]
                break
    requested = CMP.search(question)
    chosen = named if len(named) >= 2 else groups if requested or len(groups) == 2 else [g for g in groups if rate(g) is not None]
    if re.search(r"(?:已知|完整|可算|可核算)(?:的)?(?:组|两组|部分).{0,8}(?:之间|比较|相差)", question):
        chosen = [g for g in chosen if rate(g) is not None]
    ref = reference_group(chosen, question)
    if ref:
        return [(ref, other) for other in chosen if other != ref]
    pairs = combinations(chosen, 2) if len(chosen) <= 5 or "两两" in question else [(chosen[0], g) for g in chosen[1:]]
    result = []
    for a, b in pairs:
        left, right = re.escape(a.label), re.escape(b.label)
        suffix=0
        while (suffix+1 < min(len(a.label),len(b.label))
               and a.label[-suffix-1]==b.label[-suffix-1]):
            suffix+=1
        if suffix:
            left=f"(?:{left}|{re.escape(a.label[:-suffix])})"
            right=f"(?:{right}|{re.escape(b.label[:-suffix])})"
        if re.search(rf"{left}\s*(?:(?:的)?(?:比率|比例|占比))?\s*比\s*{right}", question):
            a,b = b,a
        elif re.search(rf"{right}\s*(?:(?:的)?(?:比率|比例|占比))?\s*比\s*{left}", question):
            pass
        elif re.fullmatch(BEFORE, b.label) and re.fullmatch(AFTER, a.label):
            a,b = b,a
        result.append((a,b))
    return result


def rate_report(groups, question, source, *, pool=False, compare=False, audit=None):
    result, known = [], []
    def add(requirement, line, complete=True):
        result.append(line)
        if audit is not None:
            audit.append((requirement, line, complete))

    for g in groups:
        percentage = rate(g)
        if g.different_units and g.part is not None and g.total is not None and g.total>0:
            frequency = g.part/g.total
            line=(f"{g.label}　{display(g.part)}{g.part_unit} ÷ {display(g.total)}{g.unit} = "
                  f"{display(frequency)} {g.part_unit}/{g.unit}，即 {display(100*frequency)} {g.part_unit}/百{g.unit}。"
                  f"这是事件频数。要报受影响{g.unit}占比，还须知道至少一处事件所涉及的不同{g.unit}数。")
            add(f"{g.label}的事件频数",line)
            if re.search(r"比例|占比|百分比|多少.{0,2}有|(?:错|异常|合格|受影响).{0,2}率",question):
                add(f"{g.label}的受影响对象占比",f"{g.label}受影响对象占比待核，分子应按不同{g.unit}去重。",False)
            continue
        if g.unobserved:
            line = f"{g.label}本期没有可核的观测样本，分母为空，本组比例无定义，不能把它记为 0%。"
        elif g.total == 0:
            line = f"{g.label}的分母为零，本组比例无定义。"
        elif g.part is None:
            line = f"{g.label}的分子待核，本组比例及涉及本组的差值待核。"
        elif g.total is None:
            comparison_unit = next((s.unit for s in groups if s.different_units and s.part_unit==g.unit),None)
            if comparison_unit:
                line=f"{g.label}已记 {display(g.part)}{g.unit}事件。缺的是本组实际检查的{comparison_unit}数，分母待核，本组事件频数待核。"
            else:
                line = f"{g.label}已记分子 {display(g.part)}{g.unit}，所选原件未给出可配对的分母，本组比例及涉及本组的差值待核。"
        elif percentage is None:
            line = f"{g.label}的分子 {display(g.part)}、分母 {display(g.total)} 无法给出有效占比。"
        else:
            line = f"{g.label}　{display(g.part)} ÷ {display(g.total)} = {display(percentage)}%。"
            known.append((g,percentage))
        add(f"{g.label}的比例", line, percentage is not None or bool(re.search(r"可算|能算|哪些|是否|已知组|完整组", question)))

    if (len(groups) == 1 and CMP.search(question) and not ONLY_RATES.search(question)
            and (ASK.search(question) or re.search(r"几个点|差几", question))):
        add("比较所需的另一组原值",
            f"只核到{groups[0].label}的一组记录，组间百分点差待核，还需另一组同口径的分子和分母。", False)
    for a, b in comparison_pairs(groups, question):
        av, bv = rate(a), rate(b)
        title = f"{b.label}相对{a.label}的百分点差"
        if (a.different_units and b.different_units and a.unit==b.unit and a.part_unit==b.part_unit
                and all(g.part is not None and g.total is not None and g.total>0 for g in (a,b))):
            delta=(b.part/b.total-a.part/a.total)*100
            add("两组事件频数差",f"以{a.label}为参照，{b.label}每百{b.unit}事件频数{'减少' if delta<0 else '增加' if delta>0 else '相差'} {display(abs(delta))} {b.part_unit}。")
            continue
        if a.different_units or b.different_units:
            pending="、".join(g.label + ("的分母" if g.part is not None else "的事件计数" if g.total is not None and g.total>0 else "的分子与分母")
                             for g in (a,b) if g.part is None or g.total is None or g.total<=0)
            if pending:
                add("事件频数的组间差",f"组间频数差待核，须补齐{pending}。",False)
            else:
                add("事件频数的组间差","两组的单位或事件口径不同，组间频数差待核。",False)
            continue
        if av is None or bv is None:
            pending = "、".join(g.label for g in (a,b) if rate(g) is None)
            add(title, f"以{a.label}为参照，{b.label}与{a.label}的百分点差待核，须先补齐{pending}的同口径计数。", False)
            continue
        if a.unit and b.unit and a.unit != b.unit:
            add(title, f"{a.label}与{b.label}的计量单位不同，百分点差待核。", False)
            continue
        delta = bv-av
        if delta:
            magnitude = display(abs(delta))
            if magnitude == "0":
                magnitude = format(type(delta)(format(abs(delta), ".4g")), "f").rstrip("0")
            signed = ("+" if delta > 0 else "−") + magnitude
            words = f"{b.label}比{a.label}{'高' if delta>0 else '低'} {magnitude} 个百分点"
        else:
            signed, words = "0", f"{a.label}与{b.label}比例相同，相差 0 个百分点"
        exact = (av == type(av)(display(av)) and bv == type(bv)(display(bv))
                 and abs(delta) == type(delta)(signed.lstrip("+−")))
        symbol = "=" if exact else "≈"
        line = f"以{a.label}为参照，{words}（{display(bv)}% − {display(av)}% {symbol} {signed} 个百分点）。"
        add(title, line)
        if re.search(r"相对(?:变化|降幅|增幅|下降|增加|提升)|增幅|降幅", question):
            if av:
                add(f"以{a.label}为基数的相对变化", f"以{a.label}为基数，{b.label}相对{'下降' if delta<0 else '上升' if delta>0 else '变化'} {display(abs(delta)*100/av)}%。")
            else:
                add(f"以{a.label}为基数的相对变化", f"{a.label}的比例为零，相对变化率无定义。")
    restricted = bool((SAMPLE_DESIGN.search(source) or WEIGHT.search(source)) and POPULATION.search(question + source))
    overlapping = overlap_status(source,question) if len(known)>1 else None
    if len(known)>1 and any(crosscheck_note(s) for s in re.split(r"[。；;\n]",source)):
        counts=intersection_counts(source)
        if counts!=(None,None):overlapping="reconciled"
    if pool or POOL.search(question) or restricted or overlapping and not ONLY_RATES.search(question):
        if overlapping:
            both, both_hit = intersection_counts(source)
            two=len(known)==len(groups)==2 and len({g.unit for g,_ in known if g.unit})<=1
            den_valid=two and both is not None and 0<=both<=min(g.total for g,_ in known)
            hit_valid=two and both_hit is not None and 0<=both_hit<=min(g.part for g,_ in known)
            if den_valid and hit_valid and (both_hit>both or both-both_hit>min(g.total-g.part for g,_ in known)):
                hit_valid=False
            if den_valid:
                first,last=(g.total for g,_ in known)
                d=first+last-both
                add("唯一分母",f"两组重复对象数为 {display(both)}，唯一分母为 {display(first)} + {display(last)} − {display(both)} = {display(d)}。")
            if hit_valid:
                first,last=(g.part for g,_ in known)
                n=first+last-both_hit
                add("唯一分子",f"交集中重复命中数为 {display(both_hit)}，唯一分子为 {display(first)} + {display(last)} − {display(both_hit)} = {display(n)}。")
            if den_valid and hit_valid and both_hit<=both and both-both_hit<=min(g.total-g.part for g,_ in known):
                add("唯一对象的总体比率", f"去重后的总体唯一比率为 {display(n)} ÷ {display(d)} = {display(n*100/d)}%。")
            else:
                missing = [label for count, label in ((both, "组间重复对象数"), (both_hit, "其中重复命中指标的对象数")) if count is None]
                detail = "还缺" + "，以及".join(missing) + "。" if missing else "请核对各组完整计数、交集范围和一致性。"
                add("唯一对象的总体比率", "各组可能重叠。" + detail + "总体分母应扣除重合对象，分子应扣除重合的达标对象。现有记录无法给出去重后的总体唯一比率。",
                    bool(re.search(r"(?:仅|只)?(?:说明)?(?:可否|能否|是否)汇总[。？?]?$",question)) and not re.search(r"唯一|独立|交叉|去重后的|合并率|总体率",question))
        elif len({g.unit for g,_ in known if g.unit}) > 1:
            result.append("各组分母的计量单位不同，汇总比例待核。")
        elif known:
            n, d = sum(g.part for g,_ in known), sum(g.total for g,_ in known)
            labels = "、".join(g.label for g,_ in known)
            empty = [g for g in groups if g.unobserved or g.total == 0]
            only_subset = len(groups)==1 and bool(re.search(r"分别|两(?:个)?[组批班类期站点]|各(?:组|班|批|自)",question))
            scope = ("已观察样本合计" if restricted or empty else "已知组小计" if only_subset else
                     "全组汇总" if len(known)==len(groups) else "已知组小计")
            result.append(f"{scope}（{labels}）　{display(n)} ÷ {display(d)} = {display(n*100/d)}%。")
            if empty:
                names = "、".join(g.label for g in empty)
                result.append(f"这一合计只涵盖{labels}的有效样本。{names}没有可计入的正分母，不能据此报告其组率或推断其总体。")
            if any(rate(g) is None and not (g.unobserved or g.total == 0) for g in groups):
                result.append("全体汇总比例仍需补齐其余组的同口径计数。")
        else:
            result.append("全体汇总比例待补各组同口径的分子和分母。")
        if restricted and not overlapping:
            weights = population_weights(source, groups)
            if weights and len(known) == len(groups):
                terms = [f"{g.label} {display(r)}% × {display(weights[g.label])}%" for g, r in known]
                estimate = sum(r * weights[g.label] / 100 for g, r in known)
                add("按总体构成的估计", f"按原件给的总体权重估计：{' + '.join(terms)} = {display(estimate)}%。该估计仍取决于各层抽样是否有代表性。")
            else:
                add("总体比例的适用范围", "分层样本的合计仅说明已抽样本。总体比例需要各组在总体中的实际数量或权重。各层比率或权重未核全时，不能直接用样本合计率代表总体。")
    if any(rate(group) is not None for group in groups):
        for clause in re.split(r"[。，,、；;\n]",source):
            clause=clause.strip()
            if (re.search(r"未填|未记|未抄|未录|未报|未统计|缺失|未知|不详|待补",clause)
                    and len(clause)<=65 and not re.search(r"分母|基数|总体|权重|名册|唯一|重复|去重|合并|总量|总数",clause)
                    and (not metric_score(clause,question) or re.search(r"次要|另列|单列|作背景|留作背景",question))):
                result.append(f"材料另记“{clause}”。这项是另一指标，不能加进所问指标的分子，保留待核。")
    return result


def quoted_in_group(field, label, labels, source, question):
    if field is None:
        return True
    text = question if field.get("from") == "question" else source
    quote = field["quote"]
    label_pattern = "|".join(re.escape(x) for x in sorted(set(labels),key=len,reverse=True))
    marks = list(re.finditer(label_pattern,text))
    for index,match in enumerate(marks):
        if match.group() == label:
            end = marks[index+1].start() if index+1 < len(marks) else len(text)
            if quote in text[match.start():end]:
                return True
    # In a transposed table, bind the number to the column bearing this group name.
    header = None
    for line in text.splitlines():
        if "|" not in line:
            continue
        cells = [x.strip() for x in line.strip().strip("|").split("|")]
        if label in cells:
            header = cells.index(label)
        elif header is not None and header < len(cells) and quote in line and bare_number(cells[header]) == value(field["value"]):
            return True
    return False


def from_source(source, question, audit=None):
    if not ASK.search(question) and not CMP.search(question) and not re.search(r"每百|频[数率次]|密度|去重|唯一|分别算|每组算",question):
        return []
    groups = table_rows(source, question) or text_rows(source, question)
    if not groups or len({g.label for g in groups}) != len(groups):
        return []
    return rate_report(groups, question, source, audit=audit)
