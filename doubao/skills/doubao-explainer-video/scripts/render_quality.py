"""Project-level pixel-quality policy. No renderer, package probe or image decoding."""
import json
from pathlib import Path

def validate_profile(value=None):
    value = {"mode": "final"} if value is None else value
    if not isinstance(value, dict) or set(value) - {"mode", "reason"}:
        raise ValueError("INVALID_RENDER_PROFILE: expected mode and optional reason")
    mode = value.get("mode")
    if mode not in {"final", "preview", "custom"}:
        raise ValueError("INVALID_RENDER_PROFILE: mode must be final, preview or custom")
    reason = value.get("reason")
    if reason is not None and (not isinstance(reason, str) or not reason.strip()):
        raise ValueError("INVALID_RENDER_PROFILE: reason must be nonempty text")
    if mode == "custom" and not reason:
        raise ValueError("CUSTOM_RESOLUTION_REASON_REQUIRED: record the user's explicit size request")
    return {"mode": mode, **({"reason": reason.strip()} if reason else {})}

def read_profile(root):
    path = Path(root) / "render-profile.json"
    return validate_profile(json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None)

def check_quality(video, profile=None):
    profile = validate_profile(profile)
    width, height = video.get("width"), video.get("height")
    if any(type(v) is not int or v <= 0 for v in (width, height)):
        raise ValueError("INVALID_RESOLUTION: positive integer width and height required")
    if profile["mode"] == "final" and min(width, height) < 1080:
        raise ValueError(f"FINAL_RESOLUTION_TOO_LOW: {width}x{height}; render natively with a short edge >=1080. Use preview only for internal checks, or custom with the user's explicit size request.")
    return {"renderProfile": profile, "width": width, "height": height,
            "minimumShortEdge": 1080 if profile["mode"] == "final" else None,
            "resolutionReady": profile["mode"] != "preview"}
