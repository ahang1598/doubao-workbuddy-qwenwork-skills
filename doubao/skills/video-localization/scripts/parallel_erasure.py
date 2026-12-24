#!/usr/bin/env python3
"""Erase text and confirmed graphic logos concurrently, then merge only logo masks."""
import argparse
from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack
import fcntl
import json
import math
from pathlib import Path
import subprocess
import time

from PIL import Image

import erase_icons as icons
from erase_plan import compile_plan, load_catalog_targets
import erase_workflow as text_workflow
import icon_workflow
from prepare_erasure import accept_decisions
from prepare_input import read_result
from prepare_media import probe_metadata, save_json
from review_erasure import download_video, probe, ReviewError
from state_io import StateError
from wait_erasure import begin_run_receipt, finish_run_receipt


def local_source(work, media):
    source = media['source']
    if source.get('path') and Path(source['path']).is_file():
        video = Path(source['path']).resolve()
    else:
        video = work / 'parallel-erasure' / 'source.mp4'
        if not video.exists():
            download_video({'video_url': source['url']}, video)
    if source.get('sha256') and icons.digest(video) != source['sha256']:
        raise ValueError('原片本地文件与素材校验值不一致')
    return video


def overlaps(media, text_targets, by_frame, times):
    plan, _ = compile_plan(media, text_targets)
    conflicts = []
    frames = sorted(by_frame)
    stamps = [times[frame] for frame in frames]
    for target in plan:
        segment = target['segment']
        first, last = bisect_left(stamps, segment['start_time']), bisect_left(stamps, segment['end_time'])
        for frame in frames[first:last]:
            stamp, entries = times[frame], by_frame[frame]
            for entry in entries:
                x, y, right, bottom = entry['crop']
                box = target['clipped_bbox']
                left, top = max(x, math.floor(box[0])), max(y, math.floor(box[1]))
                stop_x, stop_y = min(right, math.ceil(box[2])), min(bottom, math.ceil(box[3]))
                if left < stop_x and top < stop_y:
                    mask = entry['mask'].crop((left-x, top-y, stop_x-x, stop_y-y))
                    if mask.getbbox():
                        conflicts.append({'text_id': target['id'], 'time': stamp,
                                          'overlap_bbox': [left, top, stop_x, stop_y]})
                        return conflicts
    return conflicts


def write_mask(manifest_dir, output):
    manifest = icons.load_work(manifest_dir)
    inputs = {'manifest_sha256': icons.digest(manifest_dir / 'manifest.json')}
    receipt_path = output.parent / 'mask.json'
    previous = read_result(receipt_path)
    if previous:
        if (previous['input'] != inputs or not output.is_file()
                or previous['sha256'] != icons.digest(output)):
            raise ValueError('并行合并遮罩或映射已变化')
        return
    patches = {}
    for batch in manifest['batches']:
        with Image.open(manifest_dir / f"{batch['id']}-mask.png") as image:
            for entry in batch['entries']:
                patches.setdefault(entry['frame'], []).append(
                    (entry['crop'], image.crop(entry['slot']).convert('L')))
    width, height = manifest['stream']['width'], manifest['stream']['height']
    temporary = output.with_suffix('.partial.nut')
    with (output.parent / 'mask.stderr.log').open('wb') as log:
        process = subprocess.Popen([
            'ffmpeg', '-v', 'error', '-nostdin', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray',
            '-s', f'{width}x{height}', '-r', manifest['rate'], '-i', 'pipe:0',
            '-an', '-c:v', 'ffv1', str(temporary),
        ], stdin=subprocess.PIPE, stderr=log)
        try:
            for frame in range(len(manifest['times'])):
                mask = Image.new('L', (width, height), 0)
                for crop, patch in patches.get(frame, []):
                    mask.paste(patch, tuple(crop[:2]))
                process.stdin.write(mask.tobytes())
            process.stdin.close()
            if process.wait():
                raise ValueError('并行合并遮罩编码失败')
        finally:
            if not process.stdin.closed:
                process.stdin.close()
            if process.poll() is None:
                process.terminate()
            process.wait()
    temporary.replace(output)
    save_json(receipt_path, {'input': inputs, 'sha256': icons.digest(output)})


def merge(text, logo, manifest_dir, output):
    output.mkdir(parents=True, exist_ok=True)
    text_info, logo_info = probe(text, 'text'), probe(logo, 'logo')
    if (any(text_info[k] != logo_info[k] for k in ('width', 'height'))
            or abs(text_info['duration']-logo_info['duration']) > .1):
        raise ValueError('两路擦除结果的尺寸或时长不匹配')
    manifest = icons.load_work(manifest_dir)
    approved = read_result(manifest_dir.parent / 'prepared-binding.json')
    if approved.get('manifest_sha256') != icons.digest(manifest_dir / 'manifest.json'):
        raise ValueError('Logo 拼图映射缺少有效的验收绑定或已被修改')
    if any(logo_info[k] != manifest['stream'][k] for k in ('width', 'height')):
        raise ValueError('Logo 结果与实际遮罩尺寸不匹配')
    inputs = {'text_sha256': icons.digest(text), 'logo_sha256': icons.digest(logo),
              'manifest_sha256': icons.digest(manifest_dir / 'manifest.json')}
    target, path = output / 'result.mp4', output / 'summary.json'
    previous = read_result(path)
    if previous:
        if (previous['input'] != inputs or not target.is_file()
                or icons.digest(target) != previous['output_sha256']):
            raise ValueError('并行合并的输入或输出已变化')
        return previous
    mask = output / 'mask.nut'
    write_mask(manifest_dir, mask)
    # The secondary stream ends at the original timeline. Never freeze its last patch over a longer text result.
    graph = ('[0:v]setpts=PTS-STARTPTS,format=rgb24[base];'
             '[1:v]setpts=PTS-STARTPTS,format=rgba[logo];'
             '[2:v]setpts=PTS-STARTPTS,format=gray[mask];'
             '[logo][mask]alphamerge[patch];'
             '[base][patch]overlay=eof_action=pass:repeatlast=0:shortest=0:format=rgb[v]')
    (output / 'merge.ffgraph').write_text(graph, encoding='utf-8')
    temporary = output / 'result.partial.mp4'
    with (output / 'merge.stderr.log').open('wb') as log:
        command = ['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', str(text), '-i', str(logo),
                   '-i', str(mask), '-filter_complex', graph, '-map', '[v]', '-map', '0:a?',
                   '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                   '-c:a', 'copy', '-movflags', '+faststart', str(temporary)]
        if subprocess.run(command, stdout=subprocess.DEVNULL, stderr=log).returncode:
            raise ValueError('并行结果合并失败，查看 merge.stderr.log 后续跑')
    info = probe(temporary, 'merged')
    if (any(info[k] != text_info[k] for k in ('width', 'height'))
            or abs(info['duration']-text_info['duration']) > .1
            or probe_metadata(str(text))['audio'] != probe_metadata(str(temporary))['audio']):
        raise ValueError('合并后尺寸、时长或音轨不匹配')
    temporary.replace(target)
    result = {'status': 'completed', 'output': str(target), 'input': inputs,
              'output_sha256': icons.digest(target)}
    save_json(path, result)
    return result


def locked_call(lock_path, function):
    with lock_path.open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {'status': 'waiting', 'code': 'in_progress'}
        return function()


def start(work, wait_seconds, queue_dir=None, refresh=False):
    directory = work / 'parallel-erasure'
    directory.mkdir(exist_ok=True)
    state_path = directory / 'status.json'
    state = read_result(state_path)
    try:
        media = read_result(work / 'media/media.json')
        if not media.get('audio') or media.get('has_audio') is False:
            raise ValueError('没有有效音轨，退出视频翻译')
        decisions = accept_decisions(work, media)
        if decisions['status'] != 'completed':
            return {'status': decisions['status'], 'stage': 'agent_decisions', 'decisions': decisions}
        source = local_source(work, media)
        plan = work / 'icon-plan.json'
        targets = load_catalog_targets(work, media)
        stream, rate, times = icons.probe(source)
        if (any(stream[k] != media['video'][k] for k in ('width', 'height'))
                or abs(times[-1]+1/float(rate)-media['duration']) > .1):
            raise ValueError('本地原片与识别素材的尺寸或时长不匹配')
        by_frame = icons.targets(plan, stream['width'], stream['height'], times, rate)
        expected = {'source_sha256': icons.digest(source), 'media': media,
                    'text_targets': targets, 'icons': icon_workflow.binding(source, plan, None),
                    'queue_dir': str(queue_dir) if queue_dir else None, 'version': 1}
        previous = read_result(directory / 'binding.json')
        if previous and previous != expected:
            raise ValueError('并行擦除输入已变化，请使用新工作目录')
        if not previous:
            save_json(directory / 'binding.json', expected)
        if state.get('status') == 'completed':
            if icons.digest(Path(state['output'])) != state['output_sha256']:
                raise ValueError('已完成的并行输出已变化')
            return state
        for field in ('code', 'detail', 'issue', 'error_type', 'conflicts', 'next_action'):
            state.pop(field, None)
        conflicts = overlaps(media, targets, by_frame, times)
        if conflicts:
            state.update(status='needs_review', stage='overlap', conflicts=conflicts,
                         next_action='Text 范围与 Logo 白色遮罩重叠；修正重复目标归属后用新目录执行。')
            save_json(state_path, state)
            return state
        state.update(status='waiting', stage='parallel')
        save_json(state_path, state)
        logo_work = work / 'icon-workflow-parallel'
        logo_work.mkdir(exist_ok=True)
        def run_text():
            if not targets:
                return {'status': 'completed', 'output': str(source), 'review_status': 'skipped',
                        'classification_unresolved': decisions.get('uncertain', [])}
            return locked_call(work / '.erasure-workflow.lock',
                lambda: text_workflow.start_erasure(work, media, wait_seconds, refresh, queue_dir))
        functions = {
            'text': run_text,
            'logo': lambda: locked_call(logo_work / '.icon-workflow.lock',
                lambda: icon_workflow.start(source, plan, logo_work, wait_seconds, export_result=False)),
        }
        branches = state.setdefault('branches', {})
        for saved in branches.values():
            if saved.get('status') == 'completed':
                if icons.digest(Path(saved['output'])) != saved['output_sha256']:
                    raise ValueError('已完成分支的输出被修改')
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = {}
            for name, function in functions.items():
                saved = branches.get(name, {})
                if saved.get('status') != 'completed':
                    futures[executor.submit(function)] = name
            for future in as_completed(futures):
                name = futures[future]
                try:
                    result = future.result()
                    if result['status'] == 'completed':
                        result = {**result, 'output_sha256': icons.digest(Path(result['output']))}
                    branches[name] = result
                except Exception as error:
                    branches[name] = {'status': 'error', 'error_type': type(error).__name__}
                save_json(state_path, state)
        statuses = {branch['status'] for branch in branches.values()}
        if statuses != {'completed'}:
            state['status'] = ('error' if 'error' in statuses else 'needs_review'
                               if 'needs_review' in statuses else 'waiting')
            save_json(state_path, state)
            return state
        state.update(stage='merge')
        save_json(state_path, state)
        merged = merge(Path(branches['text']['output']), Path(branches['logo']['output']),
                       Path(branches['logo']['batches_dir']), directory / 'merge')
        text_review = branches['text'].get('review_status', 'clean')
        state.update(merged, stage='completed', review_status='clean' if text_review == 'skipped' else text_review,
                     unresolved=branches['text'].get('unresolved', []),
                     classification_unresolved=branches['text'].get('classification_unresolved', []))
    except StateError as error:
        state.update(status='error', issue=error.issue)
    except ReviewError as error:
        state.update(status='error', issue=error.issue)
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as error:
        state.update(status='error', code='parallel_erasure_failed', error_type=type(error).__name__)
        if isinstance(error, ValueError) and not isinstance(error, json.JSONDecodeError):
            state['detail'] = str(error)
    save_json(state_path, state)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('start',))
    parser.add_argument('--work-dir', type=Path, required=True)
    parser.add_argument('--queue-dir', type=Path)
    parser.add_argument('--wait-seconds', type=int, default=600)
    parser.add_argument('--refresh-results', action='store_true')
    parser.add_argument('--receipt-only', action='store_true')
    parser.add_argument('--run-id', help='Identify this background start for wait_erasure.py')
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__, args.stage)
    if args.wait_seconds < 0:
        parser.error('等待秒数须非负')
    work = args.work_dir.resolve()
    lock_path = work / '.parallel-erasure.lock'
    run_receipt = None
    with ExitStack() as resources:
        try:
            if args.receipt_only:
                result = read_result(work / 'parallel-erasure/status.json') or {'status': 'waiting', 'stage': 'not_started'}
            else:
                lock = resources.enter_context(lock_path.open('a'))
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                run_receipt = begin_run_receipt(lock_path, args.run_id)
                result = start(work, args.wait_seconds, args.queue_dir.resolve() if args.queue_dir else None,
                               args.refresh_results)
        except BlockingIOError:
            result = {'status': 'waiting', 'code': 'in_progress'}
        except StateError as error:
            result = {'status': 'error', 'issue': error.issue}
        except (OSError, ValueError) as error:
            result = {'status': 'error', 'error_type': type(error).__name__}
        if run_receipt is not None:
            result = finish_run_receipt(run_receipt, result, args.run_id)
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return 2 if result['status'] in ('error', 'needs_review') else 0


if __name__ == '__main__':
    raise SystemExit(main())
