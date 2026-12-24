#!/usr/bin/env python3
"""Record source metadata and prepare audio assets."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import urlsplit


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def save_json(path, data):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        temp = f.name
    os.replace(temp, path)


def media_url(url):
    parsed = urlsplit(url)
    if (parsed.scheme not in ("http", "https") or not parsed.hostname
            or parsed.username or parsed.password):
        raise ValueError("必须提供不含登录凭据的 HTTP(S) 媒体地址")
    return url


def probe_metadata(source, remote=False, timeout=30):
    options = ["-rw_timeout", "10000000"] if remote else []
    try:
        result = subprocess.run([
            "ffprobe", "-v", "error", *options, "-show_format", "-show_streams",
            "-of", "json", source,
        ], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        raise ValueError("探测源片超时，请核对原素材后续跑") from error
    if result.returncode:
        raise ValueError("无法探测源片，请检查文件或 URL 是否可读")
    info = json.loads(result.stdout)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    if video is None:
        raise ValueError("源片必须包含视频流")
    duration = float(video.get("duration") or info["format"]["duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("源片视频时长无效")
    return {
        "duration": duration,
        "format": info.get("format", {}),
        "has_audio": audio is not None,
        "video": {
            **{k: video[k] for k in ("codec_name", "pix_fmt", "time_base", "nb_frames", "sample_aspect_ratio", "color_space", "color_transfer", "color_primaries") if k in video},
            **{k: video[k] for k in ("width", "height", "avg_frame_rate", "r_frame_rate")},
            "duration": float(video.get("duration", duration)),
        },
        "audio": {k: audio[k] for k in ("sample_rate", "channels", "codec_name") if k in audio} if audio else None,
    }


def source_asset(source, public_url=None):
    remote = source.startswith(("http://", "https://"))
    if remote:
        if public_url is not None:
            raise ValueError("源片已是 HTTP(S) URL，无需另传 --source-url")
        return {"url": media_url(source)}

    path = Path(source).resolve(strict=True)
    asset = {"path": str(path), "sha256": digest(path)}
    if public_url is not None:
        asset["url"] = media_url(public_url)
    return asset


def probe_asset(asset, output, timeout=30):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    manifest = output / "media.json"
    if manifest.exists():
        previous = json.loads(manifest.read_text())
        if previous.get("schema_version") == 1 and previous.get("source") == asset:
            return manifest, True

    source = asset.get("path") or asset["url"]
    save_json(manifest, {"schema_version": 1, "source": asset,
                         **probe_metadata(source, "path" not in asset, timeout=timeout)})
    return manifest, False


def probe_source(source, output, public_url=None):
    return probe_asset(source_asset(source, public_url), output)


def prepare(source, output):
    source, output = source.resolve(strict=True), output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    manifest = output / "media.json"
    source_hash = digest(source)
    previous = {}
    if manifest.exists():
        previous = json.loads(manifest.read_text())
        previous_source = previous.get("source", {})
        if (previous.get("schema_version") == 1
                and previous_source.get("sha256") == source_hash
                and previous_source.get("path") == str(source)
                and all(asset.get("path") and Path(asset["path"]).is_file()
                        and digest(asset["path"]) == asset.get("sha256")
                        for asset in (previous.get("mix", {}), previous.get("asr", {})))):
            return manifest, True
    metadata = probe_metadata(str(source))
    if not metadata["has_audio"]:
        raise ValueError("源片没有音轨，退出视频翻译")
    with tempfile.TemporaryDirectory(dir=output) as temporary:
        temporary = Path(temporary)
        mix, asr = temporary / "full-mix.wav", temporary / "asr.wav"
        subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
            "-i", str(source),
            "-map", "0:a:0", "-vn", "-c:a", "pcm_f32le", str(mix),
            "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "16000",
            "-c:a", "pcm_s16le", str(asr),
        ], check=True)
        data = {
            "schema_version": 1,
            "source": {"path": str(source), "sha256": source_hash},
            **metadata,
        }
        if previous.get("source", {}).get("sha256") == source_hash and previous["source"].get("url"):
            data["source"]["url"] = previous["source"]["url"]
        for key, path in (("mix", mix), ("asr", asr)):
            target = output / path.name
            data[key] = {"path": str(target), "sha256": digest(path)}
            if (previous.get(key, {}).get("sha256") == data[key]["sha256"]
                    and previous[key].get("url")):
                data[key]["url"] = previous[key]["url"]
            os.replace(path, target)
        save_json(manifest, data)
    return manifest, False


def register_url(manifest, asset, url):
    url = media_url(url)
    data = json.loads(manifest.read_text())
    local = data.get(asset, {})
    if not local.get("path") or digest(local["path"]) != local.get("sha256"):
        raise ValueError("本地素材已变化，请先重新准备素材")
    if asset == "source" and local.get("url") != url and data.get("mix", {}).get("task_id"):
        data.pop("mix")
    local["url"] = url
    save_json(manifest, data)


def register_extraction(manifest, task_id, result_path):
    data = json.loads(manifest.read_text())
    result = json.loads(result_path.read_text())
    if (not data["source"].get("url") or not task_id.strip()
            or result.get("task_id") != task_id or result.get("status") != "completed"
            or (result.get("task_type") or "extract-audio") != "extract-audio"
            or not isinstance(result.get("audio_url"), str)):
        raise ValueError("需要已记录的原片 URL 和对应提音任务的成功结果")
    data["mix"] = {"task_id": task_id, "url": media_url(result["audio_url"])}
    save_json(manifest, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("prepare")
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p = commands.add_parser("probe")
    p.add_argument("source")
    p.add_argument("output", type=Path)
    p.add_argument("--source-url")
    p = commands.add_parser("register-url")
    p.add_argument("manifest", type=Path)
    p.add_argument("asset", choices=("source", "mix", "asr"))
    p.add_argument("url")
    p = commands.add_parser("register-extraction")
    p.add_argument("manifest", type=Path)
    p.add_argument("task_id")
    p.add_argument("result", type=Path)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__, args.command)
    if args.command == "prepare":
        manifest, reused = prepare(args.source, args.output)
        print(json.dumps({"manifest": str(manifest), "reused": reused}))
    elif args.command == "probe":
        manifest, reused = probe_source(args.source, args.output, args.source_url)
        print(json.dumps({"manifest": str(manifest), "reused": reused}))
    elif args.command == "register-url":
        register_url(args.manifest, args.asset, args.url)
        print(json.dumps({"registered": args.asset}))
    else:
        register_extraction(args.manifest, args.task_id, args.result)
        print(json.dumps({"registered": "mix"}))


if __name__ == "__main__":
    main()
