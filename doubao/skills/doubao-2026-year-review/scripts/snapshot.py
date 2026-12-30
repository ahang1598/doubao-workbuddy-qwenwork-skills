"""One explicit host-confirmed choice per private request, before any history access.

The host is responsible for authenticating interaction.ask events. A binding prevents
accidental replay or reuse, not forgery by a writer with access to private files.
"""
from hashlib import sha256
import argparse
import json
import re
import unicodedata
from pathlib import Path
from uuid import uuid4

TOOL_NAME = 'interaction.ask'
REVIEW = """允许豆包读取你的历史对话信息，
并在云端生成 2026 年度回顾吗？"""

STATISTICS = """一起看看我们的 2026 年度对话统计吧！

为了生成统计页，我会查看历史对话的标题和创建时间，不读取对话正文。相关信息会像日常问答一样，由豆包在云端处理。"""

DECLINE = '暂不生成'
NOTICES = {
    'review': (REVIEW, '同意并生成'),
    'statistics': (STATISTICS, '同意并生成我的年度统计页'),
}
BLOCKED = '本轮未获得有效确认，停止取材、生成和活动。'
# Optional, trusted routing metadata. Never infer this from user text or history.
ROUTING_FLAGS = frozenset(('isFirstTurn','campaignActive','mcdonaldsExclusive','campaignSupported'))


class ConfirmationError(ValueError):
    """A diagnostic with no receipt contents or personal data."""


def _check(ok, detail=''):
    if not ok:
        raise ConfirmationError(BLOCKED + detail)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        _check(key not in result)
        result[key] = value
    return result


def _json(path):
    path = Path(path)
    _check(not path.is_symlink() and path.is_file() and path.stat().st_size <= 8192)
    value = json.loads(path.read_text('utf-8-sig'), object_pairs_hook=_unique)
    _check(isinstance(value, dict))
    return value


def _file(request):
    request = Path(request)
    return request.with_name(request.name + '.consent.json')


def _identity(request, state, *, legacy=False):
    request = Path(request)
    scope = state['scope']
    _check(isinstance(scope, str) and scope in NOTICES and not request.is_symlink() and request.is_file())
    st = request.stat()
    # Sync tools can touch the same file. Keep its identity, path and exact content
    # bound to the current choice. Older receipts still use their original binding.
    stamp = st.st_mtime_ns if legacy else ['v178', st.st_dev, request.parent.stat().st_ino]
    record = [sorted(state['limits']), str(request.resolve()), stamp, st.st_ino, scope,
              state['consentId'], state['status'], TOOL_NAME,
              *NOTICES[scope], DECLINE, sha256(request.read_bytes()).hexdigest()]
    return sha256(json.dumps(record, ensure_ascii=False).encode('utf-8')).hexdigest()


def _load(request):
    state = _json(_file(request))
    _check(set(state) == {'consentId', 'scope', 'binding', 'status', 'limits'})
    limits=state['limits']
    _check(isinstance(limits,dict) and set(limits)<={'fileOnly','skipReward'}
           and all(value is True for value in limits.values()))
    _check(not limits.get('fileOnly') or limits.get('skipReward'))
    token = state['consentId']
    _check(isinstance(token, str) and len(token) == 32 and
           all(c in '0123456789abcdef' for c in token))
    _check(state['status'] in ('pending', 'approved', 'declined', 'cancelled', 'withdrawn'))
    _check(state['binding'] == _identity(request, state)
           or state['binding'] == _identity(request, state, legacy=True),
           '原请求文件、授权状态或所在目录已改变。')
    return state


def _save(request, state):
    from upsert import _atomic
    state['binding'] = _identity(request, state)
    _atomic(_file(request), json.dumps(state, separators=(',', ':')).encode('utf8'))


NO_REWARD = re.compile(
    r'(?:不需要|不用|无需|不想要?|不要|拒绝|取消|别|不)'
    r'(?:再|给我|给|帮我|替我|调用|触发|调|查|额外|附上|另外|显示|展示|弹出|弹|发放|发送|参加|参与|提供|领取|领|出|加|发|的|任何|这个|这次|豆包|年终|附带|附加|带上|推送|个){0,8}'
    r'(?:(?:活动|发奖|抽奖|领奖|奖励)?卡片?|福袋|奖励|奖品|抽奖|领奖|领券|鸡腿|活动|彩蛋|附加内容|额外内容|(?:附加|附带)任何内容|额外的内容)'
    r'|(?:只|仅)(?:需|给我|要|发我)(?:一份)?(?:报告本身|回顾本身|正文|html附件|html文件|html|网页本身|附件|报告|回顾|网页)(?=$|[。！？，、,;；!?\n])'
    r'|(?:(?:活动|发奖|抽奖|领奖|奖励)?卡片?|福袋|奖励|抽奖|彩蛋)(?:就)?(?:算了|免了|不用了|不要了)', re.I)


def delivery_limits(query):
    """Read opt-outs on older envelopes. This never chooses a product."""
    text=unicodedata.normalize('NFKC',query).casefold()
    text=re.sub(r'[\s\u200b-\u200d\ufeff]+','',text)
    file_only=bool(re.search(
        r'(?:只|仅)(?:需|给我|要|发我)(?:一份)?(?:html附件|html文件|html|附件|网页本身|网页)(?=$|[。!?,、;])',
        text))
    return bool(NO_REWARD.search(text)),file_only


def _request_info(request):
    """Read the entry's declaration; neither scope nor text proves consent."""
    path = Path(request)
    _check(path.is_file() and not path.is_symlink())
    data = json.loads(path.read_text('utf-8-sig'), object_pairs_hook=_unique)
    _check(isinstance(data,dict) and set(data) <= ROUTING_FLAGS | {
        'scope', 'fileOnly', 'skipReward', 'query', 'context', 'entry'})
    _check(all(type(data[key]) is bool for key in ROUTING_FLAGS.intersection(data)))
    if 'scope' in data:
        _check(isinstance(data['scope'], str) and data['scope'] in NOTICES)
    if 'query' in data:
        _check(isinstance(data['query'],str) and ('scope' in data or data['query'].strip()))
    _check('scope' in data or 'query' in data)
    _check(all(type(data.get(k, False)) is bool for k in ('fileOnly','skipReward')))
    return data


def _entry_plan(data, scope):
    """Only the selected scope controls the product; never classify the message here."""
    _check(scope in NOTICES and data.get('scope', scope)==scope)
    if scope == 'statistics':
        return dict(decision='单独统计', workReview=False, statsOnly=True,
                    html=False, clarify=False, scope=scope)
    out = dict(decision='生成回顾', workReview=True, html=True, clarify=False, scope=scope)
    # Older request files may carry preferences in the original text. This
    # can only suppress extras. It cannot reject a review or widen its scope.
    no_card, file_only = delivery_limits(data['query']) if data.get('query') else (False,False)
    if file_only or data.get('fileOnly'):
        out['fileOnly'] = True
    if (no_card or out.get('fileOnly') or data.get('skipReward')
            or data.get('campaignActive') is False or data.get('campaignSupported') is False):
        out['skipReward'] = True
    return out


def _packet(plan, state):
    status = state['status']
    result = dict(plan, bodyAllowed=False, consentId=state['consentId'], consentGranted=status == 'approved',
                  action=TOOL_NAME if status == 'pending' else status)
    if status != 'approved':
        result.update(html=False, bodyAllowed=False, ready=False)
    if status == 'pending':
        question, accept = NOTICES[state['scope']]
        result.update(nextTool=TOOL_NAME,
                      nextRequest=dict(question=question, options=[accept, DECLINE]))
    return result


def _plan_for_state(state):
    # All consent decisions, including restores, carry the entry's original
    # delivery restrictions. Neither the raw query nor its context is needed.
    return _entry_plan(state['limits'], state['scope'])


def _new_state(plan):
    limits = {k: True for k in ('fileOnly', 'skipReward') if plan.get(k)}
    return dict(consentId=uuid4().hex, scope=plan['scope'], status='pending', limits=limits)


def approved_plan(request, *, scope=None):
    state = _load(request)
    _check(state['status']=='approved' and (scope is None or state['scope']==scope))
    return _packet(_plan_for_state(state), state)


def prompt(request):
    """Compatibility only for a host that has not selected a scope or asked yet."""
    from upsert import writer_lock
    request = Path(request)
    path = _file(request)
    with writer_lock(path):
        if path.exists() or path.is_symlink():
            state = _load(request)
            return _packet(_plan_for_state(state), state)
        data = _request_info(request)
        if 'scope' in data and not data.get('query'):
            scope=data['scope']
        else:
            # A raw query still needs routing, even when a host prefilled scope.
            from routing import from_request
            legacy = from_request(data)
            if not (legacy.get('workReview') or legacy.get('statsOnly')):
                return legacy
            scope = 'statistics' if legacy.get('statsOnly') else 'review'
        _check(not request.with_name(request.name + '.round.json').exists())
        plan = _entry_plan(data, scope)
        state = _new_state(plan)
        _save(request, state)
        return _packet(plan, state)


def _receipt(answer):
    """Ignore known transport identifiers only. Never infer a click from metadata."""
    _check(isinstance(answer, dict) and answer.get('source') == TOOL_NAME,
           '需要本次 interaction.ask 的真实按钮回执。')
    metadata = set()
    for names in (('toolCallId','tool_call_id'), ('traceId','trace_id'), ('eventId','event_id'),
                  ('createdAt','created_at'), ('timestamp',)):
        present = [answer[k] for k in names if k in answer]
        if present:
            _check(all(type(v) in (str,int) and v == present[0] for v in present),
                   '回执附加字段有冲突。')
            metadata.update(names)
    if 'requestPath' in answer:
        needed = {'requestPath','question','source','choice'}
    else:
        needed = {'consentId','source','choice'}
    _check(set(answer)-metadata == needed, '请核对本次按钮回执的字段。')


def _question(text):
    # Only presentation whitespace varies between hosts. Keep all wording and punctuation.
    _check(isinstance(text, str), '回执缺少完整授权问题。')
    return re.sub(r'[ \t\r\n\u00a0\u3000]+', '', text)


def respond(request, answer):
    """Bind an actual entry event without running the pre-entry classifier."""
    from upsert import writer_lock
    request = Path(request)
    path = _file(request)
    _receipt(answer)
    with writer_lock(path):
        if 'requestPath' in answer:
            value = answer['requestPath']
            _check(isinstance(value, str) and Path(value).is_absolute()
                   and not Path(value).is_symlink() and Path(value).resolve() == request.resolve(),
                   '回执路径与本轮请求不匹配。')
            text = _question(answer['question'])
            scope = next((s for s, (question, _) in NOTICES.items()
                          if text == _question(question)), None)
            _check(scope is not None, '回执中的问题与授权原文不一致。')
            if path.exists() or path.is_symlink():
                state = _load(request)
                _check(state['status'] != 'pending' and state['scope'] == scope)
            else:
                _check(not request.with_name(request.name + '.round.json').exists())
                state = _new_state(_entry_plan(_request_info(request),scope))
        else:
            state = _load(request)
            _check(answer['consentId'] == state['consentId'], '确认编号不属于本轮。')
        accept = NOTICES[state['scope']][1]
        choice = answer['choice']
        _check(choice in (accept, DECLINE, None), '所选按钮与本次授权范围不匹配。')
        decision = 'approved' if choice == accept else 'declined' if choice == DECLINE else 'cancelled'
        if state['status'] == 'pending':
            state['status'] = decision
            _save(request, state)
        elif state['status'] == 'approved' and decision != 'approved':
            state['status'] = 'withdrawn'
            _save(request, state)
        return _packet(_plan_for_state(state), state)


def withdraw(request):
    from upsert import writer_lock
    with writer_lock(_file(request)):
        state = _load(request)
        state['status'] = 'withdrawn'
        _save(request, state)
        return _packet(_plan_for_state(state), state)



def require(request, *, scope=None, consent_id=None):
    """Fail closed. Never construct a prompt or initialize a round in a guard."""
    _check(request is not None)
    state = _load(request)
    _check(state['status'] == 'approved')
    _check(scope is None or state['scope'] == scope)
    _check(consent_id is None or consent_id == state['consentId'])
    return state['consentId']


def dispatch(request, *, answer=None, revoke=False):
    if revoke:
        _check(answer is None)
        return withdraw(request)
    if answer is not None:
        event = _json(answer)
        if 'requestPath' in event:
            # New entry receipts are written after saving this task's original request.
            _check(Path(answer).stat().st_mtime_ns >= Path(request).stat().st_mtime_ns,
                   '回执早于本轮原始请求。')
        return respond(request, event)
    # A status check never opens a prompt or starts history collection.
    state = _load(request)
    return _packet(_plan_for_state(state), state)


def recovery_command(request,scope):
    """A local-only delivery command, issued exclusively after the actual click."""
    path=Path(request).resolve()
    cmd=['python3','-S','scripts/runner.py','scripts/render.py','--request',str(path),
         '--work',str(path.parent),'--recover']
    if scope=='statistics':
        cmd.append('--stats-only')
    return cmd


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='登记入口的本轮确认、查看授权状态或撤回授权。',allow_abbrev=False)
    parser.add_argument('--request',type=Path,required=True)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--answer',type=Path,help='本次 interaction.ask 的真实回执')
    group.add_argument('--withdraw',action='store_true')
    args=parser.parse_args()
    try:
        result=dispatch(args.request,answer=args.answer,revoke=args.withdraw)
        if result.get('consentGranted') and result.get('action')=='approved':
            result['beginCommand']=['python3','-S','scripts/runner.py','scripts/discovery.py',
                                    '--request',str(args.request.resolve()),'--begin']
            result['collectionRule']='必须先取齐 2026 年。未确认年界且有可用新游标时必须继续，禁止按页数、条数或预计耗时提前交付。'
        print(json.dumps(result,ensure_ascii=False))
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as exc:
        parser.error(str(exc))
