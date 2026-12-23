"""Measure a Sound PCM16 WAV without altering it or opening its continuation."""

from __future__ import annotations

import json
import math
import struct
import sys
from array import array
from pathlib import Path
from typing import BinaryIO

# KSDATAFORMAT_SUBTYPE_PCM in a little-endian WAVE_FORMAT_EXTENSIBLE header.
PCM_SUBTYPE = bytes.fromhex("0100000000001000800000aa00389b71")


def dbfs(level: float) -> float | None:
    # JSON has no representation for negative infinity.
    return round(20 * math.log10(level / 32768), 2) if level else None


def pcm16_frames(wav: BinaryIO) -> tuple[int, int, int]:
    """Check the original bit depth and frame alignment before measuring any samples."""
    riff, size, kind = struct.unpack("<4sI4s", wav.read(12))
    end = size + 8
    if riff != b"RIFF" or kind != b"WAVE" or end != wav.seek(0, 2):
        raise ValueError("Invalid WAV container")
    wav.seek(12)
    rate = channels = stride = 0
    data_start = frames = 0
    while wav.tell() < end:
        name, length = struct.unpack("<4sI", wav.read(8))
        next_chunk = wav.tell() + length + (length & 1)
        if next_chunk > end:
            raise ValueError("Truncated WAV chunk")
        if name == b"fmt ":
            if channels or length < 16:
                raise ValueError("Invalid WAV format")
            encoding, channels, rate, byte_rate, stride, bits = struct.unpack(
                "<HHIIHH", wav.read(16)
            )
            if encoding == 0xFFFE and length >= 40:  # WAVE_FORMAT_EXTENSIBLE
                extra, valid_bits, _, subtype = struct.unpack("<HHI16s", wav.read(24))
                if extra == 22 and valid_bits in (0, 16) and subtype == PCM_SUBTYPE:
                    encoding = 1
            if encoding != 1 or bits != 16 or channels not in (1, 2) or stride != channels * 2:
                raise ValueError("Expected mono or stereo PCM16")
            # Bound every read, including when the header declares an implausible rate.
            if not 0 < rate <= 384000 or byte_rate != rate * stride:
                raise ValueError("Unsupported sample rate")
        elif name == b"data":
            if not channels or data_start or not length or length % stride:
                raise ValueError("Expected one chunk of complete audio frames")
            # Walk the remaining metadata so a short data header cannot hide a broken tail.
            data_start, frames = wav.tell(), length // stride
        wav.seek(next_chunk)
    if not frames:
        raise ValueError("Missing audio data")
    wav.seek(data_start)
    return rate, channels, frames


def check_wav(path: Path) -> dict[str, float | bool | None]:
    if path.suffix.lower() != ".wav":
        raise ValueError("Expected a WAV")
    with path.open("rb") as wav:
        rate, channels, frames = pcm16_frames(wav)
        peak = quiet_frames = total_energy = 0
        window = max(1, rate // 10)
        for start in range(0, frames, window):
            count = min(window, frames - start)
            samples = array("h", wav.read(count * channels * 2))
            if len(samples) != count * channels:
                raise ValueError("Truncated WAV")
            if sys.byteorder == "big":
                samples.byteswap()
            peak = max(peak, -min(samples), max(samples))
            energy = sum(sample * sample for sample in samples)
            total_energy += energy
            # Count consecutive 100 ms windows below -50 dBFS RMS, including
            # any partial final window. A fade or a deliberate rest can qualify.
            if energy < len(samples) * 32768**2 * 1e-5:
                quiet_frames += count
            else:
                quiet_frames = 0

    return {
        "duration_s": round(frames / rate, 4),
        "peak_dbfs": dbfs(peak),
        "rms_dbfs": dbfs(math.sqrt(total_energy / (frames * channels))),
        "near_silent": peak < 32768 * 10 ** (-70 / 20),
        "quiet_tail_s": round(quiet_frames / rate, 4),
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: check_wav.py audio.wav")
    try:
        print(json.dumps(check_wav(Path(sys.argv[1]))))
    except (EOFError, OSError, ValueError, struct.error):
        sys.exit(
            "Could not measure this file. Check that it is a complete mono or stereo PCM16 WAV."
        )
