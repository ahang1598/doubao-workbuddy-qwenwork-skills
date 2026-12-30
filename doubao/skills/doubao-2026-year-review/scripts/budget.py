"""Normalize equivalent request forms and classify list-tool responses."""

TRANSIENT = {'408','429','500','502','503','504','timeout','temporarily_unavailable',
             'connection_error','rate_limited','unavailable','too_many_requests'}
DENIED = {'401','403','unauthorized','forbidden','access_denied','permission_denied'}
SUCCESS = {'0','ok','success','200','succeeded','completed','complete','done','finished'}
PARTIAL = {'partial','is_partial','isPartial','truncated','is_truncated','isTruncated','listingStopped'}
FAIL_FLAGS = {'failed','isError','is_error','hasError','has_error'}
CODES = ('status_code','statusCode','status','code','errorCode','error_code')
STATE = PARTIAL | FAIL_FLAGS | set(CODES) | {'ok','success','transient','error'}


def canonical_request(args):
    """Compare requests without changing their trace or coercing opaque cursors."""
    if not isinstance(args,dict) or args.keys()-{'count','cursor'}:
        raise ValueError('轨迹中的目录请求参数不完整')
    count=args.get('count')
    if not (type(count) is int and count==50 or isinstance(count,str) and count.strip()=='50'):
        raise ValueError('目录每次请求应为 50 条')
    cursor=args.get('cursor')
    if cursor is None or isinstance(cursor,str) and not cursor.strip():
        return {'count':50}
    if type(cursor) not in (int,str):
        raise ValueError('目录请求游标无效')
    return {'count':50,'cursor':cursor}


def flag(value):
    """Preserve the distinction between false and not supplied."""
    if value is None:
        return None
    v=str(value).strip().casefold()
    if v in ('','null','none'):
        return None
    if v in ('true','1','yes'):
        return True
    if v in ('false','0','no'):
        return False
    raise ValueError('返回的状态标记无法确认')


def status_token(value):
    """Accept equivalent textual names such as 'Too Many Requests' and 'rate-limited'."""
    raw=str(value).strip().casefold()
    if raw and raw[0].isalpha():
        return '_'.join(raw.replace('-', ' ').split())
    return raw


def failure_kind(reply):
    """A retryable status never overrides denial, truncation or a different error."""
    if not isinstance(reply,dict):
        raise ValueError('缺少目录工具响应')
    codes=set()
    failed=transient=partial=False
    for obj in (reply,reply.get('data'),reply.get('meta'),*reply.get('wrapperStatus',())):
        if not isinstance(obj,dict):
            continue
        partial |= any(flag(obj[k]) is True for k in PARTIAL.intersection(obj))
        failed |= any(flag(obj[k]) is False for k in ('ok','success') if k in obj)
        failed |= any(flag(obj[k]) is True for k in FAIL_FLAGS.intersection(obj))
        error=obj.get('error')
        failed |= error not in (None,False,'','0',{},[])
        if type(error) in (str,int) and status_token(error) in TRANSIENT|DENIED:
            codes.add(status_token(error))
        transient |= flag(obj.get('transient')) is True
        for part in (obj,error):
            if isinstance(part,dict):
                for key in CODES:
                    if part.get(key) is not None:
                        v=status_token(part[key])
                        if v:
                            codes.add(v)
    if codes & DENIED:
        return 'denied'
    if partial or codes-SUCCESS-TRANSIENT-{'failed','error','failure'}:
        return 'failed'
    if transient or codes & TRANSIENT:
        return 'transient'
    if failed or codes-SUCCESS:
        return 'failed'
    return None
