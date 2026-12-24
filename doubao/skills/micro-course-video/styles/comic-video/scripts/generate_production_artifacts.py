#!/usr/bin/env python3
"""Generate narration-only render inputs from a validated story package."""
from __future__ import annotations
import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any
from validate_preproduction_package import validate
from overlay_layout import SUBTITLE_STYLE, measure_subtitle, subtitle_display_text, validate_cards

WIDTH, HEIGHT, FPS = 1920, 1080, 30
AUDIO_SCHEMA = "HISTORY_COMIC_AUDIO_MANIFEST"
BGM_SCHEMA = "HISTORY_COMIC_BGM_ASSET"
DEFAULT_NARRATION_TAIL_PADDING_SECONDS = 0.45
DEFAULT_FINAL_TAIL_PADDING_SECONDS = 0.8
DEFAULT_SILENT_SHOT_HOLD_SECONDS = 1.2
DEFAULT_TRANSITION_FRAMES = 18


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def speech_mode(shot: dict) -> str:
    if "dialogues" in shot:
        raise ValueError("unsupported field: dialogues; story outline and storyboard must be narration-only from the start")
    return "narration" if str(shot.get("narration") or "").strip() else "silent"


def speech_segments(shot: dict) -> list[dict]:
    if speech_mode(shot) == "silent":
        return []
    return [{"id": f"{shot['id']}-narration", "type": "narration", "speaker_id": "narrator", "text": shot["narration"]}]


def load_audio_manifest(path: Path | None, package: dict) -> tuple[dict, str | None]:
    if path is None:
        return {}, None
    payload = load_json(path)
    if not isinstance(payload, dict) or payload.get("schema") != AUDIO_SCHEMA or not isinstance(payload.get("assets"), list):
        raise ValueError("invalid audio manifest schema/assets")
    modes = {s["id"]: speech_mode(s) for scene in package["scenes"] for s in scene["shots"]}
    expected = {seg["id"]: {**seg, "shot_id": s["id"]} for scene in package["scenes"] for s in scene["shots"] for seg in speech_segments(s)}
    result = {}
    voices = set()
    for i, item in enumerate(payload["assets"]):
        if not isinstance(item, dict) or item.get("type") not in {"narration", "timing_only"}:
            raise ValueError(f"audio manifest item {i}: only narration/timing_only are supported")
        shot_id = item.get("shot_id")
        duration = item.get("duration_seconds")
        if not isinstance(duration, (int, float)) or isinstance(duration, bool) or not math.isfinite(duration) or duration <= 0:
            raise ValueError(f"audio manifest item {i} duration must be positive and finite")
        key = f"timing:{shot_id}" if item["type"] == "timing_only" else f"{shot_id}-narration"
        if key in result:
            raise ValueError(f"duplicate audio segment: {key}")
        if item["type"] == "timing_only":
            if modes.get(shot_id) != "silent" or any(item.get(k) for k in ("output", "path", "url")):
                raise ValueError("timing_only must reference a silent shot without audio paths")
            result[key] = {"duration_seconds": float(duration), "type": "timing_only"}
            continue
        if key not in expected or item.get("text") != expected[key]["text"]:
            raise ValueError(f"unknown segment or text differs from locked narration: {key}")
        output = item.get("output") or item.get("path")
        if not isinstance(output, str) or not output.strip():
            raise ValueError(f"audio segment {key} requires output/path")
        voice = item.get("voice_id")
        if not isinstance(voice, str) or not voice.strip():
            raise ValueError(f"audio segment {key} requires voice_id")
        voices.add(voice)
        result[key] = {**expected[key], "path": output, "voice_id": voice, "duration_seconds": float(duration)}
    if len(voices) > 1:
        raise ValueError("all narration must use the same voice_id")
    return result, AUDIO_SCHEMA


def load_namecards(path: Path | None, package: dict) -> dict:
    if path is None:
        return {}
    payload = load_json(path)
    if not isinstance(payload, dict) or payload.get("schema") != "HISTORY_COMIC_NAMECARDS" or not isinstance(payload.get("entries"), list):
        raise ValueError("invalid namecard schema/entries")
    characters = {c["id"]: c for c in package["characters"]}
    scenes_by_shot = {s["id"]: scene for scene in package["scenes"] for s in scene["shots"]}
    seen, result = set(), {}
    for i, entry in enumerate(payload["entries"]):
        if not isinstance(entry, dict):
            raise ValueError(f"namecard entry {i} must be an object")
        cid, sid = entry.get("character_id"), entry.get("shot_id")
        if cid not in characters or cid in seen or sid not in scenes_by_shot:
            raise ValueError(f"invalid or duplicate namecard entry {i}")
        if cid not in scenes_by_shot[sid]["characters"]:
            raise ValueError(f"namecard character {cid} is not present in scene")
        name = characters[cid]["name"]
        if not 2 <= len(name) <= 5:
            raise ValueError("namecard supports 2-5 characters")
        item = {"characterId": cid, "name": name}
        for key in ("x", "y"):
            value = entry.get(key)
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
                raise ValueError(f"namecard {key} must be finite numeric")
            item[key] = round(float(value), 2)
        for target, source, default in (("delayFrames", "delay_frames", 0), ("holdFrames", "hold_frames", 75), ("fadeInFrames", "fade_in_frames", 6), ("fadeOutFrames", "fade_out_frames", 8)):
            value = entry.get(source, default)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0 or (target == "holdFrames" and value == 0):
                raise ValueError(f"namecard {source} must be a non-negative integer (hold positive)")
            item[target] = value
        result.setdefault(sid, []).append(item)
        seen.add(cid)
    return result


def load_bgm_asset(path: Path | None) -> dict | None:
    if path is None:
        return None
    payload = load_json(path)
    if not isinstance(payload, dict) or payload.get("schema") != BGM_SCHEMA:
        raise ValueError(f"invalid bgm asset schema (expected {BGM_SCHEMA})")
    bgm = payload.get("bgm")
    mix = payload.get("mix")
    if not isinstance(bgm, dict) or not isinstance(str(bgm.get("src") or "").strip(), str) or not str(bgm.get("src") or "").strip():
        raise ValueError("bgm asset requires bgm.src")
    if not isinstance(mix, dict):
        raise ValueError("bgm asset requires a mix object")
    volume = mix.get("volume")
    if isinstance(volume, bool) or not isinstance(volume, (int, float)) or not math.isfinite(float(volume)) or not 0.05 <= float(volume) <= 0.5:
        raise ValueError("bgm mix.volume must be within 0.05..0.5 so narration stays intelligible")
    if not isinstance(mix.get("loop"), bool):
        raise ValueError("bgm mix.loop must be a boolean")
    for key in ("fadeInFrames", "fadeOutFrames"):
        value = mix.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0 or value > 600:
            raise ValueError(f"bgm mix.{key} must be a non-negative integer no larger than 600")
    return {
        "bgmId": str(bgm.get("bgmId") or "").strip(),
        "name": str(bgm.get("name") or "").strip(),
        "src": str(bgm["src"]).strip(),
        "volume": round(float(volume), 4),
        "loop": bool(mix["loop"]),
        "fadeInFrames": int(mix["fadeInFrames"]),
        "fadeOutFrames": int(mix["fadeOutFrames"]),
    }


def resolve_image_path(shot: dict, previous: str | None, images: dict) -> str:
    if shot["material_status"] == "generate_new":
        return f"public/scenes/{shot['id']}.png"
    source = previous if shot["material_status"] == "continue_previous" else shot["reuse_source_id"]
    if source not in images:
        raise ValueError(f"unknown or future image source for {shot['id']}: {source}")
    return images[source]


def build_outputs(package: dict, audio: dict, audio_schema: str | None, namecards_by_shot: dict | None = None,
                  retime_to_audio: bool = False, narration_tail_padding_seconds: float = 0.45,
                  final_tail_padding_seconds: float = 0.8, silent_shot_hold_seconds: float = 1.2,
                  transition_frames: int = 18, bgm_track: dict | None = None) -> tuple[dict, dict, list]:
    errors, _, _ = validate(package, require_locked=retime_to_audio)
    if errors:
        raise ValueError("invalid preproduction package: " + "; ".join(errors))
    if not all(math.isfinite(v) for v in (narration_tail_padding_seconds, final_tail_padding_seconds, silent_shot_hold_seconds)) or min(narration_tail_padding_seconds, final_tail_padding_seconds) < 0 or silent_shot_hold_seconds <= 0 or transition_frames < 0:
        raise ValueError("invalid padding/hold/transition")
    cards = namecards_by_shot or {}
    scenes = sorted(package["scenes"], key=lambda s: s["order"])
    last = scenes[-1]["shots"][-1]["id"]
    rows, props_shots, images, groups = [], [], {}, {}
    elapsed, previous = 0, None
    for scene in scenes:
        groups.setdefault(scene["visual_group"], []).append(scene["id"])
        for shot in scene["shots"]:
            mode = speech_mode(shot)
            image = resolve_image_path(shot, previous, images)
            images[shot["id"]] = image
            segments = speech_segments(shot)
            rendered = []
            for segment in segments:
                item = audio.get(segment["id"])
                if (audio or retime_to_audio) and item is None:
                    raise ValueError(f"audio manifest is missing speech segment: {segment['id']}")
                seconds = item["duration_seconds"] if item else None
                rendered.append({**segment, "audio": item["path"] if item else f"public/narration/{shot['id']}.mp3", "voiceId": item.get("voice_id") if item else None, "startFrameOffset": 0, "durationInFrames": math.ceil(seconds * FPS) if seconds else None, "durationSeconds": seconds})
            tail = None
            frames = math.ceil(shot["duration_seconds"] * FPS)
            source = "planned_estimate"
            if retime_to_audio:
                if rendered:
                    tail = final_tail_padding_seconds if shot["id"] == last else narration_tail_padding_seconds
                    frames = rendered[0]["durationInFrames"] + math.ceil(tail * FPS)
                    source = "narration_plus_padding"
                else:
                    timing = audio.get(f"timing:{shot['id']}")
                    frames = math.ceil((timing["duration_seconds"] if timing else silent_shot_hold_seconds) * FPS)
                    source = "silent_timing_override" if timing else "silent_default_hold"
            display = subtitle_display_text(shot["narration"]) if mode == "narration" else None
            layout = measure_subtitle(display) if display is not None else None
            shot_cards = cards.get(shot["id"], [])
            validate_cards(shot_cards, frames, layout)
            row = {"scene_id": scene["id"], "shot_id": shot["id"], "scene_title": scene["title"], "shot_purpose": shot["purpose"], "content": shot["content"], "visual_group": scene["visual_group"], "start_frame": elapsed, "end_frame": elapsed+frames, "duration_frames": frames, "start_seconds": round(elapsed/FPS,3), "end_seconds": round((elapsed+frames)/FPS,3), "duration_seconds": round(frames/FPS,3), "planned_duration_seconds": shot["duration_seconds"], "timing_source": source, "tail_padding_seconds": tail, "image_path": image, "material_status": shot["material_status"], "reuse_source_id": shot["reuse_source_id"], "speech_mode": mode, "narration": shot["narration"], "spoken_segments": rendered, "silent_reason": shot["silent_reason"], "narration_audio_path": rendered[0]["audio"] if rendered else None, "actual_audio_duration_seconds": rendered[0]["durationSeconds"] if rendered else None, "characters": scene["characters"], "location_id": scene["location_id"], "claim_ids": scene["claim_ids"], "namecards": shot_cards}
            rows.append(row)
            props_shots.append({"id": shot["id"], "from": elapsed, "durationInFrames": frames, "image": image, "speechMode": mode, "subtitle": {"text": display, "layout": layout} if layout else None, "narration": shot["narration"], "narrationAudio": row["narration_audio_path"], "spokenSegments": rendered, "visualGroup": scene["visual_group"], "namecards": shot_cards})
            elapsed += frames
            previous = shot["id"]
    manifest = {"schema": "HISTORY_COMIC_PRODUCTION_MANIFEST", "title": package["title"], "audio_manifest_schema": audio_schema, "remotion_props_schema": "HISTORY_COMIC_REMOTION_PROPS", "width": WIDTH, "height": HEIGHT, "fps": FPS, "duration_seconds": round(elapsed/FPS,3), "timing": {"mode": "audio_retimed" if retime_to_audio else "planned_estimate", "narration_tail_padding_seconds": narration_tail_padding_seconds, "final_tail_padding_seconds": final_tail_padding_seconds, "silent_shot_hold_seconds": silent_shot_hold_seconds, "transition_frames": transition_frames, "transition_time_policy": "visual_overlap_non_additive"}, "subtitle_style": SUBTITLE_STYLE, "characters": [{"id": c["id"], "name": c["name"], "asset_path": f"public/character-cards/{c['id']}.png", "first_scene_id": c["first_scene_id"]} for c in package["characters"]], "locations": [{"id": l["id"], "name": l["name"], "asset_path": f"public/location-guides/{l['id']}.png"} for l in package["locations"]], "visual_groups": groups, "shots": rows}
    props = {"schema": "HISTORY_COMIC_REMOTION_PROPS", "title": package["title"], "composition": {"width": WIDTH, "height": HEIGHT, "fps": FPS, "durationInFrames": elapsed}, "timing": {"transitionFrames": transition_frames}, "subtitleStyle": SUBTITLE_STYLE, "shots": props_shots}
    if bgm_track:
        props["bgm"] = bgm_track
        manifest["bgm"] = bgm_track
    return manifest, props, rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--audio-manifest", type=Path)
    parser.add_argument("--retime-to-audio", action="store_true")
    parser.add_argument("--namecard-config", type=Path)
    parser.add_argument("--narration-tail-padding-seconds", type=float, default=0.45)
    parser.add_argument("--final-tail-padding-seconds", type=float, default=0.8)
    parser.add_argument("--silent-shot-hold-seconds", type=float, default=1.2)
    parser.add_argument("--transition-frames", type=int, default=18)
    parser.add_argument("--bgm-asset", type=Path, help="optional prepared HISTORY_COMIC_BGM_ASSET; adds one global instrumental BGM track")
    args = parser.parse_args()
    try:
        if args.retime_to_audio and not args.audio_manifest:
            raise ValueError("--retime-to-audio requires --audio-manifest")
        package = load_json(args.input)
        audio, schema = load_audio_manifest(args.audio_manifest, package)
        cards = load_namecards(args.namecard_config, package)
        bgm_track = load_bgm_asset(args.bgm_asset)
        manifest, props, rows = build_outputs(package, audio, schema, cards, args.retime_to_audio, args.narration_tail_padding_seconds, args.final_tail_padding_seconds, args.silent_shot_hold_seconds, args.transition_frames, bgm_track)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        outputs = []
        for name, payload in (("production-manifest.json", manifest), ("remotion-props.json", props)):
            path = args.output_dir / name
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
            outputs.append(str(path.resolve()))
        print(json.dumps({"valid": True, "shot_count": len(rows), "duration_seconds": manifest["duration_seconds"], "outputs": outputs}, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
