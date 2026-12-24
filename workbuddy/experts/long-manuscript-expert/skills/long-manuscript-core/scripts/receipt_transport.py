"""Read the same research receipt at most twice, under one absolute deadline."""
import errno
import http.client
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from uuid import UUID

import strategy_client_0200 as api


TOTAL_SECONDS = 7.5
ATTEMPT_SECONDS = 4.0
REMOTE_PAUSED = True
TEMPORARY = {'timeout', 'dns_temporary', 'connection_interrupted', 'upstream_unavailable'}
OUTCOMES = TEMPORARY | {'service_paused', 'http_received', 'http_rejected', 'tls_verification', 'dns_error',
                         'connection_failed', 'invalid_response', 'worker_failed'}


def _check_query(path, raw):
    if path != api.RECEIPT_PATH or type(raw) is not bytes or len(raw) > api.MAX_REQUEST_BYTES:
        raise ValueError('invalid original receipt read')
    query = api._strict_json_loads(raw)
    if not isinstance(query, dict) or set(query) != api.RECEIPT_QUERY_FIELDS or query['schema'] != api.RECEIPT_QUERY_SCHEMA:
        raise ValueError('invalid original receipt query')
    consumer = query['consumer']
    if (not isinstance(consumer,dict) or set(consumer) != api.CONSUMER_FIELDS or consumer['product'] != api.PRODUCT
            or type(consumer['version']) is not str or not consumer['version']
            or type(query['request_digest']) is not str or not api.HEX64.fullmatch(query['request_digest'])
            or type(query['request_id']) is not str or str(UUID(query['request_id'])) != query['request_id']
            or api.canonical_bytes(query) != raw):
        raise ValueError('invalid recorded receipt identity')


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, 'redirect refused', headers, fp)


def _network_result(error):
    if isinstance(error,urllib.error.URLError) and isinstance(error.reason, BaseException):
        error = error.reason
    if isinstance(error,ssl.SSLCertVerificationError):
        return 'tls_verification'
    if isinstance(error,socket.gaierror):
        return 'dns_temporary' if error.errno == socket.EAI_AGAIN else 'dns_error'
    if isinstance(error,TimeoutError) or getattr(error,'errno',None) == errno.ETIMEDOUT:
        return 'timeout'
    if isinstance(error,(http.client.RemoteDisconnected, http.client.IncompleteRead, ConnectionResetError,
                         ConnectionAbortedError, BrokenPipeError, ssl.SSLEOFError)):
        return 'connection_interrupted'
    return 'connection_failed'


def _read_once(raw, limit, test_origin=None):
    return {"outcome":"service_paused"}


def _attempt(raw, budget, test_origin):
    if REMOTE_PAUSED:
        return {"outcome":"service_paused"}
    # A fresh child owns the whole socket. A timeout kills and reaps it even if
    # DNS, proxy negotiation, TLS, headers, or a slow response outlive the limit.
    envelope = {'body':raw.hex(),'seconds':budget}
    if test_origin is not None:
        envelope['test_origin'] = test_origin
    try:
        proc = subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'_read'],
                              input=api.canonical_bytes(envelope),capture_output=True,timeout=budget,check=False)
    except subprocess.TimeoutExpired:
        return {'outcome':'timeout'}
    if proc.returncode or len(proc.stdout) > api.MAX_RESPONSE_BYTES * 2 + 2048:
        return {'outcome':'worker_failed'}
    try:
        result = api._strict_json_loads(proc.stdout)
        if not isinstance(result,dict) or result.get('outcome') not in OUTCOMES:
            return {'outcome':'worker_failed'}
        return result
    except (ValueError,TypeError):
        return {'outcome':'worker_failed'}


class ReceiptReadTransport:
    def __init__(self, *, allowed=None, _test_origin=None):
        self.allowed = allowed
        self._test_origin = _test_origin
        self.attempts = []

    def _permitted(self):
        try:
            return self.allowed is not None and self.allowed() is True
        except Exception:
            return False

    def __call__(self, path, raw):
        if REMOTE_PAUSED:
            self.attempts = []
            raise api.ContractError('service_paused')
        _check_query(path,raw)
        if self._test_origin is not None and not api._loopback_controlled_base_ok(self._test_origin):
            raise ValueError('test origin must be loopback HTTP')
        self.attempts = []
        deadline = time.monotonic() + TOTAL_SECONDS
        for number in (1,2):
            if not self._permitted():
                break
            start = time.monotonic()
            budget = min(ATTEMPT_SECONDS,deadline-start)
            if budget <= 0:
                break
            result = _attempt(raw,budget,self._test_origin)
            # A cancelled read must not expose the body or plan a retry.
            if not self._permitted():
                break
            elapsed = time.monotonic()-start
            if time.monotonic() > deadline:
                result = {'outcome':'timeout'}
            note = {'attempt':number,'outcome':result['outcome'],'elapsed_ms':round(elapsed*1000)}
            if 'http' in result:
                note['http'] = result['http']
            self.attempts.append(note)
            if result['outcome'] == 'http_received':
                return {'status':result['http'],'body':result['body']}
            if result['outcome'] not in TEMPORARY:
                break
        raise api.ContractError('original_receipt_not_confirmed')


if __name__ == '__main__' and sys.argv[1:] == ['_read']:
    try:
        raw = sys.stdin.buffer.read(api.MAX_REQUEST_BYTES*2+2048)
        envelope = api._strict_json_loads(raw)
        if set(envelope) not in ({'body','seconds'},{'body','seconds','test_origin'}):
            raise ValueError('invalid receipt worker request')
        limit = envelope['seconds']
        if not 0 < limit <= ATTEMPT_SECONDS:
            raise ValueError('invalid receipt worker duration')
        result = _read_once(bytes.fromhex(envelope['body']),limit,envelope.get('test_origin'))
    except (ValueError,TypeError,OverflowError):
        result = {'outcome':'invalid_response'}
    sys.stdout.buffer.write(api.canonical_bytes(result))
