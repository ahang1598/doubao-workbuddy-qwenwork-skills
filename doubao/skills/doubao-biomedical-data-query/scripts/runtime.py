"""Bounded, anonymous, direct HTTPS transport. Python 3.9+, curl; no MCP.

No credentials, environment proxy, automatic source fallback or remote code.
"""
import hashlib
from email.utils import parsedate_to_datetime
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
from urllib.parse import urlencode, urlsplit


class QueryError(Exception):
    def __init__(self, code, message, http_status=None, **details):
        super().__init__(message)
        self.code, self.http_status = code, http_status
        self.details = details


def utc(ts=None):
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(ts or time.time()))


class Client:
    """One query, shared per-user rate ledger, bounded exact-query response cache."""
    def __init__(self, source, hosts, cache_dir=None, timeout=90, cache=True):
        self.source, self.hosts = source, set(hosts)
        self.trace, self.calls = [], 0
        self.runtime_events = []
        self.network_attempted = False
        self.deadline, self.cache = time.monotonic() + timeout, cache
        self.root = Path(cache_dir) if cache_dir else Path.home() / '.cache' / 'doubao-biomedical-data-query'
        self.db = self.rate_db = None
        # Response caching is optional. A bad/locked/unwritable cache must not
        # prevent an otherwise valid query or discard an acquired response.
        if self.cache:
            try:
                self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
                self.db = sqlite3.connect(str(self.root / 'state.sqlite3'), timeout=1)
                self.db.execute('PRAGMA journal_mode=WAL')
                self.db.execute('CREATE TABLE IF NOT EXISTS cache (id TEXT PRIMARY KEY, fetched REAL, body BLOB, meta TEXT)')
                self.db.commit()
            except (sqlite3.Error, OSError) as exc:
                self._disable_cache('open', exc)
        # Cache overrides must not create independent rate buckets.
        shared = Path.home() / '.cache' / 'doubao-biomedical-data-query'
        try:
            shared.mkdir(parents=True, exist_ok=True, mode=0o700)
            self.rate_db = sqlite3.connect(str(shared / 'rate.sqlite3'), timeout=2)
            self.rate_db.execute('CREATE TABLE IF NOT EXISTS rate (bucket TEXT PRIMARY KEY, next REAL)')
            self.rate_db.commit()
        except (sqlite3.Error, OSError) as exc:
            self.close()
            raise QueryError('local_rate_limit_error',
                             'Shared rate limiter is unavailable; no unrestricted request will be sent.',
                             runtime_component='rate_limit', failure_point='open',
                             error_type=type(exc).__name__) from exc

    def _disable_cache(self, stage, exc):
        self.cache = False
        self.runtime_events.append({'component': 'response_cache', 'stage': stage,
                                    'action': 'disabled_for_this_query', 'error_type': type(exc).__name__})
        db, self.db = self.db, None
        if db is not None:
            try:
                db.close()
            except sqlite3.Error:
                pass

    def _cache_get(self, key, ttl, max_bytes):
        if not self.cache or ttl <= 0:
            return None
        try:
            row = self.db.execute('SELECT fetched,body,meta FROM cache WHERE id=?', (key,)).fetchone()
            if row and time.time() - row[0] < ttl and len(row[1]) <= max_bytes:
                meta = json.loads(row[2])
                if not isinstance(meta, dict) or not isinstance(row[1], bytes):
                    raise ValueError('Invalid cached response shape.')
                self.trace.append(dict(meta, cache_hit=True, retrieved_at=utc(row[0])))
                return row[1]
        except (sqlite3.Error, OSError, ValueError, TypeError) as exc:
            self._disable_cache('read', exc)
        return None

    def _cache_put(self, key, result, meta, ttl):
        if not self.cache or ttl <= 0 or len(result) > 8 * 1024 * 1024:
            return
        try:
            self.db.execute('INSERT OR REPLACE INTO cache VALUES (?,?,?,?)', (key, time.time(), result, json.dumps(meta)))
            self.db.execute('DELETE FROM cache WHERE fetched < ?', (time.time() - 30 * 86400,))
            while self.db.execute('SELECT COALESCE(SUM(LENGTH(body)),0) FROM cache').fetchone()[0] > 64 * 1024 * 1024:
                self.db.execute('DELETE FROM cache WHERE id=(SELECT id FROM cache ORDER BY fetched LIMIT 1)')
            self.db.commit()
        except (sqlite3.Error, OSError) as exc:
            self._disable_cache('write', exc)

    def forget_last_response(self):
        """Do not retain a 200 block page or provider/schema error in the cache."""
        if self.db is not None and getattr(self, '_last_key', None):
            try:
                self.db.execute('DELETE FROM cache WHERE id=?', (self._last_key,))
                self.db.commit()
            except sqlite3.Error as exc:
                self._disable_cache('evict', exc)

    def close(self):
        for attr in ('db', 'rate_db'):
            db = getattr(self, attr, None)
            setattr(self, attr, None)
            if db is not None:
                try:
                    db.close()
                except sqlite3.Error as exc:
                    self.runtime_events.append({'component': attr, 'stage': 'close',
                                                'error_type': type(exc).__name__})

    @staticmethod
    def _bucket(host):
        return 'ncbi' if host.endswith('.ncbi.nlm.nih.gov') or host == 'ncbi.nlm.nih.gov' else host

    def _rate_failure(self, exc, stage):
        try:
            self.rate_db.rollback()
        except sqlite3.Error:
            pass
        raise QueryError('local_rate_limit_error',
                         'Shared rate limiter is unavailable; request stopped without bypassing limits.',
                         runtime_component='rate_limit', failure_point=stage,
                         error_type=type(exc).__name__) from exc

    def _rate(self, host):
        bucket = self._bucket(host)
        # Same host/family across local processes, including retry attempts.
        interval = 0.45 if bucket == 'ncbi' else 1.1
        try:
            self.rate_db.execute('BEGIN IMMEDIATE')
            row = self.rate_db.execute('SELECT next FROM rate WHERE bucket=?', (bucket,)).fetchone()
            now = time.time()
            slot = max(now, row[0] if row else now)
            delay = slot - now
            if delay >= self.deadline - time.monotonic():
                self.rate_db.rollback()
                raise QueryError('budget_exceeded', 'Rate-limit wait exceeds this query time budget.')
            self.rate_db.execute('INSERT OR REPLACE INTO rate VALUES (?,?)', (bucket, slot + interval))
            self.rate_db.commit()
        except sqlite3.Error as exc:
            self._rate_failure(exc, 'reserve')
        if delay:
            time.sleep(delay)

    def _defer_host(self, host, delay):
        # Respect Retry-After across processes, including when this query stops.
        try:
            self.rate_db.execute('BEGIN IMMEDIATE')
            self.rate_db.execute('INSERT INTO rate VALUES (?,?) ON CONFLICT(bucket) DO UPDATE SET next=MAX(next, excluded.next)',
                                 (self._bucket(host), time.time() + delay))
            self.rate_db.commit()
        except sqlite3.Error as exc:
            self._rate_failure(exc, 'cooldown')

    @staticmethod
    def _retry_delay(response_headers):
        values = re.findall(r'^retry-after:\s*([^\r\n]+)', response_headers, re.I | re.M)
        if values:
            value = values[-1].strip()
            if value.isdigit():
                return int(value)
            try:
                return max(0, parsedate_to_datetime(value).timestamp() - time.time())
            except (ValueError, TypeError, OverflowError):
                pass
        return 2

    def _request(self, url, method='GET', params=None, json_body=None, data=None,
                 headers=None, max_bytes=8 * 1024 * 1024, ttl=86400):
        parsed = urlsplit(url)
        if parsed.scheme != 'https' or parsed.hostname not in self.hosts or parsed.username or parsed.password or parsed.port not in (None, 443):
            raise QueryError('unsafe_endpoint', 'Only the selected provider HTTPS allowlist is supported.')
        if parsed.fragment or method not in ('GET', 'POST'):
            raise QueryError('unsafe_endpoint', 'Unsupported URL fragment or HTTP method.')
        if params:
            url += ('&' if parsed.query else '?') + urlencode(params, doseq=True)
        headers = dict(headers or {})
        if any(k.lower() not in ('accept', 'content-type') for k in headers):
            raise QueryError('credentials_disabled', 'Custom authentication/identity headers are not supported.')
        if re.search(r'(api[_-]?key|access_token|authorization|bearer)', url, re.I):
            raise QueryError('credentials_disabled', 'Credential-bearing URLs are not supported.')
        body = b''
        if json_body is not None:
            body = json.dumps(json_body).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        elif data is not None:
            body = data.encode('utf-8') if isinstance(data, str) else data
        if len(body) > 65536:
            raise QueryError('invalid_request', 'Request body exceeds 64 KiB.')
        max_bytes = min(max(1024, max_bytes), 32 * 1024 * 1024)
        key = hashlib.sha256(method.encode() + url.encode() + body + json.dumps(headers, sort_keys=True).encode()).hexdigest()
        self._last_key = key
        cached = self._cache_get(key, ttl, max_bytes)
        if cached is not None:
            return cached
        executable = shutil.which('curl')
        if not executable:
            raise QueryError('dependency_missing', 'curl is required; no automatic installation is performed.')
        last_error = None
        for attempt in range(2):
            self.calls += 1
            if self.calls > 12 or time.monotonic() >= self.deadline:
                raise QueryError('budget_exceeded', 'Maximum 12 HTTP attempts / query time budget exceeded.')
            self._rate(parsed.hostname)
            remaining = min(20, self.deadline - time.monotonic())
            if remaining <= 0:
                raise QueryError('budget_exceeded', 'Query time budget exhausted before HTTP request.')
            # Transient downloads must not depend on an optional cache directory.
            with tempfile.TemporaryDirectory(prefix='biomedical-http-') as work:
                output = Path(work) / 'body'
                hdr = Path(work) / 'headers'
                # -q first: ignore .curlrc, which could add proxies, keys or insecure TLS.
                cmd = [executable, '-q', '--silent', '--show-error', '--noproxy', '*',
                       '--proto', '=https', '--connect-timeout', '8', '--max-time', str(remaining),
                       '--max-filesize', str(max_bytes), '--request', method,
                       '--user-agent', 'doubao-biomedical-data-query/0.1 (anonymous public research)',
                       '--dump-header', str(hdr), '--output', str(output)]
                for name, value in headers.items():
                    if '\n' in name + str(value) or '\r' in name + str(value):
                        raise QueryError('invalid_request', 'Invalid HTTP header.')
                    cmd += ['--header', name + ': ' + str(value)]
                if body:
                    cmd += ['--data-binary', '@-']
                cmd += [url]
                started = time.monotonic()
                proc = subprocess.Popen(cmd, stdin=subprocess.PIPE if body else subprocess.DEVNULL,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                self.network_attempted = True
                if body:
                    proc.stdin.write(body)
                    proc.stdin.close()
                oversized = timed_out = False
                while proc.poll() is None:
                    if output.exists() and output.stat().st_size > max_bytes:
                        oversized = True
                        proc.kill()
                    if time.monotonic() > self.deadline:
                        timed_out = True
                        proc.kill()
                    time.sleep(0.05)
                proc.wait()
                stderr = proc.stderr.read(2048).decode('utf-8', 'replace')
                response_headers = hdr.read_text(errors='replace') if hdr.exists() else ''
                codes = re.findall(r'^HTTP/\S+\s+(\d+)', response_headers, re.M)
                status = int(codes[-1]) if codes else None
                count = output.stat().st_size if output.exists() else 0
                meta = {'url': url, 'method': method, 'request_body_sha256': hashlib.sha256(body).hexdigest() if body else None,
                        'http_status': status, 'elapsed_ms': round((time.monotonic() - started) * 1000),
                        'bytes': count, 'cache_hit': False, 'retrieved_at': utc(), 'attempt': attempt + 1}
                self.trace.append(meta)
                if oversized or count > max_bytes or proc.returncode == 63:
                    raise QueryError('response_too_large', 'Source body exceeds the bounded response limit.', status)
                if proc.returncode:
                    # Keep proxy/IP-free diagnostics; do not return raw curl stderr.
                    code = 'timeout' if timed_out else {5:'proxy_error', 6:'dns_error', 7:'connect_error', 28:'timeout', 35:'tls_error', 60:'tls_error'}.get(proc.returncode, 'transport_error')
                    last_error = QueryError(code, 'Direct HTTPS request failed (curl code %s).' % proc.returncode, status)
                elif status is None or not 200 <= status < 300:
                    last_error = QueryError('rate_limited' if status == 429 else 'http_error',
                                            'Provider returned HTTP %s; this is not an empty search result.' % status, status)
                else:
                    result = output.read_bytes()
                    self._cache_put(key, result, meta, ttl)
                    return result
                # Do not spend another request timeout repeating the same query.
                if last_error.code == 'timeout':
                    break
                # One bounded retry for transient failures; no access bypass.
                if status not in (429, 500, 502, 503, 504) and (not proc.returncode or proc.returncode not in (6, 7, 35)):
                    break
                delay = self._retry_delay(response_headers)
                last_error.details['retry_after_seconds'] = delay
                if status in (429, 503):
                    self._defer_host(parsed.hostname, delay)
                if attempt or delay > 10 or time.monotonic() + delay >= self.deadline:
                    break
                time.sleep(delay)
        raise last_error

    def bytes(self, url, **kwargs):
        return self._request(url, **kwargs)

    def text(self, url, **kwargs):
        try:
            return self.bytes(url, **kwargs).decode('utf-8-sig')
        except UnicodeError as exc:
            raise QueryError('schema_error', 'Source text was not valid UTF-8.') from exc

    def json(self, url, **kwargs):
        try:
            obj = json.loads(self.text(url, **kwargs))
        except (ValueError, UnicodeError) as exc:
            self.forget_last_response()
            raise QueryError('schema_error', 'Expected JSON; received invalid JSON or a block page.') from exc
        if isinstance(obj, dict) and (obj.get('errors') or obj.get('error') or obj.get('success') is False or obj.get('status') in ('error', 'failed', 'failure')):
            self.forget_last_response()
            raise QueryError('source_error', 'Upstream returned API/GraphQL errors; not interpreted as no results.')
        return obj
