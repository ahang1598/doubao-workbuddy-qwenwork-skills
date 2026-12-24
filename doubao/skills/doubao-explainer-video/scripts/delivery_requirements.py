"""Task requirements, independent of whichever assets happen to exist."""
import json
from pathlib import Path


class DeliveryError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise DeliveryError(message)


def normalize_requirements(data):
    require(isinstance(data, dict) and set(data) <= {
        "schemaVersion", "purpose", "audio", "captions", "reason"
    }, "INVALID_DELIVERY_REQUIREMENTS: unsupported fields")
    require(type(data.get("schemaVersion")) is int and data["schemaVersion"] == 1,
            "INVALID_DELIVERY_REQUIREMENTS: schemaVersion must be 1")
    purpose = data.get("purpose")
    require(purpose in ("explanation", "showcase"),
            "INVALID_DELIVERY_REQUIREMENTS: purpose must be explanation or showcase")
    default_audio = "narration" if purpose == "explanation" else "music"
    audio = data.get("audio", default_audio)
    require(audio in ("narration", "music", "silent"), "INVALID_DELIVERY_REQUIREMENTS: invalid audio")
    captions = data.get("captions", audio == "narration")
    require(type(captions) is bool, "INVALID_DELIVERY_REQUIREMENTS: captions must be boolean")
    reason = data.get("reason")
    if "reason" in data:
        require(isinstance(reason, str) and bool(reason.strip()),
                "INVALID_DELIVERY_REQUIREMENTS: reason must be nonempty text")
    if audio != default_audio or audio == "silent" or (audio == "narration" and not captions):
        require(isinstance(reason, str) and bool(reason.strip()),
                "DELIVERY_EXCEPTION_REASON_REQUIRED: record the user's explicit sound or caption choice")
    return {"schemaVersion": 1, "purpose": purpose, "audio": audio, "captions": captions,
            **({"reason": reason} if reason is not None else {})}


def read_requirements(base):
    file = Path(base) / "delivery-requirements.json"
    require(file.is_file(), "DELIVERY_REQUIREMENTS_MISSING: create delivery-requirements.json from the task, not from available assets")
    try:
        return normalize_requirements(json.loads(file.read_text(encoding="utf-8")))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise DeliveryError("INVALID_DELIVERY_REQUIREMENTS: cannot read delivery-requirements.json") from error


def check_plan(requirements, audio, captions_enabled, caption_events):
    requirements = normalize_requirements(requirements)
    narration = [item for item in audio if item.get("role") == "narration"]
    music = [item for item in audio if item.get("role") == "music"]
    mode = requirements["audio"]
    if mode == "narration":
        require(bool(narration), "DELIVERY_NARRATION_REQUIRED: generate and connect the current narration before final rendering")
        require(all(item.get("volume", 1) > 0 for item in narration),
                "DELIVERY_NARRATION_MUTED: narration volume must be positive")
    elif mode == "music":
        require(any(item.get("volume", 1) > 0 for item in music),
                "DELIVERY_MUSIC_REQUIRED: connect the required music before final rendering")
        require(not narration, "DELIVERY_AUDIO_MISMATCH: music-only task contains narration")
    else:
        require(not audio, "DELIVERY_AUDIO_MISMATCH: explicitly silent task contains audio")
    require(bool(captions_enabled) == requirements["captions"],
            "DELIVERY_CAPTIONS_REQUIRED" if requirements["captions"] else "DELIVERY_CAPTIONS_DISABLED: honor the recorded caption choice")
    if requirements["captions"]:
        require(bool(caption_events), "DELIVERY_CAPTIONS_REQUIRED: required captions must enter the render timeline")
    return {"requirements": requirements, "narrationTracks": len(narration),
            "musicTracks": len(music), "captionEvents": len(caption_events)}


def check_output(requirements, audio, captions_enabled, caption_events, actual, audio_master):
    checks = check_plan(requirements, audio, captions_enabled, caption_events)
    expected = 0 if checks["requirements"]["audio"] == "silent" else 1
    require(type(actual.get("audioStreams")) is int and actual["audioStreams"] == expected,
            "DELIVERY_AUDIO_STREAM_MISSING: encoded audio does not match the task requirements")
    if expected:
        require(isinstance(audio_master, dict) and audio_master.get("verified") is True,
                "DELIVERY_AUDIO_UNVERIFIED: encoded sound must pass loudness measurement")
    return {**checks, "passed": True, "audioStreams": actual["audioStreams"],
            "captionRendering": "burned-in" if checks["requirements"]["captions"] else "disabled",
            "listeningVerified": False}
