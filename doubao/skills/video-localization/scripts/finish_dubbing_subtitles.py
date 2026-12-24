#!/usr/bin/env python3
"""Build timed subtitles after Dubbing and reuse the project's ASR task."""
import argparse
from bisect import bisect_left
from collections import Counter
from difflib import SequenceMatcher
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unicodedata

from prepare_dubbing import (
    cue_effects, is_number, normalized, read_object, required_text, require_style, valid_subtitle_interval,
)
from prepare_media import digest, save_json


# 原生 mediakit-cli asr-subtitles 支持的常用语言码映射；未列出语言自动省略 --language
ASR_LANGUAGES = {
    "zh": "cmn-Hans-CN",
    "cmn": "cmn-Hans-CN",
    "en": "eng-US",
    "eng": "eng-US",
    "es": "spa-ES",
    "spa": "spa-ES",
    "id": "ind-ID",
    "ind": "ind-ID",
}
FAILED_TASK_STATUSES = {"failed", "canceled", "cancelled"}
ASR_WORD_SEARCH_SECONDS = 0.5
ASR_WAIT_SECONDS = 180
# 字幕同步门禁阈值：覆盖率不足或起点漂移超限时阻断正式导出
MIN_SYNC_COVERAGE = 0.8
MAX_SYNC_OFFSET_P90_SECONDS = 1.5
MAX_SYNC_OFFSET_SECONDS = 3.0


def _log_sync(icon, stage, message, **fields):
    """向 stderr 输出结构化同步日志，避免污染 stdout JSON 回执。"""
    suffix = " ".join(f"{k}={v}" for k, v in fields.items() if v is not None)
    line = f"{icon} [SubtitleSync-{stage}] {message}"
    if suffix:
        line = f"{line} {suffix}"
    print(line, file=sys.stderr, flush=True)


def mediakit(arguments, timeout):
    try:
        result = subprocess.run(["mediakit-cli", *arguments], capture_output=True,
                                text=True, timeout=timeout)
        response = json.loads(result.stdout)
        return (response if isinstance(response, dict) else {}), result.returncode
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return {}, 1


def asr_language(target_language):
    base = target_language.lower().replace("_", "-").split("-", 1)[0]
    return ASR_LANGUAGES.get(base)


def query_task(task_id, task_type, wait_seconds):
    arguments = ["shared", "query-task", "--task-id", task_id]
    if wait_seconds > 0:
        arguments.extend(["--poll-complete", "--poll-interval-seconds", "5",
                          "--max-poll-timeout-seconds", str(wait_seconds)])
    result, code = mediakit(arguments, wait_seconds + 10)
    if result.get("task_id") != task_id or result.get("task_type", task_type) != task_type:
        return {}
    if result.get("status") == "completed" and (code or result.get("success") is False):
        return {}
    return result


def resolve_audio_path(work, project):
    """定位验收通过的配音干声本地路径并校验 SHA-256。"""
    audio_info = project.get("audio") or {}
    expected_sha = audio_info.get("sha256")
    candidates = []
    if isinstance(audio_info.get("path"), str) and audio_info["path"]:
        candidates.append(Path(audio_info["path"]))
    candidates.extend([
        work / "dubbing-result/dubbed-audio.wav",
        work / "dubbing-result/dubbed-audio",
    ])
    for candidate in candidates:
        if candidate.is_file():
            if expected_sha and digest(candidate) != expected_sha:
                raise ValueError("配音音轨校验值不符，请重新核对 commit_seed_audio.py 产物")
            return candidate
    raise ValueError("配音干声音轨缺失，请先执行 commit_seed_audio.py")


def resolve_asr(state_path, project, target_language):
    """直接调用原生 mediakit-cli asr-subtitles 获取配音音轨时间戳并持久化任务状态。"""
    binding = {
        "project_id": project["data"]["project_id"],
        "language": target_language,
        "audio_sha256": project["audio"]["sha256"],
    }
    if state_path.exists():
        state = read_object(state_path, "配音 ASR 状态")
        if state.get("input") != binding:
            raise ValueError("配音 ASR 状态与当前项目或音轨不一致")
    else:
        state = None

    if state is None:
        state = {"input": binding, "provider": "asr-subtitles", "status": "preparing_audio"}
        save_json(state_path, state)

    if state["status"] == "preparing_audio":
        work = state_path.parent
        audio = resolve_audio_path(work, project)
        command = ["video", "asr-subtitles", "--audio-url", str(audio)]
        lang_code = asr_language(target_language)
        if lang_code:
            command.extend(["--language", lang_code])
        # 提交前先落盘占位，避免响应丢失时重复提交云端识别
        state.update(status="submission_unconfirmed", audio_path=str(audio))
        save_json(state_path, state)
        result, _ = mediakit(command, 30)
        task_id = result.get("task_id")
        if isinstance(task_id, str) and task_id and result.get("success") is not False:
            state.update(status="waiting", task_id=task_id)
            save_json(state_path, state)

    if state["status"] != "waiting":
        return state

    if not isinstance(state.get("task_id"), str) or not state["task_id"]:
        return {**state, "status": "invalid_state"}
    if not is_number(state.get("wait_until")):
        state["wait_until"] = time.time() + ASR_WAIT_SECONDS
        save_json(state_path, state)
    remaining = max(0, min(50, int(state["wait_until"] - time.time())))
    result = query_task(state["task_id"], "asr-subtitles", remaining)
    status = result.get("status")
    if status == "completed":
        subtitles = result.get("subtitles", [])
        state.update(status="invalid_result" if not isinstance(subtitles, list) else "completed",
                     subtitles=subtitles if isinstance(subtitles, list) else [])
        save_json(state_path, state)
    elif status in FAILED_TASK_STATUSES:
        state["status"] = "failed"
        save_json(state_path, state)
    if state["status"] == "waiting" and time.time() >= state["wait_until"]:
        return {**state, "status": "timed_out"}
    return state


def asr_cues(rows, duration):
    cues = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            continue
        start, end = row.get("start_time"), row.get("end_time")
        text = normalized(row.get("subtitle_text"))
        if text and is_number(start) and is_number(end) and 0 <= start < end and start < duration:
            end = min(end, duration)
            if round(start * 100) < round(end * 100):
                cues.append((start, end, row["subtitle_text"]))
    return sorted(cues)


def match_asr(cue, recognized):
    text = normalized(cue.get("spoken_text", cue["text"]))
    candidates = []
    for i, (start, end, _) in enumerate(recognized):
        if start >= cue["end"]:
            break
        if end <= cue["start"]:
            continue
        combined = ""
        for _, end, part in recognized[i:i + 3]:
            combined += normalized(part)
            if round(start * 100) >= round(end * 100):
                continue
            score = SequenceMatcher(None, text, combined, autojunk=False).ratio()
            if score == 1 or (len(text) >= 8 and score >= 0.85):
                candidates.append((score, start, end))
    if candidates:
        score, start, end = max(candidates)
        if all(other <= score - 0.05 or (a, b) == (start, end) for other, a, b in candidates):
            return start, end
    return None


def ordered_asr_matches(cues, recognized):
    """Anchor the complete submitted dialogue to short ASR rows in source order."""
    expected, ranges = [], []
    for cue in cues:
        start = len(expected)
        expected.extend(word for token in cue.get("spoken_text", cue["text"]).split()
                        if (word := normalized(token)))
        ranges.append((start, len(expected)))
    words, anchors = [], []
    for row_index, (start, end, text) in enumerate(recognized):
        tokens = [word for token in text.split() if (word := normalized(token))]
        total, offset = sum(map(len, tokens)), 0
        for word in tokens:
            words.append(word)
            anchors.append((start + (end-start) * offset / total,
                            start + (end-start) * (offset+len(word)) / total, row_index))
            offset += len(word)
    mapping = {a+i: b+i for a, b, size in SequenceMatcher(
        None, expected, words, autojunk=False).get_matching_blocks() for i in range(size)}
    matches, edges = [], []
    for cue, (start, end) in zip(cues, ranges):
        found = [mapping[i] for i in range(start, end) if i in mapping]
        if not found:
            matches.append(None)
            edges.append(None)
            continue
        first, last = found[0], found[-1]
        text = normalized(cue.get("spoken_text", cue["text"]))
        combined = "".join(words[first:last+1])
        score = SequenceMatcher(None, text, combined, autojunk=False).ratio()
        if score != 1 and (len(text) < 8 or score < 0.85):
            matches.append(None)
            edges.append(None)
            continue
        first_row, last_row = anchors[first][2], anchors[last][2]
        matches.append((recognized[first_row][0], recognized[last_row][1]))
        edges.append((first, last, first_row, last_row))
    for i in range(1, len(matches)):
        left, right = edges[i-1], edges[i]
        if left and right and left[3] == right[2]:
            # When an ASR row crosses a dialogue boundary, interpolate only
            # that shared row instead of assigning the whole row to both cues.
            matches[i-1] = (matches[i-1][0], anchors[left[1]][1])
            matches[i] = (anchors[right[0]][0], matches[i][1])
    return matches


def apply_asr(cues, recognized, *, fixed_ids=()):
    ordered = ordered_asr_matches(cues, recognized)
    matches = [None if cue.get("id") in fixed_ids else match or match_asr(cue, recognized)
               for cue, match in zip(cues, ordered)]
    original = [(cue["start"], cue["end"]) for cue in cues]
    # Revert neighboring matches together when they would introduce an overlap.
    while True:
        times = [match or fallback for match, fallback in zip(matches, original)]
        conflicts = set()
        for i in range(1, len(times)):
            if round(times[i - 1][1] * 100) > round(times[i][0] * 100):
                conflicts.update(j for j in (i - 1, i) if matches[j] is not None)
        if not conflicts:
            break
        for i in conflicts:
            matches[i] = None
    for cue, match in zip(cues, matches):
        cue["timing_basis"] = "asr" if match else "dubbing"
        if match:
            cue["start"], cue["end"] = match
    return sum(match is not None for match in matches)


def text_boundary_offsets(text, expected):
    offsets = {}
    # Prefix normalization retains offsets through composed accents and ligatures.
    # Keep punctuation/spacing with the preceding piece, except opening brackets.
    for i in range(1, len(text)):
        left, right = text[i-1], text[i]
        if unicodedata.category(right).startswith("M") or left in "([{“‘«「『【《":
            continue
        if left.isalnum() and right.isalnum() and not all(
                "CJK" in unicodedata.name(char, "") for char in (left, right)):
            continue
        joiners = "'’-‐‑"
        if (right in joiners and left.isalnum() and i+1 < len(text) and text[i+1].isalnum()
                or left in joiners and right.isalnum() and i > 1 and text[i-2].isalnum()):
            continue
        if (right == "." and left.isdigit() and i+1 < len(text) and text[i+1].isdigit()
                or left == "." and right.isdigit() and i > 1 and text[i-2].isdigit()):
            continue
        prefix = normalized(text[:i])
        if expected.startswith(prefix):
            offsets[len(prefix)] = i
    return offsets


def split_text_at_asr_boundaries(text, parts):
    """Map ASR row boundaries to original text offsets without using its wording."""
    expected = normalized(text)
    observed_parts = [normalized(part) for part in parts]
    observed = "".join(observed_parts)
    matcher = SequenceMatcher(None, expected, observed, autojunk=False)
    if not expected or not all(observed_parts) or matcher.ratio() < 0.85:
        return None
    mapping = {b+i: a+i for a, b, size in matcher.get_matching_blocks() for i in range(size)}
    offsets = text_boundary_offsets(text, expected)
    cuts, boundary = [0], 0
    for part in observed_parts[:-1]:
        boundary += len(part)
        left, right = mapping.get(boundary-1), mapping.get(boundary)
        if left is None or right != left+1 or right not in offsets:
            return None
        cut = offsets[right]
        if cut <= cuts[-1]:
            return None
        cuts.append(cut)
    cuts.append(len(text))
    slices = [text[a:b] for a, b in zip(cuts, cuts[1:])]
    for piece, observed_part in zip(slices, observed_parts):
        original = normalized(piece)
        score = SequenceMatcher(None, original, observed_part, autojunk=False).ratio()
        if score != 1 and (len(original) < 8 or score < 0.85):
            return None
    return slices


def split_asr_cues(cues, recognized, reserved_ids=()):
    """Keep ASR display segments separate from the larger dubbing segments."""
    used_ids = set(reserved_ids) | {cue["id"] for cue in cues}
    output, review_ids = [], []
    for cue in cues:
        rows = [(max(start, cue["start"]), min(end, cue["end"]), text)
                for start, end, text in recognized
                if start < cue["end"] and end > cue["start"]]
        if cue["timing_basis"] != "asr" or len(rows) < 2:
            output.append(cue)
            continue
        slices = split_text_at_asr_boundaries(cue["text"], [row[2] for row in rows])
        valid_times = all(round(start*100) < round(end*100) for start, end, _ in rows)
        valid_times = valid_times and all(round(left[1]*100) <= round(right[0]*100)
                                          for left, right in zip(rows, rows[1:]))
        if slices is None or not valid_times:
            output.append(cue)
            review_ids.append(cue["id"])
            continue
        for index, ((start, end, _), text) in enumerate(zip(rows, slices), 1):
            identity = f"{cue['id']}-asr-{index}"
            while identity in used_ids:
                identity += "-part"
            used_ids.add(identity)
            output.append({**cue, "id": identity, "parent_id": cue["id"],
                           "start": start, "end": end, "text": text})
    return output, review_ids


def validate_dialogue_layout(layout, cues, styles, duration, *, min_displays=2):
    fields = {"start", "end", "style"}
    for identity, displays in layout.items():
        if identity not in cues or not isinstance(displays, list) or len(displays) < min_displays:
            raise ValueError(f"{identity} 须对应一个配音段并包含至少 {min_displays} 个原片字幕分段")
        previous_start = -1
        for display in displays:
            if (not isinstance(display, dict) or not fields <= display.keys()
                    or display.keys() - fields - {"source_text"}):
                raise ValueError(f"{identity} 的原片字幕分段须包含 start、end 和 style")
            if "source_text" in display:
                required_text(display["source_text"], f"{identity}.source_text")
            start, end = display["start"], display["end"]
            if (not is_number(start) or not is_number(end)
                    or not previous_start < start < end <= duration or start < 0
                    or round(start * 100) >= round(end * 100)):
                raise ValueError(f"{identity} 的原片字幕分段起止或顺序无效")
            require_style(display["style"], styles, identity)
            previous_start = start


def apply_dialogue_layout(cues, layout):
    by_parent = {}
    for cue in cues:
        by_parent.setdefault(cue.get("parent_id"), []).append(cue)
    unmatched = []
    for identity, displays in layout.items():
        parts = by_parent.get(identity, [])
        if len(parts) != len(displays) or any(
                max(display["start"], cue["start"]) >= min(display["end"], cue["end"])
                for cue, display in zip(parts, displays)):
            unmatched.append(identity)
            continue
        for cue, display in zip(parts, displays, strict=True):
            cue.update(start=display["start"], end=display["end"], style=display["style"], timing_basis="source_video")
    return unmatched


def layout_cut_options(cue, displays):
    if not all("source_text" in display for display in displays):
        raise ValueError(f"{cue['id']} 的字幕切点需要各显示区间的原片 source_text")
    text = cue["text"]
    binding = {"id": cue["id"], "text": text, "displays": displays}
    digest = hashlib.sha256(json.dumps(binding, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    expected = normalized(text)
    offsets = text_boundary_offsets(text, expected)
    return digest, sorted(offset for boundary, offset in offsets.items() if 0 < boundary < len(expected))


def inspect_layout_cuts(cues, layout):
    segments = {}
    for identity, displays in layout.items():
        if len(displays) < 2:
            continue
        cue = cues[identity]
        digest, offsets = layout_cut_options(cue, displays)
        edges = [0, *offsets, len(cue["text"])]
        segments[identity] = {"input_sha256": digest, "displays": displays, "pieces": [
            {"end": end, "text": cue["text"][start:end]}
            for start, end in zip(edges, edges[1:])
        ]}
    return {"segments": segments}


def validated_cuts(cue, displays, decision):
    identity = cue["id"]
    if not isinstance(decision, dict) or decision.keys() != {"input_sha256", "cuts"}:
        raise ValueError(f"{identity} 的字幕切点须包含 input_sha256 和 cuts")
    digest, offsets = layout_cut_options(cue, displays)
    if decision["input_sha256"] != digest:
        raise ValueError(f"{identity} 的字幕切点与当前译文或原片布局不一致")
    cuts = decision["cuts"]
    if (not isinstance(cuts, list) or len(cuts) != len(displays) - 1
            or any(type(cut) is not int or cut not in offsets for cut in cuts)
            or any(a >= b for a, b in zip(cuts, cuts[1:]))):
        raise ValueError(f"{identity} 的字幕切点数量、顺序或位置无效")
    return cuts


def cut_dialogue_for_layout(cues, layout, decisions, reserved_ids):
    used_ids = set(reserved_ids) | cues.keys()
    output = []
    for identity, decision in decisions.items():
        cue, displays = cues[identity], layout[identity]
        cuts = validated_cuts(cue, displays, decision)
        text = cue["text"]
        edges = [0, *cuts, len(text)]
        for index, (display, start, end) in enumerate(zip(displays, edges[:-1], edges[1:], strict=True), 1):
            part_id = f"{identity}-layout-{index}"
            while part_id in used_ids:
                part_id += "-part"
            used_ids.add(part_id)
            output.append({**cue, "id": part_id, "parent_id": identity, "text": text[start:end],
                           "start": display["start"], "end": display["end"], "style": display["style"],
                           "timing_basis": "source_video"})
    return output


def layout_word_edges(cue, words, word_starts):
    """Find the words of this cue even when speech crosses its submitted time."""
    earliest = cue["start"] - ASR_WORD_SEARCH_SECONDS
    latest = cue["end"] + ASR_WORD_SEARCH_SECONDS
    first = bisect_left(word_starts, earliest)
    last = bisect_left(word_starts, latest)
    words = [word for word in words[first:last] if word[1] <= latest]
    expected = normalized(cue["text"])
    if not expected or not words:
        return {}, {}

    observed = "".join(word[2] for word in words)
    boundaries = {0: 0}
    cursor = 0
    for index, (_, _, word) in enumerate(words, 1):
        cursor += len(word)
        boundaries[cursor] = index
    # A unique whole-word match can exclude words from adjacent dialogue.
    exact = []
    for offset, first_word in boundaries.items():
        after_word = boundaries.get(offset + len(expected))
        if after_word is None or not observed.startswith(expected, offset):
            continue
        start, end = words[first_word][0], words[after_word - 1][1]
        if start < cue["end"] and end > cue["start"]:
            exact.append((first_word, after_word))
    if len(exact) > 1:
        exact = [(a, b) for a, b in exact if cue["start"] <= words[a][0] and words[b - 1][1] <= cue["end"]]
        if len(exact) != 1:
            return {}, {}
    if exact:
        first_word, after_word = exact[0]
        words = words[first_word:after_word]
        matches = [(0, 0, len(expected))]
    else:
        overlapping = [word for word in words if word[0] < cue["end"] and word[1] > cue["start"]]
        contained = [word for word in overlapping if cue["start"] <= word[0] and word[1] <= cue["end"]]
        # A crossing word may belong to the next cue. Keep the better text match.
        trials = [(SequenceMatcher(None, expected, "".join(word[2] for word in candidate), autojunk=False),
                   candidate) for candidate in (contained, overlapping)]
        match, words = max(trials, key=lambda trial: trial[0].ratio())
        if match.ratio() < 0.85:
            return {}, {}
        matches = match.get_matching_blocks()
    if any(left[1] > right[0] for left, right in zip(words, words[1:])):
        return {}, {}
    offsets = {b + i: a + i for a, b, size in matches for i in range(size)}
    starts, ends, cursor = {}, {}, 0
    for start, end, text in words:
        first = offsets.get(cursor)
        if text and first is not None and all(offsets.get(cursor + i) == first + i for i in range(len(text))):
            starts[first], ends[first + len(text)] = start, end
        cursor += len(text)
    return starts, ends


def source_display_times(cue, displays):
    first, last = displays[0]["start"], max(row["end"] for row in displays)
    scale = (cue["end"] - cue["start"]) / (last - first)
    times = [(cue["start"] + (row["start"] - first) * scale,
              cue["start"] + (row["end"] - first) * scale) for row in displays]
    return [(start, min(end, times[i + 1][0]) if i + 1 < len(times) else end)
            for i, (start, end) in enumerate(times)]


def automatic_layout_cuts(cue, times, starts, ends):
    text = cue["text"]
    expected = normalized(text)
    options = [(index, offset) for index, offset in sorted(text_boundary_offsets(text, expected).items())
               if 0 < index < len(expected)]
    count = len(times) - 1
    if len(options) < count:
        return None
    chosen, lower = [], 0
    duration = cue["end"] - cue["start"]
    for i, ((_, end), (start, _)) in enumerate(zip(times, times[1:])):
        target = ((end + start) / 2 - cue["start"]) / duration
        def score(option):
            index, offset = option
            left, right = ends.get(index), starts.get(index)
            position = ((left + right) / 2 - cue["start"]) / duration if left is not None and right is not None \
                else index / len(expected)
            punctuation = text[:offset].rstrip().endswith(tuple("。！？、，；.!?,;:—…"))
            return abs(position - target) - (0.12 if punctuation else 0)
        upper = len(options) - (count - i) + 1
        lower = min(range(lower, upper), key=lambda j: score(options[j]))
        chosen.append(options[lower][1])
        lower += 1
    return chosen


def _interpolate_segment_words(row, duration):
    """
    当 ASR 仅返回分段时间而缺少词级 words 时，按词/字符权重在分段内线性插值估算词时间戳，
    防止原片分屏路径因缺少 words 而全部回退原片时间窗。
    """
    start, end = row.get("start_time"), row.get("end_time")
    # mediakit-cli asr-subtitles 句级字段为 subtitle_text，同时兼容通用 text 字段
    raw_text = str(row.get("subtitle_text") or row.get("text") or "").strip()
    if not (raw_text and is_number(start) and is_number(end)):
        return []
    seg_start = max(0.0, float(start))
    seg_end = min(float(end), duration)
    if seg_start >= seg_end:
        return []
    tokens = [tok for tok in re.findall(r"[A-Za-z0-9']+|[\u4e00-\u9fff]|[^\s]", raw_text) if normalized(tok)]
    if not tokens:
        return []
    weights = [max(1, len(normalized(tok))) for tok in tokens]
    total_weight = sum(weights)
    span = seg_end - seg_start
    cursor = 0
    estimated = []
    for tok, weight in zip(tokens, weights):
        w_start = seg_start + span * (cursor / total_weight)
        cursor += weight
        w_end = seg_start + span * (cursor / total_weight)
        norm = normalized(tok)
        if norm and w_start < w_end:
            estimated.append((w_start, w_end, norm))
    return estimated


def fit_layout_times(screens, earliest, latest, *, anchor_basis="asr_word"):
    """Preserve ordered speech anchors and fit estimated edges around them."""
    if not screens:
        return
    # Preserve any overlap that was already present in the submitted timings.
    lower = round(min(earliest, screens[0][1][0]) * 100)
    ceiling = round(max(latest, screens[-1][1][1]) * 100) - len(screens)
    anchors = []
    estimates = []
    for index, (_, fallback, speech) in enumerate(screens):
        for edge, (estimated, spoken) in enumerate(zip(fallback, speech, strict=True)):
            # Subtract the minimum one-centisecond duration of each screen.
            offset = index + edge
            estimates.append((estimated, offset))
            if spoken is None:
                continue
            position = round(spoken * 100) - offset
            if not lower <= position <= ceiling:
                continue
            if anchors and anchors[-1][1] > position:
                anchors.pop()
                continue
            anchors.append((index * 2 + edge, position, spoken))

    accepted = {index for index, _, _ in anchors}
    upcoming = iter(anchors)
    next_anchor = next(upcoming, None)
    times = []
    for index, (estimated, offset) in enumerate(estimates):
        if next_anchor and next_anchor[0] == index:
            _, lower, spoken = next_anchor
            times.append(spoken)
            next_anchor = next(upcoming, None)
            continue
        position = round(estimated * 100) - offset
        upper = next_anchor[1] if next_anchor else ceiling
        fitted = max(lower, min(upper, position))
        times.append(estimated if fitted == position else (fitted + offset) / 100)
    for index, (piece, fallback, _) in enumerate(screens):
        start, end = index * 2, index * 2 + 1
        basis = anchor_basis if start in accepted and end in accepted else "source_layout"
        # 记录该分屏的原片参考起点，供后续偏差统计使用（输出前清理）
        piece.update(start=times[start], end=times[end], timing_basis=basis, _source_start=fallback[0])


def time_source_layout(cues, layout, decisions, rows, reserved_ids, *, duration):
    timed_words = set()
    used_segment_interpolation = False
    for row in rows if isinstance(rows, list) else ():
        if not isinstance(row, dict):
            continue
        items = row.get("words")
        row_words = []
        for word in items if isinstance(items, list) else ():
            if isinstance(word, dict):
                start, end, text = word.get("start_time"), word.get("end_time"), normalized(word.get("text"))
                if text and is_number(start) and is_number(end) and 0 <= start < min(end, duration):
                    row_words.append((start, min(end, duration), text))
        if row_words:
            timed_words.update(row_words)
        else:
            # 仅返回分段时间、无词级时间戳时，按段内词序插值生成估算边界并显式标记
            estimated_words = _interpolate_segment_words(row, duration)
            if estimated_words:
                timed_words.update(estimated_words)
                used_segment_interpolation = True
    anchor_basis = "asr_segment_estimated" if used_segment_interpolation else "asr_word"
    words = sorted(timed_words)
    word_starts = [word[0] for word in words]
    selected, timing, word_edges, review = {}, {}, {}, []
    for identity, displays in layout.items():
        cue = cues[identity]
        timing[identity] = source_display_times(cue, displays)
        starts, ends = layout_word_edges(cue, words, word_starts)
        word_edges[identity] = starts, ends
        if identity in decisions:
            selected[identity] = decisions[identity]
        else:
            cuts = automatic_layout_cuts(cue, timing[identity], starts, ends)
            if cuts is None:
                review.append(identity)
                continue
            digest, _ = layout_cut_options(cue, displays)
            selected[identity] = {"input_sha256": digest, "cuts": cuts}
    pieces = cut_dialogue_for_layout(cues, layout, selected, reserved_ids)
    by_parent = {}
    for piece in pieces:
        by_parent.setdefault(piece["parent_id"], []).append(piece)
    output, screens = [], []
    previous_end = 0
    for identity, cue in cues.items():
        group = by_parent.get(identity)
        fallback = timing.get(identity, [])
        if not group or any(round(start * 100) >= round(end * 100) for start, end in fallback):
            if group:
                review.append(identity)
            fit_layout_times(screens, previous_end, cue["start"], anchor_basis=anchor_basis)
            screens = []
            previous_end = cue["end"]
            continue
        if screens and round(screens[-1][1][1] * 100) > round(fallback[0][0] * 100):
            fit_layout_times(screens, previous_end, fallback[0][0], anchor_basis=anchor_basis)
            previous_end = screens[-1][1][1]
            screens = []
        starts, ends = word_edges[identity]
        cursor = 0
        for piece, (start, end) in zip(group, fallback, strict=True):
            stop = cursor + len(normalized(piece["text"]))
            screens.append((piece, (start, end), (starts.get(cursor), ends.get(stop))))
            cursor = stop
        output.extend(group)
    fit_layout_times(screens, previous_end, duration, anchor_basis=anchor_basis)
    return output, review


def build_cues(draft, records, transcript):
    styles, duration = draft["styles"], draft["video"]["duration"]
    record_rows = records.get("segments")
    by_id = {row["id"]: row for row in record_rows if isinstance(row, dict) and isinstance(row.get("id"), str)
             and isinstance(row.get("source_corrected"), str)} if isinstance(record_rows, list) else {}
    by_source = {}
    for row in by_id.values():
        by_source.setdefault(normalized(row["source_corrected"]), []).append(row)
    used_ids = {cue["id"] for cue in draft["subtitles"]}
    cues = []
    dialogue_subtitles = draft.get("dialogue_subtitles", {})
    if not isinstance(dialogue_subtitles, dict):
        dialogue_subtitles = {}
    default_style = "narration" if "narration" in styles else next(iter(styles), "")
    matched_dialogue = []
    if not isinstance(transcript.get("segments"), list) or not transcript["segments"]:
        raise ValueError("配音提交稿的对白分段为空或无效")
    for segment in transcript["segments"]:
        if not isinstance(segment, dict):
            raise ValueError("配音提交稿的对白分段须为对象")
        start, end = segment.get("start_s"), segment.get("end_s")
        if not (is_number(start) and is_number(end) and 0 <= start < min(end, duration)):
            raise ValueError("配音提交稿的对白时间无效")
        end = min(end, duration)
        if round(start * 100) >= round(end * 100):
            raise ValueError("配音提交稿的对白时间量化后为空")
        external_id = segment.get("external_id")
        row = by_id.get(external_id) if isinstance(external_id, str) else None
        source = normalized(segment.get("source_text", segment.get("text")))
        if row is None:
            matches = [r for r in by_source.get(source, [])
                       if is_number(r.get("start")) and is_number(r.get("end")) and r["start"] < end and r["end"] > start]
            row = matches[0] if len(matches) == 1 else {}
        identity = next((candidate for candidate in (row.get("id"), segment.get("id"), external_id)
                         if isinstance(candidate, str) and candidate and candidate not in used_ids), None)
        if identity is None:
            raise ValueError("配音提交稿的对白分段缺少可用的唯一 ID")
        used_ids.add(identity)
        authored = dialogue_subtitles.get(row.get("id"))
        style = authored.get("style", row.get("style")) if isinstance(authored, dict) else row.get("style")
        if not isinstance(style, str) or style not in styles:
            style = default_style
        cue = {"id": identity, "start": start, "end": end, "kind": "narration",
               "style": require_style(style, styles, identity),
               "text": required_text(segment.get("translation"), identity)}
        cues.append(cue)
        if row.get("id") in dialogue_subtitles:
            matched_dialogue.append((row, source, cue))
    counts = Counter(row["id"] for row, _, _ in matched_dialogue)
    for row, source, cue in matched_dialogue:
        if counts[row["id"]] == 1 and (not source or source == normalized(row["source_corrected"])):
            authored = dialogue_subtitles[row["id"]]
            text = authored.get("text") if isinstance(authored, dict) else authored
            if isinstance(text, str) and text.strip():
                cue.update(spoken_text=cue["text"], text=text)
                if isinstance(authored, dict):
                    cue.update(cue_effects(authored))
    return sorted(cues, key=lambda cue: cue["start"])


def finish(work, *, inspect_layout=False):
    project = read_object(work / "project.json", "配音项目")
    if project.get("operation") not in ("dubbing-create", "seed-audio") or project.get("status") != "completed":
        raise ValueError("请先执行 commit_seed_audio.py 完成干声验收与项目落盘")
    submitted = project.get("submitted_transcript")
    if not isinstance(submitted, dict) or not isinstance(submitted.get("segments"), list) or not submitted["segments"]:
        raise ValueError("状态文件缺少有效的本地配音提交稿")
    draft = read_object(work / "subtitles-draft.json", "字幕草稿")
    duration = draft["video"]["duration"]
    issues = []
    screen_cues = []
    for index, cue in enumerate(draft["subtitles"]):
        start, end = (cue.get("start"), cue.get("end")) if isinstance(cue, dict) else (None, None)
        if valid_subtitle_interval(start, end) and round(end * 100) <= round(duration * 100):
            screen_cues.append(cue)
        else:
            issue = {"code": "screen_time_invalid", "index": index}
            if isinstance(cue, dict) and isinstance(cue.get("id"), str):
                issue["id"] = cue["id"]
            issues.append(issue)
    draft["subtitles"] = screen_cues
    try:
        records = read_object(work / "translation-record.json", "翻译记录")
    except (OSError, ValueError):
        records = {}
        issues.append({"code": "translation_record_unavailable"})
    try:
        transcript = read_object(work / "dubbing-result/target-transcript.json", "配音字幕底稿")
        target_language = required_text(transcript.get("target_language"), "目标语言")
        cues = build_cues(draft, records, transcript)
    except (OSError, ValueError):
        target_language = required_text(submitted.get("target_language"), "目标语言")
        cues = build_cues(draft, records, submitted)
        issues.append({"code": "using_submitted_transcript"})
    by_id = {cue["id"]: cue for cue in cues}
    # 在任何原地改写前快照原片/规划起点，防止后续偏移指标被改写后时间污染
    original_starts = {cue["id"]: cue["start"] for cue in cues}
    source_layout = draft.pop("source_dialogue_layout", None)
    layout_path = work / "dialogue-layout.json"
    try:
        manual_layout = read_object(layout_path, "对白字幕画面布局") if layout_path.exists() else {}
    except (OSError, ValueError):
        manual_layout = {}
        issues.append({"code": "manual_layout_unreadable"})
    layout = {}
    for entries in (source_layout, manual_layout):
        if not isinstance(entries, dict):
            if entries is not None:
                issues.append({"code": "layout_invalid"})
            continue
        for identity, displays in entries.items():
            try:
                validate_dialogue_layout({identity: displays}, by_id, draft["styles"], duration,
                                         min_displays=2 if source_layout is None else 1)
                if source_layout is not None or (inspect_layout and len(displays) >= 2):
                    layout_cut_options(by_id[identity], displays)
            except ValueError:
                issues.append({"code": "layout_invalid", "id": identity})
                continue
            layout[identity] = displays
    if inspect_layout:
        return {**inspect_layout_cuts(by_id, layout), "issues": issues}
    cuts_path = work / "dialogue-layout-cuts.json"
    decisions = {}
    if cuts_path.exists():
        try:
            saved_cuts = read_object(cuts_path, "对白字幕切点")
        except (OSError, ValueError):
            saved_cuts = {}
            issues.append({"code": "layout_cuts_unreadable"})
        for identity, decision in saved_cuts.items():
            try:
                validated_cuts(by_id[identity], layout[identity], decision)
            except (KeyError, ValueError):
                issues.append({"code": "layout_cut_invalid", "id": identity})
                continue
            decisions[identity] = decision
    screen_ids = {cue["id"] for cue in draft["subtitles"]}
    try:
        asr = resolve_asr(work / "dubbing-asr-state.json", project, target_language)
    except (OSError, ValueError, TypeError, KeyError, OverflowError, subprocess.SubprocessError) as error:
        asr = {"status": "unavailable"}
        issues.append({"code": "asr_unavailable", "error_type": type(error).__name__})
    rows = (asr.get("subtitles") or []) if asr["status"] == "completed" else []
    recognized = asr_cues(rows, duration)
    if asr["status"] == "completed" and not recognized:
        asr = {**asr, "status": "invalid_result"}
    layout_review = []
    if source_layout is not None:
        layout_cues, layout_review = time_source_layout(
            by_id, layout, decisions, rows, screen_ids, duration=duration)
    else:
        layout_cues = cut_dialogue_for_layout(by_id, layout, decisions, screen_ids)
    handled = {part["parent_id"] for part in layout_cues}
    # Keep laid-out dialogue fixed while checking adjacent ordinary ASR matches.
    if source_layout is not None:
        for identity in handled:
            parts = [part for part in layout_cues if part["parent_id"] == identity]
            by_id[identity].update(start=parts[0]["start"], end=parts[-1]["end"])
    apply_asr(cues, recognized, fixed_ids=handled if source_layout is not None else ())
    cues = [cue for cue in cues if cue["id"] not in handled]
    timing_review_ids = [cue["id"] for cue in cues if cue["timing_basis"] != "asr"]
    matched = len(cues) - len(timing_review_ids)
    cues, split_review_ids = split_asr_cues(
        cues, recognized, screen_ids | by_id.keys() | {cue["id"] for cue in layout_cues})
    if source_layout is None:
        split_review_ids.extend(apply_dialogue_layout(
            cues, {identity: displays for identity, displays in layout.items() if identity not in decisions}))
    cues.extend(layout_cues)
    output = work / "dubbing-subtitles.json"
    draft.pop("dialogue_subtitles", None)

    # 计算字幕对最终配音的对齐覆盖率、相对原片起点偏差 P90 与最差段，供导出门禁复核
    word_aligned_count = sum(1 for cue in cues if cue.get("timing_basis") in ("asr", "asr_word"))
    segment_estimated_count = sum(1 for cue in cues if cue.get("timing_basis") == "asr_segment_estimated")
    fallback_count = len(cues) - word_aligned_count - segment_estimated_count
    offsets = []
    for cue in cues:
        ref_start = cue.pop("_source_start", None)
        if not is_number(ref_start):
            ref_id = cue.get("parent_id", cue["id"])
            ref_start = original_starts.get(ref_id)
        if is_number(ref_start) and is_number(cue.get("start")):
            offsets.append((abs(cue["start"] - ref_start), cue["id"], round(ref_start, 3), round(cue["start"], 3)))
        cue.pop("spoken_text", None)
    offsets.sort(key=lambda item: item[0])
    p90 = round(offsets[int(0.9 * (len(offsets) - 1))][0], 3) if offsets else 0.0
    max_offset = round(offsets[-1][0], 3) if offsets else 0.0
    worst_segments = [
        {"id": cid, "source_start": rs, "aligned_start": als, "abs_offset": round(diff, 3)}
        for diff, cid, rs, als in reversed(offsets[-3:])
    ]
    coverage = round((word_aligned_count + segment_estimated_count) / len(cues), 4) if cues else 1.0
    gate_reasons = []
    if cues:
        if word_aligned_count == 0 and segment_estimated_count == 0:
            gate_reasons.append("对白字幕未命中任何目标语 ASR 对齐（asr_aligned=0 且 segment_estimated=0），全部回退原片时间窗")
        elif coverage < MIN_SYNC_COVERAGE:
            gate_reasons.append(
                f"对白字幕 ASR 对齐覆盖率过低（coverage={coverage:.2%} < {MIN_SYNC_COVERAGE:.0%}，回退 {fallback_count}/{len(cues)} 条）"
            )
        if p90 > MAX_SYNC_OFFSET_P90_SECONDS:
            gate_reasons.append(
                f"对白字幕相对原片起点 P90 偏差超限（offset_p90={p90:.3f}s > {MAX_SYNC_OFFSET_P90_SECONDS:.1f}s）"
            )
        if max_offset > MAX_SYNC_OFFSET_SECONDS:
            gate_reasons.append(
                f"对白字幕存在严重单句偏移（max_offset={max_offset:.3f}s > {MAX_SYNC_OFFSET_SECONDS:.1f}s）"
            )
    sync_gate = "needs_review" if gate_reasons else (
        "estimated" if segment_estimated_count > 0 else "aligned"
    )
    if gate_reasons:
        _log_sync("⚠️", "gate", "字幕同步门禁未通过", sync_gate=sync_gate, coverage=coverage,
                  p90=p90, max_offset=max_offset, fallback=fallback_count)
    else:
        _log_sync("✅", "gate", "字幕同步门禁通过", sync_gate=sync_gate, coverage=coverage,
                  p90=p90, max_offset=max_offset)
    sync_metrics = {
        "dialogue_total": len(cues),
        "asr_aligned": word_aligned_count,
        "segment_estimated": segment_estimated_count,
        "fallback_count": fallback_count,
        "coverage": coverage,
        "offset_p90_seconds": p90,
        "max_offset_seconds": max_offset,
        "worst_segments": worst_segments,
        "sync_gate": sync_gate,
        "gate_reasons": gate_reasons,
    }
    draft["sync_metrics"] = sync_metrics
    draft["subtitles"] = sorted(draft["subtitles"] + cues, key=lambda cue: cue["start"])
    save_json(output, draft)
    if source_layout is not None:
        estimated = dict.fromkeys(cue["parent_id"] for cue in layout_cues
                                  if cue["timing_basis"] in ("source_layout", "asr_segment_estimated"))
        timing_review_ids.extend(estimated)
        matched += len(handled - estimated.keys())
    split_review_ids.extend(layout_review)
    return {"status": "waiting" if asr["status"] == "waiting" else "completed",
            "subtitles": str(output), "asr_status": asr["status"], "task_id": asr.get("task_id"),
            "alignment_status": "degraded" if timing_review_ids or split_review_ids or issues else "aligned",
            "asr_aligned": matched, "segment_estimated": segment_estimated_count,
            "dubbing_timed": len(timing_review_ids),
            "asr_segments": len(recognized), "dialogue_events": len(cues),
            "sync_metrics": sync_metrics,
            "timing_review_ids": timing_review_ids, "split_review_ids": split_review_ids, "issues": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--inspect-layout", action="store_true", help="查看已记录画面布局的对白切点选项")
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        work = args.work_dir.resolve()
        with (work / ".dubbing-subtitles.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = finish(work, inspect_layout=args.inspect_layout)
    except BlockingIOError:
        result = {"status": "waiting", "code": "in_progress", "message": "正在生成本项目的 Dubbing 字幕"}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, OverflowError, RuntimeError) as error:
        result = {"status": "error", "code": "subtitle_data_unavailable",
                  "message": str(error),
                  "next_action": "用原项目取回配音，按已有翻译结果重建缺失的字幕草稿，再用同一工作目录续跑"}
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
