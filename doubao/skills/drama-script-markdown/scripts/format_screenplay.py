#!/usr/bin/env python3
import argparse
from bisect import bisect_right
import gzip
import json
import re
import unicodedata
from pathlib import Path


def load_json(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig") as source:
        return json.load(source)


def scene_heading(scene, fields):
    location = fields.get("location") or "未标注"
    detail = fields.get("detail") or ""
    daypart = fields.get("daypart") or "未标注"
    interior = fields.get("interior") or "未标注"
    if daypart not in {"日", "夜", "晨", "昏", "未标注"}:
        raise ValueError(f"无效的时间标记：{daypart}")
    if interior not in {"内", "外", "内外", "未标注"}:
        raise ValueError(f"无效的内外标记：{interior}")

    source_text = [scene.get("Title"), scene.get("Desc")]
    source_text.extend(segment.get("Plot") for segment in scene.get("Segments") or [])
    for field in (location, detail):
        if not field or field == "未标注":
            continue
        for phrase in field.split("、"):
            if not phrase or not any(phrase in text for text in source_text if text):
                raise ValueError(f"场头地点必须取自本场原文：{field}")

    place = f"{location}-{detail}" if detail and detail != location else location
    return f"{place} {daypart} {interior}"


def dialogue_line(dialogue):
    speaker = dialogue.get("People") or "未标注"
    prefix = dialogue_prefix(speaker, inner_monologue=dialogue.get("DialoguesType") == "inner_monologue")
    return f"{prefix}{dialogue['Content']}"


def dialogue_prefix(speaker, direction=None, *, inner_monologue=False, voice_over=False):
    hints = []
    if direction:
        hints = [part.strip() for part in re.split(r"[、，,；;。！？!?\n]+", direction) if part.strip()]
        hints = list(dict.fromkeys(hints))
    if "内心OS" in hints:
        inner_monologue = True
        hints.remove("内心OS")
    if len(hints) > 2:
        raise ValueError("每段对白最多保留两个表演提示，请精简 direction")
    if inner_monologue:
        speaker += "（OS）"
    elif voice_over:
        speaker += "（VO）"
    directions = f"（{'、'.join(hints)}）" if hints else ""
    return f"{speaker}：{directions}"


def format_screenplay(data, headings, episode, *, markdown=False):
    scenes = data["Scenes"]
    if not scenes or len(scenes) != len(headings):
        raise ValueError("场头数组须与原始场次逐一对应")

    starts = [scene["StartTime"] for scene in scenes]
    if any(first >= second for first, second in zip(starts, starts[1:])):
        raise ValueError("原始场次的开始时间须按顺序递增")

    scene_dialogues = [[] for scene in scenes]
    for dialogue in data.get("Dialogues") or []:
        start = dialogue["StartInMillis"]
        index = bisect_right(starts, start) - 1
        if index < 0 or start >= scenes[index]["EndTime"]:
            raise ValueError(f"有对白的开始时间不在任何场次内：{start} ms")
        scene_dialogues[index].append(dialogue)

    blocks = []
    for number, (scene, heading, dialogues) in enumerate(zip(scenes, headings, scene_dialogues), 1):
        dialogues.sort(key=lambda dialogue: dialogue["StartInMillis"])
        people = [person.get("Name") for person in scene.get("People") or []]
        people.extend(dialogue.get("People") for dialogue in dialogues)
        names = "、".join(dict.fromkeys(name for name in people if name)) or "未标注"

        events = [
            (segment["Start"], "▲" + segment["Plot"])
            for segment in scene.get("Segments") or []
            if segment.get("Plot")
        ]
        if not events and scene.get("Plot"):
            events.append((scene["StartTime"], "▲" + scene["Plot"]))
        events.extend(
            (dialogue["StartInMillis"], dialogue_line(dialogue))
            for dialogue in dialogues
            if dialogue.get("Content")
        )
        events.sort(key=lambda event: event[0])

        title = f"{episode}-{number} {scene_heading(scene, heading)}"
        body = [f"人物：{names}", *(line for _, line in events)]
        if markdown:
            blocks.append(f"## {title}\n\n" + "  \n".join(body))
        else:
            blocks.append("\n".join([title, *body]))

    episode_heading = f"# 第{episode}集\n\n" if markdown else f"第{episode}集\n"
    return episode_heading + "\n\n".join(blocks) + "\n"


def draft_section(number):
    return f"第{number}集", f"{number}-"


def draft_person_names(layout, *, required):
    if "person_names" not in layout:
        if required:
            raise ValueError("草稿根对象须提供人物称呼映射 person_names")
        return None

    names = layout["person_names"]
    if not isinstance(names, dict):
        raise ValueError("person_names 须是人物 ID 到统一称呼的对象")
    for person_id, name in names.items():
        if not isinstance(person_id, str) or not person_id.strip():
            raise ValueError("person_names 的人物 ID 须为非空字符串")
        if not isinstance(name, str) or not name or name != name.strip() or len(name.splitlines()) != 1:
            raise ValueError(f"person_names 中人物 {person_id!r} 的称呼须为一行非空文本")
        if re.search(r"(?:\(.*\)|（.*）)$", name):
            raise ValueError(f"person_names 中人物 {person_id!r} 的称呼不得附带括号说明：{name}")
    return names


def registered_full_names(person):
    names = {
        row["Name"] for row in person.get("Names") or []
        if row.get("Type") == "全名" and row.get("Name")
    }
    if real_name := person.get("RealName"):
        names.add(real_name)
    return names


def name_declaration_candidates(content):
    for sentence in re.findall(r"[^。！？!?；;\n]+[。！？!?；;]?", content):
        if sentence.endswith(("？", "?")):
            continue
        sentence = sentence.rstrip("。！!；;")
        clauses = [part.strip(" \t\r“”「」") for part in re.split(r"[,，:：]", sentence)]
        first = clauses[0]
        full_intro = re.fullmatch(r"我(?:的)?(?:全名|大名|本名|真名)(?:叫|是)\s*(.+)", first)
        intro = full_intro or re.fullmatch(r"我(?:叫|是)\s*(.+)", first)
        if intro:
            yield intro[1], bool(full_intro)
        elif len(clauses) > 1 and clauses[-1]:
            yield clauses[-1], False


def plot_confirms_name(plot, aliases, name):
    cue = (
        r"(?:本人|自己|也|随后|接着)*"
        r"(?:自报(?:全名|姓名|大名|名字)?"
        r"|(?:说出|报出|回答)(?:了)?(?:自己的)?(?:全名|姓名|大名|名字)"
        r"|说自己(?:的名字)?)"
        r"(?:是|叫)?[\s：:“「]*"
    )
    for alias in aliases:
        if not alias:
            continue
        declaration = re.escape(alias) + cue + re.escape(name) + r"(?=$|[^\w])"
        if re.search(declaration, plot):
            return True
    return False


def self_reported_person_names(source, people):
    segments = sorted(
        (
            (segment, scene) for scene in source.get("Scenes") or []
            for segment in scene.get("Segments") or []
            if isinstance(segment.get("Start"), (int, float))
            and isinstance(segment.get("End"), (int, float))
        ),
        key=lambda entry: entry[0]["Start"],
    )
    starts = [segment["Start"] for segment, _ in segments]

    declarations = {}
    for dialogue in source.get("Dialogues") or []:
        content = dialogue.get("Content") or ""
        candidates = list(name_declaration_candidates(content))
        if not candidates or "Id" not in dialogue:
            continue
        start = dialogue.get("StartInMillis")
        index = bisect_right(starts, start) - 1 if isinstance(start, (int, float)) else -1
        segment, scene = segments[index] if index >= 0 else ({}, {})
        if segment and (start >= segment["End"] or (
            dialogue.get("Vid") and segment.get("Vid") and dialogue["Vid"] != segment["Vid"]
        )):
            segment, scene = {}, {}

        segment_plot = segment.get("Plot") or ""
        quoted_in_segment = dialogue_words(content) in dialogue_words(segment_plot)
        person_id = dialogue.get("PeopleId")
        # A matching label can link an independent voice ID only in the segment with that line.
        if person_id not in people and dialogue.get("People") and quoted_in_segment:
            matching_ids = {
                person["Id"] for person in segment.get("People") or []
                if person.get("Id") and person.get("Name") == dialogue["People"]
            }
            if len(matching_ids) == 1:
                person_id = next(iter(matching_ids))
        if person_id not in people:
            continue
        person = people[person_id]
        nicknames = {
            row.get("Name") for row in person.get("Names") or [] if row.get("Type") == "昵称"
        }
        aliases = nicknames | {person.get("Name")}
        for name, explicit_full_name in candidates:
            if name in nicknames:
                continue
            if (
                (explicit_full_name and person_id == dialogue.get("PeopleId"))
                or (quoted_in_segment and (
                    plot_confirms_name(segment_plot, aliases, name)
                    or plot_confirms_name(scene.get("Plot") or "", aliases, name)
                ))
            ):
                declarations.setdefault(person_id, {}).setdefault(name, dialogue["Id"])
    return declarations


def verify_person_names(review, person_names, sources):
    if not isinstance(review, dict):
        raise ValueError("姓名确认文件须是人物 ID 到确认记录的对象")

    evidence = []
    for source in sources:
        evidence.append({
            "dialogue_id": {
                row["Id"]: row.get("Content") or "" for row in source.get("Dialogues") or [] if "Id" in row
            },
            "segment_id": {
                segment["Id"]: segment.get("Plot") or ""
                for scene in source.get("Scenes") or [] for segment in scene.get("Segments") or []
                if "Id" in segment
            },
        })

    for person_id, decision in review.items():
        if not isinstance(decision, dict):
            raise ValueError(f"人物 {person_id} 的姓名确认记录须为对象")
        name = decision.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"人物 {person_id} 的确认姓名须为非空文本")
        if person_names.get(person_id) != name:
            raise ValueError(f"人物 {person_id} 已确认姓名 {name!r}，请同步 person_names")
        index = decision.get("source_index", 0)
        if type(index) is not int or not 0 <= index < len(evidence):
            raise ValueError(f"人物 {person_id} 的姓名证据 source_index 无效")
        references = [evidence_type for evidence_type in ("dialogue_id", "segment_id") if evidence_type in decision]
        if not references:
            raise ValueError(f"人物 {person_id} 的姓名确认须引用对白 ID 或片段 ID")
        for evidence_type in references:
            reference = decision[evidence_type]
            if type(reference) not in (int, str) or name not in evidence[index][evidence_type].get(reference, ""):
                raise ValueError(f"人物 {person_id} 的姓名 {name!r} 未出现在原始 {evidence_type} {reference!r}")

    # Person IDs are local to the current source.
    source = sources[0]
    people = {person["Id"]: person for person in source.get("People") or []
              if person.get("Id") in person_names}
    registered = {person_id: registered_full_names(person) for person_id, person in people.items()}
    declarations = self_reported_person_names(source, people)
    for person_id, person in people.items():
        spoken = declarations.get(person_id, {})
        candidates = registered[person_id] | spoken.keys()
        if len(candidates) == 1:
            name = next(iter(candidates))
            if name in registered[person_id]:
                if person_names[person_id] != name:
                    raise ValueError(f"人物 {person_id} 在原始人物表登记的全名为 {name!r}，请同步 person_names")
            elif review.get(person_id, {}).get("name") != name:
                raise ValueError(
                    f"人物 {person_id} 在原始对白 {spoken[name]} 自报全名 {name!r}，"
                    "请核对并同步姓名确认文件和 person_names"
                )
        elif fallback := person.get("Name"):
            if (len(candidates) > 1 or person_id not in review) and person_names[person_id] != fallback:
                reason = "全名证据有冲突" if candidates else "缺少全名依据"
                raise ValueError(f"人物 {person_id} 的{reason}，请沿用原始人物表的 Name {fallback!r}")


def format_draft(data, layout, episode=None, *, video_start=None, verify_content=False, verify_people=False):
    dialogues = [line for line in data.get("Dialogues") or [] if line.get("Content")]
    source_scenes = {scene["Id"]: scene for scene in data.get("Scenes") or [] if "Id" in scene}
    videos = data.get("Videos") or []
    if isinstance(layout, list):
        layout = {"scenes": layout}
    person_names = draft_person_names(layout, required=verify_people)
    start = episode or video_start or 1
    if "episodes" not in layout:
        video_vid = videos[0].get("Vid") if len(videos) == 1 else None
        title, prefix = draft_section(start)
        return format_draft_episode(
            dialogues, layout, title, prefix, source_scenes=source_scenes,
            video_vid=video_vid, verify_content=verify_content, person_names=person_names,
            verify_people=verify_people,
        )

    video_indices = sorted(video["Index"] for video in videos)
    video_vids = {video["Index"]: video.get("Vid") for video in videos}
    input_count = layout.get("input_count")
    if input_count is None:
        expected_indices = video_indices
    else:
        if type(input_count) is not int or input_count < 1:
            raise ValueError("input_count 须为正整数")
        expected_indices = list(range(input_count))
    drafts = layout["episodes"]
    if (
        not expected_indices
        or len(video_indices) != len(set(video_indices))
        or not set(video_indices).issubset(expected_indices)
        or [draft["video_index"] for draft in drafts] != expected_indices
    ):
        raise ValueError("分集方案须按输入顺序为每个视频提供一集或待补说明")

    by_video = {index: [] for index in expected_indices}
    for line in dialogues:
        by_video[line["VideoIndex"]].append(line)

    episodes = []
    for number, draft in enumerate(drafts, start):
        title, prefix = draft_section(number)
        if "pending_reason" in draft:
            reason = draft["pending_reason"]
            if not isinstance(reason, str) or not reason.strip() or len(reason.splitlines()) != 1:
                raise ValueError(f"{title}的待补原因须为一行非空文本")
            if draft.get("scenes") or draft.get("omitted_dialogue_ids"):
                raise ValueError(f"{title}待补时只填写原因")
            episodes.append(f"### {title}\n\n> 待补：{reason.strip()}\n")
            continue

        video_index = draft["video_index"]
        if video_index not in video_indices:
            raise ValueError(f"{title}缺少原始视频结果，请标记为待补")
        episodes.append(
            format_draft_episode(
                by_video[video_index], draft, title, prefix, source_scenes=source_scenes,
                video_vid=video_vids[video_index], verify_content=verify_content, person_names=person_names,
                verify_people=verify_people,
            )
        )
    return "\n".join(episodes)


def dialogue_words(text):
    return "".join(char for char in text if not char.isspace() and not unicodedata.category(char).startswith("P"))


def draft_scene_people(scene, scene_number, person_names):
    if person_names is None:
        return scene["people"]
    if "people" in scene:
        raise ValueError(f"{scene_number}人物栏须使用 people_ids，删除 people")
    ids = scene.get("people_ids")
    if not isinstance(ids, list):
        raise ValueError(f"{scene_number}须提供人物 ID 数组 people_ids")
    for person_id in ids:
        if not isinstance(person_id, str) or person_id not in person_names:
            raise ValueError(f"{scene_number}的 people_ids 引用了未登记的人物 ID：{person_id!r}")
    if len(ids) != len(set(ids)):
        raise ValueError(f"{scene_number}的 people_ids 不得重复列出同一人物 ID")
    return [person_names[person_id] for person_id in ids]


def format_draft_episode(
    dialogues, draft, title, scene_prefix, *, source_scenes, video_vid, verify_content,
    person_names=None, verify_people=False,
):
    scenes = draft["scenes"]
    omitted_ids = draft.get("omitted_dialogue_ids", [])
    dialogues = sorted(dialogues, key=lambda line: line["StartInMillis"])
    by_id = {line["Id"]: line for line in dialogues}
    if len(by_id) != len(dialogues):
        raise ValueError(f"{title}的原始台词 ID 重复")
    omitted = set(omitted_ids)
    if len(omitted) != len(omitted_ids) or omitted.difference(by_id):
        raise ValueError("省略清单须使用有效且不重复的原始台词 ID")
    if verify_content:
        reasons = draft.get("omitted_dialogue_reasons", {})
        if (
            not isinstance(reasons, dict)
            or reasons.keys() != {str(line_id) for line_id in omitted}
            or any(not isinstance(reason, str) or not reason.strip() for reason in reasons.values())
        ):
            raise ValueError(f"{title}须在 omitted_dialogue_reasons 中逐条说明省略台词的原因")
    rendered_ids = []
    if not scenes:
        raise ValueError("成稿至少需要一场")

    if verify_content or any("source_scene_id" in scene for scene in scenes):
        source_ids = [scene.get("source_scene_id") for scene in scenes]
        if any(source_id not in source_scenes for source_id in source_ids):
            raise ValueError(f"{title}的每场都须引用有效的原始场次 ID")
        source_scene_order = {scene_id: index for index, scene_id in enumerate(source_scenes)}
        source_positions = [source_scene_order[source_id] for source_id in source_ids]
        if source_positions != sorted(source_positions):
            raise ValueError(f"{title}的成稿场次须沿用原始场次顺序")

    transitions = {"flash_in": "【闪入】", "flash_out": "【闪出】"}
    scene_numbers = {}
    paragraphs = [f"### {title}"]
    for number, scene in enumerate(scenes, 1):
        scene_number = f"{scene_prefix}{number}"
        transition = scene.get("transition")
        if transition is not None:
            if transition not in transitions:
                raise ValueError(f"{scene_number}的转场须为 flash_in 或 flash_out")
            paragraphs.append(transitions[transition])

        heading_number = scene_number
        if "continues_scene" in scene:
            previous_key = scene["continues_scene"]
            if transition != "flash_out" or previous_key not in scene_numbers:
                raise ValueError(f"{scene_number}接场须在闪出时引用本集已出现的 scene_key")
            heading_number += f"（接{scene_numbers[previous_key]}）"

        if "scene_key" in scene:
            key = scene["scene_key"]
            if not isinstance(key, str) or not key.strip() or key in scene_numbers:
                raise ValueError(f"{scene_number}的 scene_key 须为本集唯一的非空字符串")
            scene_numbers[key] = scene_number

        paragraphs.append(f"**{heading_number} {scene['heading']}**")
        names = "、".join(draft_scene_people(scene, scene_number, person_names)) or "未标注"
        paragraphs.append(f"**人物：{names}**")
        scene_people_ids = set(scene["people_ids"]) if verify_people else None
        missing_speakers = {}
        segment_order = {}
        if verify_content:
            segments = source_scenes[scene["source_scene_id"]].get("Segments") or []
            segment_order = {
                segment["Id"]: index for index, segment in enumerate(segments)
                if "Id" in segment and segment.get("Plot")
                and (video_vid is None or segment.get("Vid") in (None, video_vid))
            }
        for beat in scene["beats"]:
            if person_names is not None and "speaker" in beat:
                raise ValueError(f"{scene_number}对白署名须使用 speaker_id，删除 speaker")
            if "action" in beat:
                if "dialogue_ids" in beat:
                    raise ValueError("动作与对白须分别列为独立段落")
                if verify_content and (segment_order or "action_segment_ids" in beat):
                    segment_ids = beat.get("action_segment_ids")
                    if (
                        not isinstance(segment_ids, list) or not segment_ids
                        or any(segment_id not in segment_order for segment_id in segment_ids)
                    ):
                        raise ValueError(f"{scene_number}的动作须在 action_segment_ids 中引用本集原场的有效片段")
                    positions = [segment_order[segment_id] for segment_id in segment_ids]
                    if any(first >= second for first, second in zip(positions, positions[1:])):
                        raise ValueError(f"{scene_number}的 action_segment_ids 须按原始片段顺序填写且不得重复")
                paragraphs.append("▲" + beat["action"])
                continue

            ids = beat["dialogue_ids"]
            if not ids:
                raise ValueError("对白段至少需要一条原始台词")
            if any(line_id not in by_id for line_id in ids):
                raise ValueError(f"{title}引用了不属于本段剧本的原始台词 ID")
            lines = [by_id[line_id] for line_id in ids]
            rendered_ids.extend(ids)
            if person_names is None:
                speaker = beat.get("speaker") or lines[0].get("People") or "未标注"
            else:
                speaker_id = beat.get("speaker_id")
                if not isinstance(speaker_id, str) or speaker_id not in person_names:
                    raise ValueError(f"{scene_number}的对白 {ids} 须在 speaker_id 中引用已登记的人物 ID：{speaker_id!r}")
                speaker = person_names[speaker_id]
            prefix = dialogue_prefix(
                speaker,
                beat.get("direction"),
                inner_monologue=lines[0].get("DialoguesType") == "inner_monologue",
                voice_over=beat.get("voice_over") is True,
            )
            # Use the rendered dialogue type, including the legacy 内心OS hint.
            if (
                scene_people_ids is not None
                and speaker_id not in scene_people_ids
                and prefix.startswith(f"{speaker}：")
            ):
                missing_speakers.setdefault(speaker_id, []).extend(ids)
            if "text" in beat:
                content = beat["text"]
                if not isinstance(content, str) or not content.strip():
                    raise ValueError("整理后的对白须为非空文本")
                if verify_content:
                    original = "".join(line["Content"] for line in lines)
                    if len(content.splitlines()) != 1 or dialogue_words(content) != dialogue_words(original):
                        raise ValueError(f"{scene_number}的对白 {ids} 改动了原话，text 只可调整标点和空格")
                paragraphs.append(f"{prefix}{content}")
                continue

            separators = beat.get("separators")
            if separators is None:
                separators = [
                    "" if line["Content"].endswith(tuple("，。！？、；：…,.!?;:")) else "，"
                    for line in lines[:-1]
                ]
            if len(separators) != len(lines) - 1 or any(
                char not in "，。！？、；：…,.!?;: " for separator in separators for char in separator
            ):
                raise ValueError("相邻台词之间只可插入标点或空格")
            content = lines[0]["Content"] + "".join(
                separator + line["Content"] for separator, line in zip(separators, lines[1:])
            )
            if content.rstrip()[-1:].isalnum():
                content += "。"
            paragraphs.append(f"{prefix}{content}")

        if missing_speakers:
            details = []
            for person_id, dialogue_ids in missing_speakers.items():
                references = "、".join(str(dialogue_id) for dialogue_id in dialogue_ids)
                details.append(
                    f"场 {scene_number} 人物栏缺少 {person_id}（{person_names[person_id]}），"
                    f"见对白 ID {references}"
                )
            raise ValueError("\n".join(details))

    expected_ids = [line["Id"] for line in dialogues if line["Id"] not in omitted]
    if rendered_ids != expected_ids:
        raise ValueError("每条非空台词须按时间顺序引用一次或列入省略清单")
    return "\n\n".join(paragraphs) + "\n"


def main():
    parser = argparse.ArgumentParser(description="将 MediaKit 剧本还原 JSON 排版为分场剧本")
    parser.add_argument("source", type=Path)
    parser.add_argument("layout", type=Path, help="场头 JSON，使用 --draft 时为完整分场方案 JSON")
    parser.add_argument("--draft", action="store_true", help="按分场方案生成正式 Markdown 剧本")
    parser.add_argument("--verify-content", action="store_true", help="校验原话、台词省略原因和动作片段来源")
    parser.add_argument("--verify-people", action="store_true", help="核对人物称呼和场内普通对白的人物栏归属")
    parser.add_argument("--name-review", type=Path, help="姓名确认 JSON，校验原始证据与草稿称呼")
    parser.add_argument("--name-source", action="append", type=Path, default=[], help="供姓名核验引用的其他原始结果，可重复传入")
    numbering = parser.add_mutually_exclusive_group()
    numbering.add_argument("--episode", type=int, help="用户指定的起始集号")
    numbering.add_argument("--video-start", type=int, help="分批处理时本批首个视频的序号（仅用于 --draft）")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.episode is not None and args.episode < 1:
        parser.error("集数须大于 0")
    if args.video_start is not None and (args.video_start < 1 or not args.draft):
        parser.error("--video-start 须为正整数，并与 --draft 一起使用")
    if args.verify_people and not (args.draft and args.verify_content):
        parser.error("--verify-people 须与 --draft --verify-content 一起使用")
    if args.verify_content and not args.draft:
        parser.error("--verify-content 须与 --draft 一起使用")
    if args.name_review and not args.verify_people:
        parser.error("--name-review 须与 --verify-people 一起使用")
    if args.name_source and not args.name_review:
        parser.error("--name-source 须与 --name-review 一起使用")
    inputs = [args.source, args.layout, *args.name_source]
    if args.name_review:
        inputs.append(args.name_review)
    if args.output.resolve() in {path.resolve() for path in inputs}:
        parser.error("输出路径须与输入文件不同")

    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        source = load_json(args.source)
        layout = load_json(args.layout)
        if args.name_review:
            verify_person_names(
                load_json(args.name_review), draft_person_names(layout, required=True),
                [source, *(load_json(path) for path in args.name_source)],
            )
        if args.draft:
            screenplay = format_draft(
                source, layout, args.episode, video_start=args.video_start,
                verify_content=args.verify_content, verify_people=args.verify_people,
            )
        else:
            screenplay = format_screenplay(
                source, layout, args.episode or 1, markdown=args.output.suffix.lower() == ".md"
            )
        args.output.write_text(screenplay, encoding="utf-8")
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"格式转换失败：{error}\n")


if __name__ == "__main__":
    main()
