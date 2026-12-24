#!/usr/bin/env python3
"""Prepare masked frame montages, submit serial erasures, and restore losslessly."""
import argparse
from contextlib import contextmanager
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request

from PIL import Image

from ffmpeg_compat import passthrough_args
from repair_regions import ffmpeg_logs, number, probe

LIMIT = 10_000_000


def digest(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def save_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2))
    temporary.replace(path)


@contextmanager
def decoded(video, width, height, count, output):
    with (output / 'decode.stderr.log').open('wb') as log:
        os.fchmod(log.fileno(), 0o600)
        process = subprocess.Popen([
            'ffmpeg', '-v', 'error', '-nostdin', '-noautorotate', '-i', str(video),
            '-map', '0:v:0', '-an', *passthrough_args(),
            '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1',
        ], stdout=subprocess.PIPE, stderr=log)
        def frames():
            for index in range(count):
                raw = process.stdout.read(width * height * 3)
                if len(raw) != width * height * 3:
                    raise ValueError(f'视频解码提前结束，frame={index}')
                yield index, Image.frombytes('RGB', (width, height), raw)
            if process.stdout.read(1) or process.wait() != 0:
                raise ValueError('视频解码失败或实际帧数与探测不符')
        try:
            yield frames()
        finally:
            process.stdout.close()
            if process.poll() is None:
                process.terminate()
            process.wait()


def mask_image(path, size):
    with Image.open(path) as image:
        if image.format != 'PNG' or image.size != size or image.mode not in ('1', 'L', 'RGB'):
            raise ValueError(f'遮罩须与裁图同尺寸且为无透明通道黑白图：{path.name}')
        if image.mode == 'RGB' and image.getchannel('R').tobytes() != image.getchannel('G').tobytes():
            raise ValueError('遮罩不能有彩色像素')
        if image.mode == 'RGB' and image.getchannel('R').tobytes() != image.getchannel('B').tobytes():
            raise ValueError('遮罩不能有彩色像素')
        result = image.convert('L')
        colors = result.getcolors(3)
        if colors is None or {value for _, value in colors} - {0, 255} or result.getextrema()[1] != 255:
            raise ValueError('遮罩须仅含 0/255 且有非空白色区域')
        return result


def targets(plan, width, height, times, rate):
    data = json.loads(plan.read_text())
    if not isinstance(data, list) or not data:
        raise ValueError('计划须为非空数组')
    by_frame = {}
    for item in data:
        if not isinstance(item, dict) or set(item) != {'start', 'end', 'crop', 'mask'}:
            raise ValueError('每项须包含且仅包含 start/end/crop/mask')
        start, end = number(item['start']), number(item['end'])
        if not 0 <= start < end <= len(times) / float(rate) + 1e-6:
            raise ValueError('时间须满足 0 <= start < end <= 视频时长')
        box = item['crop']
        if not isinstance(box, list) or len(box) != 4 or any(number(v) != int(v) for v in box):
            raise ValueError('crop 须为四个整数像素坐标')
        box = list(map(int, box))
        left, top, right, bottom = box
        if not 0 <= left < right <= width or not 0 <= top < bottom <= height:
            raise ValueError('crop 超出画面或为空')
        if right-left > 2560 or bottom-top > 1440:
            raise ValueError('单格裁图超过接口尺寸限制，须缩小裁图区域')
        mask = mask_image((plan.parent / item['mask']).resolve(), (right-left, bottom-top))
        selected = [i for i, t in enumerate(times) if start <= t < end]
        if not selected:
            raise ValueError('时间区间没有覆盖任何帧')
        for index in selected:
            entries = by_frame.setdefault(index, [])
            for entry in entries:
                a, b, c, d = entry['crop']
                if max(a, left) < min(c, right) and max(b, top) < min(d, bottom):
                    raise ValueError(f'同帧裁图区域重叠，须合并遮罩：frame={index}')
            entries.append({'crop': box, 'mask': mask})
    return by_frame


def batch_layout(count, tile_w, tile_h):
    layouts = [(c, (count+c-1)//c) for c in range(1, min(count, 2560//tile_w)+1)]
    layouts = [(c, r) for c, r in layouts if r*tile_h <= 1440]
    return min(layouts, key=lambda cr: (cr[0]*cr[1], -cr[0])) if layouts else None


def write_batch(work, pending, batches):
    # Split without scaling whenever either PNG exceeds the service limits.
    tile_w = max(entry[1].width for entry in pending)
    tile_h = max(entry[1].height for entry in pending)
    layout = batch_layout(len(pending), tile_w, tile_h)
    if layout is None:
        if len(pending) == 1:
            raise ValueError('单格裁图无法满足接口尺寸限制')
        middle = len(pending)//2
        write_batch(work, pending[:middle], batches)
        write_batch(work, pending[middle:], batches)
        return
    columns, rows = layout
    size = (max(10, columns*tile_w), max(10, rows*tile_h))
    montage, mask = Image.new('RGB', size), Image.new('L', size)
    entries = []
    for slot, (entry, crop, local_mask) in enumerate(pending):
        x, y = slot % columns * tile_w, slot // columns * tile_h
        montage.paste(crop, (x, y))
        mask.paste(local_mask, (x, y))
        entries.append({**entry, 'slot': [x, y, x+crop.width, y+crop.height]})
    name = f'batch-{len(batches)+1:05}'
    image_path, mask_path = work / f'{name}.png', work / f'{name}-mask.png'
    montage.save(image_path)
    mask.save(mask_path)
    if max(image_path.stat().st_size, mask_path.stat().st_size) > LIMIT:
        image_path.unlink()
        mask_path.unlink()
        if len(pending) == 1:
            raise ValueError('单格 PNG 超过 10 MB，须缩小裁图区域')
        middle = len(pending)//2
        write_batch(work, pending[:middle], batches)
        write_batch(work, pending[middle:], batches)
        return
    batches.append({'id': name, 'size': list(size), 'entries': entries,
                    'image_sha256': digest(image_path), 'mask_sha256': digest(mask_path)})


def prepare(video, plan, work, reuse=None):
    stream, rate, times = probe(video)
    by_frame = targets(plan, stream['width'], stream['height'], times, rate)
    source_hash = digest(video)
    work.mkdir(parents=True, exist_ok=False)
    batches, pending = [], []
    tile_w = tile_h = 0
    with decoded(video, stream['width'], stream['height'], len(times), work) as frames:
        for index, frame in frames:
            for target in by_frame.get(index, []):
                entry = {'frame': index, 'time': times[index], 'crop': target['crop']}
                crop = frame.crop(target['crop'])
                next_w, next_h = max(tile_w, crop.width), max(tile_h, crop.height)
                if pending and batch_layout(len(pending)+1, next_w, next_h) is None:
                    write_batch(work, pending, batches)
                    pending = []
                    next_w, next_h = crop.size
                pending.append((entry, crop, target['mask']))
                tile_w, tile_h = next_w, next_h
    if pending:
        write_batch(work, pending, batches)
    if reuse is not None:
        previous = load_work(reuse)
        matches = {(b['image_sha256'], b['mask_sha256']): b for b in previous['batches']}
        for batch in batches:
            old = matches.get((batch['image_sha256'], batch['mask_sha256']))
            if old is None:
                continue
            for suffix in ('-response.json', '-result.png'):
                source = reuse / (old['id']+suffix)
                if source.exists():
                    if suffix == '-result.png':
                        result_image(source, batch['size'])
                    shutil.copyfile(source, work / (batch['id']+suffix))
    manifest = {'video': str(video), 'source_sha256': source_hash, 'stream': stream,
                'rate': str(rate), 'times': times, 'batches': batches}
    save_json(work / 'manifest.json', manifest)
    return {'status': 'prepared_needs_review', 'batches': len(batches), 'work': str(work)}


def load_work(work):
    manifest = json.loads((work / 'manifest.json').read_text())
    for batch in manifest['batches']:
        for suffix, key in [('.png', 'image_sha256'), ('-mask.png', 'mask_sha256')]:
            if digest(work / (batch['id']+suffix)) != batch[key]:
                raise ValueError('拼图或遮罩已变化，请以新目录重新 prepare')
    return manifest


def result_image(path, size):
    with Image.open(path) as image:
        if image.size != tuple(size) or image.mode not in ('RGB', 'L'):
            raise ValueError(f'返回图片尺寸或色彩格式不符：{path.name}')
        image.load()
        return image.convert('RGB')


def submit(work, first):
    manifest = load_work(work)
    batches = []
    for batch in manifest['batches']:
        result = work / f"{batch['id']}-result.png"
        if result.exists():
            result_image(result, batch['size'])
        else:
            batches.append(batch)
    if first:
        batches = batches[:1]
    for batch in batches:
        name = batch['id']
        result = work / f'{name}-result.png'
        response = work / f'{name}-response.json'
        if result.exists():
            result_image(result, batch['size'])
            continue
        if not response.exists():
            # No automatic request retries: an ambiguous failure may have been billed.
            call = subprocess.run([
                'mediakit-cli', 'image', 'erase-image', '--image-url', str(work / f'{name}.png'),
                '--mask-url', str(work / f'{name}-mask.png'), '--tool-version', 'standard',
                '--standard-scene', 'selected_area_erase', '--output-format', 'png',
            ], capture_output=True, text=True)
            if call.returncode:
                raise ValueError(f'{name} CLI 调用失败（退出码 {call.returncode}）；核查限流、鉴权或任务状态后再重试')
            # Persist even an unexpected response before parsing; never resubmit
            # a successful request just because parsing or downloading failed.
            temporary = response.with_suffix('.tmp')
            temporary.write_text(call.stdout)
            temporary.replace(response)
        payload = json.loads(response.read_text())
        data = payload.get('data', payload) if isinstance(payload, dict) else None
        if not isinstance(data, dict) or not isinstance(data.get('image_url'), str):
            raise ValueError(f'{name} 响应缺少 image_url，停止提交并检查已保存响应')
        url = data['image_url']
        if not url.startswith(('https://', 'http://')):
            raise ValueError(f'{name} 返回地址不是 HTTP(S)')
        temporary = work / f'{name}-download.tmp'
        try:
            with urllib.request.urlopen(url, timeout=60) as remote, temporary.open('wb') as file:
                while chunk := remote.read(1024*1024):
                    file.write(chunk)
            result_image(temporary, batch['size'])
            temporary.replace(result)
        finally:
            temporary.unlink(missing_ok=True)
    return {'status': 'submitted_needs_visual_review', 'batches': len(batches), 'work': str(work)}


def restore(work, output):
    manifest = load_work(work)
    video = Path(manifest['video'])
    if digest(video) != manifest['source_sha256']:
        raise ValueError('输入视频已变化，请以新目录重新 prepare')
    patches = {}
    for batch in manifest['batches']:
        # Validate every batch before creating any candidate.
        result_image(work / f"{batch['id']}-result.png", batch['size'])
        for entry in batch['entries']:
            patches.setdefault(entry['frame'], []).append((batch, entry))
    output.mkdir(parents=True, exist_ok=False)
    candidate = output / 'candidate.nut'
    stream, rate, times = manifest['stream'], manifest['rate'], manifest['times']
    sar = stream.get('sample_aspect_ratio', '1:1')
    sar = '1/1' if sar in ('N/A', '0:1') else sar.replace(':', '/')
    try:
        with (output / 'encode.stderr.log').open('wb') as log, decoded(video, stream['width'], stream['height'], len(times), output) as frames:
            os.fchmod(log.fileno(), 0o600)
            encoder = subprocess.Popen([
                'ffmpeg', '-v', 'error', '-nostdin', '-n', '-f', 'rawvideo', '-pixel_format', 'rgb24',
                '-video_size', f"{stream['width']}x{stream['height']}", '-framerate', rate,
                '-i', 'pipe:0', '-an', '-vf', f'setsar={sar}', '-c:v', 'ffv1',
                '-level', '3', '-pix_fmt', 'bgr0', str(candidate),
            ], stdin=subprocess.PIPE, stderr=log)
            cached_id, montage, mask = None, None, None
            try:
                for index, frame in frames:
                    for batch, entry in patches.get(index, []):
                        if cached_id != batch['id']:
                            montage = result_image(work / f"{batch['id']}-result.png", batch['size'])
                            with Image.open(work / f"{batch['id']}-mask.png") as image:
                                mask = image.convert('L')
                            cached_id = batch['id']
                        slot = entry['slot']
                        frame.paste(montage.crop(slot), tuple(entry['crop'][:2]), mask.crop(slot))
                    encoder.stdin.write(frame.tobytes())
                encoder.stdin.close()
                if encoder.wait() != 0:
                    raise ValueError('无损视频编码失败')
            finally:
                if not encoder.stdin.closed:
                    encoder.stdin.close()
                if encoder.poll() is None:
                    encoder.terminate()
                encoder.wait()
        checked_stream, checked_rate, checked_times = probe(candidate)
        tolerance = max(float(Fraction(stream['time_base'])), 1e-6)*1.1
        if (str(checked_rate) != rate or len(checked_times) != len(times)
                or any(abs(a-b) > tolerance for a, b in zip(times, checked_times))
                or any(checked_stream[k] != stream[k] for k in ('width', 'height'))):
            raise ValueError('回贴后尺寸、帧数、帧率或时间戳不符')
        summary = {'status': 'rendered_needs_visual_review', 'candidate': str(candidate),
                   'frame_count': len(times), 'frame_rate': rate, 'audio': 'none',
                   'batch_boundaries': [b['entries'][0]['time'] for b in manifest['batches']]}
        save_json(output / 'summary.json', summary)
        return summary
    except Exception:
        candidate.unlink(missing_ok=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    prep = commands.add_parser('prepare')
    prep.add_argument('--video', required=True, type=Path)
    prep.add_argument('--plan', required=True, type=Path)
    prep.add_argument('--work', required=True, type=Path)
    prep.add_argument('--reuse', type=Path, help='复用旧工作目录中拼图和遮罩校验一致的结果')
    send = commands.add_parser('submit')
    send.add_argument('--work', required=True, type=Path)
    send.add_argument('--first', action='store_true', help='仅提交首个未完成批次，供效果检查')
    render = commands.add_parser('restore')
    render.add_argument('--work', required=True, type=Path)
    render.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__, args.command)
    code = 0
    try:
        if args.command == 'prepare':
            summary = prepare(args.video.resolve(), args.plan.resolve(), args.work.resolve(),
                              args.reuse.resolve() if args.reuse else None)
        elif args.command == 'submit':
            summary = submit(args.work.resolve(), args.first)
        else:
            summary = restore(args.work.resolve(), args.output.resolve())
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as error:
        # Avoid printing subprocess output, credentials, or signed download URLs.
        summary = {'status': 'needs_review', 'error_type': type(error).__name__}
        if isinstance(error, ValueError) and not isinstance(error, json.JSONDecodeError):
            summary['detail'] = str(error)
        code = 2
    log_dir = args.output if args.command == 'restore' else args.work
    if logs := ffmpeg_logs(log_dir):
        summary['logs'] = logs
    print(json.dumps(summary, ensure_ascii=False))
    return code


if __name__ == '__main__':
    sys.exit(main())
