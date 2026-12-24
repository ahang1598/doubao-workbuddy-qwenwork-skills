#!/usr/bin/env python3
"""验收 SeedAudio 独立干声音轨、与背景轨对齐混音并生成下游项目状态。"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from ffmpeg_compat import limiter_filter
from prepare_dubbing import is_number, read_object
from prepare_media import digest, save_json

"""
SeedAudio 干声验收与本地混音模块

负责接收宿主 SeedAudio 工具返回的本地干声文件，执行以下确定性控制：
1. 使用 ffprobe 与 ffmpeg 全量解码核对有效音频流与时长，拦截损坏文件。
2. 逐单元检测有效发声边界并裁剪多余首尾静音，按原声时间窗安全放置；
   轻微超窗时在允许上限内温和调速压入可用窗口，严重超窗时记录到 sync_report 提示压缩译文重生成。
3. 与分离背景轨按 amix + alimiter 规范混音，输出可直接交付合片的 final-mix.wav。
4. 原子写入兼容 finish_dubbing_subtitles.py 的 project.json、sync_report 与 target-transcript.json。
"""

# FFmpeg 单次校验或混音超时秒数
FFMPEG_TIMEOUT_SECONDS = 180
# 自动温和调速允许的最大倍速，超出时提示缩写译文并仅重生成受影响单元
MAX_AUTO_ATEMPO = 1.25
# 裁剪首尾静音时保留的安全缓冲（秒），防止切掉字头或字尾气口
TRIM_EDGE_PAD_SECONDS = 0.04
# 允许的轻微超窗容差（秒），容差内保持原速不调速
WINDOW_TOLERANCE_SECONDS = 0.08
SILENCE_START_RE = re.compile(r"silence_start:\s*([0-9]+(?:\.[0-9]+)?)")
SILENCE_END_RE = re.compile(r"silence_end:\s*([0-9]+(?:\.[0-9]+)?)")


def _log(icon, stage, message, **fields):
    suffix = " ".join(f"{k}={v}" for k, v in fields.items() if v is not None)
    line = f"{icon} [SeedAudioCommit-{stage}] {message}"
    if suffix:
        line = f"{line} {suffix}"
    print(line, file=sys.stderr, flush=True)


def probe_and_verify_audio(path):
    """
    探测音频元数据并执行全量解码校验
    :param path: 本地音频路径
    :returns: 包含 duration、sample_rate、channels、codec_name 的字典
    """
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f"配音音频缺失或为空：{path}")
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, timeout=30,
    )
    if probe.returncode != 0:
        raise ValueError(f"ffprobe 无法读取音频：{path}")
    info = json.loads(probe.stdout)
    stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    if stream is None:
        raise ValueError(f"文件不包含有效音频流：{path}")
    duration = float(stream.get("duration") or info.get("format", {}).get("duration") or 0)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"音频时长无效：{path}")

    decode = subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-nostdin", "-i", str(path), "-map", "0:a:0", "-f", "null", "-"],
        capture_output=True, text=True, timeout=FFMPEG_TIMEOUT_SECONDS,
    )
    if decode.returncode != 0:
        raise ValueError(f"音频完整解码校验失败：{path}（{decode.stderr.strip()[:200]}）")
    return {
        "duration": duration,
        "sample_rate": int(stream.get("sample_rate") or 48000),
        "channels": int(stream.get("channels") or 2),
        "codec_name": stream.get("codec_name", ""),
    }


def detect_speech_bounds(path, duration):
    """
    使用 FFmpeg silencedetect 探测单个干声单元的有效发声起止时间，避免首尾多余静音导致时间轴漂移
    :param path: 本地干声路径
    :param duration: 探测到的原始时长（秒）
    :returns: (trim_start, trim_end) 元组（秒）
    """
    if duration <= 0.2:
        return 0.0, duration
    result = subprocess.run(
        [
            "ffmpeg", "-v", "info", "-nostdin", "-i", str(path),
            "-af", "silencedetect=noise=-42dB:d=0.12", "-f", "null", "-",
        ],
        capture_output=True, text=True, timeout=FFMPEG_TIMEOUT_SECONDS,
    )
    if result.returncode != 0:
        return 0.0, duration
    starts = [float(m.group(1)) for m in SILENCE_START_RE.finditer(result.stderr)]
    ends = [float(m.group(1)) for m in SILENCE_END_RE.finditer(result.stderr)]
    trim_start = 0.0
    if starts and starts[0] <= 0.05 and ends:
        trim_start = max(0.0, min(ends[0] - TRIM_EDGE_PAD_SECONDS, duration - 0.1))
    trim_end = duration
    if starts and (len(starts) > len(ends) or (ends and abs(ends[-1] - duration) <= 0.08)):
        candidate_end = starts[-1] + TRIM_EDGE_PAD_SECONDS
        if candidate_end > trim_start + 0.1 and candidate_end < duration:
            trim_end = candidate_end
    return round(trim_start, 3), round(trim_end, 3)


def plan_unit_placement(unit_spec, audio_path, meta, *, trim_silence=True, max_atempo=MAX_AUTO_ATEMPO):
    """
    计算单个干声单元的静音裁剪、调速系数与目标时间窗落点
    :param unit_spec: seed-audio-plan.json 中的单元定义
    :param audio_path: 单元干声本地路径
    :param meta: probe_and_verify_audio 返回的元数据
    :param trim_silence: 是否裁剪多余首尾静音
    :param max_atempo: 允许自动温和调速的最大倍速
    :returns: 包含裁剪、调速与超窗信息的放置计划字典
    """
    raw_duration = meta["duration"]
    trim_start, trim_end = detect_speech_bounds(audio_path, raw_duration) if trim_silence else (0.0, raw_duration)
    trimmed_duration = max(0.05, round(trim_end - trim_start, 3))
    window_start = float(unit_spec.get("window_start") or 0.0)
    window_end = float(unit_spec.get("window_end") or (window_start + trimmed_duration))
    window_duration = max(0.1, round(window_end - window_start, 3))
    max_end = float(unit_spec.get("max_end") or window_end)
    available_duration = max(window_duration, round(max_end - window_start, 3))

    atempo = 1.0
    required_atempo = round(trimmed_duration / available_duration, 4) if available_duration > 0 else 1.0
    overrun_seconds = 0.0
    needs_compression = False
    if trimmed_duration > available_duration + WINDOW_TOLERANCE_SECONDS:
        if required_atempo <= max_atempo:
            atempo = required_atempo
        else:
            atempo = max_atempo
            needs_compression = True
            overrun_seconds = round(trimmed_duration / max_atempo - available_duration, 3)

    placed_duration = round(trimmed_duration / atempo, 3)
    return {
        "unit_id": unit_spec["unit_id"],
        "source_path": str(audio_path),
        "raw_duration": round(raw_duration, 3),
        "trim_start": trim_start,
        "trim_end": trim_end,
        "trimmed_duration": trimmed_duration,
        "window_start": round(window_start, 3),
        "window_end": round(window_end, 3),
        "window_duration": window_duration,
        "available_duration": available_duration,
        "atempo": round(atempo, 4),
        "required_atempo": required_atempo,
        "placed_start": round(window_start, 3),
        "placed_end": round(window_start + placed_duration, 3),
        "overrun_seconds": max(0.0, overrun_seconds),
        "needs_compression": needs_compression,
    }


def render_aligned_dub(unit_placements, output_wav, *, offset_seconds=0.0):
    """
    将单轨或多单元干声按裁剪边界、温和调速与起始时间窗统一渲染为 PCM WAV
    :param unit_placements: plan_unit_placement 生成的单元放置计划列表
    :param output_wav: 输出 WAV 路径
    :param offset_seconds: 整体额外偏移（秒，非负）
    """
    if offset_seconds < 0 or not is_number(offset_seconds):
        raise ValueError("offset_seconds 须为非负有限数值")
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_wav.parent) as tmp:
        staged = Path(tmp) / output_wav.name
        command = ["ffmpeg", "-y", "-v", "error", "-nostdin"]
        filter_parts = []
        labels = []
        for idx, item in enumerate(unit_placements):
            command.extend(["-i", item["source_path"]])
            delay_ms = max(0, round((item["placed_start"] + offset_seconds) * 1000))
            chain = [
                f"atrim=start={item['trim_start']:.3f}:end={item['trim_end']:.3f}",
                "asetpts=PTS-STARTPTS",
                "aresample=48000",
                "aformat=channel_layouts=stereo",
            ]
            if item["atempo"] > 1.001:
                chain.append(f"atempo={item['atempo']:.4f}")
            if delay_ms > 0:
                chain.append(f"adelay={delay_ms}|{delay_ms}")
            label = f"u{idx}"
            filter_parts.append(f"[{idx}:a]{','.join(chain)}[{label}]")
            labels.append(f"[{label}]")
        if len(labels) == 1:
            command.extend(["-filter_complex", ";".join(filter_parts), "-map", labels[0], "-c:a", "pcm_s16le", str(staged)])
        else:
            filter_parts.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0[out]")
            command.extend(["-filter_complex", ";".join(filter_parts), "-map", "[out]", "-c:a", "pcm_s16le", str(staged)])

        result = subprocess.run(command, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT_SECONDS)
        if result.returncode != 0 or not staged.is_file() or not staged.stat().st_size:
            raise ValueError(f"生成对齐干声轨失败：{result.stderr.strip()[:240]}")
        staged.replace(output_wav)


def mix_with_background(dub_wav, background_path, output_mix):
    """将对齐后的干声与背景轨使用 amix + alimiter 混音为 PCM WAV。"""
    probe_and_verify_audio(background_path)
    with tempfile.TemporaryDirectory(dir=output_mix.parent) as tmp:
        staged = Path(tmp) / output_mix.name
        command = [
            "ffmpeg", "-y", "-v", "error", "-nostdin",
            "-i", str(dub_wav), "-i", str(background_path),
            "-filter_complex",
            f"[0:a][1:a]amix=inputs=2:duration=longest:normalize=0,{limiter_filter()}[a]",
            "-map", "[a]", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(staged),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT_SECONDS)
        if result.returncode != 0 or not staged.is_file() or not staged.stat().st_size:
            raise ValueError(f"干声与背景轨混音失败：{result.stderr.strip()[:240]}")
        staged.replace(output_mix)


def commit_audio(work, *, single_audio=None, unit_audios=None, background=None,
                 offset_seconds=0.0, trim_silence=True, max_atempo=MAX_AUTO_ATEMPO):
    """
    验收 SeedAudio 产物、按原声时间窗对齐混音并落盘兼容下游的项目状态
    :param work: 工作目录
    :param single_audio: 单轨干声路径（单单元规划时使用）
    :param unit_audios: dict[unit_id, Path]（多单元规划时使用）
    :param background: 可选本地背景轨路径
    :param offset_seconds: 整体起点偏移秒数
    :param trim_silence: 是否裁剪各单元多余首尾静音
    :param max_atempo: 允许自动温和调速的最大倍速
    :returns: 执行回执字典
    """
    _log("🚧", "commit", "开始验收 SeedAudio 干声并执行时间窗对齐混音", work_dir=work.name)
    plan = read_object(work / "seed-audio-plan.json", "SeedAudio 配音规划")
    units = plan.get("units") or []
    if not units:
        raise ValueError("seed-audio-plan.json 缺少有效的生成单元")

    unit_placements = []
    if single_audio is not None:
        if len(units) != 1:
            raise ValueError(f"当前规划包含 {len(units)} 个单元，请使用 --unit-audio unit_id=路径 逐单元提交")
        audio_path = Path(single_audio).resolve()
        meta = probe_and_verify_audio(audio_path)
        unit_placements.append(plan_unit_placement(units[0], audio_path, meta,
                                                   trim_silence=trim_silence, max_atempo=max_atempo))
    else:
        mapping = unit_audios or {}
        for unit in units:
            uid = unit["unit_id"]
            if uid not in mapping:
                raise ValueError(f"缺少单元 {uid} 对应的干声文件（请通过 --unit-audio {uid}=路径 传入）")
            audio_path = Path(mapping[uid]).resolve()
            meta = probe_and_verify_audio(audio_path)
            unit_placements.append(plan_unit_placement(unit, audio_path, meta,
                                                       trim_silence=trim_silence, max_atempo=max_atempo))

    result_dir = work / "dubbing-result"
    result_dir.mkdir(parents=True, exist_ok=True)
    dub_wav = result_dir / "dubbed-audio.wav"
    render_aligned_dub(unit_placements, dub_wav, offset_seconds=offset_seconds)
    dub_meta = probe_and_verify_audio(dub_wav)
    dub_sha = digest(dub_wav)

    final_mix = result_dir / "final-mix.wav"
    mixed_with_bg = False
    if background is not None:
        bg_path = Path(background).resolve()
        mix_with_background(dub_wav, bg_path, final_mix)
        mixed_with_bg = True
    else:
        shutil.copyfile(dub_wav, final_mix)
    final_mix_meta = probe_and_verify_audio(final_mix)
    final_mix_sha = digest(final_mix)

    overrun_units = [
        {
            "unit_id": item["unit_id"],
            "window_start": item["window_start"],
            "window_end": item["window_end"],
            "available_duration": item["available_duration"],
            "trimmed_duration": item["trimmed_duration"],
            "required_atempo": item["required_atempo"],
            "overrun_seconds": item["overrun_seconds"],
            "recommended_action": "compress_translation_and_regenerate",
        }
        for item in unit_placements if item["needs_compression"]
    ]
    sync_report = {
        "units_total": len(unit_placements),
        "trimmed_silence": trim_silence,
        "max_auto_atempo": max_atempo,
        "adjusted_units": [item["unit_id"] for item in unit_placements if item["atempo"] > 1.001],
        "overrun_units": overrun_units,
        "status": "needs_review" if overrun_units else "aligned",
    }

    transcript_segments = [
        {
            "external_id": seg["id"],
            "start_s": seg["start"],
            "end_s": seg["end"],
            "speaker_id": seg["speaker"],
            "text": seg["source_corrected"],
            "translation": seg["spoken_text"],
        }
        for seg in plan["segments"]
    ]
    submitted_transcript = {
        "target_language": plan["target_language"],
        "segments": transcript_segments,
    }
    transcript_path = result_dir / "target-transcript.json"
    save_json(transcript_path, submitted_transcript)

    project_id = "seed-audio-" + hashlib.sha256(
        f"{plan['target_language']}:{dub_sha}".encode("utf-8")
    ).hexdigest()[:16]
    project = {
        "operation": "seed-audio",
        "status": "completed",
        "provider": "seed_audio",
        "data": {"project_id": project_id, "target_language": plan["target_language"]},
        "audio": {
            "path": str(dub_wav),
            "sha256": dub_sha,
            "duration": dub_meta["duration"],
        },
        "final_mix": {
            "path": str(final_mix),
            "sha256": final_mix_sha,
            "duration": final_mix_meta["duration"],
            "mixed_with_background": mixed_with_bg,
            "offset_seconds": offset_seconds,
        },
        "units": unit_placements,
        "sync_report": sync_report,
        "submitted_transcript": submitted_transcript,
    }
    project_path = work / "project.json"
    save_json(project_path, project)

    video_duration = plan.get("video_duration")
    overrun_warning = None
    if overrun_units:
        ids = ", ".join(u["unit_id"] for u in overrun_units)
        overrun_warning = f"单元 {ids} 超过原声可用时间窗且超出 {max_atempo:.2f}x 温和调速上限，建议压缩对应译文并仅重生成受影响单元。"
        _log("⚠️", "commit", overrun_warning)
    elif is_number(video_duration) and dub_meta["duration"] > video_duration + 0.25:
        overrun_warning = f"对齐后干声时长（{dub_meta['duration']:.2f}s）超出原片时长（{video_duration:.2f}s），请复核超窗段。"
        _log("⚠️", "commit", overrun_warning)

    _log("✅", "commit", "SeedAudio 干声验收与时间窗对齐混音完成",
         dub_duration=round(dub_meta["duration"], 2), mixed_with_bg=mixed_with_bg,
         overrun_units=len(overrun_units))
    receipt = {
        "status": "completed",
        "project": str(project_path),
        "dubbed_audio": str(dub_wav),
        "final_mix": str(final_mix),
        "dub_duration": round(dub_meta["duration"], 3),
        "mixed_with_background": mixed_with_bg,
        "sync_report": sync_report,
        "next_action": "运行 finish_dubbing_subtitles.py 对齐目标语字幕时间，再用 render_subtitles.py 与 export_localization.py 合成成片。",
    }
    if overrun_warning:
        receipt["warning"] = overrun_warning
    return receipt


def parse_unit_audio_args(items):
    mapping = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(f"--unit-audio 参数格式须为 unit_id=路径：{item}")
        uid, _, path = item.partition("=")
        uid, path = uid.strip(), path.strip()
        if not uid or not path:
            raise ValueError(f"--unit-audio 缺少有效单元 ID 或路径：{item}")
        mapping[uid] = Path(path)
    return mapping


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--audio", type=Path, help="单轨干声本地路径")
    parser.add_argument("--unit-audio", action="append", default=[],
                        help="多单元干声本地路径，格式为 unit-01=/abs/path.wav")
    parser.add_argument("--background", type=Path, help="分离出的本地背景轨 WAV 路径（可选）")
    parser.add_argument("--offset", type=float, default=0.0, help="整轨非破坏性起始偏移（秒）")
    parser.add_argument("--no-trim", action="store_true", help="关闭逐单元首尾静音自动裁剪")
    parser.add_argument("--max-atempo", type=float, default=MAX_AUTO_ATEMPO,
                        help="轻微超窗时允许自动温和调速的最大倍速（默认 1.25）")
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)

    work = args.work_dir.resolve()
    try:
        if args.audio and args.unit_audio:
            raise ValueError("--audio 与 --unit-audio 不能同时传入")
        if not args.audio and not args.unit_audio:
            raise ValueError("必须通过 --audio 或 --unit-audio 提供已生成的干声文件")
        receipt = commit_audio(
            work,
            single_audio=args.audio,
            unit_audios=parse_unit_audio_args(args.unit_audio),
            background=args.background,
            offset_seconds=args.offset,
            trim_silence=not args.no_trim,
            max_atempo=args.max_atempo,
        )
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        _log("❌", "commit", "SeedAudio 干声验收或混音失败", error=str(error))
        receipt = {"status": "error", "code": "seed_audio_commit_failed", "message": str(error)}
    print(json.dumps(receipt, ensure_ascii=False))
    return 0 if receipt["status"] == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
