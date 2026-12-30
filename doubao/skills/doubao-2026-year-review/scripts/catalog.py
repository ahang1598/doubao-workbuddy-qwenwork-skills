"""Project one native listing page and calculate figures from the private directory."""
import argparse
import hashlib
from pathlib import Path
import sys

import checkpoint
from upsert import write

# Existing listing, analysis and rendering callers import these names from catalog.
from activity import BJ, YEAR, stamp
from compact import (
    COLUMNS, COUNT, CREATED, KEY, NOT_DIRECTORY, TITLE,
    _same, _scalar, _unique,
    dump, first, pagination, project, require, unwrap,
)
from curation import select
from reading import stats_digest, verified_stats, window
from special_days import stats


class Round:
    """Do not resume another request's cursor or consume an unapproved source."""
    def __init__(self, request, work):
        self.request, self.work = Path(request), Path(work)
        ticket = checkpoint.authorize(self.request, self.work)
        self.binding = {k:ticket[k] for k in ("runId","scope")}

    def verify(self):
        ticket = checkpoint.authorize(self.request, self.work)
        require(all(ticket.get(k)==v for k,v in self.binding.items()), "本次授权已失效")

    def match(self, data, *, required=False):
        for k,v in self.binding.items():
            if required or k in data:
                require(data.get(k)==v, "目录与本轮请求不匹配")

    def private(self, path):
        path = Path(path)
        require(not path.is_symlink() and path.resolve().parent==self.work.resolve(),
                "分页文件应保存在本轮工作目录内")
        return path

    def save(self, name, content, replace=False):
        self.verify()
        write(self.work/name, content, replace=replace)


def navigation(record,seen=(),following=None):
    reply=record["response"]
    layers=[reply]+[reply[k] for k in ("data","meta") if isinstance(reply.get(k),dict)]
    layers+=record.get("wrapperPaging",[])
    result=pagination(layers,seen=seen,following=following)
    more,nxt,totals,stop=result
    if record.get('invalidPaging') and nxt is None and more is not False and not stop:
        result=more,nxt,totals,'invalid_paging'
    return layers,result


def accept(st,record,task,layers,counts,fault):
    """Keep usable starts and report gaps separately from the next cursor."""
    issue=record.get('pageIssue')
    if fault:
        issue='tool_error'
    rows,excluded=[],set()
    data=None
    if not fault and issue in (None,'invalid_rows'):
        try:
            data=unwrap(record['response'],task)
            if not any(k in data for k in COLUMNS):
                data=None
                if not counts or any(n!=0 for _,n in counts):
                    issue='missing_array'
            else:
                rows,excluded=project(data,page=True)
                if any(n is not None and n!=len(rows) and (k!='count' or n!=COUNT) for k,n in counts):
                    issue='count_mismatch'
                zone=data.get('timezone')
                if zone:
                    if st.setdefault('timezone',zone)!=zone:
                        issue='timezone_conflict'
                        # A zoned ISO or epoch is still self-contained.
                        st['timezone']='unknown'
        except (ValueError,TypeError,OverflowError):
            data=None
            issue='invalid_directory'
    st['items'].extend(rows)
    st['excludedKeys'].extend(sorted(excluded))
    if issue:
        st['gaps']+=1
    elif not rows:
        st['emptyPages']+=1
    return data,len(rows),issue


def summarize(state,task):
    before,seq,personal,omitted=select(state,state['currentKey'],state['local'])
    if seq:
        s = stats(before,seq)
    else:
        s = dict(year=YEAR,before=before,valid=0,dayCount=0,weekday=None,weeks=0,
                 calendarFact={},period=None,periodCount=0,timeFact={},periodTies=0,peakTies=0,month=None,date=None,
                 peakDates=[],periodWeeks=None,timePrecision=None,
                 opened=None,counts={},categories=[],topicSample=0,topicTotal=0,
                 topicUnclassified=0,topicBreakdown={})
    # Physical lines are records, even for titles containing control characters.
    text = "".join(dump([t.isoformat(" ")[:p],title])+"\n" for t,title,p in seq)
    for ch in ("\x85","\u2028","\u2029"):
        text = text.replace(ch,"\\u%04x"%ord(ch))
    s.update(complete=True,personalHistory=personal,
             historyState="current" if seq else "no_current_year" if personal else "empty",
             directoryDigest=hashlib.sha256(text.encode("utf-8")).hexdigest(),**task.binding)
    if omitted:
        s.update(omittedRows=sum(omitted.values()),omittedByReason=omitted,
                 statisticsScope='verified_records')
    s["statsDigest"] = stats_digest(s)
    return s,text


def main():
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument("--request",type=Path,required=True)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--window",type=int,required=True)
    p.add_argument("--peak-day",action="store_true")
    a=p.parse_args()
    return window(a.work, a.request, a.window, a.peak_day)


if __name__=="__main__":
    try:
        print(dump(main()))
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError,OSError) as exc:
        sys.exit("目录未就绪。"+str(exc))
