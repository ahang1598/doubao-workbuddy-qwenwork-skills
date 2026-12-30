"""Bind chart labels and their captions to the same verified snapshot."""
from datetime import date
import re
import unicodedata

from activity import HOUR, MINUTE
from special_days import WEEK, calendar_caption


def _norm(text):
    return unicodedata.normalize('NFKC',text).casefold().strip()


def _caption(text):
    text=re.sub(r'\s+','',_norm(text))
    text=re.sub(r'(?:礼拜|星期)(?=[一二三四五六日天])','周',text).replace('周天','周日')
    # Spoken dates and counts, e.g. 十月一日 and 十二个周四.
    def numeral(match):
        digits=match[0].translate(str.maketrans('零一二三四五六七八九两','01234567892'))
        a,ten,b=digits.partition('十')
        return str(int(a or 1)*10+int(b or 0)) if ten else digits
    return re.sub(r'(?<!周)(?:[一二两三四五六七八九]?十[一二三四五六七八九]?|[零一二两三四五六七八九])'
                  r'(?=个?(?:[月号周点次]|星期)|[日天](?![里中]))',numeral,text)


_WEEKDAY=re.compile(r'周[一二三四五六日]')
_DATE=re.compile(r'(?<!\d)(\d{1,2})月(?:(\d{1,2})[日号])?[,(]?(?:这天)?(?:是个?|刚好是|正好是|恰逢)?(周[一二三四五六日])?')
_TIMES=re.compile(r'(?:聊(?:了|过)?|开聊|开了|见了|说了|来了|一共|总共)(\d+)次|(\d+)次(?:新?对话|聊天|开聊|见面)')


def _dates_match(text,dates):
    """A date and adjacent weekday must refer to the same observation."""
    available={WEEK[t.weekday()] for t in dates}
    if not set(_WEEKDAY.findall(text)) <= available:
        return False
    return all(any(t.month==int(m) and (not d or t.day==int(d)) and
                   (not weekday or WEEK[t.weekday()]==weekday) for t in dates)
               for m,d,weekday in _DATE.findall(text))


def _count_matches(text,count):
    return all(int(a or b)==count for a,b in _TIMES.findall(text))


def _frequency(text,dates,weekly):
    counts=re.findall(r'(\d+)(?:天|个?(?:周|星期|礼拜))',text)
    if not dates or any(int(n)!=len(dates) for n in counts):
        return False
    if re.search(r'连续|连着|没缺席|没落下',text):
        return (max(dates)-min(dates)).days==(7 if weekly else 1)*(len(dates)-1)
    return True


def _topic(heading,name,caption,evidence,s):
    text=_caption(caption)
    # Shares always use the displayed, normalized category distribution.
    shares={f'{label}{pct:.1f}%' for label,pct in s['categories']}
    valid=all(any(text[:match.end()].endswith(share) for share in shares)
              for match in re.finditer(r'\d+(?:\.\d+)?%',text))
    if heading=='我们常聊的事':
        key=_norm(name)
        mentions=[t.date() for t,title,_ in evidence['rows'] if key and key in _norm(title)]
        dates=set(mentions)
        if len(dates)>=2 and not evidence['onlyPlaceholders']:
            span=(max(dates)-min(dates)).days
            spans=re.findall(r'(?:相隔|间隔|前后|跨度|隔了|过了|跨了|横跨)(?:了|共|整整|有)?(\d+)天',text)
            if not (valid and _dates_match(text,dates) and _count_matches(text,len(mentions))
                    and all(int(n)==span for n in spans)):
                caption=f'这一年，最早和最近聊到它的日子相隔{span}天。'
            return heading,name,caption
    # No supported repeat topic. Retain a valid alternate month or weekday.
    month=re.fullmatch(r'(\d{1,2})月',_caption(name))
    weekday=_caption(name)
    mentions=[t.date() for t,_,_ in evidence['rows']
              if (t.month==int(month[1]) if month else WEEK[t.weekday()]==weekday)]
    dates=set(mentions)
    if heading!='我们常见面的日子' or not dates:
        months=evidence['monthDays']
        m=max(months,key=months.get)
        return '我们常见面的日子',f'{m}月',f'这个月，我们见了{months[m]}天。'
    if not (valid and _dates_match(text,dates) and _count_matches(text,len(mentions))
            and _frequency(text,dates,not month)):
        caption=(f'这个月，我们见了{len(dates)}天。' if month else
                 f'有{len(dates)}周，我们在{weekday}见过面。')
    return heading,name,caption


_INTERVAL=re.compile(r'(?<![\d:：])(凌晨|早上|上午|中午|下午|傍晚|晚上|夜里)?'
                     r'(\d{1,2})(?:点|时|[:：]00)?\s*[-–—~至到]\s*'
                     r'(?:次日)?(\d{1,2})(?:点|时|[:：]00)(?![\d分])')
_TIME_HINT=re.compile(r'\d{1,2}(?:[:：]\d{2}|点|时(?:至|到))|凌晨|清晨|早上|上午|中午|下午|傍晚|晚上|深夜|半夜')
_CLOCK=re.compile(r'(?<!\d)(凌晨|早上|上午|中午|下午|傍晚|晚上|夜里)?(\d{1,2})(?::(\d\d)(?!\d)|点(半|\d{1,2}分)?)')
_USUAL=re.compile(r'最常|最爱|最多|最频繁|最热闹|最忙|最集中|高峰|最喜欢|通常|总是')
_EXCEPTION=re.compile(r'偶尔|难得|有[一1][回次天]|最早|最晚|少见|例外|不过|偏偏|却|那天|那次')


def _hour(label,h):
    return h+12 if 1<=h<12 and label in ('下午','傍晚','晚上','夜里','中午') else h


def _clocks(text,actual,primary=None):
    """Check observed times, allowing a real one-off story alongside the peak hour."""
    if not actual:
        return False
    precision=min(p for _,p in actual)
    if precision<HOUR:
        return not _TIME_HINT.search(text)
    hours={t.hour for t,_ in actual}
    observed={(t.hour,t.minute) for t,_ in actual}
    common=primary is not None and _USUAL.search(text) and not _EXCEPTION.search(text)
    for clause in re.split(r'[,。!?、]',text):
        usual=common or (primary is not None and _USUAL.search(clause))
        for match in _INTERVAL.finditer(clause):
            label,a,b=match.groups()
            left=_hour(label,int(a))
            right=int(b)
            if left!=int(a) and right<=12:
                right+=12
            if left==23 and right==0:
                right=24
            if right==left+1:
                if left not in hours or (primary is not None and left!=primary and
                                         (usual or not _EXCEPTION.search(text))):
                    return False
            elif usual or not (0<=left<right<=24 and any(left<=h<right for h in hours)):
                return False
        rest=_INTERVAL.sub(' ',clause)
        if precision<MINUTE and re.search(r'\d+分(?:钟)?|\d+点(?:半|[一二三四五六七八九十\d])',rest):
            return False
        for label,h,m,words in _CLOCK.findall(rest):
            hour=_hour(label,int(h))
            if hour not in hours or (usual and primary!=hour):
                return False
            if m or words:
                minute=30 if words=='半' else int(m or words[:-1])
                if precision<MINUTE or (hour,minute) not in observed:
                    return False
    return True


def _period_caption(s):
    if s['period'] in WEEK:
        return f"有{s['periodWeeks']}周，我们在{s['period']}见过面。"
    return f"有{s['periodCount']}次对话从这一小时开始。"


def _time_copy(caption,s,rows):
    period=s['period']
    text=_caption(caption)
    if period in WEEK:
        dates={t.date() for t,_,_ in rows if WEEK[t.weekday()]==period}
        valid=(_dates_match(text,dates) and not _TIME_HINT.search(text) and
               len(dates)==s['periodWeeks'] and _frequency(text,dates,True))
    else:
        # A precise time on a named day must be present on that day.
        dates={t.date() for t,_,_ in rows}
        valid=_dates_match(text,dates)
        if _DATE.search(text) or _WEEKDAY.search(text):
            dates={d for d in dates if _dates_match(text,[d])}
        valid=valid and _clocks(text,[(t,p) for t,_,p in rows if t.date() in dates],int(period[:2]))
    if not valid or not _count_matches(text,s['periodCount']):
        return _period_caption(s)
    return caption


_SHARED_TOP = (
    r'(?:都(?:是|为)?|均(?:是|为)?|同(?:是|为)|一起|共同)'
    r'(?:今年|这一年|本年|年度|全年)?(?:的)?(?:最高|最多|第[一1]|居首|聊得最多)'
)
_TIED = re.compile(r'并列|并排第一|并肩第一|同列第一|同为第一|并居首位|一样多|同样多|并驾齐驱|打成平手|'+_SHARED_TOP)
_TIED_DAYS = re.compile(r'(\d+)天(?:(?:都|一起)?并列|'+_SHARED_TOP+r')')


def _peak_caption(s):
    if s['peakTies']>1:
        return f"有{s['peakTies']}天并列第一，这天是其中一天。"
    if s['dayCount']==1:
        return '今年的对话都集中在这一天。'
    return f"今年我们有{s['dayCount']}天开聊，这一天的对话最多。"


def _peak(s,heading,caption,evidence):
    choices=[date.fromisoformat(day) for day in evidence['peakDates']]
    days={(day.month,day.day):day for day in choices}
    label=_caption(heading)
    stamp=re.fullmatch(r'(?:2026年)?(\d{1,2})月(\d{1,2})[日号](?:,?聊得最多的[一1]天)?[。.!?]?',label)
    chosen=days.get((int(stamp[1]),int(stamp[2]))) if stamp else None
    if not label and len(choices)==1:
        chosen=choices[0]
    if not chosen:
        return choices[0],_peak_caption(s)
    text=_caption(caption)
    tied=len(choices)>1
    actual=[(t,p) for t,_,p in evidence['rows'] if t.date()==chosen]
    # A different date may be cited explicitly as another tied date.
    others=re.compile(r'(?:和|与|同)(\d{1,2}月\d{1,2}[日号])(?=(?:一起)?并列)')
    primary=others.sub('',text) if tied else text
    valid=(tied==bool(_TIED.search(text)) and
           all(int(n)==len(choices) for n in _TIED_DAYS.findall(text)) and
           _dates_match(primary,[chosen]) and _dates_match(text,choices) and
           _count_matches(text,s['opened']) and
           _clocks(text,actual))
    if '%' in text:
        for n in re.findall(r'(\d+(?:\.\d+)?)%',text):
            places=len(n.partition('.')[2])
            valid=valid and abs(float(n)-s['opened']*100/s['valid'])<=.5*10**-places+1e-9
    return chosen,caption if valid else _peak_caption(s)


def add_discoveries(d,s,rows,copy,check,evidence):
    # Keep the draft's editorial checks. Correct factual conflicts on their own card only.
    topic=rows['话题']
    d.update({k:s[k] for k in ('period','opened','categories','topicTotal','topicSample')})
    heading=topic[0].rstrip('？?。！!')
    d['topicHeading'],d['topicName'],d['topics']=_topic(
        heading,copy('具体话题',1,35,topic[1]),copy('话题',1,35),evidence,s)
    if s['period'] in WEEK:
        d['periodWeeks']=s['periodWeeks']
    d['time']=_time_copy(copy('时段',1,35),s,evidence['rows'])
    chosen,d['peak']=_peak(s,rows['单日'][0],copy('单日',1,35),evidence)
    d.update(month=chosen.month,date=chosen.day)


def facts(s):
    """Statistics-only view. No model draft, identifying data or topic inference."""
    if not s['valid']:
        return dict(pages=[2], dayCount=0, weeks=0, weekday='',
                    days='今年的目录里还没有新开的对话。')
    d = {key:s[key] for key in ('dayCount','weekday','weeks','period','month','date','opened','categories','topicTotal','topicSample')}
    top = s['categories'][0][0] if s['categories'] else '见面日历'
    if s['period'] in WEEK:
        d['periodWeeks']=s['periodWeeks']
    d.update(pages=[2,3,4,5], days=calendar_caption(s),
             topicName=top,
             topics=("在能看出话题的对话里，这是我们常聊的一类。" if s['topicSample'] else
                     "这次没有足够的线索来区分话题，就看看我们见面的日子吧。"),
             time=_period_caption(s), peak=_peak_caption(s))
    return d
