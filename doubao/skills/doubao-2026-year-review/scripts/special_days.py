"""Calculate the calendar, busiest day, time distribution and topic proportions."""
import calendar
from collections import Counter, defaultdict
from datetime import date, timedelta

from activity import YEAR, HOUR, MINUTE
from compact import require
from work_topics import distribution


def span(days):
    """Select one observation. Resolve ties by the earliest date, independent of input order."""
    per=Counter(d.month for d in days)
    for m in range(1,13):
        work=[date(YEAR,m,i) for i in range(1,calendar.monthrange(YEAR,m)[1]+1) if date(YEAR,m,i).weekday()<5]
        if all(q in days for q in work):
            return [str(m)+"月周一至周五",len(work),{"每个周一至周五都聊过的月份":m,"周一至周五天数":len(work)}]
    for n in range(12,5,-1):
        for j in range(1,14-n):
            freq=[per[i] for i in range(j,j+n)]
            if min(freq)>0 and max(freq)-min(freq)<=2:
                return [f"{j}月至{j+n-1}月",n,{"各月天数":freq}]
    best=(0,None,None)
    for d in sorted(days):
        if d-timedelta(days=7) in days: continue
        n=1
        while d+timedelta(days=7*n) in days: n+=1
        if n>best[0]: best=n,d,d+timedelta(days=7*(n-1))
    n,a,b=best
    if n>=10:
        return ["星期"+"一二三四五六日"[a.weekday()],n,{"连续周数":n,"起止":[str(a),str(b)]}]
    m=min(per,key=lambda m:(-per[m],m))
    n=per[m]
    return [str(m)+"月",n,{"最常开聊月份":m,"当月天数":n}]


def calendar_caption(s):
    """Describe exactly the observation the chart uses, within the light limit of 24."""
    label,n,fact=s['weekday'],s['weeks'],s['calendarFact']
    if not n:
        return "想好第一句之前，也可以先来找我聊聊。"
    if '周一至周五天数' in fact:
        return f"{fact['每个周一至周五都聊过的月份']}月，周一到周五的{n}天，我们都聊过。"
    if '各月天数' in fact:
        counts=fact['各月天数']
        lo,hi=min(counts),max(counts)
        amount=str(lo) if lo==hi else f"{lo}至{hi}"
        return f"{label}，每个月我们都聊了{amount}天。"
    if '连续周数' in fact:
        a,b=map(date.fromisoformat,fact['起止'])
        weekday=label.replace('星期','周')
        return f"{a.month}月{a.day}日到{b.month}月{b.day}日，连续{n}个{weekday}见面。"
    return f"{label}，我们有{n}天在这里见过面。"


WEEK = tuple('周'+d for d in '一二三四五六日')


def period_facts(seq,daily):
    """Count distinct weeks separately from raw chats on the selected weekday."""
    precision=min(p for _,_,p in seq)
    if precision<HOUR:
        by_weekday=Counter(t.weekday() for t,_,_ in seq)
        w=max(range(7),key=lambda i:by_weekday[i])
        weeks=sum(day.weekday()==w for day in daily)
        return dict(period=WEEK[w],periodWeeks=weeks,periodCount=by_weekday[w],
                    periodTies=sum(v==by_weekday[w] for v in by_weekday.values()),
                    timePrecision='day',timeFact={'星期':WEEK[w],'周数':weeks})
    hours=Counter(t.hour for t,_,_ in seq)
    h=max(range(24),key=lambda a:hours[a])
    first=Counter(v[0].hour for v in daily.values())
    fh=max(range(24),key=lambda a:first[a])
    at_night=sum(a[0].hour<3 for a in daily.values())
    earliest=min(seq,key=lambda v:v[0].time())
    if first[fh]*5>=len(daily): hh={"当日最早开聊小时":fh,"天数":first[fh]}
    elif at_night: hh={"零点至三点前开聊天数":at_night}
    elif precision<MINUTE: hh={"最早小时":min(hours)}
    else: hh={"最早时分":earliest[0].strftime("%H:%M"),"对应日期":str(earliest[0].date())}
    return dict(period=f"{h:02}:00–{h+1:02}:00",periodCount=hours[h],timeFact=hh,
                periodTies=sum(n==hours[h] for n in hours.values()),periodWeeks=None,
                timePrecision='hour' if precision<MINUTE else 'minute')


def stats(before,seq):
    require(bool(seq),"目录中没有可用的2026年记录，不能写年度回顾")
    daily=defaultdict(list)
    for t,_,_ in seq:
        daily[t.date()].append(t)
    opened=max(map(len,daily.values()))
    peaks=sorted(day for day,times in daily.items() if len(times)==opened)
    cal,n,obs=span(daily)
    return dict(year=YEAR,before=before,valid=len(seq),dayCount=len(daily),weekday=cal,weeks=n,
                calendarFact=obs,peakDates=[d.isoformat() for d in peaks],peakTies=len(peaks),
                month=peaks[0].month,date=peaks[0].day,opened=opened,
                **period_facts(seq,daily),**distribution(title for _,title,_ in seq))
