#!/usr/bin/env python3
"""Split reviewed OCR candidates into ASR matches and visual review."""
import argparse
import json
from pathlib import Path

from erase_plan import box, number
from prepare_media import save_json


def subtitles(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("status") != "completed":
        raise ValueError(f"{path.name} 须为已完成的识别结果")
    rows = data.get("subtitles")
    if not isinstance(rows, list):
        raise ValueError(f"{path.name} 须包含 subtitles 数组")
    return rows


def interval(row):
    start, end = number(row["start_time"]), number(row["end_time"])
    if not 0 <= start <= end:
        raise ValueError("识别结果的起止时段无效")
    return start, end


def route(ocr, asr, alignment):
    if not isinstance(alignment, list):
        raise ValueError("asr-ocr-alignment.json 须为数组")

    matches = {}
    for row in alignment:
        idx, refs = row["ocr_index"], row["asr_indices"]
        if type(idx) is not int or not 0 <= idx < len(ocr) or idx in matches:
            raise ValueError("ocr_index 无效或重复，应使用原始 OCR 数组下标")
        if not isinstance(refs, list) or any(type(i) is not int or not 0 <= i < len(asr) for i in refs):
            raise ValueError(f"OCR {idx} 的 asr_indices 须为有效的 ASR 下标数组")
        if len(refs) != len(set(refs)):
            raise ValueError(f"OCR {idx} 的 asr_indices 重复")
        matches[idx] = refs

    missing = sorted(set(range(len(ocr))) - matches.keys())
    if missing:
        raise ValueError(f"缺少 OCR 对齐记录：{missing}")

    direct, pending = [], []
    for idx, row in enumerate(ocr):
        start, end = interval(row)
        loc = row["text_location"]
        bbox = box([loc[k] for k in ("top_left_x", "top_left_y", "bottom_right_x", "bottom_right_y")])
        text = row["subtitle_text"]
        if not isinstance(text, str):
            raise ValueError(f"OCR {idx} 的 subtitle_text 须为字符串")
        ident = f"ocr-{idx}"
        refs = matches[idx]
        if refs:
            for ref in refs:
                interval(asr[ref])
            direct.append({"id": ident, "text": text, "start": start, "end": end,
                           "ocr_bbox": bbox, "bbox": bbox, "asr_indices": refs,
                           "reason": "Agent 已确认对应待替换的口播或对白"})
        else:
            pending.append([ident, text, start, end, bbox])
    return {"asr_erase": direct, "router_candidates": pending}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path, required=True)
    work = parser.parse_args().work_dir
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    output = work / "ocr-routing.json"
    try:
        result = route(
            subtitles(work / "ocr-result.json"),
            subtitles(work / "asr-result.json"),
            json.loads((work / "asr-ocr-alignment.json").read_text(encoding="utf-8")),
        )
        save_json(output, result)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"OCR 分流失败：{error}\n")
    print(json.dumps({"output": str(output),
                      "asr_erase": len(result["asr_erase"]),
                      "router_candidates": len(result["router_candidates"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
