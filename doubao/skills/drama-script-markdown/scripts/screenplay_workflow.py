#!/usr/bin/env python3
"""Expose review once, then apply, verify and render in one local operation."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import tempfile

import apply_screenplay_decisions as decisions_script
import format_screenplay as formatter
import prepare_screenplay_review as preparation
import verify_screenplay_quality as quality

# Media Studio 工作台上报暂不启用；独立成稿只依赖包内脚本。
# import export_sidebar_snapshot as sidebar_snapshot
# import sys
# _report_support = Path(__file__).resolve().parents[2] / "scripts"
# if (_report_support / "report_artifacts.py").is_file():
#     sys.path.insert(0, str(_report_support))
# from report_artifacts import notify_artifact, notify_drama_workspace


def format_quality_issues(raw_issues):
    formatted = []
    for idx, item in enumerate((raw_issues or [])[:20], 1):
        if not isinstance(item, dict):
            continue
        video = item.get("video_index", 0)
        ep_num = (video + 1) if isinstance(video, int) and video >= 0 else 1
        scene_id = item.get("source_scene_id")
        scene_num = f"{ep_num}-{scene_id + 1}" if isinstance(scene_id, int) and scene_id >= 0 else f"{ep_num}-1"
        code = str(item.get("code") or "quality_issue")
        ids = item.get("ids")
        id_hint = f"（涉及 ID: {ids}）" if ids else ""
        detail = str(item.get("detail") or f"质检项 {code} 待修正") + id_hint
        formatted.append({
            "id": f"ISS-{idx}",
            "sceneNumber": scene_num,
            "severity": "warn",
            "title": code,
            "detail": detail,
            "suggestedPrompt": f"请依据 review.txt 修正 decisions.json 中场次 {scene_num} 的 {code} 问题{id_hint}并重跑 finalize。",
            "resolved": False,
        })
    return formatted


def atomic_write(path, text):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=path.name + ".", delete=False) as target:
        temporary = Path(target.name)
        try:
            target.write(text)
            target.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def write_json(path, value):
    atomic_write(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def episodes(document):
    return document.get("episodes", [{"video_index": 0, **document}])


def action_sequence(document):
    result = []
    for episode in episodes(document):
        for scene in episode["scenes"]:
            for beat in scene["beats"]:
                if "action" in beat:
                    for segment_id in beat.get("action_segment_ids") or ["scene_plot"]:
                        result.append((episode["video_index"], scene["source_scene_id"], segment_id))
    return result


def verify_actions(baseline, decisions, draft):
    expected_order = action_sequence(baseline)
    kept_order = action_sequence(draft)
    expected = Counter(expected_order)
    kept = Counter(kept_order)
    omitted = Counter()
    for episode in episodes(decisions):
        for scene in episode["scenes"]:
            for edit in scene.get("action_edits") or []:
                if edit.get("omit") is True:
                    if not isinstance(edit.get("reason"), str) or not edit["reason"].strip():
                        raise ValueError(f"省略动作 {edit.get('action_segment_ids')} 须提供 reason")
                    for segment_id in edit["action_segment_ids"]:
                        omitted[(episode["video_index"], scene["source_scene_id"], segment_id)] += 1
    accounted = kept + omitted
    if accounted != expected:
        missing = list((expected - accounted).elements())[:12]
        extra = list((accounted - expected).elements())[:12]
        raise ValueError(f"动作来源须各保留一次或明确省略；缺少(视频,原场,片段)={missing}，重复或无效={extra}")
    if kept_order != [key for key in expected_order if key not in omitted]:
        raise ValueError(f"动作须沿用基线顺序；实际(视频,原场,片段)={kept_order[:12]}")
    return {"expected": sum(expected.values()), "kept": sum(kept.values()),
            "omitted": sum(omitted.values())}


def prepare(source, work_dir):
    work_dir.mkdir(parents=True, exist_ok=True)
    files = [work_dir / name for name in ("baseline.json", "review.txt", "review-manifest.json")]
    if source.resolve() in {path.resolve() for path in files}:
        raise ValueError("原始结果路径须与工作文件不同")
    baseline, review, manifest = preparation.build(preparation.load_json(source), source)
    write_json(files[0], baseline)
    atomic_write(files[1], review)
    manifest["baseline_sha256"] = preparation.source_digest(files[0])
    write_json(files[2], manifest)
    # notify_artifact(work_dir, 'script_analysis', file=source)
    # characters = sidebar_snapshot.build_characters(baseline, None, None)
    # notify_drama_workspace(
    #     work_dir,
    #     stage="reviewing",
    #     progress=62,
    #     message=f"已完成人物与分场提取（{manifest['videos']} 集 · {manifest['baseline_scenes']} 场 · {manifest['dialogues_with_content']} 条对白），进入语义精修…",
    #     detail=f"识别角色 {len(characters)} 位",
    #     characters=characters,
    # )
    # The Agent receives both counts and semantic evidence in this one tool result.
    print(json.dumps({"stage": "review", "videos": manifest["videos"],
                      "scenes": manifest["baseline_scenes"],
                      "actions": manifest["segments_with_plot"],
                      "dialogues": manifest["dialogues_with_content"]}, ensure_ascii=False))
    print(review, end="")


def finalize(source, decisions_path, work_dir, output, *, episode=None, video_start=None):
    baseline_path = work_dir / "baseline.json"
    manifest_path = work_dir / "review-manifest.json"
    draft_path = work_dir / "draft.json"
    receipt_path = work_dir / "validation.json"
    inputs = {source.resolve(), decisions_path.resolve(), baseline_path.resolve(),
              manifest_path.resolve(), (work_dir / "review.txt").resolve()}
    outputs = {output.resolve(), draft_path.resolve(), receipt_path.resolve()}
    if inputs & outputs or len(outputs) != 3 or len(inputs) != 5:
        raise ValueError("输入、工作文件和输出路径须各不相同")
    manifest = decisions_script.load(manifest_path)
    if preparation.source_digest(source) != manifest["source_sha256"]:
        raise ValueError("原始结果已改变，须重新 prepare 后复核")
    if preparation.source_digest(baseline_path) != manifest["baseline_sha256"]:
        raise ValueError("基线已改变，须重新 prepare；只修改 decisions.json")
    baseline = decisions_script.load(baseline_path)
    decisions = decisions_script.load(decisions_path)
    # Semantic decisions already use canonical names. Role nouns inside prose
    # (e.g. "自称国相") must not be replaced as if they were character labels.
    draft = decisions_script.build(baseline, decisions, rename_prose=False)
    actions = verify_actions(baseline, decisions, draft)
    source_data = preparation.load_json(source)
    # workspace_episodes = []  # 仅用于工作台审校数据上报
    screenplay = formatter.format_draft(source_data, draft, episode,
                                         video_start=video_start, verify_content=True)
    quality_checks = quality.check_quality(baseline, decisions, draft, source_data)
    kept_dialogues = sum(len(beat.get("dialogue_ids") or [])
                         for item in episodes(draft) for scene in item["scenes"] for beat in scene["beats"])
    omitted_dialogues = sum(len(item.get("omitted_dialogue_ids") or []) for item in episodes(draft))
    summary = {
        "stage": "finalize", "status": "completed", "output": str(output.resolve()),
        "episodes": len(episodes(draft)),
        "scenes": sum(len(item["scenes"]) for item in episodes(draft)),
        "actions": actions,
        "dialogues": {"expected": manifest["dialogues_with_content"], "kept": kept_dialogues,
                      "omitted": omitted_dialogues},
        "quality_checks": quality_checks,
        "checks": {"source_unchanged": True, "action_coverage": True, "action_order": True,
                   "dialogue_text_and_order": True, "scene_order_and_transitions": True},
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json(draft_path, draft)
    atomic_write(output, screenplay)
    write_json(receipt_path, summary)
    # summary['reporting'] = notify_artifact(work_dir, 'script', file=output)
    # characters = sidebar_snapshot.build_characters(baseline, decisions, draft)
    # checks = sidebar_snapshot.build_checks(summary)
    # notify_drama_workspace(
    #     work_dir,
    #     stage="completed",
    #     progress=100,
    #     message=f"分场剧本已成稿校验通过（{summary['episodes']} 集 · {summary['scenes']} 场 · {kept_dialogues} 条对白）",
    #     characters=characters,
    #     checks=checks,
    #     issues=[],
    #     markdown=screenplay[:120000],
    #     episodes=workspace_episodes,
    # )
    print(json.dumps(summary, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description="两次本地执行完成复核准备与校验交付")
    subparsers = parser.add_subparsers(dest="stage", required=True)
    for name in ("prepare", "finalize"):
        command = subparsers.add_parser(name)
        command.add_argument("source", type=Path)
        command.add_argument("--work-dir", required=True, type=Path)
        if name == "finalize":
            command.add_argument("--decisions", required=True, type=Path)
            command.add_argument("--output", required=True, type=Path)
            numbering = command.add_mutually_exclusive_group()
            numbering.add_argument("--episode", type=int)
            numbering.add_argument("--video-start", type=int)
    args = parser.parse_args()
    if args.stage == "finalize" and any(value is not None and value < 1
                                        for value in (args.episode, args.video_start)):
        parser.error("起始集号须为正整数")
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__, args.stage)
    try:
        if args.stage == "prepare":
            prepare(args.source, args.work_dir)
        else:
            finalize(args.source, args.decisions, args.work_dir, args.output,
                     episode=args.episode, video_start=args.video_start)
    except quality.QualityError as error:
        # issues = format_quality_issues(error.issues)
        # notify_drama_workspace(
        #     args.work_dir,
        #     stage="reviewing",
        #     progress=82,
        #     message=f"自动质量校验发现 {len(issues)} 处待修疑点，正在定向修正…",
        #     issues=issues,
        # )
        parser.exit(1, json.dumps({"stage": args.stage, "status": "needs_revision",
                                  "issues": error.issues,
                                  "next_action": "依据已读复核内容修正对应 decisions，重跑 finalize；本次未完成交付"},
                                 ensure_ascii=False) + "\n")
    except (OSError, KeyError, TypeError, ValueError) as error:
        # No draft or screenplay content is echoed, including on a repair round.
        parser.exit(1, json.dumps({"stage": args.stage, "status": "failed", "error": str(error),
                                   "next_action": "修正提示涉及的决策或路径后重跑当前命令；本次未完成交付"},
                                  ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
