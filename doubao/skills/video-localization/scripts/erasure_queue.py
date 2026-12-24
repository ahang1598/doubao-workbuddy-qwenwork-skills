#!/usr/bin/env python3
"""Plan erasure clips by payload size and retain slots until cloud tasks finish."""
import fcntl
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import time
import uuid

from prepare_input import TERMINAL_FAILURE, completed, prepare_task, read_result
from prepare_media import save_json
from run_mediakit import run
from state_io import StateError, read_json

BODY_BUDGET = 50000
BODY_RESERVE = 4096
MAX_ACTIVE = 10
MAX_FIRST_PASS_PART_SECONDS = 150
MAX_ATTEMPTS = 3
KIND = 'erase-video-subtitle-pro'
IMPLEMENTATION_VERSION = 'erasure-v4'
QUEUE_SCHEMA_VERSION = 2
RTF_TIMEOUT = 'erasure_rtf_timeout'
NON_RETRYABLE = {'MissingRequiredParam', 'InvalidParameter', 'ParamOutOfRange',
                 'Unauthorized', 'AccessDenied', 'UnsupportedFormat'}


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def request_body(url, request, token=None, *, top_level_box=False):
    body = {'video_url': url, 'mode': 'Text', 'model_version': 'v5', 'time_segment_filter': request}
    if top_level_box:
        if request['mode'] != 'selected' or len(request['segments']) != 1:
            raise ValueError('补擦每次须只提交一个时间段和一个顶层擦除框')
        segment, = request['segments']
        if len(segment['erase_ratio_location']) != 1:
            raise ValueError('补擦每次须只提交一个时间段和一个顶层擦除框')
        body['erase_ratio_location'] = segment['erase_ratio_location']
        body['time_segment_filter'] = {'mode': 'selected', 'segments': [
            {key: segment[key] for key in ('start_time', 'end_time')}]}
    if token:
        body['client_token'] = token
    return body


def wire_size(body):
    # Also account for JSON encoders that escape Unicode and HTML in URL strings.
    encoded = json.dumps(body, ensure_ascii=True, separators=(',', ':'), allow_nan=False)
    for literal, escaped in (('&', '\\u0026'), ('<', '\\u003c'), ('>', '\\u003e')):
        encoded = encoded.replace(literal, escaped)
    return len(encoded.encode('utf-8'))


def budget_size(url, request):
    # The final child URL is not known until trim completes. Reserve a long signed URL.
    planning_url = url if len(url.encode('utf-8')) >= 2048 else 'https://media.example/' + 'x' * 2048
    return wire_size(request_body(planning_url, request, 'x' * 32)) + BODY_RESERVE


def interval_request(request, start, end):
    segments = []
    for segment in request['segments']:
        left, right = max(start, segment['start_time']), min(end, segment['end_time'])
        if left >= right:
            continue
        boxes = [{key: round(value, 6) for key, value in box.items()}
                 for box in segment['erase_ratio_location']]
        segments.append({'start_time': round(left - start, 6), 'end_time': round(right - start, 6),
                         'erase_ratio_location': boxes})
    return {'mode': 'selected', 'segments': segments}


def adaptive_parts(parts, requests):
    planned, payloads = [], []
    for parent_index, (parent, original) in enumerate(zip(parts, requests)):
        duration = parent['end_time'] - parent['start_time']
        try:
            rate = Fraction(parent['media']['video'].get('avg_frame_rate', '0/0'))
        except (ValueError, ZeroDivisionError):
            rate = Fraction(0)
        whole = interval_request(original, 0, duration)
        cuts = [(0, duration, whole)]
        split_long_part = whole['segments'] and duration > MAX_FIRST_PASS_PART_SECONDS and rate > 0
        if split_long_part or budget_size(parent['video_url'], whole) > BODY_BUDGET:
            if rate <= 0:
                raise ValueError('动态擦除切片需要有效且可对齐的帧率与视频时长')
            total_frames = max(1, round(duration * float(rate)))
            max_part_frames = max(1, int(MAX_FIRST_PASS_PART_SECONDS * rate))
            cuts, cursor = [], 0
            while cursor < total_frames:
                low, high, best = cursor + 1, min(total_frames, cursor + max_part_frames), None
                while low <= high:
                    middle = (low + high) // 2
                    start = float(cursor / rate)
                    end = duration if middle == total_frames else float(middle / rate)
                    request = interval_request(original, start, end)
                    if budget_size(parent['video_url'], request) <= BODY_BUDGET:
                        best = (middle, start, end, request)
                        low = middle + 1
                    else:
                        high = middle - 1
                if best is None:
                    raise ValueError('单帧同时擦除目标已超过 body 预算，缩短时长无法解决；需核对重叠目标')
                frame, start, end, request = best
                cuts.append((start, end, request))
                cursor = frame
        for start, end, request in cuts:
            needs_trim = start != 0 or not math.isclose(end, duration, abs_tol=1e-6)
            clip_media = {**parent['media'], 'duration': end - start,
                          'video': {**parent['media']['video'], 'duration': end - start}}
            if needs_trim:
                # Exact metadata will be replaced by probing the returned child clip.
                clip_media['video'].pop('nb_frames', None)
            planned.append({**parent, 'start_time': round(parent['start_time'] + start, 6),
                            'end_time': round(parent['start_time'] + end, 6), 'media': clip_media,
                            'parent_index': parent_index, 'parent_media': parent['media'],
                            'trim_start': start, 'trim_end': end, 'needs_trim': needs_trim,
                            'body_budget_bytes': budget_size(parent['video_url'], request)})
            payloads.append(request)
    return planned, payloads


class Queue:
    """A shared local queue; pending/unknown submissions never expire automatically."""
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / 'slots.json'
        self.recovery_path = self.directory / 'slots.recovery.json'
        self.events_path = self.directory / 'queue-events.jsonl'

    @staticmethod
    def _validated(data, path):
        if not isinstance(data, dict) or not isinstance(data.get('slots'), dict):
            raise StateError('queue_state_invalid', path, '队列状态必须包含 slots 对象')
        generation = data.get('generation', 0)
        if type(generation) is not int or generation < 0:
            raise StateError('queue_state_invalid', path, '队列 generation 必须为非负整数')
        for key, entry in data['slots'].items():
            if not isinstance(key, str) or not isinstance(entry, dict):
                raise StateError('queue_state_invalid', path, '队列占位必须是字符串键和对象值')
        return {'schema_version': data.get('schema_version', 1),
                'generation': generation, 'slots': data['slots']}

    def _event(self, action, **fields):
        record = {'timestamp': time.time(), 'pid': os.getpid(), 'action': action,
                  'implementation_version': IMPLEMENTATION_VERSION, **fields}
        fd = os.open(self.events_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, 'a', encoding='utf-8') as stream:
            stream.write(json.dumps(record, ensure_ascii=False, separators=(',', ':')) + '\n')
            stream.flush()
            os.fsync(stream.fileno())

    def _read_locked(self):
        try:
            return self._validated(read_json(self.path, object_only=True), self.path)
        except StateError as primary_error:
            if primary_error.issue['code'] == 'json_missing':
                return {'schema_version': QUEUE_SCHEMA_VERSION, 'generation': 0, 'slots': {}}
            try:
                recovery = self._validated(read_json(self.recovery_path, object_only=True), self.recovery_path)
            except StateError as recovery_error:
                raise StateError('queue_state_unrecoverable', self.path,
                                 '主队列状态损坏且没有可用的恢复快照；禁止清空后重新提交',
                                 primary_issue=primary_error.issue,
                                 recovery_issue=recovery_error.issue) from primary_error
            save_json(self.path, recovery)
            self._event('recovered_snapshot', generation=recovery['generation'],
                        primary_issue=primary_error.issue)
            return recovery

    def _save_locked(self, data, action, key):
        current = {'schema_version': QUEUE_SCHEMA_VERSION,
                   'generation': data.get('generation', 0), 'slots': data['slots']}
        try:
            old = self._validated(read_json(self.path, object_only=True), self.path)
        except StateError as error:
            if error.issue['code'] != 'json_missing':
                raise
            old = {'schema_version': QUEUE_SCHEMA_VERSION, 'generation': 0, 'slots': {}}
        current['generation'] = max(current['generation'], old['generation']) + 1
        # Write the complete proposed state to the recovery snapshot first. A
        # successful claim is never absent from the snapshot after update returns.
        save_json(self.recovery_path, current)
        save_json(self.path, current)
        self._event(action, key=key, generation=current['generation'], slots=len(current['slots']))

    def update(self, key, entry=None, release=False, expected=None):
        with (self.directory / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            data = self._read_locked()
            slots = data['slots']
            if release:
                if expected is not None:
                    current = slots.get(key)
                    if current is None or any(current.get(field) != expected.get(field)
                                              for field in ('lease_id', 'task_id', 'attempt')):
                        return False
                slots.pop(key, None)
            elif key not in slots:
                if len(slots) >= MAX_ACTIVE:
                    return False
                slots[key] = {**(entry or {}), 'lease_id': uuid.uuid4().hex}
            elif entry:
                slots[key].update(entry)
            self._save_locked(data, 'released' if release else 'updated', key)
            return True

    def slots(self):
        with (self.directory / '.lock').open('a') as lock:
            # Recovery may replace a damaged primary snapshot, so reads also take
            # the exclusive queue lock. The critical section is local and short.
            fcntl.flock(lock, fcntl.LOCK_EX)
            return self._read_locked()['slots']

    def count(self):
        return len(self.slots())

    def reconcile(self, deadline):
        # Other videos may have exited their polling window. Query their known tasks
        # in the shared queue so a completed task does not retain a slot forever.
        entries = [(key, value) for key, value in self.slots().items() if value.get('task_id')]
        output = self.directory / 'queries'
        output.mkdir(exist_ok=True)
        def query(entry):
            key, value = entry
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return
            path = output / f'{key}.json'
            receipt, _ = run(path, ['shared', 'query-task', '--task-id', value['task_id']], timeout=min(25, remaining))
            if receipt.get('code') in ('cli_timeout', 'invalid_response', 'cli_unavailable'):
                return
            try:
                data = read_result(path)
            except StateError:
                return
            if (data.get('task_id') == value['task_id'] and data.get('task_type', KIND) == KIND
                    and data.get('status') in ('completed', 'failed', 'canceled', 'cancelled')):
                self.update(key, release=True, expected=value)
        with ThreadPoolExecutor(max_workers=MAX_ACTIVE) as executor:
            list(executor.map(query, entries))


def job_key(work, index):
    return hashlib.sha256(f'{work.resolve()}:{index}'.encode()).hexdigest()


def retry_allowed(receipt, snapshot):
    error = snapshot.get('error') or {}
    if not isinstance(error, dict):
        return False
    if error.get('retryable', snapshot.get('retryable', receipt.get('retryable'))) is False:
        return False
    if receipt.get('code') in NON_RETRYABLE or error.get('code') in NON_RETRYABLE:
        return False
    if receipt.get('task_status') in ('canceled', 'cancelled'):
        return False
    return (receipt.get('task_status') == 'failed'
            or (snapshot.get('success') is False and bool(error)))


def has_erasure_records(directory):
    return (any((directory / f'erase-{stage}.json').exists() for stage in ('submit', 'query', 'result', 'task'))
            or any(directory.glob('erase-*-calls/call-*/stdout.json')))


def pending_erasure(receipt, attempt_dir, attempt, input_duration):
    pending = {**receipt, 'status': 'waiting', 'attempt': attempt}
    identity = receipt.get('task_id')
    if not identity:
        return pending
    # The submit receipt timestamp survives polling windows and excludes local clip preparation.
    for path in (attempt_dir / 'erase-submit.json', attempt_dir / 'erase-task.json'):
        try:
            if read_result(path).get('task_id') != identity:
                continue
            elapsed = time.time() - path.stat().st_mtime
        except (StateError, FileNotFoundError):
            continue
        timeout = input_duration * (20 if input_duration <= 60 else 5) * 10
        if elapsed >= timeout:
            return {**pending, 'status': 'error', 'code': RTF_TIMEOUT,
                    'input_duration_seconds': input_duration, 'timeout_seconds': round(timeout, 3),
                    'elapsed_seconds': round(elapsed, 3),
                    'next_action': '擦除已超过等待上限。保留原 TaskId 与队列名额，确认服务端终态后再处理。'}
        break
    return pending


def recover_retry_state(work, index, directory, queue, deadline, refresh, issue, input_duration):
    # A newer attempt directory can exist even if its submission was interrupted.
    attempts = [directory, *sorted(path for path in directory.glob('retry-[0-9][0-9]') if path.is_dir())]
    attempt_dir = attempts[-1]
    attempt = 1 if attempt_dir == directory else int(attempt_dir.name.removeprefix('retry-')) + 1
    key = job_key(work, index)
    slot = queue.slots().get(key)
    if (issue['code'] == 'json_missing' and not slot and attempt_dir == directory
            and not (directory / 'body.json').exists() and not has_erasure_records(directory)):
        return None  # A new part has no retry policy or previous submission evidence.
    if slot and slot.get('attempt') != attempt:
        return {'status': 'error', 'code': 'task_identity_conflict', 'retry_state_issue': issue,
                'next_action': '核对队列与该片的尝试记录；禁止重新提交。'}
    receipt = prepare_task(attempt_dir, 'erase', KIND, None, 0, deadline, refresh=refresh,
                           known_task_id=slot.get('task_id') if slot else None)
    identity = receipt.get('task_id')
    if receipt['status'] == 'completed':
        receipt['video_url'] = read_result(Path(receipt['result_file']))['video_url']
    if receipt['status'] == 'completed' or receipt.get('task_status') in TERMINAL_FAILURE:
        if slot:
            queue.update(key, release=True, expected=slot)
    elif identity:
        queue.update(key, {'work_dir': str(work), 'part': index, 'attempt': attempt, 'task_id': identity})
        receipt = pending_erasure(receipt, attempt_dir, attempt, input_duration)
    return {**receipt, 'retry_state_issue': issue}


def erase_attempt(work, index, directory, url, request, queue, deadline, refresh=False, *,
                  input_duration, top_level_box=False):
    policy_path = directory / 'retry.json'
    try:
        policy = read_json(policy_path, object_only=True)
        attempt = policy.get('attempt')
        if (type(attempt) is not int or not 0 <= attempt < MAX_ATTEMPTS
                or type(policy.get('dispatched')) is not bool):
            raise StateError('retry_policy_invalid', policy_path, '重试记录缺少有效的尝试序号或提交标记')
    except StateError as error:
        if error.issue['code'] not in ('json_missing', 'json_invalid', 'json_wrong_type', 'retry_policy_invalid'):
            raise
        recovered = recover_retry_state(work, index, directory, queue, deadline, refresh, error.issue,
                                        input_duration)
        if recovered is not None:
            return recovered
        policy = {'attempt': 0, 'dispatched': False, 'client_token': None}
    previous = policy.get('receipt', {})
    key = job_key(work, index)
    if previous.get('status') == 'completed' and not refresh:
        queue.update(key, release=True)
        return previous
    if policy.get('exhausted'):
        queue.update(key, release=True)
        return previous
    if time.time() < policy.get('not_before', 0):
        return {'status': 'waiting', 'code': 'retry_backoff', 'attempt': policy['attempt'] + 1,
                'retry_at': policy['not_before']}
    attempt = policy['attempt']
    attempt_dir = directory if attempt == 0 else directory / f'retry-{attempt:02d}'
    attempt_dir.mkdir(exist_ok=True)
    has_records = has_erasure_records(attempt_dir)
    body = request_body(url, request, policy.get('client_token'), top_level_box=top_level_box)
    if not has_records and wire_size(body) + BODY_RESERVE > BODY_BUDGET:
        return {'status': 'error', 'code': 'body_too_large', 'body_bytes': wire_size(body),
                'next_action': '实际子片 URL 使请求超出预算，尚未提交擦除；重新核对动态计划。'}
    if not queue.update(key, {'work_dir': str(work), 'part': index, 'attempt': attempt + 1}):
        return {'status': 'waiting', 'code': 'queue_full'}
    if policy.get('dispatched') and not has_records:
        return {'status': 'error', 'code': 'submission_unconfirmed',
                'next_action': '保留队列名额，核对原受理状态；禁止自动重提。'}
    if deadline <= time.monotonic():
        if not has_records:
            queue.update(key, release=True)
        return {'status': 'waiting', 'code': 'preparation_window_ended'}
    if not policy.get('dispatched'):
        policy['dispatched'] = True
        save_json(policy_path, policy)
    if not (attempt_dir / 'body.json').exists():
        save_json(attempt_dir / 'body.json', body)
    command = ['video', KIND, '--video-url', url, '--mode', 'Text', '--model-version', 'v5',
               '--time-segment-filter', compact(body['time_segment_filter'])]
    if 'erase_ratio_location' in body:
        command.extend(['--erase-ratio-location', compact(body['erase_ratio_location'])])
    if policy.get('client_token'):
        command.extend(['--client-token', policy['client_token']])
    receipt = prepare_task(attempt_dir, 'erase', KIND, command, 0, deadline, refresh=refresh)
    if receipt['status'] == 'completed':
        receipt['video_url'] = read_result(Path(receipt['result_file']))['video_url']
        policy['receipt'] = receipt
        save_json(policy_path, policy)
        queue.update(key, release=True)
        return receipt
    if receipt.get('task_id'):
        queue.update(key, {'task_id': receipt['task_id']})
    known_terminal = receipt.get('task_status') in TERMINAL_FAILURE
    if receipt['status'] == 'waiting' and not known_terminal:
        return pending_erasure(receipt, attempt_dir, attempt + 1, input_duration)
    try:
        snapshot = read_result(attempt_dir / ('erase-query.json' if receipt.get('task_id') else 'erase-submit.json'))
    except StateError:
        return pending_erasure(receipt, attempt_dir, attempt + 1, input_duration) if receipt.get('task_id') else receipt
    rejected = snapshot.get('success') is False and bool(snapshot.get('error')) and not snapshot.get('task_id')
    if receipt.get('code') == 'cli_unavailable' and not receipt.get('task_id'):
        queue.update(key, release=True)
        policy.update(dispatched=False, receipt=receipt)
        save_json(policy_path, policy)
        return receipt
    if known_terminal or rejected:
        queue.update(key, release=True)
        if retry_allowed(receipt, snapshot) and attempt + 1 < MAX_ATTEMPTS:
            policy.update(attempt=attempt + 1, dispatched=False, client_token=uuid.uuid4().hex,
                          not_before=time.time() + 5 * (2 ** attempt), receipt=receipt)
            save_json(policy_path, policy)
            return {'status': 'waiting', 'code': 'retry_scheduled', 'attempt': attempt + 2,
                    'previous_task_id': receipt.get('task_id'), 'retry_at': policy['not_before']}
        receipt = {**receipt, 'status': 'error', 'attempts': attempt + 1}
        if retry_allowed(receipt, snapshot):
            receipt['code'] = 'retry_exhausted'
        policy.update(exhausted=True, receipt=receipt)
        save_json(policy_path, policy)
        return receipt
    # A transport/query failure cannot prove that the accepted cloud task failed.
    if receipt.get('task_id'):
        return pending_erasure(receipt, attempt_dir, attempt + 1, input_duration)
    return {**receipt, 'status': 'error', 'next_action': '受理不明时保留名额，禁止重提。'}
