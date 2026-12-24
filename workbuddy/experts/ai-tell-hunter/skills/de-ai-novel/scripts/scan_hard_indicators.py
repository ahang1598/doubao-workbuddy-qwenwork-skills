#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scan_hard_indicators.py — 去 AI 味硬指标扫描器（算法工程师专家配套 · 融合版 v3.2）

融合来源：2026-09-04 一次性基线——作者 AI味九类清单/硬指标 grep 谱系
＋ 扫描器启发式（引号豁免/否定收尾⑧族/排比叠词/画面优先/章末钩子词表/画面感指标）。
v3.2（2026-11-05）：画面感指标由「目标≥4/千字」单向下限改为**区间**；新增**因果指标**
（因果连词密度，仅计数）与画面—因果失衡双向提示。理由：单向下限会诱导拿因果的位置换画面，
导致「画面强、代入弱」——读者算不下去。判据正本见 references/causality-chain.md。
此后本脚本在本包内独立演进，教训沉淀经 user_rules.json 增补。

定位机器命中点，判定交给专家/作者（语境豁免：引号内对白、独立独白、作者明示豁免）。

用法:
    python scan_hard_indicators.py <file.txt|file.md>          # 扫文件
    python scan_hard_indicators.py --text "正文…"               # 直接扫文本
    python scan_hard_indicators.py <file> --out report.txt      # 输出到文件

自定义规则反哺:
    同目录 user_rules.json:
        { "rules": [ { "name": "规则名", "pattern": "正则", "level": "block|warn|info", "note": "教训说明" } ] }
    每次运行自动合并内置规则 + user_rules.json。
    纯 Python3，无第三方依赖。
"""

import argparse
import json
import math
import os
import re
import sys

# ---------------- 内置硬指标规则 ----------------
# level: block=硬违规须处理  warn=需语境判定  info=提醒人工复核

BUILTIN_RULES = [
    # 1. 破折号
    {"name": "双破折号(--X--)", "pattern": r"——[^——\n]{1,40}——",
     "level": "block", "note": "双破折号必改；对话打断/结巴可豁免"},
    # 2. 否定式无画面句（作者全族）
    {"name": "不像…", "pattern": r"不像", "level": "block",
     "note": "改写为普通比较或直接陈述"},
    {"name": "从来不是…", "pattern": r"从来不是", "level": "block",
     "note": "改普通否定（神话不是童话）"},
    {"name": "否定对比 不是X是Y", "pattern": r"不是[^。\n]{1,20}是",
     "level": "block", "note": "直接说肯定面或拆两句"},
    {"name": "先否定再肯定 哪里是…分明是", "pattern": r"哪里是[^。\n]{1,20}分明是",
     "level": "block", "note": "A反问+陈述 / B短句拆分 / C直接陈述+转折"},
    {"name": "与其说…不如说", "pattern": r"与其说[^。\n]{1,20}不如说",
     "level": "block", "note": "同上，按 A/B/C 改写"},
    {"name": "不只是/不仅仅", "pattern": r"不只是|不仅仅",
     "level": "block", "note": "改'除了X还有Y'或并成一句"},
    {"name": "对比否定三连 不再是…也不是", "pattern": r"不再是[^。\n]{1,20}也不是[^。\n]{1,30}它是",
     "level": "block", "note": "'不再是…也不是…它是…'复发句式，改直接陈述"},
    # 3. 定性/绕弯
    # 注：被/很/发 不在内置逐行规则内——它们走"叙述层(引号外)专用扫描"(scan_narrative_layer)，
    #     引号内对白天然豁免。
    {"name": "仿佛/似乎/像是 绕弯比喻", "pattern": r"仿佛|似乎|像是",
     "level": "warn", "note": "删比喻词直转陈述，或保留1处真比喻"},
    # 4. 特征20 族（作者裁决禁项）
    {"name": "身体信号模板(20①)", "pattern": r"指尖发白|指节收紧|手心出汗",
     "level": "block", "note": "AI高频模板，改眼神/喉线/肩线/全身动作"},
    {"name": "极致夸张参照(20⑦)", "pattern": r"比自己的名字还|比亲妈还|比命还[^\s，。]{1,4}|比天还",
     "level": "block", "note": "'比X还Y'型；替换物须是事实/动作/画面，不许另一修辞顶上"},
    {"name": "生化书面夸张(20/27)", "pattern": r"得不像话|得没边|得离谱",
     "level": "block", "note": "评价性夸张无画面，改行话+具体现象"},
    {"name": "抽象比喻词 焊死/锁死(20⑨)", "pattern": r"焊死的|锁死的|像有人故意",
     "level": "warn", "note": "抽象概念词+多余比喻，改具体说法"},
    {"name": "声音定性(九类7)", "pattern": r"声音(低下去|压低了|沉下去)", "level": "warn",
     "note": "改气声/语速/停顿量化"},
    {"name": "物态身世补语(20⑪)", "pattern": r"洗得泛白|旧得发黄|磨得发亮|洗得发白",
     "level": "block", "note": "X得Y被动状态公式贴标签；改主角视角动作/旁观者反应"},
    # 4.5 特征28/C20（2026-09-04 作者裁决）：结构候选启发式，仅 WARN 定位；判据正本见 style-layer 特征28
    {"name": "物品介绍句式/重心错位(特征28/C20)", "pattern": r"是[^，。！？\n]{2,20}的，[^，。！？\n]{0,16}最[^，。！？\n]{1,5}的一(?:件|个|只|台|条|身|双|份|样|张|把)",
     "level": "warn", "note": "结构候选非定论：'物＋是＋X的，…最…的一…'=动作性定语被压成补充+平淡属性占句末。同句式可正例(句末情绪占尾重如'怕受潮'则豁免)。人工判：这句在介绍物品还是在演人？改法见 style-layer-27 特征28"},
    # 5. 频控
    {"name": "时间调度词", "pattern": r"第一周|第二周|本周|下周|上周|这周",
     "level": "block", "note": "正文叙述层禁时间调度词，跳脱沉浸"},
    {"name": "最X的 堆叠", "pattern": r"最[^\s，。！？；、\n]{1,3}的", "level": "warn",
     "note": "每段最多1处"},
    # 6. 叠词节拍句式（一X一X[地/的]Y）
    {"name": "叠词节拍(一X一X)", "pattern": r"一([\u4e00-\u9fa5])一\1(?:地|的)?[\u4e00-\u9fa5]{0,3}",
     "level": "info", "note": "一行一行地滚/一圈一圈地转；单章复用须审视"},
]

# 需要计数报告的词
COUNT_PATTERNS = [
    {"name": "破折号 ——（含半角--变体）", "pattern": r"——|--"},
    {"name": "感叹号 !", "pattern": r"！"},
    {"name": "省略号 …", "pattern": r"…|\.\.\."},
]

# ── 频控词表（2026-09-08 实战沉淀 · 参考计数非拦截）────────────
# 铁律 10：参考计数不设 block，样本待校准；输出计数由作者人工判。
FREQ_STILL_WORDS = ["死寂", "一片寂静", "空气一滞", "空气凝滞", "安静下来", "沉默"]
FREQ_EMO_WORDS = ["怒火翻涌", "怒火中烧", "气息一滞", "双目赤红", "心头一紧"]
FREQ_STILL_LIMIT = 2   # 静场族：单章叙述层限 ≤2 处（特征24 氛围单点复用）
FREQ_EMO_LIMIT = 1     # 情绪模板：同章限 ≤1 处（第 2 次起=模板惯性）

# 章末升华腔提醒词
END_SUSPECT_WORDS = ["也许", "或许", "这就是", "原来", "终于明白", "命运", "意义", "答案", "其实", "如此而已"]
END_SUSPECT_RANGE = 180  # 只看末尾 N 字符

# 章末钩子信号词（正词表：末3行含其一 → 判定可能有钩子；无 → 提示人工确认）
HOOK_WORDS = ["明天", "后天", "柜子", "查", "还没", "没查清", "不知道", "？", "等", "钥匙",
              "消息", "忽然", "顿住", "装着什么", "到底", "谁", "为什么", "钥匙", "门"]

# 画面感指标词表（统计用，非拦截）
SENSE_WORDS = ["看见", "看到", "余光", "视线", "目光", "听见", "听到", "声音", "闻到", "气味",
               "香味", "触到", "指尖", "掌心", "尝到", "味道", "嗡", "响", "亮", "暗"]

# 因果连接词表（2026-11-05 增补 · 仅计数，非拦截；铁律10：样本待校准，不设 block）
# 用途：查「因果被画面挤掉」。事件因果（因为/由于/所以…）属 L1/L2，允许直陈，不应被当论证句式清零。
CAUSAL_WORDS = ["因为", "由于", "所以", "因此", "于是", "因而", "导致", "怪不得", "才知道"]

# 参照刻度（处/千字）。**未过读数准入**——无独立标注、无标注者间不一致率、未测换参数翻转，
# 按读数准入元规则：只可看趋势，不得作判据、不得进否决项。
# 原「感官目标≥4/千字」是单向下限配额，会诱导拿因果的位置换画面，2026-11-05 改为双侧刻度。
# 真正的质量判定走人工件：画面四关口＋ causality-chain.md §四 三问。
SENSE_RANGE = (2.0, 7.0)
CAUSAL_RANGE = (0.5, 4.0)
LABEL_WORDS = ["带着冷意", "眼里闪过", "意味深长", "语气里带着", "恰到好处", "很得体", "笑得很",
               "心里清楚", "暗自庆幸", "心头一紧", "鼻子一酸", "心里一沉"]
ABS_WORDS = ["紧张", "压抑", "凝重", "冷意", "暖意", "敌意", "嘲讽", "不屑", "意味深长", "空气都"]

# 行首引号闭合后同句尾随的说话人/动作词（画面优先检测）
DIALOGUE_TAIL_VERBS = re.compile(
    r"(说|道|问|应|答|开口|接话|凑|抬|看|指|点|摇头|点头|笑|哼|咬|喝|放|收|递|顿|停|转|走|坐|站|靠|"
    r"敲|瞥|盯|伸|摸|攥|打了个|眯|挠|推|嗤|撇嘴|嘀咕|皱眉|瞪|啧|咂|抿|挑|探|缩|搓|拍|叹|扫|瞟|"
    r"咧嘴|耸肩|招手|摆手|挥手|抬头|低头|回身|转身|伸手|插嘴|接话|来了兴致|来了兴趣|来了精神|"
    r"挂断|抄起|抓起|端起|嘬|啃|剥|咳嗽|叹气)")

# 引号内文本（用于叙述层豁免扫描）：中文引号 或 英文双引号/单引号
QUOTE_RE = re.compile(r'“[^”]*”|“[^”]*$|“[^”]*|"[^"]*"|\'[^\']*\'')

# ── ⑧族上下文判定（2026-09-05 · 细则正本 style-layer 特征20-⑧）──
# 全族命中模式：'没+言语动作'（没再接话/没说话/没有开口…）＋ 等不到下文/没有回头/没把后半句说出来
NEGTAIL_PAT = re.compile(
    r"没[有再]?(?:说|问|开口|出声|接话|答话|解释|多想|吭声)|等不到下文|没有回头|没把后半句说出来")

# 承接判定词表：命中之后若出现以下任一类 → 视为"画面/动作/对白随后就到"＝节拍器豁免
NEGTAIL_FOLLOW_ACTIONS = [
    "移开", "目光", "视线", "停住", "顿住", "转身", "背过", "低头", "抬头", "垂下",
    "望", "看", "瞥", "盯", "扫", "攥", "捏", "握", "抓", "端", "递", "放", "收",
    "走", "坐", "站", "推", "按", "翻", "合", "点", "摇", "叹", "笑", "哼", "咳",
    "揉", "搓", "抿", "咬", "灌", "喝", "搁", "拿", "够", "摸", "开", "关", "响",
    "敲", "脚步", "起身", "坐下", "开口", "出声", "说", "道", "问", "答", "接", "补了",
    # 感官/氛围画面承接（听觉/视觉画面也可作替代画面）
    "雨声", "声响", "声音", "灯光", "光影", "窗", "钟", "风", "脚步声",
]
NEGTAIL_FOLLOW_DIALOG = re.compile(r'[“"『「]')
# 句界后若以纯抽象直述开头 → 视为悬空句候选（无画面承接）
NEGTAIL_ABSTRACT = ["空气", "沉默", "安静", "寂静", "气氛", "氛围", "世界", "时间", "一切", "什么也没"]
NEGTAIL_WINDOW = 12  # 同句逗号后承接判定窗口（字符）
NEGTAIL_NEXT_SENT = 90  # 跨句承接判定窗口（字符）


def judge_negtail_follow(after):
    """⑧族命中后承接判定。返回 'exempt'(有画面/动作/对白承接=豁免) 或 'suspicious'(悬空候选)。
    after = 命中点之后的原文片段。
    规则（细则正本 style-layer 特征20-⑧，2026-09-05）：
      1) 命中后同句逗号后 12 字内出现动作词/对白引号 → 豁免（"没接话，他移开目光…"）；
      2) 命中后即以句界收束（悬空句形态）→ 只看【紧邻的下一拍】（句界后首个分句 ~34 字）：
         含动作/对白/感官画面 → 豁免（"他没接话。主角把碗推过去…"跨句承接）；
         纯抽象直述开头/空 → suspicious（真悬空句候选）；只看下一拍不再后扫——隔了几拍才出现的
         动作（"他没接话。……换场景……他转身走了"）不构成承接，仍算悬空；
      3) 命中后 90 字内无句界（同句仍在铺陈）→ 作者还在写停顿拍，豁免。
    """
    probe = after[:NEGTAIL_NEXT_SENT]
    # 1) 同句逗号后 / 紧接对白
    seg = probe[:NEGTAIL_WINDOW]
    if NEGTAIL_FOLLOW_DIALOG.search(seg) or any(a in seg for a in NEGTAIL_FOLLOW_ACTIONS):
        return "exempt"
    # 2) 悬空句形态：命中点后即句界
    m = re.search(r"[。！？…；;]", probe)
    if m and m.start() <= 2:
        nxt = probe[m.end():]
        # 只看紧邻下一拍（首个分句，~34 字内），不跨拍扫描
        nxt_first = re.split(r"[。！？…；;]", nxt, maxsplit=1)[0][:34]
        if not nxt_first.strip():
            return "suspicious"  # "他没接话。" 纯悬空
        if NEGTAIL_FOLLOW_DIALOG.search(nxt_first) or any(a in nxt_first for a in NEGTAIL_FOLLOW_ACTIONS):
            return "exempt"  # 下一拍即画面/对白承接
        # 下一拍既无动作词/对白/感官佐证 → 悬空候选（warn 级人工复核）
        return "suspicious"
    # 3) 无句界收束 → 停顿拍仍在铺陈
    return "exempt"

# ── 第三层：统计信号（2026-09-04 源自作者识别层数据集 v1.3）──────────
# 2026-10-05 定位修正：本层由「疑似判定佐证」下调为「风格画像」——只描述长相，
# 不参与违规标记（不进 block/warn 计数、不做"≥2 项异常"式标记）。
# 依据：本机 37 文件复跑（4 组人类 + 3 份 AI + 2 组自稿），原 v3.1 三警戒线不复现
# （AI 全不触发＝漏报，人类反触发＝误报）。根因：阈值标定于"均匀型 AI"，
# 现代 AI（尤经"去 AI 味"提示）已碎句碎段参差，统计层追不上该漂移。
# ⇒ 常量改名为 STAT_REF_*（参考值，非警戒线），仅用于与参考区间对照。
MIN_SAMPLE = 200          # 低于此字数不计算统计信号
MIN_SENTS = 5             # 低于此句数不计算
# 参考值（描述用，非警戒线）：
STAT_REF_CV = 0.60         # 句长 CV 参考中点；实测 人 0.55–0.85 / AI 0.66–1.54（不分离）
STAT_REF_BURST = -0.25     # Burstiness 参考；实测 人 −0.08~−0.29 / AI −0.08~−0.21（不分离）
STAT_TTR_AI = 0.50        # 【已停用判定】仅保留兼容；改用下方 STTR-sd
STAT_STTR_WINDOW = 1000   # STTR 分块窗口（字）
STAT_REF_STTR_SD = 0.030  # STTR-sd 参考；实测 人 0.009–0.031 / AI 0.027–0.034（不分离）
STAT_STTR_MIN_BLOCKS = 2  # 少于此块数不计算（即需 ≥2000 字）
# 段落 CV（2026-10-05 新增）：段落长短的离散度。实测 人 0.53–0.65 / AI 0.81–0.87
# ——本语料中唯一有分离度的量，但方向与"AI=均匀"直觉相反（衡量"碎段化写法"），
# 且自稿也 0.76–0.80 → 只作"风格差异"参考，不得当"AI 味"用。
STAT_PARA_CV_MIN_PARAS = 3
# 对话占比（2026-10-05 新增）：引号内字数 / 正文字数。实测 人 10–36% / AI 17–31%（不分离），
# 只作画像，不判"健康/不健康"（健康区间是平台口味）。
STAT_DIALOG_MIN_CHARS = 500
# ── 兼容别名（旧常量名，供外部引用；新代码请用 STAT_REF_*）──
STAT_CV_AI = STAT_REF_CV
STAT_BURST_AI = STAT_REF_BURST
STAT_STTR_SD_AI = STAT_REF_STTR_SD


def load_user_rules(base_dir):
    """加载同目录 user_rules.json 的自定义规则。"""
    path = os.path.join(base_dir, "user_rules.json")
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        rules = data.get("rules", [])
        for r in rules:
            r.setdefault("level", "block")
            r.setdefault("note", "自定义教训规则")
            r.setdefault("span", "line")  # line=逐行(默认) whole=叙述层全文(跨断行)
        return rules
    except Exception as e:
        print(f"[!] user_rules.json 解析失败（已忽略）: {e}", file=sys.stderr)
        return []


def strip_quotes(text):
    """剔除引号内容（对白豁免），仅留叙述层。"""
    return QUOTE_RE.sub("", text)


def scan_text(text, rules):
    """逐行跑内置+自定义规则。返回 [(line_no, snippet, rule_name, level, note), ...]
    span=whole 的规则在叙述层(引号外)扁平串上跑（删换行，跨断行句命中），
    回映原文行号——用于被段落换行截断的句式（如"若不是…办公桌，"换行"他早已…"）。
    """
    hits = []
    lines = text.split("\n")
    for i, line in enumerate(lines, 1):
        for rule in rules:
            if rule.get("span") == "whole":
                continue  # whole 规则集中跑，避免逐行重复
            try:
                for m in re.finditer(rule["pattern"], line):
                    start = max(0, m.start() - 12)
                    end = min(len(line), m.end() + 12)
                    snippet = line[start:end].replace("\t", " ")
                    hits.append((i, snippet, rule["name"], rule["level"], rule["note"]))
            except re.error as e:
                print(f"[!] 规则正则错误 {rule.get('name')}: {e}", file=sys.stderr)
    # whole 规则：原文扁平串（去换行保留引号）匹配 → 行号精确回映。
    # 跨断行句命中优先于对白豁免（此类句式在对白中几乎不出现，note 提示人工复核豁免）。
    whole_rules = [r for r in rules if r.get("span") == "whole"]
    if whole_rules:
        flat = []
        flat_line = []
        for ln_no, line in enumerate(text.split("\n"), 1):
            for ch in line:
                flat.append(ch)
                flat_line.append(ln_no)
        flat_s = "".join(flat)
        for rule in whole_rules:
            try:
                for m in re.finditer(rule["pattern"], flat_s):
                    ln = flat_line[m.start()] if m.start() < len(flat_line) else (flat_line[-1] if flat_line else 1)
                    s = max(0, m.start() - 16)
                    e = min(len(flat_s), m.end() + 16)
                    hits.append((ln, flat_s[s:e], rule["name"], rule["level"], rule["note"]))
            except re.error as err:
                print(f"[!] 规则正则错误 {rule.get('name')}: {err}", file=sys.stderr)
    return hits


def scan_narrative_layer(text):
    """叙述层(引号外)专用检：被/很 + 否定收尾族（⑧）+ 发字计数。返回 [(snippet, name, level, note), ...]"""
    out = strip_quotes(text)
    hits = []
    # '发' 字仅计数（作者 scan_chapter 口径：报数字由人看），不逐条展开
    n_fa = len(re.findall(r"发", out))
    # ---- ⑧族上下文判定（2026-09-05 落地，细则见 style-layer 特征20-⑧）----
    # 判定顺序：命中后是否紧接画面/动作/对白承接（同句逗号后 或 独立下一拍）＝豁免；
    # 仅"悬空句"（句号即止且下一拍非画面承接）报 warn（人工复核，不再直接 block）。
    for m in NEGTAIL_PAT.finditer(out):
        after = out[m.end():m.end() + 90]
        verdict = judge_negtail_follow(after)
        if verdict == "exempt":
            continue  # 节拍器写法：画面/动作/对白随后就到，豁免不报
        snippet = out[max(0, m.start() - 10):m.end() + 18].replace("\n", " ")
        hits.append((snippet, "否定收尾族(20⑧)", "warn",
                     "疑似悬空句（'没+言语动作'后无画面承接）。复核：若后文有动作/对白画面则豁免；"
                     "真无承接改正面动作(移开目光/停住/转身走)。细则见 style-layer 特征20-⑧"))
    checks = [
        (r"很[^\s，。！？；、\n]{1,3}", "正文(引号外) 很X 定性", "warn", "情绪定性词；独立独白段可豁免"),
        (r"被[^\s，。！？；、\n]{1,6}", "正文(引号外) 被 字句", "warn", "被动句判定"),
    ]
    for pat, name, level, note in checks:
        try:
            for m in re.finditer(pat, out):
                start = max(0, m.start() - 10)
                end = min(len(out), m.end() + 10)
                hits.append((out[start:end].replace("\n", " "), name, level, note))
        except re.error:
            pass
    return hits, n_fa


def scan_triads_and_rhythm(text):
    """排比/节奏检测：句号排比三连、逗号三连、叠词（已在内置规则）。返回 [(snippet, name, level, note)]"""
    hits = []
    # 句号短句排比：连续 3 个短句（模式A）
    for m in re.finditer(r"((?:[^。！？\n]{2,10}。){3,})", text):
        hits.append((m.group(0)[:60], "疑似句号排比(≥3短句)", "warn",
                     "三连同构排比=AI味；长短句交错打散"))
        break
    # 逗号三连：A，B，C，D
    # 2026-09-11 加"并列同构"判据（人类样本校准）：三段需字数相近且不含递进/夸张/比喻标记，
    # 才算排比堆叠；递进结构（评价→评价→夸张想象）排除，不判——原实现一律误报。
    for m in re.finditer(r"((?:[^，。！？\n]{2,10}，){3}[^，。！？\n]{2,10})", text):
        segs = [s for s in re.split(r"，", m.group(0)) if s]
        if not is_parallel_triad(segs):
            continue
        hits.append((m.group(0)[:60], "疑似逗号三连(并列同构)", "warn",
                     "规则三连/排比堆叠；破成短长句或删一项"))
        break
    return hits


# 递进/夸张/比喻标记词：任一出现在三段中的某段 → 判为递进结构，不按排比堆叠处理
TRIAD_PROGRESS_MARKERS = ("更", "甚至", "简直", "竟然", "居然", "就", "能",
                          "像", "仿佛", "好似", "好比", "连", "都")


def is_parallel_triad(segs):
    """判三段是否"并列同构"（2026-09-11 新增，防人类文本误报）。

    同构 = ①三段字数相近（极差 ≤4）②各段均不含递进/夸张/比喻标记词。
    两条都满足 → 视为排比堆叠；否则视为递进结构，排除。
    """
    core = segs[:3]
    if len(core) < 3 or any(len(s) < 2 for s in core):
        return False
    lens = [len(s) for s in core]
    if max(lens) - min(lens) > 4:          # 字数差异过大 → 非同构
        return False
    for s in core:
        if any(w in s for w in TRIAD_PROGRESS_MARKERS):   # 含递进/夸张标记 → 排除
            return False
    return True


def scan_dialogue_tail(text):
    """画面优先检查（特征18/九类1）：行首引号闭合后同句带说话人/动作尾 → 需动作前置或换行两拍。"""
    dq = re.compile(r'^[“"][^”"]+[”"](.+)$')
    hits = []
    for ln in text.split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        m = dq.match(ln)
        if not m:
            continue
        tail = m.group(1).strip()
        # 排除叙述引用（"贤侄"两个字 之类）
        if tail.startswith("两个字") or tail.startswith("三个字"):
            continue
        if DIALOGUE_TAIL_VERBS.search(tail):
            hits.append(ln[:50])
    return hits


def scan_golden_ending(text):
    """段末金句/工整对仗：段末 'X，Y。' 结构（启发式，供人工复核）。"""
    hits = []
    for m in re.finditer(r"([^。！？\n]{4,20}，[^。！？\n]{4,20}。)$", text, re.M):
        hits.append(m.group(0)[:50])
        if len(hits) >= 3:
            break
    return hits


def dash_layer_count(text):
    """破折号分层（2026-09-08 沉淀）：引号内(对白) vs 叙述层(引号外)。
    用户裁决：对白禁破折号（对话打断/结巴豁免）→ 引号内计数>0 即提示。
    引号内数 = 全文破折号 − 叙述层(剔除引号后)破折号。
    """
    total = len(re.findall(r"——|--", text))
    narr = len(re.findall(r"——|--", strip_quotes(text)))
    return total, narr, max(0, total - narr)


def count_stats(text):
    total_chars = len(re.sub(r"\s", "", text))
    stats = []
    for cp in COUNT_PATTERNS:
        n = len(re.findall(cp["pattern"], text))
        stats.append((cp["name"], n))
    dash_n = stats[0][1]
    per_k = round(dash_n * 1000 / total_chars, 1) if total_chars else 0
    return total_chars, stats, per_k


def freq_stats(text):
    """频控词计数（参考非拦截）：静场族/情绪模板在叙述层(引号外)出现次数。
    返回 (still_hits, still_total, emo_hits, emo_total, over_still, over_emo)。
    over_* 仅在超限时 True——只提示，不 block（铁律10：样本待校准）。
    """
    out = strip_quotes(text)
    still_hits = {w: out.count(w) for w in FREQ_STILL_WORDS if out.count(w) > 0}
    emo_hits = {w: out.count(w) for w in FREQ_EMO_WORDS if out.count(w) > 0}
    still_total = sum(still_hits.values())
    emo_total = sum(emo_hits.values())
    return (still_hits, still_total, emo_hits, emo_total,
            still_total > FREQ_STILL_LIMIT, emo_total > FREQ_EMO_LIMIT)


def sense_stats(text):
    """画面感 + 因果指标统计（参考，非拦截）。"""
    out = strip_quotes(text)
    chars = len(re.sub(r"\s", "", out)) or 1
    n_sense = sum(out.count(w) for w in SENSE_WORDS)
    n_label = sum(out.count(w) for w in LABEL_WORDS)
    n_abs = sum(out.count(w) for w in ABS_WORDS)
    n_causal = sum(out.count(w) for w in CAUSAL_WORDS)
    return (n_sense, round(n_sense * 1000 / chars, 1), n_label, n_abs,
            n_causal, round(n_causal * 1000 / chars, 1))


def end_hook_check(text):
    """章末双检：①升华腔词 ②钩子信号词。"""
    tail_chars = text[-END_SUSPECT_RANGE:] if len(text) > END_SUSPECT_RANGE else text
    tail_clean = re.sub(r"\s", "", tail_chars)
    last3 = text.strip().split("\n")[-3:]
    tail3 = "".join(last3)
    found_lift = [w for w in END_SUSPECT_WORDS if w in tail_clean]
    has_hook = any(w in tail3 for w in HOOK_WORDS)
    return found_lift, has_hook, tail_clean[-60:]


def is_excerpt(text, force=False):
    """片段识别（2026-09-11 新增）：判断传入文本是否为片段（非完整章节）。

    判据：① 显式 --excerpt ② 末句无句末标点（。！？…）。
    场景：人类样本校准实测——章节开篇的**段末**被误报"章末无钩子"，
    原因是扫描器对任何传入文本一律跑章末双检。片段不适用章末规则。
    """
    if force:
        return True
    stripped = text.rstrip()
    if not stripped:
        return True
    return stripped[-1] not in "。！？…"


def sttr_signals(text, window=STAT_STTR_WINDOW):
    """千字窗口 2-gram TTR（STTR）的均值与标准差。
    STTR 本身与长度、文体无关（人类样本 ≈0.78）；**标准差**才是判据：
    AI 用词密度过于均匀 → sd 更小。返回 (sd, mean, n_blocks)，样本不足返回 (None, None, n)。
    """
    clean = re.sub(r"\s", "", text)
    if len(clean) < window * STAT_STTR_MIN_BLOCKS:
        return None, None, len(clean) // window
    vals = []
    for i in range(0, len(clean) - window + 1, window):
        chunk = clean[i:i + window]
        grams = [chunk[j:j + 2] for j in range(len(chunk) - 1)]
        if grams:
            vals.append(len(set(grams)) / len(grams))
    if len(vals) < STAT_STTR_MIN_BLOCKS:
        return None, None, len(vals)
    mu = sum(vals) / len(vals)
    sd = math.sqrt(sum((v - mu) ** 2 for v in vals) / len(vals))
    return sd, mu, len(vals)


def para_cv_signals(text):
    """段落 CV（2026-10-05 新增）：段落长短的离散度 = sd(段长)/mean(段长)。
    描述值，非判决。需 ≥3 段；不足返回 None。"""
    paras = [re.sub(r"\s", "", p) for p in re.split(r"\n\s*\n", text)]
    paras = [p for p in paras if len(p) >= 2]
    if len(paras) < STAT_PARA_CV_MIN_PARAS:
        return None
    lens = [len(p) for p in paras]
    mu = sum(lens) / len(lens)
    if mu == 0:
        return None
    sd = math.sqrt(sum((x - mu) ** 2 for x in lens) / len(lens))
    return round(sd / mu, 3), len(paras)


def dialog_ratio(text):
    """对话占比（2026-10-05 新增）：成对引号内字数 / 正文字数（去空白）。
    描述值，不判"健康/不健康"；正文 <500 字返回 None。"""
    clean = re.sub(r"\s", "", text)
    if len(clean) < STAT_DIALOG_MIN_CHARS:
        return None
    quoted = re.findall(r"[“\"]([^”\"]*)[”\"]", text)
    qlen = sum(len(re.sub(r"\s", "", q)) for q in quoted)
    if len(clean) == 0:
        return None
    return round(qlen / len(clean) * 100, 1)


def statistical_signals(text):
    """第三层统计信号（2026-10-05 起定位为「风格画像」，描述值非判决）。
    CV = 句长标准差/均值；Burstiness = (σ-μ)/(σ+μ)；
    STTR-sd = 千字窗口 2-gram TTR 的标准差；段落 CV / 对话占比为新增描述项。
    本层**不进 flags、不参与违规标记**——只输出描述值供作者对照参考区间。
    样本不足（<MIN_SAMPLE 字 或 <MIN_SENTS 句）返回 None。
    """
    clean = re.sub(r"\s", "", text)
    if len(clean) < MIN_SAMPLE:
        return None
    sents = [s for s in re.split(r"[。！？；!?;]+", text)
             if len(re.sub(r"\s", "", s)) >= 2]
    if len(sents) < MIN_SENTS:
        return None
    lens = [len(re.sub(r"\s", "", s)) for s in sents]
    mu = sum(lens) / len(lens)
    if mu == 0:
        return None
    sigma = math.sqrt(sum((x - mu) ** 2 for x in lens) / len(lens))
    cv = sigma / mu
    burst = (sigma - mu) / (sigma + mu) if (sigma + mu) else 0.0
    grams = [clean[i:i + 2] for i in range(len(clean) - 1)]
    ttr = len(set(grams)) / len(grams) if grams else 0.0
    sttr_sd, sttr_mean, n_blocks = sttr_signals(clean)
    para = para_cv_signals(text)
    dialog = dialog_ratio(text)
    # 注：本层不再产出 flags（2026-10-05 定位修正）。仅输出描述值。
    return {"chars": len(clean), "n_sents": len(sents),
            "cv": round(cv, 3), "burst": round(burst, 3), "ttr": round(ttr, 3),
            "sttr_sd": None if sttr_sd is None else round(sttr_sd, 3),
            "sttr_mean": None if sttr_mean is None else round(sttr_mean, 3),
            "n_blocks": n_blocks,
            "para_cv": None if para is None else para[0],
            "n_paras": None if para is None else para[1],
            "dialog_ratio": dialog,
            "flags": []}


def main():
    ap = argparse.ArgumentParser(description="去 AI 味硬指标扫描器（融合版 v3）")
    ap.add_argument("file", nargs="?", default=None, help="要扫描的 .txt/.md 文件")
    ap.add_argument("--text", default=None, help="直接传入要扫描的文本")
    ap.add_argument("--out", default=None, help="结果输出到文件")
    ap.add_argument("--excerpt", action="store_true",
                    help="传入文本是片段（非完整章节）→ 跳过章末双检（2026-09-11）")
    args = ap.parse_args()

    if args.file and args.text:
        print("错误：file 与 --text 只能二选一", file=sys.stderr)
        sys.exit(1)
    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            text = f.read()
        src_name = args.file
    elif args.text:
        text = args.text
        src_name = "--text 输入"
    else:
        ap.print_help()
        sys.exit(1)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    rules = BUILTIN_RULES + load_user_rules(base_dir)

    hits = scan_text(text, rules)                       # 逐行：内置+自定义
    nar_hits, n_fa = scan_narrative_layer(text)         # 叙述层(引号外)专用
    triads = scan_triads_and_rhythm(text)
    dq_hits = scan_dialogue_tail(text)
    gold = scan_golden_ending(text)
    total_chars, stats, per_k = count_stats(text)
    n_sense, sense_per_k, n_label, n_abs, n_causal, causal_per_k = sense_stats(text)
    end_words, has_hook, end_tail = end_hook_check(text)
    excerpt_mode = is_excerpt(text, args.excerpt)
    sig = statistical_signals(text)
    dash_total, dash_narr, dash_quote = dash_layer_count(text)
    still_hits, still_total, emo_hits, emo_total, over_still, over_emo = freq_stats(text)

    lines = []
    lines.append("=" * 64)
    lines.append(f"去 AI 味硬指标扫描报告（融合版 v3.2）｜来源: {src_name}")
    lines.append(f"正文总字符（去空白）: {total_chars}")
    lines.append("=" * 64)

    # 计数统计 + 画面感指标
    lines.append("\n【1. 计数统计】")
    for name, n in stats:
        lines.append(f"  {name}: {n} 处")
    lines.append(f"  破折号密度: {per_k} 处/千字  (目标 ≤3 处/千字)")
    lines.append(f"  破折号分层: 叙述层(引号外) {dash_narr} 处 | 引号内(对白) {dash_quote} 处 "
                 f"(用户裁决: 对白禁破折号，对话打断/结巴豁免)")
    lines.append(f"  叙述层(引号外) '发' 字: {n_fa} 处（仅计数，人工看是否 AI 搭配如'发出一声'）")
    lines.append(f"  画面感指标: 感官触点≈{n_sense} ({sense_per_k}/千字, 参照刻度 {SENSE_RANGE[0]}–{SENSE_RANGE[1]}) | "
                 f"情绪标签词 {n_label} | 抽象词 {n_abs}")
    lines.append(f"  因果指标: 因果连词≈{n_causal} ({causal_per_k}/千字, 参照刻度 {CAUSAL_RANGE[0]}–{CAUSAL_RANGE[1]}) "
                 f"（仅计数，不拦；事件因果属 L1/L2，允许直陈，见 causality-chain.md §五）")
    lines.append("  注：以上两项刻度未过读数准入（读数准入元规则），"
                 "只可看趋势，不得作改动依据；质量判定走画面四关口与 causality-chain §四 三问")
    # 画面—因果失衡提示（2026-11-05）：两侧同时越界才提示，单侧越界只计数
    if sense_per_k > SENSE_RANGE[1] and causal_per_k < CAUSAL_RANGE[0]:
        lines.append("  ⚠ 画面偏重、因果偏轻：可能有未偿因果债被画面挤占——"
                     "先过 causality-chain.md §三（三类触发·三拍期限·画面让路），再谈文笔")
    # 反向提示：因果连词过密＝说明文化；片段太短易失真，只在 ≥1000 字时提示
    if total_chars >= 1000 and causal_per_k > CAUSAL_RANGE[1]:
        lines.append("  ⚠ 因果连词偏密：向说明文靠拢——查 causality-chain.md §六（因果注水／重复解释），"
                     "改用动作序列与对话承载，删掉对仗工整的一因一果")
    # 频控词计数（2026-09-08 沉淀 · 参考非拦截）
    still_txt = "、".join(f"{k}×{v}" for k, v in sorted(still_hits.items())) or "无"
    emo_txt = "、".join(f"{k}×{v}" for k, v in sorted(emo_hits.items())) or "无"
    still_flag = " ⚠ 超限(>2处=氛围单点复用，特征24，换五感)" if over_still else ""
    emo_flag = " ⚠ 同章模板≥2次(删或换具体)" if over_emo else ""
    lines.append(f"  频控·静场族(叙述层): {still_total} 处 [{still_txt}] (参考限 ≤{FREQ_STILL_LIMIT} 处/章){still_flag}")
    lines.append(f"  频控·情绪模板(叙述层): {emo_total} 处 [{emo_txt}] (参考限 ≤{FREQ_EMO_LIMIT} 处/章){emo_flag}")

    # 命中清单按 level 分组
    lines.append("\n【2. 命中清单（逐条判定，勿只报数字）】")
    all_hits = [(h[0], h[1], h[2], h[3], h[4], False) for h in hits] + \
               [(0, h[0], h[1], h[2], h[3], True) for h in nar_hits] + \
               [(0, h[0], h[1], h[2], h[3], False) for h in triads]
    order = {"block": 0, "warn": 1, "info": 2}
    all_hits.sort(key=lambda h: (order.get(h[3], 9), h[0]))
    block_n = sum(1 for h in all_hits if h[3] == "block")
    warn_n = sum(1 for h in all_hits if h[3] == "warn")
    info_n = sum(1 for h in all_hits if h[3] == "info")
    lines.append(f"  block(硬违规)={block_n}  warn(需判定)={warn_n}  info(提醒)={info_n}")
    if not all_hits:
        lines.append("  （无命中）")
    for ln, snip, name, level, note, is_narr in all_hits:
        if ln:
            where = f"第{ln}行"
        elif is_narr:
            where = "正文叙述层(引号外)"
        else:
            where = "全文启发式"
        lines.append(f"\n  [{level.upper()}] {where} 命中「{name}」")
        lines.append(f"    原文: …{snip}…")
        lines.append(f"    处置: {note}")

    # 特殊启发式
    lines.append("\n【3. 特殊启发式】")
    if dq_hits:
        lines.append(f"  ⚠ 画面优先(特征18/九类1): 对白在前、动作/说话人在后同句 {len(dq_hits)} 处 "
                     f"(需动作前置或换行两拍): {dq_hits[:4]}")
    else:
        lines.append("  ✓ 未检出三明治对白（对白在前动作在后同句）")
    if gold:
        lines.append(f"  ⚠ 疑似段末对仗/金句 {len(gold)} 处（人工复核）: {gold[:3]}")
    else:
        lines.append("  ✓ 未检出段末金句对仗")

    # 统计信号（第三层 · 风格画像 · 描述值非判决）
    lines.append("\n【4. 统计信号 / 风格指纹（第三层 · 风格画像 · 描述值非判决）】")
    if sig is None:
        lines.append(f"  — 样本不足（需 ≥{MIN_SAMPLE} 字且 ≥{MIN_SENTS} 句），本轮跳过")
    else:
        lines.append(f"  样本: {sig['chars']} 字 / {sig['n_sents']} 句")
        lines.append(f"  句长CV : {sig['cv']}   (参考 {STAT_REF_CV}；实测 人类 0.55-0.85 / AI 0.66-1.54，不分离)")
        lines.append(f"  Burst  : {sig['burst']}   (标准公式(σ-μ)/(σ+μ)；"
                     f"参考 {STAT_REF_BURST}；实测 人类 -0.08~-0.29 / AI -0.08~-0.21，不分离)")
        if sig.get("sttr_sd") is None:
            lines.append(f"  STTR-sd: — (需 ≥{STAT_STTR_WINDOW * STAT_STTR_MIN_BLOCKS} 字才计算，"
                         f"当前 {sig['chars']} 字 / {sig['n_blocks']} 块)")
        else:
            lines.append(f"  STTR-sd: {sig['sttr_sd']}   (千字窗口TTR的标准差，共 {sig['n_blocks']} 块，"
                         f"均值 {sig['sttr_mean']}；参考 {STAT_REF_STTR_SD}；"
                         f"实测 人类 0.009-0.031 / AI 0.027-0.034，不分离)")
        if sig.get("para_cv") is None:
            lines.append(f"  段落CV : — (需 ≥{STAT_PARA_CV_MIN_PARAS} 段)")
        else:
            lines.append(f"  段落CV : {sig['para_cv']}   (共 {sig['n_paras']} 段；"
                         f"实测 人类 0.53-0.65 / AI 0.81-0.87，**唯一有分离度**，"
                         f"但方向为'碎段化写法'，自稿亦 0.76-0.80 → 只作风格差异参考)")
        if sig.get("dialog_ratio") is None:
            lines.append(f"  对话占比: — (需正文 ≥{STAT_DIALOG_MIN_CHARS} 字)")
        else:
            lines.append(f"  对话占比: {sig['dialog_ratio']}%   (实测 人类 10-36% / AI 17-31%，不分离，只作画像)")
        lines.append(f"  TTR    : {sig['ttr']}   (全文直算，随长度单调下降，仅作长度参考，**不参与判定**)")
        lines.append("  · 本层定位=风格画像：**不进 block/warn 计数、不做'≥2 项异常'标记**；")
        lines.append("    与参考区间差异明显时，只提示「性质待判（AI 味 / 风格差异）」，交作者定夺")

    # 章末双检
    lines.append("\n【5. 章末检查】")
    if excerpt_mode:
        lines.append("  — 判定为片段（末句无句末标点 或 --excerpt），章末双检不适用，已跳过")
        lines.append("    依据: 章末钩子规则只对完整章节成立；片段样本（如章节开篇的段末）不判")
    elif end_words:
        lines.append(f"  ⚠ 末段疑似升华/总结腔，命中词: {'、'.join(set(end_words))}")
        lines.append(f"    末段尾部: {end_tail}")
        lines.append("    处置: 章末必须落钩子（预告/悬念/反转/信息差/威胁/人物命运），禁升华——重写收钩子")
    elif not has_hook:
        lines.append(f"  ⚠ 末3行未见明显钩子信号词（末段: {end_tail}）")
        lines.append("    处置: 人工确认末句是钩子；若是平淡收尾/氛围余韵，补具体未知或悬念")
    else:
        lines.append("  ✓ 末段含钩子信号词，未见升华腔（仍建议人工确认钩子强度）")

    # 判定提示
    lines.append("\n【6. 判定要求】")
    lines.append("  每条命中必须给出: 违规 / 语境豁免(引号内对白·独立独白·作者明示·同段兑现) / 边缘")
    lines.append("  输出判定表: | 行号 | 原句 | 命中项 | 判定 | 性质(AI味/风格差异/边缘) | 改法 |")
    lines.append("  性质列: AI味=机器腔(强制改)；风格差异=人类合法但非本作者文风(只提示不强制改)；边缘=待裁决")
    lines.append("=" * 64)

    report = "\n".join(lines)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"报告已写入: {args.out}")
    else:
        print(report)

    # 退出码：有 block 命中则返回 1（便于 CI 式调用）
    sys.exit(1 if block_n else 0)


if __name__ == "__main__":
    main()
