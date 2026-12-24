#!/usr/bin/env python3
"""Render previews and the localized MP4 from the completed erasure receipt."""
import argparse
from contextlib import ExitStack
import fcntl
import json
from pathlib import Path
import re
import subprocess

from ffmpeg_compat import passthrough_args
from prepare_media import digest, probe_metadata, save_json
from repair_candidates import file_identity
from review_erasure import cached_original, ReviewError
from state_io import read_json, StateError
from wait_erasure import WORKFLOWS, read_receipt, run_receipt_path


TEXT_CACHES = (
    'erasure-merge/[0-9][0-9][0-9][0-9].mp4',
    'erasure-merge/result.mp4',
    'erasure-merge/result.partial.mp4',
    'erasure-repair/erasure-merge/[0-9][0-9][0-9][0-9].mp4',
    'erasure-repair/erasure-merge/result.mp4',
    'erasure-repair/erasure-merge/result.partial.mp4',
    'erasure-repair/erasure-merge/mixed-result.mp4',
    'erasure-repair/erasure-parts/[0-9][0-9][0-9][0-9]/input.mp4',
    'erasure-repair/erasure-parts/[0-9][0-9][0-9][0-9]/input.partial.mp4',
    'erasure-repair/erasure-merge-ffmpeg/result.mp4',
    'erasure-repair-ffmpeg/result.mp4',
)
TEXT_REVIEW_IMAGES = (
    'erasure-review/review-[0-9][0-9][0-9].jpg',
    'erasure-review/review-[0-9][0-9][0-9]-split-[12].png',
    'erasure-repair-review/compare-[0-9][0-9][0-9].jpg',
    'erasure-repair-comparison/compare-[0-9][0-9][0-9].jpg',
)
ASS = 'ass=subtitle.ass:fontsdir=fonts'


def lock(resources, path):
    handle = resources.enter_context(path.open('a'))
    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)


def remove_caches(work, video, patterns):
    count, errors = 0, []
    for pattern in patterns:
        for path in work.glob(pattern):
            # Ignore links and paths reached through a linked parent directory.
            if path == video or path.resolve() != path or not path.is_file():
                continue
            try:
                path.unlink()
            except OSError as error:
                errors.append({'file': str(path), 'errno': error.errno})
            else:
                count += 1
    return count, errors


def handoff(work, resources):
    for workflow, directory in (('parallel', work), ('logo', work / 'icon-workflow'), ('text', work)):
        lock_name, receipt_name = WORKFLOWS[workflow]
        receipt_path = directory / receipt_name
        lock_path = directory / lock_name
        if receipt_path.is_file() or lock_path.is_file():
            break
    else:
        raise ValueError('缺少擦除结果回执，先按擦除流程等待完成')
    lock(resources, lock_path)
    completed_run = run_receipt_path(lock_path)
    receipt = read_receipt(completed_run, receipt_path, None)
    if receipt.get('status') != 'completed':
        raise ValueError('擦除流程未完成，当前回执不能用于合成')
    if receipt.get('review_status') == 'skipped':
        media = read_json(work / 'media/media.json', object_only=True)
        video = cached_original(media['source'], work / 'media').resolve()
    else:
        video = (directory / receipt['output']).resolve()
    if not video.is_file() or not video.stat().st_size:
        raise ValueError('擦除回执指定的画面缺失或为空')
    checksum = receipt.get('output_sha256')
    if checksum and checksum != digest(video):
        raise StateError('erasure_output_changed', video, '擦除完成后画面文件已变化，请恢复原产物')
    binding = {'receipt': str(receipt_path), 'video': file_identity(video)}
    path = work / 'delivery-video.json'
    saved = read_json(path, missing_ok=True, object_only=True)
    if saved and saved != binding:
        if (not checksum or saved.get('receipt') != str(receipt_path)
                or saved.get('video', {}).get('path') != str(video)):
            raise ValueError('已交接的擦除视频发生变化，需从新的任务目录重新交接')
    if not saved:
        probe_metadata(str(video))
    if saved != binding:
        save_json(path, binding)

    patterns = ()
    if workflow in ('text', 'parallel'):
        patterns += TEXT_CACHES
        if receipt.get('review_status') == 'clean':
            patterns += TEXT_REVIEW_IMAGES
    if workflow == 'parallel':
        lock(resources, work / WORKFLOWS['text'][0])
        patterns += ('parallel-erasure/merge/mask.nut', 'icon-workflow-parallel/restored/candidate.nut')
    elif workflow == 'logo':
        patterns += ('icon-workflow/restored/candidate.nut',)
    count, errors = remove_caches(work, video, patterns)
    result = {'status': 'completed', 'video': str(video), 'erasure_receipt': str(receipt_path),
              'removed_files': count}
    if errors:
        result['cleanup_errors'] = errors
    return video, result


def run_ffmpeg(work, args, *, log=None):
    command = ['ffmpeg', '-v', 'error', '-xerror', '-nostdin', '-y', *args]
    if log is None:
        subprocess.run(command, cwd=work, check=True)
    else:
        with log.open('w') as stderr:
            subprocess.run(command, cwd=work, stderr=stderr, check=True)


def preview(work, video, timestamps):
    previews = []
    for timestamp in timestamps:
        before = work / f'preview-before-{timestamp}.png'
        after = work / f'preview-after-{timestamp}.png'
        before.unlink(missing_ok=True)
        after.unlink(missing_ok=True)
        base = ['-ss', timestamp, '-i', str(video), '-map', '0:v:0', '-frames:v', '1']
        run_ffmpeg(work, [*base, str(before)])
        graph = f'setpts=PTS-STARTPTS+{timestamp}/TB,{ASS},setpts=PTS-STARTPTS'
        run_ffmpeg(work, [*base, '-vf', graph, str(after)])
        if any(not image.is_file() or not image.stat().st_size for image in (before, after)):
            raise ValueError(f'{timestamp} 秒未生成预览帧')
        previews.append({'time': timestamp, 'before': str(before), 'after': str(after)})
    return {'previews': previews}


def evaluate_sync_gate(work):
    """
    正式导出前核查「配音对原片」与「字幕对最终配音」的同步指标，防止全量回退或严重超窗成片直接交付
    :param work: 工作目录
    :returns: (是否阻塞正式导出, 同步核查报告字典)
    """
    project = read_json(work / 'project.json', missing_ok=True, object_only=True) or {}
    dub_subtitles = read_json(work / 'dubbing-subtitles.json', missing_ok=True, object_only=True) or {}
    dub_sync = project.get('sync_report') if isinstance(project.get('sync_report'), dict) else {}
    sub_sync = dub_subtitles.get('sync_metrics') if isinstance(dub_subtitles.get('sync_metrics'), dict) else {}

    reasons = []
    overrun_units = dub_sync.get('overrun_units') or []
    if overrun_units:
        reasons.append(f"存在 {len(overrun_units)} 个配音单元超过原声可用时间窗，需缩写译文并重生成受影响单元")
    if sub_sync.get('sync_gate') == 'needs_review':
        gate_reasons = [str(r).strip() for r in (sub_sync.get('gate_reasons') or []) if str(r).strip()]
        if gate_reasons:
            reasons.extend(gate_reasons)
        else:
            reasons.append("对白字幕同步门禁未通过（sync_gate=needs_review），请复核对齐覆盖率与偏移指标")

    report = {
        'status': 'needs_review' if reasons else 'passed',
        'dubbing_sync': dub_sync,
        'subtitle_sync': sub_sync,
        'reasons': reasons,
    }
    return bool(reasons), report


def export(work, video, audio):
    output = work / 'localized.mp4'
    partial = work / 'localized.partial.mp4'
    log = work / 'localization-export.stderr.log'
    try:
        run_ffmpeg(work, [
            '-nostats', '-stats_period', '5', '-progress', 'pipe:1', '-i', str(video), '-i', str(audio),
            '-filter_complex', f'[0:v:0]{ASS}[v]', '-map', '[v]', '-map', '1:a:0',
            *passthrough_args(), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
            '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(partial),
        ], log=log)
        if not partial.is_file() or not partial.stat().st_size:
            raise ValueError('FFmpeg 未生成非空成片')
        partial.replace(output)
    finally:
        partial.unlink(missing_ok=True)
    return {'output': str(output), 'log': str(log)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work-dir', type=Path, required=True)
    actions = parser.add_subparsers(dest='action', required=True)
    preview_parser = actions.add_parser('preview')
    preview_parser.add_argument('--time', required=True, action='append')
    export_parser = actions.add_parser('export')
    export_parser.add_argument('--audio', required=True, type=Path)
    export_parser.add_argument('--allow-degraded-sync', action='store_true',
                               help='显式放行同步降级状态（仅用于明确导出预览版并在交付说明标注偏差）')
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__, args.action)
    if args.action == 'preview' and any(not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', time) for time in args.time):
        preview_parser.error('--time 须为非负十进制秒数')

    work = args.work_dir.resolve()
    try:
        if not (work / 'subtitle.ass').is_file():
            raise ValueError('缺少 subtitle.ass，先执行字幕生成脚本')
        sync_report = None
        if args.action == 'export':
            audio = (work / args.audio).resolve()
            if not audio.is_file() or not audio.stat().st_size:
                raise ValueError('最终音轨缺失或为空')
            blocked, sync_report = evaluate_sync_gate(work)
            if blocked and not args.allow_degraded_sync:
                print(json.dumps({
                    'status': 'error',
                    'code': 'sync_check_failed',
                    'message': '正式导出同步检查未通过，请先修复配音超窗或字幕对齐后再导出；如需仅出预览版请显式传入 --allow-degraded-sync',
                    'sync_check': sync_report,
                }, ensure_ascii=False), flush=True)
                return 1
        with ExitStack() as resources:
            video, result = handoff(work, resources)
            rendered = preview(work, video, args.time) if args.action == 'preview' else export(work, video, audio)
            result.update(rendered)
            if sync_report is not None:
                result['sync_check'] = sync_report
                if args.allow_degraded_sync and sync_report['status'] != 'passed':
                    result['degraded_sync_allowed'] = True
    except BlockingIOError:
        result = {'status': 'error', 'code': 'erasure_in_progress', 'message': '擦除或导出仍在运行，请继续等待原进程'}
    except (ReviewError, StateError) as error:
        result = {'status': 'error', 'issue': error.issue}
    except subprocess.CalledProcessError:
        result = {'status': 'error', 'code': 'ffmpeg_failed',
                  'log': str(work / 'localization-export.stderr.log') if args.action == 'export' else None}
    except (OSError, ValueError, KeyError, TypeError) as error:
        result = {'status': 'error', 'code': 'localization_export_failed', 'message': str(error)}
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return 0 if result['status'] == 'completed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
