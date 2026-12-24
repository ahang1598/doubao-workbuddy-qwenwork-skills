#!/usr/bin/env python3
"""Run text erasure, merge, Router review and one scoped repair round."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import fcntl
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from prepare_erasure import accept_decisions
from erase_plan import (OCR_PADDING_SECONDS, clip_segment, compile_plan, frame_interval,
                        load_catalog_targets, scan_frames, write_catalog_plan)
from erasure_review import (first_pass_review_progress, repair_requests, review_crops,
                            submitted_regions)
from ffmpeg_compat import passthrough_args
from prepare_input import completed, combined_status, prepare_task, read_result, probe
from prepare_media import digest, probe_metadata, save_json
from review_erasure import ReviewError, cached_original, download_video, query_task
from repair_candidates import (compare_repairs, ffmpeg_filters, ffmpeg_repair_windows, file_identity,
                               render_ffmpeg, repair_windows)
from repair_routing import route_repairs
from erasure_queue import (adaptive_parts, budget_size, interval_request, Queue, erase_attempt, job_key,
                           MAX_ACTIVE, MAX_ATTEMPTS, BODY_BUDGET, IMPLEMENTATION_VERSION, RTF_TIMEOUT)
from state_io import StateError
from wait_erasure import begin_run_receipt, finish_run_receipt

REPAIR_CONTEXT_SECONDS = 0.5
REPAIR_PLAN_VERSION = 5
REPAIR_JOIN_GAP_SECONDS = 5
MAX_REPAIR_BOXES_PER_SEGMENT = 20


def parts_for(work, media):
    status = read_result(work / 'recognition/ocr/status.json')
    if status:
        if status.get('status') != 'completed':
            raise ValueError('OCR 分片尚未全部完成，先续跑 prepare_input.py')
        parts = []
        for part in status['parts']:
            directory = work / part['directory']
            trim = read_result(directory / 'trim-result.json')
            if not completed(trim, 'trim-video', part['trim']['task_id']):
                raise ValueError('缺少已完成的 OCR 切片结果')
            parts.append({**{k: part[k] for k in ('start_time', 'end_time', 'directory')},
                          'video_url': trim['video_url'],
                          'media': read_result(directory / 'media/media.json')})
    else:
        ocr = read_result(work / 'ocr-result.json')
        if ocr.get('status') != 'completed' or media['duration'] > 600:
            raise ValueError('先完成本次素材的 OCR 工作流')
        parts = [{'start_time': 0, 'end_time': media['duration'], 'directory': '.',
                  'video_url': media['source']['url'], 'media': media}]
    cursor = 0
    for part in parts:
        if (not math.isclose(part['start_time'], cursor, abs_tol=1e-6)
                or not part['end_time'] > cursor or not part['media']):
            raise ValueError('分片计划不连续或缺少素材清单')
        cursor = part['end_time']
    if not math.isclose(cursor, media['duration'], abs_tol=1e-6):
        raise ValueError('分片计划未覆盖完整视频')
    return parts


def split_segments(media, targets, parts, *, default_padding=True, padding_seconds=OCR_PADDING_SECONDS):
    _, request = compile_plan(media, targets, default_padding=default_padding, padding_seconds=padding_seconds)
    requests = []
    for part in parts:
        segments = []
        for segment in request['segments']:
            clipped = clip_segment(segment, part)
            if clipped is not None:
                segments.append(clipped)
        requests.append({'mode': 'selected', 'segments': segments})
    return requests


def read_targets(work, media, path):
    targets = json.loads(path.read_text(encoding='utf-8'))
    # Resumed requests are checked against their original binding in erase().
    has_binding = bool(read_result(work / 'erasure-parts' / 'binding.json'))
    if not has_binding and ((work / 'ocr-routing.json').exists() or (work / 'erasure-decisions.json').exists()):
        if targets != load_catalog_targets(work, media):
            raise ValueError('擦除目标与擦留结论或画面观察不一致，使用 erase_plan.py --work-dir 重新生成并复核')
    return targets


def require_sharded_erasure(work):
    for name in ('erase-submit.json', 'erase-query.json', 'erase-result.json'):
        if (work / name).exists():
            raise ValueError('已有整片擦除任务，沿用原任务续查，不能自动重提分片擦除')


def erase(work, media, targets, wait_seconds, refresh=False, queue_dir=None):
    deadline = time.monotonic() + wait_seconds + 60
    require_sharded_erasure(work)
    original_parts = parts_for(work, media)
    root = work / 'erasure-parts'
    path = root / 'binding.json'
    previous = read_result(path)
    # Existing plans keep their submitted padding; new plans use 0.5 seconds.
    plan_version = previous.get('plan_version', 2) if previous else 4
    padding_seconds = OCR_PADDING_SECONDS if plan_version >= 4 else None
    original_requests = split_segments(media, targets, original_parts, default_padding=plan_version in (3, 4),
                                       padding_seconds=padding_seconds)
    root.mkdir(exist_ok=True)
    queue_path = Path(queue_dir or work / 'erasure-queue').resolve()
    queue_binding = root / 'queue-binding.json'
    queue_settings = {'queue_dir': str(queue_path)}
    if queue_binding.exists() and read_result(queue_binding) != queue_settings:
        raise ValueError('已有任务的队列目录不可更换，使用原队列续跑')
    save_json(queue_binding, queue_settings)
    queue = Queue(queue_path)
    if previous:
        if previous.get('plan_version') in (2, 3, 4):
            matches = (previous.get('source') == media['source']
                       and previous.get('original_parts') == original_parts
                       and previous.get('original_requests') == original_requests
                       and previous.get('queue_dir') == str(queue.directory))
        else:
            matches = previous == {'source': media['source'], 'parts': original_parts, 'requests': original_requests}
        if not matches:
            raise ValueError('擦除目标或输入已改变；保留旧任务，使用新的工作目录记录新的处理版本')
    accepted = any(root.rglob('erase-submit.json')) or any(root.glob('**/erase-submit-calls/call-*/stdout.json'))
    if previous and (previous.get('plan_version') in (2, 3, 4) or accepted):
        binding = previous
    else:
        parts, requests = adaptive_parts(original_parts, original_requests)
        binding = {'plan_version': plan_version, 'source': media['source'], 'parts': parts, 'requests': requests,
                   'original_parts': original_parts, 'original_requests': original_requests,
                   'queue_dir': str(queue.directory)}
        if previous:
            save_json(root / 'original-binding.json', previous)
        save_json(path, binding)
    parts, requests = binding['parts'], binding['requests']
    if any(max(p['media']['video']['width'], p['media']['video']['height']) > 1920
           or min(p['media']['video']['width'], p['media']['video']['height']) > 1080 for p in parts):
        raise ValueError('擦除输出最高 1080p；先准备统一尺寸的合规源片，并重新 OCR 与复核坐标')

    def process(index):
        part, request = parts[index], requests[index]
        directory = root / f'{index:04d}'
        directory.mkdir(exist_ok=True)
        save_json(directory / 'time-segment-filter.json', request)
        clip_url, clip_media = part['video_url'], part['media']
        if part.get('needs_trim'):
            command = ['editing', 'trim-video', '--video-url', part['video_url'],
                       '--start-time', str(part['trim_start']), '--end-time', str(part['trim_end'])]
            trimmed = prepare_task(directory, 'trim', 'trim-video', command, 0, deadline)
            if trimmed['status'] != 'completed':
                return {**trimmed, 'stage': 'trim'}
            clip_url = read_result(Path(trimmed['result_file']))['video_url']
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return {'status': 'waiting', 'stage': 'probe'}
            probed = probe(directory, {'url': clip_url}, timeout=min(30, remaining), deadline=deadline)
            if probed['status'] != 'completed':
                return {**probed, 'stage': 'probe'}
            clip_media = read_result(Path(probed['result_file']))
            video, expected = clip_media['video'], part['media']['video']
            rate = Fraction(video['avg_frame_rate'])
            if (rate <= 0 or rate != Fraction(expected['avg_frame_rate'])
                    or any(video[k] != expected[k] for k in ('width', 'height'))
                    or abs(clip_media['duration'] - part['media']['duration']) > float(1 / rate) / 2):
                return {'status': 'error', 'code': 'invalid_erasure_clip'}
        inputs = {'input_video_url': clip_url, 'input_media': clip_media}
        if not request['segments']:
            return {'status': 'completed', 'erasure_skipped': True, 'video_url': clip_url, **inputs}
        duration = clip_media.get('duration', part['end_time'] - part['start_time'])
        return {**erase_attempt(work, index, directory, clip_url, request, queue, deadline, refresh,
                                input_duration=duration), **inputs}

    return process_parts(work, parts, queue, process, wait_seconds, deadline, refresh)


def process_parts(work, parts, queue, process, wait_seconds, deadline, refresh, reused=None, keys_by_part=None):
    def safe_process(index):
        try:
            return process(index)
        except (OSError, ValueError, KeyError, TypeError) as error:
            return {'status': 'error', 'code': 'part_processing_failed', 'part': index,
                    'message': str(error), 'next_action': '核对该片记录；已有 TaskId 仅续查。'}

    root = work / 'erasure-parts'
    reused = reused or {}
    saved = read_result(root / 'status.json')
    results = saved.get('parts', [])
    if len(results) != len(parts):
        results = [{'status': 'waiting', 'code': 'queued'} for part in parts]
    for index, result in enumerate(results):
        if result['status'] != 'error':
            continue
        try:
            exhausted = read_result(root / f'{index:04d}' / 'retry.json').get('exhausted')
        except StateError:
            exhausted = False
        if not exhausted:
            results[index] = {**result, 'status': 'waiting', 'code': 'resume_local_error'}
    if refresh:
        results = [{**result, 'status': 'waiting', 'code': 'refresh'} for result in results]
    for index, result in reused.items():
        results[index] = result
    if keys_by_part is None:
        keys_by_part = [{job_key(work, index)} for index in range(len(parts))]
    attempted_errors = set()
    while True:
        slots = queue.slots()
        active = [i for i in range(len(parts))
                  if i not in reused and i not in attempted_errors and not keys_by_part[i].isdisjoint(slots)]
        free = max(0, MAX_ACTIVE - len(slots))
        waiting = [i for i, result in enumerate(results) if result['status'] == 'waiting' and i not in active
                   and time.time() >= result.get('retry_at', 0)]
        selected = active[:MAX_ACTIVE] + waiting[:max(0, MAX_ACTIVE - len(active))][:free]
        if selected:
            with ThreadPoolExecutor(max_workers=MAX_ACTIVE) as executor:
                for index, result in zip(selected, executor.map(safe_process, selected)):
                    results[index] = result
                    if result['status'] == 'error':
                        attempted_errors.add(index)
        status = combined_status(results)
        summary = {'status': status, 'parts': results,
                   'parts_completed': sum(p['status'] == 'completed' for p in results), 'parts_total': len(parts),
                   'active_erasure_tasks': queue.count(), 'max_active_erasure_tasks': MAX_ACTIVE,
                   'max_attempts': MAX_ATTEMPTS, 'body_budget_bytes': BODY_BUDGET,
                   'queue_dir': str(queue.directory), 'implementation_version': IMPLEMENTATION_VERSION}
        if any(result.get('code') == RTF_TIMEOUT for result in results):
            summary['code'] = RTF_TIMEOUT
        save_json(root / 'status.json', summary)
        if (summary.get('code') == RTF_TIMEOUT or not wait_seconds or time.monotonic() >= deadline
                or not any(r['status'] == 'waiting' for r in results)):
            break
        if queue.count() >= MAX_ACTIVE:
            queue.reconcile(deadline)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(5, remaining))
    return erasure_receipt(root / 'status.json', summary)


def erasure_receipt(status_file, summary):
    return {key: value for key, value in summary.items() if key != 'parts'} | {
        'status_file': str(status_file), 'implementation_version': IMPLEMENTATION_VERSION,
    }


def repair_groups(parts, requests, *, join_nearby=False):
    groups = []
    for index in range(len(parts)):
        targets = requests.get(index, {})
        ordered = sorted(targets, key=lambda target: (targets[target]['segments'][0]['start_time'], target))
        for target in ordered:
            segment, = targets[target]['segments']
            start, stop = segment['start_time'], segment['end_time']
            gap = start - groups[-1]['end'] if groups else math.inf
            same_part = groups and groups[-1]['part'] == index
            if same_part and (gap < 0 or join_nearby and round(gap, 6) <= REPAIR_JOIN_GAP_SECONDS):
                group = groups[-1]
                group['end'] = max(group['end'], stop)
                group['targets'].append(target)
                if join_nearby:
                    intervals = group['intervals']
                    if start <= intervals[-1][1]:
                        intervals[-1][1] = max(intervals[-1][1], stop)
                    else:
                        intervals.append([start, stop])
            else:
                group = {'part': index, 'start': start, 'end': stop, 'targets': [target]}
                if join_nearby:
                    group['intervals'] = [[start, stop]]
                groups.append(group)
    return groups


def repair_rates(video):
    rates = set()
    for key in ('avg_frame_rate', 'r_frame_rate'):
        try:
            rate = Fraction(video.get(key))
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        if rate > 0:
            rates.add(rate)
    return rates


def repair_frame_index(first_pass, path):
    identity = file_identity(first_pass)
    try:
        saved = read_result(path)
    except StateError:
        saved = {}
    if saved.get('input') == identity:
        return saved['times'], saved['frame_count']
    times, frame_count = scan_frames(first_pass, [])
    if file_identity(first_pass) != identity:
        raise ValueError('扫描时首擦视频已变化，重新核对首擦结果')
    save_json(path, {'input': identity, 'times': times, 'frame_count': frame_count})
    return times, frame_count


def parallel_repair_rate(video, first_pass, parts, index_path):
    rates = repair_rates(video)
    for part in parts:
        rates.intersection_update(repair_rates(part['media']['video']))
    if not rates:
        return None

    times, frame_count = repair_frame_index(first_pass, index_path)
    if len(times) != frame_count:
        return None
    for rate in sorted(rates):
        if any(abs(part['start_time'] * rate - round(part['start_time'] * rate)) > 1e-4 for part in parts):
            continue
        if all(abs(time - times[0] - float(index / rate)) <= 2e-6 for index, time in enumerate(times)):
            return rate
    return None


def short_repair_group(group, part, rate):
    total = round((part['end_time'] - part['start_time']) * rate)
    start = max(0, math.floor(round((group['start'] - REPAIR_CONTEXT_SECONDS) * rate, 4)))
    end = min(total, math.ceil(round((group['end'] + REPAIR_CONTEXT_SECONDS) * rate, 4)))
    planned = dict(group)
    if start > 0 or end < total:
        planned['clip_frames'] = [start, end]
    return planned


def split_repair_segments(segments):
    boundaries = sorted({segment[key] for segment in segments for key in ('start_time', 'end_time')})
    intervals = []
    for start, end in zip(boundaries, boundaries[1:]):
        active = {tuple(sorted(box.items())): box for segment in segments
                  if segment['start_time'] <= start < segment['end_time']
                  for box in segment['erase_ratio_location']}
        if not active:
            continue
        boxes = list(active.values())
        if (intervals and intervals[-1]['end_time'] == start
                and intervals[-1]['erase_ratio_location'] == boxes):
            intervals[-1]['end_time'] = end
        else:
            intervals.append({'start_time': start, 'end_time': end, 'erase_ratio_location': boxes})
    return intervals


def batch_repair_request(segments, url, *, split_overlaps=False):
    segments = sorted(segments, key=lambda segment: segment['start_time'])
    intervals = split_repair_segments(segments) if split_overlaps else segments
    if any(len(interval['erase_ratio_location']) > MAX_REPAIR_BOXES_PER_SEGMENT for interval in intervals):
        return None
    request = {'mode': 'selected', 'segments': intervals}
    return request if intervals and budget_size(url, request) <= BODY_BUDGET else None


def prepare_short_repair_clip(directory, first_pass, part, frames, rate, deadline, refresh, *, source_times=None):
    # An existing cloud repair keeps its original input, even across a script upgrade.
    submitted_url = read_result(directory / '0000' / 'body.json').get('video_url', '')
    if submitted_url.startswith(('http://', 'https://')):
        if refresh:
            trimmed = prepare_task(directory, 'trim', 'trim-video', None, 0, deadline, refresh=True)
            if trimmed['status'] != 'completed':
                return {**trimmed, 'stage': 'repair_trim'}
        return {'status': 'completed', 'input_video_url': read_result(directory / 'trim-result.json')['video_url'],
                'input_media': read_result(directory / 'media' / 'media.json')}

    if deadline <= time.monotonic():
        return {'status': 'waiting', 'stage': 'repair_trim'}
    clip = directory / 'input.mp4'
    if not clip.is_file():
        offset = round(part['start_time'] * rate)
        start, end = (offset + frame for frame in frames)
        time_base = f'{rate.denominator}/{rate.numerator}'
        partial = clip.with_suffix('.partial.mp4')
        cuts = [([], f'trim=start_frame={start}:end_frame={end}')]
        if source_times and 0 <= start < end <= len(source_times):
            half_frame = float(1 / rate) / 2
            left = max(0, source_times[start] - half_frame)
            right = source_times[end - 1] + half_frame
            # Keep the source timestamps so the end bound rejects a seek that lost any frames.
            cuts.insert(0, (['-copyts', '-start_at_zero', '-ss', f'{left:.6f}'],
                            f'trim=start={left:.6f}:end={right:.6f}'))
        try:
            for seek, trim in cuts:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return {'status': 'waiting', 'stage': 'repair_trim'}
                command = ['ffmpeg', '-v', 'error', '-nostdin', '-y', '-threads', '1',
                           *seek, '-i', str(first_pass), '-map', '0:v:0', '-vf', f'{trim},settb={time_base},setpts=N',
                           '-frames:v', str(end - start),
                           '-c:v', 'libx264', '-threads', '1', '-preset', 'veryfast', '-crf', '14',
                           *passthrough_args(), '-enc_time_base', time_base,
                           '-video_track_timescale', str(rate.numerator), '-movflags', '+faststart', str(partial)]
                with (directory / 'trim.stderr.log').open('w') as log:
                    result = subprocess.run(command, stderr=log, timeout=remaining)
                if result.returncode:
                    if seek:
                        continue
                    raise ValueError('本地补擦切片失败，查看 trim.stderr.log')
                try:
                    clip_media = probe_metadata(str(partial))
                    frames_match = int(clip_media['video'].get('nb_frames', 0)) == end - start
                except (ValueError, TypeError):
                    if seek:
                        continue
                    raise
                if not frames_match:
                    if seek:
                        continue
                    raise ValueError('本地补擦切片帧数与计划不一致')
                os.replace(partial, clip)
                return {'status': 'completed', 'input_video_url': str(clip), 'input_media': clip_media}
        except subprocess.TimeoutExpired:
            return {'status': 'waiting', 'stage': 'repair_trim'}
        finally:
            partial.unlink(missing_ok=True)
    return {'status': 'completed', 'input_video_url': str(clip), 'input_media': probe_metadata(str(clip))}


def repair_parts(work, media, binding, first, requests, wait_seconds, refresh, first_pass):
    repair = work / 'erasure-repair'
    repair.mkdir(exist_ok=True)
    root = repair / 'erasure-parts'
    root.mkdir(exist_ok=True)
    parts = binding['parts']
    plan = {'source': media['source'], 'parts': parts,
            'requests': [requests.get(index) for index in range(len(parts))],
            'input_task_ids': [item.get('task_id') for item in first]}
    path = root / 'binding.json'
    previous = read_result(path)
    plan_version = previous.get('plan_version') if previous else REPAIR_PLAN_VERSION
    use_segment_boxes = plan_version in (2, 3, 4, REPAIR_PLAN_VERSION)
    if use_segment_boxes:
        plan['plan_version'] = plan_version
    join_nearby = plan_version == REPAIR_PLAN_VERSION
    index_path = repair / 'first-pass-frames.json'
    groups = repair_groups(parts, requests, join_nearby=join_nearby)
    if previous.get('groups'):
        saved_groups = previous['groups']
        if [{key: value for key, value in group.items()
             if key not in ('clip_frames', 'batch_segments', 'batch_same_box')}
                for group in saved_groups] != groups:
            raise ValueError('补擦范围已变化，不能复用旧补擦任务')
        plan.update(groups=saved_groups, rate=previous['rate'])
    elif not previous and groups:
        rate = parallel_repair_rate(media['video'], first_pass, parts, index_path)
        if rate is not None:
            groups = [short_repair_group(group, parts[group['part']], rate)
                      for group in groups]
            plan.update(groups=groups, rate=str(rate))
    if previous and previous != plan:
        raise ValueError('补擦范围或首擦任务已变化，不能复用旧补擦任务')
    save_json(path, plan)
    source_times = repair_frame_index(first_pass, index_path)[0] if join_nearby and 'groups' in plan else None
    queue_dir = read_result(work / 'erasure-parts/queue-binding.json')['queue_dir']
    queue = Queue(queue_dir)
    deadline = time.monotonic() + wait_seconds + 60
    source_parts = [g['part'] for g in plan['groups']] if 'groups' in plan else list(range(len(parts)))
    job_targets = ([sorted(g['targets']) for g in plan['groups']] if 'groups' in plan else
                   [sorted(requests.get(index, {})) for index in source_parts])
    legacy_batches = {index for index, group in enumerate(plan.get('groups', []))
                      if group.get('batch_segments') or group.get('batch_same_box')}
    jobs = []
    for index, (part, targets) in enumerate(zip(source_parts, job_targets, strict=True)):
        selected = [(target, requests[part][target]) for target in targets]
        if use_segment_boxes and len(selected) > 1:
            batch = batch_repair_request([request['segments'][0] for _, request in selected],
                                         parts[part]['video_url'],
                                         split_overlaps=plan_version == 2)
            if batch:
                selected = [(targets[0], batch)]
        elif index in legacy_batches:
            segments = sorted((request['segments'][0] for _, request in selected),
                              key=lambda segment: segment['start_time'])
            selected = [(targets[0], {'mode': 'selected', 'segments': segments})]
        jobs.append([(target, request, root / f'{index:04d}' / f'{ordinal:04d}')
                     for ordinal, (target, request) in enumerate(selected)])
    keys_by_part = [{job_key(directory, index) for _, _, directory in group}
                    for index, group in enumerate(jobs)]
    refreshed = set()

    def process(index):
        part_index = source_parts[index]
        part = parts[part_index]
        base = first[part_index]
        input_url, input_media = base['video_url'], base['input_media']
        duration = input_media.get('duration', part['end_time'] - part['start_time'])
        group = plan['groups'][index] if 'groups' in plan else {}
        clip = group.get('clip_frames')
        if clip:
            rate = Fraction(plan['rate'])
            group_dir = root / f'{index:04d}'
            group_dir.mkdir(exist_ok=True)
            prepared = prepare_short_repair_clip(
                group_dir, first_pass, part, clip, rate, deadline,
                refresh and group_dir not in refreshed, source_times=source_times)
            if prepared['status'] != 'completed':
                return prepared
            refreshed.add(group_dir)
            input_url, input_media = prepared['input_video_url'], prepared['input_media']
            duration = input_media.get('duration', float((clip[1] - clip[0]) / rate))
        video_url = input_url
        for target, request, directory in jobs[index]:
            directory.mkdir(parents=True, exist_ok=True)
            if clip:
                request = interval_request(request, float(clip[0] / rate), float(clip[1] / rate))
            result = erase_attempt(directory, index, directory, video_url, request, queue, deadline,
                                   refresh and directory not in refreshed,
                                   input_duration=duration,
                                   top_level_box=not use_segment_boxes and index not in legacy_batches)
            if result['status'] != 'completed':
                return {**result, 'target_id': target}
            refreshed.add(directory)
            video_url = result['video_url']
        if clip:
            result['input_video_url'] = input_url
        return {**result, 'input_media': input_media}

    reused = {index: first[part] for index, part in enumerate(source_parts) if not jobs[index]}
    receipt = process_parts(repair, source_parts, queue, process, wait_seconds, deadline, refresh,
                            reused=reused, keys_by_part=keys_by_part)
    if receipt['status'] == 'error' and receipt.get('code') != RTF_TIMEOUT:
        results = read_result(root / 'status.json')['parts']
        if any(result['status'] == 'waiting' for result in results):
            receipt['status'] = 'waiting'
    return receipt


def accepted_row(row):
    return row['decision'] == 'clean' and row.get('damaged', False) is False


def repair_action(action, *args, **kwargs):
    try:
        return action(*args, **kwargs)
    except ReviewError as error:
        return {'status': 'error', 'issue': error.issue}
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        return {'status': 'error', 'message': str(error)}


def finish_routed_repair(work, media, targets, state, stage, first_pass, binding, requests, rows,
                         wait_seconds, refresh):
    windows = ffmpeg_repair_windows(repair_windows(media, binding['parts'], requests), targets)
    methods = route_repairs(work, media, targets, windows, frame_interval(media['video']))
    state['repair_routing'] = str(work / 'erasure-repair-routing.json')
    state['repair_selected'] = 'first_pass'
    local = [window for window in windows if methods[window['key']] == 'ffmpeg']
    cloud = {}
    for window in windows:
        if methods[window['key']] == 'mediakit':
            part, target = window['part'], window['target_id']
            cloud.setdefault(part, {})[target] = requests[part][target]

    repair = work / 'erasure-repair'
    branches = state['repair_candidates'] = {}

    def merge_cloud(local_windows=()):
        return repair_action(merge_repair, repair, media, first_pass, work / 'erasure-merge',
                             local_windows=local_windows)

    if cloud:
        original = read_result(work / 'erasure-parts/status.json')['parts']
        result = repair_action(repair_parts, work, media, binding, original, cloud, wait_seconds,
                               refresh, first_pass)
        state['repair'] = result
        branches['mediakit'] = result
        if result['status'] == 'waiting':
            return False
        if result['status'] == 'completed':
            name = 'mixed' if local else 'mediakit'
            branches[name] = merge_cloud(local)
            if name == 'mixed' and branches[name]['status'] != 'completed':
                branches['mediakit'] = merge_cloud()

    # If MediaKit could not produce a video, the local windows can still be repaired.
    if local and not any(branch.get('output') for branch in branches.values()):
        branches['ffmpeg'] = repair_action(render_ffmpeg, first_pass, local, work / 'erasure-repair-ffmpeg')
    name = next((method for method in ('mixed', 'mediakit', 'ffmpeg')
                 if branches.get(method, {}).get('output')), None)
    if name is None:
        return True
    candidate = branches[name]['output']
    reviewed = [window for window in windows if name == 'mixed' or methods[window['key']] == name]
    stage('repair_compare')
    comparison = repair_action(compare_repairs, media, first_pass, {name: candidate}, reviewed, rows,
                               work / 'erasure-repair-review', wait_seconds,
                               source_cache=work / 'media', routed=True)
    state['repair_comparison'] = {key: comparison[key] for key in (
        'status', 'selected', 'summary_file', 'issue', 'message', 'preview_seconds') if key in comparison}
    if comparison['status'] == 'waiting':
        return False
    if comparison.get('selected') == name:
        state.update(output=candidate, repair_selected=name)
        applied = {(window['part'], window['target_id']) for window in reviewed}
        state['unresolved'] = [row for row in state['unresolved'] if not (
            row.get('decision') == 'residue' and (row['part'], row['target_id']) in applied)]
    elif name in ('mediakit', 'mixed'):
        # Keep the existing MediaKit fallback, with unresolved findings still visible.
        fallback = branches['mediakit'] = merge_cloud() if name == 'mixed' else branches[name]
        if fallback['status'] == 'completed':
            state.update(output=fallback['output'], repair_selected='mediakit')
    return True


def finish_erasure(work, media, targets, state, path, wait_seconds, refresh):
    def stage(name):
        state.update(status='waiting', stage=name)
        save_json(path, state)

    stage('merge')
    merged = merge(work, media)
    timings = state.setdefault('timings', {})
    summary = read_result(Path(merged['summary_file']))
    for key in ('original_seconds', 'first_pass_merge_seconds'):
        if key in summary:
            timings[key] = summary[key]
    state['output'] = state['first_pass_output'] = merged['output']
    binding = read_result(work / 'erasure-parts/binding.json')
    parts = binding['parts']
    regions = submitted_regions(media, targets, binding)
    stage('review')
    review = review_crops(media, merged['output'], regions, parts, work / 'erasure-review', wait_seconds,
                          source_cache=work / 'media')
    state['review'] = review['summary_file']
    if 'preview_seconds' in review:
        timings['first_pass_preview_seconds'] = review['preview_seconds']
    if review.get('supplemental_boxes'):
        state['supplemental_boxes'] = review['supplemental_boxes']
    if review['status'] == 'waiting':
        return
    rows = review['rows']
    missing = {target['id'] for target in targets} - {row['target_id'] for row in rows}
    unresolved = [{field: row[field] for field in ('target_id', 'time', 'bbox', 'part', 'decision', 'damaged', 'issue')
                   if field in row}
                  for row in rows if not accepted_row(row)]
    unresolved.extend({'target_id': identity, 'issue': 'no_sample'} for identity in sorted(missing))
    unresolved.extend({'target_id': row['target_id'], 'time': row['time'], 'part': row['part'],
                       'issue': 'outside_attachment_' + row['outside_attachment']['decision'],
                       'outside_attachment': row['outside_attachment']}
                      for row in rows if row.get('outside_attachment', {}).get('decision') in ('present', 'uncertain'))
    state['unresolved'] = unresolved
    requests = repair_requests(rows, regions)
    legacy_repair = not (work / 'erasure-repair-routing.json').is_file() and any(
        (work / filename).is_file() for filename in (
            'erasure-repair/erasure-parts/binding.json', 'erasure-repair-ffmpeg/input.json',
            'erasure-repair-comparison/input.json'))
    if requests and not legacy_repair:
        stage('repair')
        if not finish_routed_repair(work, media, targets, state, stage, merged['output'], binding,
                                    requests, rows, wait_seconds, refresh):
            return
    elif requests:
        stage('repair')
        original = read_result(work / 'erasure-parts/status.json')['parts']
        repair = work / 'erasure-repair'
        windows = repair_windows(media, parts, requests)
        local_windows = ffmpeg_repair_windows(windows, targets)
        candidates = {}

        def cloud_repair():
            result = repair_parts(work, media, binding, original, requests, wait_seconds, refresh, merged['output'])
            if result['status'] == 'completed':
                result = {**result, **merge_repair(repair, media, merged['output'], work / 'erasure-merge')}
            return result

        # Both branches start from the first pass; neither consumes the other candidate.
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = {
                'mediakit': executor.submit(cloud_repair),
                'ffmpeg': executor.submit(render_ffmpeg, merged['output'], local_windows, work / 'erasure-repair-ffmpeg'),
            }
            branches = {}
            for name, future in futures.items():
                branches[name] = repair_action(future.result)
        state['repair_candidates'] = branches
        state['repair'] = branches['mediakit']
        if any(branch['status'] == 'waiting' for branch in branches.values()):
            return
        candidates = {name: branch['output'] for name, branch in branches.items()
                      if branch['status'] == 'completed'}
        selected = 'first_pass'
        try:
            stage('repair_compare')
            comparison = compare_repairs(media, merged['output'], candidates, windows, rows,
                                         work / 'erasure-repair-comparison', wait_seconds,
                                         source_cache=work / 'media')
            state['repair_comparison'] = {key: comparison[key] for key in (
                'status', 'selected', 'summary_file', 'issue', 'preview_seconds') if key in comparison}
            if comparison['status'] == 'waiting':
                return
            approved = comparison['selected']
            if approved != 'first_pass':
                state['output'] = candidates[approved]
                state['unresolved'] = [row for row in unresolved if not (
                    row.get('decision') == 'residue'
                    and row['target_id'] in requests.get(row['part'], {}))]
                selected = approved
        except ReviewError as error:
            state['repair_issue'] = error.issue
        except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
            state['repair_issue'] = {'stage': state['stage'], 'message': str(error)}
        if selected == 'first_pass' and 'mediakit' in candidates:
            selected = 'mediakit'
            state['output'] = candidates[selected]
        state['repair_selected'] = selected
    state.update(status='completed', stage='completed',
                 review_status='needs_review' if state['unresolved'] else 'clean')


def start_erasure(work, media, wait_seconds, refresh=False, queue_dir=None):
    path = work / 'erasure-start.json'
    state = read_result(path)
    completed_receipt = state.copy() if state.get('status') == 'completed' and not refresh else {}
    output = work / 'erasure'
    for field in ('code', 'message', 'next_action', 'issue', 'repair_issue', 'review_status'):
        state.pop(field, None)
    try:
        require_sharded_erasure(work)
        if read_result(work / 'erasure-parts/binding.json'):
            targets = read_targets(work, media, output / 'targets.json')
        else:
            state.update(status='waiting', stage='agent_decisions')
            save_json(path, state)
            state['decisions'] = decisions = accept_decisions(work, media)
            if decisions['status'] != 'completed':
                state['status'] = decisions['status']
                save_json(path, state)
                return state
            state.setdefault('decisions_completed_at', time.time())
            state['classification_unresolved'] = decisions['uncertain']
            state['stage'] = 'plan'
            save_json(path, state)
            targets, plan = write_catalog_plan(work, media, output)
            state.update(plan)
            if not plan['submit']:
                state.update(status='completed', stage='completed', review_status='skipped')
                save_json(path, state)
                return state
        state.update(status='waiting', stage='erase')
        state.setdefault('erase_started_at', time.time())
        save_json(path, state)
        state.update(erase(work, media, targets, wait_seconds, refresh, queue_dir))
        if state['status'] == 'completed':
            if completed_receipt:
                handoff = read_result(work / 'delivery-video.json')
                if handoff.get('receipt') == str(path):
                    picture = file_identity(completed_receipt['output'])
                    checksum = completed_receipt.get('output_sha256')
                    matches = (handoff['video']['path'] == picture['path'] and checksum == digest(picture['path'])
                               if checksum else handoff['video'] == picture)
                    if not matches:
                        raise ValueError('已交接的擦除视频发生变化，无法复用旧回执')
                    save_json(path, completed_receipt)
                    return completed_receipt
            state.setdefault('erase_completed_at', time.time())
            finish_erasure(work, media, targets, state, path, wait_seconds, refresh)
            if state['status'] == 'completed':
                state['output_sha256'] = digest(state['output'])
    except ReviewError as error:
        state.update(status='error', issue=error.issue)
    except (OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.TimeoutExpired) as error:
        state.update(status='error', code='erasure_workflow_failed', message=str(error),
                     next_action='核对本次输入和步骤记录；已有 TaskId 仅续查。')
    save_json(path, state)
    return state


def ffprobe(source, output):
    command = ['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(source)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    (output.with_suffix('.stderr.log')).write_text(result.stderr)
    if result.returncode:
        raise ValueError('无法探测合并输入或输出')
    data = json.loads(result.stdout)
    save_json(output, data)
    return data


def video_stream(data):
    return next(s for s in data['streams'] if s.get('codec_type') == 'video')


def decoded_frame_count(source):
    command = ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames',
               '-show_entries', 'stream=nb_read_frames', '-of', 'json', str(source)]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=180)
        if result.returncode:
            raise ValueError('ffprobe failed')
        count = int(json.loads(result.stdout)['streams'][0]['nb_read_frames'])
        if count <= 0:
            raise ValueError('empty video')
        return count
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.TimeoutExpired):
        raise ValueError('无法核对实际解码帧数，保留原任务及片段后重试核对') from None


def _parse_sar(value):
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw or raw.upper() == 'N/A' or ':' not in raw:
        return None
    left, _, right = raw.partition(':')
    if not (left.isdigit() and right.isdigit()):
        return None
    num, den = int(left), int(right)
    return Fraction(num, den) if num > 0 and den > 0 else None


def compatible_erasure_dimensions(video, original):
    """
    校验擦除输出尺寸是否与输入兼容。
    除完全一致外，允许因云端擦除将非方形像素（SAR != 1:1）展平为方形像素或 16:9 偶数对齐产生的 <=2px 微幅差异。
    """
    out_w, out_h = video['width'], video['height']
    orig_w, orig_h = original['width'], original['height']
    if (out_w, out_h) == (orig_w, orig_h):
        return True, False
    out_sar = _parse_sar(video.get('sample_aspect_ratio'))
    if out_sar is not None and abs(float(out_sar) - 1.0) > 1e-4:
        return False, False
    orig_sar = _parse_sar(original.get('sample_aspect_ratio'))
    if orig_sar is not None and abs(float(orig_sar) - 1.0) > 1e-4:
        if orig_sar > 1:
            disp_w, disp_h = orig_w * float(orig_sar), float(orig_h)
        else:
            disp_w, disp_h = float(orig_w), orig_h / float(orig_sar)
    else:
        disp_w, disp_h = float(orig_w), float(orig_h)
    if abs(out_w - disp_w) <= 2.0 and abs(out_h - disp_h) <= 2.0:
        print(
            f"⚠️ [ErasureVerify-Dimensions] 擦除结果因 SAR 展平或偶数对齐产生微幅尺寸变化，放行兼容 "
            f"original={orig_w}x{orig_h} sar={original.get('sample_aspect_ratio')} output={out_w}x{out_h}",
            file=sys.stderr,
            flush=True,
        )
        return True, True
    return False, False


def verify_clip(data, expected, *, input_source, output_source, input_frames=None, output_frames=None):
    video = video_stream(data)
    original = expected['video']
    ok_dims, adapted = compatible_erasure_dimensions(video, original)
    if not ok_dims:
        raise ValueError(
            f"擦除结果尺寸改变（{original['width']}x{original['height']} -> {video['width']}x{video['height']}），不能沿用原坐标和字幕布局"
        )
    if adapted:
        video = {**video, 'dimension_adapted': True}
    try:
        tolerance = max(frame_interval(original), 0.01)
    except ValueError:
        tolerance = 0.01
    duration = float(video['duration'])
    expected_duration = original.get('duration', expected['duration'])
    if not math.isfinite(duration) or duration <= 0 or abs(duration - expected_duration) > tolerance:
        raise ValueError('擦除结果时长与输入片段不一致')
    if original.get('nb_frames') and str(video.get('nb_frames')) != str(original['nb_frames']):
        # Container frame counts can be inaccurate. Verify the actual frames
        # before rejecting an otherwise compatible completed erasure result.
        if input_frames is None:
            input_frames = decoded_frame_count(input_source)
        if output_frames is None:
            output_frames = decoded_frame_count(output_source)
        if input_frames != output_frames:
            raise ValueError(f'擦除结果实际解码帧数与输入片段不一致：{output_frames} != {input_frames}')
    return video


def merge_repair(work, media, first_pass, reuse_from, *, local_windows=()):
    root = work / 'erasure-parts'
    binding = read_result(root / 'binding.json')
    if 'groups' not in binding:
        cloud = merge(work, media, reuse_from=reuse_from)
        if local_windows:
            return render_ffmpeg(cloud['output'], local_windows, work / 'erasure-merge-ffmpeg')
        return cloud
    state = read_result(root / 'status.json')
    if state.get('status') != 'completed':
        raise ValueError('补擦尚未完成')
    directory = work / 'erasure-merge'
    directory.mkdir(exist_ok=True)
    summary_path = directory / 'summary.json'
    target = directory / 'result.mp4'
    results = state['parts']
    identity = {'binding': binding, 'task_ids': [result['task_id'] for result in results]}
    if local_windows:
        identity['local_windows'] = local_windows
        summary_path = directory / 'mixed-summary.json'
        target = directory / 'mixed-result.mp4'
    saved = read_result(summary_path)
    if saved and (any(saved.get(key) != value for key, value in identity.items())
                  or target.is_file() and target.stat().st_size != saved['output_bytes']):
        raise ValueError('本地补擦合并与云端任务不一致')
    timings = saved.get('timings')
    if not target.is_file() or not saved:
        timings = splice_repairs(first_pass, binding, results, directory, target, media, local_windows=local_windows)
        save_json(summary_path, {**identity, 'status': 'completed', 'output': str(target),
                                 'output_bytes': target.stat().st_size, 'video_reencoded': True,
                                 'timings': timings})
    receipt = {'status': 'completed', 'output': str(target), 'summary_file': str(summary_path)}
    if timings is not None:
        receipt['timings'] = {key: value for key, value in timings.items() if key != 'clips'}
    return receipt


def splice_repairs(first_pass, binding, results, directory, target, media, *, local_windows=()):
    rate = Fraction(binding['rate'])
    started = time.monotonic()
    first_times, first_frames = repair_frame_index(first_pass, directory.parent / 'first-pass-frames.json')
    first_pass_scan_seconds = time.monotonic() - started
    total = len(first_times)

    def fetch(index, result):
        group = binding['groups'][index]
        local = directory / f'{index + 1:04d}.mp4'
        task = directory / f'{index + 1:04d}.source.json'
        saved = read_result(task)
        identity = {'task_id': result['task_id']}
        if saved and saved != identity:
            raise ValueError('本地补擦片段与云端任务不一致')
        save_json(task, identity)
        clip = group.get('clip_frames')
        input_source = result['input_video_url'] if clip else binding['parts'][group['part']]['video_url']

        def load_clip(download_source=None):
            with ExitStack() as resources:
                candidate = local
                download_seconds = 0
                if download_source is not None:
                    temporary = resources.enter_context(TemporaryDirectory(dir=directory))
                    candidate = Path(temporary) / local.name
                    started = time.monotonic()
                    download_video(download_source, candidate)
                    download_seconds = time.monotonic() - started
                started = time.monotonic()
                data = ffprobe(candidate, directory / f'{local.stem}.ffprobe.json')
                times, frames = scan_frames(candidate, [])
                if clip and (frames != clip[1] - clip[0] or len(times) != frames):
                    raise ValueError('补擦短片的实际帧数已变化，不能按原帧回填')
                verify_clip(data, result['input_media'],
                            input_source=input_source, output_source=candidate, output_frames=frames)
                if any(abs(time - times[0] - float(frame / rate)) > 2e-6
                       for frame, time in enumerate(times)):
                    raise ValueError('补擦片段的帧时间已变化')
                if candidate != local:
                    os.replace(candidate, local)
                return local, len(times), {'download_seconds': download_seconds,
                                           'validate_seconds': time.monotonic() - started}

        try:
            return load_clip(None if local.is_file() else result)
        except ValueError:
            refreshed = query_task(result['task_id'], directory / f'{local.stem}.redownload', 0)
            if refreshed.get('status') != 'completed':
                raise ReviewError('merge', 'repair_clip_refresh_pending', '原补擦任务暂未返回可下载结果。',
                                  '续查原 TaskId 后再合片。', task_id=result['task_id'], clip=str(local))
            try:
                return load_clip(refreshed)
            except ValueError as error:
                raise ReviewError('merge', 'invalid_repair_clip', '补擦片段重下后仍未通过校验。',
                                  '核对原任务产物和片段校验日志。', task_id=result['task_id'],
                                  clip=str(local), reason=str(error)) from error

    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=MAX_ACTIVE) as executor:
        clips = list(executor.map(fetch, range(len(results)), results))
    prepare_clips_seconds = time.monotonic() - started
    ranges = []
    cursor = 0
    for index, (group, (_, frames, _)) in enumerate(zip(binding['groups'], clips, strict=True), 1):
        part = binding['parts'][group['part']]
        offset = round(part['start_time'] * rate)
        clip_start = group['clip_frames'][0] if 'clip_frames' in group else 0
        for left, right in group.get('intervals', [(group['start'], group['end'])]):
            start = math.ceil(round(left * rate, 4))
            end = math.ceil(round(right * rate, 4))
            local_start, local_end = start - clip_start, end - clip_start
            if not (0 <= local_start < local_end <= frames and cursor <= offset + start < offset + end <= total):
                raise ValueError('补擦时间范围无法与首擦帧对齐')
            if cursor < offset + start:
                ranges.append((0, cursor, offset + start))
            ranges.append((index, local_start, local_end))
            cursor = offset + end
    if cursor < total:
        ranges.append((0, cursor, total))

    filters = [f'[{index}:v]trim=start_frame={start}:end_frame={end},setpts=PTS-STARTPTS[s{number}]'
               for number, (index, start, end) in enumerate(ranges)]
    labels = ''.join(f'[s{number}]' for number in range(len(ranges)))
    timescale = math.lcm(rate.numerator, 1_000_000)
    step = timescale * rate.denominator // rate.numerator
    offset = round(first_times[0] * timescale)
    width, height = (media['video'][key] for key in ('width', 'height'))
    assembled = [f'{labels}concat=n={len(ranges)}:v=1:a=0',
                 f'settb=1/{timescale}', f'setpts=N*{step}+{offset}']
    assembled.extend(ffmpeg_filters(local_windows, width, height))
    filters.append(','.join(assembled) + '[v]')
    graph = ';\n'.join(filters)
    (directory / 'merge.ffgraph').write_text(graph)
    partial = directory / 'result.partial.mp4'
    command = ['ffmpeg', '-v', 'error', '-nostdin', '-y']
    for path in [first_pass, *(clip[0] for clip in clips)]:
        command.extend(['-threads', '1', '-i', str(path)])
    command.extend(['-filter_complex_threads', '1', '-filter_complex', graph,
                    '-map', '[v]', '-map', '0:a:0', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16',
                    *passthrough_args(), '-enc_time_base', f'1:{timescale}',
                    '-video_track_timescale', str(timescale), '-movie_timescale', str(timescale), '-c:a', 'copy',
                    '-movflags', '+faststart', str(partial)])
    try:
        started = time.monotonic()
        with (directory / 'merge.stderr.log').open('w') as log:
            result = subprocess.run(command, stderr=log, stdout=subprocess.DEVNULL, timeout=300)
        if result.returncode:
            raise ValueError('FFmpeg 补擦合并失败，查看 merge.stderr.log')
        encode_seconds = time.monotonic() - started
        started = time.monotonic()
        data = ffprobe(partial, directory / 'final.ffprobe.json')
        final_times, final_frames = scan_frames(partial, [])
        verify_clip(data, media, input_source=first_pass, output_source=partial,
                    input_frames=first_frames, output_frames=final_frames)
        if len(final_times) != total or any(abs(before - after) > 2e-6
                                            for before, after in zip(first_times, final_times)):
            raise ValueError('补擦合并后的帧时间与首擦不一致')
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)
    return {'first_pass_scan_seconds': first_pass_scan_seconds,
            'prepare_clips_seconds': prepare_clips_seconds, 'clips': [clip[2] for clip in clips],
            'encode_seconds': encode_seconds, 'validate_output_seconds': time.monotonic() - started}


def merge(work, media, *, reuse_from=None):
    root = work / 'erasure-parts'
    state = read_result(root / 'status.json')
    binding = read_result(root / 'binding.json')
    if (state.get('status') != 'completed' or binding.get('source') != media['source']
            or not state.get('parts') or len(state['parts']) != len(binding.get('parts', []))):
        raise ValueError('擦除未全部完成或源片不匹配')
    directory = work / 'erasure-merge'
    directory.mkdir(exist_ok=True)
    summary_path = directory / 'summary.json'
    progress_path = directory / 'progress.json'
    started_at = time.time()
    def progress(stage, **fields):
        receipt = {'status': 'waiting', 'stage': stage, 'updated_at': time.time(),
                   'started_at': started_at, 'implementation_version': IMPLEMENTATION_VERSION,
                   'summary_file': str(summary_path), **fields}
        save_json(progress_path, receipt)
        return receipt
    previous = read_result(summary_path)
    target = directory / 'result.mp4'
    if previous.get('status') == 'completed' and target.exists():
        if previous.get('binding') != binding or target.stat().st_size != previous.get('output_bytes'):
            raise ValueError('合并结果或输入已变化，核对原合并记录')
        receipt = {'status': 'completed', 'stage': 'completed', 'output': str(target), 'reused': True,
                   'summary_file': str(summary_path), 'implementation_version': IMPLEMENTATION_VERSION}
        save_json(progress_path, receipt)
        return receipt
    progress('prepare_original')
    source_cache = (reuse_from.parent if reuse_from is not None else work) / 'media'
    preparation_started = started = time.monotonic()
    audio_source = cached_original(media['source'], source_cache)
    original_seconds = time.monotonic() - started
    inputs, videos = [], []
    for index, (part, result) in enumerate(zip(binding['parts'], state['parts'])):
        progress('download', part=index, parts_total=len(binding['parts']))
        local = directory / f'{index:04d}.mp4'
        url_path = directory / f'{index:04d}.source.json'
        source = {'video_url': result['video_url'], 'task_id': result.get('task_id')}
        previous_source = read_result(url_path)
        if (url_path.exists() and previous_source != source
                and (not source.get('task_id') or previous_source.get('task_id') != source['task_id'])):
            raise ValueError('本地片段与云端结果不匹配，核对下载记录')
        save_json(url_path, source)
        if not local.exists() and reuse_from is not None:
            cached = reuse_from / local.name
            cached_source = read_result(reuse_from / url_path.name)
            if cached.is_file() and (cached_source == source or
                                    (source['task_id'] and cached_source.get('task_id') == source['task_id'])):
                os.link(cached, local)
        if not local.exists():
            download_started = time.monotonic()
            download_video(source, local)
            save_json(directory / f'{index:04d}.download.json',
                      {'download_seconds': time.monotonic() - download_started, 'bytes': local.stat().st_size})
        progress('validate_part', part=index, parts_total=len(binding['parts']), bytes=local.stat().st_size)
        data = ffprobe(local, directory / f'{index:04d}.ffprobe.json')
        input_source = result.get('input_video_url', part['video_url'])
        if input_source == media['source']['url']:
            input_source = audio_source
        videos.append(verify_clip(data, result.get('input_media', part['media']),
                                  input_source=input_source, output_source=local))
        inputs.append(local)
    fields = ('codec_name', 'profile', 'pix_fmt', 'width', 'height', 'time_base',
              'sample_aspect_ratio', 'color_space', 'color_transfer', 'color_primaries')
    if any(any(video.get(k) != videos[0].get(k) for k in fields) for video in videos[1:]):
        raise ValueError('片段编码参数不一致，不能直接 FFmpeg copy 合并；核对后统一编码或使用云端合并')
    needed = sum(path.stat().st_size for path in inputs)
    if shutil.disk_usage(directory).free < needed + 64 * 1024 * 1024:
        raise ValueError('磁盘空间不足以保存合并文件；释放空间或使用云端合并')
    # Use generated simple names, so ffconcat escaping does not depend on workspace names.
    playlist = directory / 'concat.txt'
    playlist.write_text(''.join(f"file '{path.name}'\nduration {float(video['duration']):.9f}\n"
                                for path, video in zip(inputs, videos)))
    partial = directory / 'result.partial.mp4'
    command = ['ffmpeg', '-v', 'error', '-nostdin', '-y', '-f', 'concat', '-safe', '1',
               '-i', playlist.name]
    command.extend(['-i', str(audio_source), '-map', '0:v:0', '-map', '1:a:0',
                    '-c', 'copy', '-movflags', '+faststart', partial.name])
    save_json(directory / 'merge.input.json', {'argv': command, 'cwd': str(directory)})
    progress('ffmpeg_merge', parts_total=len(inputs), input_bytes=needed)
    started = time.monotonic()
    try:
        with (directory / 'merge.stderr.log').open('w') as log:
            result = subprocess.run(command, cwd=directory, stderr=log, stdout=subprocess.DEVNULL, timeout=300)
        if result.returncode:
            raise ValueError('FFmpeg 合并失败，查看 merge.stderr.log；保留已完成的云端任务')
        progress('validate_output', parts_total=len(inputs))
        data = ffprobe(partial, directory / 'final.ffprobe.json')
        verify_clip(data, media, input_source=audio_source, output_source=partial)
        if not any(s.get('codec_type') == 'audio' for s in data['streams']):
            raise ValueError('合并结果缺少原片音轨')
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)
    summary = {'status': 'completed', 'output': str(target), 'output_bytes': target.stat().st_size,
               'binding': binding, 'merge_seconds': time.monotonic() - started,
               'original_seconds': original_seconds,
               'first_pass_merge_seconds': time.monotonic() - preparation_started,
               'video_reencoded': False, 'audio_source': 'original_full_track',
               'implementation_version': IMPLEMENTATION_VERSION}
    save_json(summary_path, summary)
    receipt = {'status': 'completed', 'stage': 'completed', 'output': str(target),
               'summary_file': str(summary_path), 'implementation_version': IMPLEMENTATION_VERSION}
    save_json(progress_path, receipt)
    return receipt


def merge_receipt(work):
    directory = work / 'erasure-merge'
    summary_path = directory / 'summary.json'
    summary = read_result(summary_path)
    target = directory / 'result.mp4'
    if summary.get('status') == 'completed' and target.is_file() and target.stat().st_size == summary.get('output_bytes'):
        return {'status': 'completed', 'stage': 'completed', 'output': str(target),
                'summary_file': str(summary_path), 'recovered_receipt': True,
                'implementation_version': summary.get('implementation_version', IMPLEMENTATION_VERSION)}
    progress_path = directory / 'progress.json'
    current = read_result(progress_path)
    if current:
        return {**current, 'status': current.get('status', 'waiting'), 'progress_file': str(progress_path),
                'recovered_receipt': True}
    return {'status': 'error', 'code': 'merge_receipt_missing', 'progress_file': str(progress_path),
            'next_action': '检查擦除是否全部完成；合并尚未开始时重新运行 merge。',
            'implementation_version': IMPLEMENTATION_VERSION}


def waiting_start_progress(work):
    # The writer saves progress atomically. This read must leave diagnostics to the writer.
    try:
        state = json.loads((work / 'erasure-start.json').read_bytes())
    except (OSError, ValueError):
        return {}
    if not isinstance(state, dict) or state.get('status') != 'waiting':
        return {}
    stage = state.get('stage')
    if not isinstance(stage, str) or not stage:
        return {}
    progress = {'stage': stage}
    if stage == 'review':
        review = first_pass_review_progress(work / 'erasure-review')
        if review is not None:
            progress['review_progress'] = review
    return progress


def run_erasure_worker(work, media, wait_seconds, refresh, queue_dir):
    poll_rounds = 0
    while True:
        next_round_at = time.monotonic() + 5
        receipt = start_erasure(work, media, wait_seconds, refresh, queue_dir)
        poll_rounds += 1
        if (receipt['status'] != 'waiting' or receipt.get('code') == RTF_TIMEOUT
                or receipt.get('stage') not in ('erase', 'review', 'repair', 'repair_compare')):
            return {**receipt, 'poll_rounds': poll_rounds}
        refresh = False
        remaining = next_round_at - time.monotonic()
        if remaining > 0:
            time.sleep(remaining)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('start', 'erase', 'merge'))
    parser.add_argument('--work-dir', type=Path, required=True)
    parser.add_argument('--targets', type=Path)
    parser.add_argument('--queue-dir', type=Path, help='Share this queue directory across videos to enforce a combined limit of 10 erasure tasks')
    parser.add_argument('--wait-seconds', type=int, help='Polling seconds per stage (start: 600, erase: 50)')
    parser.add_argument('--receipt-only', action='store_true', help='Read the last saved status')
    parser.add_argument('--run-id', help='Identify this background start for wait_erasure.py')
    parser.add_argument('--refresh-results', action='store_true', help='Query the original erasure tasks to refresh expired result URLs')
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__, args.stage)
    wait_seconds = args.wait_seconds if args.wait_seconds is not None else (600 if args.stage == 'start' else 50)
    if wait_seconds < 0 or (args.stage == 'erase' and not args.receipt_only and args.targets is None):
        parser.error('擦除须提供 --targets；等待秒数须为非负数')
    work = args.work_dir.resolve()
    lock_path = work / '.erasure-workflow.lock'
    run_receipt = None
    with ExitStack() as resources:
        try:
            lock = resources.enter_context(lock_path.open('a'))
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                receipt = {'status': 'waiting', 'code': 'in_progress'}
                if args.stage == 'start' and args.receipt_only:
                    receipt.update(waiting_start_progress(work))
                print(json.dumps(receipt), flush=True)
                return 0
            if args.receipt_only:
                if args.stage == 'start':
                    status_file = work / 'erasure-start.json'
                    receipt = read_result(status_file) or {
                        'status': 'waiting', 'stage': 'agent_decisions', 'next_action': '先完成 Agent 擦留判断，再运行 start。'}
                    if receipt.get('status') == 'waiting' and receipt.get('stage') == 'review':
                        receipt.update(waiting_start_progress(work))
                elif args.stage == 'merge':
                    receipt = merge_receipt(work)
                else:
                    status_file = work / 'erasure-parts/status.json'
                    summary = read_result(status_file)
                    if summary:
                        receipt = erasure_receipt(status_file, summary) | {'recovered_receipt': True}
                    else:
                        receipt = {'status': 'error', 'code': 'erasure_receipt_missing',
                                   'status_file': str(status_file),
                                   'next_action': '检查各片提交记录；恢复原 TaskId 或确认未受理后再续跑。',
                                   'implementation_version': IMPLEMENTATION_VERSION}
            else:
                if args.stage == 'start':
                    run_receipt = begin_run_receipt(lock_path, args.run_id)
                media = read_result(work / 'media/media.json')
                if not media.get('audio') or media.get('has_audio') is False:
                    raise ValueError('没有有效音轨，退出视频翻译')
                if args.stage == 'start':
                    run = run_erasure_worker if args.run_id and wait_seconds else start_erasure
                    receipt = run(work, media, wait_seconds, args.refresh_results, args.queue_dir)
                elif args.stage == 'erase':
                    receipt = erase(work, media, read_targets(work, media, args.targets), wait_seconds,
                                    args.refresh_results, args.queue_dir)
                else:
                    receipt = merge(work, media)
        except ReviewError as error:
            receipt = {'status': 'error', 'issue': error.issue}
        except (OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.TimeoutExpired) as error:
            receipt = {'status': 'error', 'code': 'erasure_workflow_failed', 'message': str(error),
                       'next_action': '核对本次输入和步骤记录；已有 TaskId 仅续查。'}
        if run_receipt is not None:
            receipt = finish_run_receipt(run_receipt, receipt, args.run_id)
    if args.stage == 'merge' and not args.receipt_only and receipt['status'] == 'error':
        try:
            progress_path = work / 'erasure-merge/progress.json'
            progress_path.parent.mkdir(exist_ok=True)
            current = read_result(progress_path)
            save_json(progress_path, {**current, 'status': 'error', 'updated_at': time.time(),
                                      'implementation_version': IMPLEMENTATION_VERSION,
                                      'error': receipt})
        except (OSError, ValueError, StateError):
            pass
    print(json.dumps(receipt, ensure_ascii=False), flush=True)
    return int(receipt['status'] == 'error')


if __name__ == '__main__':
    raise SystemExit(main())
