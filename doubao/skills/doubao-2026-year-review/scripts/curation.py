"""Reconcile duplicate directory IDs and count only verifiable 2026 starts."""
from collections import Counter, defaultdict

from activity import YEAR, stamp, local_zone
from compact import _scalar, require


def _verified_time(rows,local):
    # Compare every available observation at the coarser source precision.
    # A missing timestamp can be recovered from the same real ID, never from a title.
    values=[]
    for row in rows:
        for raw in row.get('creationValues',[row['created_at']]):
            try:
                values.append(stamp(raw,local))
            except (ValueError,TypeError,OverflowError,OSError):
                continue
    if not values:
        return None,'unusableTime'
    best=max(values,key=lambda pair:pair[1])
    for instant,precision in values:
        if instant.isoformat()[:precision]!=best[0].isoformat()[:precision] or (
                precision>=19 and instant!=best[0]):
            return None,'conflictingTime'
    return best,None


def select(source,current_key,beijing_local):
    """Use the same exclusions, date checks and de-duplication for either coverage."""
    data,excluded=source["items"],set(source["excludedKeys"])
    if current_key is not None:
        excluded.add(_scalar(current_key))
    tz=source.get("timezone")
    local=local_zone(tz,beijing_local)
    groups=defaultdict(list)
    errors=Counter()
    for row in data:
        key=row['conversation_id']
        if key in excluded or row.get('excluded'):
            continue
        if key is None:
            time,_=_verified_time([row],local)
            if not time or time[0].year==YEAR:
                errors['unusableId']+=1
            continue
        groups[key].append(row)
    personal=[]
    before=0
    for rows in groups.values():
        title=next((r['title'] for r in rows if r['title']),"")
        moment,reason=_verified_time(rows,local)
        if not moment:
            errors[reason]+=len(rows)
            continue
        t,precision=moment
        before+=int(t.year==YEAR)
        if title.strip()=="导出豆包历史会话目录" or title.startswith("启动年度样本采集"):
            continue
        personal.append((t,title,precision))
    valid=sorted((r for r in personal if r[0].year==YEAR),key=lambda r:r[0])
    # Distinguish a real zero from a listing with no verifiable starts.
    require(valid or not errors,
            "没有可确认的本年记录，不能按零条生成。请核对编号、创建时间和时区。"
            "若来源已确认无时区时间为北京时间，可对原工作目录使用 --resume --beijing-local。")
    return before,valid,len(personal),dict(errors)


def partial_totals(source,current_key,beijing_local):
    """An independently verified prefix can establish counts, never annual completeness."""
    from special_days import period_facts
    _,seq,_,errors=select(source,current_key,beijing_local)
    if not seq:
        return None
    daily=defaultdict(list)
    for t,_,_ in seq:
        daily[t.date()].append(t)
    high=max(map(len,daily.values()))
    peaks=[d for d in daily if len(daily[d])==high]
    first=min(peaks)
    return dict(valid=len(seq),dayCount=len(daily),opened=high,peakTies=len(peaks),
                month=first.month,date=first.day,period=period_facts(seq,daily)['period'],
                omittedRows=sum(errors.values()))
