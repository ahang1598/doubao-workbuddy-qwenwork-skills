"""One allowlisted native list-result decoder, with optional OpenAI trace pairing."""
import json
import math

import behavior
import catalog
from budget import (CODES, DENIED, STATE, SUCCESS, TRANSIENT, canonical_request,
                    failure_kind, flag, status_token)
from catalog import require
from compact import PAGING, TOTALS, zone_name
from directory_bridge import lines

TOOL = 'im_list_conversations'
DEFER = 'execute_defer_tool'
NAMES = {'tool', 'tool_name', 'toolName', 'name'}
ARGS = {'request', 'arguments', 'args', 'input', 'parameters', 'params', 'tool_arguments',
        'tool_args', 'toolArgs', 'toolArguments', 'toolParams', 'toolInput', 'tool_input', 'tool_params'}
BINDING = {'runId', 'scope'}
PAGE_COUNTS = {'count','returned_count','returnedCount','item_count','itemCount',
               'result_count','resultCount','row_count','rowCount'}
SIGNALS = PAGING | PAGE_COUNTS | set(behavior.ORDER) | {'cursor'}
PAYLOADS = ('structuredContent','structured_content','response','result','output','content')
LAYERS = ('data','meta','pagination','pageInfo','page_info','paging','page','_meta')
ORIGIN = {'is_system','is_automated','is_test_bot','is_current_review','is_bot','is_robot',
          'is_current','is_personal','is_self','is_mine','is_owner'}
ROW = set(catalog.KEY + catalog.CREATED + catalog.TITLE + behavior.PIN) | ORIGIN | {
    k for aliases in behavior.ACTIVITY.values() for k in aliases}
PRIVATE = {k.replace('_','').casefold() for k in catalog.NOT_DIRECTORY} | {
    'preview','messagepreview','contentpreview','lastmessagepreview','messagetext','messagebody',
    'lastmessagecontent','lastmessagetext','conversationbody','conversationmessages','attachmentlist',
    '消息预览','会话预览','最后一条消息'}
INTERNAL = {'wrapperstatus','wrapperpaging','pageissue','invalidpaging','orderuncertain'}
CALL_IDS = ('call_id','tool_call_id','callId','toolCallId')


class TraceGap(ValueError):
    """Use direct handoff for the same calls when the optional log cannot supply a batch."""


class PendingResult(ValueError):
    def __init__(self,key,request):
        self.call_id,self.request=key,request
        super().__init__('等待本轮原返回，或直接交接同一调用的真实结果，禁止重发。')


def _value(raw):
    """Decode a whole JSON value on a named transport. Never search free text."""
    if not isinstance(raw,str):
        return raw
    try:
        return json.loads(raw,object_pairs_hook=catalog._unique)
    except (json.JSONDecodeError,RecursionError):
        return None


def _scalar(value):
    if isinstance(value,str):
        try:
            value.encode('utf-8')
            return True
        except UnicodeError:
            return False
    return value is None or type(value) in (int,bool) or type(value) is float and math.isfinite(value)


def _id(key):
    require(type(key) in (str,int) and str(key).strip() and _scalar(key),'目录调用编号无效')
    return key


def _guard(task,obj,*,row=False,allowed=()):
    task.match(obj)
    for key,value in obj.items():
        field=key.replace('_','').casefold()
        require(field not in INTERNAL,'请交接原始目录返回，不接收内部字段')
        if field in PRIVATE or row and field=='message':
            require(key in allowed or value in (None,'',[],{}),'只接收目录，不接收消息、预览或附件')
        if field in ('tool','toolname') or not row and key=='name':
            require(value in (None,TOOL) or not row and value==DEFER,'目录工具来源不符')
        if field in ('runid','scope'):
            require(value==task.binding['runId' if field=='runid' else 'scope'],'目录与本轮请求不匹配')
    require(row or obj.get('role','tool')=='tool','只接受目录工具结果')


def _status(page,key,value):
    """Keep only machine-readable status. Do not save diagnostics or messages."""
    if key=='error' and isinstance(value,dict):
        signals={k:_status(page,k,v) for k,v in value.items() if k in CODES}
        if signals:
            return signals
    if key in CODES or key=='error':
        if not isinstance(value,str) and _scalar(value):
            return value
        if isinstance(value,str):
            token=status_token(value)
            if token in SUCCESS|TRANSIENT|DENIED|{'','failure','error','failed','tool_not_found',
                    'tool_unavailable','not_found','not_supported','unsupported','service_unavailable'} or (
                    token.lstrip('-').isascii() and token.lstrip('-').isdigit() and len(token)<=10):
                return value
    else:
        try:
            flag(value)
            return value
        except ValueError:
            pass
    page.issue('invalid_status')
    return True if key=='error' else None


class _Page:
    """A single bound call. Only a directory array supplies rows. Envelopes may
    also supply independent status, sorting and continuation information."""
    def __init__(self,task,call_id=None):
        self.task=task
        self.call_id=call_id
        self.array=None
        self.values={}
        self.paging=[]
        self.status=[]
        self.issue_code=None
        self.invalid_paging=False
        self.unknown_array=False
        self.uncertain=False

    def issue(self,code):
        if self.issue_code in (None,'empty_payload','invalid_rows'):
            self.issue_code=code
        if code!='empty_payload':
            self.uncertain=True

    def bind(self,obj):
        for key in CALL_IDS:
            if key in obj:
                val=_id(obj[key])
                require(self.call_id is None or catalog._same(self.call_id,val),'目录调用编号不一致')
                self.call_id=val

    def row(self,row):
        if not isinstance(row,dict):
            self.issue('invalid_rows')
            return None
        _guard(self.task,row,row=True)
        out={}
        for key,v in row.items():
            if key not in ROW:
                continue
            if key in catalog.TITLE:
                # A broken display title (e.g. half an emoji) never drops an ID and date.
                if isinstance(v,str) and _scalar(v):
                    out[key]=v
                continue
            if key in ORIGIN:
                try:
                    flag(v)
                except ValueError:
                    self.issue('invalid_rows')
                    return None
            if _scalar(v):
                out[key]=v
            else:
                self.uncertain=True
        return out

    def fields(self,obj,allow=(),place=None):
        _guard(self.task,obj,allowed=allow)
        self.bind(obj)
        signals={}
        status={}
        for k,v in obj.items():
            if v is None:
                continue
            if k in STATE and v not in ('',[],{}):
                status[k]=_status(self,k,v)
            elif k in catalog.COLUMNS:
                if not isinstance(v,list):
                    self.issue('invalid_array')
                    continue
                rows=[x for row in v if (x:=self.row(row)) is not None]
                if self.array is not None:
                    self.issue('ambiguous_arrays')
                else:
                    self.array=(place,k,rows)
            elif k in SIGNALS:
                if k in behavior.ORDER and not _scalar(v):
                    # A structured sort whose semantics are uncertain cannot certify a boundary.
                    self.uncertain=True
                elif (k=='cursor' and type(v) not in (int,str)) or not _scalar(v):
                    if k not in TOTALS|PAGE_COUNTS:
                        self.invalid_paging=True
                elif k!='cursor' or str(v).strip():
                    signals[k]=v
            elif k in ('timezone','excludedKeys'):
                if k=='timezone':
                    if not isinstance(v,str) or not _scalar(v):
                        self.issue('invalid_metadata')
                        continue
                    v=zone_name(v)
                    if not v:
                        continue
                elif not isinstance(v,list) or not all(_scalar(x) for x in v):
                    self.issue('invalid_exclusions')
                    continue
                if k in self.values and self.values[k]!=v:
                    self.issue('conflicting_metadata')
                self.values[k]=v
            elif k=='schema_version' and type(v) in (str,int) and _scalar(v):
                self.values[k]=v
            elif isinstance(v,list) and v and k not in PAYLOADS:
                self.unknown_array=True
                if k in ('list','data','records','rows','entries','results'):
                    for row in v:
                        if isinstance(row,dict):
                            _guard(self.task,row,row=True)
        if status:
            self.status.append(status)
        if signals:
            self.paging.append(signals)

    def companion(self,key,value,depth):
        """Other structured copies of this same response may add paging signals
        only if the projected directories agree. A denial always applies."""
        other=_Page(self.task,self.call_id)
        other.visit(value,depth,mirror=key=='content')
        self.status.extend(other.status)
        self.call_id=other.call_id
        if not other.array:
            # Explicit transport objects can carry metadata without an array.
            # Never treat a loose text block like a structured envelope.
            if key!='content':
                self.paging.extend(other.paging)
                self.uncertain |= other.uncertain
                self.invalid_paging |= other.invalid_paging
            return
        if self.array and (other.issue_code=='ambiguous_arrays' or
                json.dumps(self.array[2],sort_keys=True)!=json.dumps(other.array[2],sort_keys=True)):
            self.invalid_paging=self.uncertain=True
            return
        if not self.array:
            self.array=other.array
            if other.issue_code:
                self.issue(other.issue_code)
        for key,v in other.values.items():
            if key!='schema_version' and v!=self.values.get(key,v):
                self.issue('conflicting_metadata')
            self.values.setdefault(key,v)
        self.paging.extend(other.paging)
        self.uncertain |= other.uncertain
        self.invalid_paging |= other.invalid_paging

    def visit(self,value,depth=0,*,place=None,mirror=False):
        """Walk only known list-result envelopes. Never inspect arbitrary nested objects."""
        if depth>12:
            raise ValueError('目录结果嵌套异常')
        obj=_value(value)
        if isinstance(obj,list):
            if not obj:
                self.issue('empty_payload')
            for part in obj:
                require(isinstance(part,dict) and part.get('type') in (None,'text','output_text'),
                        '只接收目录工具的结构化结果')
                self.visit(part,depth+1,mirror=mirror)
            return
        if not isinstance(obj,dict):
            if not mirror and not self.status:
                self.issue('empty_payload' if value in (None,'',[]) else 'invalid_payload')
            return
        if _text_block(obj):
            self.fields(obj,allow=('text',))
            raw=obj.get('text')
            if isinstance(raw,str) and raw.strip().casefold() in ('','done','完成'):
                return
            self.visit(raw,depth+1,mirror=mirror)
            return
        if mirror and not obj.keys() & (set(catalog.COLUMNS)|set(PAYLOADS)|set(LAYERS)|STATE):
            # A stray human-readable block is never evidence of a cursor.
            return
        has_rows=any(obj.get(k) is not None for k in catalog.COLUMNS)
        self.fields(obj,allow=() if has_rows else ('content',),place=place)
        for key in LAYERS:
            if key not in obj or obj[key] in (None,'',[]):
                continue
            item=_value(obj[key])
            if isinstance(item,dict):
                self.visit(item,depth+1,place=key if key in ('data','meta') else None)
            elif key in ('data','meta'):
                self.issue('invalid_metadata')
        primary=has_rows or self.array is not None
        for key in PAYLOADS:
            if key not in obj or obj[key] is None and key!='content':
                continue
            if primary:
                self.companion(key,obj[key],depth+1)
            else:
                self.visit(obj[key],depth+1)
            primary=True

    def finish(self,request,record_failure):
        reply={}
        if self.unknown_array and not (self.array and self.array[2]):
            self.issue('unknown_array')
        if self.issue_code=='empty_payload':
            hints=[p[k] for p in self.paging for k in PAGE_COUNTS.intersection(p)]
            if hints and all(type(n) is int and n==0 or isinstance(n,str) and n.strip()=='0' for n in hints):
                self.issue_code=None
        if self.array and self.issue_code in (None,'invalid_rows'):
            place,k,rows=self.array
            result={**self.values,k:rows}
            reply={place:result} if place else result
        if self.status:
            reply['wrapperStatus']=self.status
        fault=failure_kind(reply)
        if fault=='denied':
            # Discard any co-delivered rows and cursors, irrespective of carrier.
            reply={'wrapperStatus':self.status}
            self.paging.clear()
        if not record_failure:
            require(not self.issue_code and not self.invalid_paging and fault in (None,'transient'),
                    '目录响应异常或截断')
            require(self.array or fault=='transient','需要唯一的会话目录数组')
            require(not self.array or len(self.array[2])<=catalog.COUNT,'目录页超出声明大小')
        record=dict(tool=TOOL,runId=self.task.binding['runId'],response=reply)
        if request is not None:
            record['request']=request
        if self.call_id is not None:
            record['call_id']=self.call_id
        if self.paging:
            record['wrapperPaging']=self.paging
        if self.issue_code:
            record['pageIssue']=self.issue_code
        if self.invalid_paging:
            record['invalidPaging']=True
        if self.uncertain or self.array and self.array[2] and fault:
            record['orderUncertain']=True
        return record


def _record(task,raw,record_failure,*,request=None,entry=None,outer=None,key=None):
    page=_Page(task,key)
    if entry:
        page.bind(entry)
    if request is not None:
        canonical_request(request)
        require(_scalar(request.get('cursor')),'请求游标格式异常')
    if outer is not None:
        page.fields({k:v for k,v in outer.items() if k!='message'})
    page.visit(raw)
    return page.finish(request,record_failure)


def _text_block(obj):
    return isinstance(obj,dict) and obj.get('type') in ('text','output_text')


def direct_records(task,payload,*,record_failure=True):
    """Accept native list results or the same results paired with their actual request."""
    task.verify()
    require(isinstance(payload,dict) and set(payload)==BINDING|{'tool','pages'}
            and payload['tool']==TOOL,'只接收本轮目录工具的原始批次')
    task.match(payload,required=True)
    batch=payload['pages']
    require(isinstance(batch,list) and batch,'请提交本轮已有目录工具返回')
    output=[]
    used=set()
    for item in batch:
        entry=_value(item)
        if isinstance(entry,list):
            require(all(map(_text_block,entry)),'请交接完整的工具返回，不能直接传目录行')
        else:
            require(isinstance(entry,dict) and (not entry or _text_block(entry) or entry.keys() & (
                    set(PAYLOADS)|set(LAYERS)|set(catalog.COLUMNS)|SIGNALS|STATE|{'request','schema_version'})),
                    '交接对象必须是目录工具返回')
        if isinstance(entry,dict) and 'request' in entry:
            require(entry.get('request') is not None and 'response' in entry and
                    entry.keys()<={'request','response','call_id','tool_call_id'},'请保留本次真实请求和工具返回')
            record=_record(task,entry['response'],record_failure,request=entry['request'],entry=entry)
        else:
            record=_record(task,entry,record_failure)
        if failure_kind(record['response'])=='denied':
            output.append(record)
            break
        if 'call_id' in record:
            key=record['call_id']
            require(key not in used,'目录调用编号重复，禁止重复提交')
            used.add(key)
        output.append(record)
    task.verify()
    return output


def _field(obj,keys):
    candidates=obj.keys() & keys
    if not candidates:
        raise TraceGap('目录调用字段缺失，请直接交接原件')
    require(len(candidates)==1,'目录调用字段有歧义')
    return obj[next(iter(candidates))]


def _listing(task,call):
    fn=call.get('function')
    if not isinstance(fn,dict) or fn.get('name') not in (TOOL,DEFER):
        return None
    args=_value(fn.get('arguments'))
    if not isinstance(args,dict):
        raise TraceGap('调用记录不完整，请直接交接本轮原始目录结果')
    if fn['name']==DEFER:
        if not any(args.get(k)==TOOL for k in NAMES):
            return None
        require(_field(args,NAMES)==TOOL,'目录工具名称有歧义')
        task.match(args)
        args=_value(_field(args,ARGS))
    task.match(call)
    if not isinstance(args,dict) or 'count' not in args:
        raise TraceGap('目录参数缺失，请直接交接原件')
    canonical_request(args)
    return args


def _messages(line):
    try:
        event=json.loads(line,object_pairs_hook=catalog._unique)
    except (ValueError,UnicodeError,RecursionError):
        raise TraceGap('轨迹行损坏，请直接交接本轮已有原件，不重取') from None
    if not isinstance(event,dict):
        raise TraceGap('轨迹行无效，请直接交接本轮已有原件')
    msg=event if 'role' in event else event.get('message')
    if isinstance(msg,dict) and msg.get('role') in ('assistant','tool'):
        yield event,msg


def records(task,anchor,*,record_failure=True):
    """Pair only this round's list calls. A trace gap switches to native results."""
    task.verify()
    pending=None
    used=set()
    unrelated=set()
    for line in lines(task,anchor):
        for outer,msg in _messages(line):
            if msg['role']=='assistant':
                calls=msg.get('tool_calls') or []
                if isinstance(calls,dict):
                    calls=[calls]
                if not isinstance(calls,list):
                    raise TraceGap('轨迹调用列表不完整，请交接目录原件')
                for call in calls:
                    if not isinstance(call,dict):
                        raise TraceGap('轨迹调用格式异常，请交接目录原件')
                    key=call.get('id')
                    request=_listing(task,call)
                    if request is None:
                        if type(key) in (str,int):
                            require(key not in used,'目录调用编号与其他工具冲突')
                            unrelated.add(key)
                        continue
                    task.verify()
                    task.match(outer)
                    task.match(msg)
                    if key is None:
                        raise TraceGap('轨迹缺少调用编号，请直接交接原件')
                    require(_id(key) not in used and key not in unrelated,'目录调用编号重复或冲突')
                    if pending is not None:
                        raise TraceGap('中间缺少返回，请直接交接同轮原件，禁止重发')
                    pending=(key,request)
                    used.add(key)
            else:
                key=msg.get('tool_call_id')
                if type(key) not in (str,int) or key not in used:
                    if type(key) in (str,int):
                        unrelated.add(key)
                    continue
                require(pending and catalog._same(key,pending[0]),'目录响应重复或编号不匹配')
                task.verify()
                record=_record(task,msg,record_failure,request=pending[1],
                               outer=outer if outer is not msg else None,key=key)
                yield record
                if failure_kind(record['response'])=='denied':
                    return
                pending=None
    if pending is not None:
        raise PendingResult(*pending)
    task.verify()
