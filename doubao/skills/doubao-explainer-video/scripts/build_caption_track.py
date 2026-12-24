#!/usr/bin/env python3
"""Join finalized sentence PCM WAVs and derive captions from the same sample clock.

No TTS, ASR, silence detection, or forced alignment is performed. The caller
must supply one complete, verified sentence per audio file.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import tempfile
import wave

from captions import prepare


def require(condition, message):
    if not condition:
        raise ValueError(message)


def gap_frames(seconds, sample_rate):
    require(type(seconds) in (int, float) and math.isfinite(seconds) and 0 <= seconds <= 30,
            "INVALID_SENTENCE_GAP: choose a finite pause from 0 to 30 seconds")
    return int(math.floor(seconds * sample_rate + 0.5))


def read_sentence(file):
    try:
        with wave.open(str(file), "rb") as audio:
            fmt = (audio.getnchannels(), audio.getsampwidth(), audio.getframerate())
            frames = audio.getnframes()
            data = audio.readframes(frames)
            require(audio.getcomptype() == "NONE" and frames > 0
                    and fmt[0] > 0 and fmt[1] in (1, 2, 3, 4) and fmt[2] > 0
                    and len(data) == frames * fmt[0] * fmt[1],
                    "INVALID_SENTENCE_AUDIO: supply a complete nonempty PCM WAV")
            return fmt, frames, data
    except (wave.Error, EOFError) as error:
        raise ValueError("INVALID_SENTENCE_AUDIO: normalize the finalized audio to PCM WAV first") from error


def build(manifest_file, output_dir, default_gap=0.25):
    manifest_file, output_dir = Path(manifest_file).resolve(), Path(output_dir).resolve()
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    require(isinstance(manifest, dict) and set(manifest) <= {"sentences", "initialSilenceSec"},
            "INVALID_SENTENCE_MANIFEST: use sentences and optional initialSilenceSec")
    sentences = manifest.get("sentences")
    require(isinstance(sentences, list) and 0 < len(sentences) <= 512,
            "INVALID_SENTENCE_MANIFEST: provide a nonempty sentence list (up to 512)")
    artifacts = ("narration.wav", "captions.json", "narration.json", "subtitle-timing.json")
    require(not any((output_dir / name).exists() for name in artifacts),
            "CAPTION_OUTPUT_EXISTS: choose a fresh output directory for this audio version")
    clips, events, evidence, source_text = [], [], [], []
    expected_format = None
    cursor = 0
    for index, item in enumerate(sentences):
        require(isinstance(item, dict) and set(item) <= {"text", "file", "pauseAfterSec"}
                and {"text", "file"} <= set(item),
                "INVALID_SENTENCE_MANIFEST: sentence fields are text, file, optional pauseAfterSec")
        require(isinstance(item["file"], str) and bool(item["file"]),
                "INVALID_SENTENCE_MANIFEST: sentence file must be a local path")
        file = (manifest_file.parent / item["file"]).resolve()
        fmt, frames, data = read_sentence(file)
        if expected_format is None:
            expected_format = fmt
            cursor = gap_frames(manifest.get("initialSilenceSec", 0), fmt[2])
            clips.append((None, cursor))
        require(fmt == expected_format,
                "SENTENCE_FORMAT_MISMATCH: normalize all sentences to the same PCM sample rate, channels and bit depth")
        # The short-track validator checks readable text without inventing
        # internal speech boundaries. Whitespace normalization is display-only.
        caption = prepare(item["text"], frames / fmt[2])[0]
        start, end = cursor, cursor + frames
        events.append({"text": caption["text"], "startSec": start / fmt[2],
                       "endSec": end / fmt[2], "timingSource": "sentence-audio"})
        source_text.append(item["text"])
        evidence.append({"sentence": index + 1, "file": str(file),
                         "audioSha256": hashlib.sha256(file.read_bytes()).hexdigest(),
                         "textSha256": hashlib.sha256(item["text"].encode("utf-8")).hexdigest(),
                         "startSample": start, "endSample": end, "sampleFrames": frames})
        clips.append((data, frames))
        # Default pause is between sentences, never an implicit tail extension.
        pause = item.get("pauseAfterSec", default_gap if index + 1 < len(sentences) else 0)
        pause_frames = gap_frames(pause, fmt[2])
        clips.append((None, pause_frames))
        cursor = end + pause_frames
    channels, sample_bytes, sample_rate = expected_format
    text = "".join(source_text)
    events = prepare(text, cursor / sample_rate, events)
    output_dir.mkdir(parents=True, exist_ok=True)
    # Stage the complete set; a failed build must not look like usable timing.
    with tempfile.TemporaryDirectory(prefix=".caption-build-", dir=output_dir) as temp:
        staging = Path(temp)
        with wave.open(str(staging / "narration.wav"), "wb") as audio:
            audio.setnchannels(channels)
            audio.setsampwidth(sample_bytes)
            audio.setframerate(sample_rate)
            # Unsigned 8-bit PCM silence is midpoint, not zero.
            silent_sample = (b"\x80" if sample_bytes == 1 else b"\0" * sample_bytes) * channels
            for data, frames in clips:
                audio.writeframesraw(data if data is not None else silent_sample * frames)
        audio_hash = hashlib.sha256((staging / "narration.wav").read_bytes()).hexdigest()
        narration = {"text": text, "audioFile": "narration.wav", "captions": events}
        receipt = {"schemaVersion": 1, "method": "sentence-audio-sample-clock",
                   "sampleRate": sample_rate, "sampleFrames": cursor,
                   "durationSec": cursor / sample_rate, "audioSha256": audio_hash,
                   "speechContentVerified": False, "speechOnsetsDetected": False,
                   "sentences": evidence}
        for name, data in (("captions.json", events), ("narration.json", narration), ("subtitle-timing.json", receipt)):
            (staging / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for name in artifacts:
            (staging / name).replace(output_dir / name)
    return {"status": "built", "outputDir": str(output_dir), "sentences": len(events),
            "durationSec": cursor / sample_rate, "speechContentVerified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--gap-sec", type=float, default=0.25,
                        help="Pause between complete sentences; default 0.25 seconds")
    args = parser.parse_args()
    try:
        print(json.dumps(build(args.manifest, args.output_dir, args.gap_sec), ensure_ascii=False))
    except (ValueError, OSError, TypeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
