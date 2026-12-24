"""Check explicit semantic dispositions and common unfinished screenplay content.

These checks catch skipped editing; factual fidelity still needs semantic review.
"""

from collections import Counter
import re


PRODUCTION_COMMENTARY = re.compile(
    r"背景音乐|配乐|转场音效|(?:镜头|画面).{0,8}(?:特写|拉近|切换|聚焦)|"
    r"镜头(?:先给到|给到|切至|逐渐|推进)|(?:对|面向|朝向)镜头|画面(?:底部出现|右侧出现|右上角浮现)"
)


class QualityError(ValueError):
    def __init__(self, issues):
        self.issues = issues
        super().__init__("成稿整理未完成；仅修正 issues 涉及的场次和 ID")


def episodes(document):
    return document.get("episodes", [{"video_index": 0, **document}])


def valid_reason(value):
    return isinstance(value, str) and bool(value.strip())


def check_quality(baseline, decisions, draft, source):
    issues = []
    source_dialogues = {line["Id"]: line for line in source.get("Dialogues") or [] if line.get("Content")}
    baseline_by_video = {item["video_index"]: item for item in episodes(baseline)}
    draft_by_video = {item["video_index"]: item for item in episodes(draft)}
    counts = {"action_dispositions": 0, "dialogue_dispositions": 0,
              "production_commentary_matches": 0, "scene_review_notes": 0}

    def issue(code, video, scene=None, ids=None, detail=None):
        item = {"code": code, "video_index": video}
        if scene is not None:
            item["source_scene_id"] = scene
        if ids is not None:
            item["ids"] = ids
        if detail:
            item["detail"] = detail
        issues.append(item)

    for decision in episodes(decisions):
        video = decision["video_index"]
        original = baseline_by_video[video]
        rendered = draft_by_video[video]
        expected_actions = Counter((scene["source_scene_id"], segment_id)
                                   for scene in original["scenes"] for beat in scene["beats"] if "action" in beat
                                   for segment_id in beat.get("action_segment_ids") or ["scene_plot"])
        reviewed_actions = Counter()
        reviewed_dialogues = []
        for scene in decision["scenes"]:
            scene_id = scene["source_scene_id"]
            notes = scene.get("review_notes", {})
            if not isinstance(notes, dict) or any(not valid_reason(notes.get(key))
                                                  for key in ("heading", "identity", "dialogue")):
                issue("missing_scene_review", video, scene_id,
                      detail="review_notes 须说明 heading、identity、dialogue 的来源依据")
            else:
                counts["scene_review_notes"] += 1
            for edit in scene.get("action_edits") or []:
                reviewed_actions.update((scene_id, value) for value in edit["action_segment_ids"])
            unchanged = scene.get("keep_action_segment_ids", [])
            if unchanged:
                if not valid_reason(scene.get("keep_action_reason")):
                    issue("missing_keep_action_reason", video, scene_id, unchanged)
                reviewed_actions.update((scene_id, value) for value in unchanged)
            if "scene_plot_action" in scene or valid_reason(scene.get("keep_scene_plot_reason")):
                reviewed_actions[(scene_id, "scene_plot")] += 1
            for edit in scene.get("dialogue_edits") or []:
                ids = edit["dialogue_ids"]
                reviewed_dialogues.extend(ids)
                if not valid_reason(edit.get("speaker")) or not isinstance(edit.get("direction"), str) \
                        or not isinstance(edit.get("voice_over"), bool):
                    issue("incomplete_dialogue_decision", video, scene_id, ids,
                          "每个保留对白段须明确填写 speaker、direction（可为空）、voice_over")
                inner = [source_dialogues[value].get("DialoguesType") == "inner_monologue"
                         for value in ids if value in source_dialogues]
                if inner and (any(inner) != all(inner) or (any(inner) and edit.get("voice_over") is True)):
                    issue("mixed_voice_type", video, scene_id, ids, "OS 与普通对白/VO 须分别成段")
                if edit.get("voice_over") is True and not valid_reason(edit.get("voice_over_reason")):
                    issue("missing_voice_over_basis", video, scene_id, ids,
                          "标 VO 须提供 voice_over_reason：本句声音/剧情依据，且没有现场开口同句的相反描述")

        if reviewed_actions != expected_actions:
            issue("unfinished_action_review", video,
                  ids={"missing": list((expected_actions - reviewed_actions).elements())[:12],
                       "duplicate_or_invalid": list((reviewed_actions - expected_actions).elements())[:12]},
                  detail="每个基线动作须 action_edits 或明确 keep；只改场头/称呼不足以成稿")
        kept_ids = [value for scene in rendered["scenes"] for beat in scene["beats"]
                    for value in beat.get("dialogue_ids") or []]
        if Counter(reviewed_dialogues) != Counter(kept_ids):
            issue("unfinished_dialogue_review", video,
                  ids={"missing": list((Counter(kept_ids) - Counter(reviewed_dialogues)).elements())[:12],
                       "duplicate_or_invalid": list((Counter(reviewed_dialogues) - Counter(kept_ids)).elements())[:12]},
                  detail="所有保留对白须逐段填写 dialogue_edits；无提示时 direction 写空串")
        counts["action_dispositions"] += sum(reviewed_actions.values())
        counts["dialogue_dispositions"] += len(reviewed_dialogues)

        dialogue_beats = []
        for scene in rendered["scenes"]:
            for beat in scene["beats"]:
                if "action" in beat:
                    match = PRODUCTION_COMMENTARY.search(beat["action"])
                    if match:
                        counts["production_commentary_matches"] += 1
                        issue("production_commentary", video, scene["source_scene_id"],
                              beat.get("action_segment_ids") or ["scene_plot"],
                              f"动作仍含制作描述：{match.group()}；保留剧情动作及真实环境声音")
                else:
                    dialogue_beats.append(beat)
        cues = sum(any(part and not part.startswith(("对", "朝", "向"))
                       for part in beat.get("direction", "").split("、")) for beat in dialogue_beats)
        if dialogue_beats and (cues == 0 or cues > len(dialogue_beats) / 2):
            review = decision.get("performance_review", {})
            if (not isinstance(review, dict) or not valid_reason(review.get("reason"))
                    or not isinstance(review.get("dialogue_ids"), list) or not review["dialogue_ids"]
                    or not set(review["dialogue_ids"]).issubset(kept_ids)):
                issue("performance_review_required", video,
                      ids=[value for beat in dialogue_beats for value in beat["dialogue_ids"]][:12],
                      detail=f"{cues}/{len(dialogue_beats)} 段有表演提示；复核后提供 performance_review 的 dialogue_ids 和 reason，勿机械添加提示")
    if issues:
        raise QualityError(issues[:16])
    return counts
