"""Legacy pre-entry adapter. The active Skill calls snapshot.py directly."""
import argparse
import json
from pathlib import Path
import snapshot
from intent import classify, next_context


def route(query,context='none',*,entry=None,is_first_turn=None,campaign_active=None,
          mcdonalds_exclusive=None,campaign_supported=None):
    # Keep accepting old request.json files. Entry never confers intent.
    result,declined=classify(query,context,is_first_turn=is_first_turn,campaign_active=campaign_active,
                             mcdonalds_exclusive=mcdonalds_exclusive,campaign_supported=campaign_supported)
    if declined and result['workReview']:
        result['skipReward']=True
        if snapshot.delivery_limits(query)[1]:
            result['fileOnly']=True
    return result


def from_request(data):
    if not isinstance(data,dict) or set(data)-snapshot.ROUTING_FLAGS-{
            'query','context','entry','scope','fileOnly','skipReward'}:
        raise ValueError('请核对本轮入口字段')
    if any(type(data[k]) is not bool for k in snapshot.ROUTING_FLAGS.intersection(data)):
        raise ValueError('宿主入口标记须为布尔值')
    if 'scope' in data and not data.get('query'):
        return snapshot._entry_plan(data,data['scope'])
    return route(data.get('query'),data.get('context','none'),entry=data.get('entry','chat'),
                 is_first_turn=data.get('isFirstTurn'),campaign_active=data.get('campaignActive'),
                 mcdonalds_exclusive=data.get('mcdonaldsExclusive'),
                 campaign_supported=data.get('campaignSupported'))


def read_request(path):
    # Existing sessions must not fall back to the pre-entry matcher.
    if snapshot._file(path).exists():
        return snapshot.dispatch(path)
    return from_request(snapshot._request_info(path))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='兼容旧宿主的入口。正式流程由 snapshot.py 登记授权')
    parser.add_argument('--request',type=Path,required=True,help='本任务原始请求文件，确认后仍沿用它')
    actions=parser.add_mutually_exclusive_group()
    actions.add_argument('--answer',type=Path,help='首次复核直接提交最外层 interaction.ask 的真实选择，无需先调用脚本申请编号')
    actions.add_argument('--withdraw',action='store_true',help='用户撤回本轮授权，停止后续处理')
    args=parser.parse_args()
    try:
        value=(snapshot.dispatch(args.request,answer=args.answer,revoke=args.withdraw)
               if args.answer or args.withdraw else snapshot.prompt(args.request))
        print(json.dumps(value,ensure_ascii=False))
    except (ValueError,OSError,KeyError,TypeError) as err:
        parser.error(str(err))
