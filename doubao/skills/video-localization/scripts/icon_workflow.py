#!/usr/bin/env python3
"""Run a confirmed logo mask through review, erasure, restoration and export."""
import argparse
from contextlib import ExitStack
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from PIL import Image, ImageDraw

from decide_erasure import run_requests
import erase_icons as icons
from prepare_input import read_result
from prepare_media import probe_metadata, save_json
from state_io import StateError
from wait_erasure import begin_run_receipt, finish_run_receipt


MASK_PROMPT = '''检查已经确认需擦除的后期图文水印所用的实际遮罩，不重新判断擦留。
每行左为原片局部，右为同帧原片叠加红色遮罩；红色是实际白色擦除区，其余保留。
核对完整目标的文字、彩色图形、描边、阴影和发光是否覆盖。允许少量背景余量，
但不能遮住目标之外的独立文字或物体。顶部 key/时间均为取证标注，不是原片。
只返回 JSON 数组，每项包含 key、coverage_complete、unrelated_content_covered、evidence。
coverage_complete 明确覆盖完整才为 true；unrelated_content_covered 有误盖才为 true。
不能确认用 null，不能用字符串代替布尔值；evidence 为非空字符串。
逐项原样返回给定 key，不能遗漏、重复或新建 key。'''

RESULT_PROMPT = '''验收已提交的后期图文水印擦除，不重新判断擦留。
每行三列依次为同帧原片、原片叠加实际红色遮罩、实际遮罩回贴结果。
只将原片中的目标文字/图形作为残留参照，窗帘、杆件、绿植和普通背景不是水印。
检查：residue（仍可辨认目标字形/图形/残影）、cross_frame_damage（明确混入其他帧内容）。
不检查背景损伤，不评价背景纹理、涂抹、糊斑或结构还原质量，不返回 background_damage。
不能仅因背景修补痕迹或纹理变化，就判为目标残留、串帧或衔接问题。
回贴视频复核还需 transition_damage：结合相邻时刻检查起止和批次接缝突变。
同组 G 编号的连续 F 帧是按顺序给出的连续帧截图，依据这些同帧原片/结果对照
检查可见衔接，不要求另给视频。不能把原片本身的运动或切镜判成新增损伤。
active=false 的行只检查串帧和衔接，不要求擦除范围外的原有内容消失。
只返回 JSON 数组，每项包含 key、上述布尔字段和非空字符串 evidence。
明确没有问题才填 false，不能确认用 null。不能因文字变淡就判无残留。
顶部 key/时间/active 是取证标注，按给定 key 回答，不重算时刻、不遗漏或重复。
只检查当前同帧对照，不能凭其他格子的场景不同猜测串帧。'''


def binding(video, plan, reuse):
    items = json.loads(plan.read_text(encoding='utf-8'))
    if not isinstance(items, list) or not items:
        raise ValueError('icon-plan.json 须为非空数组')
    masks = []
    for item in items:
        path = (plan.parent / item['mask']).resolve(strict=True)
        masks.append({'path': str(path), 'sha256': icons.digest(path)})
    return {'video': str(video), 'video_sha256': icons.digest(video),
            'plan': str(plan), 'plan_sha256': icons.digest(plan), 'masks': masks,
            'reuse': str(reuse) if reuse else None,
            'review_prompts': [MASK_PROMPT, RESULT_PROMPT], 'version': 1}


def template(entry, mask):
    return tuple(entry['crop']), hashlib.sha256(mask.crop(entry['slot']).tobytes()).hexdigest()


def batch_samples(work, batch):
    groups = {}
    with Image.open(work / f"{batch['id']}-mask.png") as image:
        mask = image.convert('L')
        for index, entry in enumerate(batch['entries']):
            groups.setdefault(template(entry, mask), []).append(index)
    indices = {group[i] for group in groups.values() for i in (0, len(group) // 2, len(group) - 1)}
    return [{'key': f"{batch['id']}:{index}", **batch['entries'][index], 'active': True}
            for index in sorted(indices)]


def parse_review(result, samples, phase):
    fields = (('coverage_complete', 'unrelated_content_covered') if phase == 'mask'
              else ('residue', 'cross_frame_damage')
              + (('transition_damage',) if phase == 'final' else ()))
    expected = {sample['key'] for sample in samples}
    seen = {}
    try:
        for content in read_result(Path(result['result_file']))['contents']:
            content = content.strip()
            if content.startswith('```') and content.endswith('```'):
                content = '\n'.join(content.splitlines()[1:-1])
            rows = json.loads(content)
            if not isinstance(rows, list):
                raise ValueError('验收结果须为数组')
            for row in rows:
                key = row['key']
                if (key not in expected or key in seen
                        or any(name not in row or (row[name] is not None and type(row[name]) is not bool)
                               for name in fields)
                        or not isinstance(row.get('evidence'), str) or not row['evidence'].strip()):
                    raise ValueError('验收字段或 key 无效')
                required = [name for name in fields if not (
                    phase == 'final' and name == 'residue'
                    and not next(s for s in samples if s['key'] == key)['active'])]
                accepted = (row['coverage_complete'] is True and row['unrelated_content_covered'] is False
                            if phase == 'mask' else all(row[name] is False for name in required))
                seen[key] = {'key': key, **{name: row[name] for name in fields},
                             'evidence': row['evidence'], 'accepted': accepted}
        if set(seen) != expected:
            raise ValueError('验收缺项')
    except (AttributeError, KeyError, OSError, TypeError, ValueError):
        return [{'key': sample['key'], 'accepted': False, 'issue': 'invalid_router_response'}
                for sample in samples]
    return [seen[sample['key']] for sample in samples]


def extract_crop(video, sample):
    x, y, right, bottom = sample['crop']
    result = subprocess.run([
        'ffmpeg', '-v', 'error', '-nostdin', '-ss', f"{max(0, sample['time'] - 1e-6):.6f}",
        '-i', str(video), '-map', '0:v:0', '-frames:v', '1',
        '-vf', f'crop={right-x}:{bottom-y}:{x}:{y}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1',
    ], capture_output=True)
    if result.returncode or len(result.stdout) != (right-x)*(bottom-y)*3:
        raise ValueError('无法抽取回贴验收的对应真实帧')
    return Image.frombytes('RGB', (right-x, bottom-y), result.stdout)


def render_review(work, manifest, batch, samples, phase, directory, video=None):
    directory.mkdir(parents=True, exist_ok=True)
    original_path = work / f"{batch['id']}.png" if batch else Path(manifest['video'])
    mask_path = work / f"{batch['id']}-mask.png" if batch else None
    result_path = work / f"{batch['id']}-result.png" if phase == 'batch' else video
    inputs = {'phase': phase, 'samples': samples, 'original_sha256': icons.digest(original_path),
              'mask_sha256': icons.digest(mask_path) if mask_path else None,
              'result_sha256': icons.digest(result_path) if result_path else None,
              'prompt': MASK_PROMPT if phase == 'mask' else RESULT_PROMPT}
    if phase == 'final':
        inputs['batch_masks'] = [b['mask_sha256'] for b in manifest['batches']]
    path = directory / 'input.json'
    previous = read_result(path)
    if previous:
        if previous['inputs'] != inputs:
            raise ValueError('图形验收输入已变化，请使用新工作目录')
        for page in previous['pages']:
            if icons.digest(Path(page['image'])) != page['sha256']:
                raise ValueError('图形验收图片已变化，不能复用原 Router 任务')
        return previous['pages']

    batches, current = [], []
    sequences = []
    for sample in samples:
        if (phase == 'final' and sequences and sequences[-1][-1]['key'].split(':')[0] == sample['key'].split(':')[0]
                and sample['frame'] == sequences[-1][-1]['frame']+1):
            sequences[-1].append(sample)
        else:
            sequences.append([sample])
    for sequence in sequences:
        offset = 0
        while offset < len(sequence):
            chunk = sequence[offset:offset+6]
            # Keep seams together; long consecutive sequences overlap by two frames between pages.
            if current and len(current)+len(chunk) > 6:
                batches.append(current)
                current = []
            current.extend(chunk)
            if offset+6 >= len(sequence):
                break
            offset += 4
    if current:
        batches.append(current)
    pages = []
    for rows in batches:
        columns = 2 if phase == 'mask' else 3
        board = Image.new('RGB', (440*columns, 238*len(rows)), '#191919')
        draw = ImageDraw.Draw(board)
        for row_index, sample in enumerate(rows):
            if batch:
                with Image.open(original_path) as image:
                    original = image.crop(sample['slot']).convert('RGB')
                with Image.open(mask_path) as image:
                    mask = image.crop(sample['slot']).convert('L')
            else:
                original = extract_crop(manifest['video'], sample)
                owner = manifest['batches'][sample['batch_index']]
                with Image.open(work / f"{owner['id']}-mask.png") as image:
                    mask = image.crop(sample['slot']).convert('L')
            overlay = Image.composite(Image.blend(original, Image.new('RGB', original.size, 'red'), .55),
                                      original, mask)
            pictures = [original, overlay]
            if phase == 'batch':
                with Image.open(result_path) as image:
                    patch = image.crop(sample['slot']).convert('RGB')
                pictures.append(Image.composite(patch, original, mask))
            elif phase == 'final':
                pictures.append(extract_crop(video, sample))
            scale = min(2, 420/original.width, 200/original.height)
            size = (max(1, round(original.width*scale)), max(1, round(original.height*scale)))
            for col, picture in enumerate(pictures):
                board.paste(picture.resize(size, Image.Resampling.LANCZOS),
                            (440*col+(440-size[0])//2, 238*row_index+30))
            label = (f"{sample['key']} | {sample['time']:.6f}s | active={sample['active']} | "
                     + ('Original / RED mask' if phase == 'mask' else 'Original / RED mask / Result'))
            draw.text((5, 238*row_index+5), label, fill='white')
        image = directory / f'page-{len(pages):03d}.jpg'
        board.save(image, quality=95)
        prompt = inputs['prompt'] + '\n本页 key：' + json.dumps([s['key'] for s in rows])
        (directory / f'{image.stem}-prompt.txt').write_text(prompt, encoding='utf-8')
        pages.append({'image': str(image), 'sha256': icons.digest(image), 'samples': rows, 'prompt': prompt})
    save_json(path, {'inputs': inputs, 'pages': pages})
    return pages


def review(work, manifest, batch, samples, phase, directory, deadline, video=None):
    pages = render_review(work, manifest, batch, samples, phase, directory, video)
    previous = read_result(directory / 'summary.json')
    if previous.get('status') in ('completed', 'needs_review'):
        return previous
    results = {}
    for offset in range(0, len(pages), 3):
        requests = {Path(page['image']).stem: (page['image'], page['prompt'])
                    for page in pages[offset:offset+3]}
        results.update(run_requests(directory, requests, deadline))
        if any(result['status'] != 'completed' for result in results.values()):
            status = 'error' if any(result['status'] == 'error' for result in results.values()) else 'waiting'
            return {'status': status, 'router': results, 'previews': [page['image'] for page in pages]}
    rows = []
    for page in pages:
        rows.extend(parse_review(results[Path(page['image']).stem], page['samples'], phase))
    summary = {'status': 'completed' if all(row['accepted'] for row in rows) else 'needs_review',
               'rows': rows, 'router': results, 'previews': [page['image'] for page in pages],
               'summary_file': str(directory / 'summary.json')}
    save_json(directory / 'summary.json', summary)
    return summary


def final_samples(work, manifest):
    groups, per_frame, templates = {}, {}, {}
    for batch_index, batch in enumerate(manifest['batches']):
        with Image.open(work / f"{batch['id']}-mask.png") as image:
            mask = image.convert('L')
            for entry in batch['entries']:
                record = {**entry, 'batch_index': batch_index}
                key = template(entry, mask)
                templates[batch_index, tuple(entry['slot'])] = key
                groups.setdefault(key, []).append(record)
                per_frame.setdefault(entry['frame'], []).append(record)
    samples = []
    for group_index, group in enumerate(groups.values()):
        group.sort(key=lambda e: e['frame'])
        boundaries = {0, len(group)//2, len(group)-1}
        for i, entry in enumerate(group):
            if i and (entry['batch_index'] != group[i-1]['batch_index']
                      or entry['frame'] != group[i-1]['frame']+1):
                boundaries.update((i-1, i))
        selected = {group[i]['frame']: group[i] for i in boundaries}
        for i in boundaries:
            entry = group[i]
            for frame in (entry['frame']-1, entry['frame']+1):
                if 0 <= frame < len(manifest['times']):
                    actual = [e for e in per_frame.get(frame, []) if e['crop'] == entry['crop']]
                    if actual:
                        same_mask = (templates[actual[0]['batch_index'], tuple(actual[0]['slot'])]
                                     == templates[entry['batch_index'], tuple(entry['slot'])])
                        # A hash-identical template is also the actual mask at the neighboring frame.
                        selected.setdefault(frame, {**entry, 'frame': frame, 'time': manifest['times'][frame]}
                                            if same_mask else actual[0])
                    else:
                        left, top, right, bottom = entry['crop']
                        overlap = any(max(left, e['crop'][0]) < min(right, e['crop'][2])
                                      and max(top, e['crop'][1]) < min(bottom, e['crop'][3])
                                      for e in per_frame.get(frame, []))
                        if not overlap:
                            selected.setdefault(frame, {**entry, 'frame': frame, 'time': manifest['times'][frame]})
        for frame, entry in sorted(selected.items()):
            active = any(e['crop'] == entry['crop'] for e in per_frame.get(frame, []))
            samples.append({**entry, 'key': f'G{group_index}:F{frame}', 'active': active})
    return samples


def export_video(source, restored, output):
    original_info = probe_metadata(str(source))
    receipt_path = output.parent / 'export.json'
    expected = {'source_sha256': icons.digest(source), 'restored_sha256': icons.digest(restored)}
    previous = read_result(receipt_path)
    if previous:
        if (previous['input'] != expected or not output.is_file()
                or previous['output_sha256'] != icons.digest(output)):
            raise ValueError('导出结果或输入已变化')
        return previous
    temporary = output.with_name(output.stem+'.partial.mp4')
    command = ['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', str(restored), '-i', str(source),
               '-map', '0:v:0', '-map', '1:a?', '-vf',
               'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-c:a', 'copy',
               '-movflags', '+faststart', str(temporary)]
    with (output.parent / 'export.stderr.log').open('wb') as log:
        if subprocess.run(command, stdout=subprocess.DEVNULL, stderr=log).returncode:
            raise ValueError('图形擦除视频导出失败，查看 export.stderr.log 后续跑')
    result_info = probe_metadata(str(temporary))
    if (abs(original_info['duration']-result_info['duration']) > .1
            or any(original_info['video'][k] != result_info['video'][k] for k in ('width', 'height'))
            or original_info['has_audio'] != result_info['has_audio']):
        raise ValueError('导出视频尺寸、时长或音轨不符')
    temporary.replace(output)
    receipt = {'input': expected, 'output': str(output), 'output_sha256': icons.digest(output)}
    save_json(receipt_path, receipt)
    return receipt


def start(video, plan, work, wait_seconds, reuse=None, *, export_result=True):
    state_path = work / 'icon-start.json'
    expected = binding(video, plan, reuse)
    if not export_result:
        expected['delivery'] = 'patches'
    saved = read_result(work / 'binding.json')
    if saved and saved != expected:
        raise ValueError('视频、计划、遮罩或提示词已变化，请使用新工作目录')
    if not saved:
        save_json(work / 'binding.json', expected)
    state = read_result(state_path)

    def stage(name, **fields):
        state.update(status='waiting', stage=name, **fields)
        save_json(state_path, state)

    def checked(result):
        state['review'] = result
        if result['status'] == 'completed':
            return True
        state.update(status=result['status'])
        state['unresolved'] = [row for row in result.get('rows', []) if not row['accepted']]
        save_json(state_path, state)
        return False

    if state.get('status') == 'needs_review':
        return state
    if state.get('status') == 'completed':
        if not Path(state['output']).is_file() or icons.digest(Path(state['output'])) != state['output_sha256']:
            raise ValueError('已完成的导出结果缺失或被修改')
        return state
    for field in ('code', 'error_type', 'detail', 'issue', 'next_action'):
        state.pop(field, None)
    deadline = time.monotonic() + wait_seconds if wait_seconds else None
    prepared = work / 'batches'
    try:
        stage('prepare')
        if not prepared.exists():
            attempt = Path(tempfile.mkdtemp(prefix='.prepare-', dir=work))
            state['attempt_dir'] = str(attempt)
            save_json(state_path, state)
            icons.prepare(video, plan, attempt / 'batches', reuse)
            (attempt / 'batches').replace(prepared)
            attempt.rmdir()
            state.pop('attempt_dir', None)
        manifest = icons.load_work(prepared)
        if manifest['source_sha256'] != expected['video_sha256']:
            raise ValueError('拼图不是本次输入视频')
        manifest_binding = {'manifest_sha256': icons.digest(prepared / 'manifest.json')}
        previous_manifest = read_result(work / 'prepared-binding.json')
        if previous_manifest and previous_manifest != manifest_binding:
            raise ValueError('拼图帧号、时刻或回贴映射已变化')
        if not previous_manifest:
            save_json(work / 'prepared-binding.json', manifest_binding)
        for batch in manifest['batches']:
            samples = batch_samples(prepared, batch)
            directory = work / 'reviews' / batch['id']
            stage('mask_review', batch_id=batch['id'])
            if not checked(review(prepared, manifest, batch, samples, 'mask', directory / 'mask', deadline)):
                return state
            stage('erase', batch_id=batch['id'])
            if not (prepared / f"{batch['id']}-result.png").exists():
                marker = work / f"{batch['id']}-submission.json"
                response = prepared / f"{batch['id']}-response.json"
                if marker.exists() and not response.exists():
                    state.update(status='needs_review', code='submission_unconfirmed',
                                 next_action='核对原批次是否受理；禁止自动重提。')
                    save_json(state_path, state)
                    return state
                save_json(marker, {'batch': batch['id'], 'started_at': time.time()})
                icons.submit(prepared, first=True)
            icons.result_image(prepared / f"{batch['id']}-result.png", batch['size'])
            stage('batch_review', batch_id=batch['id'])
            if not checked(review(prepared, manifest, batch, samples, 'batch', directory / 'result', deadline)):
                return state
        stage('restore')
        restored = work / 'restored'
        if not restored.exists():
            attempt = Path(tempfile.mkdtemp(prefix='.restore-', dir=work))
            state['attempt_dir'] = str(attempt)
            save_json(state_path, state)
            icons.restore(prepared, attempt / 'restored')
            (attempt / 'restored').replace(restored)
            attempt.rmdir()
            state.pop('attempt_dir', None)
        candidate = restored / 'candidate.nut'
        summary = read_result(restored / 'summary.json')
        summary.update(candidate=str(candidate), logs=icons.ffmpeg_logs(restored))
        save_json(restored / 'summary.json', summary)
        stage('output_review', candidate=str(candidate))
        samples = final_samples(prepared, manifest)
        if not checked(review(prepared, manifest, None, samples, 'final', work / 'reviews' / 'output',
                              deadline, candidate)):
            return state
        stage('export')
        exported = (export_video(video, candidate, work / 'result.mp4') if export_result
                    else {'output': str(candidate), 'output_sha256': icons.digest(candidate)})
        state.update(status='completed', stage='completed', review_status='clean',
                     output=exported['output'], output_sha256=exported['output_sha256'],
                     batches_dir=str(prepared), unresolved=[])
    except StateError as error:
        state.update(status='error', issue=error.issue)
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as error:
        state.update(status='error', code='icon_workflow_failed', error_type=type(error).__name__)
        if isinstance(error, ValueError) and not isinstance(error, json.JSONDecodeError):
            state['detail'] = str(error)
    save_json(state_path, state)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('start',))
    parser.add_argument('--video', type=Path)
    parser.add_argument('--plan', type=Path)
    parser.add_argument('--work-dir', type=Path, required=True)
    parser.add_argument('--reuse', type=Path, help='复用原 erase_icons.py 拼图/遮罩 hash 一致的擦除结果')
    parser.add_argument('--wait-seconds', type=int, default=600)
    parser.add_argument('--receipt-only', action='store_true')
    parser.add_argument('--run-id', help='Identify this background start for wait_erasure.py')
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__, args.stage)
    if args.wait_seconds < 0 or (not args.receipt_only and (args.video is None or args.plan is None)):
        parser.error('等待秒数须非负；start 须指定 --video 和 --plan')
    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    lock_path = work / '.icon-workflow.lock'
    run_receipt = None
    with ExitStack() as resources:
        try:
            if args.receipt_only:
                result = read_result(work / 'icon-start.json') or {'status': 'waiting', 'stage': 'not_started'}
            else:
                lock = resources.enter_context(lock_path.open('a'))
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                run_receipt = begin_run_receipt(lock_path, args.run_id)
                result = start(args.video.resolve(strict=True), args.plan.resolve(strict=True), work,
                               args.wait_seconds, args.reuse.resolve(strict=True) if args.reuse else None)
        except BlockingIOError:
            result = {'status': 'waiting', 'code': 'in_progress', 'next_action': '取回原进程回执后沿同一命令续跑。'}
        except StateError as error:
            result = {'status': 'error', 'issue': error.issue}
        except (OSError, ValueError, KeyError, TypeError) as error:
            result = {'status': 'error', 'code': 'icon_input_invalid', 'error_type': type(error).__name__}
            if isinstance(error, ValueError) and not isinstance(error, json.JSONDecodeError):
                result['detail'] = str(error)
        if run_receipt is not None:
            result = finish_run_receipt(run_receipt, result, args.run_id)
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return 2 if result['status'] in ('error', 'needs_review') else 0


if __name__ == '__main__':
    raise SystemExit(main())
