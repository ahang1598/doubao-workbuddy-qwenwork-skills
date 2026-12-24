import json
from dataclasses import dataclass
from typing import Optional, Sequence

from sound_workflow_case import (
    JsonObject,
    SourceLine,
    compact,
    context_texts,
    role_references,
    text_prompt,
)


@dataclass(frozen=True)
class RequestBatch:
    kind: str
    endpoint: str
    payload: JsonObject

    def as_dry_run(self) -> JsonObject:
        return {
            "kind": self.kind,
            "endpoint": self.endpoint,
            "payload": self.payload,
        }


def avg_tts_audio_config(audio: Optional[JsonObject]) -> JsonObject:
    return build_audio_config(audio, format_key="audio_format", pitch_key="pitch")


def synthesis_audio_config(audio: Optional[JsonObject]) -> JsonObject:
    return build_audio_config(
        audio,
        format_key="format",
        pitch_key="pitch_rate",
        include_enable_subtitle=True,
    )


def build_audio_config(
    audio: Optional[JsonObject],
    *,
    format_key: str,
    pitch_key: str,
    include_enable_subtitle: bool = False,
) -> JsonObject:
    audio = audio or {}
    config = {
        format_key: audio.get("format", "mp3"),
        "sample_rate": int(audio.get("sample_rate", 24000)),
        "speech_rate": audio.get("speech_rate"),
        pitch_key: audio.get("pitch"),
    }
    if include_enable_subtitle:
        config["enable_subtitle"] = audio.get("enable_subtitle")
    return compact(config)


class PayloadBuilder:
    def tts(self, plan: JsonObject, source_lines: Sequence[SourceLine]) -> JsonObject:
        speaker = str(source_lines[0].role["voice_id"]).strip()
        return compact({
            "texts": [item.line["text"] for item in source_lines],
            "speaker": speaker,
            "context_texts_by_item": [context_texts(item.role, item.line) or [] for item in source_lines],
            **avg_tts_audio_config(plan.get("audio")),
        })

    def synthesis(self, plan: JsonObject, source_lines: Sequence[SourceLine]) -> JsonObject:
        return {
            "items": [
                {
                    "item_id": item.item_id,
                    "request": {
                        "text_prompt": text_prompt(item.role, item.line),
                        "references": role_references(item.role),
                    },
                }
                for item in source_lines
            ],
        }


class AssetNormalizer:
    def tts(self, source_lines: Sequence[SourceLine], response: JsonObject) -> list[JsonObject]:
        items = self._match_items(source_lines, response)
        return [
            self._tts_asset(source, item)
            for source, item in zip(source_lines, items)
        ]

    def synthesis(self, source_lines: Sequence[SourceLine], response: JsonObject) -> list[JsonObject]:
        items = self._match_items(source_lines, response)
        return [
            self._synthesis_asset(source, item)
            for source, item in zip(source_lines, items)
        ]

    def _match_items(
        self,
        source_lines: Sequence[SourceLine],
        response: JsonObject,
    ) -> list[JsonObject]:
        items = response.get("items") or []
        normalized_items = [item if isinstance(item, dict) else {} for item in items]
        items_by_id: dict[str, JsonObject] = {}

        for item in normalized_items:
            item_id = item.get("item_id")
            if item_id in (None, ""):
                continue
            key = str(item_id)
            if key in items_by_id:
                raise RuntimeError(f"response contains duplicate item_id '{key}'")
            items_by_id[key] = item

        if items_by_id:
            return [items_by_id.get(str(source.item_id), {}) for source in source_lines]

        return [
            normalized_items[index] if index < len(normalized_items) else {}
            for index in range(len(source_lines))
        ]

    def _tts_asset(self, source: SourceLine, item: JsonObject) -> JsonObject:
        return {
            "source_index": source.source_index,
            "role_id": source.role.get("role_id"),
            "role_name": source.role.get("name"),
            "line_id": source.line.get("line_id"),
            "item_id": source.item_id,
            "mode": "text_to_speech",
            "voice_id": source.role.get("voice_id"),
            "text": source.line["text"],
            "audio_url": item.get("audio_url", ""),
            "status_code": item.get("status_code"),
            "status_text": item.get("status_text", ""),
        }

    def _synthesis_asset(self, source: SourceLine, item: JsonObject) -> JsonObject:
        return {
            "source_index": source.source_index,
            "role_id": source.role.get("role_id"),
            "role_name": source.role.get("name"),
            "line_id": source.line.get("line_id"),
            "item_id": source.item_id,
            "mode": "voice_synthesis",
            "references": role_references(source.role),
            "text": source.line["text"],
            "text_prompt": text_prompt(source.role, source.line),
            "audio_url": item.get("audio_url", ""),
            "subtitle_json": item.get("subtitle_json", ""),
            "status_code": item.get("status_code"),
            "status_text": item.get("status_text", ""),
            "request_id": item.get("request_id", ""),
            "log_id": item.get("log_id", ""),
        }


def tts_group_key(source: SourceLine) -> str:
    return str(source.role.get("voice_id") or "").strip()


def synthesis_group_key(source: SourceLine) -> str:
    return json.dumps(role_references(source.role), ensure_ascii=False, sort_keys=True)
