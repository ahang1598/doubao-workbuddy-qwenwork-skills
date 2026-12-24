#!/usr/bin/env python3
"""生成 SeedAudio 独立配音规划单与下游字幕草稿。"""
import argparse
import json
import subprocess
import wave
from pathlib import Path
import sys

from prepare_dubbing import (
    is_number,
    load_styles,
    prepared_rows,
    read_object,
    require_style,
    required_text,
)
from prepare_media import save_json
from resolve_translation import resolve_translation
from state_io import read_json

# 宿主对单条参考音的限制。每个单元使用对应原声时间窗。
MIN_REFERENCE_SECONDS = 2.0
MAX_UNIT_SECONDS = 30.0
# 保留显著停顿，避免把无对白的音乐段并入同一条参考音。
PAUSE_SPLIT_SECONDS = 0.65
# SeedAudio 单次请求允许的最大参考音条数
MAX_AUDIO_REFERENCES = 3


def _log(icon, stage, message, **fields):
    suffix = " ".join(f"{k}={v}" for k, v in fields.items() if v is not None)
    line = f"{icon} [SeedAudioPlan-{stage}] {message}"
    if suffix:
        line = f"{line} {suffix}"
    print(line, file=sys.stderr, flush=True)


def parse_audio_refs(raw_refs):
    """
    解析命令行传入的参考音参数
    :param raw_refs: 字符串列表，支持 '说话人=地址' 或纯 '地址'
    :returns: (说话人到参考地址映射, 全局默认参考地址列表)
    """
    by_speaker = {}
    default_refs = []
    for item in raw_refs or []:
        text = required_text(item, "参考音")
        if "=" in text and not text.startswith(("http://", "https://", "/")):
            speaker, _, ref = text.partition("=")
            speaker = required_text(speaker, "参考音说话人").strip()
            ref = required_text(ref, "参考音地址").strip()
            refs = by_speaker.setdefault(speaker, [])
        else:
            ref = text.strip()
            refs = default_refs
        if ref not in refs:
            refs.append(ref)
    return by_speaker, default_refs


def split_units(segments, total_duration):
    """依次合并同一人的对白，在 30 秒以内最后一个完整对白边界分段。"""
    if not segments:
        raise ValueError("翻译记录缺少有效对白段")
    units = []
    for row in segments:
        start, end = round(row["start"], 3), round(row["end"], 3)
        if end <= start or end > round(total_duration, 3):
            raise ValueError(f"对白 {row['id']} 超出原片时间范围")
        if round(end - start, 3) > MAX_UNIT_SECONDS:
            raise ValueError(f"对白 {row['id']} 超过 30 秒，请按原声自然断点拆分译稿和时间窗")
        if units and start < units[-1]["window_end"]:
            raise ValueError(f"对白 {row['id']} 与上一段重叠，请核实发声边界")
        if (not units or units[-1]["speaker"] != row["speaker"]
                or round(start - units[-1]["window_end"], 3) >= PAUSE_SPLIT_SECONDS
                or round(end - units[-1]["window_start"], 3) > MAX_UNIT_SECONDS):
            if units:
                if round(start - units[-1]["window_end"], 3) < PAUSE_SPLIT_SECONDS:
                    units[-1]["max_end"] = start
                else:
                    units[-1]["max_end"] = units[-1]["window_end"]
            units.append({
                "unit_id": f"unit-{len(units) + 1:02d}", "speaker": row["speaker"],
                "window_start": start, "max_end": round(total_duration, 3), "segments": [],
            })
        unit = units[-1]
        unit["segments"].append(row)
        unit["window_end"] = end
        unit["target_duration"] = round(end - unit["window_start"], 3)
    return units


def cut_reference(vocals, unit, units, output):
    """从分离人声裁剪单元。短参考只补入同一人其他完整对白，不扩大配音窗口。"""
    spans = [(unit["window_start"], unit["window_end"])]
    length = unit["target_duration"]
    if length < MIN_REFERENCE_SECONDS:
        candidates = [seg for other in units if other["speaker"] == unit["speaker"] and other is not unit
                      for seg in other["segments"]]
        candidates.sort(key=lambda seg: abs(seg["start"] - unit["window_start"]))
        for seg in candidates:
            extra = round(seg["end"] - seg["start"], 3)
            if round(length + extra, 3) > MAX_UNIT_SECONDS:
                continue
            spans.append((round(seg["start"], 3), round(seg["end"], 3)))
            length = round(length + extra, 3)
            if length >= MIN_REFERENCE_SECONDS:
                break
        if length < MIN_REFERENCE_SECONDS:
            raise ValueError(f"{unit['speaker']} 的独白不足 2 秒，请提供该角色的清晰参考音")
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(vocals), "rb") as source, wave.open(str(output), "wb") as result:
        rate = source.getframerate()
        result.setparams((1, 2, rate, 0, "NONE", ""))
        for start, end in spans:
            if round(end * rate) > source.getnframes():
                raise ValueError(f"{unit['unit_id']} 参考音超出人声文件长度，请核对分轨和时间窗")
            source.setpos(round(start * rate))
            frames = round((end - start) * rate)
            samples = source.readframes(frames)
            if len(samples) != frames * 2:
                raise ValueError(f"{unit['unit_id']} 参考音文件截断")
            result.writeframes(samples)
    return spans


def build_unit_prompt(target_language, unit, refs):
    if not refs:
        raise ValueError(f"说话人 {unit['speaker']} 缺少参考音，请提供 --vocals 或指定该角色的 --audio-ref")
    if len(refs) > MAX_AUDIO_REFERENCES:
        raise ValueError(f"单次请求参考音超过 {MAX_AUDIO_REFERENCES} 条上限")
    tags = " ".join(f"@音频{i+1}" for i in range(len(refs)))
    spoken = " ".join(row["spoken_text"].replace("\n", " ").strip() for row in unit["segments"])
    hints = dict.fromkeys(str(row.get("delivery") or "").strip() for row in unit["segments"])
    delivery = "、".join(filter(None, hints))
    hint = f"语气：{delivery}。" if delivery else ""
    return (
        f"{tags} 是同一位说话人的原声参考。请模仿音色、情绪、自然语速和停顿节奏，"
        f"用自然的{target_language}生成对白干声。"
        f"{hint}只朗读以下译文，不复述参考音，不含背景音乐和音效。保留自然句尾，不额外拖长停顿。"
        f"{target_language}台词：「{spoken}」"
    )


def collect_source_dialogue_layout(work, records, styles, duration):
    """提取翻译前记录的原片对白分屏证据，供字幕对齐脚本复用。"""
    source_path = work / "translation-source.json"
    groups_path = work / "translation-groups.json"
    if not source_path.is_file() or not groups_path.is_file():
        return None
    raw_source = read_json(source_path, missing_ok=True, object_only=True)
    groups_data = read_json(groups_path, missing_ok=True, object_only=True)
    raw_by_id = {row["id"]: row for row in raw_source.get("segments", []) if isinstance(row, dict) and "id" in row}
    group_by_id = {
        row["id"]: row.get("source_ids", [row["id"]])
        for row in groups_data.get("segments", [])
        if isinstance(row, dict) and "id" in row
    }
    layout = {}
    for seg in records.get("segments", []):
        seg_id = seg["id"]
        style_name = seg.get("style", "narration")
        if style_name not in styles:
            continue
        displays = []
        for src_id in group_by_id.get(seg_id, [seg_id]):
            src_row = raw_by_id.get(src_id, {})
            for ocr_item in src_row.get("ocr", []):
                if ocr_item.get("label") != "dialogue":
                    continue
                start, end = ocr_item.get("start"), ocr_item.get("end")
                text = str(ocr_item.get("text") or "").strip()
                if is_number(start) and is_number(end) and 0 <= start < end <= duration + 0.05 and text:
                    displays.append({
                        "start": start,
                        "end": min(end, duration),
                        "style": src_row.get("style", style_name),
                        "source_text": text,
                    })
        if displays:
            layout[seg_id] = displays
    return layout or None


def build_plan(work, media_path, translation_path, styles_path, *,
               target_language=None, audio_refs=None, vocals=None):
    """
    构建 SeedAudio 配音规划与字幕草稿
    :param work: 工作目录路径
    :param media_path: media.json 路径
    :param translation_path: translation-record.json 路径
    :param styles_path: subtitle-styles.json 路径
    :param target_language: 目标语言（省略时读取翻译记录）
    :param audio_refs: 参考音列表
    :param vocals: 分离出的完整原声人声文件
    :returns: 规划结果回执字典
    """
    _log("🚧", "build", "开始构建 SeedAudio 配音规划与字幕草稿", work_dir=work.name)
    # 1. 读取并校验源片元数据、正式译稿与字幕样式
    media = read_object(media_path, "素材清单")
    video = media.get("video") or {}
    width, height = video.get("width"), video.get("height")
    duration = media.get("duration")
    if not all(is_number(v) and v > 0 for v in (width, height, duration)):
        raise ValueError("media.json 缺少有效的画面尺寸或时长")

    records = resolve_translation(read_object(translation_path, "翻译记录"))
    language = required_text(target_language or records.get("target_language"), "目标语言")
    styles = load_styles(styles_path)
    by_speaker, default_refs = parse_audio_refs(audio_refs)

    # 2. 校验对白与独立画面文字，构建字幕草稿
    seen_ids = set()
    segments = []
    dialogue_styles = {}
    for field, row, identity, start, end in prepared_rows(records, "segments", seen_ids):
        speaker = required_text(row.get("speaker"), f"{field}.speaker")
        spoken = required_text(row.get("spoken_text"), f"{field}.spoken_text")
        style_name = require_style(row.get("style", "narration"), styles, field)
        dialogue_styles[identity] = style_name
        segments.append({
            "id": identity,
            "start": start,
            "end": min(end, duration),
            "speaker": speaker,
            "source_corrected": row.get("source_corrected", ""),
            "spoken_text": spoken,
            "delivery": row.get("delivery", ""),
            "style": style_name,
        })
    segments.sort(key=lambda item: (item["start"], item["end"]))

    screen_cues = []
    for field, row, identity, start, end in prepared_rows(records, "screen_texts", seen_ids):
        text = required_text(row.get("subtitle_text"), f"{field}.subtitle_text")
        style_name = require_style(row.get("style", "title"), styles, field)
        screen_cues.append({
            "id": identity,
            "kind": "screen",
            "start": start,
            "end": end,
            "style": style_name,
            "text": text,
        })

    # 3. 按原声语义窗切分 SeedAudio 生成单元并生成各单元工具入参
    raw_units = split_units(segments, duration)
    if vocals:
        normalized = work / "seed-references" / "source-mono.wav"
        normalized.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-y", "-i", str(vocals),
                        "-vn", "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(normalized)],
                       check=True, timeout=180)
    planned_units = []
    for unit in raw_units:
        refs = by_speaker.get(unit["speaker"], default_refs)
        spans = []
        if not refs and vocals:
            output = work / "seed-references" / (unit["unit_id"] + ".wav")
            spans = cut_reference(normalized, unit, raw_units, output)
            refs = [str(output)]
        prompt = build_unit_prompt(language, unit, refs)
        request_args = {"prompt": prompt, "audio_reference_url_list": refs}
        planned_units.append({
            "unit_id": unit["unit_id"],
            "speaker": unit["speaker"],
            "reference_spans": spans,
            "tool": "audio_to_audio_plus",
            "window_start": unit["window_start"],
            "window_end": unit["window_end"],
            "target_duration": unit["target_duration"],
            "max_end": unit["max_end"],
            "segment_ids": [seg["id"] for seg in unit["segments"]],
            "request": request_args,
        })

    plan = {
        "schema_version": 1,
        "provider": "seed_audio",
        "target_language": language,
        "video_duration": duration,
        "background_audio_url": (media.get("separated_audio") or {}).get("background_audio_url"),
        "units": planned_units,
        "segments": segments,
    }
    plan_path = work / "seed-audio-plan.json"
    save_json(plan_path, plan)

    # 4. 保存兼容 finish_dubbing_subtitles.py 的字幕草稿
    draft = {
        "video": {"width": int(width), "height": int(height), "duration": duration},
        "styles": styles,
        "dialogue_styles": dialogue_styles,
        "subtitles": screen_cues,
    }
    source_layout = collect_source_dialogue_layout(work, records, styles, duration)
    if source_layout:
        draft["source_dialogue_layout"] = source_layout
    draft_path = work / "subtitles-draft.json"
    save_json(draft_path, draft)

    _log("✅", "build", "SeedAudio 配音规划完成", units=len(planned_units), segments=len(segments))
    return {
        "status": "ready",
        "plan": str(plan_path),
        "subtitles_draft": str(draft_path),
        "units": len(planned_units),
        "tools": sorted({u["tool"] for u in planned_units}),
        "next_action": "按 seed-audio-plan.json 依次调用宿主 SeedAudio 工具生成干声音轨，再运行 commit_seed_audio.py 完成验收与混音。",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--media", type=Path, help="默认读取 WORK_DIR/media/media.json")
    parser.add_argument("--translation", type=Path, help="默认读取 WORK_DIR/translation-record.json")
    parser.add_argument("--styles", type=Path, help="默认读取 WORK_DIR/subtitle-styles.json")
    parser.add_argument("--target-language", help="覆盖翻译记录中的目标语言")
    parser.add_argument("--vocals", type=Path, help="完整分离人声本地路径，按配音单元自动裁剪")
    parser.add_argument("--audio-ref", action="append", default=[],
                        help="用户指定的参考音，说话人=地址 或全局地址，覆盖自动裁剪")
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)

    work = args.work_dir.resolve()
    media_path = (args.media or (work / "media/media.json")).resolve()
    translation_path = (args.translation or (work / "translation-record.json")).resolve()
    styles_path = (args.styles or (work / "subtitle-styles.json")).resolve()
    try:
        receipt = build_plan(
            work, media_path, translation_path, styles_path,
            target_language=args.target_language,
            audio_refs=args.audio_ref,
            vocals=args.vocals,
        )
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, wave.Error, EOFError) as error:
        _log("❌", "build", "构建 SeedAudio 配音规划失败", error=str(error))
        receipt = {"status": "error", "code": "seed_audio_plan_failed", "message": str(error)}
    print(json.dumps(receipt, ensure_ascii=False))
    return 0 if receipt["status"] == "ready" else 2


if __name__ == "__main__":
    raise SystemExit(main())
