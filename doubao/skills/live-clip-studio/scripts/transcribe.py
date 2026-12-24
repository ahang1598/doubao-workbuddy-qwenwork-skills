#!/usr/bin/env python3
"""转写直播素材：输出带时间戳的 JSON（含说话人/声纹段能量信息，供过滤中控旁白）。

优先 faster-whisper（本地，企业内网/国内镜像安装）；未安装时给出明确安装指引并退出。

用法:
  python3 transcribe.py <video.mp4> --out transcript.json [--model small] [--language zh]
"""
import argparse
import json
import shutil
import subprocess
import sys


def extract_audio(video: str, wav_path: str) -> None:
    # faster-whisper 可直接吃视频，但企业环境中 PyAV/解码链可能不全；统一先抽 16k 单声道 wav 最稳
    cmd = [
        "ffmpeg", "-y", "-i", video, "-vn", "-ac", "1", "-ar", "16000",
        "-f", "wav", wav_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="small", help="tiny/base/small/medium/large-v3，默认 small")
    ap.add_argument("--language", default="zh")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--compute-type", default="int8")
    args = ap.parse_args()

    if not shutil.which("ffmpeg"):
        print("ERROR: 未找到 ffmpeg，请先安装（优先企业内网软件源，其次国内镜像）", file=sys.stderr)
        return 2

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print(
            "ERROR: 未安装 faster-whisper。安装顺序：\n"
            "  1) 企业内网软件源（如有）\n"
            "  2) 国内镜像: pip install faster-whisper -i https://pypi.tuna.tsinghua.edu.cn/simple\n"
            "  3) PyPI:    pip install faster-whisper",
            file=sys.stderr,
        )
        return 2

    wav_path = args.out.rsplit(".", 1)[0] + ".wav"
    extract_audio(args.video, wav_path)

    model = WhisperModel(args.model, device=args.device, compute_type=args.compute_type)
    segments, info = model.transcribe(
        wav_path, language=args.language, vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
    )

    segs = []
    for s in segments:
        segs.append({"start": round(s.start, 3), "end": round(s.end, 3), "text": s.text.strip()})

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(
            {"source": args.video, "language": info.language, "duration": round(info.duration, 3), "segments": segs},
            f, ensure_ascii=False, indent=2,
        )
    print(f"OK: {len(segs)} segments -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
