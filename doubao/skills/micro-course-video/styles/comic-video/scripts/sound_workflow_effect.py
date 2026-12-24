import argparse
from typing import Any, Callable, Protocol

from sound_workflow_case import JsonObject, compact


FORMATS = ("wav", "mp3", "pcm", "ogg_opus")
SAMPLE_RATES = (8000, 16000, 24000, 32000, 44100, 48000)


class SoundWorkflowClientLike(Protocol):
    def post(self, stage: str, url: str, payload: JsonObject) -> JsonObject:
        ...


class SoundEffectWorkflow:
    def __init__(self, client: SoundWorkflowClientLike, endpoint: str) -> None:
        self.client = client
        self.endpoint = endpoint

    def generate(self, args: argparse.Namespace) -> JsonObject:
        prompt = args.prompt.strip()
        if not prompt:
            raise ValueError("sound-effect needs a non-empty --prompt")
        if len(prompt) > 3000:
            raise ValueError(
                "sound-effect --prompt must contain at most 3000 Unicode characters"
            )

        audio_config = compact({
            "format": args.format,
            "sample_rate": args.sample_rate,
            "speech_rate": args.speech_rate,
            "loudness_rate": args.loudness_rate,
            "pitch_rate": args.pitch_rate,
            "enable_subtitle": True if args.enable_subtitle else None,
        })
        payload = compact({
            "text_prompt": prompt,
            "audio_config": audio_config,
        })

        if args.dry_run:
            return {"endpoint": self.endpoint, "payload": payload, "env": args.env}

        result = self.client.post("generate sound effect", self.endpoint, payload)
        base_resp = result.get("BaseResp")
        status_code = base_resp.get("StatusCode") if isinstance(base_resp, dict) else None
        status_message = base_resp.get("StatusMessage") if isinstance(base_resp, dict) else None
        if isinstance(base_resp, dict) and status_code != 0:
            raise RuntimeError(
                f"sound effect generation failed: {status_message or 'invalid BaseResp'}"
            )
        if not str(result.get("audio_url") or "").strip():
            raise RuntimeError("sound effect generation returned an empty audio_url")
        return result


def bounded_int(minimum: int, maximum: int) -> Callable[[str], int]:
    def parse(value: str) -> int:
        parsed = int(value)
        if not minimum <= parsed <= maximum:
            raise argparse.ArgumentTypeError(f"must be between {minimum} and {maximum}")
        return parsed

    return parse


def add_sound_effect_subparser(
    subparsers: Any,
    add_common_args: Callable[[argparse.ArgumentParser], None],
    handler: Callable[[argparse.Namespace], None],
) -> None:
    parser = subparsers.add_parser(
        "sound-effect",
        help="Generate a sound effect from a text prompt",
        description="Generate one sound effect synchronously from a text prompt",
    )
    parser.add_argument(
        "--prompt",
        required=True,
        help="Sound effect description (1-3000 Unicode characters)",
    )
    parser.add_argument("--format", choices=FORMATS, help="Output format; server default: mp3")
    parser.add_argument(
        "--sample-rate",
        type=int,
        choices=SAMPLE_RATES,
        help="Output sample rate; server default: 24000",
    )
    parser.add_argument(
        "--speech-rate",
        type=bounded_int(-50, 100),
        help="Speech rate adjustment from -50 to 100",
    )
    parser.add_argument(
        "--loudness-rate",
        type=bounded_int(-50, 100),
        help="Loudness adjustment from -50 to 100",
    )
    parser.add_argument(
        "--pitch-rate",
        type=bounded_int(-12, 12),
        help="Pitch adjustment from -12 to 12",
    )
    parser.add_argument(
        "--enable-subtitle",
        action="store_true",
        help="Request subtitle JSON from upstream",
    )
    add_common_args(parser)
    parser.set_defaults(func=handler)
