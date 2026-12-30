"""Decide whether the remaining cursor can contain a 2026 start.

Only existing page metadata is inspected. No calls, no new list parameters.
A nonempty page is always examined in full before making a stop decision.
"""
import re
from datetime import datetime, timedelta

import catalog
from budget import flag
from compact import ORDER


START = datetime(catalog.YEAR, 1, 1, tzinfo=catalog.BJ)
# Sub-second clock precision can put the last activity just before creation.
# Only the consistency check has tolerance. Never change a timestamp, relax
# descending order between rows, or bridge New Year using the allowance.
CLOCK_SKEW = timedelta(seconds=1)


def _activity_precedes_creation(active, created):
    return active < created and (
        created.year != active.year or created - active > CLOCK_SKEW
    )

ACTIVITY = {
    'updated': ('updated_at','updatedAt','update_time','updateTime','modified_at','modifiedAt'),
    'message': ('latest_message_at','last_message_at','latestMessageAt','lastMessageAt',
                'latest_message_time','last_message_time','latestMessageTime','lastMessageTime'),
    'active': ('last_active_at','lastActiveAt','last_activity_at','lastActivityAt',
               'last_active_time','lastActiveTime','last_activity_time','lastActivityTime'),
}
PIN = ('is_pinned','isPinned','pinned','is_top','isTop')


def _pinned(row):
    """Unknown or contradictory flags cannot establish a chronological tail."""
    try:
        values={flag(row[k]) for k in PIN if k in row}
    except ValueError:
        return None
    values.discard(None)
    return None if len(values)>1 else True in values


def _order(page, previous):
    mode = previous
    for key in ORDER:
        if page.get(key) in (None,''):
            continue
        raw=str(page[key]).strip().lower()
        value = re.sub('[^a-z0-9]','',raw)
        if value in ('desc','descending'):
            continue
        if 'asc' in value or raw.startswith('+'):
            return 'other'
        kinds=[name for name,roots in (('created',('creat',)),('message',('message',)),
                                        ('updated',('updat','modif')),('active',('activ',)))
               if any(root in value for root in roots)]
        if len(kinds)!=1:
            return 'other'
        kind=kinds[0]
        if mode not in ('auto',kind):
            return 'other'
        mode = kind
    return mode


def _time(raw, local):
    try:
        return catalog.stamp(raw,local)[0]
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def order_evidence(previous,layers):
    """Carry every wrapper's sort declaration, even for a page without usable rows."""
    window=dict(previous or {})
    mode=window.get('order','auto')
    for layer in layers:
        mode=_order(layer,mode)
    window['order']=mode
    if mode=='other':
        window.pop('boundary',None)
    elif mode!='auto' and any(
            re.search(r'^(?:-|desc)|desc(?:ending)?$',str(layer[k]).strip(),re.I)
            for layer in layers for k in ORDER if k in layer):
        window['declaredDesc']=True
    return window


def before_year(row,local):
    values=row.get('creationValues',[row[k] for k in catalog.CREATED if row.get(k) not in (None,'')])
    times={_time(raw,local) for raw in values}
    return len(times)==1 and None not in times and next(iter(times))<START


def check(previous, page, *, local=False):
    """Carry order evidence across pages, including empty pages and resumes.

    If only creation times are supplied, use their observed order. An explicit
    activity sort or evidence of later activity precludes this shortcut.
    """
    window=order_evidence(previous,[page])
    mode=window['order']
    records = next(page[k] for k in catalog.COLUMNS if k in page)
    window.pop('boundary',None)
    if not records or mode=='other':
        return window
    last = window.get('last')
    last_activity = window.get('lastActivity')
    observed = False
    for row in records:
        pinned=_pinned(row)
        if pinned is None:
            window['uncertain']=True
            continue
        if pinned:
            continue
        observed = True
        t = _time(catalog.first(row,catalog.CREATED),local)
        if t is None or any(_time(row[k],local)!=t for k in catalog.CREATED if row.get(k) not in (None,'')):
            window['uncertain'] = True
            continue
        if t < START:
            window['priorYearSeen'] = True
        current = t.isoformat()
        if last is not None and current>last:
            window['createdMixed'] = True
        if last is not None and current<last:
            window['createdDesc'] = True
        last = current
        # Respect the named sort key. Never assume that an older last message
        # bounds a different, more recent update (or vice versa).
        if mode=='created':
            continue
        groups = ACTIVITY if mode=='auto' else (mode,)
        present = {kind:key for kind in groups for key in ACTIVITY[kind] if key in row}
        if present:
            window['hasActivity'] = True
        if len(present)!=1:
            window['activityMixed'] = True
            continue
        kind = next(iter(present))
        if window.get('activityKind',kind)!=kind:
            window['activityMixed'] = True
        window['activityKind']=kind
        values={_time(row[key],local) for key in ACTIVITY[kind] if key in row}
        active=next(iter(values)) if len(values)==1 else None
        if (active is None or _activity_precedes_creation(active, t)
                or (last_activity and active.isoformat()>last_activity)):
            window['activityMixed'] = True
        if active is not None:
            if last_activity and active.isoformat()<last_activity:
                window['activityDesc'] = True
            last_activity = active.isoformat()
    window.update(last=last,lastActivity=last_activity)
    if not observed or window.get('uncertain'):
        return window
    # An isolated old row or tied timestamps alone cannot prove descending order.
    declared=window.get('declaredDesc')
    # A conversation created before 2026 may have been reopened in 2026.
    # Never use an update timestamp for a report statistic or story.
    if mode in ACTIVITY or (mode=='auto' and window.get('hasActivity')):
        if ((declared or window.get('activityDesc')) and last_activity and
                not window.get('activityMixed') and last_activity<START.isoformat()):
            window['boundary']='activity_desc'
    elif ((declared or window.get('createdDesc')) and last and
          not window.get('createdMixed') and last<START.isoformat()):
        window['boundary']='created_desc'
    return window
