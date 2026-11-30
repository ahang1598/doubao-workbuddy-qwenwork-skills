#!/usr/bin/env python3
"""电商短剧台词密度与镜头节奏双向校验（纯标准库）。

同时拦截两类常见翻车：
  1. 台词超载（ERROR）：单段或单分镜台词塞太满、来不及说完导致吞字/截断；
  2. 节奏拖沓（WARN）：单分镜 > 5 秒未切镜、单段长时间无台词哑剧空转、或 45s+ 短剧全集台词密度过低。

用法：
  # 校验整集分镜文件 shots/E01.md（最常用）
  python3 count_chars.py shots/E01.md --max-duration 15
  python3 count_chars.py shots/E01.md --max-duration 30 --json

  # 校验单个片段的台词
  python3 count_chars.py --duration 15 "对手：牙黄还敢约会？" "女主：等会儿别后悔。"

  # 修改某段时长后按比例重排各分镜秒数
  python3 count_chars.py --retime shots/E01.md#S02 --duration 12 [--write]
"""
from __future__ import annotations

import argparse
import difflib
import json
import math
import os
import re
import sys
import unicodedata
from typing import NamedTuple

# ---- 短剧快节奏语速与密度阈值（经验值） ----
CHAR_FAST_RATE = 4.8         # 短剧快节奏中文上限（字/秒）→ 耗时下限
CHAR_SLOW_RATE = 3.6         # 短剧自然口语中文下限（字/秒）→ 耗时上限
ENGLISH_FAST_RATE = 3.2      # 英文 词/秒（快口径）
ENGLISH_SLOW_RATE = 2.5      # 英文 词/秒（慢口径）
PAUSE_SECONDS = (0.25, 0.5)  # 省略号/破折号停顿
TURN_GAP_SECONDS = (0.25, 0.5)  # 换人接话间隔
CLOSE_SECONDS = 0.4          # 段尾收束余量
MAX_SHOT_SECONDS = 5.0       # 单分镜不切镜时长警戒线（秒）
MIN_EPISODE_DENSITY = 3.0    # 常规电商短剧全集最低台词密度（对齐 Web v2.0.5：15s≥45 / 30s≥90 / 45s≥135 / 60s≥180 / 90s≥270）
CONTEMPLATIVE_MULTIPLIER = 0.65  # 留白/治愈/默戏档密度豁免系数
MIN_LONG_SEG_DENSITY = 1.8   # 常规剧单段 > 12s 的最低台词密度硬门槛（低于此判空转 ERROR）
ENGLISH_WORD_CHARS = CHAR_FAST_RATE / ENGLISH_FAST_RATE

PAUSE_RE = re.compile(r"(…+|\.{3,}|—+|-{2,})")
SPEAKER_RE = re.compile(r"^\s*(?P<who>[^\s：:「“\"']{1,12})\s*[：:]\s*(?P<line>.+)$")

SEG_HEAD_RE = re.compile(r"^##\s*(S\d+[A-Za-z]?)\b.*$", re.M)
TABLE_DUR_RE = re.compile(r"^\|\s*(S\d+[A-Za-z]?)\s*\|\s*(\d+(?:\.\d+)?)\s*(?:s|秒)?\s*\|", re.M)
CAMERA_LINE_RE = re.compile(r"(?:主运镜|运镜基调)\s*[：:]\s*([^\n，。；;|]+)")
SHOT_RE = re.compile(r"^(\s*分镜\s*(\d+)\s*[：:]\s*)(\d+(?:\.\d+)?)(\s*秒)", re.M)
ANCHOR_RE = re.compile(r"(\d+(?:\.\d+)?)\s*[-–~～到至]\s*(\d+(?:\.\d+)?)\s*秒")
DECLARED_RE = re.compile(r"由以下\s*(\d+)\s*个分镜")

# 同时支持 {角色名：'台词'，语气：...} 内联语法与中文/英文引号台词
INLINE_DIALOG_RE = re.compile(
    r"\{\s*([^：:{}，,\n]{1,16})\s*[：:]\s*(?:'([^'\n]+)'|\"([^\"\n]+)\"|“([^”\n]+)”|「([^」\n]+)」)[^}\n]*\}"
)
QUOTE_RE = re.compile(r"“([^”\n]+)”|「([^」\n]+)」|\"([^\"\n]+)\"")
ALIAS_NAME_RE = re.compile(r"\{\{([^{}]+)\}\}")
NARR_RE = re.compile(r"旁白")
VOICE_RE = re.compile(r"(?:画外传来|传出|响起)([^，。：:\s{}（(]{1,8}?)(?:本人)?(?:的)?(?:声音|内心独白|旁白)")

# 对齐 Web Skill v2.0.0 [R4][R5]：拦截口号陈词、说明书参数堆砌与非物理装饰假音
SLOGAN_CLICHE_RE = re.compile(
    r"买它|全网最[低好火]|限时秒杀|闭眼[冲入买]|顶级品质|国民首选|送礼首选|错过后悔|赶紧下单|点击下方|小黄车|买一送一|原价\d+现价\d+"
)
SPEC_RECITATION_RE = re.compile(
    r"(?:采用|蕴含|添加).{0,10}(?:核心专利|独家配方|黄金配比|三重精华|五重工艺)"
)
BANNED_AUDIO_TERMS = (
    "尾拍收束",
    "渐入推满",
    "清脆提示音",
    "电子提示音",
    "闪光音效",
    "叮咚",
    "whoosh",
    "chime",
)
NEGATION_PREFIX_RE = re.compile(r"(?:禁|禁止|不要|无|避免|严禁|杜绝)[^，。；;\n]{0,12}$")


class SpeechUnits(NamedTuple):
    chars: int
    digits: int
    english_words: int
    pauses: int

    @property
    def equiv_chars(self) -> float:
        return self.chars + self.digits + self.english_words * ENGLISH_WORD_CHARS


def count_speech_units(text: str) -> SpeechUnits:
    if not text:
        return SpeechUnits(0, 0, 0, 0)
    chars = digits = english_words = 0
    in_word = False
    for ch in text:
        cat = unicodedata.category(ch)
        if cat == "Lo":
            if in_word:
                english_words += 1
                in_word = False
            chars += 1
        elif cat == "Nd":
            if in_word:
                english_words += 1
                in_word = False
            digits += 1
        elif cat.startswith("L"):
            in_word = True
        elif cat.startswith("M") and in_word:
            continue
        elif ch in ("'", "’") and in_word:
            continue
        else:
            if in_word:
                english_words += 1
                in_word = False
    if in_word:
        english_words += 1
    pauses = len(PAUSE_RE.findall(text))
    return SpeechUnits(chars, digits, english_words, pauses)


def estimate_speech(text: str) -> tuple[SpeechUnits, float, float]:
    units = count_speech_units(text)
    char_units = units.chars + units.digits
    lower = (
        char_units / CHAR_FAST_RATE
        + units.english_words / ENGLISH_FAST_RATE
        + units.pauses * PAUSE_SECONDS[0]
    )
    upper = (
        char_units / CHAR_SLOW_RATE
        + units.english_words / ENGLISH_SLOW_RATE
        + units.pauses * PAUSE_SECONDS[1]
    )
    return units, round(lower, 1), round(upper, 1)


def format_units(units: SpeechUnits) -> str:
    parts = []
    if units.chars:
        parts.append(f"{units.chars}字")
    if units.digits:
        parts.append(f"{units.digits}数字")
    if units.english_words:
        parts.append(f"{units.english_words}英文词")
    label = "+".join(parts) if parts else "0字"
    if units.pauses:
        label += f"（{units.pauses}处停顿）"
    return label


def short(text: str, n: int = 24) -> str:
    return text if len(text) <= n else text[:n] + "…"


def split_speaker(text: str) -> tuple[str | None, str]:
    m = SPEAKER_RE.match(text)
    return (m.group("who"), m.group("line").strip()) if m else (None, text)


def extract_dialogues(text: str) -> list[str]:
    """抽取正文中的对白，兼容 `{角色：'台词'，语气：...}` 与引号台词。"""
    lines: list[str] = []
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith(("禁止", "不要生成", "音效：", "声音：", "【", "- 场景：", "- 人物：", "- 商品：", "- 商品状态：")):
            continue
        spans: list[tuple[int, int, str]] = []
        occupied: list[tuple[int, int]] = []

        for m in INLINE_DIALOG_RE.finditer(raw_line):
            who = m.group(1).strip()
            said = next(g for g in m.groups()[1:] if g is not None).strip()
            if said:
                spans.append((m.start(), m.end(), f"{who}：{said}"))
                occupied.append((m.start(), m.end()))

        for m in QUOTE_RE.finditer(raw_line):
            if any(a <= m.start() < b for a, b in occupied):
                continue
            before = raw_line[: m.start()]
            if before.rfind("<") > before.rfind(">"):
                continue
            if re.search(r"\{\s*[^}]*$", before):
                continue
            said = next(g for g in m.groups() if g is not None).strip()
            if not said:
                continue
            # 忽略短标签/禁止项里的引用（如“AI生成”）
            if len(said) <= 2 and re.search(r"(禁止|标识|文字|字幕|标签|写着)\s*$", before):
                continue
            marks = [(n.end(), n.group(1)) for n in ALIAS_NAME_RE.finditer(before)]
            marks += [(n.end(), n.group(1)) for n in VOICE_RE.finditer(before)]
            marks += [(n.end(), "旁白") for n in NARR_RE.finditer(before)]
            who = max(marks)[1].strip() if marks else None
            spans.append((m.start(), m.end(), f"{who}：{said}" if who else said))

        spans.sort(key=lambda item: item[0])
        lines.extend(item[2] for item in spans)
    return lines


def check_segment(
    texts: list[str],
    duration: float,
    max_d: float | None = None,
    min_d: float | None = None,
    pacing_mode: str = "standard",
) -> tuple[list[dict], dict, list[tuple[str, str]]]:
    issues: list[tuple[str, str]] = []
    is_contemplative = pacing_mode.lower() in {"contemplative", "silent", "healing", "suspense_silent"}

    def add(level: str, msg: str) -> None:
        issues.append((level, msg))

    if duration <= 0:
        add("ERROR", "--duration 必须为正数")
    elif duration != int(duration):
        add("ERROR", f"片段时长 {duration:g}s 不是整数秒（视频生成只接受整数秒）")
    if max_d is not None and duration > max_d:
        add("ERROR", f"片段时长 {duration:g}s 超过模型上限 {max_d:g}s：请在叙事节拍边界拆分")
    if min_d is not None and duration < min_d:
        add("ERROR", f"片段时长 {duration:g}s 低于模型下限 {min_d:g}s：合并同场段或补实事件")

    lines: list[dict] = []
    total_equiv_chars = 0.0
    for text in texts:
        who, line = split_speaker(text)
        if not line.strip():
            add("ERROR", f"存在空台词：{text}")
            continue
        units, lo, hi = estimate_speech(line)
        total_equiv_chars += units.equiv_chars
        lines.append(
            {
                "who": who,
                "line": line,
                "units": format_units(units),
                "equivChars": round(units.equiv_chars, 1),
                "lo": lo,
                "hi": hi,
            }
        )

    turns = sum(
        1
        for x, y in zip(lines, lines[1:])
        if x["who"] and y["who"] and x["who"] != y["who"]
    )
    total_lo = round(sum(x["lo"] for x in lines) + turns * TURN_GAP_SECONDS[0], 1)
    total_hi = round(sum(x["hi"] for x in lines) + turns * TURN_GAP_SECONDS[1], 1)
    n = len(lines)
    need = math.ceil(total_lo + CLOSE_SECONDS - 1e-9) if n else 0
    mid_speech = (total_lo + total_hi) / 2.0
    silent = round(max(0.0, duration - mid_speech - CLOSE_SECONDS), 1) if duration > 0 else None

    if duration > 0:
        if n == 0:
            if duration >= 10:
                add(
                    "WARN",
                    f"本段 {duration:g}s 无台词：警惕拖成慢动作哑剧流水账，建议补入短促对白或压缩为 4–5s 快剪蒙太奇",
                )
        else:
            if total_lo > duration:
                add(
                    "ERROR",
                    f"台词超载：耗时下限 {total_lo}s > 片段时长 {duration:g}s，必然吞字或截断；请拆段或征得用户同意后精简",
                )
            elif total_hi > duration - CLOSE_SECONDS:
                add(
                    "WARN",
                    f"台词偏紧：耗时上限 {total_hi}s 接近段长 {duration:g}s（难留 {CLOSE_SECONDS}s 收束），建议加快交锋或微调段长",
                )
            if silent is not None and silent >= max(5.0, duration * 0.55):
                add(
                    "WARN",
                    f"无台词留白约 {silent}s（占比过高）：确认是否有高频快剪动作支撑；若无则补密对白冲突或缩短该段时长防呆站空转",
                )
        if not is_contemplative and duration > 12.0 and total_equiv_chars < MIN_LONG_SEG_DENSITY * duration:
            add(
                "ERROR",
                f"单段防慢拍拦截：{duration:g}s 仅约 {round(total_equiv_chars)} 字"
                f"（{total_equiv_chars / duration:.2f} 字/秒 < {MIN_LONG_SEG_DENSITY} 字/秒），"
                "严禁拉长段填空气；请按内容反推缩短段长（如 10–12s）或补密交锋对白",
            )

    summary = {
        "duration": duration,
        "lineCount": n,
        "equivChars": round(total_equiv_chars, 1),
        "turns": turns,
        "speech": {"lo": total_lo, "hi": total_hi},
        "minDurationForSpeech": need,
        "silentSeconds": silent,
    }
    return lines, summary, issues


def parse_shots(text: str) -> list[tuple[str, float | None, list[str], str]]:
    table = {m.group(1): float(m.group(2)) for m in TABLE_DUR_RE.finditer(text)}
    heads = list(SEG_HEAD_RE.finditer(text))
    out = []
    for i, h in enumerate(heads):
        sid = h.group(1)
        body = text[h.end() : heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        dur = table.get(sid)
        if dur is None:
            secs = [float(m.group(3)) for m in SHOT_RE.finditer(body)]
            ends = [float(m.group(2)) for m in ANCHOR_RE.finditer(body)]
            dur = sum(secs) if secs else (max(ends) if ends else None)
        out.append((sid, dur, extract_dialogues(body), body))
    return out


def shot_issues(body: str, dur: float | None) -> list[tuple[str, str]]:
    shots = list(SHOT_RE.finditer(body))
    issues: list[tuple[str, str]] = []
    if not shots:
        if dur is not None and dur >= 10:
            issues.append(
                (
                    "WARN",
                    f"本段 {dur:g}s 未按「分镜1：2秒：…」逐镜拆写：长段缺逐镜切点极易被视频模型拖成慢镜头一镜到底",
                )
            )
        return issues

    secs = [float(m.group(3)) for m in shots]
    if dur is not None and abs(sum(secs) - dur) > 1e-6:
        issues.append(("ERROR", f"各分镜秒数之和 {sum(secs):g}s 不等于段时长 {dur:g}s"))
    decl = DECLARED_RE.search(body)
    if decl and int(decl.group(1)) != len(shots):
        issues.append(("ERROR", f"正文写「由以下{decl.group(1)}个分镜」，实际写了 {len(shots)} 个"))

    for i, m in enumerate(shots):
        shot_no = m.group(2)
        shot_sec = secs[i]
        if shot_sec > MAX_SHOT_SECONDS:
            issues.append(
                (
                    "WARN",
                    f"分镜{shot_no} 长达 {shot_sec:g}s（超过 {MAX_SHOT_SECONDS:g}s）：同一构图严禁超 5 秒不切镜，请拆为正反打/特写/反应镜头",
                )
            )
        shot_body = body[m.end() : shots[i + 1].start() if i + 1 < len(shots) else len(body)]
        said = extract_dialogues(shot_body)
        if not said:
            continue
        lines, summary, _ = check_segment(said, shot_sec)
        lo = summary["speech"]["lo"]
        if lo > shot_sec:
            issues.append(
                (
                    "ERROR",
                    f"分镜{shot_no}（{shot_sec:g}s）装不下本镜台词（至少 {lo}s）：给该分镜加秒数或拆成两镜",
                )
            )
        if len(lines) > 2:
            issues.append(("WARN", f"分镜{shot_no} 有 {len(lines)} 句台词，单镜最多 2 句：请拆成正反打两镜"))

    # 校验口号陈词/说明书背诵与非物理装饰假音（跳过否定约束语境）
    for raw_line in body.splitlines():
        s = raw_line.strip()
        if not s or s.startswith(("禁止", "不要生成")):
            continue
        for term in BANNED_AUDIO_TERMS:
            idx = s.lower().find(term.lower())
            if idx != -1 and not NEGATION_PREFIX_RE.search(s[:idx]):
                issues.append(("WARN", f"正文含非物理装饰音效/伪收束词「{term}」：改为可见物理动作拟音并禁生视频 BGM"))
                break
    for dialog in extract_dialogues(body):
        _, line = split_speaker(dialog)
        m_cliche = SLOGAN_CLICHE_RE.search(line)
        if m_cliche:
            issues.append(("WARN", f"台词含电视购物口号「{m_cliche.group(0)}」：请改为贴合处境的自然人话"))
        m_spec = SPEC_RECITATION_RE.search(line)
        if m_spec:
            issues.append(("WARN", f"台词像说明书背诵「{m_spec.group(0)}」：请把卖点翻译成可见物理变化"))
    return issues


def analyze_shots_text(
    text: str,
    max_d: float | None = None,
    min_d: float | None = None,
    pacing_mode: str = "standard",
) -> dict:
    segs = parse_shots(text)
    results = []
    episode_issues: list[dict] = []
    total_duration = 0.0
    total_chars = 0.0
    prev_cam = ""
    prev_sid = ""
    is_contemplative = pacing_mode.lower() in {"contemplative", "silent", "healing", "suspense_silent"}

    for sid, dur, lines, body in segs:
        if dur is None:
            results.append(
                {
                    "id": sid,
                    "error": "找不到时长：请在分段表写「| S01 | 15s |」或正文写「分镜1：2秒：」",
                }
            )
            continue
        ls, summary, issues = check_segment(
            lines, dur, max_d=max_d, min_d=min_d, pacing_mode=pacing_mode
        )
        issues += shot_issues(body, dur)
        m_cam = CAMERA_LINE_RE.search(body)
        cur_cam = m_cam.group(1).strip() if m_cam else ""
        if cur_cam and prev_cam and cur_cam == prev_cam:
            issues.append(
                (
                    "WARN",
                    f"相邻段 {prev_sid} → {sid} 主运镜重复（均为「{cur_cam}」）：请更换主运镜防监控机位感",
                )
            )
        prev_cam = cur_cam
        prev_sid = sid
        total_duration += dur
        total_chars += summary["equivChars"]
        results.append(
            {
                "id": sid,
                **summary,
                "dominantCamera": cur_cam or None,
                "lines": ls,
                "issues": [{"level": lv, "msg": msg} for lv, msg in issues],
            }
        )

    density = round(total_chars / total_duration, 2) if total_duration > 0 else 0.0
    min_density = round(
        MIN_EPISODE_DENSITY * (CONTEMPLATIVE_MULTIPLIER if is_contemplative else 1.0), 2
    )
    if total_duration >= 15 and density < min_density:
        need_chars = math.ceil(total_duration * min_density)
        episode_issues.append(
            {
                "level": "ERROR" if total_duration >= 30 else "WARN",
                "msg": (
                    f"全集台词密度偏低（{pacing_mode}）：共约 {round(total_chars)} 字 / {total_duration:g}s"
                    f"（{density} 字/秒 < {min_density} 字/秒，建议 ≥ {need_chars} 字），警惕节奏拖沓注水；"
                    "请补密冲突回合与短句抢接，或按内容反推缩短总时长"
                ),
            }
        )

    return {
        "segments": results,
        "pacingMode": pacing_mode,
        "totalDuration": total_duration,
        "totalEquivChars": round(total_chars, 1),
        "charsPerSecond": density,
        "episodeIssues": episode_issues,
    }


def run_shots(
    path: str,
    max_d: float | None,
    min_d: float | None,
    as_json: bool,
    pacing_mode: str = "standard",
) -> int:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    report = analyze_shots_text(text, max_d=max_d, min_d=min_d, pacing_mode=pacing_mode)
    report["file"] = path
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    print(
        f"# {path}：{len(report['segments'])} 段，合计 {report['totalDuration']:g}s，"
        f"台词约 {round(report['totalEquivChars'])} 字（{report['charsPerSecond']} 字/秒）"
    )
    for r in report["segments"]:
        if r.get("error"):
            print(f"\n## {r['id']}  ERROR  {r['error']}")
            continue
        head = f"\n## {r['id']}  {r['duration']:g}s  台词 {r['lineCount']} 句（约 {round(r['equivChars'])} 字）"
        if r["lineCount"]:
            sp = r["speech"]
            head += f"，耗时 {sp['lo']}~{sp['hi']}s，无台词留白约 {r['silentSeconds']}s"
        print(head)
        for item in r["lines"]:
            who = f"{item['who']}：" if item["who"] else ""
            print(f"  {who}「{short(item['line'])}」{item['lo']}~{item['hi']}s")
        for issue in r["issues"]:
            print(f"  {issue['level']}  {issue['msg']}")
        if not r["issues"]:
            print("  OK  节奏与台词密度合格")
    for issue in report["episodeIssues"]:
        print(f"\n【全集检查】{issue['level']}  {issue['msg']}")
    return 0


def _retime_shots(
    path: str,
    text: str,
    start: int,
    end: int,
    sid: str,
    shots: list[re.Match],
    new_total: int,
    write: bool,
) -> int:
    if new_total < len(shots):
        print(f"错误：{len(shots)} 个分镜压不进 {new_total}s（每镜至少 1 秒），请先合并分镜", file=sys.stderr)
        return 2
    old = [float(m.group(3)) for m in shots]
    scale = new_total / sum(old)
    raw = [max(1.0, s * scale) for s in old]
    ints = [max(1, int(math.floor(x))) for x in raw]
    rem = new_total - sum(ints)
    order = sorted(range(len(raw)), key=lambda i: raw[i] - ints[i], reverse=True)
    for idx in order[: max(0, rem)]:
        ints[idx] += 1
    while sum(ints) > new_total:
        cand = max((i for i, v in enumerate(ints) if v > 1), key=lambda i: ints[i] - raw[i])
        ints[cand] -= 1

    body = text[start:end]
    pieces = []
    pos = 0
    for m, sec in zip(shots, ints):
        pieces.append(body[pos : m.start()])
        pieces.append(f"{m.group(1)}{sec}{m.group(4)}")
        pos = m.end()
    pieces.append(body[pos:])
    new_body = "".join(pieces)
    new_text = text[:start] + new_body + text[end:]
    row_re = re.compile(r"^(\|\s*" + re.escape(sid) + r"\s*\|\s*)(\d+(?:\.\d+)?)(\s*(?:s|秒)?\s*\|)", re.M)
    new_text = row_re.sub(lambda m: f"{m.group(1)}{new_total}{m.group(3)}", new_text, count=1)

    diff = difflib.unified_diff(
        text.splitlines(keepends=True),
        new_text.splitlines(keepends=True),
        fromfile=path,
        tofile=path + "（重排后）",
    )
    sys.stdout.writelines(diff)
    if write:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_text)
        print(f"\n已写回 {path}")
    else:
        print("\n只打印 diff，确认无误后加 --write 写回。")
    return 0


def run_retime(target: str, new_total: float | None, write: bool) -> int:
    path, _, sid = target.partition("#")
    if not sid or new_total is None or new_total <= 0 or new_total != int(new_total):
        print("错误：用法为 --retime shots/E01.md#S02 --duration <整数秒>", file=sys.stderr)
        return 2
    with open(path, encoding="utf-8") as f:
        text = f.read()
    heads = list(SEG_HEAD_RE.finditer(text))
    idx = next((i for i, h in enumerate(heads) if h.group(1) == sid), None)
    if idx is None:
        print(f"错误：{path} 里没有 ## {sid}", file=sys.stderr)
        return 2
    start = heads[idx].end()
    end = heads[idx + 1].start() if idx + 1 < len(heads) else len(text)
    shots = list(SHOT_RE.finditer(text[start:end]))
    if not shots:
        print(f"错误：## {sid} 中未找到「分镜N：X秒」格式", file=sys.stderr)
        return 2
    return _retime_shots(path, text, start, end, sid, shots, int(new_total), write)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="电商短剧台词密度与镜头节奏双向校验")
    parser.add_argument("inputs", nargs="*", help="shots/E01.md 路径，或直接传多句台词")
    parser.add_argument("--duration", type=float, help="片段时长（秒）")
    parser.add_argument("--max-duration", type=float, help="模型单段时长上限（秒）")
    parser.add_argument("--min-duration", type=float, help="模型单段时长下限（秒）")
    parser.add_argument("--retime", help="按比例重排指定分镜段时码，例如 shots/E01.md#S02")
    parser.add_argument("--write", action="store_true", help="配合 --retime 直接写回文件")
    parser.add_argument(
        "--pacing-mode",
        default="standard",
        help="节奏档位：standard（默认 ≥3.0字/秒）或 contemplative（留白/治愈/默戏按 0.65×）",
    )
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)

    if args.retime:
        return run_retime(args.retime, args.duration, args.write)
    if not args.inputs:
        parser.print_help()
        return 2

    if len(args.inputs) == 1 and os.path.isfile(args.inputs[0]):
        return run_shots(
            args.inputs[0],
            args.max_duration,
            args.min_duration,
            args.json,
            pacing_mode=args.pacing_mode,
        )

    if args.duration is not None:
        lines, summary, issues = check_segment(
            args.inputs,
            args.duration,
            max_d=args.max_duration,
            min_d=args.min_duration,
            pacing_mode=args.pacing_mode,
        )
        if args.json:
            print(
                json.dumps(
                    {**summary, "lines": lines, "issues": [{"level": lv, "msg": m} for lv, m in issues]},
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0
        for item in lines:
            who = f"{item['who']}：" if item["who"] else ""
            print(f"{who}「{short(item['line'])}」{item['units']}，耗时[{item['lo']}s~{item['hi']}s]")
        for lv, m in issues:
            print(f"  {lv}  {m}")
        if not issues:
            print("  OK  节奏与台词密度合格")
        return 0

    for text in args.inputs:
        units, lo, hi = estimate_speech(text)
        print(f"「{short(text)}」{format_units(units)}，耗时[{lo}s~{hi}s]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
