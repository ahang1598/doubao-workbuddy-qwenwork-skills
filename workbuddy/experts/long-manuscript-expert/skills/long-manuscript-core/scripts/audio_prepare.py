"""Prepare a local PCM WAV for a selected AIFF recording before requesting transcription."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import struct
import tempfile
import wave


def file_hash(path):
    with path.open("rb") as stream:
        digest = sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
        return digest.hexdigest()


def pcm_layout(stream):
    header = stream.read(12)
    if len(header) != 12 or header[:4] != b"FORM" or header[8:] not in (b"AIFF", b"AIFC"):
        raise ValueError("请选择 AIFF 或 AIFC 格式的 PCM 录音。")
    end = 8 + int.from_bytes(header[4:8], "big")
    if end > os.fstat(stream.fileno()).st_size:
        raise ValueError("录音数据不完整。")
    common = sound = None
    while stream.tell() + 8 <= end:
        kind, size = struct.unpack(">4sI", stream.read(8))
        start = stream.tell()
        if start + size > end:
            raise ValueError("录音分块超出文件边界。")
        if kind == b"COMM":
            n = 22 if header[8:] == b"AIFC" else 18
            if size < n or common is not None:
                raise ValueError("录音缺少唯一的采样格式。")
            raw = stream.read(n)
            channels, frames, bits, exp, mantissa = struct.unpack(">HIHHQ", raw[:18])
            codec = raw[18:] or b"NONE"
            if codec not in (b"NONE", b"twos", b"sowt") or bits not in (8, 16, 24, 32):
                raise ValueError("当前只支持无压缩的 8、16、24、32 位 PCM 录音。")
            if not channels or not frames or not 16383 <= exp <= 16415:
                raise ValueError("录音帧数、声道数或采样率无效。")
            rate = math.ldexp(mantissa, exp - 16383 - 63)
            if not 1 <= rate <= 768000 or not rate.is_integer():
                raise ValueError("当前录音采样率无法无损写入 WAV。")
            common = channels, frames, bits // 8, int(rate), codec
        elif kind == b"SSND":
            if sound is not None or size < 8:
                raise ValueError("录音数据块缺失或重复。")
            offset, _ = struct.unpack(">II", stream.read(8))
            sound = start + 8 + offset, size - 8 - offset
        stream.seek(start + size + size % 2)
    if common is None or sound is None:
        raise ValueError("录音缺少格式或声音数据块。")
    channels, frames, width, rate, codec = common
    count = channels * frames * width
    if not 0 < count <= min(sound[1], 0xffffffff - 36):
        raise ValueError("录音帧数与声音数据长度不符。")
    return channels, frames, width, rate, codec, sound[0]


def prepare(source, output):
    source = Path(source).resolve(strict=True)
    output = Path(output)
    if output.suffix.lower() != ".wav":
        raise ValueError("请为派生件选择 .wav 文件名。")
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=output.parent, suffix=".wav")
    os.close(fd)
    temporary = Path(name)
    try:
        with source.open("rb") as stream, wave.open(str(temporary), "wb") as audio:
            channels, frames, width, rate, codec, offset = pcm_layout(stream)
            audio.setparams((channels, width, rate, frames, "NONE", "not compressed"))
            stream.seek(offset)
            remaining = frames
            while remaining:
                batch = min(remaining, 16384)
                raw = stream.read(batch * channels * width)
                if len(raw) != batch * channels * width:
                    raise ValueError("录音在读取时发生变化。")
                if width == 1:
                    raw = bytes(x ^ 128 for x in raw)
                elif codec != b"sowt":
                    swapped = bytearray(len(raw))
                    for lane in range(width):
                        swapped[lane::width] = raw[width - lane - 1::width]
                    raw = bytes(swapped)
                audio.writeframesraw(raw)
                remaining -= batch
        digest = file_hash(temporary)
        try:
            os.link(temporary, output)
        except FileExistsError:
            if output.is_symlink() or file_hash(output) != digest:
                raise ValueError("所选 WAV 已有不同内容，请另选派生件名称。")
        return {"file": str(output.resolve()), "sha256": digest, "frames": frames,
                "channels": channels, "sampleRate": rate, "seconds": frames / rate}
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(prepare(args.input, args.out), ensure_ascii=False))
    except (OSError, ValueError, wave.Error) as exc:
        parser.exit(2, str(exc) + "\n")
