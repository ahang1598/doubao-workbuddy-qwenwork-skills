"""One native listing, one incremental catalog. No network or message access."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import sys

import behavior
import catalog
from activity import local_zone
from budget import canonical_request, failure_kind
from compact import COUNT, NEXT, cursor_key, dump, read, require, _count_hint
from curation import partial_totals
from directory_bridge import mark, direct_input, TraceUnavailable
from extraction import TOOL, records, direct_records, PendingResult, TraceGap, PAGE_COUNTS
from snapshot import recovery_command
from upsert import writer_lock

CATALOG='catalog.json'
STAGED='directory-input.json'
TRACE='system/trajectory.jsonl'
INVALID=(ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OSError,OverflowError)


def _command(task,mode,local=False):
    args=['python3','-S','scripts/runner.py','scripts/pages.py','--request',str(task.request.resolve()),
          '--catalog',str(task.work.resolve()/CATALOG),mode,'--brief']
    return args+(['--beijing-local'] if local else [])


def _receipt(task,action,**fields):
    ready=action in ('compose','render_statistics')
    fallback=action=='render_recovery'
    return dict(**task.binding,action=action,bodyAllowed=False,noRefetch=True,noPerPageWrites=True,
                canList=action in ('list_directory','continue_directory'),boundaryByScript=True,
                yearComplete=ready,statisticsReady=ready,mustContinue=not (ready or fallback),
                fallbackAllowed=fallback,**fields)


def _pending(task,st,action,message,**fields):
    local=st.get('local',False)
    auto=bool(st.get('anchor')) and action!='submit_direct'
    direct=_command(task,'--direct',local)
    return _receipt(task,action,source=TRACE if auto else 'direct',directoryTool=TOOL,
                    batchCommand=_command(task,'--from-trajectory',local) if auto else direct,
                    directCommand=direct,directFileCommand=_command(task,'--direct-file',local),
                    resumeCommand=_command(task,'--resume',local),
                    directInput=dict(task.binding,tool=TOOL,pages=[]),message=message,**fields)


def _need(task,st,message='直接交接本轮已返回的目录。已请求的页不再请求。'):
    return _pending(task,st,'submit_direct',message)


def _new(task,current=None,anchor=None):
    return dict(**task.binding,version=190,anchor=anchor,currentKey=current,local=False,
                pages=0,items=[],excludedKeys=[],seen=[],ids=[],emptyPages=0,gaps=0,
                window={},totals=[],phase='new',next=None,reason=None)


def _lockfile(task):
    return task.private(task.work/'.catalog.json.lock')


def _denied(task):
    path=_lockfile(task)
    if path.is_file():
        with path.open('rb') as f:
            return f.read(2).endswith(b'D')
    return False


def _save(task,st):
    # The checkpoint and the usable directory are the same atomic write. There
    # is no second log to pair, no failure sidecar and no page-by-page write.
    if st['phase']=='denied' and not _denied(task):
        task.verify()
        with _lockfile(task).open('ab') as lock:
            lock.write(b'D')
    if st['phase']!='new' and not st.get('statsDigest'):
        # Retire only our generated projections when later evidence supersedes
        # a complete report. Older stats must not resurface after a crash.
        for name in ('stats.json','directory.jsonl'):
            path=task.work/name
            if path.is_file() and not path.is_symlink():
                task.verify()
                path.unlink()
    data=dict(st)
    data['digest']=sha256(dump(st).encode()).hexdigest()
    task.save(CATALOG,dump(data),replace=True)


def _load(task):
    state=read(task.private(task.work/CATALOG))
    task.match(state,required=True)
    digest=state.pop('digest',None)
    require(state.get('version')==190 and digest==sha256(dump(state).encode()).hexdigest(),
            '需要本轮目录原件')
    return state


def _started(task):
    # Also recognize a prior release, or loss of the catalog after discovery.
    return any((task.work/key).exists() for key in
               (CATALOG,'directory-state.json','stats.json','directory.jsonl',STAGED)) or (
               (task.work/'.catalog.json.lock').is_file() and
               (task.work/'.catalog.json.lock').stat().st_size>0)


def begin(request,current_key=None):
    task=catalog.Round(Path(request),Path(request).parent)
    with writer_lock(task.work/CATALOG):
        task.verify()
        if _started(task):
            return _pending(task,{},'restore_directory','同轮已启动。恢复已有结果，不重取首页。')
        key=catalog._scalar(current_key) if current_key is not None else None
        st=_new(task,key,mark(task))
        _save(task,st)
        # Existing lock doubles as a one-byte first-request reservation.
        with _lockfile(task).open('ab') as lock:
            lock.write(b'1')
        return _pending(task,st,'list_directory','豆包原生工具串行取页。按新游标继续，到可信年界或末页整批交接。',
                        firstPageParams={'count':COUNT},nextTool=TOOL,nextRequest={'count':COUNT},
                        targetYear=2026,yearStart=behavior.START.isoformat(),stopAtYearBoundary=True)


def _identity(record):
    if 'request' in record:
        return cursor_key(canonical_request(record['request']).get('cursor'))
    return None


def _summary(st):
    try:
        return partial_totals(st,st['currentKey'],st['local'])
    except INVALID:
        return None


def _fallback(task,st,reason=None):
    reason=reason or st['reason']
    summary=None if reason=='access_denied' else _summary(st)
    cmd=recovery_command(task.request,task.binding['scope'])
    return _receipt(task,'render_recovery',endReason=reason,pages=st['pages'],coverage='partial' if summary else 'unavailable',
                    summary=summary,valid=summary and summary['valid'],dayCount=summary and summary['dayCount'],
                    recoveryCommand=cmd,unverifiedPageCount=st['gaps'],
                    message='不再取页。有已核实记录就出部分简报，无数据出手记或统计说明。生成后按渲染回执交付。')


def _outcome(task,st,*,resume=False,repair=True):
    phase=st['phase']
    if phase=='new':
        return _need(task,st,'先核对首页是否已请求。只交接已有结果，不能重取首页。')
    if phase=='more':
        if st.get('ambiguous'):
            return _need(task,st,'连续空结果完全相同。交接本次已有请求或调用编号，禁止重复请求。')
        return _pending(task,st,'continue_directory','核对本轮实际调用。已返回只补交，在途等原件，未发才按游标继续。',
                        nextTool=TOOL,nextRequest={'count':COUNT,'cursor':st['next']},
                        pages=st['pages'],checkedCalls=st['pages'],rows=len(st['items']),
                        emptyPages=st['emptyPages'],unverifiedPageCount=st['gaps'],
                        recoveredRequest=resume)
    if phase!='ready':
        return _fallback(task,st)
    # Reuse the existing accounting products. Rebuild only when out of date.
    try:
        s=catalog.verified_stats(task.work,task.binding)
        require(s['statsDigest']==st.get('statsDigest'),'统计需要更新')
    except INVALID:
        if not repair:
            return _pending(task,st,'finish_directory','用本轮目录恢复核算，不重取。')
        try:
            s,lines=catalog.summarize(st,task)
            task.save('directory.jsonl',lines,replace=True)
            task.save('stats.json',dump(s),replace=True)
            if st.get('statsDigest')!=s['statsDigest']:
                st['statsDigest']=s['statsDigest']
                _save(task,st)
        except INVALID:
            task.verify()
            return _fallback(task,st,'accounting_unavailable')
    return _receipt(task,'compose' if s['scope']=='review' else 'render_statistics',
                    status='complete',complete=True,pages=st['pages'],rows=len(st['items']),
                    endReason=st['reason'],inferredEnd=st['reason']=='inferred_last_page',
                    emptyPages=st['emptyPages'],unverifiedPageCount=0,valid=s['valid'],
                    dayCount=s['dayCount'],historyState=s['historyState'],omittedRows=s.get('omittedRows',0),
                    statisticsScope=s.get('statisticsScope','annual'))


def _finish_page(st,more,nxt,stop,count,totals,boundary):
    """An available unused token beats every non-authority error, unless the
    year's end is reliable. A total or an estimate never cancels a next page."""
    st['next']=nxt
    if nxt is not None and not boundary:
        st.update(phase='more',reason=None)
        return
    reason='year_boundary' if boundary else 'last_page'
    if not boundary:
        raw=len(st['items'])
        unique=len({r['conversation_id'] for r in st['items'] if r['conversation_id'] is not None})
        known=set(st['totals'])
        if stop:
            reason=stop
        elif more is True:
            reason='missing_cursor'
        elif max(known,default=0)>raw and not (more is False and totals and totals<={unique,raw}):
            reason='short_total'
        elif more is None and count>=COUNT and not (known and known<={unique,raw}):
            reason='unconfirmed_full_page'
        elif more is None and not known.intersection({unique,raw}):
            reason='inferred_last_page'
    if st['gaps'] and reason in ('year_boundary','last_page','inferred_last_page'):
        reason='unverified_pages'
    full=reason in ('year_boundary','last_page','inferred_last_page')
    st.update(phase='ready' if full else 'partial',reason=reason)


def _fingerprint(r):
    # Ignore the carrier and cursor alias. Store no second copy of the page.
    obj=r['response']
    layers=[obj,obj.get('data',{}),obj.get('meta',{}),*r.get('wrapperPaging',())]
    rows=next((layer[k] for layer in layers for k in catalog.COLUMNS if k in layer),None)
    cursors=sorted({cursor_key(layer[k]) for layer in layers for k in NEXT
                    if type(layer.get(k)) in (int,str) and str(layer[k]).strip()})
    key=sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    identity=sha256(dump([key,cursors,failure_kind(obj)]).encode()).hexdigest()
    return identity,key,not rows


def _fold(task,st,batch,*,auto):
    """Consume each new response once. Do not replay old calls or join transports."""
    used=set(st['seen'])
    ids=set(st['ids'])
    prior=set(st.get('native',()))
    added=0
    for i,r in enumerate(batch):
        fault=failure_kind(r['response'])
        if fault=='denied':
            # Revocation and denied access never yield a historical aggregate.
            st.clear()
            st.update(_new(task),phase='denied',reason='access_denied')
            return True
        paired='request' in r
        key=_identity(r) if paired else cursor_key(st['next'])
        call=r.get('call_id')
        stamp,row_key,empty=_fingerprint(r)
        following=_identity(batch[i+1]) if i+1<len(batch) else None
        # A host may supply the final page again with previously missing
        # pagination metadata. Accept that signal once, without re-adding rows.
        if (st['next'] is None and st.get('tailRows')==row_key and not fault
                and (not empty or paired and key==st.get('tailRequest') or call in ids)
                and not st['window'].get('boundary') and not r.get('pageIssue')
                and (not paired or key==st.get('tailRequest'))):
            _,(_,fresh,_,_)=catalog.navigation(r,used,following)
            if fresh is not None and stamp not in prior:
                st.update(phase='more',reason=None,next=fresh)
                st.pop('statsDigest',None)
                st['native'].append(stamp)
                added+=1
            continue
        if call in ids or (paired and key in used):
            continue
        # Anonymous native results also support idempotent replay of a batch.
        if not paired and stamp in prior:
            if empty and call is None and st['phase']=='more' and len(batch)==1:
                st['ambiguous']=True
            if not empty or call is None:
                continue
        st.pop('ambiguous',None)
        if paired and key!=cursor_key(st['next']) and st['phase']!='partial':
            if auto:
                raise TraceGap('轨迹漏页，请整批交接原生返回，不重取。')
            # A direct snapshot can still salvage verified rows across a missing
            # response. Do not present a known gap as a complete year.
            st['gaps']+=1
            st['window']['uncertain']=True
        if call is not None:
            ids.add(call)
            st['ids'].append(call)
        st.setdefault('native',[]).append(stamp)
        if key not in used:
            used.add(key)
            st['seen'].append(key)
        st.update(tailRows=row_key,tailRequest=key)
        layers,(more,nxt,totals,stop)=catalog.navigation(r,used,following)
        counts=[(k,_count_hint(layer[k])) for layer in layers for k in PAGE_COUNTS.intersection(layer)]
        start=len(st['items'])
        page,size,issue=catalog.accept(st,r,task,layers,counts,fault)
        if not fault:
            st['totals']=sorted(set(st['totals'])|totals)
        zone=local_zone(st.get('timezone'),st['local'])
        win=behavior.order_evidence(st['window'],layers)
        if issue or r.get('orderUncertain'):
            win['uncertain']=True
        if win.get('boundary') and not all(behavior.before_year(row,zone) for row in st['items'][start:]):
            win['uncertain']=True
        if win.get('uncertain') or win.get('order')=='other':
            win.pop('boundary',None)
        if page is not None:
            win=behavior.check(win,page,local=zone)
        st['window']=win
        st['pages']+=1
        st.pop('statsDigest',None)
        _finish_page(st,more,nxt,stop,size,totals,bool(win.get('boundary')))
        added+=1
    return bool(added)


def _automatic(task,st):
    """The optional adapter reads only newly appended events of the chosen source."""
    if not st['anchor']:
        return [],None
    anchor=dict(st['anchor'])
    try:
        batch=list(records(task,anchor,record_failure=True))
    except PendingResult:
        return [],_pending(task,st,'await_directory','目录调用在途，等待原返回。已收到就直接交接，不能重发。')
    except TraceUnavailable:
        # Loss of an optional transport cannot invalidate a committed result.
        if st['phase']!='new':
            st['anchor']=None
            return [],None
        return [],_need(task,st)
    except TraceGap:
        return [],_need(task,st,'自动记录不完整，切换到本轮工具的原始目录，禁止重新取页。')
    st['anchor']=anchor
    return batch,None


def _restore(task):
    """Never grant a fresh first request on a missing or unreadable checkpoint."""
    if _denied(task):
        return dict(_new(task),phase='denied',reason='access_denied')
    try:
        return _load(task)
    except INVALID:
        task.verify()
        return None


def _existing(task):
    try:
        s=catalog.verified_stats(task.work,task.binding)
        return _receipt(task,'compose' if s['scope']=='review' else 'render_statistics',
                        valid=s['valid'],dayCount=s['dayCount'],endReason='verified_stats')
    except INVALID:
        return _need(task,{},'断点不可用。交接本轮完整原生目录，不重取。')


def consume(request,destination,*,resume=False,beijing_local=False,direct=False,direct_file=False):
    task=catalog.Round(request,Path(destination).parent)
    require(task.private(destination).name==CATALOG,'请使用本轮 catalog.json')
    with writer_lock(task.work/CATALOG):
        task.verify()
        st=_restore(task)
        if st is None:
            if not (direct or direct_file):
                return _existing(task)
            # Recovery uses an already obtained native batch, never a new list.
            st=_new(task)
        if st['phase']=='denied':
            return _fallback(task,st)
        if beijing_local and not st['local']:
            st['local']=True
            st.pop('statsDigest',None)
        if direct or direct_file:
            with direct_input(task,direct_file) as payload:
                batch=direct_records(task,payload,record_failure=True)
                st['anchor']=None
                added=_fold(task,st,batch,auto=False)
                _save(task,st)
        else:
            batch,pending=_automatic(task,st)
            if pending:
                return pending
            try:
                added=_fold(task,st,batch,auto=True)
            except TraceGap as exc:
                return _need(task,st,str(exc))
            if added or beijing_local:
                _save(task,st)
        task.verify()
        if not added and not resume and st['phase']=='more':
            return _need(task,st,'本批已处理。先核对同轮调用，补交新结果或用 --resume 恢复，不重复取页。')
        return _outcome(task,st,resume=not added)


def revision(request,work):
    """Lightweight change hint only. No data is loaded from the trajectory."""
    task=catalog.Round(request,work)
    def tag(path):
        try:
            s=path.lstat()
            return s.st_ino,s.st_size,s.st_mtime_ns
        except OSError:
            return None
    return tuple(tag(task.work/k) for k in (CATALOG,STAGED,'stats.json','directory.jsonl'))+(
           tag(task.work.parent/TRACE),)


def delivery_gate(request,work,*,repair=False):
    """Use the last decision, not a replay of collection. New results take priority."""
    task=catalog.Round(request,work)
    path=task.work/CATALOG
    with writer_lock(path):
        task.verify()
        st=_restore(task)
        if st is None:
            if not _started(task):
                command=['python3','-S','scripts/runner.py','scripts/discovery.py',
                         '--request',str(task.request.resolve()),'--begin']
                return _receipt(task,'start_directory',beginCommand=command)
            old=_existing(task)
            return None if old['yearComplete'] else old
        if st['phase']=='denied':
            return _fallback(task,st)
        staged=task.work/STAGED
        if not staged.is_symlink() and staged.is_file() and staged.stat().st_nlink==1:
            return _need(task,st,'本轮已有待交接的返回，先执行 directFileCommand，不重取。')
        if st['anchor']:
            batch,pending=_automatic(task,st)
            if pending:
                return pending
            if batch:
                return _pending(task,st,'submit_directory','有本轮新增返回，执行 batchCommand，不重取。')
        if st['phase']=='ready':
            if not repair:
                try:
                    s=catalog.verified_stats(task.work,task.binding)
                    if s.get('statsDigest')==st.get('statsDigest'):
                        return None
                except INVALID:
                    pass
            result=_outcome(task,st,repair=repair)
            return None if result['yearComplete'] else result
        return _outcome(task,st,resume=True,repair=repair)


def recovery_stats(request,work):
    task=catalog.Round(request,work)
    st=_restore(task)
    if not st or st['phase'] not in ('ready','partial'):
        return 'unavailable',None
    summary=_summary(st)
    task.verify()
    return ('partial',summary) if summary else ('unavailable',None)


def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--request',type=Path,required=True)
    p.add_argument('--catalog',type=Path,required=True)
    p.add_argument('--brief',action='store_true')
    p.add_argument('--beijing-local',action='store_true')
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument('--from-trajectory',action='store_true')
    source.add_argument('--resume',action='store_true')
    source.add_argument('--direct',action='store_true')
    source.add_argument('--direct-file',action='store_true')
    a=p.parse_args()
    return consume(a.request,a.catalog,resume=a.resume,beijing_local=a.beijing_local,
                   direct=a.direct,direct_file=a.direct_file)


if __name__=='__main__':
    try:
        print(dump(main()))
    except INVALID as exc:
        sys.exit('目录交接未完成。'+str(exc))
