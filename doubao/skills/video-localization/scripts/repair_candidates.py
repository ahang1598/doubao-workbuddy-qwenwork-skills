"""Render an independent FFmpeg repair and compare both repair candidates."""
from collections import Counter
from io import BytesIO
import json
import math
import os
from pathlib import Path
import subprocess
import time

from decide_erasure import run_requests
from erase_plan import frame_interval
from ffmpeg_compat import passthrough_args
from prepare_input import read_result
from prepare_media import probe_metadata, save_json
from review_erasure import cached_original, erasure_review_prompt, preview_frames


METHODS = ('mediakit', 'ffmpeg')
SINGLE_FRAME_TARGETS_PER_PAGE = 23
SINGLE_FRAME_CHECKS = ('residue', 'background_damage')
CHECKS = (*SINGLE_FRAME_CHECKS, 'transition_damage')


def file_identity(path):
    path = Path(path).resolve()
    info = path.stat()
    return {'path': str(path), 'bytes': info.st_size, 'mtime_ns': info.st_mtime_ns}


def repair_windows(media, parts, requests):
    width, height = (media['video'][key] for key in ('width', 'height'))
    windows = []
    for part, targets in sorted(requests.items()):
        for target, request in sorted(targets.items()):
            segment, = request['segments']
            location, = segment['erase_ratio_location']
            coordinates = [round(location[key] * scale) for key, scale in (
                ('top_left_x', width), ('top_left_y', height),
                ('bottom_right_x', width), ('bottom_right_y', height))]
            start = segment['start_time'] + parts[part]['start_time']
            end = segment['end_time'] + parts[part]['start_time']
            if not (all(math.isfinite(value) for value in (*coordinates, start, end))
                    and 0 <= coordinates[0] < coordinates[2] <= width
                    and 0 <= coordinates[1] < coordinates[3] <= height
                    and 0 <= start < end <= media['duration'] + 1e-6):
                raise ValueError('补擦范围不在原片内')
            windows.append({'key': f'{part}:{target}', 'target_id': target, 'part': part,
                            'start': start, 'end': min(end, media['duration']), 'bbox': coordinates})
    return windows


def ffmpeg_repair_windows(windows, targets):
    motion = {target['id']: target['motion'] for target in targets if 'motion' in target}
    return [{**window, 'motion': motion[window['target_id']]} if window['target_id'] in motion else window
            for window in windows]


def interpolation_filter(bbox, width, height, enable, motion=None):
    left, top, right, bottom = bbox
    fixed_edges = (f'floor({left}*SW)', f'floor({top}*SH)',
                   f'ceil({right}*SW)', f'ceil({bottom}*SH)')
    fixed_x0, fixed_y0, fixed_x1, fixed_y1 = fixed_edges
    inside = f'gte(X,{fixed_x0})*lt(X,{fixed_x1})*gte(Y,{fixed_y0})*lt(Y,{fixed_y1})'
    if motion is None:
        x0, y0, x1, y1 = fixed_edges
    else:
        # Evaluate the per-plane moving rectangle once per sample, inside the submitted box.
        edge_expressions = [
            f'clip({rounding}(({slope:.12g}*T+({offset:.12g}))*{scale}),{low},{high})'
            for (slope, offset), rounding, scale, low, high in zip(
                motion, ('floor', 'floor', 'ceil', 'ceil'), ('SW', 'SH', 'SW', 'SH'),
                (fixed_x0, fixed_y0, fixed_x0, fixed_y0), (fixed_x1, fixed_y1, fixed_x1, fixed_y1),
                strict=True)
        ]
        store_edges = ';'.join(f'st({index},{expression})' for index, expression in enumerate(edge_expressions))
        x0, y0, x1, y1 = (f'ld({index})' for index in range(4))
        inside_motion = f'gte(X,{x0})*lt(X,{x1})*gte(Y,{y0})*lt(Y,{y1})'
    # A chroma plane can have fewer usable edges than the luma plane.
    edges = [
        (left > 0, f'{x0}-1,Y', f'gt({x0},0)/(X-{x0}+1)'),
        (right < width, f'{x1},Y', f'lt({x1},W)/max(1,{x1}-X)'),
        (top > 0, f'X,{y0}-1', f'gt({y0},0)/(Y-{y0}+1)'),
        (bottom < height, f'X,{y1}', f'lt({y1},H)/max(1,{y1}-Y)'),
    ]
    samples = [(point, weight) for available, point, weight in edges if available or motion is not None]
    if not samples:
        raise ValueError('补擦框覆盖整幅画面，没有可采样的背景')
    weights = '+'.join(weight for _, weight in samples)
    planes = []
    for plane in ('lum', 'cb', 'cr'):
        pixels = '+'.join(f'{plane}({point})*({weight})' for point, weight in samples)
        # Ignore missing sides and interpolate from the real pixels that border the box.
        original = f'{plane}(X,Y)'
        repaired = f'if({weights},({pixels})/({weights}),{original})'
        if motion is not None:
            repaired = f'{store_edges};if({inside_motion},{repaired},{original})'
        expr = f'if({inside},{repaired},{original})'
        planes.append(f"{plane}='{expr}'")
    return 'geq=' + ':'.join(planes) + f":interpolation=nearest:enable='{enable}'"


def ffmpeg_filters(windows, width, height):
    filters = []
    for window in windows:
        left, top, right, bottom = window['bbox']
        if not (0 <= left < right <= width and 0 <= top < bottom <= height):
            raise ValueError('FFmpeg 补擦框不在画面内')
        enable = f"gte(t,{window['start']:.6f})*lt(t,{window['end']:.6f})"
        motion = window.get('motion')
        if motion is not None or left == 0 or top == 0 or right == width or bottom == height:
            filters.append(interpolation_filter(window['bbox'], width, height, enable, motion))
        else:
            filters.append(f"delogo=x={left}:y={top}:w={right-left}:h={bottom-top}:show=0:enable='{enable}'")
    return filters


def render_ffmpeg(first_pass, windows, output):
    output = Path(output)
    output.mkdir(exist_ok=True)
    binding = {'first_pass': file_identity(first_pass), 'windows': windows}
    binding_path = output / 'input.json'
    previous = read_result(binding_path)
    if previous and previous != binding:
        raise ValueError('FFmpeg 补擦输入已改变，使用新的工作目录')
    save_json(binding_path, binding)
    path, partial = output / 'result.mp4', output / 'result.partial.mp4'
    summary_path = output / 'summary.json'
    saved = read_result(summary_path)
    if saved and path.is_file() and saved.get('output_bytes') == path.stat().st_size:
        return {**saved, 'reused': True}
    original = probe_metadata(str(first_pass))
    width, height = (original['video'][key] for key in ('width', 'height'))
    filters = ffmpeg_filters(windows, width, height)
    if not filters:
        raise ValueError('没有可提交的 FFmpeg 补擦范围')
    command = ['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', str(first_pass),
               '-map', '0:v:0', '-map', '0:a:0', '-vf', ','.join(filters),
               '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', *passthrough_args(),
               '-c:a', 'copy', '-movflags', '+faststart', str(partial)]
    save_json(output / 'command.json', {'argv': command})
    started = time.monotonic()
    try:
        with (output / 'ffmpeg.stderr.log').open('w') as log:
            result = subprocess.run(command, stderr=log, stdout=subprocess.DEVNULL, timeout=300)
        if result.returncode:
            raise ValueError('FFmpeg 补擦失败，查看 ffmpeg.stderr.log')
        actual = probe_metadata(str(partial))
        tolerance = max(frame_interval(original['video']), .01)
        if (any(actual['video'][key] != original['video'][key] for key in ('width', 'height'))
                or abs(actual['duration'] - original['duration']) > tolerance or not actual['has_audio']):
            raise ValueError('FFmpeg 补擦的尺寸、时长或音轨校验未通过')
        os.replace(partial, path)
    finally:
        partial.unlink(missing_ok=True)
    summary = {'status': 'completed', 'output': str(path), 'output_bytes': path.stat().st_size,
               'render_seconds': time.monotonic() - started, 'summary_file': str(summary_path)}
    save_json(summary_path, summary)
    return summary


def comparison_items(media, windows, residue_rows, first_pass, *, single_frame=False):
    if not single_frame:
        info = probe_metadata(str(first_pass))
        step = frame_interval(info['video'])
        last = max(0, info['duration'] - step)
    items = []
    for window in windows:
        samples = [row for row in residue_rows if row['target_id'] == window['target_id']
                   and row['part'] == window['part'] and row['decision'] == 'residue']
        if not samples:
            raise ValueError('补擦范围缺少首擦残留依据')
        representative = samples[len(samples) // 2]['time']
        times, phases = [representative], ['residue']
        if not single_frame:
            start, end = window['start'], window['end']
            times = [max(0, start-step), min(end-step/4, start+step), representative,
                     max(start, end-step), min(last, end+step)]
            times = [round(min(last, max(0, value)), 6) for value in times]
            phases = ['before' if start > 0 else 'clip_start', 'start', 'residue', 'end',
                      'after' if end <= last else 'clip_end']
        items.append({**window, 'text': samples[0].get('text'), 'times': times, 'phases': phases})
    return items


def render_comparisons(media, first_pass, candidates, items, output, *, source, routed=False):
    from PIL import Image, ImageDraw

    inputs = [('first_pass', first_pass),
              *[(name, candidates.get(name)) for name in (candidates if routed else METHODS)]]
    if source is not None:
        inputs.insert(0, ('original', source))
    columns, sources = zip(*((column, entry) for column, entry in enumerate(inputs) if entry[1] is not None))
    width, height = (media['video'][key] for key in ('width', 'height'))
    page_size = SINGLE_FRAME_TARGETS_PER_PAGE if source is None else 2
    pages = []
    for offset in range(0, len(items), page_size):
        batch = items[offset:offset + page_size]
        count = sum(len(item['times']) for item in batch)
        board = Image.new('RGB', (360*len(inputs), 170*count), (22, 22, 22))
        draw = ImageDraw.Draw(board)
        panels = {}
        y = 0
        for item in batch:
            left, top, right, bottom = item['bbox']
            margin_x, margin_y = max(24, (right-left)//2), max(16, (bottom-top)//2)
            crop = (max(0, left-margin_x), max(0, top-margin_y),
                    min(width, right+margin_x), min(height, bottom+margin_y))
            scale = min(340/(crop[2]-crop[0]), 138/(crop[3]-crop[1]), 2)
            size = (max(1, round((crop[2]-crop[0])*scale)), max(1, round((crop[3]-crop[1])*scale)))
            for stamp, phase in zip(item['times'], item['phases'], strict=True):
                panels.setdefault(stamp, []).append((y, crop, size))
                for column, (role, path) in enumerate(inputs):
                    x = column*360
                    draw.text((x+5, y+4), f"{item['key']} {phase} {stamp:.3f}s | {role}", fill='white')
                    if path is None:
                        draw.text((x+100, y+60), 'Unavailable', fill='white')
                y += 170
        pending = [(index, stamp, placements) for index, (stamp, placements) in enumerate(sorted(panels.items()))]
        for _, _, placements, pictures in preview_frames(sources, pending, output, '', batch=True):
            for column, picture in zip(columns, pictures, strict=True):
                with Image.open(BytesIO(picture)) as image:
                    frame = image.convert('RGB')
                for y, crop, size in placements:
                    panel = frame.crop(crop).resize(size, Image.Resampling.LANCZOS)
                    board.paste(panel, (column*360+(360-size[0])//2, y+27))
        image = output / f'compare-{len(pages):03d}.jpg'
        board.save(image, quality=95)
        pages.append({'image': str(image), 'items': batch})
    return pages


def eligible(value, checks):
    return isinstance(value, dict) and all(value.get(key) is False for key in checks)


def choose(rows, candidates, checks):
    qualified = [name for name in candidates if rows
                 and all(eligible(row.get(name), checks) for row in rows)]
    if not qualified:
        return 'first_pass'
    votes = Counter(row.get('preferred') for row in rows)
    return max(qualified, key=lambda name: (votes[name], name == 'mediakit'))


def parse_comparison(result, expected, candidates, checks):
    try:
        found = {}
        for content in read_result(Path(result['result_file']))['contents']:
            content = content.strip()
            if content.startswith('```') and content.endswith('```'):
                content = '\n'.join(content.splitlines()[1:-1])
            values = json.loads(content)
            if not isinstance(values, list):
                raise ValueError('对比结果必须为数组')
            for row in values:
                key = row['key']
                if checks == SINGLE_FRAME_CHECKS:
                    name, = candidates
                    value = row.get(name, row)
                    verdict = {field: value[field] for field in (*checks, 'evidence')}
                    row = {'key': key, name: verdict,
                           'preferred': name if eligible(verdict, checks) else 'first_pass'}
                if key not in expected or key in found or row['preferred'] not in (*candidates, 'first_pass'):
                    raise ValueError('对比结果的目标或选择无效')
                for name in candidates:
                    value = row[name]
                    if (any(value.get(check) is not None and type(value.get(check)) is not bool for check in checks)
                            or not all(check in value for check in checks)
                            or not isinstance(value.get('evidence'), str) or not value['evidence'].strip()):
                        raise ValueError('对比结果缺少有效的画质检查')
                if row['preferred'] != 'first_pass' and not eligible(row[row['preferred']], checks):
                    raise ValueError('选择了未通过检查的候选')
                if row['preferred'] == 'first_pass' and any(eligible(row[name], checks) for name in candidates):
                    raise ValueError('候选合格性与选择矛盾')
                found[key] = row
        if set(found) != set(expected):
            raise ValueError('对比结果漏答')
        return [found[key] for key in expected]
    except (AttributeError, KeyError, OSError, TypeError, ValueError):
        return [{'key': key, 'preferred': 'first_pass', 'issue': 'invalid_router_response'} for key in expected]


def comparison_prompt(candidates, *, single_frame):
    mode = 'repair_single' if single_frame else 'repair_comparison'
    return erasure_review_prompt(mode) + f'可用候选：{json.dumps(list(candidates))}\n目标列表：'


def compare_repairs(media, first_pass, candidates, windows, residue_rows, output, wait_seconds, *,
                    source_cache, routed=False):
    output = Path(output)
    output.mkdir(exist_ok=True)
    candidates = {name: str(path) for name, path in candidates.items() if path is not None}
    if not candidates:
        return {'status': 'completed', 'selected': 'first_pass', 'rows': [], 'issue': 'no_repair_candidate'}
    summary_path, manifest_path = output / 'summary.json', output / 'input.json'
    manifest = read_result(manifest_path)
    # Existing pages and Router tasks retain the prompt and samples they were submitted with.
    single_frame = routed and manifest.get('single_frame', not manifest)
    checks = SINGLE_FRAME_CHECKS if single_frame else CHECKS
    prompt = manifest['input']['prompt'] if manifest else comparison_prompt(
        candidates, single_frame=single_frame)
    identity = {'first_pass': file_identity(first_pass), 'candidates': {
        name: file_identity(path) for name, path in candidates.items()}, 'windows': windows,
        'residue_rows': residue_rows, 'source': media['source'], 'prompt': prompt}
    if manifest and manifest['input'] != identity:
        raise ValueError('补擦对比输入已改变，不能复用原 Router 请求')
    if not manifest:
        started = time.monotonic()
        source = None if single_frame else cached_original(media['source'], source_cache)
        items = comparison_items(media, windows, residue_rows, first_pass, single_frame=single_frame)
        pages = render_comparisons(media, first_pass, candidates, items, output, source=source, routed=routed)
        manifest = {'input': identity, 'pages': pages, 'single_frame': single_frame,
                    'preview_seconds': time.monotonic() - started}
        save_json(manifest_path, manifest)
    saved = read_result(summary_path)
    if saved.get('status') == 'completed':
        return saved
    requests, expected = {}, {}
    for index, page in enumerate(manifest['pages']):
        name = f'repair-compare-{index:03d}'
        requests[name] = (page['image'], prompt + json.dumps(page['items'], ensure_ascii=False))
        expected[name] = [item['key'] for item in page['items']]
        (output / f'{name}-prompt.txt').write_text(requests[name][1])
    deadline = time.monotonic() + wait_seconds if wait_seconds else None
    results = run_requests(output, requests, deadline, adaptive=True)
    rows = []
    for name, keys in expected.items():
        if results[name]['status'] == 'completed':
            rows.extend(parse_comparison(results[name], keys, candidates, checks))
        else:
            rows.extend({'key': key, 'preferred': 'first_pass', 'issue': 'router_'+results[name]['status']}
                        for key in keys)
    summary = {'status': 'waiting' if any(r['status'] == 'waiting' for r in results.values()) else 'completed',
               'selected': choose(rows, candidates, checks), 'rows': rows, 'router': results,
               'summary_file': str(summary_path)}
    if 'preview_seconds' in manifest:
        summary['preview_seconds'] = manifest['preview_seconds']
    save_json(summary_path, summary)
    return summary
