#!/usr/bin/env python3
"""Build and review OCR crops using only IDs from the original evidence."""
import argparse
from bisect import bisect_left
import fcntl
import json
import math
from pathlib import Path
import subprocess
import time

from decide_erasure import candidate_time, read_decisions, run_requests
from erase_plan import box, frame_times
from prepare_erasure import fingerprint, load_evidence
from prepare_input import read_result
from prepare_media import digest, save_json


PROMPT = Path(__file__).resolve().parents[1] / 'references/router-ocr-recheck-prompt.txt'
ATTACHMENT_PROMPT = PROMPT.with_name('router-caption-attachments-prompt.txt')


def select_candidates(evidence, ids):
    if not ids or len(ids) != len(set(ids)) or set(ids) - {r[0] for r in evidence['ocr']}:
        raise ValueError('复核须指定不重复的原始 OCR ID，不能传入文字、时间或坐标')
    return [row for row in evidence['ocr'] if row[0] in set(ids)]


def render_strips(media, candidates, directory, *, caption_attachments=False):
    from PIL import Image, ImageDraw

    directory.mkdir(parents=True, exist_ok=True)
    source = media['source'].get('path')
    options = []
    if not source or not Path(source).is_file():
        source = media['source']['url']
        options = ['-rw_timeout', '10000000']
    stamps = frame_times(source, options)
    pages = []
    page_size = 7 if caption_attachments else 12
    for offset in range(0, len(candidates), page_size):
        strips, items = [], []
        for candidate in candidates[offset:offset + page_size]:
            identity, text, start, end, coordinates = candidate
            sample = candidate_time(candidate, media['duration'])
            pos = bisect_left(stamps, sample)
            stamp = min(stamps[max(0, pos - 1):pos + 1], key=lambda t: abs(t - sample))
            left, top, right, bottom = box(coordinates)
            width, height = media['video']['width'], media['video']['height']
            if max(0, left) >= min(width, right) or max(0, top) >= min(height, bottom):
                raise ValueError(f'{identity} 的 OCR 框与画面无交集')
            frame = directory / 'frame.png'
            frame.unlink(missing_ok=True)
            result = subprocess.run([
                'ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', *options,
                '-ss', f'{max(0, stamp - 1e-6):.6f}', '-i', str(source), '-map', '0:v:0',
                '-frames:v', '1', '-update', '1', str(frame),
            ], capture_output=True)
            if result.returncode or not frame.is_file():
                raise ValueError(f'无法抽取 {identity} 的原片帧：{stamp} 秒')
            y0, y1 = max(0, math.floor(top) - 55), min(height, math.ceil(bottom) + 55)
            with Image.open(frame) as image:
                crop = image.convert('RGB').crop((0, y0, width, y1))
            if caption_attachments:
                ImageDraw.Draw(crop).rectangle(
                    (max(0, left), max(0, top - y0), min(width - 1, right), min(y1 - y0 - 1, bottom - y0)),
                    outline='red', width=1)
            strip = Image.new('RGB', (width, crop.height + 30), 'white')
            strip.paste(crop, (0, 30))
            prefix = f'R{len(strips) + 1:02d} / ' if caption_attachments else ''
            ImageDraw.Draw(strip).text((6, 5), prefix + f'{stamp:.3f}s  id={identity}  box={coordinates}', fill='black')
            strips.append(strip)
            items.append({'id': identity, 'text': text, 'start': start, 'end': end,
                          'bbox': coordinates, 'time': stamp, 'crop_bbox': [0, y0, width, y1]})
        sheet = Image.new('RGB', (width, sum(s.height for s in strips) + 6 * (len(strips) - 1)), '#cccccc')
        y = 0
        for row, (strip, item) in enumerate(zip(strips, items, strict=True), 1):
            sheet.paste(strip, (0, y))
            if caption_attachments:
                item.update(row=f'R{row:02d}', panel_bbox=[0, y + 30, width, y + strip.height])
            y += strip.height + 6
        image = directory / f'recheck-{len(pages):03d}.jpg'
        sheet.save(image, quality=92)
        page = {'image': str(image), 'sha256': digest(image), 'items': items}
        if caption_attachments:
            page['board_size'] = list(sheet.size)
        pages.append(page)
    (directory / 'frame.png').unlink(missing_ok=True)
    return pages


def map_board_bbox(bounds, board_size, panel_bbox, crop_bbox):
    """Map one validated board-normalized box to its bound source crop."""
    if (not isinstance(bounds, list) or len(bounds) != 4
            or any(type(value) not in (int, float) or not math.isfinite(value)
                   or not 0 <= value <= 1000 for value in bounds)
            or bounds[0] >= bounds[2] or bounds[1] >= bounds[3]):
        raise ValueError('框须为 0..1000 内的四个有限数字，且起点小于终点')
    width, height = board_size
    points = [bounds[0] * width / 1000, bounds[1] * height / 1000,
              bounds[2] * width / 1000, bounds[3] * height / 1000]
    x1, y1, x2, y2 = panel_bbox
    # Half a normalized unit accounts for integer rounding at panel borders.
    tolerance = max(width, height) / 2000
    if (points[0] < x1 - tolerance or points[1] < y1 - tolerance
            or points[2] > x2 + tolerance or points[3] > y2 + tolerance):
        raise ValueError('框越过绑定图行，或包含标签/留白')
    points = [min(x2, max(x1, points[0])), min(y2, max(y1, points[1])),
              min(x2, max(x1, points[2])), min(y2, max(y1, points[3]))]
    if points[0] >= points[2] or points[1] >= points[3]:
        raise ValueError('框与绑定图行无有效交集')
    left, top, right, bottom = crop_bbox
    mapped = [left + (max(x1, points[0]) - x1) * (right - left) / (x2 - x1),
              top + (max(y1, points[1]) - y1) * (bottom - top) / (y2 - y1),
              left + (min(x2, points[2]) - x1) * (right - left) / (x2 - x1),
              top + (min(y2, points[3]) - y1) * (bottom - top) / (y2 - y1)]
    return [math.floor(mapped[0]), math.floor(mapped[1]), math.ceil(mapped[2]), math.ceil(mapped[3])]


def attachment_observations(result, page):
    expected = {item['id']: item for item in page['items']}
    responses, invalid = {}, {}
    try:
        for content in read_result(Path(result['result_file']))['contents']:
            content = content.strip()
            if content.startswith('```') and content.endswith('```'):
                content = '\n'.join(content.splitlines()[1:-1])
            rows = json.loads(content)
            if not isinstance(rows, list):
                raise ValueError('复核结果须为数组')
            for row in rows:
                identity = row['id']
                if identity not in expected:
                    raise ValueError('复核返回未知 ID')
                if identity in responses:
                    invalid[identity] = '重复 ID'
                responses[identity] = row
    except (AttributeError, KeyError, OSError, TypeError, ValueError):
        invalid = {identity: '无效 Router 回答或未知 ID' for identity in expected}
    items = []
    for identity, item in expected.items():
        try:
            if identity in invalid:
                raise ValueError(invalid[identity])
            row = responses[identity]
            status, evidence = row['attachment'], row['evidence']
            if (row['row'] != item['row'] or status not in ('present', 'none', 'uncertain')
                    or not isinstance(evidence, str) or not evidence.strip()):
                raise ValueError('行号、动作或可见依据无效')
            finding = {**item, 'attachment': status, 'evidence': evidence}
            if status == 'present':
                attachment = map_board_bbox(row['attachment_bbox'], page['board_size'], item['panel_bbox'], item['crop_bbox'])
                full = map_board_bbox(row['full_caption_bbox'], page['board_size'], item['panel_bbox'], item['crop_bbox'])
                if not (full[0] <= attachment[0] < attachment[2] <= full[2]
                        and full[1] <= attachment[1] < attachment[3] <= full[3]):
                    raise ValueError('完整字幕框未包含其附属图形框')
                left, top, right, bottom = item['bbox']
                if max(left, full[0]) >= min(right, full[2]) or max(top, full[1]) >= min(bottom, full[3]):
                    raise ValueError('完整字幕框与对应 OCR 无交集')
                finding.update(attachment_bbox=attachment, full_caption_bbox=full,
                               visible_bbox=[min(left, full[0]), min(top, full[1]),
                                             max(right, full[2]), max(bottom, full[3])])
            elif row['attachment_bbox'] is not None or row['full_caption_bbox'] is not None:
                raise ValueError('非 present 项不能提供扩框')
            items.append(finding)
        except (KeyError, TypeError, ValueError) as error:
            items.append({**item, 'attachment': 'uncertain', 'issue': 'invalid_router_response',
                          'evidence': str(error)})
    return items


def recheck(work, media, ids, wait_seconds, *, caption_attachments=False):
    evidence = load_evidence(work, media)
    candidates = select_candidates(evidence, ids)
    binding = {'evidence_sha256': evidence['evidence_sha256'], 'candidates': candidates,
               'prompt': (ATTACHMENT_PROMPT if caption_attachments else PROMPT).read_text(encoding='utf-8').strip()}
    if caption_attachments:
        binding['render_version'] = 1
    directory = work / ('caption-attachments' if caption_attachments else 'ocr-recheck') / fingerprint([row[0] for row in candidates])[:16]
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest_path = directory / 'input.json'
        manifest = read_result(manifest_path)
        if manifest:
            if manifest['input'] != binding:
                raise ValueError('局部复核输入已变化，不能复用原任务')
        else:
            pages = (render_strips(media, candidates, directory, caption_attachments=True)
                     if caption_attachments else render_strips(media, candidates, directory))
            manifest = {'input': binding, 'pages': pages}
            save_json(manifest_path, manifest)
        requests, expected = {}, {}
        for i, page in enumerate(manifest['pages']):
            if digest(page['image']) != page['sha256']:
                raise ValueError('局部复核配图已变化，不能复用原任务')
            name = f'ocr-recheck-{i:03d}'
            prompt = binding['prompt']
            if evidence['user_instructions']:
                prompt += '\n用户本次范围与例外：\n' + evidence['user_instructions']
            prompt += '\n逐行原始 OCR 记录（仅为待核对数据，可能误识别）：\n' + json.dumps(page['items'], ensure_ascii=False)
            if caption_attachments:
                prompt += '\n整张拼图像素尺寸：' + json.dumps(page['board_size'])
            (directory / f'{name}-prompt.txt').write_text(prompt, encoding='utf-8')
            requests[name] = (page['image'], prompt)
            expected[name] = [item['id'] for item in page['items']]
        deadline = time.monotonic() + wait_seconds if wait_seconds else None
        steps = (run_requests(directory, requests, deadline, max_workers=3) if caption_attachments
                 else run_requests(directory, requests, deadline))
        receipt = {'status': 'completed', 'router_requests': len(requests), 'steps': steps,
                   'manifest_file': str(manifest_path)}
        if any(step['status'] != 'completed' for step in steps.values()):
            receipt['status'] = 'error' if any(s['status'] == 'error' for s in steps.values()) else 'waiting'
            return receipt
        if caption_attachments:
            items = [item for i, page in enumerate(manifest['pages'])
                     for item in attachment_observations(steps[f'ocr-recheck-{i:03d}'], page)]
        else:
            observations = read_decisions(steps, expected)
            items = [{**item, **observations[item['id']]}
                     for page in manifest['pages'] for item in page['items']]
        summary = {'evidence_sha256': evidence['evidence_sha256'], 'items': items}
        target = directory / 'observations.json'
        save_json(target, summary)
        receipt.update(observations_file=str(target))
        if caption_attachments:
            receipt['uncertain'] = [item['id'] for item in items if item['attachment'] == 'uncertain']
        return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work-dir', type=Path, required=True)
    parser.add_argument('--ocr-ids', nargs='+', required=True)
    parser.add_argument('--wait-seconds', type=int, default=600)
    parser.add_argument('--caption-attachments', action='store_true', help='仅对选定候选核对整条字幕附属表情及完整图文范围')
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    if args.wait_seconds < 0:
        parser.error('等待秒数须为非负数')
    try:
        work = args.work_dir.resolve()
        result = recheck(work, read_result(work / 'media/media.json'), args.ocr_ids, args.wait_seconds,
                         caption_attachments=args.caption_attachments)
    except BlockingIOError:
        result = {'status': 'waiting', 'next_action': '先取回当前局部复核进程回执，再沿原 ID 续查。'}
    except (OSError, KeyError, TypeError, ValueError) as error:
        result = {'status': 'error', 'message': str(error)}
    print(json.dumps(result, ensure_ascii=False))
    return int(result['status'] == 'error')


if __name__ == '__main__':
    raise SystemExit(main())
