"""Decode creation and activity timestamps in Beijing time without inventing seconds."""
import re
from datetime import datetime, timedelta, timezone

from compact import require

UTC_NAMES = ("UTC", "Z", "GMT", "+00:00", "ETC/UTC", "UTC+00:00")

def local_zone(name, confirmed=False):
    if not name:
        return bool(confirmed)
    return "UTC" if name.upper() in UTC_NAMES else name in BEIJING

BJ = timezone(timedelta(hours=8))
YEAR = 2026
BEIJING = ("Asia/Shanghai", "+08:00", "UTC+08:00", "GMT+08:00")
_ISO = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::(\d\d)(?:\.(\d{1,9}))?)?(?:Z|[+\-]\d\d:\d\d)?",re.ASCII)


# Length of the original time prefix retained in the ID-free local directory.
DAY, HOUR, MINUTE, SECOND = 10, 13, 16, 19
_DATE = re.compile(r"\d{4}-\d\d-\d\d",re.ASCII)
_HOUR = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d(?:Z|[+\-]\d\d:\d\d)?",re.ASCII)


def stamp(raw, local):
    s = str(raw).strip()
    # Keep the precision of the source when standardizing ISO offset syntax.
    if len(s)>10 and s[10] in ('T',' '):
        s=re.sub(r'([+-]\d\d)(\d\d)$', r'\1:\2', s)
        if s.endswith('z'):
            s=s[:-1]+'Z'
    if re.fullmatch(r"[0-9]{10}(?:[0-9]{3}){0,3}",s):
        return datetime.fromtimestamp(int(s[:10]), BJ).replace(microsecond=int(s[10:16].ljust(6,"0"))),19
    if re.fullmatch(r"[0-9]{10}\.[0-9]+",s):
        secs,digits=s.split('.')
        return datetime.fromtimestamp(int(secs), BJ).replace(microsecond=int(digits[:6].ljust(6,'0'))),SECOND
    if re.fullmatch(r"[0-9]{13}\.0+",s):
        ms=int(s.split('.')[0])
        return datetime.fromtimestamp(ms//1000,BJ).replace(microsecond=ms%1000*1000),SECOND
    if _DATE.fullmatch(s):
        # A date contributes to the calendar only. Never report a midnight start.
        return datetime.fromisoformat(s).replace(tzinfo=BJ),DAY
    if _HOUR.fullmatch(s):
        t = datetime.fromisoformat(s.replace("Z","+00:00"))
        if t.tzinfo is None:
            require(local,"请确认无时区创建时间为北京时间后再指定 --beijing-local")
            t=t.replace(tzinfo=timezone.utc if local=='UTC' else BJ)
        t=t.astimezone(BJ)
        require(t.minute==0,"小时范围跨越北京时间的两个整点，请核对来源精度")
        return t,HOUR
    match = _ISO.fullmatch(s)
    require(match, "创建时间格式不正确，不能用最后更新时间代替")
    digits = match.group(2)
    if digits:
        s = s[:match.start(2)] + digits[:6].ljust(6,"0") + s[match.end(2):]
    try:
        t = datetime.fromisoformat(s.replace("Z","+00:00"))
    except ValueError:
        raise ValueError("创建时间无效，请核对目录") from None
    if t.tzinfo is None:
        require(local,"请确认无时区创建时间为北京时间后再指定 --beijing-local")
        t = t.replace(tzinfo=timezone.utc if local=='UTC' else BJ)
    return t.astimezone(BJ),19 if match.group(1) else 16
