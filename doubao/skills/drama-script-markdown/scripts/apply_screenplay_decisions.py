#!/usr/bin/env python3
"""Apply compact semantic decisions to a generated baseline screenplay draft."""

import argparse
import json
from pathlib import Path


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def renamed(text, aliases):
    if not isinstance(text, str):
        return text
    for source in sorted(aliases, key=len, reverse=True):
        text = text.replace(source, aliases[source])
    return text


def beat_ids(beat):
    return beat.get("action_segment_ids") or beat.get("dialogue_ids") or []


def apply_action_edits(beats, edits):
    for edit in edits or []:
        ids = edit.get("action_segment_ids")
        if not isinstance(ids, list) or not ids:
            raise ValueError("action_edits 每项须提供非空 action_segment_ids")
        positions = [index for index, beat in enumerate(beats) if "action" in beat and beat_ids(beat) == ids]
        if len(positions) != 1:
            raise ValueError(f"动作修改须精确匹配一个基线动作：{ids}")
        position = positions[0]
        if edit.get("omit") is True:
            beats.pop(position)
        elif isinstance(edit.get("action"), str) and edit["action"].strip():
            beats[position] = {"action": edit["action"].strip(), "action_segment_ids": ids}
        else:
            raise ValueError(f"动作修改 {ids} 须提供 action 或 omit=true")
    return beats


def apply_dialogue_edits(beats, edits):
    for edit in edits or []:
        ids = edit.get("dialogue_ids")
        if not isinstance(ids, list) or not ids:
            raise ValueError("dialogue_edits 每项须提供非空 dialogue_ids")
        positions = [
            index for index, beat in enumerate(beats)
            if "dialogue_ids" in beat and any(value in ids for value in beat["dialogue_ids"])
        ]
        if not positions:
            raise ValueError(f"对白修改没有匹配基线对白：{ids}")
        covered = [value for index in positions for value in beats[index]["dialogue_ids"]]
        if covered != ids or positions != list(range(min(positions), max(positions) + 1)):
            raise ValueError(f"对白合并只能覆盖连续且顺序一致的基线对白：{ids}")
        replacement = {"dialogue_ids": ids}
        for key in ("speaker", "direction", "voice_over", "separators", "text"):
            if key in edit:
                replacement[key] = edit[key]
        if "speaker" not in replacement:
            replacement["speaker"] = beats[positions[0]].get("speaker") or "未标注"
        beats[min(positions):max(positions) + 1] = [replacement]
    return beats


def filter_scene_beats(beats, decision):
    action_ids = decision.get("include_action_segment_ids")
    dialogue_ids = decision.get("include_dialogue_ids")
    if action_ids is None and dialogue_ids is None:
        return [dict(beat) for beat in beats]
    action_set = set(action_ids or [])
    dialogue_set = set(dialogue_ids or [])
    selected = []
    for beat in beats:
        ids = beat_ids(beat)
        target = action_set if "action" in beat else dialogue_set
        if ids and all(value in target for value in ids):
            selected.append(dict(beat))
        elif not ids and "action" in beat and decision.get("include_scene_plot") is True:
            selected.append(dict(beat))
    return selected


def apply_episode(baseline, decision, aliases, *, rename_prose=True):
    source_scenes = {}
    for scene in baseline["scenes"]:
        source_scenes.setdefault(scene["source_scene_id"], scene)
    decisions = decision.get("scenes") or []
    if not decisions:
        raise ValueError("每集 decisions.scenes 不能为空")
    decided_sources = {item.get("source_scene_id") for item in decisions}
    if decided_sources != set(source_scenes):
        missing = sorted(set(source_scenes) - decided_sources)
        extra = sorted(decided_sources - set(source_scenes), key=str)
        raise ValueError(f"每个基线原场都须复核；缺少={missing}，无效={extra}")
    omitted = decision.get("omitted_dialogue_ids", [])
    if len(omitted) != len(set(omitted)):
        raise ValueError("omitted_dialogue_ids 不得重复")
    omitted_set = set(omitted)
    scenes = []
    for item in decisions:
        source_id = item.get("source_scene_id")
        if source_id not in source_scenes:
            raise ValueError(f"决策引用了无效原场：{source_id}")
        if not isinstance(item.get("heading"), str) or not item["heading"].strip():
            raise ValueError(f"原场 {source_id} 的每个成稿场都须提供 heading")
        original = source_scenes[source_id]
        beats = filter_scene_beats(original["beats"], item)
        beats = [
            beat for beat in beats
            if not ("dialogue_ids" in beat and any(value in omitted_set for value in beat["dialogue_ids"]))
        ]
        beats = apply_action_edits(beats, item.get("action_edits"))
        if "scene_plot_action" in item:
            positions = [index for index, beat in enumerate(beats)
                         if "action" in beat and not beat.get("action_segment_ids")]
            if len(positions) != 1 or not isinstance(item["scene_plot_action"], str) or not item["scene_plot_action"].strip():
                raise ValueError("scene_plot_action 须改写唯一的无片段 ID 场级动作")
            beats[positions[0]] = {"action": item["scene_plot_action"].strip()}
        beats = apply_dialogue_edits(beats, item.get("dialogue_edits"))
        scene = {
            "source_scene_id": source_id,
            "heading": item["heading"].strip(),
            "people": item.get("people", original.get("people", [])),
            "beats": beats,
        }
        for key in ("transition", "scene_key", "continues_scene"):
            if key in item:
                scene[key] = item[key]
        label = (lambda name: renamed(name, aliases)) if rename_prose else (lambda name: aliases.get(name, name))
        scene["people"] = list(dict.fromkeys(label(name) for name in scene["people"] if name))
        for beat in scene["beats"]:
            if "action" in beat and rename_prose:
                beat["action"] = renamed(beat["action"], aliases)
            if "speaker" in beat:
                beat["speaker"] = label(beat["speaker"])
            if "direction" in beat and rename_prose:
                beat["direction"] = renamed(beat["direction"], aliases)
        scenes.append(scene)
    result = {"scenes": scenes, "omitted_dialogue_ids": omitted}
    if "synopsis" in decision:
        synopsis = decision["synopsis"]
        if not isinstance(synopsis, str) or not synopsis.strip() or len(synopsis.splitlines()) != 1:
            raise ValueError("synopsis 须为一行非空的剧情梗概")
        result["synopsis"] = synopsis.strip()
    if omitted:
        result["omitted_dialogue_reasons"] = decision.get("omitted_dialogue_reasons", {})
    return result


def build(baseline, decisions, *, rename_prose=True):
    aliases = decisions.get("aliases", {})
    if not isinstance(aliases, dict) or any(
        not isinstance(key, str) or not isinstance(value, str) or not key or not value
        for key, value in aliases.items()
    ):
        raise ValueError("aliases 须为非空字符串到统一称呼的对象")
    if "episodes" in baseline:
        items = decisions.get("episodes") or []
        by_video = {item["video_index"]: item for item in items}
        expected = {item["video_index"] for item in baseline["episodes"]}
        if len(by_video) != len(items) or set(by_video) != expected:
            raise ValueError("episodes 须为每个基线视频提供且只提供一份决策")
        episodes = []
        for episode in baseline["episodes"]:
            index = episode["video_index"]
            rendered = apply_episode(episode, by_video[index], aliases, rename_prose=rename_prose)
            episodes.append({"video_index": index, **rendered})
        return {"input_count": baseline.get("input_count", len(episodes)), "episodes": episodes}
    return apply_episode(baseline, decisions, aliases, rename_prose=rename_prose)


def main():
    parser = argparse.ArgumentParser(description="把 Agent 的紧凑语义决策应用到保守基线草稿")
    parser.add_argument("baseline", type=Path)
    parser.add_argument("decisions", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        baseline = load(args.baseline)
        decisions = load(args.decisions)
        result = build(baseline, decisions)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        parser.exit(1, f"应用剧本决策失败：{error}\n")


if __name__ == "__main__":
    main()
