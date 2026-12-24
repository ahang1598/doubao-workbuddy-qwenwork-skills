"""Select FFmpeg options supported by the executable on PATH."""
from functools import lru_cache
import subprocess


@lru_cache(maxsize=2)
def _help(topic):
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-h", topic], stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, errors="replace", timeout=15,
    )
    if result.returncode:
        raise ValueError(f"无法查询 FFmpeg {topic} 参数：{result.stdout.strip()[:240]}")
    return result.stdout


def passthrough_args():
    options = _help("full")
    if "-fps_mode" in options:
        return ["-fps_mode", "passthrough"]
    if "-vsync" in options:
        return ["-vsync", "0"]
    raise ValueError("FFmpeg 不支持 -fps_mode 或 -vsync，无法保留原始帧时间戳")


def limiter_filter():
    limiter = "alimiter=limit=0.95:level=false:attack=5"
    if any(line.lstrip().startswith("latency ") for line in _help("filter=alimiter").splitlines()):
        return limiter + ":latency=1"
    # FFmpeg 4.4 outputs the next sample in the lookahead buffer. Flush
    # the tail before dropping the leading delay, keeping the sample count.
    delay = 48000 * 5 // 1000 - 1
    return (f"aresample=48000,apad=pad_len={delay},{limiter},"
            f"atrim=start_sample={delay},asetpts=PTS-STARTPTS")
