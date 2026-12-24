#!/usr/bin/env python3
"""Query an erasure task or prepare visual comparisons from its result."""
import argparse
from contextlib import ExitStack
from decimal import Decimal
import fcntl
from fractions import Fraction
from http.client import HTTPException
import hashlib
from io import BytesIO
import json
import math
import os
import errno
import shutil
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import urlopen

from state_io import StateError, read_json as read_state_json
from run_mediakit import run as run_cli
from erase_plan import box, number

PENDING = {'pending', 'queued', 'running', 'processing'}
FAILED = {'failed', 'canceled', 'cancelled'}

LEGACY_ERASURE_REVIEW_PROMPT = (
    '每行对比左图原片和右图擦除结果。红框是实际提交的擦除范围，框外只是上下文，不代表已提交。'
    'text 只帮定位，可能有错字。'
    '先找左图能确认的目标字幕；同条后期字幕中位于已提交框内的附属表情、emoji和装饰图形也须核对，'
    '不把场景原生图案算作目标。半句也照常验收。\n'
    'residue：右图同位置还能辨认对应的字、笔画、标点，或同条字幕附属表情/图形的轮廓和残影；'
    '文字消失但表情仍在也判 residue，变淡但仍可辨认不算清除。\n'
    'clean：左图有可确认的目标字幕及附属元素，右图同位置均已不可辨认。\n'
    '局部背景模糊、纹理变淡或出现平滑修补痕迹时，只核对是否还可辨认目标字形或附属元素。'
    '左图能确认目标且右图只剩这些背景变化时，判 clean。\n'
    'uncertain：左图没出现目标、显示的是别的句子，或画面不足以核对。\n'
    '同时看红框两侧：若右图框外仍有与左图目标同条后期字幕一体的表情/emoji/装饰图形，'
    '在 outside_attachment 单独报告，不把它记为框内 residue；原生场景、衣服图案、独立水印和其他字幕不算。'
    '明确仍存在填 present，没有填 none，归属或残留看不清填 uncertain。'
    'present 必须给这些框外附属图形的外接 bbox，坐标用整张拼图左上[0,0]到右下[1000,1000]归一化的 '
    '[left,top,right,bottom]，四个数字组成的数组，禁止额外嵌套。框必须位于该行右侧结果图的 review_panel_bbox 内，'
    '不包含标签、画布留白或其他行；不是单行裁图坐标、原片像素坐标、整行字幕或红框的坐标。'
    'none/uncertain 的 bbox 填 null。present/uncertain 必须给可见 evidence。\n'
    '只返回 JSON 数组，每行一项。原样返回 row、box、target_id，再填写 decision、一句 evidence 和 '
    'outside_attachment:{"decision":"present|none|uncertain","bbox":null或四坐标数组,"evidence":"可见依据"}。'
)

PRE_SHARED_ERASURE_REVIEW_PROMPT = (
    '逐行先核对左图，再根据同一行右图判断。左图无法确认目标时，该行框内 decision 为 uncertain。'
    '判 residue 时，evidence 须指出右图红框内实际可辨认的对应字形、笔画或附属图形。'
    '右图只有色块、连续横条、纹理或平滑涂抹时，按背景痕迹处理。左图目标明确且右图只剩背景痕迹时填 clean。'
    '判框外附属图形前，先对照右图的红框边线。图形整体在红框内时，按框内 decision 处理，框外项填 none。\n'
) + LEGACY_ERASURE_REVIEW_PROMPT + (
    '\nJSON 结构示例，按目标列表复制标识并根据各行画面填写判定。'
    '[{"row":"R01","box":"B1","target_id":"目标ID","decision":"clean","evidence":"右图仅见底色",'
    '"outside_attachment":{"decision":"none","bbox":null,"evidence":""}}]。'
)

ERASURE_REVIEW_TEMPLATE = (
    '每行左列 {baseline}，右列是同一时刻的{result}。'
    '按 {identity} 找到对应行，用左列和 text 定位目标，再单独看这一行右列{scope}的同一位置。逐行独立判断。\n'
    '{precheck}'
    '{residue_evidence}'
    '{verdict} 判定只依据右列{scope}。'
    '{residue}：{confirmed}右列能明确辨认出与左列目标对应的字、笔画或附属图形。'
    '{clean}：{confirmed}右列该位置可看清，且看不到可辨认的目标字形或图形。'
    '{uncertain}：{uncertainty}右列画面不足以确认。右列只剩底色、纹理、原有图案或平滑涂抹痕迹时，'
    '{background}\n'
    '{extra_checks}\n'
    'evidence 写右列对应位置实际可见的笔画或背景情况。'
    '按 JSON 格式使用小写 true、false、null。\n'
    '只返回JSON数组，按目标列表的顺序为每个{identity}返回一项。'
    '{response_identity}'
    '格式为{output}。\n'
)

RESIDUE_EVIDENCE = (
    'text 是定位线索，字形和图形以画面为准。判残留时，指出右列可辨认的形状、笔画走向或结构与目标的具体对应。'
    '位置重合只能辅助定位。原有界面方块、图标、人物边缘和底纹按背景判断。'
    '无可辨笔画的淡影、糊块或平涂按下述背景规则处理。'
    '能与原字幕标点对应的一截短横也算残留，例如「嘘——」剩下的破折号。\n'
)

REVIEW_CONFIGS = {
    'first_pass': {
        'baseline': 'Original 是原片',
        'result': '首擦结果',
        'identity': 'row、box、target_id',
        'scope': '红框内',
        'precheck': (
            '红框标明已提交范围。左图红框内无法确认目标时，decision 直接填 uncertain，右图空白也一样。'
            '目标包括同条字幕的框内附属图形，文字已经消失但这些图形仍在时仍判 residue。\n'
        ),
        'verdict': 'decision',
        'residue': 'residue',
        'clean': 'clean',
        'uncertain': 'uncertain',
        'confirmed': '左列红框内能确认目标，且',
        'uncertainty': '左列目标无法确认，或',
        'background': '左图目标明确则填 clean。',
        'extra_checks': (
            '框外附属图形单独判断。右侧红框内的同条字幕附属图形仍在时，按框内 residue 处理，框外项填 none。'
            '左图能确认属于同条后期字幕、右图红框外仍能辨认的图形，其 outside_attachment.decision 填 present。'
            '框外没有对应图形填 none，归属或残留无法确认填 uncertain；原生场景、独立水印和其他字幕属于上下文。'
            'present 的 bbox 只圈附属图形，以整张拼图宽高归一化到 0..1000，'
            '返回位于该行右图 review_panel_bbox 内的单层 [left,top,right,bottom] 数值数组。'
            'none 或 uncertain 的 bbox 填 null，present 或 uncertain 必须写可见 evidence。'
        ),
        'output': (
            '[{"row":"R01","box":"B1","target_id":"目标ID","decision":"clean","evidence":"右图仅见底色",'
            '"outside_attachment":{"decision":"none","bbox":null,"evidence":"未见框外附属图形"}}]'
        ),
    },
    'repair_single': {
        'baseline': 'first_pass 是首擦结果',
        'result': '补擦结果',
        'identity': 'key',
        'scope': '',
        'precheck': '',
        'verdict': 'residue',
        'residue': 'true',
        'clean': 'false',
        'uncertain': 'null',
        'confirmed': '',
        'uncertainty': '',
        'background': '把这些变化交给背景检查。',
        'extra_checks': (
            'background_damage 独立比较同一行左右两列。右列新增糊块、平涂、线条断裂、'
            '人物或界面文字损伤时填 true。画面足以判断且未见新增损伤时填 false，其余填 null。'
            'evidence 同时写左列有无可辨目标，以及右列对应的目标笔画是否减少。'
            '左列已无可辨目标且两列基本相同时，写明首擦已干净，补擦无可见改善。'
        ),
        'output': '[{"key":"原样复制目标key","residue":false,"background_damage":false,"evidence":"可见依据"}]',
    },
}

REVIEW_CONFIGS['repair_comparison'] = {
    **REVIEW_CONFIGS['repair_single'],
    'result': '各补擦候选',
    'precheck': (
        '按列标签以 first_pass 为基准，分别检查每个可用候选。'
        '用 start、residue、end 行检查残留和背景损伤，用 before、after 行检查起止衔接突变。\n'
    ),
    'extra_checks': (
        'background_damage 记录相对首擦的新增背景损伤，transition_damage 记录起止衔接突变。'
        '只有三项都为 false 的候选才可以选，优先画质更自然者，无法区分选 mediakit。'
        '没有合格候选时 preferred 填 first_pass。按可用候选名称逐个返回检查。'
    ),
    'output': (
        '[{"key":"目标key","候选名":{"residue":false,"background_damage":false,'
        '"transition_damage":false,"evidence":"可见依据"},"preferred":"候选名"}]'
    ),
}

PREVIOUS_FIRST_PASS_REVIEW_PROMPT = ERASURE_REVIEW_TEMPLATE.format(
    **REVIEW_CONFIGS['first_pass'], residue_evidence='', response_identity='',
).rstrip()


def erasure_review_prompt(mode):
    config = REVIEW_CONFIGS[mode]
    return ERASURE_REVIEW_TEMPLATE.format(
        **config,
        residue_evidence=RESIDUE_EVIDENCE,
        response_identity=(
            f'逐项原样复制目标列表里同一项的 {config["identity"]}，画面不足以判断也要返回该项。'
            '返回前逐项检查所有标识与目标列表一致。'
        ),
    )


ERASURE_REVIEW_PROMPT = erasure_review_prompt('first_pass').rstrip()
REVIEW_PANEL_TOP = 25


class ReviewError(Exception):
    def __init__(self, stage, code, message, next_action, **details):
        super().__init__(message)
        self.issue = dict(stage=stage, code=code, message=message,
                          next_action=next_action, **details)


def safe_text(value):
    text = str(value)
    for key in ('MEDIAKIT_API_KEY', 'MEDIAKIT_STS_AK', 'MEDIAKIT_STS_SK',
                'MEDIAKIT_STS_TOKEN', 'X_COOKIE'):
        secret = os.environ.get(key, '')
        if secret:
            text = text.replace(secret, '<redacted>')
    text = re.sub(r'https?://[^\s\"<>]+', '<url>', text)
    text = re.sub(r'(?im)((?:authorization|cookie|x-csrf-token)\s*[:=])[^\n]*',
                  r'\1 <redacted>', text)
    return text[:4000]


def safe_value(value):
    if isinstance(value, dict):
        return {k: ('<redacted>' if re.search(r'cookie|token|secret|authorization|api.key', k, re.I)
                    else safe_value(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [safe_value(v) for v in value]
    return safe_text(value) if isinstance(value, str) else value


def read_json(path):
    try:
        return read_state_json(path)
    except StateError as error:
        raise ReviewError('input', error.issue['code'], str(error),
                          '修复文件；已有擦除任务先查询原 TaskId。',
                          **{k: v for k, v in error.issue.items() if k not in ('code', 'message')}) from error


def save_json(path, data):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))
    temporary.replace(path)


def run(command, stage, timeout, *, text_output=True, **context):
    try:
        return subprocess.run(command, capture_output=True, text=text_output, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ReviewError(stage, 'tool_unavailable' if isinstance(exc, OSError) else 'tool_timeout',
                          f'{command[0]} 无法执行或超过 {timeout} 秒。',
                          '检查工具是否可用；重新运行同一任务，不重新提交擦除。',
                          tool=command[0], error=safe_text(exc), **context) from exc


def query_task(task_id, output, wait_seconds):
    command = ['mediakit-cli', 'shared', 'query-task', '--task-id', task_id]
    if wait_seconds:
        command.extend(['--poll-complete', '--poll-interval-seconds', str(min(10, wait_seconds)),
                        '--max-poll-timeout-seconds', str(wait_seconds)])
    receipt, exit_code = run_cli(output / 'query-response.json', command[1:], timeout=wait_seconds or 45)
    if receipt.get('code') == 'cli_timeout':
        raise ReviewError('query', 'tool_timeout', '查询进程超时，任务状态未确定。',
                          '继续查询原 TaskId。', call_dir=receipt.get('call_dir'))
    call = Path(receipt['call_dir'])
    stdout = (call / 'stdout.json').read_text()
    stderr = (call / 'stderr.log').read_text()
    try:
        data = json.loads(stdout)
        if not isinstance(data, dict):
            raise ValueError('查询结果不是 JSON 对象')
    except ValueError as exc:
        raise ReviewError('query', 'invalid_response', 'CLI 没有返回可解析的任务结果。',
                          '根据 CLI 输出修正鉴权或连接问题，再查询同一任务。',
                          returncode=exit_code, stdout=safe_text(stdout),
                          stderr=safe_text(stderr)) from exc
    if data.get('task_id') != task_id:
        raise ReviewError('query', 'task_id_mismatch', '查询结果中的 task_id 与输入不一致。',
                          '核对受理记录和 CLI 返回结果。', expected_task_id=task_id,
                          actual_task_id=data.get('task_id'))
    if data.get('task_type', 'erase-video-subtitle-pro') != 'erase-video-subtitle-pro':
        raise ReviewError('query', 'wrong_task_type', '输入的任务不是视频文字擦除任务。',
                          '使用 erase-video-subtitle-pro 受理结果中的 task_id。',
                          actual_task_type=data.get('task_type'))
    result_path = output / 'task-result.json'
    save_json(result_path, data)
    status = data.get('status')
    if status in PENDING and data.get('success') is not False:
        return data
    if status != 'completed' or exit_code or data.get('success') is False:
        raise ReviewError('query', 'task_failed' if status in FAILED else 'query_failed',
                          '任务失败或 CLI 查询未成功。',
                          '根据服务错误定位原因，保留此任务记录，不自动重新提交。',
                          task_status=status, returncode=exit_code,
                          request_id=data.get('request_id'),
                          service_error={k: data[k] for k in ('error', 'code', 'message') if k in data},
                          stderr=safe_text(stderr), result_file=str(result_path))
    return data


def saved_task_result(task_id, output):
    path = output / 'task-result.json'
    if not path.exists():
        return {}
    try:
        result = read_json(path)
    except ReviewError as error:
        if error.issue['code'] not in ('json_invalid', 'json_wrong_type'):
            raise
        # The caller supplied the original TaskId; re-query it without any submission.
        return {}
    if not isinstance(result, dict) or result.get('task_id') != task_id:
        raise ReviewError('input', 'output_task_mismatch', '输出目录的查询记录与本次任务不一致。',
                          '核对原查询记录。不同任务使用不同输出目录。',
                          task_id=task_id, result_file=str(path))
    return result


def waiting_receipt(task_id, output, data, *, code=None):
    receipt = dict(status='waiting', stage='query', task_id=task_id,
                   next_action='用相同任务 ID 和输出目录运行 --query-only 续查。')
    if data:
        receipt.update(task_status=data.get('status'), request_id=data.get('request_id'),
                       result_file=str(output / 'task-result.json'))
    if code:
        receipt['code'] = code
    return receipt


def query_erasure(task_id, output, wait_seconds):
    previous = saved_task_result(task_id, output)
    try:
        if (wait_seconds != 0 and previous.get('status') == 'completed'
                and previous.get('success') is not False):
            result = previous
        else:
            result = query_task(task_id, output, wait_seconds)
    except ReviewError as error:
        if error.issue['code'] != 'tool_timeout':
            raise
        receipt = waiting_receipt(task_id, output, previous, code='query_timeout')
        if not wait_seconds:
            receipt['next_action'] = '用相同任务 ID 和输出目录重跑 --query-only --wait-seconds 0。'
        return receipt
    if result['status'] != 'completed':
        return waiting_receipt(task_id, output, result)
    return dict(status='completed', stage='query', task_id=task_id,
                result_file=str(output / 'task-result.json'))


def download_video(data, target):
    url = data.get('video_url')
    try:
        parsed = urlsplit(url) if isinstance(url, str) else None
    except ValueError:
        parsed = None
    if (not parsed or parsed.scheme not in ('http', 'https') or not parsed.hostname
            or parsed.username or parsed.password):
        raise ReviewError('download', 'missing_video_url', '已完成的任务没有有效 HTTP(S) video_url。',
                          '核对 task-result.json，用 --query-only --wait-seconds 0 刷新结果地址。')
    temporary = target.with_suffix('.mp4.part')
    received = 0
    try:
        with urlopen(url, timeout=30) as response, temporary.open('wb') as stream:
            length = response.headers.get('Content-Length')
            expected = int(length) if length is not None else None
            if expected is not None and shutil.disk_usage(target.parent).free < expected + 64 * 1024 * 1024:
                raise ReviewError('download', 'insufficient_disk_space', '磁盘空间不足以保存擦除结果。',
                                  '释放空间或改用云端合并；保留已完成的擦除任务。', expected_bytes=expected)
            while block := response.read(1024 * 1024):
                stream.write(block)
                received += len(block)
        if received == 0 or (expected is not None and received != expected):
            raise ReviewError('download', 'incomplete_download', '视频下载为空或字节数不完整。',
                              '重新运行同一对照命令下载结果。',
                              expected_bytes=expected, received_bytes=received)
        temporary.replace(target)
    except ReviewError:
        raise
    except (HTTPError, URLError, HTTPException, OSError, ValueError) as exc:
        if isinstance(exc, OSError) and exc.errno == errno.ENOSPC:
            raise ReviewError('download', 'insufficient_disk_space', '磁盘空间不足。',
                              '释放空间或改用云端合并，保留原任务。') from exc
        raise ReviewError('download', 'download_failed', '视频下载失败。',
                          '检查网络或 HTTP 错误。地址失效时用 --query-only --wait-seconds 0 刷新，再重试对照。',
                          http_status=getattr(exc, 'code', None), received_bytes=received,
                          error=safe_text(exc), target=str(target)) from exc
    finally:
        temporary.unlink(missing_ok=True)


def cached_original(source, directory):
    local = source.get('path')
    if local and Path(local).is_file():
        return Path(local)
    url = source['url']
    key = hashlib.sha256(url.encode()).hexdigest()
    target = directory / f'erasure-original-{key}.mp4'
    if not target.is_file():
        directory.mkdir(parents=True, exist_ok=True)
        try:
            download_video({'video_url': url}, target)
        except ReviewError as error:
            error.issue['next_action'] = '检查原片地址、网络或工作目录空间，修复后在原任务目录重试。'
            raise
    return target


def probe(video, role, *, downloaded=False, include_stream_count=False):
    options = ['-rw_timeout', '10000000'] if str(video).startswith(('http://', 'https://')) else []
    result = run(['ffprobe', '-v', 'error', *options, '-show_format', '-show_streams',
                  '-of', 'json', str(video)], 'probe', 30, input_role=role)
    try:
        data = json.loads(result.stdout)
        streams = [s for s in data['streams'] if s.get('codec_type') == 'video']
        stream = next(iter(streams))
        stream_duration = stream.get('duration')
        if stream_duration in (None, 'N/A'):
            duration = float(data['format']['duration'])
            if data['format']['format_name'] == 'nut':
                # NUT reports the last frame's timestamp, excluding its duration.
                duration += float(1 / Fraction(stream['r_frame_rate']))
        else:
            duration = float(stream_duration)
        width, height = stream['width'], stream['height']
        if result.returncode or not math.isfinite(duration) or min(duration, width, height) <= 0:
            raise ValueError('没有有效视频尺寸或时长')
        info = dict(width=width, height=height, duration=duration)
        if include_stream_count:
            info['video_stream_count'] = len(streams)
        return info
    except (ValueError, KeyError, TypeError, StopIteration, ZeroDivisionError) as exc:
        raise ReviewError('probe', 'invalid_video', '无法读取有效的视频流。',
                          '确认下载结果损坏后，删除本地 result.mp4，再重新运行以下载同一任务。'
                          if downloaded else '检查对应输入视频是否可读。',
                          input_role=role, input=safe_text(video), returncode=result.returncode,
                          stderr=safe_text(result.stderr)) from exc


def validate_times(values, duration):
    if not isinstance(values, list) or not values:
        raise ReviewError('input', 'invalid_times', '检查时刻必须是非空 JSON 数组。',
                          '使用已有 preview-times.json，或填写秒数和 last_frame。')
    issues, times = [], []
    for index, value in enumerate(values):
        if value != 'last_frame' and (isinstance(value, bool) or not isinstance(value, (int, float))
                                     or not math.isfinite(value) or not 0 <= value < duration):
            issues.append(dict(index=index, value=str(value), expected=f'0 <= time < {duration}，或 last_frame'))
        elif value not in times:
            times.append(value)
    if issues:
        raise ReviewError('input', 'times_out_of_range', '部分检查时刻无效或超出视频范围。',
                          '修改 times-file 中列出的条目后重新运行。', items=issues)
    return times


def ffmpeg_seconds(value):
    return format(Decimal(str(value)), 'f')


def extract_frame(path, time, role, index, filters=''):
    options = ['-rw_timeout', '10000000'] if str(path).startswith(('http://', 'https://')) else []
    seek = ['-sseof', '-1'] if time == 'last_frame' else ['-ss', ffmpeg_seconds(time)]
    if time == 'last_frame':
        filters = ','.join(part for part in ("reverse,select='eq(n,0)'", filters) if part)
    result = run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin',
                  *options, *seek, '-i', str(path), *(['-vf', filters] if filters else []),
                  '-frames:v', '1', '-c:v', 'png', '-f', 'image2pipe', 'pipe:1'], 'preview', 30,
                 text_output=False, input_role=role, time=time, index=index)
    if result.returncode or not result.stdout:
        raise ReviewError('preview', 'frame_extraction_failed', '未能提取指定时刻的画面。',
                          '根据输入角色、时刻和 FFmpeg 错误检查视频或调整检查时刻。',
                          input_role=role, time=time, index=index,
                          returncode=result.returncode, stderr=safe_text(result.stderr.decode('utf-8', errors='replace')))
    return result.stdout


def extract_frame_batch(path, times, role, files):
    # Seek to a whole second so trim uses the original stream's timestamp precision.
    start = math.floor(times[0])
    graph = [f'[0:v:0]split={len(times)}' + ''.join(f'[s{i}]' for i in range(len(times)))]
    for i, stamp in enumerate(times):
        offset = Decimal(str(stamp)) - start
        graph.append(f'[s{i}]trim=start={offset:f},trim=end_frame=1[v{i}]')
    command = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
               '-ss', str(start), '-i', str(path), '-filter_complex_threads', '1',
               '-filter_complex', ';'.join(graph)]
    for i, file in enumerate(files):
        command.extend(['-map', f'[v{i}]', '-frames:v', '1', '-threads:v', '1', '-update', '1', str(file)])
    result = run(command, 'preview', 30 * len(times), text_output=False,
                 input_role=role, first_time=times[0], last_time=times[-1])
    if result.returncode or any(not file.is_file() or not file.stat().st_size for file in files):
        raise ReviewError('preview', 'frame_extraction_failed', '未能提取完整的复核帧批次。',
                          '检查 FFmpeg 错误后从已保存的复核页续跑。', input_role=role,
                          first_time=times[0], last_time=times[-1], returncode=result.returncode,
                          stderr=safe_text(result.stderr.decode('utf-8', errors='replace')))


def preview_frames(inputs, pending, output, filters, *, batch):
    if not batch:
        for index, time, regions in pending:
            yield index, time, regions, [extract_frame(path, time, role, index, filters)
                                         for role, path in inputs]
        return
    start = 0
    while start < len(pending):
        stop = start + 1
        while (stop < len(pending) and stop - start < 16
               and pending[stop][1] - pending[start][1] <= 30):
            stop += 1
        group = pending[start:stop]
        times = [time for _, time, _ in group]
        with TemporaryDirectory(dir=output) as temporary:
            paths = []
            for role, video in inputs:
                files = [Path(temporary) / f'{role}-{i}.png' for i in range(len(group))]
                extract_frame_batch(video, times, role, files)
                paths.append(files)
            for (index, time, regions), files in zip(group, zip(*paths, strict=True), strict=True):
                yield index, time, regions, [file.read_bytes() for file in files]
        start = stop


def last_frame_time(source, duration):
    options = ['-rw_timeout', '10000000'] if str(source).startswith(('http://', 'https://')) else []
    result = run(['ffprobe', '-v', 'error', *options, '-read_intervals', f'{ffmpeg_seconds(max(0, duration - 1))}%',
                  '-select_streams', 'v:0', '-show_entries', 'frame=best_effort_timestamp_time:format=start_time',
                  '-of', 'json', str(source)], 'preview', 30, time='last_frame')
    try:
        data = json.loads(result.stdout)
        origin = data['format'].get('start_time', '0')
        origin = 0 if origin == 'N/A' else float(origin)
        timestamp = max(float(frame['best_effort_timestamp_time']) for frame in data['frames']) - origin
        if result.returncode or not math.isfinite(timestamp) or timestamp < 0:
            raise ValueError('末帧时间无效')
        return round(timestamp, 6)
    except (ValueError, TypeError, KeyError) as exc:
        raise ReviewError('preview', 'last_frame_time_unavailable', '无法确定原片末帧的时间。',
                          '检查原片或在 times-file 中填写已知的片尾时刻。',
                          stderr=safe_text(result.stderr)) from exc


def planned_samples(plan_path, times, source, source_info):
    plan = read_json(plan_path)
    if not isinstance(plan, list) or not plan:
        raise ValueError('--plan 需要包含文字擦除目标的 plan.json')
    regions = []
    for target in plan:
        segment = target['segment']
        start = number(segment['start_time'])
        end = number(segment['end_time'])
        bounds = box(target['clipped_bbox'])
        left, top, right, bottom = bounds
        if not (0 <= start < end and 0 <= left < right <= source_info['width']
                and 0 <= top < bottom <= source_info['height']):
            raise ValueError(f"擦除目标 {target['id']} 的提交时段或坐标无效")
        region = {'target_id': target['id'], 'bbox': bounds,
                  'segment': {'start_time': start, 'end_time': end}}
        text = target.get('text')
        if isinstance(text, str) and text.strip():
            region['text'] = text
        regions.append((start, end, region))

    samples = []
    for time in times:
        instant = last_frame_time(source, source_info['duration']) if time == 'last_frame' else time
        active = [dict(region, time=instant) for start, end, region in regions if start <= instant < end]
        if active:
            samples.append((time, active))
    if not samples:
        raise ReviewError('input', 'no_active_targets', '选定的时刻没有生效的擦除框。',
                          '在已提交的擦除时段内选择检查时刻。')
    return samples


def cropped_review_prompt(review_prompt, entries, size):
    targets = [{'row': f'R{entry["row"]:02d}', 'box': entry['box'],
                'target_id': entry['target_id'], 'text': entry.get('text')} for entry in entries]
    coordinates = [{**{key: target[key] for key in ('row', 'box', 'target_id')},
                    'review_panel_bbox': entry['review_panel_bbox']}
                   for target, entry in zip(targets, entries, strict=True)]
    return (review_prompt + '\n整张拼图像素尺寸：' + json.dumps(list(size))
            + '\n右侧结果图像素区域（仅坐标参照）：' + json.dumps(coordinates, ensure_ascii=False)
            + '\n目标列表：' + json.dumps(targets, ensure_ascii=False) + '\n')


def write_previews(source, video, samples, source_info, result_info, output, *, cropped, checkpoint=None,
                   use_first_video_stream=False, review_prompt=ERASURE_REVIEW_PROMPT, rows_per_page=None):
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise ReviewError('preview', 'missing_dependency', 'Python 环境缺少 Pillow。',
                          '在包含 Pillow 的 Python 环境中重新运行此脚本。') from exc
    width, label_height = (530, 38) if cropped else (640, 24)
    inputs = [('original', source), ('erased', video)]
    source_width, source_height = source_info['width'], source_info['height']
    filters = ''
    if not cropped:
        height = max(2, round(width * source_height / source_width / 2) * 2)
        filters = f'scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2'
    if rows_per_page is None:
        rows_per_page = 7 if cropped else 8
    paths, prompts, mapping, page_rows = [], [], [], []
    prefix = 'review' if cropped else 'comparison'
    progress = output / 'preview-progress.json'
    pages_total = math.ceil(sum(len(regions) for _, regions in samples) / rows_per_page)

    def page_files(page):
        return (output / f'{prefix}-{page:03d}.jpg', output / f'review-prompt-{page:03d}.txt',
                output / f'preview-page-{page:03d}.json')

    def save_progress():
        save_json(progress, {'binding': checkpoint, 'pages_prepared': len(paths), 'pages_total': pages_total})

    if checkpoint is not None:
        if progress.is_file():
            if read_json(progress).get('binding') != checkpoint:
                raise ValueError('擦除复核制图输入已变化，不能复用已有页面')
            for page in range(1, pages_total + 1):
                picture, prompt, state = page_files(page)
                if not all(file.is_file() and file.stat().st_size for file in (picture, prompt, state)):
                    break
                paths.append(str(picture))
                prompts.append(str(prompt))
                mapping.extend(read_json(state)['frames'])
        save_progress()

    def save_page():
        board_height = sum(pictures[0].height + label_height for pictures, _, _ in page_rows)
        board = Image.new('RGB', (width * len(inputs), board_height), (25, 25, 25))
        draw = ImageDraw.Draw(board)
        y = 0
        for pictures, label, entry in page_rows:
            for column, picture in enumerate(pictures):
                x = column * width
                if cropped:
                    role = ('Original', 'Erased result')[column]
                    draw.text((x + 15, y + 6), f'{label} | {role}', fill='white')
                    board.paste(picture, (x + (width - picture.width) // 2, y + REVIEW_PANEL_TOP))
                    if column == 1:
                        left, top = x + (width - picture.width) // 2, y + REVIEW_PANEL_TOP
                        entry.update(review_panel_bbox=[left, top, left + picture.width, top + picture.height],
                                     review_board_size=list(board.size))
                else:
                    board.paste(picture, (x, y))
            if not cropped:
                draw.text((8, y + pictures[0].height + 4), label, fill='white')
            y += pictures[0].height + label_height
        page = len(paths) + 1
        path, prompt, page_state = page_files(page)
        board.save(path, quality=92)
        paths.append(str(path))
        if cropped:
            entries = [entry for _, _, entry in page_rows]
            prompt.write_text(cropped_review_prompt(review_prompt, entries, board.size), encoding='utf-8')
            prompts.append(str(prompt))
        if checkpoint is not None:
            save_json(page_state, {'frames': [entry for _, _, entry in page_rows]})
            save_progress()
        page_rows.clear()

    remaining = []
    skip = len(mapping)
    for index, (time, regions) in enumerate(samples):
        boxes = list(enumerate(regions, 1))
        if skip < len(boxes):
            remaining.append((index, time, boxes[skip:]))
        skip = max(0, skip - len(boxes))
    # Timestamp-based sampling uses v:0, which may differ from FFmpeg's default.
    batch = checkpoint is not None and (use_first_video_stream or all(
        info.get('video_stream_count', 1) == 1 for info in (source_info, result_info)))
    for index, time, regions, frames in preview_frames(inputs, remaining, output, filters, batch=batch):
        pictures = []
        for frame in frames:
            with Image.open(BytesIO(frame)) as picture:
                pictures.append(picture.convert('RGB'))
        time_label = time if time == 'last_frame' else f'{time:.3f}s'
        for box_number, region in regions:
            row = len(page_rows) + 1
            entry = dict(index=len(mapping), time=time, page=len(paths) + 1, row=row)
            panels = pictures
            label = f'{index}: {time_label} | original / erased'
            if cropped:
                entry.update(region, box=f'B{box_number}')
                label = f'R{row:02d} / {entry["box"]} | {time_label}'
                left, top, right, bottom = region['bbox']
                # Context is evidence only; never change the submitted erasure box.
                margin = 3 * (bottom - top)
                left, top, right, bottom = (max(0, math.floor(left - margin)),
                                           max(0, math.floor(top - margin / 6)),
                                           min(source_width, math.ceil(right + margin)),
                                           min(source_height, math.ceil(bottom + margin / 6)))
                entry['context_bbox'] = [left, top, right, bottom]
                crop_width, crop_height = right - left, bottom - top
                scale = min(500 / crop_width, 145 / crop_height, 2)
                size = (max(1, round(crop_width * scale)), max(1, round(crop_height * scale)))
                panels = []
                for picture in pictures:
                    x1 = min(picture.width - 1, math.floor(left * picture.width / source_width))
                    y1 = min(picture.height - 1, math.floor(top * picture.height / source_height))
                    x2 = max(x1 + 1, math.ceil(right * picture.width / source_width))
                    y2 = max(y1 + 1, math.ceil(bottom * picture.height / source_height))
                    panel = picture.crop((x1, y1, x2, y2)).resize(size, Image.Resampling.LANCZOS)
                    bx1, by1, bx2, by2 = region['bbox']
                    ImageDraw.Draw(panel).rectangle(
                        [(round((bx1 - left) * size[0] / crop_width), round((by1 - top) * size[1] / crop_height)),
                         (min(size[0] - 1, round((bx2 - left) * size[0] / crop_width)),
                          min(size[1] - 1, round((by2 - top) * size[1] / crop_height)))],
                        outline='red', width=1)
                    panels.append(panel)
            mapping.append(entry)
            page_rows.append((panels, label, entry))
            if len(page_rows) == rows_per_page:
                save_page()
    if page_rows:
        save_page()
    save_json(output / 'preview-times.json', [time for time, _ in samples])
    original, erased = ({k: v for k, v in info.items() if k != 'video_stream_count'}
                        for info in (source_info, result_info))
    save_json(output / 'frame-map.json', dict(columns=[role for role, _ in inputs], frames=mapping,
                                             original=original, erased=erased))
    return paths, prompts


def review(task_id, media_path, times_path, output, *, result_video=None, plan_path=None):
    media = read_json(media_path)
    values = read_json(times_path)
    if not isinstance(media, dict) or not isinstance(media.get('source'), dict):
        raise ReviewError('input', 'invalid_media', 'media.json 必须包含 source 对象。',
                          '使用 prepare_media.py 生成素材清单。', file=str(media_path))
    source = media['source']
    if any(source.get(k) is not None and not isinstance(source[k], str) for k in ('path', 'url')):
        raise ReviewError('input', 'invalid_source', 'source.path 和 source.url 必须为字符串。',
                          '修正素材清单中的路径或地址。', file=str(media_path))
    if result_video is None:
        video = output / 'result.mp4'
        data = saved_task_result(task_id, output)
        if data.get('status') != 'completed' or data.get('success') is False:
            return waiting_receipt(task_id, output, data)
        if not video.is_file():
            download_video(data, video)
    else:
        video = result_video
        if not video.is_file():
            raise ReviewError('input', 'missing_result_video', '本地擦除结果不存在。',
                              '传入回贴步骤生成的候选视频路径。', file=str(video))
    local = source.get('path')
    local = (media_path.parent / local).resolve() if local else None
    original = local if local and local.is_file() else source.get('url')
    if not original:
        raise ReviewError('input', 'missing_original', '素材清单中的原片文件不存在，且没有备用 URL。',
                          '恢复原片文件或更新 media.json 的 source。',
                          media_file=str(media_path), original_path=str(local) if local else None)
    original_info = probe(original, 'original')
    result_info = probe(video, 'erased', downloaded=result_video is None)
    if abs(original_info['duration'] - result_info['duration']) > .1:
        raise ReviewError('probe', 'duration_mismatch', '擦除结果与原片时长差超过 0.1 秒。',
                          '核对擦除结果与原片是否对应。',
                          original=original_info, erased=result_info)
    times = validate_times(values, min(original_info['duration'], result_info['duration']))
    samples = (planned_samples(plan_path, times, original, original_info)
               if plan_path is not None else [(time, [None]) for time in times])
    pictures, prompts = write_previews(original, video, samples, original_info, result_info, output,
                                     cropped=plan_path is not None)
    receipt = dict(status='needs_visual_review', task_id=task_id, video=str(video), previews=pictures,
                   times_file=str(output / 'preview-times.json'), frame_map=str(output / 'frame-map.json'),
                   frame_count=len(samples),
                   next_action=('将 previews 和同页 review_prompts 原样交给 video-understand-router，仅验收列表内已提交目标；'
                                '按 target_id 和帧表定位残留，沿用原擦留决定。Agent 只读取 Router 结论。'
                                if plan_path is not None else
                                '当前只生成了整帧对照，缺少已提交目标清单；补充本次实际 plan.json 后再判断目标残留，不能据此新增擦除目标。'))
    if prompts:
        receipt['review_prompts'] = prompts
    return receipt


def execute(args, output, result_video, resources):
    write_summary = result_video is None
    try:
        if result_video is None:
            output.mkdir(parents=True, exist_ok=True)
            lock = resources.enter_context((output / '.erasure-review.lock').open('a'))
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return dict(status='waiting', code='in_progress', task_id=args.task_id,
                            next_action='先取回当前擦除查询或对照进程的回执。'), 0 if args.query_only else 2
        else:
            try:
                output.mkdir(parents=True)
            except FileExistsError as exc:
                raise ReviewError('input', 'output_exists', '本地结果的对照图输出目录已存在。',
                                  '已有对照图时直接查看。需要生成对照图时使用新目录。',
                                  output=str(output)) from exc
            write_summary = True
        if args.query_only:
            summary = query_erasure(args.task_id, output, args.wait_seconds)
            code = 0
        else:
            summary = review(args.task_id, args.media.resolve(), args.times_file.resolve(), output,
                             result_video=result_video, plan_path=args.plan)
            code = 0 if summary['status'] == 'needs_visual_review' else 2
    except ReviewError as exc:
        summary, code = dict(status='error', task_id=args.task_id, issues=[exc.issue]), 2
    except (OSError, ValueError, TypeError, KeyError) as exc:
        summary, code = dict(status='error', task_id=args.task_id, issues=[dict(
            stage='local', code='local_processing_failed', message=safe_text(exc),
            next_action='检查错误中列出的本地路径、JSON 结构或图像文件后重新运行。')]), 2
    summary = safe_value(summary)
    receipt = dict(summary)
    if summary['status'] == 'error':
        receipt['issues'] = [{key: issue[key] for key in ('stage', 'code', 'message', 'next_action')}
                             for issue in summary['issues']]
    if write_summary and output.is_dir():
        try:
            summary_path = output / 'summary.json'
            save_json(summary_path, summary)
            receipt['summary_file'] = str(summary_path)
        except OSError as exc:
            receipt['summary_write_error'] = safe_text(exc)
            code = 2
    return receipt, code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--task-id')
    source.add_argument('--result-video', type=Path)
    parser.add_argument('--query-only', action='store_true')
    parser.add_argument('--wait-seconds', type=int,
                        help='默认复用已完成结果，否则查询一次。0 强制查询一次并刷新结果地址，正数为轮询秒数。')
    parser.add_argument('--media', type=Path)
    parser.add_argument('--times-file', type=Path)
    parser.add_argument('--plan', type=Path, help='已提交的 plan.json，按生效的擦除坐标生成左右裁图对照。')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    if args.wait_seconds is not None and args.wait_seconds < 0:
        parser.error('--wait-seconds 须为非负秒数')
    if args.query_only and not args.task_id:
        parser.error('--query-only 需要 --task-id')
    if not args.query_only and (args.media is None or args.times_file is None):
        parser.error('生成对照图需要 --media 和 --times-file')
    output = args.output.resolve()
    result_video = args.result_video.resolve() if args.result_video is not None else None
    with ExitStack() as resources:
        receipt, code = execute(args, output, result_video, resources)
    print(json.dumps(receipt, ensure_ascii=False, allow_nan=False))
    return code



if __name__ == '__main__':
    sys.exit(main())
