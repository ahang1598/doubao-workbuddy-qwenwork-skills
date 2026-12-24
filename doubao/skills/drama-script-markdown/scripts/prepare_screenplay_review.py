#!/usr/bin/env python3
"""Build a lossless baseline draft and a compact review view from drama JSON."""

import argparse
from bisect import bisect_right
import gzip
import hashlib
import json
from pathlib import Path


def load_json(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig") as source:
        return json.load(source)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def compact(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return " ".join(value.split())
    return " ".join(str(value).split())


def person_name(person):
    if isinstance(person, str):
        return person
    if not isinstance(person, dict):
        return None
    return person.get("Name") or person.get("RealName") or person.get("Desc")


def identity_review(data):
    """Group stable identity fields and retain distinct descriptions with locations."""
    records = {}

    def collect(people, location):
        for person in people or []:
            if not isinstance(person, dict):
                continue
            fields = {key: person[key] for key in ("Id", "PeopleId", "Name", "Names", "RealName")
                      if person.get(key) not in (None, "", [], {})}
            description = compact(person.get("Desc"))
            if fields or description:
                encoded = json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                key = (encoded, None if person.get("Id") or person.get("PeopleId") else description)
                records.setdefault(key, {}).setdefault(description, []).append(location)

    collect(data.get("People"), "root")
    for scene in data.get("Scenes") or []:
        collect(scene.get("People"), f"S[{scene.get('Id')}]")
        for segment in scene.get("Segments") or []:
            collect(segment.get("People"), f"A[{segment.get('Id')}]")
    lines = []
    for (encoded, _), descriptions in records.items():
        lines.append(f"P｜{encoded}")
        for description, locations in descriptions.items():
            lines.append(f"  {','.join(locations)}｜{description or '无描述'}")
    return lines


def assign_dialogues(data):
    scenes = data.get("Scenes") or []
    starts = [scene["StartTime"] for scene in scenes]
    assigned = {scene.get("Id"): [] for scene in scenes}
    for dialogue in data.get("Dialogues") or []:
        if not dialogue.get("Content"):
            continue
        start = dialogue.get("StartInMillis")
        if not isinstance(start, (int, float)):
            raise ValueError(f"对白 {dialogue.get('Id')} 缺少有效 StartInMillis")
        index = bisect_right(starts, start) - 1
        if index < 0 or start >= scenes[index]["EndTime"]:
            raise ValueError(f"对白 {dialogue.get('Id')} 不在任何原始场次内")
        assigned[scenes[index].get("Id")].append(dialogue)
    return assigned


def source_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def relevant_segments(scene, video_vid, single_video):
    segments = [segment for segment in scene.get("Segments") or [] if segment.get("Plot")]
    if single_video:
        return segments
    return [segment for segment in segments if segment.get("Vid") in (None, video_vid)]


def build_episode(data, video, assigned):
    video_index = video.get("Index", 0)
    video_vid = video.get("Vid")
    single_video = len(data.get("Videos") or []) <= 1
    result_scenes = []
    review_lines = [f"# 第{video_index + 1}集 video_index={video_index} vid={compact(video_vid)}"]

    for scene in data.get("Scenes") or []:
        scene_id = scene.get("Id")
        dialogues = [
            line for line in assigned.get(scene_id, [])
            if single_video or line.get("VideoIndex") == video_index
        ]
        segments = relevant_segments(scene, video_vid, single_video)
        if not single_video and not segments and not dialogues:
            continue

        people = [person_name(person) for person in scene.get("People") or []]
        people.extend(line.get("People") for line in dialogues)
        people = list(dict.fromkeys(name for name in people if name))
        events = []
        for segment in segments:
            events.append((segment.get("Start", scene.get("StartTime", 0)), 0, {
                "action": compact(segment["Plot"]),
                "action_segment_ids": [segment["Id"]],
            }))
        if not segments and scene.get("Plot"):
            events.append((scene.get("StartTime", 0), 0, {"action": compact(scene["Plot"])}))
        for line in dialogues:
            events.append((line["StartInMillis"], 1, {
                "dialogue_ids": [line["Id"]],
                "speaker": line.get("People") or "未标注",
            }))
        events.sort(key=lambda item: (item[0], item[1]))
        result_scenes.append({
            "source_scene_id": scene_id,
            "heading": "未标注 未标注 未标注",
            "people": people,
            "beats": [event[2] for event in events],
        })

        review_lines.extend([
            "",
            f"## 原场 {scene_id} {scene.get('StartTime')}..{scene.get('EndTime')}",
            f"标题｜{compact(scene.get('Title')) or '未标注'}",
            f"描述｜{compact(scene.get('Desc')) or '无'}",
            f"场级剧情｜{compact(scene.get('Plot')) or '无'}",
            f"人物候选｜{'、'.join(people) or '无'}",
        ])
        for event_time, kind, beat in events:
            if kind == 0:
                ids = ",".join(str(value) for value in beat.get("action_segment_ids") or []) or "scene"
                review_lines.append(f"A[{ids}]｜t={event_time}｜{beat['action']}")
                continue
            dialogue = next(line for line in dialogues if line["Id"] == beat["dialogue_ids"][0])
            meta = [
                dialogue.get("People") or "未标注",
                dialogue.get("DialoguesType") or "dialogue",
                dialogue.get("Emotion") or "",
                dialogue.get("VoiceDesc") or "",
            ]
            review_lines.append(
                f"D[{dialogue['Id']}]｜t={dialogue['StartInMillis']}｜pid={compact(dialogue.get('PeopleId'))}｜{'｜'.join(compact(value) for value in meta)}｜{compact(dialogue['Content'])}"
            )
    return {
        "video_index": video_index,
        "scenes": result_scenes,
        "omitted_dialogue_ids": [],
    }, review_lines


def build(data, source_path):
    videos = sorted(data.get("Videos") or [{"Index": 0}], key=lambda item: item.get("Index", 0))
    assigned = assign_dialogues(data)
    episodes = []
    review = [
        "# 剧本语义复核视图",
        "只依据本文件决定人物统一称呼、场头、拆场、动作精炼、对白合并、OS/VO 与表演提示。",
        "A[id] 是动作片段，D[id] 是对白；最终修改只写 decisions.json，不重抄对白原文。",
        f"全局剧情｜{compact(data.get('Plot')) or '无'}",
        *identity_review(data),
    ]
    for video in videos:
        episode, lines = build_episode(data, video, assigned)
        episodes.append(episode)
        review.extend(["", *lines])
    if len(episodes) == 1:
        baseline = {key: value for key, value in episodes[0].items() if key != "video_index"}
    else:
        baseline = {"input_count": len(videos), "episodes": episodes}
    manifest = {
        "source_sha256": source_digest(source_path),
        "videos": len(videos),
        "source_scenes": len(data.get("Scenes") or []),
        "baseline_scenes": sum(len(episode["scenes"]) for episode in episodes),
        "segments_with_plot": sum(
            1 for scene in data.get("Scenes") or [] for segment in scene.get("Segments") or [] if segment.get("Plot")
        ),
        "dialogues_with_content": sum(1 for line in data.get("Dialogues") or [] if line.get("Content")),
    }
    return baseline, "\n".join(review).rstrip() + "\n", manifest


def main():
    parser = argparse.ArgumentParser(description="生成保守基线草稿和供 Agent 复核的紧凑文本视图")
    parser.add_argument("source", type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--review", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        data = load_json(args.source)
        baseline, review, manifest = build(data, args.source)
        write_json(args.baseline, baseline)
        args.review.write_text(review, encoding="utf-8")
        write_json(args.manifest, manifest)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"准备复核视图失败：{error}\n")


if __name__ == "__main__":
    main()
