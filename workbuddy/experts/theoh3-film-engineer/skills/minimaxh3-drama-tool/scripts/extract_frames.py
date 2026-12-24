# -*- coding: utf-8 -*-
"""抽帧复检：从成片里抽若干帧存 jpg，用多模态看画面内容是否真的修好。

程序化审计检不出「文字被遮挡」「人物换人」「字幕碎片」这类语义问题，
必须抽帧肉眼/多模态确认。这是 P1 内容问题修完后的唯一验收手段。

用法:
  python extract_frames.py <成片.mp4> <输出目录> [张数]
  python extract_frames.py <产物根目录> <输出目录> --all 3   # 每件抽3帧
"""
import argparse
import glob
import os
import re
import subprocess
import sys
import tempfile

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
EXCLUDE = ("_raw.mp4", "_v1preCLIP.mp4")


def sh(cmd, timeout=300):
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="ignore", timeout=timeout)


def duration(path):
    r = sh([FFMPEG, "-hide_banner", "-i", path])
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", r.stderr or "")
    if not m:
        return None
    return int(m.group(1)) * 60 + int(m.group(2)) + float(m.group(3))


def grab(path, outdir, n=3, scale=960):
    """在 (i+0.5)/n 处均匀抽帧，避开首尾黑场。"""
    d = duration(path)
    if not d:
        print("  [skip] Duration 解析失败: %s" % os.path.basename(path))
        return []
    os.makedirs(outdir, exist_ok=True)
    tag = os.path.splitext(os.path.basename(path))[0]
    got = []
    for i in range(n):
        at = d * (i + 0.5) / n
        p = os.path.join(outdir, "%s_f%d.jpg" % (tag, i + 1))
        sh([FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-ss", "%.2f" % at, "-i", path, "-frames:v", "1",
            "-vf", "scale=%d:-1" % scale, "-q:v", "2", p])
        if os.path.exists(p) and os.path.getsize(p) > 2000:
            got.append(p)
        else:
            print("  [warn] 抽帧失败 t=%.2fs" % at)
    return got


def find_clips(root):
    if os.path.isfile(root):
        return [(os.path.basename(root), root)]
    out = []
    for name in sorted(os.listdir(root)):
        d = os.path.join(root, name)
        if not os.path.isdir(d):
            continue
        cands = [f for f in sorted(os.listdir(d))
                 if f.endswith(".mp4") and not f.startswith("seg")
                 and "_native_" not in f and not f.endswith(EXCLUDE)]
        if cands:
            out.append((name, os.path.join(d, cands[0])))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", help="成片 mp4 或批量根目录")
    ap.add_argument("outdir", help="输出目录")
    ap.add_argument("n", nargs="?", type=int, default=3, help="每件抽帧数")
    ap.add_argument("--all", action="store_true", help="扫全部子目录")
    a = ap.parse_args()

    if not os.path.exists(a.root):
        print("路径不存在: %s" % a.root)
        sys.exit(1)

    clips = find_clips(a.root)
    if not clips:
        print("未找到成片")
        sys.exit(1)

    print("抽取 %d 件×%d 帧 -> %s" % (len(clips), a.n, a.outdir))
    total = 0
    for name, path in clips:
        got = grab(path, a.outdir, a.n)
        total += len(got)
        print("  %-46s %d 帧" % (name[:46], len(got)))
    print("\n共 %d 帧已保存。用多模态逐帧看，别只抽首帧。" % total)
    print("重点看：跨段人物/产品是否同源、文字是否被遮挡或溢出、字幕是否成句。")


if __name__ == "__main__":
    main()
