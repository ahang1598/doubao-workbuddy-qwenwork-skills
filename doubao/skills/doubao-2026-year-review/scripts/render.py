"""Validate and render a private standalone report. No campaign calls are made here."""
import argparse
import json
from pathlib import Path
import re
import sys

import checkpoint
from compact import require, dump
from upsert import write_report, write, writer_lock
from themes import recovery_report, _recovery_metrics

FOLDER = Path(__file__).resolve().parents[1]
VERSION = "v198"
TEMPLATE = FOLDER / "assets" / "review.html"


def reward_marker(work, plan, *, consume):
    path = work / 'reward_state.json'
    if plan['scope'] != 'review' or plan.get('fileOnly') or plan.get('skipReward'):
        return False
    try:
        with writer_lock(path):
            if path.is_symlink():
                return False
            if not consume and not path.exists():
                write(path, dump({'version': 1, 'runId': plan['runId'],
                                  'query': {'status': 'not_started'},
                                  'delivery': {'card_emitted': False, 'report_sent': False,
                                               'fixed_text_sent': False}, 'end_state': ''}))
                return True
            state = json.loads(path.read_text(encoding='utf-8'))
            if (state['runId'] != plan['runId'] or state['end_state'] != ''
                    or state['delivery']['report_sent'] is not False
                    or state['delivery']['card_emitted'] is not False
                    or state['query']['status'] != 'not_started'):
                return False
            if consume:
                state['query']['status'] = 'calling'
                write(path, dump(state), replace=True)
            return True
    except (OSError, ValueError, KeyError, TypeError):
        return False


def build_html(d):
    from themes import render_main
    return render_main(d,TEMPLATE)


# Only data, presentation and I/O errors use fallback. Authorization checks
# sit outside these boundaries and are repeated before and after publication.
RECOVERABLE=(OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError,
             IndexError,ArithmeticError,RecursionError,ImportError,RuntimeError,re.error)


def _verify(args,plan):
    require(checkpoint.authorize(args.request,args.work)==plan,'授权已变更，停止生成与交付')


def _standard(args,plan,calendar=False):
    from editions import calendar_draft, edition_for
    from insights import facts
    from reading import verified_stats
    from preflight import approved_input
    if calendar:
        stats=verified_stats(args.work,plan)
    else:
        current,stats,draft=approved_input(args.request,args.work,args.stats_only)
        require(current==plan,'授权已变更')
    if args.stats_only:
        data,edition=facts(stats),'statistics'
    else:
        from correspondence import fixed_reply
        from moments import local_rows, writing_facts
        from narrative import parse
        rows=list(local_rows(args.work))
        evidence=writing_facts(rows,stats)
        evidence['dates']={(t.month,t.day) for t,_,_ in rows}
        evidence['rows']=rows
        if calendar:
            draft=calendar_draft(stats,evidence)
        data,_=parse(stats,draft,evidence)
        edition=edition_for(stats)
    if stats.get('omittedRows'):
        data['omittedRows']=stats['omittedRows']
    return data,edition


def _metrics(args,plan):
    """Never turn a missing source into zero or promote a checkpoint to annual stats."""
    if args.no_data:
        return 'unavailable',None
    try:
        from reading import verified_stats
        stats=verified_stats(args.work,plan)
        coverage,_=_recovery_metrics('complete',stats)
        return coverage,stats if coverage!='unavailable' else None
    except RECOVERABLE:
        _verify(args,plan)
    try:
        from pages import recovery_stats
        coverage,stats=recovery_stats(args.request,args.work)
        coverage,_=_recovery_metrics('partial' if coverage=='partial' else 'unavailable',stats)
        return coverage,stats if coverage=='partial' else None
    except RECOVERABLE:
        _verify(args,plan)
        return 'unavailable',None


def _publish(args,plan,html):
    """Retry a failed destination in the approved workspace without clobbering a file."""
    name='豆包工作2026年度统计.html' if args.stats_only else '豆包工作2026年度回顾.html'
    default=args.work/name
    paths=[args.output] if args.output else []
    if default not in paths:
        paths.append(default)
    for path in paths:
        _verify(args,plan)
        try:
            file=write_report(path,html)
        except RECOVERABLE:
            continue
        try:
            require(file.read_bytes()==html.encode('utf-8'),'成品核验失败')
        except RECOVERABLE:
            file.unlink(missing_ok=True)
            continue
        try:
            _verify(args,plan)
        except Exception:
            file.unlink(missing_ok=True)
            raise
        return file
    return None


def _formal(args,plan,file,data,calendar):
    if plan['scope']=='statistics':
        return {'file':str(file)}
    from correspondence import fixed_reply
    order=['file'] if plan.get('fileOnly') else ['file','reply']
    result={'deliveryOrder':order,'file':str(file),
            'reply':fixed_reply(data['title']) if 'reply' in order else ''}
    if calendar:
        result.update(fallback=True,strategy='calendar',coverage='complete')
    if reward_marker(args.work,plan,consume=False):
        result['deliveryOrder'].insert(0,'card')
    return result


def _compact(args,plan,*,inline=False):
    _verify(args,plan)
    coverage,stats=_metrics(args,plan)
    _verify(args,plan)
    html,text=recovery_report(plan['scope'],coverage,stats)
    file=None if inline or not html else _publish(args,plan,html)
    _verify(args,plan)
    if file is not None:
        result=dict(fallback=True,strategy='compact',coverage=coverage,
                    deliveryOrder=['file'],file=str(file))
    else:
        result=dict(fallback=True,strategy='inline',coverage=coverage,
                    deliveryOrder=['inline'],inlineReport=text)
    return result


def main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--request',type=Path,required=True)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--require-version',choices=[VERSION])
    parser.add_argument('--stats-only',action='store_true')
    parser.add_argument('--recover',action='store_true')
    parser.add_argument('--compact',action='store_true')
    parser.add_argument('--no-data',action='store_true')
    target=parser.add_mutually_exclusive_group()
    target.add_argument('--output',type=Path)
    target.add_argument('--check',action='store_true')
    target.add_argument('--inline',action='store_true')
    target.add_argument('--begin-reward',action='store_true')
    args=parser.parse_args()
    plan=checkpoint.authorize(args.request,args.work)
    if args.begin_reward:
        require(not (args.recover or args.compact or args.no_data), '查奖与恢复交付不能同时执行')
        result={'canQuery':not args.stats_only and reward_marker(args.work,plan,consume=True)}
        _verify(args,plan)
        return result
    require(args.stats_only==(plan['scope']=='statistics'),'输出与本轮授权范围不一致')
    require(args.recover or args.check or args.output,'请指定检查或交付方式')
    require(not args.recover or not args.check,'检查和交付须分别执行')
    require(args.recover or not (args.no_data or args.inline or args.compact),'简报选项需要 --recover')
    # This check is deliberately outside every render-error handler. A usable
    # cursor must never be converted into a partial or empty report by a flag.
    from pages import delivery_gate
    progress=delivery_gate(args.request,args.work,repair=not args.check)
    if progress and (args.check or not progress.get('fallbackAllowed')):
        return progress
    if progress:
        # A transport fault does not erase verified information from other pages.
        # Denied access remains a separate privacy boundary.
        args.no_data=progress.get('endReason')=='access_denied'
        return _compact(args,plan,inline=args.inline)
    if args.check:
        # A check is advisory. It never creates an artifact, calls a tool or issues a card.
        try:
            data,edition=_standard(args,plan)
            build_html(data)
        except RECOVERABLE as exc:
            _verify(args,plan)
            raise ValueError('预检未通过。'+str(exc)+' 可修正一次，再执行 --output 或本轮 recoveryCommand，禁止重复取页。') from None
        _verify(args,plan)
        return {'version':VERSION,'ready':True,'pages':len(data['pages']),'edition':edition}
    if args.no_data or args.inline or args.compact:
        return _compact(args,plan,inline=args.inline)
    # Keep a valid original. If its copy cannot be used, rebuild once solely from
    # verified dates. A missing template does not benefit from another writing pass.
    for calendar in ([False] if args.stats_only else [False,True]):
        _verify(args,plan)
        try:
            data,_=_standard(args,plan,calendar=calendar)
        except RECOVERABLE:
            continue
        try:
            html=build_html(data)
        except RECOVERABLE:
            break
        file=_publish(args,plan,html)
        if file is not None:
            return _formal(args,plan,file,data,calendar)
        return _compact(args,plan,inline=True)
    return _compact(args,plan)


if __name__=='__main__':
    try:
        print(dump(main()))
    except RECOVERABLE as exc:
        sys.exit(str(exc))
