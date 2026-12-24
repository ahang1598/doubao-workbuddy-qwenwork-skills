"""Derive per-item cost and time-based throughput from the same scoped workload."""
from itertools import combinations
import re

from source_math import NUMBER, SCALES, VALUE, dimension, display, value

PER_UNIT = re.compile(r"每(?:一|个)?[\u3400-\u9fffA-Za-z]|单位(?:用时|时长|成本|重量|工时|处理量)|[件单人台箱块]均|平均每|(?:件|块|箱|单|台)/小时|产能|吞吐")
TIME = r"小时|分钟|毫秒|秒|工时"
WORK_UNITS = sorted(set(("托盘 台次 人次 批次 户次 人天 册 本 卷 托 篮 筐 笼 桶 袋 包 票 枚 宗 盘 封 组 批 件 单 次 条 张 台 笔 份 箱 套 辆 户 块 片 板 瓶 盒 株 柜 车 罐 方 米 项 只 个 床 捆 盏 幅 支 人 名").split()), key=lambda u:(-len(u),u))
ITEM = "|".join(WORK_UNITS)
COUNT = re.compile(rf"(?P<n>{NUMBER})\s*(?P<u>{ITEM})")
THROUGHPUT = re.compile(rf"每(?:个|一)?(?P<u>{TIME})|/\s*(?P<slash>{TIME})|(?P<capacity>小时产量|时产|单位工时处理量|每工时)")
MEASURE_WORD = re.compile(r"累计|一共|合计|实际|共用|共耗|用时|耗时|总计|总时长|总工时|总耗时|耗费|总费用|总成本|共处理|共完成|清点耗时|处理了?|运送|搬运|包装|清理|作业|共")
DIMS = (("时间",r"时长|用时|耗时|工时|时间|分钟|小时|秒|耗了多久|多久"),("金额",r"单价|费用|花费|成本|金额|元"),("质量",r"重量|质量|公斤|千克|克|吨"),("长度",r"长度|距离|里程|公里|米"))
DIM_NAMES = {"时间":"用时","金额":"费用","质量":"重量","长度":"距离"}
EXCLUDE = re.compile(r"未计入|不计入|不用计|不计(?:入|作|在)|[不未]纳入|不含|另[列记计有用耗]|单列|不参与|扣除|剔除|排除|无关|另算|单独记")
LABEL = re.compile(r"^\s*([^：:，,。；;]{1,20})\s*[:：]")
CONT = re.compile(r"^(?:其中|该(?:组|班|期)|共(?:计|处理|完成|包装|计入)?|处理量|工作量|用时|耗时|总耗时|总时长|总工时|处理|送达|运送|搬运|完成)")


def requested_unit(source, question):
    # Match the object's whole counter. A prefix of a clock or currency unit is never a workload unit.
    seen = {m["u"] for m in COUNT.finditer(source)}
    direct = [u for u in WORK_UNITS if re.search(rf"每(?:一|个)?{u}|(?:单|逐){u}|{u}均|(?:每个|每一个){u}|{u}\s*/", question)]
    if direct:
        return next((u for u in direct if u in seen), direct[0])
    named = [u for u in WORK_UNITS if u in seen and re.search(rf"(?:几|多少|以|按|若干){u}|{u}数|{u}\s*/", question)]
    if named:
        return named[0]
    if len(seen) == 1:
        return next(iter(seen))
    return None


def work_label(line):
    marked = LABEL.match(line)
    if marked:
        return marked[1].strip()
    label = re.split(r"[，,]", line, maxsplit=1)[0]
    label = re.split(NUMBER, label, maxsplit=1)[0]
    label = MEASURE_WORD.split(label, maxsplit=1)[0]
    return label.strip(" \t#，,：:。")[:24]


def report(source, question, audit):
    if not PER_UNIT.search(question):
        return []
    throughput = THROUGHPUT.search(question)
    kind = next((name for name, phrase in DIMS if re.search(phrase, question)), None)
    if kind is None:
        kinds = {dimension(m["u"]) for m in VALUE.finditer(source)} & set(DIM_NAMES)
        if len(kinds) != 1:
            return []
        kind, = kinds
    unit_count = requested_unit(source, question)
    if not unit_count or (not throughput and unit_count not in question):
        return []
    count = re.compile(rf"(?<![\d.])({NUMBER})\s*{unit_count}")
    records, excluded = [], []
    # Keep unlabelled continuations with their owner. A new labelled record starts a new workload.
    for para in re.split(r"[。；;\n]+", source):
        para = para.strip(" \t-*#")
        if not para or "|" in para:
            continue
        retained = []
        for part in re.split(r"[，,](?!\d{3}(?:\D|$))", para):
            if EXCLUDE.search(part):
                excluded.append(part)
                if len(retained)==1 and not (count.search(retained[0]) or LABEL.match(retained[0])) and not re.search(NUMBER, part):
                    excluded.insert(len(excluded)-1,retained.pop())
            else:
                retained.append(part)
        line = "，".join(retained)
        if not line:
            continue
        if records and CONT.match(line) and not LABEL.match(line):
            records[-1] += "，" + line
        else:
            records.append(line)
    results, notes = [], []
    original_time = THROUGHPUT.sub("", question)
    if kind == "时间":
        numerator_unit = next((u for u in ("毫秒","分钟","小时","秒") if u in original_time),None)
        if not numerator_unit and throughput:
            numerator_unit = "分钟"
    else:
        numerator_unit = next((u for u in sorted(SCALES,key=len,reverse=True) if dimension(u)==kind and u in question),None)
    clock = (throughput["u"] or throughput["slash"] or "小时") if throughput else None
    if clock == "工时":
        clock = "小时"
    left_ask = bool(re.search(rf"每(?:一|个)?{unit_count}|单{unit_count}|{unit_count}均|{unit_count}(?:的)?(?:耗时|用时)|(?:分钟|小时|秒)/{unit_count}|单位(?:工时|用时|时长|成本)", question)) or not throughput
    def add(label, line, complete=True):
        notes.append(line)
        if audit is not None:
            audit.append((label,line,complete))
    for line in records:
        amounts = [m for m in VALUE.finditer(line) if dimension(m["u"])==kind]
        counts = list(count.finditer(line))
        if not amounts and not counts:
            continue
        if len(amounts)!=1 or len(counts)!=1:
            if len(amounts)==1 or len(counts)==1:
                who=work_label(line) or "该记录"
                add(who+"的单位量",f"{who}的总{DIM_NAMES[kind]}和处理量尚未成对，须核对该组的{unit_count}数和对应总量，单位量待核。",False)
            continue
        m=amounts[0]; raw=value(m["n"]);volume=value(counts[0][1]);who=work_label(line) or f"第{len(results)+1}条记录"
        u=numerator_unit or m["u"];normalized=raw*SCALES[m["u"]][1]/SCALES[u][1]
        if volume<=0 or normalized<=0:
            if volume>0 and normalized==0 and left_ask:
                add(who+"的单位量",f"{who}每{unit_count}{DIM_NAMES[kind]}　0{u} ÷ {display(volume)}{unit_count} = 0 {u}/{unit_count}。")
            else:
                add(who+"的单位量",f"{who}缺少可用的正分母，单位量待核。",False)
            if clock:add(who+"的处理量",f"{who}每{clock}处理量需要大于零的总时长。",False)
            continue
        per=normalized/volume
        if left_ask:
            add(who+"的单位量",f"{who}每{unit_count}{DIM_NAMES[kind]}　{display(normalized)}{u} ÷ {display(volume)}{unit_count} = {display(per)} {u}/{unit_count}。")
        if clock and kind=="时间":
            duration=raw*SCALES[m["u"]][1]/SCALES[clock][1]
            add(who+"的单位时间产量",f"{who}每{clock}处理量　{display(volume)}{unit_count} ÷ {display(duration)}{clock} = {display(volume/duration)} {unit_count}/{clock}。")
        results.append((who,per,u))
    if left_ask:
        for (a,av,u),(b,bv,v) in combinations(results,2):
            delta=bv*SCALES[v][1]/SCALES[u][1]-av
            direction="减少" if delta<0 else "增加" if delta>0 else "相差"
            add(a+"与"+b+"单位量之差",f"以{a}为参照，{b}每{unit_count}{DIM_NAMES[kind]}{direction} {display(abs(delta))} {u}/{unit_count}。")
    if results and kind=="时间":
        notes.append(f"总时长同时受处理量影响。比较效率应使用同口径的每{unit_count}用时，并核对作业条件。")
    if excluded and results:
        notes.append("单独记录的项目按原件排除："+"，".join(dict.fromkeys(excluded))+"。")
    if not notes:
        add("单位量的操作数",f"须核对各组同范围的总{DIM_NAMES[kind]}和处理量，单位量待核。",False)
    return notes
