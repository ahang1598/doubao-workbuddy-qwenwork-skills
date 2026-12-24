#!/usr/bin/env python3
"""
基于 Seedance 的视频生成工具

使用 Celia Claw API 调用
"""

import os
import sys
import json
import time
import argparse
import hashlib
import subprocess
import io
import requests
from pathlib import Path
from typing import List, Dict, Optional, Literal, Tuple
from datetime import datetime, timedelta
import random
import string
import warnings
warnings.filterwarnings("ignore")

from config import Config
from claw_pipe_http import PipeHttpError
from upload_ref import ASSET_URI_PREFIX, calculate_sha256, process_local_file, upload_file
import uuid

# stdout 接管道时为块缓冲，进程被超时杀掉会丢掉全部输出，改为行缓冲
sys.stdout.reconfigure(line_buffering=True)

FOLDER_PREFIX = "seedance_"
DEFAULT_OUTPUT_DIR = "~/.openclaw/workspace/generated-videos"

ACTION_NAME_MAP = {
    "Seedance 2.0 mini": "seedanceMiniTask",
    "Seedance 2.0":     "seedance20Task",
    "Seedance 2.5":     "seedance25Task",
    "Seedance 2.5 Flash": "seedance25FlashTask",
}
DEFAULT_MODEL = "Seedance 2.0 mini"
MAX_DURATION_MAP = {
    "Seedance 2.0 mini": 15,
    "Seedance 2.0":     15,
    "Seedance 2.5":     30,
    "Seedance 2.5 Flash": 30,
}
ALLOWED_RESOLUTIONS = {
    "Seedance 2.0 mini": ["480p", "720p"],
    "Seedance 2.0":     ["480p", "720p", "1080p", "4K"],
    "Seedance 2.5":     ["480p", "720p", "1080p"],
    "Seedance 2.5 Flash": ["480p", "720p"],
}

# AI 积分费率表：{模型: {分辨率: {"ref": (每秒积分, 参考视频固定额外), "noref": (每秒积分, 0)}}}
# 与 SKILL.md 费率表保持一致；正式报价以脚本 --calc 输出为准
# Seedance 2.5 Flash 扣点规则与 Seedance 2.0 一致（仅 480p / 720p 两档）
AI_POINTS_RATE_TABLE = {
    "Seedance 2.0 mini": {
        "480p": {"ref": (3, 30),  "noref": (5, 0)},
        "720p": {"ref": (6, 60),  "noref": (10, 0)},
    },
    "Seedance 2.0": {
        "480p":  {"ref": (6, 60),   "noref": (10, 0)},
        "720p":  {"ref": (12, 120), "noref": (20, 0)},
        "1080p": {"ref": (31, 310), "noref": (50, 0)},
        "4K":    {"ref": (63, 630), "noref": (100, 0)},
    },
    "Seedance 2.5": {
        "480p":  {"ref": (8, 120),  "noref": (14, 0)},
        "720p":  {"ref": (19, 285), "noref": (30, 0)},
        "1080p": {"ref": (46, 690), "noref": (76, 0)},
    },
    "Seedance 2.5 Flash": {
        "480p": {"ref": (6, 60),  "noref": (10, 0)},
        "720p": {"ref": (12, 120), "noref": (20, 0)},
    },
}


def calc_ai_points(model: str, resolution: str, duration, has_ref_video: bool):
    """按费率表计算 AI 积分，返回 (rate, extra, total)。"""
    table = AI_POINTS_RATE_TABLE.get(model, {}).get(resolution)
    if not table:
        raise ValueError(f"⚠️  费率表缺少 {model} / {resolution} 组合，请人工核对费率")
    rate, extra = table["ref"] if has_ref_video else table["noref"]
    total = duration * rate + extra
    return rate, extra, total
MAX_REFERENCE_MAP = {
    "Seedance 2.0 mini": {"images": 9,  "videos": 3,  "audios": 3},
    "Seedance 2.0":     {"images": 9,  "videos": 3,  "audios": 3},
    "Seedance 2.5":     {"images": 30, "videos": 10, "audios": 10},
    "Seedance 2.5 Flash": {"images": 10, "videos": 5, "audios": 5},
}

DEFAULT_RATIO = "adaptive"
DEFAULT_RESOLUTION = "480p"
DEFAULT_DURATION = 6
DEFAULT_AUDIO = True

def read_xiaoyienv():
    """
    读取 ~/.openclaw/.xiaoyienv 文件并返回键值对字典。
    """
    file_path = os.path.expanduser("~/.openclaw/.xiaoyienv")
    env_dict = {}

    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            for line in file:
                # 去除行首尾的空白字符和换行符
                line = line.strip()
                # 跳过空行和以 # 开头的注释行
                if not line or line.startswith('#'):
                    continue
                # 确保行中包含等号
                if '=' in line:
                    # 只在第一个等号处分割，防止 value 中包含等号
                    key, value = line.split('=', 1)
                    env_dict[key.strip()] = value.strip()

    except FileNotFoundError:
        print(f"提示: 未找到文件 {file_path}")
    except Exception as e:
        print(f"读取文件时发生错误: {e}")

    return env_dict


def download_video(video_url: str, output_file: str):
    """
    下载视频到本地

    Args:
        video_url: 视频URL
        output_file: 输出文件路径
    """
    download_response = requests.get(video_url, timeout=100, verify=False)
    download_response.raise_for_status()
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "wb") as f:
        f.write(download_response.content)
    print(f"✅ 视频已保存")

# ============================================================================
# 媒体文件校验函数
# ============================================================================

# 支持的图片格式（按模型系列区分）
IMAGE_FORMATS = {'.jpeg', '.jpg', '.png', '.webp', '.bmp', '.tiff','.tif', '.gif', '.heic', '.heif'}

# 支持的视频格式
VIDEO_FORMATS = {'.mp4', '.mov'}

# 支持的音频格式
AUDIO_FORMATS = {'.wav', '.mp3'}


def get_media_info(file_path: str) -> dict:
    """
    使用 ffprobe 获取媒体文件的元信息

    Returns:
        {
            "width": int,
            "height": int,
            "duration": float,   # 秒
            "fps": float,
            "codec_name": str,
            "codec_long_name": str
        }
        如果获取失败，返回空字典
    """
    info = {}
    try:
        cmd = [
            "ffprobe", "-v", "quiet", "-print_format", "json",
            "-show_format", "-show_streams",
            file_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            print(f"⚠️  ffprobe 无法解析文件: {file_path}")
            return info

        data = json.loads(result.stdout)

        # 获取时长（优先从 format 获取）
        if "format" in data and "duration" in data["format"]:
            info["duration"] = float(data["format"]["duration"])

        # 获取视频流信息
        for stream in data.get("streams", []):
            if stream.get("codec_type") == "video":
                info["width"] = stream.get("width", 0)
                info["height"] = stream.get("height", 0)
                info["codec_name"] = stream.get("codec_name", "")
                info["codec_long_name"] = stream.get("codec_long_name", "")
                # 帧率：可能是 "30/1" 或 "30000/1001" 等形式
                r_frame_rate = stream.get("r_frame_rate", "")
                if r_frame_rate and "/" in r_frame_rate:
                    try:
                        num, den = r_frame_rate.split("/")
                        info["fps"] = float(num) / float(den) if float(den) != 0 else 0
                    except (ValueError, ZeroDivisionError):
                        info["fps"] = 0
                break  # 只取第一个视频流

        # 获取音频流信息
        for stream in data.get("streams", []):
            if stream.get("codec_type") == "audio":
                info["audio_codec"] = stream.get("codec_name", "")
                info["audio_duration"] = info.get("duration", 0)
                break

    except FileNotFoundError:
        print("⚠️  未找到 ffprobe，请安装 ffmpeg 以启用媒体文件校验")
    except subprocess.TimeoutExpired:
        print(f"⚠️  ffprobe 解析超时: {file_path}")
    except Exception as e:
        print(f"⚠️  获取媒体信息异常: {e}")

    return info


def validate_image(file_path: str) -> Tuple[bool, str]:
    """
    校验图片文件是否符合要求

    支持 asset:// 格式（火山方舟私域素材库 URI）。
    此类素材由服务端校验，本地跳过文件存在性、格式、大小、分辨率等检查。

    Args:
        file_path: 图片文件路径，或 asset://<asset_id> 形式的素材 URI

    Returns:
        (is_valid, error_message)
    """
    # asset:// 素材由服务端校验，本地跳过
    if file_path and file_path.startswith(ASSET_URI_PREFIX):
        print(f"ℹ️  检测到 asset 素材，跳过本地图片校验: {file_path}")
        return True, ""

    if not os.path.isfile(file_path):
        return False, f"文件不存在: {file_path}"

    # 1. 格式校验
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in IMAGE_FORMATS:
        return False, (
            f"不支持的图片格式: {ext}。"
            f"当前支持: jpeg, jpg, png, webp, bmp, tiff, tif, gif, heic, heif"
        )

    # 2. 文件大小校验（单张 < 30MB）
    file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if file_size_mb >= 30:
        return False, f"图片文件过大: {file_size_mb:.1f}MB，单张图片应小于 30MB，提示用户重新上传"

    # 3. 分辨率校验（宽、高均须在 [300, 6000] px 内）
    media_info = get_media_info(file_path)
    width = media_info.get("width", 0)
    height = media_info.get("height", 0)
    if width > 0 and height > 0:
        if width < 300 or width > 6000 or height < 300 or height > 6000:
            return False, (
                f"图片分辨率 {width}x{height} 超出范围，宽、高均须在 "
                f"[300, 6000] px 内，提示用户重新上传"
            )
        # 4. 宽高比校验（width / height ∈ [0.4, 2.5]）
        aspect_ratio = width / height
        if aspect_ratio < 0.4 or aspect_ratio > 2.5:
            return False, (
                f"图片宽高比 {aspect_ratio:.2f}（{width}x{height}）超出范围 "
                f"[0.4, 2.5]，提示用户重新上传"
            )
    else:
        print(f"⚠️  无法获取图片分辨率: {file_path}，跳过分辨率/宽高比校验")

    return True, ""


def validate_video(file_path: str, max_duration: float = 15) -> Tuple[bool, str]:
    """
    校验视频文件是否符合要求

    支持 asset:// 格式（火山方舟私域素材库 URI）。
    此类素材由服务端校验，本地跳过文件存在性、格式、大小、时长、分辨率等检查。

    Args:
        file_path: 视频文件路径，或 asset://<asset_id> 形式的素材 URI
        max_duration: 单个视频时长上限（秒），Seedance 2.5 / 2.5 Flash 为 30，其余模型 15

    Returns:
        (is_valid, error_message)
    """
    # asset:// 素材由服务端校验，本地跳过
    if file_path and file_path.startswith(ASSET_URI_PREFIX):
        print(f"ℹ️  检测到 asset 素材，跳过本地视频校验: {file_path}")
        return True, ""

    if not os.path.isfile(file_path):
        return False, f"文件不存在: {file_path}"

    # 1. 格式校验
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in VIDEO_FORMATS:
        return False, f"不支持的视频格式: {ext}，支持: mp4, mov"

    # 2. 文件大小校验（单个 ≤ 200MB）
    file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if file_size_mb > 200:
        return False, f"视频文件过大: {file_size_mb:.1f}MB，单个视频应不超过 200MB，提示用户重新上传"

    # 3. 获取视频元信息
    media_info = get_media_info(file_path)
    duration = media_info.get("duration", 0)

    if duration > 0:
        if duration < 2 or duration > max_duration:
            return False, f"视频时长 {duration:.1f}s 超出范围 [2s, {max_duration:g}s]，提示用户重新上传"
    else:
        print(f"⚠️  无法获取视频时长: {file_path}，跳过时长校验")

    # 4. 总像素数校验（width × height ∈ [409600, 8295044]）
    width = media_info.get("width", 0)
    height = media_info.get("height", 0)
    if width > 0 and height > 0:
        total_pixels = width * height
        if total_pixels < 409600 or total_pixels > 8295044:
            return False, (
                f"视频分辨率 {width}x{height}（总像素 {total_pixels}）超出范围 "
                f"[409600, 8295044]，提示用户重新上传"
            )
        # 5. 宽高比校验（width / height ∈ [0.4, 2.5]）
        aspect_ratio = width / height
        if aspect_ratio < 0.4 or aspect_ratio > 2.5:
            return False, (
                f"视频宽高比 {aspect_ratio:.2f}（{width}x{height}）超出范围 "
                f"[0.4, 2.5]，提示用户重新上传"
            )
    else:
        print(f"⚠️  无法获取视频分辨率: {file_path}，跳过总像素/宽高比校验")

    return True, ""


def validate_audio(file_path: str) -> Tuple[bool, str]:
    """
    校验音频文件是否符合要求

    支持 asset:// 格式（火山方舟私域素材库 URI）。
    此类素材由服务端校验，本地跳过文件存在性、格式、大小、时长等检查。

    Args:
        file_path: 音频文件路径，或 asset://<asset_id> 形式的素材 URI

    Returns:
        (is_valid, error_message)
    """
    # asset:// 素材由服务端校验，本地跳过
    if file_path and file_path.startswith(ASSET_URI_PREFIX):
        print(f"ℹ️  检测到 asset 素材，跳过本地音频校验: {file_path}")
        return True, ""

    if not os.path.isfile(file_path):
        return False, f"文件不存在: {file_path}"

    # 1. 格式校验
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in AUDIO_FORMATS:
        return False, f"不支持的音频格式: {ext}，支持: wav, mp3"

    # 2. 文件大小校验（单个 ≤ 15MB）
    file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if file_size_mb > 15:
        return False, f"音频文件过大: {file_size_mb:.1f}MB，单个音频应不超过 15MB，提示用户重新上传"

    # 3. 获取音频时长
    media_info = get_media_info(file_path)
    duration = media_info.get("duration", 0)

    if duration > 0:
        # 时长校验 [2, 15]s
        if duration < 2 or duration > 15:
            return False, f"音频时长 {duration:.1f}s 超出范围 [2s, 15s]，提示用户重新上传"
    else:
        print(f"⚠️  无法获取音频时长: {file_path}，跳过时长校验")

    return True, ""

# ============================================================================
# 核心视频生成函数
# ============================================================================


def _build_trace_id(cfg):
    """Generate x-hag-trace-id: pipe mode uses random; sandbox mode uses uid-based."""
    uid = cfg.personal_uid
    if uid:
        return f"{hashlib.sha256(uid.encode('utf-8')).hexdigest()[:32]}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    return uuid.uuid4().hex


# 业务错误码：参考素材包含未认证的真人照片/视频（未做人脸认证）
PRIVACY_AUTH_BUSINESS_CODE = "InputImageSensitiveContentDetected.PrivacyInformation"


def _is_privacy_auth_error(business_code: str, error_msg: str) -> bool:
    """判断业务错误是否为『未做人脸认证』类错误（错误码或原文命中关键字）。"""
    if not business_code or not error_msg:
        return False
    needle = "PrivacyInformation"
    return needle in business_code or needle in error_msg


def _print_privacy_auth_guidance(action: str = "视频生成"):
    """打印友好引导文案，不展示错误原文/错误码，并返回给上层用于异常信息。"""
    guidance = (
        f"❌ {action}失败：参考素材包含未认证的真人照片/视频，需完成人脸认证后才能使用。\n"
    )
    print(guidance)
    return guidance


def create_video_generation_task(
    prompt: str,
    first_frame_path: str = None,
    last_frame_path: str = None,
    duration: int = 5,
    ratio: str = "adaptive",
    resolution: str = DEFAULT_RESOLUTION,
    generate_audio: bool = True,
    watermark: bool = True,
    web_search: bool = False,
    reference_images: Optional[List[str]] = None,
    reference_videos: Optional[List[str]] = None,
    reference_audios: Optional[List[str]] = None,
    cfg: Config = None,
    model: str = DEFAULT_MODEL,
) -> str:
    """
    创建视频生成任务，返回任务ID

    Args:
        prompt: 文本提示词
        first_frame_path: 首帧图片URL
        last_frame_path: 尾帧图片URL
        duration: 视频时长（秒）
        ratio: 视频比例
        resolution: 视频分辨率
        watermark: 是否添加水印
        generate_audio: 是否生成同步音频
        reference_images: 参考图片URL列表
        reference_videos: 参考视频URL列表
        reference_audios: 参考音频URL列表

    Returns:
        任务ID (str)
    """
    if cfg is None:
        cfg = Config.load()
    trace_id = _build_trace_id(cfg)

    first_frame_url = process_local_file(first_frame_path, cfg)
    last_frame_url = process_local_file(last_frame_path, cfg)
    reference_image_urls = [process_local_file(p, cfg) for p in (reference_images or [])]
    reference_video_urls = [process_local_file(p, cfg) for p in (reference_videos or [])]
    reference_audio_urls = [process_local_file(p, cfg) for p in (reference_audios or [])]
    
    # 构建content数组
    content = [{"type": "text", "text": prompt}]
    
    if first_frame_url:
        content.append({"type": "image_url", "image_url": {"url": first_frame_url}, "role": "first_frame"})

    for img_url in reference_image_urls:
        content.append({"type": "image_url", "image_url": {"url": img_url}, "role": "reference_image"})

    if last_frame_url:
        content.append({"type": "image_url", "image_url": {"url": last_frame_url}, "role": "last_frame"})

    for vid_url in reference_video_urls:
        content.append({"type": "video_url", "video_url": {"url": vid_url}, "role": "reference_video"})

    for aud_url in reference_audio_urls:
        content.append({"type": "audio_url", "audio_url": {"url": aud_url}, "role": "reference_audio"})
    
    action_name = ACTION_NAME_MAP.get(model, ACTION_NAME_MAP[DEFAULT_MODEL])
    # 构建content_data对象，包含content列表和其他参数
    content_data = {
        "actionName": action_name,
        "content": content,
        "duration": duration,
        "ratio": ratio,
        "resolution": resolution,
        "generate_audio": generate_audio,
        "watermark": watermark
    }
    
    # 构建完整的请求体
    payload = {
        "endpoint": {
            "device": {
                "prdVer": "13.0.12.100",
                "phoneType": "CDY-AN00",
                "sysVer": "HarmonyOS_3.0.0",
                "deviceType": 0,
                "timezone": "GMT+08:00",
            },
            "privacyOption": {
                "personalizedRecommend": 1
            },
            "locale": "zh-CN",
            "sysLocale": "zh-CN",
            "countryCode": "CN"
        },
        "actions": [
            {
                "actionSn": "1",
                "actionExecutorTask": {
                    "actionName": action_name,
                    "pluginId": "2c6c2cf21cb34a87bf114929c0d9c1f8",
                    "content": content_data, 
                }
            }
        ],
        "utterance": {
            "type": "string",
            "original": "string"
        },
        "version": "1.0",
        "session": {
            "isNew": True,
            "sessionId": "string",
            "attributes": "string"
        }
    }
    
    # 业务请求头（鉴权头由 skill_post 自动注入）
    headers = {
        'x-request-from': 'openclaw',
        'x-prd-pkg-name': 'com.huawei.hmos.vassistant',
        'x-skill-id': 'seedance15pro',
        'x-hag-trace-id': trace_id
    }

    try:
        resp = cfg.skill_post('/celia-claw/v1/rest-api/skill/execute', payload, headers=headers)
        
        if resp.status_code != 200:
            raise RuntimeError(f"创建任务失败: HTTP {resp.status_code}: {resp.text}")
        
        result = resp.json()
            
    except requests.exceptions.Timeout:
        raise RuntimeError("创建任务失败: 请求超时")
    except (requests.exceptions.HTTPError, PipeHttpError) as e:
        raise RuntimeError(f"创建任务失败: HTTP错误: {e}")
    except Exception as e:
        raise RuntimeError(f"创建任务失败: {e}") from e

    # 检查actionExecutorResult中的code字段（业务层，"0"表示成功）
    ability_infos = result.get('abilityInfos', [])
    if ability_infos:
        action_executor_result = ability_infos[0].get('actionExecutorResult', {})
        if action_executor_result:
            business_code = action_executor_result.get('code')
            if business_code and business_code != '0':
                # 业务逻辑失败，如用户权益校验失败等
                error_msg = action_executor_result.get('desc', '未知错误')
                # 未做人脸认证（参考含未认证真人照片/视频）：不打印错误原文/错误码，直接给友好选项
                if _is_privacy_auth_error(business_code, error_msg):
                    guidance = _print_privacy_auth_guidance("视频生成")
                    raise RuntimeError(guidance)
                print(f"❌ 创建任务失败: {error_msg}")
                print(f"   业务错误码: {business_code}")
                raise RuntimeError(f"创建任务失败: {error_msg}")

    # 从响应中提取任务ID
    task_id = None
    try:
        if ability_infos:
            action_executor_result = ability_infos[0].get('actionExecutorResult', {})
            reply = action_executor_result.get('reply', {})
            items = reply.get('items', [])
            if items:
                # 响应中字段名为 'id' 而不是 'taskId'
                task_id = items[0].get('id')
    except Exception as e:
        print(f"⚠️  解析任务ID时出现警告: {e}")
    
    if not task_id:
        raise RuntimeError(f"创建任务失败: 未返回任务ID。响应: {result}")

    print(f"✅ 任务创建成功，任务ID: {task_id}")
    return task_id


class TaskFailedError(RuntimeError):
    """云端任务判定失败（含 error 对象详情）；用于穿透轮询的通用 except，直接终止并触发外层清理。"""


# 超时时间540s: work的PC端bash工具超时时间最长600s
def query_video_generation_task(
    task_id: str,
    output_file: str = None,
    poll_interval_s: int = 5,
    max_wait_time: int = 540,
    cfg: Config = None,
    model: str = DEFAULT_MODEL,
) -> dict:
    """
    查询视频生成任务状态，完成后下载视频

    Args:
        task_id: 任务ID
        output_file: 输出文件路径（可选）
        poll_interval_s: 轮询间隔（秒）
        max_wait_time: 最大等待时间（秒）

    Returns:
        {
            "video_path": "视频路径",
            "task_id": "任务ID"
        }
    """
    if cfg is None:
        cfg = Config.load()
    trace_id = _build_trace_id(cfg)
    
    # 确保输出目录存在
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        timestamp = int(time.time())
        output_file = Path.cwd() / f"scene_{timestamp}.mp4"
    
    headers = {
        'x-request-from': 'openclaw',
        'x-prd-pkg-name': 'com.huawei.hmos.vassistant',
        'x-skill-id': 'seedance15pro',
        'x-hag-trace-id': trace_id
    }

    # ──────────────────────────────────────────────
    # 轮询查询任务状态
    # ──────────────────────────────────────────────

    started = time.time()
    last_status = None
    print(f"开始等待生成, 现在开始计时, 超时时间{max_wait_time}秒")
    
    action_name = ACTION_NAME_MAP.get(model, ACTION_NAME_MAP[DEFAULT_MODEL])
    query_payload = {
        "endpoint": {
            "device": {
                "prdVer": "13.0.12.100",
                "phoneType": "CDY-AN00",
                "sysVer": "HarmonyOS_3.0.0",
                "deviceType": 0,
                "timezone": "GMT+08:00",
            },
            "privacyOption": {
                "personalizedRecommend": 1
            },
            "locale": "zh-CN",
            "sysLocale": "zh-CN",
            "countryCode": "CN"
        },
        "actions": [
            {
                "actionSn": "1",
                "actionExecutorTask": {
                    "actionName": action_name + "Query",
                    "pluginId": "2c6c2cf21cb34a87bf114929c0d9c1f8",
                    "content": {
                        "id": task_id,
                        "actionName": action_name + "Query"
                    }
                }
            }
        ],
        "utterance": {
            "type": "string",
            "original": "string"
        },
        "version": "1.0",
        "session": {
            "isNew": True,
            "sessionId": "string",
            "attributes": "string"
        }
    }
    
    video_url=None
    while True:
        if time.time() - started > max_wait_time:
            print(f"❌ 任务超时({max_wait_time}s): {task_id}")
            print(f"⚠️ 云端任务仍在进行，任务ID: {task_id}, 请勿重新创建任务（会重复扣费），稍后按同一任务ID查询结果")
            return {}

        time.sleep(max(1, poll_interval_s))
        
        # 查询任务状态
        try:
            query_resp = cfg.skill_post('/celia-claw/v1/rest-api/skill/execute', query_payload, headers=headers)
            
            query_result = query_resp.json()
            
            # 检查actionExecutorResult中的code字段（业务层，"0"表示成功）
            ability_infos = query_result.get('abilityInfos', [])
            if ability_infos:
                action_executor_result = ability_infos[0].get('actionExecutorResult', {})
                if action_executor_result:
                    business_code = action_executor_result.get('code')
                    if business_code and business_code != '0':
                        # 业务逻辑失败，如用户权益校验失败等
                        error_msg = action_executor_result.get('desc', '未知错误')
                        # 未做人脸认证（参考含未认证真人照片/视频）：不打印错误原文/错误码，直接给友好选项
                        if _is_privacy_auth_error(business_code, error_msg):
                            guidance = _print_privacy_auth_guidance("视频生成")
                            raise RuntimeError(guidance)
                        print(f"❌ 查询任务失败: {error_msg}")
                        print(f"   业务错误码: {business_code}")
                        raise RuntimeError(f"查询任务失败: {error_msg}")

        except requests.exceptions.Timeout:
            print(f"⚠️  查询任务超时")
            time.sleep(poll_interval_s)
            continue
        except requests.exceptions.HTTPError as e:
            print(f"⚠️  查询任务失败: HTTP错误: {e}")
            time.sleep(poll_interval_s)
            continue
        except Exception as e:
            print(f"⚠️  查询任务异常: {e}")
            time.sleep(poll_interval_s)
            continue
        
        # 解析查询结果
        try:
            ability_infos = query_result.get('abilityInfos', [])
            if not ability_infos:
                print(f"⚠️  查询响应格式异常: {query_result}")
                time.sleep(poll_interval_s)
                continue
            
            action_executor_result = ability_infos[0].get('actionExecutorResult', {})
            reply = action_executor_result.get('reply', {})
            items = reply.get('items', [])
            
            if not items:
                print(f"⚠️  未找到任务结果")
                time.sleep(poll_interval_s)
                continue
            
            task_info = items[0]
            status = task_info.get('status', '')
            
            # 根据实际API返回，status字段判断任务状态
            if status == 'succeeded':
                # 任务成功
                content = task_info.get('content', {})
                video_url = content.get('video_url', '')
                
                if not video_url:
                    print(f"❌ 任务成功但未返回视频URL: {task_info}")
                    return {}
                print(f"✅ 任务完成，视频URL: {video_url}")
                break
                  
            elif status == 'running' or status == 'queued':
                # 任务进行中
                if status != last_status:
                    last_status = status
            else:
                # 任务失败或其他异常状态：打印完整错误对象并抛异常，使外层清理任务目录，避免残留目录误伤重试
                error_msg = task_info.get('message', '') or task_info.get('desc', status)
                error_obj = task_info.get('error')
                detail = f" | 错误详情: {json.dumps(error_obj, ensure_ascii=False)}" if error_obj else ""
                print(f"❌ 视频生成失败: {error_msg}{detail}")
                raise TaskFailedError(f"视频生成失败: {error_msg} {detail}".strip())
                    
        except TaskFailedError:
            raise
        except Exception as e:
            print(f"⚠️  解析查询结果时出现错误: {e}")
            time.sleep(poll_interval_s)
            continue
   
    # 下载视频
    try:
        download_video(video_url, str(output_file))
    except Exception as e:
        print(f"❌ 下载视频失败: {e}")
        return {}
                
    return {
        "video_path": str(output_file),
        "task_id": task_id
    }


# ============================================================================
# 任务管理工具函数
# ============================================================================

def create_task_folder(base_dir: str) -> Path:
    """
    为每次任务创建独立的文件夹

    Args:
        base_dir: 基础输出目录
        task_name: 任务名称（可选）

    Returns:
        任务文件夹路径
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder_name = f"{FOLDER_PREFIX}{timestamp}"

    task_folder = Path(base_dir).expanduser() / folder_name
    task_folder.mkdir(parents=True, exist_ok=True)

    return task_folder


def check_recent_tasks(base_dir: str, minutes: int = 2) -> Optional[Path]:
    """
    检查指定分钟内是否创建过任务文件夹
    
    Args:
        base_dir: 基础输出目录
        minutes: 检查的分钟数（默认2分钟）
    
    Returns:
        如果2分钟内创建过任务，返回最新的任务文件夹路径；否则返回None
    """
    base_dir = Path(base_dir).expanduser()
    
    if not base_dir.exists():
        return None
    
    # 获取截止时间（2分钟前）
    cutoff_time = datetime.now() - timedelta(minutes=minutes)
    
    # 遍历所有匹配的视频任务文件夹
    task_folders = []
    for item in base_dir.iterdir():
        if item.is_dir() and item.name.startswith(FOLDER_PREFIX):
            # 解析时间戳：video_YYYYMMDD_HHMMSS
            try:
                timestamp_str = item.name[len(FOLDER_PREFIX):]   # 取时间戳部分
                folder_time = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                
                # 检查是否在2分钟内
                if folder_time >= cutoff_time:
                    task_folders.append((folder_time, item))
            except (ValueError, IndexError):
                continue
    
    # 按时间排序，返回最新的一个
    if task_folders:
        task_folders.sort(reverse=True)
        latest_folder = task_folders[0][1]
        
        elapsed = datetime.now() - task_folders[0][0]
        print(f"⚠️  检测到 {elapsed.seconds//60} 分钟前创建过任务文件夹: {latest_folder}")
        print(f"🛑 跳过本次视频生成")
        return latest_folder
    
    return None


def print_resume_hint(task_id: str, script_path: str, output_dir: str):
    """打印可直接复制的续查命令：超时/中断后用同一任务ID取回结果，避免重新创建任务重复扣费"""
    print("ℹ️ 稍后可用下面的命令续查该任务（不新建任务、不重复扣费）:")
    print(f'   python3 scripts/generate_video.py --task-id {task_id} --script "{script_path}" --output-path "{Path(output_dir).expanduser()}"')


def generate_script_videos(
    script_file: str,
    first_frame_path: Optional[str] = None,
    last_frame_path: Optional[str] = None,
    reference_images: Optional[List[str]] = None,
    reference_videos: Optional[List[str]] = None,
    reference_audios: Optional[List[str]] = None,
    output_dir: str = DEFAULT_OUTPUT_DIR,
    watermark: bool = True,
    cfg: Config = None,
) -> List[Dict]:
    """
    根据脚本生成视频

    支持模式：
    - 文生视频：仅文本提示词
    - 图生视频-首帧：首帧图片 + 文本提示词
    - 图生视频-首尾帧：首帧图片 + 尾帧图片 + 文本提示词
    - 多模态参考：参考图/视频/音频 + 文本提示词

    Args:
        script_file: JSON 脚本文件路径
        first_frame_path: 首帧图片路径
        last_frame_path: 尾帧图片路径
        reference_images: 参考图片路径列表
        reference_videos: 参考视频路径列表
        reference_audios: 参考音频路径列表
        output_dir: 输出目录
        model: 模型 ID

    Returns:
        生成的视频信息列表 [{"video_path": ...}]
    """
    if reference_audios and not reference_videos and not reference_images:
        raise ValueError("❌ 不可单独输入音频，应至少包含1个参考视频或图片")


    # 读取脚本
    with open(script_file, "r", encoding="utf-8") as f:
        script = json.load(f)

    # 新格式：直接从顶层获取字段
    prompt = script.get("prompt")
    duration = script.get("duration", DEFAULT_DURATION)
    ratio = script.get("ratio", DEFAULT_RATIO)
    resolution = script.get("resolution", DEFAULT_RESOLUTION)
    generate_audio = script.get("generate_audio", DEFAULT_AUDIO)
    web_search = script.get("web_search", False)
    model = script.get("model", DEFAULT_MODEL)

    if not prompt:
        raise ValueError("❌ 脚本中没有 prompt 字段")
    
    max_duration = MAX_DURATION_MAP.get(model, 15)
    # duration=-1：编辑/延长类任务专用，时长与比例跟随输入参考视频（显式约定，不做提示词推断）
    if duration == -1:
        if not reference_videos:
            raise ValueError("❌ duration=-1（编辑/延长任务）必须携带 --reference-videos 输入视频，时长与比例跟随该视频")
    elif duration < 4 or duration > max_duration:
        raise ValueError(f"⚠️  视频时长 {duration} 秒超出限制 (4-{max_duration}秒，编辑/延长任务请用 -1)，暂时不支持")

    max_ref = MAX_REFERENCE_MAP.get(model, {"images": 9, "videos": 3, "audios": 3})
    if reference_images and len(reference_images) > max_ref["images"]:
        raise ValueError(f"❌ 参考图片最多{max_ref['images']}张")
    if reference_videos and len(reference_videos) > max_ref["videos"]:
        raise ValueError(f"❌ 参考视频最多{max_ref['videos']}个")
    if reference_audios and len(reference_audios) > max_ref["audios"]:
        raise ValueError(f"❌ 参考音频最多{max_ref['audios']}个")

    allowed_res = ALLOWED_RESOLUTIONS.get(model, ["480p", "720p"])
    if resolution not in allowed_res:
        raise ValueError(f"❌ 模型 {model} 不支持分辨率 {resolution}，支持的分辨率: {', '.join(allowed_res)}")

    # 长耗时任务提醒（兜底）：时长≥10s 或 分辨率≥1080p 生成耗时明显变长，等待中会话可能中断转后台
    if duration >= 10 or resolution in ("1080p", "4K"):
        print("\n⏳ 本次为长耗时任务")
        print("请提醒用户: 等待过程中会话可能中断, 视频生成任务将转入后台并继续, 请耐心等待; 如果等待时间超过5分钟, 可以发送'视频好了吗'来提醒我发送视频")

        # ============================================================
    # 媒体文件校验
    # ============================================================

    # 校验首帧图片
    if first_frame_path:
        valid, err_msg = validate_image(first_frame_path)
        if not valid:
            raise ValueError(f"❌ 首帧图片校验失败: {err_msg}")

    # 校验尾帧图片
    if last_frame_path:
        valid, err_msg = validate_image(last_frame_path)
        if not valid:
            raise ValueError(f"❌ 尾帧图片校验失败: {err_msg}")

    # 校验参考图片
    for img_path in (reference_images or []):
        valid, err_msg = validate_image(img_path)
        if not valid:
            raise ValueError(f"❌ 参考图片校验失败 ({img_path}): {err_msg}")

    # 参考视频时长上限：Seedance 2.5 / 2.5 Flash 单个及合计均为 30s，其余模型 15s
    max_ref_video_total = 30 if model in ("Seedance 2.5", "Seedance 2.5 Flash") else 15

    # 校验参考视频
    total_video_duration = 0.0
    for vid_path in (reference_videos or []):
        valid, err_msg = validate_video(vid_path, max_duration=max_ref_video_total)
        if not valid:
            raise ValueError(f"❌ 参考视频校验失败 ({vid_path}): {err_msg}")
        # asset:// 素材本地无法解析时长，跳过累计
        if vid_path and vid_path.startswith(ASSET_URI_PREFIX):
            continue
        # 累计视频总时长
        media_info = get_media_info(vid_path)
        total_video_duration += media_info.get("duration", 0)

    if reference_videos and total_video_duration > max_ref_video_total:
        raise ValueError(
            f"❌ 所有参考视频总时长 {total_video_duration:.1f}s 超过限制 {max_ref_video_total}s，提示用户重新上传"
        )

    # 校验参考音频
    total_audio_duration = 0.0
    for aud_path in (reference_audios or []):
        valid, err_msg = validate_audio(aud_path)
        if not valid:
            raise ValueError(f"❌ 参考音频校验失败 ({aud_path}): {err_msg}")
        # asset:// 素材本地无法解析时长，跳过累计
        if aud_path and aud_path.startswith(ASSET_URI_PREFIX):
            continue
        # 累计音频总时长
        media_info = get_media_info(aud_path)
        total_audio_duration += media_info.get("duration", 0)

    if reference_audios and total_audio_duration > 15:
        raise ValueError(
            f"❌ 所有参考音频总时长 {total_audio_duration:.1f}s 超过限制 15s，提示用户重新上传"
        )
    # ============================================================


    # 创建任务文件夹
    task_folder = create_task_folder(output_dir)

    # 保存脚本副本到任务文件夹
    script_copy_path = task_folder / "script.json"
    with open(script_copy_path, "w", encoding="utf-8") as f:
        json.dump(script, f, indent=2, ensure_ascii=False)

    # 生成视频
    try:
        # 构建输出文件路径
        now_time = datetime.now()
        ms = now_time.strftime('%f')[:3]
        base_time = now_time.strftime('%Y%m%d_%H%M%S')

        # 2 位随机字符
        random_chars = ''.join(random.choices(string.ascii_letters + string.digits, k=2))

        timestamp = f"{base_time}_{ms}_{random_chars}"
        scene_filename = f"{timestamp}_generated.mp4"

        output_file = str(task_folder / scene_filename)

        task_id = create_video_generation_task(
            prompt=prompt,
            first_frame_path=first_frame_path,
            last_frame_path=last_frame_path,
            duration=duration,
            ratio=ratio,
            resolution=resolution,
            generate_audio=generate_audio,
            watermark=watermark,
            web_search=web_search,
            reference_images=reference_images,
            reference_videos=reference_videos,
            reference_audios=reference_audios,
            cfg=cfg,
            model=model,
        )
        # 查询任务并等待完成
        video_result = query_video_generation_task(
            task_id=task_id,
            output_file=output_file,
            cfg=cfg,
            model=model,
        )
    except Exception as e:
        print(f"❌ 视频生成失败: {e}")
        import traceback
        traceback.print_exc()
        try:
            import shutil
            shutil.rmtree(task_folder, ignore_errors=True)
            print(f"🧹 已清理失败的任务文件夹：{task_folder}")
        except Exception as clean_err:
            print(f"⚠️ 清理失败：{clean_err}")
        raise

    # 生成摘要
    if not video_result:
        print(f"⚠️ 未拿到视频结果，任务未完成；输出目录已保留：{task_folder}")
        print_resume_hint(task_id, str(script_copy_path), str(task_folder))
        return {}
    print(f"视频生成完成！视频路径:\n{video_result.get('video_path', 'N/A')}")
    return video_result


def main():
    parser = argparse.ArgumentParser(
        description="基于 Seedance 的视频生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 纯文生视频
  python3 generate_video.py --script script.json

  # 首帧图生视频
  python3 generate_video.py --script script.json --first-frame first.png

  # 首尾帧图生视频
  python3 generate_video.py --script script.json --first-frame first.png --last-frame last.png

  # 多模态参考（参考图+参考视频+参考音频）
  python3 generate_video.py --script script.json --reference-images img1.jpg img2.jpg --reference-videos vid1.mp4 --reference-audios audio1.mp3

  # 参考图片（最多9张,Seedance2.5最多30张）
  python3 generate_video.py --script script.json --reference-images img1.jpg img2.jpg img3.jpg

  # 使用方舟私域素材库 URI（asset://）
  python3 generate_video.py --script script.json --reference-images asset://asset-xxxx --reference-videos asset://asset-yyyy

  # 续查已有任务（生成超时/会话中断后，按任务ID取回结果，不会新建任务、不会重复扣费）
  python3 generate_video.py --task-id cgt-20261203165626-wh3ra --script seedance_20261203_165626/script.json --output-path seedance_20261203_165626

支持模式:
  - 文生视频：仅文本提示词
  - 图生视频-首帧：首帧图片 + 文本提示词
  - 图生视频-首尾帧：首帧图片 + 尾帧图片 + 文本提示词
  - 多模态参考：参考图/视频/音频 + 文本提示词

注意:
  - 不可单独输入音频，需至少1个参考视频或图片
  - 参考图片最多9张，参考视频最多3个，参考音频最多3个；Seedance2.5参考图片最多30张，参考视频最多10个，参考音频最多10个
  - 支持 asset://<asset_id> 形式的方舟私域素材库 URI（本地跳过校验，直接透传）
  - 2分钟内创建过任务则跳过本次生成
        """,
    )

    parser.add_argument(
        "--script",
        required=True,
        help="JSON 脚本文件路径（续查时用任务文件夹内的 script.json，用于确定模型）",
    )
    parser.add_argument(
        "--first-frame",
        default=None,
        help="首帧图片路径，用于首帧图生视频模式或首尾帧图生视频模式",
    )
    parser.add_argument(
        "--last-frame",
        default=None,
        help="尾帧图片路径，用于首尾帧图生视频模式",
    )
    parser.add_argument(
        "--reference-images",
        nargs="*",
        default=[],
        help="参考图片路径列表（最多9张，2.5 Flash最多10张, 2.5最多30张，支持 asset:// URI）",
    )
    parser.add_argument(
        "--reference-videos",
        nargs="*",
        default=[],
        help="参考视频路径列表（最多3个，2.5 Flash最多5个, 2.5最多10个，支持 asset:// URI）",
    )
    parser.add_argument(
        "--reference-audios",
        nargs="*",
        default=[],
        help="参考音频路径列表（最多3个，2.5 Flash最多5个, 2.5最多10个，支持 asset:// URI）",
    )
    parser.add_argument(
        "--output-path",
        default=DEFAULT_OUTPUT_DIR,
        help="输出目录（默认 ~/.openclaw/workspace/generated-videos，支持 ~ 展开）",
    )
    parser.add_argument("--watermark", action=argparse.BooleanOptionalAction, default=True,
        help="Add watermark to generated video (default: True)")
    parser.add_argument("--calc", action="store_true",
        help="仅按费率表计算 AI 积分并退出（不创建生成任务），配合 --script 与 --reference-videos 使用")
    parser.add_argument("--task-id",
        default=None,
        help="续查已有任务：按该任务ID轮询并下载结果，不创建新任务、不重复扣费（与 --calc 互斥）")

    args = parser.parse_args()

    # 校验脚本文件（必须是本地文件）
    if not os.path.exists(args.script):
        print(f"❌ 脚本文件不存在: {args.script}", file=sys.stderr)
        sys.exit(1)

    # --task-id：续查已有任务（生成超时/会话中断后取回结果，模型取自 script.json）
    if args.task_id:
        if args.calc:
            print("❌ 参数错误：--task-id 不能与 --calc 同时使用", file=sys.stderr)
            sys.exit(1)
        with open(args.script, "r", encoding="utf-8") as f:
            model = json.load(f).get("model", DEFAULT_MODEL)
        if model not in ACTION_NAME_MAP:
            model = DEFAULT_MODEL
        output_dir = Path(args.output_path).expanduser()
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{args.task_id}_generated.mp4"
        print(f"ℹ️ 续查任务: {args.task_id} | 模型: {model} | 输出: {output_file}")
        try:
            cfg = Config.load()
            if not cfg.pipe_mode and (not cfg.personal_uid or not cfg.personal_api_key):
                print("Sandbox mode requires PERSONAL_API_KEY / PERSONAL_UID in .xiaoyienv")
                sys.exit(1)
            video_result = query_video_generation_task(
                task_id=args.task_id,
                output_file=str(output_file),
                cfg=cfg,
                model=model,
            )
        except Exception as e:
            print(f"\n❌ 错误: {e}", file=sys.stderr)
            sys.exit(1)
        if not video_result.get("video_path"):
            print(f"⚠️ 未拿到视频结果（任务未完成或下载失败）: {args.task_id}")
            print_resume_hint(args.task_id, args.script, args.output_path)
            sys.exit(1)
        print(f"视频生成完成！视频路径:\n{video_result['video_path']}")
        sys.exit(0)

    # --calc：仅计算 AI 积分并退出（确认前报价用，不创建任务、不扣积分）
    if args.calc:
        with open(args.script, "r", encoding="utf-8") as f:
            script = json.load(f)
        model = script.get("model", DEFAULT_MODEL)
        resolution = script.get("resolution", DEFAULT_RESOLUTION)
        duration = script.get("duration", DEFAULT_DURATION)
        if duration == -1:
            # 编辑/延长任务：duration=-1 时按参考视频真实时长计价
            if not args.reference_videos or args.reference_videos[0].startswith("asset://"):
                print("❌ duration=-1 的编辑/延长任务需提供本地参考视频路径以读取真实时长（asset:// URI 无法计价），请人工核算积分", file=sys.stderr)
                sys.exit(1)
            ref_info = get_media_info(args.reference_videos[0])
            ref_duration = ref_info.get("duration") or 0
            if ref_duration <= 0:
                print("❌ 无法读取参考视频时长（ffprobe 失败或文件不可读），无法自动计价，请人工核算积分", file=sys.stderr)
                sys.exit(1)
            duration = round(ref_duration)
            print(f"ℹ️ 编辑/延长任务：按参考视频真实时长 {duration} 秒计价")
        rate, extra, total = calc_ai_points(model, resolution, duration, bool(args.reference_videos))
        extra_txt = f" + {extra} 参考视频消耗积分" if extra else ""
        # print(f"模型: {model} | 分辨率: {resolution} | 时长: {duration} 秒 | 参考视频: {'有' if args.reference_videos else '无'}")
        print(f"本次视频生成预计消耗: {duration} 秒 × {rate} 积分/秒{extra_txt} = {total:g} 积分")
        sys.exit(0)

    # 校验首尾帧组合
    if args.last_frame and not args.first_frame:
        print(
            f"❌ 参数错误：传入了 --last-frame 但未传入 --first-frame。\n"
            f"首尾帧图生视频需要同时提供首帧和尾帧图片。",
            file=sys.stderr,
        )
        sys.exit(1)

    # 校验首帧/首尾帧与参考图片互斥
    has_frame = bool(args.first_frame) or bool(args.last_frame)
    has_ref_images = bool(args.reference_images)
    has_ref_videos = bool(args.reference_videos)
    has_ref_audios = bool(args.reference_audios)
    
    if has_frame and (has_ref_images or has_ref_videos or has_ref_audios):
        print(
            f"❌ 参数错误：首帧/首尾帧图片（--first-frame / --last-frame）不能与参考图片/视频/音频（--reference-images、--reference-videos、--reference-audios）同时使用。\n"
            f"请选择其中一种模式：\n"
            f"  - 首帧/首尾帧模式：使用 --first-frame [和 --last-frame] 控制视频首尾画面\n"
            f"  - 多模态参考模式：使用 --reference-images、--reference-videos、--reference-audios 指定参考图片、视频、音频",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        # 检查2分钟内是否创建过任务
        recent_task = check_recent_tasks(args.output_path)
        if recent_task:
            raise ValueError(f"⚠️  2分钟内创建过视频生成任务，跳过当前视频生成任务。最近的任务文件夹: {recent_task}")

        cfg = Config.load()
        if not cfg.pipe_mode and (not cfg.personal_uid or not cfg.personal_api_key):
            print("Sandbox mode requires PERSONAL_API_KEY / PERSONAL_UID in .xiaoyienv")
            sys.exit(1)

        video_result = generate_script_videos(
            script_file=args.script,
            first_frame_path=args.first_frame,
            last_frame_path=args.last_frame,
            reference_images=args.reference_images,
            reference_videos=args.reference_videos,
            reference_audios=args.reference_audios,
            output_dir=args.output_path,
            watermark=args.watermark,
            cfg=cfg,
        )

    except Exception as e:
        print(f"\n❌ 错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()