#!/usr/bin/env python3
"""Wait for a background erasure workflow to release its lock and return its receipt."""
import argparse
import fcntl
import json
from pathlib import Path
import time

from prepare_media import save_json


WORKFLOWS = {
    'text': ('.erasure-workflow.lock', 'erasure-start.json'),
    'parallel': ('.parallel-erasure.lock', 'parallel-erasure/status.json'),
    'logo': ('.icon-workflow.lock', 'icon-start.json'),
}
POLL_INTERVAL_SECONDS = 10
WAIT_WINDOW_SECONDS = 200


def run_receipt_path(lock_path):
    return lock_path.with_suffix('.receipt.json')


def begin_run_receipt(lock_path, run_id=None):
    path = run_receipt_path(lock_path)
    interrupted = {'status': 'waiting', 'code': 'worker_interrupted', 'receipt_file': str(path),
                   'next_action': '后台进程未写入末次回执，取回原会话输出和退出码。'}
    save_json(path, {'run_id': run_id, 'receipt': interrupted})
    return path


def finish_run_receipt(path, receipt, run_id=None):
    try:
        save_json(path, {'run_id': run_id, 'receipt': receipt})
    except (OSError, ValueError) as error:
        return {'status': 'error', 'code': 'erasure_receipt_write_failed', 'receipt_file': str(path),
                'detail': str(error), 'workflow_receipt': receipt}
    return receipt


def read_receipt(path, previous_path, run_id):
    not_started = {'status': 'waiting', 'code': 'worker_not_started', 'receipt_file': str(path),
                   'next_action': '未看到本次启动回执，查看原后台会话的输出和退出码。'}
    try:
        run = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        if run_id is not None:
            return not_started
        try:
            receipt = json.loads(previous_path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return {'status': 'waiting', 'code': 'receipt_missing', 'receipt_file': str(path),
                    'next_action': '取回原后台会话的回执和退出码。'}
    else:
        if not isinstance(run, dict) or 'receipt' not in run:
            raise ValueError(f'擦除运行回执无效：{path}')
        if run_id is not None and run.get('run_id') != run_id:
            return not_started
        receipt = run['receipt']
    if not isinstance(receipt, dict) or receipt.get('status') not in (
            'waiting', 'completed', 'error', 'needs_review'):
        raise ValueError('擦除回执缺少有效的 status')
    return receipt


def receipt_if_idle(lock_path, receipt_path, run_id=None):
    path = run_receipt_path(lock_path)
    if run_id is not None:
        receipt = read_receipt(path, receipt_path, run_id)
        if receipt.get('code') == 'worker_not_started':
            return receipt
    try:
        lock = lock_path.open('rb')
    except FileNotFoundError:
        return read_receipt(path, receipt_path, run_id)
    with lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return None
        return read_receipt(path, receipt_path, run_id)


def wait_for_receipt(lock_path, receipt_path, run_id=None):
    deadline = time.monotonic() + WAIT_WINDOW_SECONDS
    while True:
        receipt = receipt_if_idle(lock_path, receipt_path, run_id)
        if receipt is not None and receipt.get('code') != 'worker_not_started':
            return receipt
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return receipt or {'status': 'waiting', 'code': 'wait_window_ended',
                               'next_action': '后台擦除仍在运行，重新调用同一等待命令。'}
        time.sleep(min(POLL_INTERVAL_SECONDS, remaining))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workflow', choices=WORKFLOWS)
    parser.add_argument('--work-dir', type=Path, required=True)
    parser.add_argument('--run-id', help='Match the ID passed to the background start command')
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__, args.workflow)
    work = args.work_dir.resolve()
    lock_name, receipt_name = WORKFLOWS[args.workflow]
    lock_path = work / lock_name
    receipt_path = work / receipt_name
    try:
        receipt = wait_for_receipt(lock_path, receipt_path, args.run_id)
    except (OSError, ValueError) as error:
        receipt = {'status': 'error', 'code': 'erasure_receipt_unreadable',
                   'detail': str(error),
                   'next_action': '取回原后台会话的回执和退出码。'}
    print(json.dumps(receipt, ensure_ascii=False), flush=True)
    return 2 if receipt['status'] in ('error', 'needs_review') else 0


if __name__ == '__main__':
    raise SystemExit(main())
