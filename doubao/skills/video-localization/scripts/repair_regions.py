#!/usr/bin/env python3
"""Inpaint reviewed flat-background residuals and render boundary comparisons."""
import argparse
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import subprocess
import sys

from ffmpeg_compat import passthrough_args


def ffmpeg_logs(output):
    return {role: str(path.resolve()) for role in ('decode', 'encode')
            if (path := output / f'{role}.stderr.log').is_file()}


def probe(video):
    result = subprocess.run([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams',
        '-show_frames', '-show_entries',
        'stream=width,height,pix_fmt,r_frame_rate,time_base,sample_aspect_ratio,color_transfer:stream_side_data:frame=best_effort_timestamp_time',
        '-of', 'json', str(video),
    ], check=True, capture_output=True, text=True)
    info = json.loads(result.stdout)
    stream = info['streams'][0]
    if stream.get('pix_fmt') not in {
        'yuv420p', 'yuv422p', 'yuv444p', 'yuv440p',
        'yuvj420p', 'yuvj422p', 'yuvj444p', 'yuvj440p',
        'nv12', 'nv21', 'rgb24', 'bgr24', 'bgr0', 'rgb0', '0rgb', '0bgr', 'gray',
    }:
        raise ValueError('仅支持常见 8 位无透明通道像素格式，避免全片降位深或丢失透明度')
    rate = Fraction(stream['r_frame_rate'])
    times = [float(f['best_effort_timestamp_time']) for f in info['frames']]
    tolerance = max(float(Fraction(stream['time_base'])), 1e-6) * 1.1
    if rate <= 0 or not times or any(abs(t - i / float(rate)) > tolerance for i, t in enumerate(times)):
        raise ValueError('仅支持从零开始的恒定帧率视频；不自动转换可变帧率或时间偏移')
    if stream.get('color_transfer') in ('smpte2084', 'arib-std-b67'):
        raise ValueError('不支持 HDR 视频的局部修复')
    if any(s.get('rotation', 0) for s in stream.get('side_data_list', [])):
        raise ValueError('不支持带旋转元数据的视频，请沿用已有画面')
    return stream, rate, times


def number(value):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError('坐标和时间必须是有限数值')
    return value


def validate_targets(data, width, height, times, rate):
    if not isinstance(data, list) or not data:
        raise ValueError('targets 必须为非空数组')
    targets, issues, seen = [], [], set()
    duration = len(times) / float(rate)
    for item in data:
        identity = item.get('id') if isinstance(item, dict) else None
        try:
            if not isinstance(item, dict) or set(item) - {'id', 'start', 'end', 'bbox', 'background'}:
                raise ValueError('目标字段不支持')
            if not isinstance(identity, str) or not identity or identity in seen:
                raise ValueError('id 必须为唯一非空字符串')
            seen.add(identity)
            if item.get('background') != 'flat':
                raise ValueError('仅接受执行者已确认 background=flat 的平坦背景残留')
            start, end = number(item['start']), number(item['end'])
            if not 0 <= start < end <= duration + 1e-6:
                raise ValueError('时间须满足 0 <= start < end <= 视频时长')
            box = item['bbox']
            if not isinstance(box, list) or len(box) != 4:
                raise ValueError('bbox 须为 [left, top, right, bottom]')
            if any(number(v) != int(v) for v in box):
                raise ValueError('bbox 须为整数像素')
            left, top, right, bottom = map(int, box)
            if not 0 < left < right < width or not 0 < top < bottom < height:
                raise ValueError('区域须在画面内并保留四周采样背景，不支持贴边区域')
            frames = [i for i, t in enumerate(times) if start <= t < end]
            if not frames:
                raise ValueError('时间区间未覆盖任何视频帧')
            targets.append({**item, 'bbox': [left, top, right, bottom], 'frames': frames})
        except (ValueError, KeyError, TypeError, OverflowError) as e:
            issues.append({'id': identity, 'reason': 'invalid_target', 'detail': str(e)})
    return targets, issues


def inpaint_frame(frame, active, cv2, np):
    # One union mask avoids order-dependent repairs where targets overlap.
    mask = np.zeros(frame.shape[:2], dtype=np.uint8)
    for target in active:
        left, top, right, bottom = target['bbox']
        mask[top:bottom, left:right] = 255
    try:
        repaired = cv2.inpaint(frame, mask, 3, cv2.INPAINT_TELEA)
    except cv2.error as e:
        raise ValueError(f"局部修复失败，targets={[t['id'] for t in active]}") from e
    result = frame.copy()
    result[mask != 0] = repaired[mask != 0]
    return result


def process(video, output, stream, rate, times, targets, cv2, np):
    width, height = stream['width'], stream['height']
    by_frame, previews = {}, {}
    for target in targets:
        for index in target['frames']:
            by_frame.setdefault(index, []).append(target)
        first, last = target['frames'][0], target['frames'][-1]
        target['preview_frames'] = sorted(set([max(0, first-1), first, (first+last)//2,
                                               last, min(len(times)-1, last+1)]))
        for index in target['preview_frames']:
            previews.setdefault(index, []).append(target['id'])
    sar = stream.get('sample_aspect_ratio', '1:1')
    sar = '1/1' if sar in ('N/A', '0:1') else sar.replace(':', '/')
    with (output / 'decode.stderr.log').open('wb') as decode_log, (output / 'encode.stderr.log').open('wb') as encode_log:
        os.fchmod(decode_log.fileno(), 0o600)
        os.fchmod(encode_log.fileno(), 0o600)
        decoder = subprocess.Popen([
            'ffmpeg', '-v', 'error', '-nostdin', '-noautorotate', '-i', str(video),
            '-map', '0:v:0', '-an', *passthrough_args(), '-pix_fmt', 'rgb24',
            '-f', 'rawvideo', 'pipe:1',
        ], stdout=subprocess.PIPE, stderr=decode_log)
        encoder = None
        try:
            encoder = subprocess.Popen([
                'ffmpeg', '-v', 'error', '-nostdin', '-y', '-f', 'rawvideo',
                '-pixel_format', 'rgb24', '-video_size', f'{width}x{height}',
                '-framerate', str(rate), '-i', 'pipe:0', '-an',
                '-vf', f'setsar={sar}',
                '-c:v', 'ffv1', '-level', '3', '-pix_fmt', 'bgr0', str(output / 'candidate.mkv'),
            ], stdin=subprocess.PIPE, stderr=encode_log)
            for index in range(len(times)):
                size = width * height * 3
                raw = decoder.stdout.read(size)
                if len(raw) != size:
                    raise ValueError(f'视频解码提前结束，frame={index}')
                frame = np.frombuffer(raw, np.uint8).reshape(height, width, 3)
                fixed = inpaint_frame(frame, by_frame[index], cv2, np) if index in by_frame else frame
                encoder.stdin.write(fixed.tobytes())
                if index in previews:
                    cv2.imwrite(str(output / f'before-{index}.png'), cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
                    cv2.imwrite(str(output / f'after-{index}.png'), cv2.cvtColor(fixed, cv2.COLOR_RGB2BGR))
            if decoder.stdout.read(1):
                raise ValueError('实际视频帧数与探测结果不符')
            encoder.stdin.close()
            if decoder.wait() != 0 or encoder.wait() != 0:
                raise ValueError('视频解码或无损编码失败')
        finally:
            decoder.stdout.close()
            for process in [decoder, encoder]:
                if process is not None:
                    if process.stdin and not process.stdin.closed:
                        try:
                            process.stdin.close()
                        except BrokenPipeError:
                            pass
                    if process.poll() is None:
                        process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
    return previews


def comparisons(output, targets, times):
    from PIL import Image, ImageDraw
    for index, target in enumerate(targets):
        rows = target['preview_frames']
        left, top, right, bottom = target['bbox']
        with Image.open(output / f'before-{rows[0]}.png') as image:
            width, height = image.size
        # Include surrounding context; keep a readable close-up without enlarging.
        box = (max(0, left-32), max(0, top-32), min(width, right+32), min(height, bottom+32))
        w, h = box[2]-box[0], box[3]-box[1]
        scale = min(1, 640 / w)
        w, h = max(1, round(w*scale)), max(1, round(h*scale))
        board = Image.new('RGB', (w*2, (h+24)*len(rows)), '#191919')
        draw = ImageDraw.Draw(board)
        for row, frame_index in enumerate(rows):
            for side, label in enumerate(['before', 'after']):
                with Image.open(output / f'{label}-{frame_index}.png') as image:
                    board.paste(image.crop(box).resize((w, h)), (side*w, row*(h+24)))
            draw.text((4, row*(h+24)+h+4), f'{times[frame_index]:.6f}s | before / after', fill='white')
        name = f'comparison-{index+1:03}.png'
        board.save(output / name)
        target['comparison'] = name
    for path in output.glob('before-*.png'):
        path.unlink()
    for path in output.glob('after-*.png'):
        path.unlink()


def run(video, targets_path, output):
    summary = {'status': 'needs_review', 'issues': [], 'targets': []}
    # Own a fresh output directory so failed reruns never expose stale candidates.
    output.mkdir(parents=True, exist_ok=False)
    try:
        import cv2
        import numpy as np
        stream, rate, times = probe(video)
        targets, issues = validate_targets(json.loads(targets_path.read_text()), stream['width'], stream['height'], times, rate)
        summary['issues'] = issues
        if issues:
            return summary
        process(video, output, stream, rate, times, targets, cv2, np)
        comparisons(output, targets, times)
        candidate = output / 'candidate.mkv'
        checked_stream, checked_rate, checked_times = probe(candidate)
        if (len(checked_times) != len(times) or checked_rate != rate
                or any(checked_stream[k] != stream[k] for k in ['width', 'height'])):
            raise ValueError('输出尺寸、帧数或帧率与输入不符')
        summary.update(status='rendered_needs_review', candidate=str(candidate.resolve()),
                       frame_count=len(times), frame_rate=str(rate), audio='none')
        summary['targets'] = [{
            'id': t['id'], 'status': 'needs_visual_review',
            'comparison': str((output/t['comparison']).resolve()),
            'preview_times': [times[i] for i in t['preview_frames']],
        } for t in targets]
    except (ImportError, ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, IndexError) as e:
        (output / 'candidate.mkv').unlink(missing_ok=True)
        summary['issues'] = [{'id': None, 'reason': 'input_or_render_error', 'detail': str(e)}]
    finally:
        if logs := ffmpeg_logs(output):
            summary['logs'] = logs
        (output / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--video', required=True, type=Path)
    parser.add_argument('--targets', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        summary = run(args.video.resolve(), args.targets.resolve(), args.output.resolve())
    except OSError as e:
        summary = {'status': 'needs_review', 'issues': [{'id': None, 'reason': 'output_error', 'detail': str(e)}]}
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if summary['status'] == 'rendered_needs_review' else 2


if __name__ == '__main__':
    sys.exit(main())
