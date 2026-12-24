#!/usr/bin/env python3
"""Validate complete API text and reuse speech as default dialogue subtitles."""
import argparse
import json
from pathlib import Path
import re

from prepare_media import save_json


TEXT_FIELDS = ("meaning_text", "spoken_text", "subtitle_text", "tts_text")


def require_resolved_text(value, field):
    if isinstance(value, str) and ("{{" in value or "}}" in value):
        raise ValueError(f"{field} 含未展开或格式无效的术语占位符")
    return value


def term_index(terms):
    if not isinstance(terms, list):
        raise ValueError("terms 须为数组")
    translations = {}
    for entry in terms:
        identity = entry.get("id") if isinstance(entry, dict) else None
        if not isinstance(identity, str) or not re.fullmatch(r"[\w.-]+", identity):
            raise ValueError("terms 条目须有合法的 id")
        if identity in translations:
            raise ValueError(f"术语 ID 重复：{identity}")
        translation = entry.get("translation")
        if not isinstance(translation, str) or not translation.strip():
            raise ValueError(f"术语 {identity} 的 translation 须为非空译名")
        require_resolved_text(translation, f"术语 {identity} 的 translation")
        translations[identity] = translation
    return translations


def resolve_translation(records):
    if not isinstance(records, dict):
        raise ValueError("翻译记录须为 JSON 对象")
    resolved = dict(records)
    for section in ("segments", "screen_texts"):
        if section not in records:
            continue
        rows = records[section]
        if not isinstance(rows, list):
            raise ValueError(f"{section} 须为数组")
        resolved[section] = []
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                raise ValueError(f"{section}[{index}] 须为 JSON 对象")
            label = f"{section}[{index}]"
            result = dict(row)
            for field in TEXT_FIELDS:
                if field in row:
                    result[field] = require_resolved_text(row[field], f"{label}.{field}")
            if section == "segments" and "subtitle_text" not in row and "spoken_text" in result:
                result["subtitle_text"] = result["spoken_text"]
            chunks = row.get("subtitle_chunks")
            if isinstance(chunks, list):
                result["subtitle_chunks"] = [
                    require_resolved_text(chunk, f"{label}.subtitle_chunks[{i}]")
                    for i, chunk in enumerate(chunks)
                ]
            resolved[section].append(result)
    return resolved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--translation", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        records = json.loads(args.translation.read_text(encoding="utf-8"))
        save_json(args.output, resolve_translation(records))
    except (OSError, ValueError) as error:
        parser.exit(2, f"保存完整译文失败：{error}\n")


if __name__ == "__main__":
    main()
