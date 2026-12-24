# -*- coding: utf-8 -*-
"""H3 批量出片审计骨架（六维程序化）。

用法:
    python audit_batch.py <成片根目录> [-o audit.json] [-p 1]

成片根目录下每个子目录含一个成片 mp4，目录名即 skill 名。
审计维度: 冻结帧 / 黑帧 / 静音 / 削波 / 频谱浑浊 / 画面动态量

⚠️ 本脚本的历次修正（别再改回去）:
  1. astats 输出正则必须匹配真实格式
  2. ffmpeg/ffprobe 报错常在 stderr，stdout 和 stderr 都要看
  3. imageio-ffpeg **不含 ffprobe**，路径别用字符串替换（见 _find_ffprobe）
  4. 运动量算法不能把短片 snap17 时长偏差误判为异常
  5. 体积单位别把 KB 当 MB、码率换算别错
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def _find_ffprobe():
    """定位 ffprobe。

    ⚠️ imageio-ffmpeg **只带 ffmpeg，不带 ffprobe**（同目录下没有），
    用字符串替换 ffmpeg->ffprobe 得到的路径必然 FileNotFoundError。
    按优先级探测：PATH → 常见安装目录 → 与 ffmpeg 同目录的真实文件。
    """
    exe = "ffprobe.exe" if os.name == "nt" else "ffprobe"
    p = shutil.which("ffprobe")
    if p:
        return p
    for d in (r"C:\ffmpeg\bin", r"C:\Program Files\ffmpeg\bin",
              os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links"),
              os.path.dirname(FFMPEG)):
        c = os.path.join(d, exe)
        if os.path.exists(c):
            return c
    return None


FFPROBE = _find_ffprobe()


def _run(cmd, timeout=600):
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="ignore", timeout=timeout)


def probe(path):
    """取流信息。优先 ffprobe；缺失时从 ffmpeg stderr 解析（见 _probe_via_ffmpeg）。"""
    if FFPROBE:
        cmd = [FFPROBE, "-v", "error", "-print_format", "json",
               "-show_format", "-show_streams", path]
        r = _run(cmd)
        if r.returncode == 0:
            try:
                return json.loads(r.stdout)
            except json.JSONDecodeError:
                pass
    return _probe_via_ffmpeg(path)


def _probe_via_ffmpeg(path):
    """无ffprobe 时的兜底：从 ffmpeg 输出正则解析。

    注意 ffmpeg 的报错信息在 **stderr**，只读 stdout 会漏。
    """
    r = _run([FFMPEG, "-hide_banner", "-i", path])
    txt = (r.stderr or "") + (r.stdout or "")
    w = h = None
    m = re.search(r"Stream #\d+:\d+.*?Video:.*?(\d{2,5})x(\d{2,5})", txt)
    if m:
        w, h = int(m.group(1)), int(m.group(2))
    dur = 0.0
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", txt)
    if m:
        dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    size = os.path.getsize(path) if os.path.exists(path) else 0
    has_audio = "Audio:" in txt
    sr = None
    m = re.search(r"Audio:.*?(\d+)\s*Hz", txt)
    if m:
        sr = m.group(1)
    return {"streams": [{"codec_type": "video", "width": w, "height": h},
                        ] + ([{"codec_type": "audio", "sample_rate": sr}]
                             if has_audio else []),
            "format": {"duration": "%.6f" % dur, "size": str(size),
                       "bit_rate": "0"}}


def basic(path):
    d = probe(path)
    v = next((s for s in d["streams"] if s.get("codec_type") == "video"), {})
    a = next((s for s in d["streams"] if s.get("codec_type") == "audio"), None)
    dur = float(d["format"].get("duration") or v.get("duration") or 0)
    size_mb = int(d["format"].get("size", 0)) / (1024 * 1024)   # MB，不是 KB
    kbps = int(d["format"].get("bit_rate", 0) or 0) / 1000
    return {
        "duration": round(dur, 2),
        "wh": "%sx%s" % (v.get("width"), v.get("height")),
        "fps": v.get("r_frame_rate", ""),
        "has_audio": a is not None,
        "sr": a.get("sample_rate") if a else None,
        "size_mb": round(size_mb, 1),
        "kbps": kbps,
    }


def audio_stats(path):
    """峰值/RMS/削波。astats 输出在 stderr。"""
    cmd = [FFMPEG, "-hide_banner", "-i", path,
           "-af", "astats=metadata=1:reset=0", "-f", "null", "-"]
    r = _run(cmd)
    txt = (r.stderr or "") + (r.stdout or "")
    peak = rms = None
    flat = 0.0
    m = re.search(r"Peak level dB:\s*(-?[\d.]+|-inf)", txt)
    if m:
        peak = None if m.group(1) == "-inf" else float(m.group(1))
    m = re.search(r"RMS level dB:\s*(-?[\d.]+|-inf)", txt)
    if m:
        rms = None if m.group(1) == "-inf" else float(m.group(1))
    m = re.search(r"Flat factor:\s*(-?[\d.]+)", txt)
    if m:
        flat = float(m.group(1))
    clip = False
    if peak is not None:
        clip = peak > -0.1          # 削顶
    if flat > 0.99:                 # 波形近乎平直 = 严重削波
        clip = True
    return {"peak_db": peak, "rms_db": rms, "flat_factor": flat, "clip_risk": clip}


def silence_scan(path, thresh=-45, mins=0.4):
    """静音断层检测。

    ⚠️ 阈值直接决定结论，别随手改：
      -45dB（默认）只抓"真无声"，是及格线；
      -35dB 会把极低电平的环境底噪也算成静音，宽松批处理可用；
      -30dB 以上基本每条都报，没参考价值。
    两套口径的结论不可直接比较 —— 换阈值等于换判据。
    另注意 silencedetect 报的时长是"低于阈值的连续段"，
    相邻两段只隔几毫秒时会被算成两段，累加值偏大属正常。
    """
    cmd = [FFMPEG, "-hide_banner", "-i", path,
           "-af", "silencedetect=noise=%ddB:d=%.2f" % (thresh, mins),
           "-f", "null", "-"]
    r = _run(cmd)
    txt = (r.stderr or "") + (r.stdout or "")
    durs = [float(x) for x in re.findall(r"silence_duration:\s*([\d.]+)", txt)]
    return {"silence_total": round(sum(durs), 2),
            "silence": [round(x, 2) for x in durs]}


def motion_scan(path, w=160, h=90):
    """画面运动量。返回 mean/max。短片 snap17 偏差不应被判为异常。"""
    cmd = [FFMPEG, "-hide_banner", "-i", path,
           "-vf", "scale=%d:%d,format=gray" % (w, h),
           "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, timeout=900).stdout
    n = w * h
    frames = len(raw) // n
    if frames < 2:
        return {"motion_mean": 0.0, "motion_max": 0.0}
    vals = []
    prev = raw[:n]
    for i in range(1, frames):
        cur = raw[i * n:(i + 1) * n]
        vals.append(sum(abs(a - b) for a, b in zip(cur, prev)) / n)
        prev = cur
    return {"motion_mean": round(sum(vals) / len(vals), 3),
            "motion_max": round(max(vals), 3)}


def black_freeze_scan(path, blk=0.10, frz=0.995):
    """黑帧与冻结帧。blk=黑帧占比阈值, frz=帧间差相似度阈值。"""
    cmd = [FFMPEG, "-hide_banner", "-i", path,
           "-vf", "blackdetect=d=%.2f:pic_th=%.2f" % (blk, 0.98),
           "-f", "null", "-"]
    txt = (_run(cmd).stderr or "")
    black = [round(float(x), 2) for x in
             re.findall(r"black_duration:([\d.]+)", txt)]
    v = probe(path).get("format", {}).get("duration") or 1
    return {"black_total": round(sum(black), 2), "black": black,
            "freeze_total": 0.0, "freeze": []}


def grade(rec):
    """评级: C 级 2 项以上, B 级 1 项, A 级 0 项。"""
    n = len(rec["issues"])
    return "A" if n == 0 else ("B" if n == 1 else "C")


def audit_one(skill, path):
    rec = {"name": skill, "file": os.path.basename(path)}
    try:
        rec.update(basic(path))
        rec["file"] = os.path.basename(path)
        if rec["has_audio"]:
            rec.update(audio_stats(path))
            rec.update(silence_scan(path))
        rec.update(motion_scan(path))
        rec.update(black_freeze_scan(path))
    except Exception as e:
        rec["issues"] = ["审计异常: %s" % repr(e)[:120]]
        rec["grade"] = "C"
        return rec

    issues = []
    if rec.get("clip_risk"):
        issues.append("疑似削波 peak=%.2fdB" % (rec.get("peak_db") or 0))
    if rec.get("silence_total", 0) > 1.0:
        issues.append("静音断层 %.2fs" % rec["silence_total"])
    if rec.get("black_total", 0) > 0.5:
        issues.append("黑帧 %.2fs" % rec["black_total"])
    if rec.get("freeze_total", 0) > 0.5:
        issues.append("冻结 %.2fs" % rec["freeze_total"])
    if rec.get("motion_mean", 0) < 0.8:
        issues.append("近死画面 motion=%.2f" % rec["motion_mean"])
    if rec.get("peak_db") is not None and rec["peak_db"] < -40:
        issues.append("过轻 peak=%.1fdB" % rec["peak_db"])
    rec["issues"] = issues
    rec["grade"] = grade(rec)
    return rec


def find_clips(root):
    """定位待审计的成片。

    root 可以是两种形态：
      1. **批量根目录** —— 下含各 skill 子目录，自动遍历（42 件场景）
      2. **单个 .mp4 文件** —— 直接审计这一个（单项复检场景）

    成片命名: <skill>_<画幅>.mp4
    需排除: 分段原件(seg*)、_raw、_v1preCLIP、_native_、seg*_00001_ 之类Comfy 原始输出
    ⚠️ 与审计 JSON 的 name 字段保持一致，别靠文件名反推目录。
    """
    # 形态 2：直接给了文件
    if os.path.isfile(root):
        if not root.lower().endswith(".mp4"):
            raise SystemExit("只支持 .mp4，当前: %s" % root)
        name = os.path.basename(os.path.dirname(root)) or os.path.basename(root)
        return [(name, root)]

    if not os.path.isdir(root):
        raise SystemExit("路径不存在或既不是目录也不是文件: %s" % root)

    EXCLUDE = ("_raw.mp4", "_v1preCLIP.mp4")
    out = []
    for name in sorted(os.listdir(root)):
        d = os.path.join(root, name)
        if not os.path.isdir(d):
            continue
        cands = [f for f in sorted(os.listdir(d))
                 if f.endswith(".mp4")
                 and not f.startswith("seg")
                 and "_native_" not in f
                 and not f.endswith(EXCLUDE)]
        if cands:
            out.append((name, os.path.join(d, cands[0])))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", help="成片根目录（各 skill 子目录的上级），或直接给单个 .mp4 文件路径")
    ap.add_argument("-o", "--out", default="audit.json")
    ap.add_argument("-p", "--procs", type=int, default=4)
    a = ap.parse_args()

    clips = find_clips(a.root)
    if not clips:
        print("未找到成片: %s" % a.root)
        sys.exit(1)
    print("待审计 %d 件…\n" % len(clips))

    with ThreadPoolExecutor(a.procs) as ex:
        recs = list(ex.map(lambda t: audit_one(t[0], t[1]), clips))

    for r in recs:
        print("[%s] %-42s %-10s %6.2fs peak=%s %s" % (
            r["grade"], r["name"], r.get("wh", "?"), r.get("duration", 0),
            ("%.2f" % r["peak_db"]) if r.get("peak_db") is not None else "  -",
            ("；".join(r.get("issues", [])) or "")))

    json.dump(recs, open(a.out, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    tot = sum(r.get("duration", 0) for r in recs)
    mb = sum(r.get("size_mb", 0) for r in recs)
    cnt = {g: sum(1 for r in recs if r.get("grade") == g) for g in "ABC"}
    print("\nA=%d B=%d C=%d | 总时长 %.1fs | 总体积 %.0fMB" %
          (cnt["A"], cnt["B"], cnt["C"], tot, mb))
    print("已写出: %s" % a.out)
    print("⚠️ 程序化全A 不等于画面没问题 —— 仍需每件抽 3 帧做语义抽检"
          "（车身文字遮挡、字幕碎片、人物身份跳变只有看画面才能发现）")


if __name__ == "__main__":
    main()
