"""Validate local annual statistics and page through ID-free title/time pairs."""
import hashlib
import json

import checkpoint
from compact import read, require
from work_topics import distribution


def stats_digest(summary):
    """Catch accidental edits to calculated values, flags and the input digest."""
    fields = {k:v for k,v in summary.items() if k!="statsDigest"}
    payload = json.dumps(fields, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",",":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def verified_stats(work, plan):
    stats = read(work/'stats.json')
    require(isinstance(stats,dict) and stats.get('complete') is True and
            stats.get('year') == 2026 and stats.get('runId') == plan['runId']
            and stats.get('scope') == plan['scope'], '请先完成本轮授权目录核算')
    require(stats.get('statsDigest') == stats_digest(stats), '统计有改动，请核对本轮核算结果')
    directory = work/'directory.jsonl'
    require(directory.is_file() and not directory.is_symlink(), '本轮缺少有效的目录')
    raw=directory.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == stats.get('directoryDigest'),
            '本轮统计与目录不符')
    if 'topicSample' not in stats:
        # A previously sealed v170 run can resume without refetching or altering its files.
        topics=distribution(json.loads(line)[1] for line in raw.splitlines() if line.strip())
        require(topics['topicTotal']==stats['valid'],'本轮目录与有效对话数不符')
        stats.update(topics)
        stats['statsDigest']=stats_digest(stats)
    return stats


def window(work, request, offset, peak_only=False):
    """Local directory reading aid. The only input is this round's ID-free directory."""
    plan = checkpoint.authorize(request, work)
    require(plan['scope']=='review', '单独统计不使用写作素材')
    s = verified_stats(work, plan)
    require(0 <= offset <= s['valid'], '请使用从零开始的目录位置')
    peak_dates=set(s.get('peakDates',[]))
    if peak_only and not peak_dates and s['valid']:
        # Older same-round summaries listed just one date.
        from collections import Counter
        with (work/'directory.jsonl').open(encoding='utf-8') as data:
            dates=Counter(json.loads(line)[0][:10] for line in data)
        peak_dates={day for day,n in dates.items() if n==s['opened']}
    rows = []
    next_offset = None
    size = 0
    with (work/'directory.jsonl').open(encoding='utf-8') as data:
        for i,line in enumerate(data):
            if i < offset:
                continue
            if peak_only and line[2:12] not in peak_dates:
                continue
            if rows and (len(rows)>=120 or size+len(line)>6500):
                next_offset = i
                break
            rows.append(json.loads(line))
            size += len(line)
    require(checkpoint.authorize(request,work)==plan,'本轮授权已失效')
    return dict(records=rows, nextOffset=next_offset, complete=next_offset is None)
