"""Elapsed calendar and clock time at the coarser precision of a pair."""
from calendar import monthrange
from compact import require
from activity import MINUTE, SECOND


def compare(rows, first, last):
    """Durations inherit the coarser timestamp precision. Indexing starts at zero."""
    require(0 <= first < last < len(rows), '需给出按时间升序的两个有效位置')
    left, right = rows[first], rows[last]
    a, b = left[0], right[0]
    d1, d2 = a.date(), b.date()
    months = (d2.year - d1.year)*12 + d2.month - d1.month
    anniversary = d2.replace(day=min(d1.day, monthrange(d2.year,d2.month)[1]))
    if d2 < anniversary:
        months -= 1
        prior = d2.replace(day=1).toordinal() - 1
        prior = d2.fromordinal(prior)
        anniversary = prior.replace(day=min(d1.day,prior.day))
    result = dict(offsets=[first,last], elapsedDays=(d2-d1).days, wholeMonths=months,
                  extraDays=(d2-anniversary).days)
    if min(left[2],right[2])>=SECOND:
        result['elapsedSeconds'] = int((b-a).total_seconds())
    elif min(left[2],right[2])>=MINUTE:
        result['clockMinutes'] = int((b.replace(second=0)-a.replace(second=0)).total_seconds()//60)
    return result
