#!/usr/bin/env python3
"""Validate rendered-mask evidence; manual review is tracked separately, never inferred."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from PIL import Image
from generate_overlay_audit import canonical_digest, digest, expected_samples, mask_bbox
from overlay_layout import SUBTITLE_STYLE, card_bbox, intersects


def inspect(props: dict, audit: dict, project: Path) -> dict:
    errors, pending = [], []
    if props.get("schema") != "HISTORY_COMIC_REMOTION_PROPS" or audit.get("schema") != "HISTORY_COMIC_OVERLAY_AUDIT" or audit.get("version") != 2:
        return {"valid": False, "automatic_valid": False, "errors": ["invalid props/audit schema or version"], "manual_pending": []}
    if props.get("composition", {}).get("width") != 1920 or props.get("composition", {}).get("height") != 1080:
        errors.append("composition must be 1920x1080")
    if any(props.get("subtitleStyle", {}).get(k) != v for k, v in SUBTITLE_STYLE.items()):
        errors.append("subtitle style differs from the fixed preset")
    if audit.get("props_sha256") != canonical_digest(props):
        errors.append("audit is stale: props hash differs")
    expected = {s["id"]: s for s in expected_samples(props)}
    shots = {s["id"]: s for s in props["shots"]}
    seen = set()
    for entry in audit.get("entries", []):
        eid = entry.get("id")
        if eid not in expected or eid in seen:
            errors.append(f"unknown/duplicate audit entry: {eid}")
            continue
        seen.add(eid)
        sample = expected[eid]
        if sample["kind"] == "namecard" and entry.get("bbox") != sample.get("bbox"):
            errors.append(f"namecard bbox differs from configured layout: {eid}")
        if any(entry.get(k) != sample[k] for k in ("frame", "text", "kind", "shot_id")):
            errors.append(f"sample metadata differs: {eid}")
        paths = {}
        for label in ("screenshot", "mask"):
            try:
                path = (project/entry[label]).resolve()
                path.relative_to(project.resolve())
                if digest(path) != entry.get(f"{label}_sha256"):
                    raise ValueError("hash differs")
                with Image.open(path) as image:
                    image.load()
                    if image.size != (1920, 1080):
                        raise ValueError("dimensions must be 1920x1080")
                paths[label] = path
            except (OSError, ValueError, KeyError) as exc:
                errors.append(f"invalid {label} {eid}: {exc}")
        if "mask" in paths:
            box = mask_bbox(paths["mask"])
            if sample["kind"] == "narration":
                if not box or entry.get("bbox") != box or entry.get("measurement_source") != "rendered-subtitle-mask":
                    errors.append(f"missing or mismatched rendered subtitle bbox: {eid}")
                else:
                    x,y,w,h = box
                    if x < 120 or x+w > 1800 or not 40 <= 1080-(y+h) <= 180:
                        errors.append(f"subtitle outside safe area: {eid}")
                    if h > 66 or entry.get("line_count") != 1:
                        errors.append(f"subtitle must be a single line: {eid}")
                    for card in shots[sample["shot_id"]].get("namecards", []):
                        if intersects(box, card_bbox(card)):
                            errors.append(f"subtitle overlaps namecard: {eid}")
            elif sample["kind"] == "silent" and box:
                errors.append(f"silent shot has rendered subtitle: {eid}")
        review = entry.get("review", {})
        if review.get("status") == "failed":
            errors.append(f"manual review failed: {eid}")
        elif review.get("status") != "passed" or not all(str(review.get(k, "")).strip() for k in ("reviewer", "checked_at", "notes")):
            pending.append(eid)
    errors += [f"audit missing sample: {x}" for x in sorted(expected.keys()-seen)]
    return {"valid": not errors and not pending, "automatic_valid": not errors, "errors": errors, "manual_pending": pending, "scope": "Mask geometry and evidence binding checked; semantics/occlusion require recorded human review"}


def validate(props: dict, audit: dict, project: Path) -> list[str]:
    result = inspect(props, audit, project)
    return result["errors"] + (["manual visual review is pending"] if result["manual_pending"] else [])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--props", required=True, type=Path)
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--project-dir", type=Path)
    args = parser.parse_args()
    try:
        result = inspect(json.loads(args.props.read_text()), json.loads(args.audit.read_text()), (args.project_dir or args.audit.parent).resolve())
    except (OSError, ValueError, TypeError, KeyError) as exc:
        result = {"valid": False, "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["valid"] else 1

if __name__ == "__main__":
    sys.exit(main())
