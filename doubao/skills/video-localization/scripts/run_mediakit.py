#!/usr/bin/env python3
"""Save a MediaKit CLI response and print only its receipt."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import shutil
import tempfile
import time


REQUEST_ATTEMPTS = 3


def result_field(value):
    if isinstance(value, (str, int)) and re.fullmatch(r'[\w.:-]{1,160}', str(value)):
        return value
    return None


def error_code(result):
    error = result.get('error')
    code = result_field(error.get('code')) if isinstance(error, dict) else None
    return code or result_field(result.get('code'))


def tls_handshake_not_sent(result):
    """Recognize the CLI's direct pre-HTTP transport error, not an upstream error."""
    if not isinstance(result, dict):
        return False
    error = result.get('error')
    return (result.get('success') is False and isinstance(error, str)
            and not any(result.get(key) for key in ('task_id', 'request_id', 'http_status', 'status_code'))
            and re.fullmatch(r'(?:Post|Get) "https://[^"\s]+": net/http: TLS handshake timeout', error) is not None)


def _run_once(result_path, command, *, timeout=None):
    result_path.parent.mkdir(parents=True, exist_ok=True)
    log_path = result_path.with_suffix('.stderr.log')
    attempts = result_path.parent / (result_path.stem + '-calls')
    attempts.mkdir(exist_ok=True)
    attempt = Path(tempfile.mkdtemp(prefix='call-', dir=attempts))
    argv = ['mediakit-cli', *command]
    (attempt / 'input.json').write_text(json.dumps({'argv': argv}, ensure_ascii=False, indent=2))
    os.chmod(attempt / 'input.json', 0o600)
    output_path = attempt / 'stdout.json'
    started = time.monotonic()
    failure = None
    with output_path.open('w', encoding='utf-8') as output, (attempt / 'stderr.log').open('w', encoding='utf-8') as log:
        os.fchmod(output.fileno(), 0o600)
        os.fchmod(log.fileno(), 0o600)
        try:
            exit_code = subprocess.run(argv, stdout=output, stderr=log, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            exit_code, failure = 124, 'cli_timeout'
        except OSError as error:
            log.write(str(error) + '\n')
            exit_code, failure = 1, 'cli_unavailable'
    (attempt / 'timing.json').write_text(json.dumps({'elapsed_seconds': time.monotonic() - started,
                                                   'exit_code': exit_code, 'code': failure}))
    shutil.copyfile(attempt / 'stderr.log', log_path)
    os.chmod(log_path, 0o600)
    try:
        valid = isinstance(json.loads(output_path.read_text()), dict)
    except ValueError:
        valid = False
    # Keep the previous query snapshot when a later call is interrupted or malformed.
    # A first unconfirmed submit still leaves a marker to prevent automatic replay.
    if valid or not result_path.exists():
        with tempfile.NamedTemporaryFile(dir=result_path.parent, delete=False) as temporary:
            temporary.write(output_path.read_bytes())
            replacement = temporary.name
        os.replace(replacement, result_path)
    if failure:
        return {'status': 'error', 'code': failure, 'exit_code': exit_code,
                'result_file': str(result_path), 'log_file': str(log_path), 'call_dir': str(attempt),
                'next_action': '核对本次原始响应和日志；已有任务仅续查。'}, exit_code

    try:
        result = json.loads(output_path.read_text(encoding='utf-8'))
        if not isinstance(result, dict):
            raise ValueError('Expected a JSON object')
    except ValueError:
        return {'status': 'error', 'code': 'invalid_response', 'exit_code': exit_code,
                'result_file': str(result_path), 'log_file': str(log_path), 'call_dir': str(attempt),
                'next_action': '查看该次调用的返回和日志。'}, exit_code or 1

    status = result_field(result.get('status'))
    error = result.get('error')
    error = error if isinstance(error, dict) else {}
    failed = exit_code != 0 or result.get('success') is False or status in {
        'error', 'failed', 'canceled', 'cancelled',
    }
    receipt = {'status': 'error' if failed else status or 'ok', 'result_file': str(result_path), 'call_dir': str(attempt)}
    for key in ('task_id', 'task_type', 'request_id'):
        value = result_field(result.get(key))
        if value is not None:
            receipt[key] = value
    if failed:
        receipt.update(code=error_code(result) or 'cli_failed', exit_code=exit_code, log_file=str(log_path),
                       next_action='按错误码定位问题，按需查看该次调用的日志。')
        if status and status != 'error':
            receipt['task_status'] = status
        retryable = error.get('retryable', result.get('retryable'))
        if isinstance(retryable, bool):
            receipt['retryable'] = retryable
        if tls_handshake_not_sent(result):
            receipt.update(code='tls_handshake_timeout', request_not_sent=True)
    return receipt, exit_code or int(failed)


def run(result_path, command, *, timeout=None):
    """Retry unsent submissions and transient read failures within one time budget."""
    query = command[:2] == ['shared', 'query-task']
    previous = 0
    if not query:
        for raw in (result_path.parent / (result_path.stem + '-calls')).glob('call-*/stdout.json'):
            try:
                timing = json.loads((raw.parent / 'timing.json').read_text())
                if (type(timing.get('exit_code')) is int and timing.get('code') != 'cli_timeout'
                        and tls_handshake_not_sent(json.loads(raw.read_text()))):
                    previous += 1
            except (OSError, ValueError, TypeError):
                pass
    if previous >= REQUEST_ATTEMPTS:
        return {'status': 'error', 'code': 'submit_tls_retries_exhausted',
                'attempts': previous, 'retry_exhausted': True, 'result_file': str(result_path)}, 1
    deadline = time.monotonic() + timeout if timeout is not None else None
    receipt, code = {}, 1
    for attempt in range(previous, REQUEST_ATTEMPTS):
        remaining = None if deadline is None else max(0, deadline - time.monotonic())
        if remaining is not None and remaining <= 0:
            if not receipt:
                return {'status': 'waiting', 'code': 'request_window_ended',
                        'retry_window_ended': True, 'result_file': str(result_path)}, 0
            return {**receipt, 'retry_window_ended': True}, code
        receipt, code = _run_once(result_path, command, timeout=remaining)
        if receipt.get('status') != 'error':
            return receipt, code
        try:
            error = json.loads(Path(receipt['call_dir'], 'stdout.json').read_text()).get('error')
        except (OSError, ValueError, KeyError):
            error = None
        # Upload CLIs may contain multiple requests; only replay a single atomic tool request.
        retry = (receipt.get('request_not_sent') is True
                 and (query or isinstance(error, str) and '/api/v1/tools/' in error))
        if query and not receipt.get('task_status'):
            retry = (retry or receipt.get('retryable') is True
                     or receipt.get('code') in {'cli_timeout', 'invalid_response'}
                     or isinstance(error, str) and re.match(r'^(?:Post|Get) "https://[^"\s]+": ', error) is not None)
        if not retry or (not query and receipt.get('task_id')):
            return receipt, code
        receipt = {**receipt, 'attempts': attempt + 1, 'retryable': True}
        if attempt + 1 == REQUEST_ATTEMPTS:
            return {**receipt, 'retry_exhausted': True}, code
        delay = 2 ** attempt
        if deadline is not None and deadline - time.monotonic() <= delay:
            return {**receipt, 'retry_window_ended': True}, code
        time.sleep(delay)
    return receipt, code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not args.command:
        parser.error('需要 MediaKit CLI 子命令')
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        receipt, code = run(args.result.resolve(), args.command)
    except OSError:
        receipt, code = {'status': 'error', 'code': 'output_unavailable',
                         'next_action': '检查结果和日志路径是否可写。'}, 1
    print(json.dumps(receipt, ensure_ascii=False))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
