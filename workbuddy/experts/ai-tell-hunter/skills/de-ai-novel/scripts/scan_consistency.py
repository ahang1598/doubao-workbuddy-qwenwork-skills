#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scan_consistency.py — F1 章内一致性扫描器（算法工程师专家配套 · v1.0）

定位：六轴 F 一致性轴的 F1 章内局部层（判据正本：references/six-axis.md 第二节）。
本脚本只产出【候选 + 行号定位】，不判违规——F 轴命中一律人工终判
（six-axis.md：F1 命中不新增拦截计数）。
命中判定纪律：候选命中后按 F1-x 判据复核：中间有物理改变动作/有意图标记 → 豁免。

用法:
    python scan_consistency.py <file.txt|file.md>          # 扫文件
    python scan_consistency.py --text "正文…"               # 直接扫文本
    python scan_consistency.py <file> --out report.txt      # 输出到文件

覆盖：
    F1-1 相邻重复（≥8 字、行距 ≤5 行）          → 全自动候选
    F1-2 数量/属性矛盾（同对象多值）            → 半自动候选（对象对齐需人工复核）
    F1-3 定指实体无铺垫（"那一页/那只/那本"型） → 半自动候选（自动回查前文是否有引入）
    F1-4 时序/因果倒错                          → 人工（本脚本输出无；提示走 F1-4 判据）
    F1-5 章内状态矛盾（亮/暗 开/关 满/空 对撞） → 半自动候选
    视角越界                                    → 人工（脚本无法判定，报告末尾提示）
纯 Python3 标准库，无第三方依赖。
"""

import argparse
import re
import sys
from difflib import SequenceMatcher

# ---------------- 段落/句切分 ----------------
CN_RE = re.compile(r"[\u4e00-\u9fa5]")

def load_lines(text):
    """保留非空行与其原始行号（空行/纯空白跳过，行号按原文记）。"""
    out = []
    for i, ln in enumerate(text.split("\n"), 1):
        if ln.strip():
            out.append((i, ln.strip()))
    return out


def split_sents(line):
    """按句界切句，返回去首尾空白的中文句片段（保留行内句界）。"""
    parts = re.split(r"(?<=[。！？…；])|\n", line)
    return [p.strip() for p in parts if p.strip()]


def line_dist(a, b):
    return abs(a - b)


# ---------------- F1-1 相邻重复 ----------------
MIN_REPEAT = 8           # ≥8 字连续重复
MAX_LINE_GAP = 5         # 两次出现行距 ≤5
MIN_CN_IN_MATCH = 6      # 重复串须含 ≥6 个汉字（滤纯标点/数字串）


def scan_f1_1(lines):
    """相邻 2–5 行内：①≥8 字连续子串重复 ②句首主干（≥4 字主谓起始）重复 → 候选。
    判定（six-axis F1-1）：重复+无变奏+无意图标记=违规；有递进/互文=豁免（人工判）。
    ②类针对"他进门…。他进门…"式主谓整块复写（连续子串常不足 8 字但结构重复）。"""
    cands = []
    sents = []  # (行号, 句文本)
    for ln_no, ln in lines:
        for s in split_sents(ln):
            if len(s) >= MIN_REPEAT:
                sents.append((ln_no, s))
    for i in range(len(sents)):
        li, si = sents[i]
        for j in range(i + 1, len(sents)):
            lj, sj = sents[j]
            if line_dist(li, lj) > MAX_LINE_GAP:
                continue  # 句子按行序递增，超出窗口即可截断后续
            m = SequenceMatcher(None, si, sj).find_longest_match(
                0, len(si), 0, len(sj))
            hit = None
            if m.size >= MIN_REPEAT:
                rep = si[m.a:m.a + m.size]
                n_cn = len(CN_RE.findall(rep))
                if n_cn >= MIN_CN_IN_MATCH:
                    hit = ("连续重复", rep)
            # 句首主干重复：保留标点比较句首，要求共同前缀中含停顿标点(，。！？…；:)或引号
            # ——即复写的是一个"完整停顿拍"（"他进门，…。他进门，…"），而非主语名词复用
            # （"甲哼…"vs"甲盯…"只同主语不同谓词，不算 F1-1）
            if hit is None:
                pre = 0
                for k in range(min(len(si), len(sj))):
                    if si[k] == sj[k]:
                        pre += 1
                    else:
                        break
                if pre >= 4:
                    pref = si[:pre]
                    n_cn = len(CN_RE.findall(pref))
                    has_pause = any(p in pref for p in "，。！？…；：\"“")
                    # 对白引导标签豁免：行首以引号开头的对白行，天然以"人名+动作+冒号"引导，
                    # 属说话引导格式而非内容复写（如 "甲说，"… "甲又说，"…）
                    speech_tag = (si.startswith(('"', '“')) and sj.startswith(('"', '“'))
                                  and n_cn <= 8) or re.match(
                        r'^[“"]?[\u4e00-\u9fa5]{1,4}(?:说|道|问|答|应|开口|接话|喊|骂|叹|笑)[，:：]', pref)
                    if n_cn >= 3 and has_pause and not speech_tag:
                        hit = ("句首主干重复", pref)
            if hit:
                kind, rep = hit
                cands.append((li, lj, kind, rep, si, sj))
    # 去重：同一 (行对, 类型, 重复串) 只留一次
    seen = set()
    uniq = []
    for c in cands:
        key = (c[0], c[1], c[2], c[3])
        if key not in seen:
            seen.add(key)
            uniq.append(c)
    return uniq


# ---------------- F1-2 数量 / 属性矛盾 ----------------
# 只留实物量词：时间/金额单位(年月天岁点元角分)在不同事件/不同对象间天然多值（"十年前/三十年前"），
# 同 key 多值几乎必为正常叙述，剔除防误报。实物量词近距多值才有"同一对象数量矛盾"的嫌疑。
_QUANT_CLS = "个只张把件封台辆页层间座扇条根块栋本份家处双对段篇根支滴颗枚名位"
NUM_Q = re.compile(
    "([零一二两三四五六七八九十百千万半0-9]+)([" + _QUANT_CLS + "]([\u4e00-\u9fa5]{0,4}))")

# 属性对立对：机器无法可靠判定"对象归属"（黑霉 vs 脸色白会跨对象误配），
# v1.0 不自动配对属性词——属性矛盾(F1-2 第二类)列入人工项，靠人按判据复核。
ATTR_PAIRS = []  # 保留声明，留待未来对象解析增强后再启用
ATTR_OBJ_RANGE = 6
MAX_OBJ_GAP = 1500  # 同对象两个属性出现的最远字符距离（超出不报，避免全书级误配）
MAX_NUM_GAP = 400    # 数量对撞的距离窗口：仅近距（同一场景内）多值才可能是同一对象矛盾


def scan_f1_2(lines):
    """同对象数量多值 → 候选。判定（six-axis F1-2）：中间有改变动作（撕/换/改/关/开/修/丢/捡…）=豁免。
    v1.0 说明：只做【数量对撞】（数字+量词+对象名 可字符串对齐，可靠）；
    颜色/尺寸/材质等属性矛盾因机器判不了对象归属、跨对象误配率高，移交人工项复核（见报告尾）。"""
    full = "\n".join(ln for _, ln in lines)
    cands = []
    # ---- 数量：数字+量词+对象名（含"半"：半个字 vs 四个字 型）----
    num_map = {}
    for m in NUM_Q.finditer(full):
        num, q_and_obj = m.group(1), m.group(2)
        if len(q_and_obj.strip()) < 1:
            continue
        num_map.setdefault(q_and_obj, []).append((m.start(), num, m.group(0)))
    for key, occ in num_map.items():
        occ_sorted = sorted(occ, key=lambda x: x[0])
        vals = sorted(set(n for _, n, _ in occ_sorted))
        if len(vals) < 2:
            continue
        # 近距内出现多值才报；同一 key 只报首对（避免"四个字/两个字/六个字"连环轰炸）
        first = None
        for a in range(len(occ_sorted)):
            for b in range(a + 1, len(occ_sorted)):
                if (occ_sorted[b][0] - occ_sorted[a][0] <= MAX_NUM_GAP
                        and occ_sorted[a][1] != occ_sorted[b][1]):
                    first = (occ_sorted[a], occ_sorted[b])
                    break
            if first:
                break
        if first:
            pa, pb = first
            cands.append(
                (pa[0], pb[0],
                 f"数量'{key}'（共 {len(occ_sorted)} 处、值 {vals}）", pa[2], pb[2]))
    # 去重（同一位置对只留一次）
    seen = set()
    uniq = []
    for pa, pb, kind, ctxa, ctxb in cands:
        key = (min(pa, pb), max(pa, pb), kind)
        if key not in seen:
            seen.add(key)
            uniq.append((pa, pb, kind, ctxa, ctxb))
    return uniq


# ---------------- F1-3 定指无铺垫 ----------------
# 定指实物量词（时间词 天/次/回/晚 易与"那天/那次"叙述起点混，剔除防噪声）
DEICTIC = re.compile(r"那(?:一)?(个|只|张|把|本|封|台|辆|页|层|间|扇|座|条|根|块|件|份|家|处)")
# 引入标记（收窄版 2026-09-05）：只认"一+量词"不定指 或 感官/动作引入动词；
# 位置词（桌上/门口/手里/柜/盒/包/袋/箱）不算引入——实体在柜里不等于"已向读者引入"
INTRO_PAT = re.compile(r"一(?:个|只|张|把|本|封|台|辆|页|层|间|扇|座|条|根|块|件|份|家|处)|"
                       r"看见|看到|摸到|闻到|掏出|摸出|抽出|翻开|打开|传来|走进|进来|拿出|取出|递过|放下一|"
                       r"拿出|翻出|找见|翻到|拾起|捡起|拉开|掀开|拧开|拆开")
LOOKBACK = 3000  # 回查前文窗口


def _in_quote(full_text, pos):
    """pos 是否落在引号区间内（引号内的定指＝角色对话语境，说话人本就知道 → 豁免）。"""
    in_q = False
    i = 0
    for m in re.finditer(r'[“"『「]|[”"』」]', full_text):
        if m.start() > pos:
            break
        in_q = not in_q
    return in_q


def scan_f1_3(full_text):
    """'那个本子/那一页/那封信' 定指 → 回查前文 LOOKBACK 内是否出现过该对象词本体（或"一+量词"引入）。
    无 → 候选（疑似无铺垫登场）。判定（six-axis F1-3）：前文已出现过/说话人本就知道 = 豁免。
    半自动：仅按对象词词面回查，识别不了"内容级铺垫缺失"（如某页内容被直接翻到），那类靠人工项兜底。
    引号内定指豁免：对话里角色说"那个人/那封信"＝说话人语境，他本就知道，不算凭空登场。"""
    cands = []
    for m in DEICTIC.finditer(full_text):
        if _in_quote(full_text, m.start()):
            continue  # 对话内定指：说话人已知语境，豁免
        q = m.group(1)
        # 量词后的对象词（紧邻汉字，最多 2 字；避免把动词/方位接续抓进来）
        tail = full_text[m.end():m.end() + 2]
        obj = ""
        for ch in tail:
            if CN_RE.match(ch):
                obj += ch
            else:
                break
        # 回查窗口
        s = max(0, m.start() - LOOKBACK)
        prev = full_text[s:m.start()]
        if obj:
            introduced = (obj in prev) or INTRO_PAT.search(prev)
        else:
            introduced = INTRO_PAT.search(prev)
        if not introduced:
            snippet = full_text[max(0, m.start() - 16):m.end() + 16].replace("\n", " ")
            cands.append((m.start(), m.group(0), obj, snippet))
    return cands


# ---------------- F1-5 状态矛盾：对象×方向 对撞表 ----------------
# 对象词（地点/物件/光源载体）与其后 10 字内的方向信号词配对，同对象近距出现相反方向 → 候选。
# 例：「屋里灯全关着」 vs 「屋里透出一点微光」→ 对象"屋里" 负(关) vs 正(微光) = F1-5 反例。
# 匹配策略：先抓复合光源词（路灯/车灯/烛火…两字以上），其内部不再计单字"灯/火"，防跨对象误配
# （"路灯忽明忽暗" vs "车灯灭了" 是两盏不同的灯，不得配成一对）。
STATE_OBJ_WORDS = ["屋里", "房间", "窗外", "屋内", "屋外", "院子里", "走廊里", "楼道里",
                   "路灯", "车灯", "电灯", "台灯", "壁灯", "街灯", "烛火", "蜡烛", "火苗",
                   "电视", "电脑", "屏幕", "手机屏"]
SINGLE_OBJ = ["灯", "火"]  # 单字词，仅当不在复合词内才算命中
POS_SIGNAL = ["亮着", "亮堂", "开着", "开着灯", "点着", "透出", "微光", "有光", "光亮",
              "灯光", "照进", "白日", "亮"]
NEG_SIGNAL = ["全关", "关着", "暗", "一片黑", "灭", "熄", "没开", "漆黑", "黑着", "关灯",
              "昏", "黑"]
STATE_LOOKAHEAD = 10  # 对象词后视窗（字符）
MAX_OBJ_GAP = 1500    # 同对象两次命中的最远距离


def _collect_state_hits(full):
    """对象词命中（复合词优先，单字词跳过已覆盖区间）。返回 [(start, 对象词, 方向, 信号词), ...]"""
    covered = []  # 复合词命中区间 [(start, end)]
    hits = []
    for obj_w in STATE_OBJ_WORDS:
        for m in re.finditer(re.escape(obj_w), full):
            covered.append((m.start(), m.end()))
    # 单字词：位置不在任何复合区间内才算
    for obj_w in SINGLE_OBJ:
        for m in re.finditer(re.escape(obj_w), full):
            inside = any(s <= m.start() < e for s, e in covered)
            if inside:
                continue
            covered.append((m.start(), m.end()))
    # 统一判方向
    for s, e in covered:
        # 找到对应词（从 full 取回文本匹配 STATE_OBJ_WORDS/SINGLE_OBJ 最长的）
        obj_w = max((w for w in STATE_OBJ_WORDS + SINGLE_OBJ
                     if full[s:e] == w or full[s:s + len(w)] == w),
                    key=len, default=full[s:e])
        seg = full[e:e + STATE_LOOKAHEAD]
        pos = [p for p in POS_SIGNAL if p in seg]
        neg = [p for p in NEG_SIGNAL if p in seg]
        if pos and not neg:
            hits.append((s, obj_w, "+", pos[0]))
        elif neg and not pos:
            hits.append((s, obj_w, "-", neg[0]))
        # pos+neg 同时出现（如"灯关着，屋里一片黑"）→ 归负（"关着"占先判定）
        elif neg:
            hits.append((s, obj_w, "-", neg[0]))
    return hits


def scan_f1_5(lines):
    """同对象近距出现相反状态（正/负信号）→ 候选。判定（six-axis F1-5）：
    中间有状态改变动作 = 豁免（开灯又关灯正常）；光有合法来源（窗/烛火/天光）也豁免。"""
    full = "\n".join(ln for _, ln in lines)
    hits = _collect_state_hits(full)
    cands = []
    for a in range(len(hits)):
        for b in range(a + 1, len(hits)):
            h1, h2 = hits[a], hits[b]
            if h1[1] != h2[1]:
                continue
            if abs(h1[0] - h2[0]) > MAX_OBJ_GAP:
                continue
            if h1[2] != h2[2]:
                s1 = full[max(0, h1[0] - 12):h1[0] + STATE_LOOKAHEAD + 12].replace("\n", " ")
                s2 = full[max(0, h2[0] - 12):h2[0] + STATE_LOOKAHEAD + 12].replace("\n", " ")
                cands.append((h1[0], h2[0],
                              f"状态'{h1[1]}':{h1[2]}({h1[3]}) ↔ {h2[2]}({h2[3]})",
                              s1, s2))
    # 去重（位置对唯一化）
    seen = set()
    uniq = []
    for pa, pb, kind, ctxa, ctxb in cands:
        key = (min(pa, pb), max(pa, pb))
        if key not in seen:
            seen.add(key)
            uniq.append((pa, pb, kind, ctxa, ctxb))
    return uniq


# ---------------- 报告 ----------------
def pos_to_line(full_text, pos):
    return full_text.count("\n", 0, pos) + 1


def main():
    ap = argparse.ArgumentParser(description="F1 章内一致性扫描器（候选定位，人工终判）")
    ap.add_argument("file", nargs="?", default=None)
    ap.add_argument("--text", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.file and args.text:
        print("错误：file 与 --text 只能二选一", file=sys.stderr)
        sys.exit(1)
    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            text = f.read()
        src = args.file
    elif args.text:
        text = args.text
        src = "--text 输入"
    else:
        ap.print_help()
        sys.exit(1)

    full_text = text
    lines = load_lines(text)
    L = []
    L.append("=" * 64)
    L.append(f"F1 章内一致性扫描报告（候选定位版 v1.0）｜来源: {src}")
    L.append(f"正文总行数(非空): {len(lines)}")
    L.append("=" * 64)
    L.append("说明: F 轴机器只出【候选+行号】，判定一律人工终判（six-axis.md）。")
    L.append("      中间有改变动作/有意图标记/前文已出现 → 豁免；无 → 违规。")

    # F1-1
    L.append("\n【F1-1 相邻重复（≥8字连续 或 句首主干≥4字 / 行距≤5）】")
    f11 = scan_f1_1(lines)
    if not f11:
        L.append("  ✓ 未检出相邻重复候选")
    for li, lj, kind, rep, si, sj in f11[:20]:
        L.append(f"  ⚠ L{li} 与 L{lj} {kind}「{rep}」")
        L.append(f"      L{li}: …{si[:40]}…")
        L.append(f"      L{lj}: …{sj[:40]}…")
        L.append(f"      复核: 有意复沓/母题递进=豁免(亮点)；无变奏重复=违规必改(F1-1)")
    if len(f11) > 20:
        L.append(f"  … 其余 {len(f11)-20} 条略，详见全文")

    # F1-2
    L.append("\n【F1-2 数量矛盾候选（同对象多值；属性矛盾走人工项）】")
    f12 = scan_f1_2(lines)
    if not f12:
        L.append("  ✓ 未检出数量/属性对撞候选")
    for pa, pb, kind, ctxa, ctxb in f12[:15]:
        L.append(f"  ⚠ {kind}：L{pos_to_line(full_text, pa)}「…{ctxa}…」"
                 f" ↔ L{pos_to_line(full_text, pb)}「…{ctxb}…」")
        L.append(f"      复核: ①两处是否同一对象？不同对象各自成数=正常 ②同一对象：中间有撕/换/改等物理动作=豁免；无=违规(F1-2)")
    if len(f12) > 15:
        L.append(f"  … 其余 {len(f12)-15} 条略")

    # F1-3
    L.append("\n【F1-3 定指实体无铺垫候选（'那个本子/那一页/那封信'）】")
    f13 = scan_f1_3(full_text)
    if not f13:
        L.append("  ✓ 未检出定指无铺垫候选")
    for pos, kw, obj, snip in f13[:15]:
        L.append(f"  ⚠ L{pos_to_line(full_text, pos)} 定指「{kw}{obj}」前 "
                 f"{LOOKBACK//1000}k 字内未见对象词本体{'/引入标记' if len(obj)<2 else ''}")
        L.append(f"      …{snip}…")
        L.append(f"      复核: 前文曾出现该实体/说话人本就知道=豁免；凭空登场=违规(F1-3)；"
                 f"若实体在前章已铺垫则属 F2 跨章，本脚本单文件视角查不到，按主线表核")
    if len(f13) > 15:
        L.append(f"  … 其余 {len(f13)-15} 条略")

    # F1-5
    L.append("\n【F1-5 章内状态矛盾候选（亮↔暗 开↔关…）】")
    f15 = scan_f1_5(lines)
    if not f15:
        L.append("  ✓ 未检出状态对撞候选")
    for pa, pb, kind, ctxa, ctxb in f15[:15]:
        L.append(f"  ⚠ L{pos_to_line(full_text, pa)}「…{ctxa}…」"
                 f" ↔ L{pos_to_line(full_text, pb)}「…{ctxb}…」({kind})")
        L.append(f"      复核: 中间有状态改变动作=豁免；无=违规(F1-5)")
    if len(f15) > 15:
        L.append(f"  … 其余 {len(f15)-15} 条略")

    # F1-4 + 视角越界 + 属性矛盾：人工项
    L.append("\n【人工项（脚本无法覆盖，须人肉过判据）】")
    L.append("  F1-2 属性矛盾: 同一对象的颜色/尺寸/材质前后不一致（机器判不了对象归属，人工按判据查）")
    L.append("  F1-4 时序/因果倒错: 被引用的台词/事件在文本中出现晚于引用位置且未标倒叙")
    L.append("        ——检查: 引用者是否当事人/是否明示倒叙；只有'不可能知道'才违规。")
    L.append("  视角越界(F1-5后半): 是否写出主角不在场/看不见的内容（检查每个场景的POV归属）。")

    L.append("\n【判定要求】")
    L.append("  每条候选按 F1-x 判据给出: 违规 / 豁免(有改变动作·有意图标记·前文已现) / 边缘")
    L.append("  判定表: | 行号 | 原文 | F1-x | 判定 | 改法 |")
    L.append("=" * 64)
    report = "\n".join(L)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"报告已写入: {args.out}")
    else:
        print(report)


if __name__ == "__main__":
    main()
