#!/usr/bin/env python3
"""Export API translation text to a file without exposing its body to the Agent."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from prepare_media import save_json
from resolve_translation import resolve_translation
from state_io import read_json


def export(work):
    state = read_json(work / 'translation-state.json', object_only=True)
    if state.get('status') != 'completed':
        raise ValueError('翻译尚未完成')
    records = resolve_translation(read_json(work / 'translation-record.json', object_only=True))
    lines, counts = [], {}
    for section, field in (('segments', 'spoken_text'), ('screen_texts', 'subtitle_text')):
        rows = records.get(section, [])
        counts[section] = len(rows)
        for row in rows:
            text = row.get(field)
            if not isinstance(text, str) or not text.strip():
                raise ValueError('译文正文为空')
            lines.extend([f"[{row['id']}] {row['start']}–{row['end']}s", text, ''])
    if not sum(counts.values()):
        raise ValueError('译稿为空')
    content = '\n'.join(lines).encode('utf-8')
    output = work / 'translation.txt'
    with tempfile.NamedTemporaryFile(dir=work, delete=False) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    temporary_path.replace(output)
    receipt = {'status': 'completed', 'text_file': str(output), **counts,
               'sha256': hashlib.sha256(content).hexdigest()}
    save_json(work / 'translation-export.json', receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work-dir', type=Path, required=True)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        receipt = export(args.work_dir.resolve())
    except (OSError, ValueError, KeyError, TypeError):
        receipt = {'status': 'error', 'code': 'translation_export_failed'}
    print(json.dumps(receipt, ensure_ascii=False))
    return int(receipt['status'] != 'completed')


if __name__ == '__main__':
    raise SystemExit(main())
