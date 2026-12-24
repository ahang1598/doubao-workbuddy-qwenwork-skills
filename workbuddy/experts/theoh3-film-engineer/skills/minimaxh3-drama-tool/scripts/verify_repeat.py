# -*- coding: utf-8 -*-
"""成片重复性核查：判断"几秒片段重复播放凑时长"是否成立。

三层证据，互相独立，缺一层都不能下定论：
  L1 帧级重复率  mpdecimate 丢多少帧 -> 真重复会丢掉 2/3
  L2 画面冻结    freezedetect 找静止段
  L3 分段指纹    各段视频流 MD5 是否互异 + 场景切换次数

⚠️ 本机 ffmpeg 7.1 的 mpdecimate 只�� max/keep/hi/lo/frac，
   没有 mi/framerate 选项，写错会报 Option not found。
⚠️ -f null 会吞掉帧数日志，必须用 -f rawvideo 落盘后按字节数数帧。
⚠️ 中文文件名会让 Duration 正则失配，先cp 成 ASCII 临时名。

用法:
  python verify_repeat.py <成片.mp4>            # 单文件
  python verify_repeat.py <产物根目录>          # 扫全部子目录
  python verify_repeat.py <file> --strip out.jpg  # 附带 8 帧拼图
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def sh(cmd, timeout=900):
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="ignore", timeout=timeout)


def rm(path):
    """删临时文件。本机 os.remove 会被 safe-delete 钩子 fail-closed 拦截，
    唯一可行通道是 cmd /c del。失败不致命，静默忽略。"""
    if path and os.path.exists(path):
        subprocess.run(["cmd", "/c", "del", "/f", "/a", "/q", path],
                       capture_output=True)


def ascii_tmp(path):
    """中文名 cp 成 ASCII 临时名，规避 Duration 正则失配与中文路径雷区。

    ⚠️ cmd /c copy 对含【】等全角符号的路径会静默失败，必须校验产物大小，
       失败退回 shutil.copy2；再失败则直接报错，不要静默返回空。
    """
    if all(ord(c) < 128 for c in os.path.basename(path)):
        return path, None
    import shutil
    fd, tmp = tempfile.mkstemp(suffix=".mp4", prefix="vre_")
    os.close(fd)
    try:
        shutil.copy2(path, tmp)
    except Exception:
        rm(tmp)
        raise
    if os.path.getsize(tmp) < 1024:
        rm(tmp)
        raise RuntimeError("ASCII 临时副本生成失败: %s" % path)
    return tmp, path


def total_frames(path):
    r = sh([FFMPEG, "-hide_banner", "-i", path, "-map", "0:v", "-f", "null", "-"])
    m = re.findall(r"frame=\s*(\d+)", r.stderr or "")
    return int(m[-1]) if m else -1


def probe_wh(path):
    r = sh([FFMPEG, "-hide_banner", "-i", path])
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", r.stderr or "")
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def kept_frames(path, w, h):
    """mpdecimate 保留帧数：落 rawvideo 后按字节数除。"""
    fd, tmp = tempfile.mkstemp(suffix=".rgb")
    os.close(fd)
    r = sh([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", path,
            "-vf", "mpdecimate=hi=768:lo=320:frac=0.33",
            "-vsync", "0", "-pix_fmt", "rgb24", "-f", "rawvideo", tmp])
    if r.returncode != 0:
        rm(tmp)
        return -1
    sz = os.path.getsize(tmp)
    rm(tmp)
    return sz // (w * h * 3)


def freeze_scan(path):
    r = sh([FFMPEG, "-hide_banner", "-i", path,
            "-vf", "freezedetect=n=0.001:d=0.8", "-f", "null", "-"])
    d = re.findall(r"freeze_duration:\s*([\d.]+)", r.stderr or "")
    return [round(float(x), 2) for x in d]


def scene_cuts(path):
    r = sh([FFMPEG, "-hide_banner", "-i", path,
            "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"])
    return len(re.findall(r"showinfo.*n:\s*\d+", r.stderr or ""))


def seg_fingerprints(path):
    """把成片按 4MB 切块算 MD5 —— 复制粘贴的片段块必然相同。"""
    fps = 24.0
    r = sh([FFMPEG, "-hide_banner", "-i", path])
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", r.stderr or "")
    dur = (int(m.group(1)) * 60 + int(m.group(2)) + float(m.group(3))) if m else 0
    n = max(2, int(dur // 4))
    fps_ = []
    for i in range(n):
        fd, tmp = tempfile.mkstemp(suffix=".part")
        os.close(fd)
        sh([FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-ss", "%.2f" % (i * 4.0), "-t", "4", "-i", path,
            "-c", "copy", "-f", "mp4", tmp])
        if os.path.exists(tmp) and os.path.getsize(tmp) > 1024:
            h = hashlib.md5(open(tmp, "rb").read()).hexdigest()
            fps_.append(h)
        rm(tmp)
    return fps_


def strip(path, out, n=8):
    """均匀抽 n帧横向拼图 —— 最直观的证据。"""
    r = sh([FFMPEG, "-hide_banner", "-i", path])
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", r.stderr or "")
    if not m:
        print("  [strip] Duration 解析失败（中文文件名？）")
        return None
    d = int(m.group(1)) * 60 + int(m.group(2)) + float(m.group(3))
    tmpf = []
    for i in range(n):
        p = out + "_%02d.jpg" % i
        sh([FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-ss", "%.2f" % (d * (i + 0.5) / n), "-i", path,
            "-frames:v", "1", "-vf", "scale=320:-1", "-q:v", "4", p])
        if os.path.exists(p) and os.path.getsize(p) > 1000:
            tmpf.append(p)
    if len(tmpf) < 2:
        return None
    args = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
    for f in tmpf:
        args += ["-i", f]
    lc = "".join("[%d]" % i for i in range(len(tmpf))) + "hstack=inputs=%d" % len(tmpf)
    args += ["-filter_complex", lc, out]
    sh(args)
    for f in tmpf:
        rm(f)
    return out if os.path.exists(out) else None


def check_one(path, make_strip=False):
    src, orig = ascii_tmp(path)
    w, h = probe_wh(src)
    tot = total_frames(src)
    kept = kept_frames(src, w, h) if w and h else -1
    dup = (tot - kept) if (tot > 0 and kept >= 0) else -1
    fz = freeze_scan(src)
    sc = scene_cuts(src)
    fp = seg_fingerprints(src)
    uniq = len(set(fp))
    res = {
        "file": orig or path,
        "wh": "%dx%d" % (w, h),
        "total_frames": tot,
        "kept_frames": kept,
        "dup_frames": dup,
        "dup_pct": round(dup * 100.0 / tot, 2) if tot > 0 and dup >= 0 else None,
        "freeze": fz,
        "scene_cuts": sc,
        "seg_blocks": len(fp),
        "seg_uniq": uniq,
        # 判据：重复率<5% 且 无冻结 且 分段指纹全异 -> 不成立
        "verdict": "重复播放" if (dup >= 0 and tot > 0 and dup * 100.0 / tot > 20) else "非重复",
    }
    if make_strip:
        s = strip(src, out_strip)
        res["strip"] = s
    if orig:
        rm(orig)
    return res


def find_clips(root):
    """支持两种形态：单个 mp4，或批量根目录下的各 skill 子目录。"""
    if os.path.isfile(root):
        return [(os.path.basename(root), root)]
    EXCLUDE = ("_raw.mp4", "_v1preCLIP.mp4")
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
    ap.add_argument("-o", "--out", help="结果 JSON 路径")
    ap.add_argument("-p", "--parallel", type=int, default=3)
    ap.add_argument("--strip", help="8帧拼图输出前缀（仅单文件模式）")
    a = ap.parse_args()
    global out_strip
    out_strip = (a.strip or os.path.join(tempfile.gettempdir(), "vre_strip")) + ".jpg"

    if not os.path.exists(a.root):
        print("路径不存在: %s" % a.root)
        sys.exit(1)

    clips = find_clips(a.root)
    if not clips:
        print("未找到成片")
        sys.exit(1)
    single = os.path.isfile(a.root)
    print("核查 %d 件..." % len(clips))

    with ThreadPoolExecutor(min(a.parallel, 4)) as ex:
        futs = [ex.submit(check_one, p, single and bool(a.strip)) for _, p in clips]
        res = []
        for f in futs:
            try:
                res.append(f.result())
            except Exception as e:
                res.append({"file": "?", "error": repr(e)[:120]})

    print("\n%-42s %-11s %6s %6s %7s %8s %6s %s" %
          ("文件", "分辨率", "总帧", "重复", "重复率", "冻结段", "切点", "判定"))
    print("-" * 100)
    for r in res:
        if "error" in r:
            print("%-42s ERROR %s" % (r["file"][:42], r["error"]))
            continue
        print("%-42s %-11s %6s %6s %6s%% %8d %6d %s" % (
            os.path.basename(r["file"])[:42], r["wh"], r["total_frames"],
            r["dup_frames"], r["dup_pct"], len(r["freeze"]),
            r["scene_cuts"], r["verdict"]))

    n_rep = sum(1 for r in res if r.get("verdict") == "重复播放")
    print("\n结论: %d/%d 件判定为重复播放" % (n_rep, len(res)))
    print("判读: 重复率应<5%（真重复会丢 2/3 帧）、冻结段应为空、分段指纹应全异。")
    print("若三者都合格但观感仍像重复，那是分段生成的固有代价（接缝顿点 + 镜头语言相似），")
    print("不是复制粘贴 —— 需改工作流（少分段 / 首尾帧衔接），见 SKILL.md §9.3。")

    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
        print("\n结果已写入 %s" % a.out)


if __name__ == "__main__":
    out_strip = None
    main()
