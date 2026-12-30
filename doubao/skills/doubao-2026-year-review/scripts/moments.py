"""Local writing leads indexed by position in the ID-free directory."""
from collections import Counter
from datetime import datetime
import json
import re

from activity import HOUR, MINUTE
from special_days import WEEK, calendar_caption
from compact import require
from stories import equal_gap
from titles import inserted
from tracks import compare


def local_rows(work):
    """Use only the ID-free local snapshot already verified for this review."""
    with (work/'directory.jsonl').open(encoding='utf-8') as data:
        for line in data:
            stamp,title = json.loads(line)
            yield datetime.fromisoformat(stamp),title,len(stamp)


def writing_facts(rows,s):
    """Dates and objective fallbacks only. Editorial suitability needs human judgement."""
    days = Counter(t.date() for t,_,_ in rows)
    require(len(days)==s['dayCount'] and len(rows)==s['valid'], '请核对本次目录及天数')
    months = Counter(d.month for d in days)
    placeholder=re.compile(r'(?:[\W_\d]*|新对话|空白(?:文件|文档)?|匿名|无标题|(?:能力)?测试)')
    usable=sum(not placeholder.fullmatch(title.strip()) for _,title,_ in rows)
    weekdays=Counter(WEEK[day.weekday()] for day in days)
    result=dict(dayline=calendar_caption(s),
                monthDays=dict(sorted(months.items())),weekdayWeeks=dict(weekdays),
                onlyPlaceholders=bool(rows) and not usable,usableCount=usable)
    if s['valid']<30:
        return result
    peaks=[d.isoformat() for d,n in sorted(days.items()) if n==s['opened']]
    require(peaks and len(peaks)==s['peakTies'] and peaks==s.get('peakDates',peaks),
            '请核对本轮单日数字')
    result.update(peakDates=peaks,peakPercent=round(100*s['opened']/s['valid'],1),
                  categoryLine='、'.join(f'{k}{v:.1f}%' for k,v in s['categories']) or '暂无')
    return result


_SKIP_LETTER = re.compile(
    r'测试|安装|报错|下载|空白|https?://|新对话|占卜|星座|星盘|命盘|运势|算命|病历|就诊|处方|证件号|身份证|薪资|招聘|筛选岗位|姓名|内部产品')
_LETTER_DETAIL = re.compile(
    r'\d+\s*(种|套|篇|版|份|段|张|组|场|页|人|条|个|行|轮|字|分钟)|面向|适合|适用|针对|用于|按.+分|改成|做成|'
    r'保留|分别|不同|对比|对照|同时|区分|不要|仅限|不超过|简化|精简|通俗|直观')


def letter_leads(rows):
    """Return local offsets only. Similar wording is a lead for editorial review."""
    titles=[title.strip() for _,title,_ in rows]
    counts=Counter(titles)
    singles=[]
    groups={}
    for i,title in enumerate(titles):
        if (len(title)<6 or counts[title]!=1 or _SKIP_LETTER.search(title)
                or not _LETTER_DETAIL.search(title)):
            continue
        singles.append(i)
        key=re.sub(r'\d+','#',title)
        for gram in {key[j:j+3] for j in range(len(key)-2)}:
            offsets=groups.setdefault(gram,[])
            if len(offsets)<=6:
                offsets.append(i)
    matches=sorted({tuple(ids) for ids in groups.values()
                    if 2<=len(ids)<=6 and len({rows[i][0].date() for i in ids})>1})
    return dict(letterGroups=[list(ids) for ids in matches[:15]],letterSingles=singles[:35])


def hints(rows, s):
    """Return positions and calendar facts, never original titles in the receipt."""
    result=writing_facts(rows,s)
    if s['valid']<30:
        return result
    result.update(letter_leads(rows))
    peaks=set(result['peakDates'])
    first_last={}
    by_hour=Counter()
    for i,(t,_,precision) in enumerate(rows):
        day=t.date().isoformat()
        if day in peaks:
            first_last.setdefault(day,[i,i])[1]=i
        if precision>=HOUR:
            by_hour[t.hour]+=1
    result.update(peakOffsets=first_last,period=s['period'],periodWeeks=s.get('periodWeeks'))
    if s.get('timePrecision')!='day':
        result['hourCounts']=dict(sorted(by_hour.items()))
        result['rareHourOffsets']=[i for i,(t,_,_) in enumerate(rows) if by_hour[t.hour]==min(by_hour.values())][:24]
    # The original local leads are optional. A matching pattern alone proves nothing.
    equal,additions,together=[],[],[]
    for i,(t,title,precision) in enumerate(rows):
        if not i:
            continue
        prev,old,other=rows[i-1]
        if prev.date()!=t.date():
            continue
        if min(other,precision)>=MINUTE:
            gap=(t.hour-prev.hour)*60+t.minute-prev.minute
            if not gap and t.date().isoformat() in peaks and len(together)<12:
                together.append([i-1,i])
            if i>=2 and rows[i-2][2]>=MINUTE and len(equal)<12 and equal_gap(rows,i,gap):
                equal.append(dict(offsets=[i-2,i-1,i],clockMinutes=gap))
        n=inserted(old.strip(),title.strip())
        if n and len(additions)<12:
            additions.append(dict(addedChars=n,**compare(rows,i-1,i)))
    result.update(peakSameMinute=together,equalGaps=equal,addedWords=additions)
    return result
