#!/usr/bin/env python3
"""Validate the single PREPRODUCTION_PACKAGE schema."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SCHEMA = "PREPRODUCTION_PACKAGE"
ALLOWED_STATUSES = {"fact", "legend", "dramatized", "pending"}
ALLOWED_FACT_CATEGORIES = {"map", "prop_scale", "identity", "quote_attribution", "in_image_text"}
ALLOWED_FACT_STATUSES = {"confirmed", "pending"}
ALLOWED_MATERIAL_STATUSES = {"generate_new", "continue_previous", "reuse_existing"}
RECOMMENDED_MAX_SHOT_SECONDS = 6.0
DURATION_TOLERANCE = 0.01
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

ROOT_FIELDS = {
    "schema", "title", "dynasty", "audience",
    "target_duration_seconds", "historical_note", "claims", "fact_checklist", "characters",
    "locations", "narrator_direction", "scenes",
    "production_notes",
}
CLAIM_FIELDS = {"id", "claim", "status", "source_title", "source_url", "usage", "note"}
FACT_FIELDS = {"id", "category", "statement", "claim_ids", "status", "note"}
CHARACTER_FIELDS = {"id", "name", "role", "age_context", "first_scene_id", "identity_anchors"}
CORE_IDENTITY_ANCHOR_FIELDS = {"face", "hair_or_headwear", "costume_identity", "body", "props"}
# Structured facial anchors force per-character facial distinction instead of relying on
# costume/props alone. They stay optional so legacy packages still validate; omitting them
# only raises a warning, while look-alike anchors are still rejected pairwise.
FACIAL_ANCHOR_FIELDS = ("face_shape", "eyes_brows", "nose_mouth", "facial_hair", "skin_marks")
IDENTITY_ANCHOR_FIELDS = set(CORE_IDENTITY_ANCHOR_FIELDS) | set(FACIAL_ANCHOR_FIELDS)
# Pairwise compared to detect look-alike characters. "face" carries emotion and "props" is a
# list, so neither is used as a hard facial-distinction dimension.
DISTINCTION_ANCHOR_FIELDS = (
    "face_shape", "eyes_brows", "nose_mouth", "facial_hair", "skin_marks",
    "body", "hair_or_headwear", "costume_identity",
)
MIN_SHARED_DISTINCTION_FIELDS = 3
LOCATION_FIELDS = {"id", "name", "anchors"}
NARRATOR_FIELDS = {"tone", "pace", "energy", "emotion_curve", "pronunciation_overrides", "audition_text"}
PRONUNCIATION_FIELDS = {"text", "pronunciation"}
SCENE_FIELDS = {
    "id", "order", "title", "historical_claim", "claim_ids", "source_status",
    "visual_group", "visual_dependencies", "location_id", "characters", "must_show",
    "shot_intent", "shots", "estimated_duration_seconds", "mood", "transition_intent",
}
SHOT_FIELDS = {
    "id", "purpose", "content", "narration", "silent_reason", "duration_seconds",
    "material_status", "reuse_source_id",
}
PRODUCTION_NOTE_FIELDS = {"locked_text", "excluded_elements", "open_questions", "recommended_parallel_groups"}
FORBIDDEN_ROOT_FIELDS = {"voice_cast"}
FORBIDDEN_SCENE_FIELDS = {"chapter", "dialogues", "narration", "narration_mode", "mixed_reason"}


def nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def require_fields(obj: dict[str, Any], required: set[str], label: str, errors: list[str]) -> None:
    missing = sorted(required - obj.keys())
    if missing:
        errors.append(f"{label} missing fields: {', '.join(missing)}")


def reject_unknown_fields(obj: dict[str, Any], allowed: set[str], label: str, errors: list[str]) -> None:
    unknown = sorted(obj.keys() - allowed)
    if unknown:
        errors.append(f"{label} contains unsupported fields: {', '.join(unknown)}")


def reject_fields(obj: dict[str, Any], forbidden: set[str], label: str, errors: list[str]) -> None:
    present = sorted(forbidden & obj.keys())
    if present:
        errors.append(f"{label} contains forbidden fields: {', '.join(present)}")


def validate_id(value: Any, label: str, errors: list[str]) -> str | None:
    if not nonempty_string(value):
        errors.append(f"{label} is required")
        return None
    if not ID_PATTERN.fullmatch(value):
        errors.append(f"{label} must use lowercase kebab-case")
    return value


def validate_string_list(value: Any, label: str, errors: list[str], *, allow_empty: bool = True) -> list[str]:
    if not isinstance(value, list):
        errors.append(f"{label} must be an array")
        return []
    if not allow_empty and not value:
        errors.append(f"{label} must be a non-empty array")
    result: list[str] = []
    for index, item in enumerate(value):
        if not nonempty_string(item):
            errors.append(f"{label}[{index}] must be a non-empty string")
        else:
            result.append(item)
    if len(result) != len(set(result)):
        errors.append(f"{label} contains duplicate values")
    return result


def object_array(value: Any, label: str, errors: list[str]) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        errors.append(f"{label} must be an array")
        return []
    result = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            errors.append(f"{label}[{index}] must be an object")
        else:
            result.append(item)
    return result


def duplicates(values: list[Any]) -> list[Any]:
    seen: set[Any] = set()
    duplicate: set[Any] = set()
    for value in values:
        if value in seen:
            duplicate.add(value)
        seen.add(value)
    return sorted(duplicate, key=str)


def valid_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def validate_claims(value: Any, errors: list[str]) -> set[str]:
    items = object_array(value, "claims", errors)
    if not items:
        errors.append("claims must be a non-empty array")
    ids: list[str] = []
    for index, item in enumerate(items):
        label = f"claims[{index}]"
        require_fields(item, CLAIM_FIELDS, label, errors)
        reject_unknown_fields(item, CLAIM_FIELDS, label, errors)
        item_id = validate_id(item.get("id"), f"{label}.id", errors)
        if item_id:
            ids.append(item_id)
        for field in ("claim", "usage"):
            if not nonempty_string(item.get(field)):
                errors.append(f"{label}.{field} is required")
        status = item.get("status")
        if status not in ALLOWED_STATUSES:
            errors.append(f"{label}.status is invalid")
        source_title, source_url = item.get("source_title"), item.get("source_url")
        if not isinstance(source_title, str) or not isinstance(source_url, str):
            errors.append(f"{label}.source_title and source_url must be strings")
        elif status != "pending" and (not source_title.strip() or not valid_http_url(source_url)):
            errors.append(f"{label} requires a source title and HTTP(S) URL unless status is pending")
        if not isinstance(item.get("note"), str):
            errors.append(f"{label}.note must be a string")
    repeated = duplicates(ids)
    if repeated:
        errors.append(f"duplicate claim ids: {', '.join(repeated)}")
    return set(ids)


def validate_fact_checklist(value: Any, claim_ids: set[str], errors: list[str]) -> None:
    items = object_array(value, "fact_checklist", errors)
    if not items:
        errors.append("fact_checklist must be a non-empty array")
    ids: list[str] = []
    for index, item in enumerate(items):
        label = f"fact_checklist[{index}]"
        require_fields(item, FACT_FIELDS, label, errors)
        reject_unknown_fields(item, FACT_FIELDS, label, errors)
        item_id = validate_id(item.get("id"), f"{label}.id", errors)
        if item_id:
            ids.append(item_id)
        if item.get("category") not in ALLOWED_FACT_CATEGORIES:
            errors.append(f"{label}.category is invalid")
        if item.get("status") not in ALLOWED_FACT_STATUSES:
            errors.append(f"{label}.status is invalid")
        if not nonempty_string(item.get("statement")):
            errors.append(f"{label}.statement is required")
        for ref in validate_string_list(item.get("claim_ids"), f"{label}.claim_ids", errors, allow_empty=False):
            if ref not in claim_ids:
                errors.append(f"{label}.claim_ids references unknown id: {ref}")
        if not isinstance(item.get("note"), str):
            errors.append(f"{label}.note must be a string")
    repeated = duplicates(ids)
    if repeated:
        errors.append(f"duplicate fact_checklist ids: {', '.join(repeated)}")


def validate_characters(value: Any, errors: list[str], warnings: list[str]) -> tuple[list[dict[str, Any]], set[str]]:
    items = object_array(value, "characters", errors)
    ids: list[str] = []
    for index, item in enumerate(items):
        label = f"characters[{index}]"
        require_fields(item, CHARACTER_FIELDS, label, errors)
        reject_unknown_fields(item, CHARACTER_FIELDS, label, errors)
        item_id = validate_id(item.get("id"), f"{label}.id", errors)
        if item_id:
            ids.append(item_id)
        for field in ("name", "role", "age_context", "first_scene_id"):
            if not nonempty_string(item.get(field)):
                errors.append(f"{label}.{field} is required")
        anchors = item.get("identity_anchors")
        if not isinstance(anchors, dict):
            errors.append(f"{label}.identity_anchors must be an object")
        else:
            require_fields(anchors, CORE_IDENTITY_ANCHOR_FIELDS, f"{label}.identity_anchors", errors)
            reject_unknown_fields(anchors, IDENTITY_ANCHOR_FIELDS, f"{label}.identity_anchors", errors)
            for field in ("face", "hair_or_headwear", "costume_identity", "body"):
                if not nonempty_string(anchors.get(field)):
                    errors.append(f"{label}.identity_anchors.{field} is required")
            validate_string_list(anchors.get("props"), f"{label}.identity_anchors.props", errors)
            for facial_field in FACIAL_ANCHOR_FIELDS:
                if facial_field in anchors and not nonempty_string(anchors.get(facial_field)):
                    errors.append(f"{label}.identity_anchors.{facial_field} must be a non-empty string when provided")
            missing_facial = [
                facial_field
                for facial_field in FACIAL_ANCHOR_FIELDS
                if not nonempty_string(anchors.get(facial_field))
            ]
            if missing_facial:
                warnings.append(
                    f"{label}.identity_anchors is missing structured facial anchors "
                    f"({', '.join(missing_facial)}); define face shape, eyes/brows, nose/mouth, "
                    "facial hair and skin/marks so the character does not share a generic face"
                )
    repeated = duplicates(ids)
    if repeated:
        errors.append(f"duplicate character ids: {', '.join(repeated)}")
    return items, set(ids)


def normalize_anchor_text(value: Any) -> str:
    return re.sub(r"\s+", "", str(value)).lower() if isinstance(value, str) else ""


def validate_character_distinction(characters: list[dict[str, Any]], errors: list[str]) -> None:
    """Reject two characters whose shared distinction anchors are all identical (look-alikes)."""
    profiles: list[tuple[str, dict[str, str]]] = []
    for index, item in enumerate(characters):
        if not isinstance(item, dict) or not isinstance(item.get("identity_anchors"), dict):
            continue
        cid = str(item.get("id") or f"characters[{index}]")
        anchors = item["identity_anchors"]
        profiles.append((
            cid,
            {
                field: normalize_anchor_text(anchors.get(field))
                for field in DISTINCTION_ANCHOR_FIELDS
                if nonempty_string(anchors.get(field))
            },
        ))
    for left_index in range(len(profiles)):
        left_id, left = profiles[left_index]
        for right_index in range(left_index + 1, len(profiles)):
            right_id, right = profiles[right_index]
            shared = [field for field in DISTINCTION_ANCHOR_FIELDS if field in left and field in right]
            if len(shared) < MIN_SHARED_DISTINCTION_FIELDS:
                continue
            identical = [field for field in shared if left[field] == right[field]]
            if len(identical) == len(shared):
                errors.append(
                    f"characters {left_id} and {right_id} have identical distinction anchors "
                    f"on every shared dimension ({', '.join(shared)}); give them clearly different "
                    "face shape, eyes/brows, nose/mouth, facial hair, skin/marks, body, headwear or costume"
                )


def validate_locations(value: Any, errors: list[str]) -> set[str]:
    items = object_array(value, "locations", errors)
    if not items:
        errors.append("locations must be a non-empty array")
    ids: list[str] = []
    for index, item in enumerate(items):
        label = f"locations[{index}]"
        require_fields(item, LOCATION_FIELDS, label, errors)
        reject_unknown_fields(item, LOCATION_FIELDS, label, errors)
        item_id = validate_id(item.get("id"), f"{label}.id", errors)
        if item_id:
            ids.append(item_id)
        if not nonempty_string(item.get("name")):
            errors.append(f"{label}.name is required")
        validate_string_list(item.get("anchors"), f"{label}.anchors", errors, allow_empty=False)
    repeated = duplicates(ids)
    if repeated:
        errors.append(f"duplicate location ids: {', '.join(repeated)}")
    return set(ids)


def validate_narrator(value: Any, errors: list[str]) -> None:
    if not isinstance(value, dict):
        errors.append("narrator_direction must be an object")
        return
    require_fields(value, NARRATOR_FIELDS, "narrator_direction", errors)
    reject_unknown_fields(value, NARRATOR_FIELDS, "narrator_direction", errors)
    for field in ("tone", "pace", "energy", "emotion_curve", "audition_text"):
        if not nonempty_string(value.get(field)):
            errors.append(f"narrator_direction.{field} is required")
    for index, item in enumerate(object_array(value.get("pronunciation_overrides"), "narrator_direction.pronunciation_overrides", errors)):
        label = f"narrator_direction.pronunciation_overrides[{index}]"
        require_fields(item, PRONUNCIATION_FIELDS, label, errors)
        reject_unknown_fields(item, PRONUNCIATION_FIELDS, label, errors)
        for field in PRONUNCIATION_FIELDS:
            if not nonempty_string(item.get(field)):
                errors.append(f"{label}.{field} is required")


def has_cycle(scenes: list[dict[str, Any]]) -> bool:
    graph = {
        scene.get("id"): [item for item in scene.get("visual_dependencies", []) if isinstance(item, str)]
        for scene in scenes if nonempty_string(scene.get("id"))
    }
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        if any(dependency in graph and visit(dependency) for dependency in graph.get(node, [])):
            return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(visit(node) for node in graph)


def validate_production_notes(value: Any, scenes: list[dict[str, Any]], scene_ids: set[str], errors: list[str], *, require_locked: bool = False) -> None:
    if not isinstance(value, dict):
        errors.append("production_notes must be an object")
        return
    require_fields(value, PRODUCTION_NOTE_FIELDS, "production_notes", errors)
    reject_unknown_fields(value, PRODUCTION_NOTE_FIELDS, "production_notes", errors)
    if not isinstance(value.get("locked_text"), bool):
        errors.append("production_notes.locked_text must be a boolean")
    elif require_locked and value["locked_text"] is not True:
        errors.append("production_notes.locked_text must be true for production")
    validate_string_list(value.get("excluded_elements"), "production_notes.excluded_elements", errors)
    validate_string_list(value.get("open_questions"), "production_notes.open_questions", errors)
    groups = value.get("recommended_parallel_groups")
    if not isinstance(groups, list):
        errors.append("production_notes.recommended_parallel_groups must be an array")
        return
    dependencies = {
        scene.get("id"): set(scene.get("visual_dependencies", []))
        for scene in scenes if nonempty_string(scene.get("id"))
    }
    assigned: list[str] = []
    for index, group in enumerate(groups):
        refs = validate_string_list(group, f"production_notes.recommended_parallel_groups[{index}]", errors, allow_empty=False)
        assigned.extend(refs)
        for scene_id in refs:
            if scene_id not in scene_ids:
                errors.append(f"production_notes.recommended_parallel_groups[{index}] references unknown scene: {scene_id}")
            elif dependencies.get(scene_id, set()) & set(refs):
                errors.append(f"production_notes.recommended_parallel_groups[{index}] contains dependent scene: {scene_id}")
    repeated = duplicates(assigned)
    if repeated:
        errors.append("scenes appear in multiple recommended_parallel_groups: " + ", ".join(repeated))


def validate(data: Any, *, require_locked: bool = False) -> tuple[list[str], list[str], dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    stats: dict[str, Any] = {"scene_count": 0, "shot_count": 0, "spoken_segment_count": 0, "duration_seconds": 0.0}
    if not isinstance(data, dict):
        return ["root must be a JSON object"], warnings, stats
    schema = data.get("schema")
    if schema != SCHEMA:
        return [f"schema must equal {SCHEMA}"], warnings, stats
    require_fields(data, ROOT_FIELDS, "root", errors)
    reject_fields(data, FORBIDDEN_ROOT_FIELDS, "root", errors)
    reject_unknown_fields(data, ROOT_FIELDS, "root", errors)
    for field in ("title", "dynasty", "audience", "historical_note"):
        if not nonempty_string(data.get(field)):
            errors.append(f"{field} is required")
    target_duration = data.get("target_duration_seconds")
    if not isinstance(target_duration, (int, float)) or isinstance(target_duration, bool) or not math.isfinite(target_duration) or target_duration <= 0:
        errors.append("target_duration_seconds must be a positive number")

    claim_ids = validate_claims(data.get("claims"), errors)
    validate_fact_checklist(data.get("fact_checklist"), claim_ids, errors)
    characters, character_ids = validate_characters(data.get("characters"), errors, warnings)
    validate_character_distinction(characters, errors)
    location_ids = validate_locations(data.get("locations"), errors)
    validate_narrator(data.get("narrator_direction"), errors)

    scenes = object_array(data.get("scenes"), "scenes", errors)
    if not scenes:
        errors.append("scenes must be a non-empty array")
    scene_ids_list = [item for scene in scenes if (item := validate_id(scene.get("id"), "scenes[].id", errors))]
    repeated = duplicates(scene_ids_list)
    if repeated:
        errors.append(f"duplicate scene ids: {', '.join(repeated)}")
    scene_ids = set(scene_ids_list)
    validate_production_notes(data.get("production_notes"), scenes, scene_ids, errors, require_locked=require_locked)
    if not require_locked and isinstance(data.get("production_notes"), dict) and data["production_notes"].get("locked_text") is False:
        warnings.append("draft package: structure checked; production requires self-lock (locked_text=true) and --require-locked")
    for index, character in enumerate(characters):
        if character.get("first_scene_id") not in scene_ids:
            errors.append(f"characters[{index}].first_scene_id references unknown scene")

    orders: list[int] = []
    all_shot_ids: list[str] = []
    total_duration = 0.0
    spoken_segment_count = 0
    for scene_index, scene in enumerate(scenes):
        label = f"scenes[{scene_index}]"
        require_fields(scene, SCENE_FIELDS, label, errors)
        reject_fields(scene, FORBIDDEN_SCENE_FIELDS, label, errors)
        reject_unknown_fields(scene, SCENE_FIELDS, label, errors)
        order = scene.get("order")
        if not isinstance(order, int) or isinstance(order, bool):
            errors.append(f"{label}.order must be an integer")
        else:
            orders.append(order)
        for field in ("title", "historical_claim", "visual_group", "shot_intent", "mood", "transition_intent"):
            if not nonempty_string(scene.get(field)):
                errors.append(f"{label}.{field} is required")
        if scene.get("source_status") not in ALLOWED_STATUSES:
            errors.append(f"{label}.source_status is invalid")
        if scene.get("location_id") not in location_ids:
            errors.append(f"{label}.location_id references an unknown location")
        for ref in validate_string_list(scene.get("characters"), f"{label}.characters", errors):
            if ref not in character_ids:
                errors.append(f"{label}.characters references unknown id: {ref}")
        validate_string_list(scene.get("must_show"), f"{label}.must_show", errors, allow_empty=False)
        for ref in validate_string_list(scene.get("claim_ids"), f"{label}.claim_ids", errors, allow_empty=False):
            if ref not in claim_ids:
                errors.append(f"{label}.claim_ids references unknown id: {ref}")
        for ref in validate_string_list(scene.get("visual_dependencies"), f"{label}.visual_dependencies", errors):
            if ref not in scene_ids:
                errors.append(f"{label}.visual_dependencies references unknown id: {ref}")
            if ref == scene.get("id"):
                errors.append(f"{label}.visual_dependencies cannot reference itself")

        shots = object_array(scene.get("shots"), f"{label}.shots", errors)
        if not shots:
            errors.append(f"{label}.shots must be a non-empty array")
        scene_total = 0.0
        for shot_index, shot in enumerate(shots):
            shot_label = f"{label}.shots[{shot_index}]"
            require_fields(shot, SHOT_FIELDS, shot_label, errors)
            reject_unknown_fields(shot, SHOT_FIELDS, shot_label, errors)
            shot_id = validate_id(shot.get("id"), f"{shot_label}.id", errors)
            if shot_id:
                all_shot_ids.append(shot_id)
            for field in ("purpose", "content"):
                if not nonempty_string(shot.get(field)):
                    errors.append(f"{shot_label}.{field} is required")
            narration = shot.get("narration")
            if not isinstance(narration, str):
                errors.append(f"{shot_label}.narration must be a string")
                narration = ""
            has_narration = bool(narration.strip())
            silent_reason = shot.get("silent_reason")
            has_silence = nonempty_string(silent_reason)
            if int(has_narration) + int(has_silence) != 1:
                errors.append(f"{shot_label} must use exactly one of narration or silent_reason")
            if has_narration and silent_reason is not None:
                errors.append(f"{shot_label}.silent_reason must be null for narrated shots")
            spoken_segment_count += int(has_narration)
            duration = shot.get("duration_seconds")
            if not isinstance(duration, (int, float)) or isinstance(duration, bool) or not math.isfinite(duration) or duration <= 0:
                errors.append(f"{shot_label}.duration_seconds must be a positive number")
            else:
                scene_total += float(duration)
                total_duration += float(duration)
                if float(duration) > RECOMMENDED_MAX_SHOT_SECONDS:
                    warnings.append(f"{shot_label}.duration_seconds is {duration}s; recommended maximum is 6s")
            status = shot.get("material_status")
            source = shot.get("reuse_source_id")
            if status not in ALLOWED_MATERIAL_STATUSES:
                errors.append(f"{shot_label}.material_status is invalid")
            elif status == "reuse_existing" and not nonempty_string(source):
                errors.append(f"{shot_label}.reuse_source_id is required for reuse_existing")
            elif status != "reuse_existing" and source is not None:
                errors.append(f"{shot_label}.reuse_source_id must be null unless material_status is reuse_existing")
            if status == "continue_previous" and has_narration:
                errors.append(f"{shot_label}.continue_previous is only allowed for silent bridge shots")
        estimated = scene.get("estimated_duration_seconds")
        if not isinstance(estimated, (int, float)) or isinstance(estimated, bool) or not math.isfinite(estimated) or estimated <= 0:
            errors.append(f"{label}.estimated_duration_seconds must be a positive number")
        elif abs(float(estimated) - scene_total) > DURATION_TOLERANCE:
            errors.append(f"{label}.estimated_duration_seconds ({estimated}s) must equal shot total ({scene_total:g}s)")

    if orders and sorted(orders) != list(range(1, len(scenes) + 1)):
        errors.append("scene order must be continuous from 1")
    repeated = duplicates(all_shot_ids)
    if repeated:
        errors.append(f"duplicate shot ids: {', '.join(repeated)}")
    seen_shots: set[str] = set()
    previous_shot_id: str | None = None
    for scene in sorted(scenes, key=lambda item: item.get("order", 10**9)):
        for shot in scene.get("shots", []):
            if not isinstance(shot, dict) or not nonempty_string(shot.get("id")):
                continue
            shot_id = shot["id"]
            if shot.get("material_status") == "continue_previous" and previous_shot_id is None:
                errors.append(f"{shot_id} cannot continue_previous without a prior shot")
            if shot.get("material_status") == "reuse_existing" and shot.get("reuse_source_id") not in seen_shots:
                errors.append(f"{shot_id}.reuse_source_id must reference an earlier shot")
            seen_shots.add(shot_id)
            previous_shot_id = shot_id
    if has_cycle(scenes):
        errors.append("visual_dependencies contains a cycle")
    if isinstance(target_duration, (int, float)) and not isinstance(target_duration, bool):
        if abs(float(target_duration) - total_duration) > DURATION_TOLERANCE:
            errors.append(f"target_duration_seconds ({target_duration}s) must equal shot total ({total_duration:g}s)")
    if spoken_segment_count == 0:
        errors.append("package must contain at least one spoken segment")

    facial_total = len(characters)
    facial_complete = sum(
        1
        for character in characters
        if isinstance(character, dict)
        and isinstance(character.get("identity_anchors"), dict)
        and all(nonempty_string(character["identity_anchors"].get(field)) for field in FACIAL_ANCHOR_FIELDS)
    )
    stats = {
        "schema": schema,
        "character_count": len(characters),
        "facial_anchor_coverage": round(facial_complete / facial_total, 3) if facial_total else 0.0,
        "location_count": len(location_ids),
        "scene_count": len(scenes),
        "shot_count": len(all_shot_ids),
        "spoken_segment_count": spoken_segment_count,
        "duration_seconds": round(total_duration, 3),
    }
    return errors, warnings, stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate PREPRODUCTION_PACKAGE JSON")
    parser.add_argument("package", nargs="?", type=Path)
    parser.add_argument("--input", dest="input_path", type=Path)
    parser.add_argument("--require-locked", action="store_true", help="Require confirmed locked text for production")
    args = parser.parse_args()
    package = args.input_path or args.package
    if package is None:
        parser.error("provide a package path or --input")
    try:
        data = json.loads(package.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(json.dumps({"valid": False, "errors": ["file not found"], "warnings": []}, ensure_ascii=False, indent=2))
        return 2
    except json.JSONDecodeError as exc:
        print(json.dumps({"valid": False, "errors": [f"invalid JSON: {exc}"], "warnings": []}, ensure_ascii=False, indent=2))
        return 2
    errors, warnings, stats = validate(data, require_locked=args.require_locked)
    print(json.dumps({"valid": not errors, "errors": errors, "warnings": warnings, **stats}, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
