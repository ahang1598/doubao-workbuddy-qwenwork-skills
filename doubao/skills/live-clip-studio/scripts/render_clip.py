#!/usr/bin/env python3
"""按 AI 确认的剪辑计划渲染标准化切片成片。

剪辑计划 JSON（由 AI 语义层评审 candidates 后生成）：
{
  "source": "直播素材.mp4",
  "segments": [
    {"start": 128.02, "end": 130.90, "label": "价格钩子"},
    {"start": 154.24, "end": 156.46, "label": "面料卖点"}
  ],
  "transcript": "transcript.json",          // 可选，提供则烧字幕
  "cover": "cover.jpg",                      // 可选，缺省跳过
  "ending": "ending.jpg",                    // 可选，缺省跳过
  "bgm": "bgm.mp3",                          // 可选，缺省跳过
  "mosaic_regions": [                        // 可选，时间基于原始素材
    {"start": 128.5, "end": 129.5, "x": 100, "y": 1400, "w": 300, "h": 120}
  ]
}

固定规范（可被 --config 覆盖）：1.2 倍速（人声不变调）、子切片间 0.2s 淡入淡出转场、
总时长 ≤ 12s、竖屏 1080x1920、底部居中主字幕+关键词高亮、封面/封底各 0.5s、BGM 混音、
指定区域马赛克。

字幕防重叠：子切片单独渲染时不烧字幕；所有字幕先换算到「成片全局时间轴」（含封面偏移与
xfade 重叠偏移），再统一做相邻字幕防重叠排程（重叠时间由相邻两条平分；不足 0.2s 的丢弃），
最后在拼接完成片上一次性烧录一个全局 ASS。这样 xfade 的 0.2s 重叠窗口内不会出现两条字幕
同时显示。

用法:
  python3 render_clip.py plan.json --config clip_config.json --out final.mp4 [--workdir ./work]
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile


def run(cmd: list[str]) -> None:
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"命令失败:\n{' '.join(cmd)}\n{p.stderr[-3000:]}")


def ffprobe_duration(path: str) -> float:
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(p.stdout.strip())


def ass_time(t: float) -> str:
    h = int(t // 3600)
    t -= h * 3600
    m = int(t // 60)
    t -= m * 60
    return f"{h}:{m:02d}:{t:05.2f}"


def ass_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "（").replace("}", "）").replace("\n", " ")


def resolve_overlaps(items: list[dict], min_dur: float = 0.2) -> list[dict]:
    """全局字幕防重叠排程。items: [{start,end,text,seg_index}]，按 start 排序。
    相邻两条重叠时，重叠区间各让一半（前一条提前结束、后一条推迟出现），
    保证任意时刻最多一条字幕；排程后丢弃显示时长不足 min_dur 的条目。"""
    items = sorted(items, key=lambda x: x["start"])
    for i in range(1, len(items)):
        prev, cur = items[i - 1], items[i]
        if cur["start"] < prev["end"]:
            half = (prev["end"] - cur["start"]) / 2.0
            prev["end"] -= half
            cur["start"] += half
    return [it for it in items if it["end"] - it["start"] >= min_dur]


def build_global_ass(items: list[dict], cfg: dict, workdir: str) -> str | None:
    """把成片全局时间轴上的字幕条目生成一个 ASS（最后在成片上一次烧录）。"""
    if not items:
        return None
    sub_cfg = cfg.get("subtitles", {})
    if not sub_cfg.get("enabled", True):
        return None

    hook_kw = cfg["highlight_scoring"].get("hook_keywords", [])
    sp_kw = cfg["highlight_scoring"].get("selling_point_keywords", [])
    hl = sorted(set(hook_kw + sp_kw), key=len, reverse=True)
    hl_color = sub_cfg.get("highlight_color", "&H0000F0FF")  # ASS BGR，黄
    hl_scale = sub_cfg.get("highlight_scale", 1.15)

    font = sub_cfg.get("font", "Noto Sans CJK SC")
    size = sub_cfg.get("font_size", 80)
    margin_v = int(cfg["video"]["height"] * sub_cfg.get("bottom_margin_ratio", 0.12))

    events = []
    for it in items:
        marked = ass_escape(it["text"][:18])
        for k in hl:
            if k in marked:
                size_pt = int(size * hl_scale)
                marked = marked.replace(
                    k,
                    f"{{\\c{hl_color}\\fs{size_pt}\\b1}}{k}{{\\r}}",
                )
        events.append(f"Dialogue: 0,{ass_time(it['start'])},{ass_time(it['end'])},Default,,0,0,0,,{marked}")

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {cfg['video']['width']}
PlayResY: {cfg['video']['height']}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{size},{sub_cfg.get('primary_color','&H00FFFFFF')},&H000000FF,{sub_cfg.get('outline_color','&H00000000')},&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,80,80,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    path = os.path.join(workdir, "subtitles_global.ass")
    with open(path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events) + "\n")
    return path


def render_segment(seg: dict, index: int, plan, cfg, workdir: str) -> tuple[str, float]:
    """渲染单个讲段子切片为统一参数中间 mp4（不烧字幕；马赛克在此阶段叠加）。"""
    v = cfg["video"]
    speed = cfg["assembly"]["speed"]
    out = os.path.join(workdir, f"in_{index:02d}.mp4")
    raw_dur = seg["end"] - seg["start"]
    local_dur = raw_dur / speed
    vf = (
        f"[0:v]trim=start={seg['start']}:end={seg['end']},setpts=(PTS-STARTPTS)/{speed},"
        f"scale={v['width']}:{v['height']}:force_original_aspect_ratio=decrease,"
        f"pad={v['width']}:{v['height']}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={v['fps']}"
    )
    for r in plan.get("mosaic_regions", []):
        if r["end"] > seg["start"] and r["start"] < seg["end"]:
            a = max(0.0, (r["start"] - seg["start"]) / speed)
            b = min(local_dur, (r["end"] - seg["start"]) / speed)
            vf += (
                f",drawbox=x={r['x']}:y={r['y']}:w={r['w']}:h={r['h']}:color=black@1:t=fill:"
                f"enable='between(t,{a:.3f},{b:.3f})'"
            )
    vf += "[v]"
    af = (
        f"[0:a]atrim=start={seg['start']}:end={seg['end']},asetpts=PTS-STARTPTS,"
        f"atempo={speed},aresample=48000,aformat=channel_layouts=stereo[a]"
    )
    run([
        "ffmpeg", "-y", "-i", plan["source"],
        "-filter_complex", vf + ";" + af, "-map", "[v]", "-map", "[a]",
        "-t", f"{local_dur:.3f}",
        "-c:v", v["video_codec"], "-crf", str(v["crf"]), "-pix_fmt", "yuv420p",
        "-c:a", v["audio_codec"], "-b:a", v["audio_bitrate"], "-ar", "48000", "-ac", "2",
        out,
    ])
    return out, ffprobe_duration(out)


def render_card(img: str, kind: str, cfg: dict, workdir: str, index: int) -> tuple[str, float]:
    """封面/封底静帧 + 静音轨。kind: cover / ending。"""
    v = cfg["video"]
    dur = cfg["assembly"]["cover_seconds"] if kind == "cover" else cfg["assembly"]["ending_seconds"]
    out = os.path.join(workdir, f"in_{index:02d}.mp4")
    run([
        "ffmpeg", "-y", "-loop", "1", "-t", f"{dur:.3f}", "-i", img,
        "-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-vf", f"scale={v['width']}:{v['height']}:force_original_aspect_ratio=decrease,"
               f"pad={v['width']}:{v['height']}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={v['fps']}",
        "-c:v", v["video_codec"], "-crf", str(v["crf"]), "-pix_fmt", "yuv420p",
        "-c:a", v["audio_codec"], "-b:a", v["audio_bitrate"], "-ar", "48000", "-ac", "2",
        "-shortest", out,
    ])
    return out, ffprobe_duration(out)


def collect_subtitle_items(plan, cfg, seg_global_offsets: list[float], seg_local_durs: list[float]) -> list[dict]:
    """把每个讲段子切片内的字幕换算到成片全局时间轴。
    seg_global_offsets[i]：第 i 个讲段在成片中的起始时间（已计入封面与 xfade）。"""
    if not plan.get("transcript"):
        return []
    # 优先用 AI 语义层勘误后的逐字稿（text_corrected 已写入），否则退回原始转写
    tr = json.load(open(plan.get("transcript_corrected") or plan["transcript"], encoding="utf-8"))
    speed = cfg["assembly"]["speed"]
    items: list[dict] = []
    for si, seg in enumerate(plan["segments"]):
        s0, s1 = seg["start"], seg["end"]
        g_off = seg_global_offsets[si]
        local_dur = seg_local_durs[si]
        for w in tr.get("segments", []):
            if w["end"] <= s0 or w["start"] >= s1:
                continue
            text = w["text"].strip()
            if not text:
                continue
            chunks = [c for c in re.split(r"[，。！？、；：,.!?;:\s]+", text) if c]
            if not chunks:
                chunks = [text]
            ws, we = max(w["start"], s0), min(w["end"], s1)
            span = we - ws
            for j, ch in enumerate(chunks):
                cs = ws + span * j / len(chunks)
                ce = ws + span * (j + 1) / len(chunks)
                ls = (cs - s0) / speed
                le = min((ce - s0) / speed, local_dur)
                if le - ls < 0.2:
                    continue
                items.append({"start": g_off + ls, "end": g_off + le, "text": ch[:18], "seg_index": si})
    return items


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workdir")
    ap.add_argument("--keep-work", action="store_true")
    args = ap.parse_args()

    if not shutil.which("ffmpeg"):
        print("ERROR: 未找到 ffmpeg", file=sys.stderr)
        return 2

    plan = json.load(open(args.plan, encoding="utf-8"))
    cfg = json.load(open(args.config, encoding="utf-8"))
    if not plan.get("segments"):
        print("ERROR: plan.segments 为空", file=sys.stderr)
        return 2

    base_dir = os.path.dirname(os.path.abspath(args.plan))

    def abspath(p):
        if not p:
            return p
        return p if os.path.isabs(p) else os.path.normpath(os.path.join(base_dir, p))

    for key in ("source", "transcript", "transcript_corrected", "cover", "ending", "bgm"):
        if plan.get(key):
            plan[key] = abspath(plan[key])

    workdir = args.workdir or tempfile.mkdtemp(prefix="liveclip_")
    workdir = os.path.abspath(workdir)
    os.makedirs(workdir, exist_ok=True)
    cwd_bak = os.getcwd()
    os.chdir(workdir)  # libass 对 subtitles= 路径转义敏感，切到 workdir 用裸文件名
    try:
        xfade = cfg["assembly"]["xfade_seconds"]

        # ---- 1) 各素材（封面/讲段/封底）渲染为中间片，并记录全局偏移 ----
        # materials: (kind, seg_index_or_-1)；同时记录讲段在成片中的起始偏移
        materials: list[tuple[str, int]] = []
        if plan.get("cover"):
            materials.append(("cover", -1))
        for i in range(len(plan["segments"])):
            materials.append(("segment", i))
        if plan.get("ending"):
            materials.append(("ending", -1))

        inputs: list[tuple[str, float]] = []
        seg_global_offsets: list[float] = [0.0] * len(plan["segments"])
        seg_local_durs: list[float] = [0.0] * len(plan["segments"])
        running = 0.0  # 已排素材在成片中的起始时间（逐个累加，扣除 xfade）
        for k, (kind, seg_i) in enumerate(materials):
            if kind == "cover":
                p, d = render_card(plan["cover"], "cover", cfg, workdir, k)
            elif kind == "ending":
                p, d = render_card(plan["ending"], "ending", cfg, workdir, k)
            else:
                seg_global_offsets[seg_i] = running
                p, d = render_segment(plan["segments"][seg_i], k, plan, cfg, workdir)
                seg_local_durs[seg_i] = d
            ordered = os.path.join(workdir, f"m_{k:02d}.mp4")
            os.replace(p, ordered)
            inputs.append((ordered, d))
            running += d - xfade  # 下一个素材的起点（最后一个多减的 xfade 在总长公式里抵消）

        # ---- 2) 时长硬拦截（先于拼接，不产出废片）----
        total = sum(d for _, d in inputs) - xfade * (len(inputs) - 1)
        limit = cfg["assembly"]["total_max_seconds"]
        if total > limit + 0.15:
            print(
                f"ERROR: 成片预计 {total:.2f}s 超过上限 {limit}s。请减少讲款段数量/长度，"
                f"或在 config.platforms 中为目标平台放宽 total_max_seconds。",
                file=sys.stderr,
            )
            return 3

        # ---- 3) xfade + acrossfade 拼接（+可选 BGM），得到无字幕底版 ----
        cmd = ["ffmpeg", "-y"]
        for p, _ in inputs:
            cmd += ["-i", p]
        n = len(inputs)
        fc = []
        vlbl, albl = "[0:v]", "[0:a]"
        cum = inputs[0][1]
        for i in range(1, n):
            offset = cum - xfade
            outv, outa = f"[vx{i}]", f"[ax{i}]"
            fc.append(f"{vlbl}[{i}:v]xfade=transition=fade:duration={xfade}:offset={offset:.3f}{outv}")
            fc.append(f"{albl}[{i}:a]acrossfade=d={xfade}:c1=tri:c2=tri{outa}")
            vlbl, albl = outv, outa
            cum += inputs[i][1] - xfade

        final_v, final_a = vlbl, albl
        if plan.get("bgm"):
            cmd += ["-stream_loop", "-1", "-i", plan["bgm"]]
            bgm_idx = n
            vol = cfg.get("optional", {}).get("bgm_volume", 0.15)
            fc.append(f"[{bgm_idx}:a]volume={vol},aresample=48000[bgm]")
            fc.append(f"{albl}[bgm]amix=inputs=2:duration=first:dropout_transition=0[aout]")
            final_a = "[aout]"

        base_nosub = os.path.join(workdir, "base_nosub.mp4")
        run(cmd + [
            "-filter_complex", ";".join(fc),
            "-map", final_v, "-map", final_a,
            "-c:v", cfg["video"]["video_codec"], "-crf", str(cfg["video"]["crf"]), "-pix_fmt", "yuv420p",
            "-c:a", cfg["video"]["audio_codec"], "-b:a", cfg["video"]["audio_bitrate"],
            base_nosub,
        ])

        # ---- 4) 全局字幕：换算时间轴 → 防重叠排程 → 一个 ASS 在成片上一次烧录 ----
        items = collect_subtitle_items(plan, cfg, seg_global_offsets, seg_local_durs)
        before = len(items)
        items = resolve_overlaps(items, min_dur=0.2)
        if before != len(items):
            print(f"字幕防重叠：{before} 条排程后保留 {len(items)} 条（丢弃 {before-len(items)} 条过短字幕）")
        ass = build_global_ass(items, cfg, workdir)
        if ass:
            burned = base_nosub
            base_nosub = os.path.join(workdir, "base_subbed.mp4")
            run([
                "ffmpeg", "-y", "-i", burned,
                "-vf", f"subtitles={os.path.basename(ass)}:fontsdir=/usr/share/fonts",
                "-c:v", cfg["video"]["video_codec"], "-crf", str(cfg["video"]["crf"]), "-pix_fmt", "yuv420p",
                "-c:a", "copy",
                base_nosub,
            ])

        # ---- 5) faststart 交付 ----
        run([
            "ffmpeg", "-y", "-i", base_nosub,
            "-c", "copy", "-movflags", "+faststart",
            os.path.join(cwd_bak, args.out),
        ])
    finally:
        os.chdir(cwd_bak)
        if not args.keep_work and not args.workdir:
            shutil.rmtree(workdir, ignore_errors=True)

    dur = ffprobe_duration(args.out)
    print(f"OK: {args.out}  duration={dur:.2f}s  segments={len(plan['segments'])}")
    if dur > cfg["assembly"]["total_max_seconds"] + 0.2:
        print(f"WARN: 实际成片 {dur:.2f}s 超出规格 {cfg['assembly']['total_max_seconds']}s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
