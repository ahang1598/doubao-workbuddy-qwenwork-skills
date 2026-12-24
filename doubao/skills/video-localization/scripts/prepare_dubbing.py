#!/usr/bin/env python3
"""Build the Dubbing request and subtitle draft from reviewed translations."""
import argparse
from difflib import SequenceMatcher
import json
import math
from pathlib import Path
import re
import unicodedata

from prepare_media import media_url, save_json
from resolve_translation import resolve_translation
from state_io import read_json, StateError


def read_object(path, name):
    try:
        return read_json(path, object_only=True)
    except StateError as error:
        raise ValueError(f"无法读取 {name} 的 JSON 对象: {error}") from error


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} 须为非空字符串")
    return value


def is_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def valid_subtitle_interval(start, end):
    try:
        return (is_number(start) and is_number(end) and 0 <= start < end
                and round(start * 100) < round(end * 100))
    except OverflowError:
        return False


def normalized(text):
    text = unicodedata.normalize("NFKC", text).casefold() if isinstance(text, str) else ""
    return "".join(c for c in text if c.isalnum() or unicodedata.category(c).startswith("M"))


def load_styles(path, *, used_names=None):
    styles = read_object(path, "字幕样式")
    if used_names is not None:
        styles = {name: style for name, style in styles.items() if name in used_names}
    for name, style in styles.items():
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or not isinstance(style, dict):
            raise ValueError("样式须为合法名称对应的 JSON 对象")
        font = required_text(style.get("font_file"), f"样式 {name} 的 font_file")
        style["font_file"] = str((path.parent / font).resolve())
    return styles


def require_style(value, styles, field):
    name = required_text(value, f"{field}.style")
    if name not in styles:
        raise ValueError(f"{field}.style 在字幕样式中未定义")
    return name


def cue_effects(row):
    return {key: row[key] for key in ("emphasis", "animation") if key in row}


def prepared_rows(records, key, seen):
    rows = records.get(key, [])
    if not isinstance(rows, list) or (key == "segments" and not rows):
        raise ValueError(f"{key} 须为数组，且 segments 至少有一段对白")
    if key == "segments" and len(rows) > 20_000:
        raise ValueError("segments 超过 20,000 段")
    for index, row in enumerate(rows):
        field = f"{key}[{index}]"
        if not isinstance(row, dict):
            raise ValueError(f"{field} 须为 JSON 对象")
        identity = required_text(row.get("id"), f"{field}.id")
        if key == "segments" and len(identity) > 128:
            raise ValueError(f"{field}.id 超过 128 字符，不能用作 Dubbing external_id")
        if identity in seen:
            raise ValueError(f"{field}.id 重复")
        seen.add(identity)
        start, end = row.get("start"), row.get("end")
        if not is_number(start) or not is_number(end) or not 0 <= start < end:
            raise ValueError(f"{field} 的起止时间无效")
        yield field, row, identity, start, end


def source_asr_cues(source_asr):
    if source_asr is None:
        return {}
    rows = source_asr.get("subtitles")
    if source_asr.get("status") != "completed" or not isinstance(rows, list):
        raise ValueError("原声 ASR 文件须为已完成的识别结果，且包含 subtitles")
    by_speaker = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        start, end = row.get("start_time"), row.get("end_time")
        speaker, text = row.get("speaker"), normalized(row.get("subtitle_text"))
        if speaker is not None and text and is_number(start) and is_number(end) and 0 <= start < end:
            by_speaker.setdefault(str(speaker), set()).add((start, end, text))
    return {speaker: sorted(cues) for speaker, cues in by_speaker.items()}


def matches_source_edge(text, recognized, *, at_end):
    # A merged translated row can cover several ASR rows. Compare the edge cue only.
    edge = text[-len(recognized):] if at_end else text[:len(recognized)]
    return edge == recognized or (len(recognized) >= 8 and len(text) >= len(recognized) - 1
                                  and SequenceMatcher(None, edge, recognized, autojunk=False).ratio() >= 0.8)


def restore_speaker_boundaries(segments, source_texts, source_asr):
    asr_by_speaker = source_asr_cues(source_asr)
    by_speaker = {}
    for segment in segments:
        by_speaker.setdefault(segment["speaker_id"], []).append(segment)

    for speaker, rows in by_speaker.items():
        recognized = asr_by_speaker.get(speaker, [])
        for left, right in zip(rows, rows[1:]):
            if left["end_s"] <= right["start_s"]:
                continue
            left_text = source_texts[left["external_id"]]
            right_text = source_texts[right["external_id"]]
            boundaries = {
                (end, next_start)
                for (start, end, text), (next_start, next_end, next_text) in zip(recognized, recognized[1:])
                if start < left["end_s"] and next_end > right["start_s"]
                and left["start_s"] < end <= next_start < right["end_s"]
                and matches_source_edge(left_text, text, at_end=True)
                and matches_source_edge(right_text, next_text, at_end=False)
            }
            if len(boundaries) == 1:
                left["end_s"], right["start_s"] = boundaries.pop()


def build_inputs(media, records, styles, source_language, target_language, source_asr=None, *, dialogue_styles=None):
    try:
        url = media_url(required_text(media["mix"]["url"], "mix.url"))
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("media.json 缺少有效的完整混音地址 mix.url，请先登记提音结果") from error
    try:
        video = {"width": media["video"]["width"], "height": media["video"]["height"],
                 "duration": media["duration"]}
    except (KeyError, TypeError) as error:
        raise ValueError("media.json 缺少视频尺寸或时长") from error
    if (any(type(video[key]) is not int or video[key] < 1 for key in ("width", "height"))
            or not is_number(video["duration"]) or video["duration"] <= 0):
        raise ValueError("media.json 的视频尺寸或时长无效")

    resolved = resolve_translation(records)
    dialogue_styles = dialogue_styles or {}
    seen = set()
    segments, source_texts = [], {}
    for field, row, identity, start, end in prepared_rows(resolved, "segments", seen):
        require_style(dialogue_styles.get(identity, row.get("style", "narration")), styles, field)
        original = required_text(row.get("source_corrected"), f"{field}.source_corrected")
        source_texts[identity] = normalized(row.get("source_raw")) or normalized(original)
        segments.append({
            "external_id": identity,
            "speaker_id": required_text(row.get("speaker"), f"{field}.speaker"),
            "start_s": start,
            "end_s": end,
            "text": original,
            "translation": required_text(row.get("spoken_text"), f"{field}.spoken_text"),
        })
    segments.sort(key=lambda segment: segment["start_s"])
    restore_speaker_boundaries(segments, source_texts, source_asr)
    for segment in segments:
        start, end = segment["start_s"], segment["end_s"]
        duration = end - start
        # Decimal timestamps can lose one ULP when subtracted as floats.
        tolerance = math.ulp(max(1, start, end))
        if duration < 0.1 - tolerance or duration > 25 + tolerance:
            raise ValueError(
                f"Dubbing 段 {segment['external_id']} 时长 {duration:.15g}s（{start}–{end}s），"
                "须为 0.1～25 秒；按原声切点调整分段后重试"
            )
    screen = []
    for field, row, identity, start, end in prepared_rows(resolved, "screen_texts", seen):
        style = require_style(row.get("style"), styles, field)
        if not round(start * 100) < round(end * 100) <= round(video["duration"] * 100):
            raise ValueError(f"{field} 的时间超出视频或量化后为空")
        screen.append({
            "id": identity, "start": start, "end": end, "style": style, "kind": "screen",
            "text": required_text(row.get("subtitle_text"), f"{field}.subtitle_text"),
            **cue_effects(row),
        })
    request = {
        "source_url": url,
        "source_language": required_text(source_language, "source_language"),
        "target_language": required_text(target_language, "target_language"),
        "transcript": {"segments": sorted(segments, key=lambda segment: segment["start_s"])},
    }
    draft = {"video": video, "styles": styles, "subtitles": sorted(screen, key=lambda cue: cue["start"])}
    dialogue_subtitles = {}
    for row in resolved["segments"]:
        identity = row["id"]
        text = required_text(row.get("spoken_text"), f"对白 {identity} 的 spoken_text")
        dialogue_subtitles[identity] = {"text": text, **cue_effects(row)}
        if identity in dialogue_styles:
            dialogue_subtitles[identity]["style"] = dialogue_styles[identity]
    if dialogue_subtitles:
        draft["dialogue_subtitles"] = dialogue_subtitles
    return request, draft


def source_dialogue_layout(source, groups, records, duration, *, dialogue_styles=None):
    """Carry confirmed original subtitle screens into the subtitle draft."""
    source_rows = {row["id"]: row for row in source["segments"]}
    record_rows = {row["id"]: row for row in records["segments"]}
    dialogue_styles = dialogue_styles or {}
    captions = {}
    for group in groups["segments"]:
        identity = group["id"]
        for source_id in group["source_ids"]:
            style = dialogue_styles.get(source_id, record_rows[identity].get("style", "narration"))
            for ocr in source_rows[source_id].get("ocr", []):
                if ocr.get("label") != "dialogue" or not normalized(ocr["text"]):
                    continue
                start, end = ocr["start"], min(ocr["end"], duration)
                if round(start * 100) >= round(end * 100):
                    continue
                overlap = min(group["end"], end) - max(group["start"], start)
                if overlap > captions.get(ocr["id"], (0,))[0]:
                    captions[ocr["id"]] = (overlap, identity, {
                        "start": start, "end": end, "style": style, "source_text": ocr["text"]})
    layout = {}
    for _, identity, display in sorted(captions.values(), key=lambda value: value[2]["start"]):
        displays = layout.setdefault(identity, [])
        if displays:
            previous = displays[-1]
            left, right = normalized(previous["source_text"]), normalized(display["source_text"])
            if display["style"] == previous["style"] and display["start"] <= previous["end"] + 0.1 and (
                    left == right or min(len(left), len(right)) >= 4 and (left in right or right in left)):
                previous["end"] = max(previous["end"], display["end"])
                if len(right) > len(left):
                    previous["source_text"] = display["source_text"]
                continue
        displays.append(display)
    return layout


def load_dialogue_styles(translation, styles):
    source_path = translation.with_name("translation-input.json")
    if not source_path.is_file():
        return {}
    source = read_object(source_path, "翻译输入")
    if source.get("mode") != "dubbing":
        return {}
    return {row["id"]: require_style(row["style"], styles, row["id"])
            for row in source.get("segments", []) if "style" in row}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--media", required=True, type=Path)
    parser.add_argument("--translation", required=True, type=Path)
    parser.add_argument("--styles", required=True, type=Path)
    parser.add_argument("--source-language", required=True)
    parser.add_argument("--target-language", required=True)
    parser.add_argument("--source-asr", type=Path, help="原声 ASR 完成结果，用于恢复重叠处的发声边界")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        records = read_object(args.translation, "翻译记录")
        source_asr = read_object(args.source_asr, "原声 ASR") if args.source_asr else None
        styles = load_styles(args.styles)
        dialogue_styles = load_dialogue_styles(args.translation, styles)
        request, draft = build_inputs(
            read_object(args.media, "素材清单"), records,
            styles, args.source_language, args.target_language,
            source_asr, dialogue_styles=dialogue_styles,
        )
        source_path = args.translation.with_name("translation-source.json")
        if source_path.exists():
            source = read_object(source_path, "翻译原文")
            if source.get("mode") == "dubbing":
                groups = read_object(args.translation.with_name("translation-groups.json"), "配音段映射")
                draft["source_dialogue_layout"] = source_dialogue_layout(
                    source, groups, records, draft["video"]["duration"], dialogue_styles=dialogue_styles)
        args.output.mkdir(parents=True, exist_ok=True)
        draft_path = args.output / "subtitles-draft.json"
        request_path = args.output / "dubbing-request.json"
        saved_rows = {row["id"]: row for row in records["segments"]}
        adjusted = []
        for segment in request["transcript"]["segments"]:
            identity = segment["external_id"]
            row = saved_rows[identity]
            if (row["start"], row["end"]) != (segment["start_s"], segment["end_s"]):
                row.update(start=segment["start_s"], end=segment["end_s"])
                adjusted.append(identity)
        if adjusted:
            save_json(args.translation, records)
        save_json(draft_path, draft)
        save_json(request_path, request)
    except (OSError, ValueError, OverflowError) as error:
        parser.exit(2, f"准备 Dubbing 输入失败：{error}\n")
    print(json.dumps({"request": str(request_path), "subtitle_draft": str(draft_path),
                      "timing_adjustments": adjusted}, ensure_ascii=False))


if __name__ == "__main__":
    main()
