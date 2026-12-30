"""Normalize tool metadata and keep directory fields only."""
import json
from pathlib import Path
from budget import STATE, flag, failure_kind

COUNT = 50
KEY = ("conversation_id","conversationId","conversationID","source_id","sourceId","key","id","临时编号","会话编号","会话ID","temp_id","no")
CREATED = ("created_at","createdAt","create_time","createTime","created_time","createdTime","会话创建时间","创建时间")
TITLE = ("title","会话标题","标题")
COLUMNS = ("items","conversations","samples","conversation_list","conversationList")
# Check field names only. Reject mixed sources rather than treating messages as a directory.
NOT_DIRECTORY = frozenset((
    "body", "content", "contents", "text", "turns", "messages", "message_list",
    "message_content", "last_message", "chat_history", "attachments", "attachment",
    "transcript", "memory", "search_results", "searchResults", "highlightHits",
    "正文", "消息正文", "会话正文", "聊天记录", "附件", "消息列表",
))


def require(test, msg):
    if not test:
        raise ValueError(msg)


def dump(o):
    return json.dumps(o, ensure_ascii=False, separators=(",",":"), allow_nan=False)


def _unique(pairs):
    out = {}
    for k,v in pairs:
        require(k not in out, "目录包含重复字段")
        out[k] = v
    return out


def read(file):
    path = Path(file)
    require(not path.is_symlink() and path.is_file(), "请提供本轮有效的普通文件")
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique)


def _same(a,b):
    return type(a) is type(b) and a==b


MORE = {'has_more','hasMore','has_next','hasNext','has_next_page','hasNextPage'}
END = {'complete','directoryComplete','directory_complete','is_last','isLast','is_last_page','isLastPage'}
NEXT_FIELDS = ('next_cursor','nextCursor','next_page_cursor','nextPageCursor',
               'next_page_token','nextPageToken')
NEXT = frozenset(NEXT_FIELDS)
TOTALS = {'listed','total','total_count','totalCount'}
PAGING = MORE | END | NEXT | TOTALS
ORDER = ('sort_by','sortBy','order_by','orderBy','sort','order','direction','sort_order','sortOrder')


def _source(x, task):
    require(isinstance(x,dict), "目录响应应为对象")
    require(not NOT_DIRECTORY.intersection(x), "只接收会话目录，不接收消息或附件")
    task.match(x)
    require(not failure_kind(x),"目录不全或接口出错")
    require(x.get("tool","im_list_conversations")=="im_list_conversations", "只接受本轮目录工具")


def _count_hint(v):
    if type(v) is int and v>=0:
        return v
    if isinstance(v,str) and v.strip().isdecimal() and len(v.strip())<=18:
        return int(v.strip())
    return None


def cursor_key(token):
    """Compare int 2 with '2' only. Never parse, strip or change an opaque string."""
    return str(token) if type(token) is int else token


def same_cursor(a,b):
    """Only an exact wire value or its canonical integer spelling can match."""
    return type(a) in (str,int) and type(b) in (str,int) and cursor_key(a)==cursor_key(b)


def pagination(layers, *, seen=(), following=None):
    """Reconcile all real response layers, then pick an unconsumed wire value."""
    signs=set()
    totals=set()
    invalid=False
    candidates=[]
    for obj in layers:
        for key in TOTALS.intersection(obj):
            count=_count_hint(obj[key])
            if count is not None:
                totals.add(count)
        for key in (MORE|END).intersection(obj):
            try:
                v=flag(obj[key])
            except ValueError:
                invalid=True
                continue
            if v is not None:
                signs.add(not v if key in END else v)
        # Keep source order deterministic even when a host reorders JSON keys.
        for key in NEXT_FIELDS:
            value=obj.get(key)
            if value is None or isinstance(value,str) and not value.strip():
                continue
            if type(value) not in (str,int):
                invalid=True
                continue
            candidates.append(value)

    more=next(iter(signs)) if len(signs)==1 else None
    used={cursor_key(v) for v in seen}
    fresh={}
    stale=False
    for value in candidates:
        key=cursor_key(value)
        if more is False and key=='0' and not same_cursor(value,following):
            continue
        if key in used:
            stale=True
            continue
        fresh.setdefault(key,[]).append(value)
    if type(following) in (str,int) and cursor_key(following) in fresh:
        # The paired request has already happened. Check the same equivalence
        # as for loop detection, preserving the actual wire value in both events.
        return True,following,totals,None
    if len(fresh)==1:
        return True,next(iter(fresh.values()))[0],totals,None
    if len(fresh)>1:
        return None,None,totals,'cursor_conflict'
    if stale and more is not False:
        return more,None,totals,'cursor_loop'
    problem='invalid_paging' if (invalid and more is not False) or len(signs)>1 else None
    return more,None,totals,problem


def zone_name(value):
    if not isinstance(value,str):
        return value
    key=value.strip().upper().replace(" ","")
    if key in ("ASIA/SHANGHAI","ASIA/CHONGQING","北京时间","中国标准时间") or any(
            key==prefix+offset for prefix in ("","UTC","GMT")
            for offset in ("+8","+08","+0800","+8:00","+08:00")):
        return "Asia/Shanghai"
    return value.strip()


def unwrap(x, task):
    _source(x, task)
    out={}
    for layer in (x,x.get('data'),x.get('meta')):
        if layer is None:
            continue
        _source(layer, task)
        for k,v in layer.items():
            if k in ('data','meta','count') or k in STATE:
                continue
            if k=='timezone':
                v=zone_name(v)
                if not v:
                    continue
            # Sort evidence is reconciled across ALL layers by behavior.order_evidence.
            if k in out and k not in PAGING and k not in ORDER and k!='schema_version':
                require(_same(out[k],v) or k=='cursor' and same_cursor(out[k],v),"内外层目录字段不一致")
            out[k]=v
    return out


def _scalar(value):
    require(type(value) in (str,int) and str(value).strip(), "目录缺少稳定编号，无法去重")
    return str(value).strip()


def first(row, names):
    return next((row[k] for k in names if row.get(k) not in (None,"")),None)


def _excluded(row):
    for key in ("is_system","is_automated","is_test_bot","is_current_review","is_bot","is_robot",
                "is_current","is_personal","is_self","is_mine","is_owner"):
        positive = flag(row.get(key))
        if positive is None:
            continue
        if positive != (key in ("is_personal","is_self","is_mine","is_owner")):
            return True
    return False


def project(x, *, page=False):
    cols = [k for k in COLUMNS if k in x]
    require(len(cols)==1 and isinstance(x[cols[0]],list), "需要唯一的会话目录数组")
    records = x[cols[0]]
    keys = x.get("excludedKeys",[])
    require(isinstance(keys,list), "目录排除标记格式不正确")
    excluded = {_scalar(k) for k in keys}
    rows = []
    for r in records:
        require(isinstance(r,dict) and not NOT_DIRECTORY.intersection(r),
                "只接收会话目录，不接收消息或附件")
        key,raw,title = first(r,KEY),first(r,CREATED),first(r,TITLE)
        key = _scalar(key) if type(key) in (str,int) and str(key).strip() else None
        ids={str(r[k]).strip() for k in KEY[:3] if type(r.get(k)) in (str,int) and str(r[k]).strip()}
        if len(ids)>1:
            key=None
        require(title is None or type(title) is str, "会话标题应为文本或空值")
        if type(raw) not in (str,int,float):
            raw=None
        if _excluded(r) and key is not None:
            excluded.add(key)
        item={"conversation_id":key, "created_at":raw, "title":(title or "") if key else ""}
        if key is None and (_excluded(r) or (not page and r.get('excluded') is True)):
            item['excluded']=True
        times=[r[k] for k in CREATED if r.get(k) not in (None,"")]
        if not page and isinstance(r.get('creationValues'),list):
            times=r['creationValues']
        if len(times)>1:
            item['creationValues']=times
        rows.append(item)
    require(excluded <= {r["conversation_id"] for r in rows}, "排除标记含有目录外会话")
    return rows,excluded
