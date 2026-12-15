"""直播解析与短链展开，不导出浏览器认证材料。"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit, urljoin, parse_qs, urlunsplit
from runtime.http_fetch import safe_failure

from runtime.stream_hosts import browser_page, web_url

ERRORS={'HS_FETCH_FAILED','HS_PAGE_UNAVAILABLE','HS_AUTH_REQUIRED','HS_STREAM_UNAVAILABLE','HS_LIVE_STATE_UNKNOWN','BROWSER_SOURCE_TIMEOUT','BROWSER_SOURCE_TASK_CLOSED','INVALID_BROWSER_SOURCE'}


class HsLiveError(Exception):
    def __init__(self,code,diagnostic=None):
        super().__init__('直播来源暂不可用')
        self.code=code;self.retryable=code=='HS_FETCH_FAILED';self.source_failure=safe_failure(diagnostic)


def validate_url(value):
    if browser_page(value):
        return value
    raise HsLiveError('INVALID_INPUT')


def candidate(value,now=None):
    now=time.time()*1000 if now is None else now
    if not isinstance(value,str) or len(value)>8192 or re.search(r'[\x00-\x20]',value):return None
    try:
        u=urlsplit(value)
        if (u.scheme not in ('http','https') or u.username or u.password or not web_url(value) or "1" in parse_qs(u.query).get("only_audio", [])
                or not u.path.lower().endswith('.flv') or u.fragment or u.port not in (None,80,443)):return None
        for expiry in parse_qs(u.query,keep_blank_values=True).get('expire',[]):
            if not re.fullmatch('[0-9]+',expiry) or int(expiry)<now/1000+60:return None
        return value
    except ValueError:return None


def fetch(url, *, timeout=8, cancel=None, probe=False, platform='hs'):
    args=[sys.executable,'-I',str(Path(__file__).with_name('hs_http.py'))]
    payload=json.dumps({'url':url,'timeout':max(.1,timeout),'probe':probe,'platform':platform}).encode()
    deadline=time.monotonic()+timeout
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as process:
        try:
            while True:
                if cancel and cancel():raise HsLiveError('SOURCE_CANCELLED')
                left=deadline-time.monotonic()
                if left<=0:raise HsLiveError('HS_FETCH_FAILED',{'kind':'network_timeout'})
                try:output,_=process.communicate(payload,timeout=min(.2,left));break
                except subprocess.TimeoutExpired:payload=None
            try:result=json.loads(output)
            except (ValueError,TypeError):raise HsLiveError('HS_FETCH_FAILED') from None
            if result.get('error'):raise HsLiveError('HS_FETCH_FAILED',result.get('diagnostic'))
            return result
        finally:
            if process.poll() is None:process.kill()
            process.communicate()


def validate_browser(page,value,now=None):
    now=time.time()*1000 if now is None else now
    try:
        at=value['captured_at']
        if type(at) is not int or at>now+5000 or now-at>120000 or validate_url(value.get('input_url',value['page_url']))!=page or not validate_url(value['page_url']):raise ValueError()
        if value.get('status') == 'not_live' and set(value) <= {'input_url','page_url','captured_at','status'}:
            return {'status':'not_live','sourceType':'hs','sourceMethod':'browser'}
        url=candidate(value['stream_url'],now)
        if not url:raise ValueError()
        return {'status':'ready','streamUrl':url,'sourceType':'hs','sourceMethod':'browser'}
    except (KeyError,TypeError,ValueError,HsLiveError):raise HsLiveError('INVALID_BROWSER_SOURCE') from None


def probe_failure(response):
    status=response.get('status')
    if type(status) is int and 400<=status<=599:
        return {'kind':'http_error','http_status':status}
    return {'kind':'invalid_response'}


def resolve_live(value, *, browser_source=None, transport=fetch, cancel=None, timeout_ms=15000):
    deadline=time.monotonic()+timeout_ms/1000
    page=validate_url(value)
    # A current browser observation already identifies the stream; do not spend its
    # validity window retrying an unrelated anonymous API before probing it.
    if browser_source is not None:
        result=validate_browser(page,browser_source)
        if cancel and cancel():raise HsLiveError('SOURCE_CANCELLED')
        left=deadline-time.monotonic()
        if left<=0:raise HsLiveError('HS_FETCH_FAILED',{'kind':'network_timeout'})
        if result['status']=='not_live':return result
        response=transport(result['streamUrl'],timeout=min(8,left),cancel=cancel,probe=True)
        if not response.get('ready'):
            raise HsLiveError('HS_STREAM_UNAVAILABLE',probe_failure(response))
        return result
    raise HsLiveError('HS_STREAM_UNAVAILABLE')
