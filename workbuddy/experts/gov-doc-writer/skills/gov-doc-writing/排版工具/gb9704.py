# ============================================================
# COPYRIGHT NOTICE · 版权声明
# © 2026 靠谱AI工坊 · 作品标识 CB-20261204-84B7F2D4
# 本作品受著作权法保护。未经书面授权，不得复制、改编、再分发或用于商业用途。
# CB-HARDEN:v1
# ============================================================
# ‍‌‌‌‌​​​​‌‌‌‌​​​​​‌​​​​‌‌​‌​​​​‌​​​‌​‌‌​‌​​‌‌​​‌​​​‌‌​​​​​​‌‌​​‌​​​‌‌​‌‌​​​‌‌​​​‌​​‌‌​​‌​​​‌‌​​​​​​‌‌​‌​​​​‌​‌‌​‌​​‌‌‌​​​​​‌‌​‌​​​‌​​​​‌​​​‌‌​‌‌‌​‌​​​‌‌​​​‌‌​​‌​​‌​​​‌​​​​‌‌​‌​​‌‌‌‌​​​​‌‌‌‌​​​​‍

# -*- coding: utf-8 -*-
"""国标参数模块（GB/T 9704-2012《党政机关公文格式》）

本文件为「章成排版工具」自研整理，仅收录排版必需的尺寸、字体、间距常量。
数值均来自标准正文的技术要求（非整段复制标准文本），供 paiban.py 统一引用。
本模块**只放常量与查表**，不含任何排版动作；动作一律在 paiban.py。

字体策略（v2.3.5 起）：运行时探测 + 按优先级降级。
.docx 只记录字体名、不带字体文件，最终长相由打开文件的那台机器决定。
因此不写死单一字体，而是"本机装了哪个就用哪个"——有国标正版字库就用正版，
没有则逐级降级到系统自带字体；实际所用字体由 describe_fonts() 回显，
供交付说明如实告知用户，避免"文档里说用的小标宋、实际排成别的"。
"""

from __future__ import annotations

import os

# 1) 纸张与页边距（单位：毫米）
PAGE = {
    "width_mm": 210,        # A4 宽
    "height_mm": 297,       # A4 高
    "margin_top_mm": 37,    # 上白边
    "margin_bottom_mm": 35, # 下白边
    "margin_left_mm": 28,   # 左白边
    "margin_right_mm": 26,  # 右白边
}

# 版心 = 纸宽 - 左右白边 / 纸高 - 上下白边（156 × 225）
TEXT_AREA = {
    "width_mm": PAGE["width_mm"] - PAGE["margin_left_mm"] - PAGE["margin_right_mm"],
    "height_mm": PAGE["height_mm"] - PAGE["margin_top_mm"] - PAGE["margin_bottom_mm"],
}

# 2) 字号对照（中文"号"→ 磅值）
# 只保留本工具实际用到的三档，避免"初号/二号"混称造成误读（二号 = 22 磅，初号 = 42 磅）。
FONT_SIZE_PT = {
    "二号": 22,   # 公文标题
    "三号": 16,   # 正文／各级层次标题
    "四号": 14,   # 页码
}

# 3) 字体探测（v2.3.5）
# 每个槽位按优先级排列：(写入 .docx 的字体名, 该字体可能的文件名)
# 判定依据是"文件名是否存在于字体目录"，同时兼容中文名与拉丁名两种注册写法。
# 末位一项即兜底：即便全部未命中，也要落到一个系统常见字体，绝不能留空。
_FONT_CANDIDATES = {
    # 标题：国标要求 2 号小标宋体。方正小标宋简称为正版；思源宋体为开源可商用的近似替代。
    "title_cn": (
        ("方正小标宋简体", ("方正小标宋简体.ttf", "fzxbsjw.ttf")),
        ("Noto Serif SC", ("notoserifsc-vf.ttf", "notoserifsc-regular.ttf", "notoserifsc-bold.ttf")),
        ("仿宋_GB2312", ("仿宋_gb2312.ttf",)),
        ("FangSong", ("simfang.ttf",)),
    ),
    # 正文：国标点名"仿宋_GB2312"，其次系统自带仿宋。
    "body_cn": (
        ("仿宋_GB2312", ("仿宋_gb2312.ttf",)),
        ("FangSong", ("simfang.ttf",)),
    ),
    # 三、四级层次标题（1.）（1）标准即仿宋，与正文同源。
    "h3_cn": (
        ("仿宋_GB2312", ("仿宋_gb2312.ttf",)),
        ("FangSong", ("simfang.ttf",)),
    ),
    # 二级层次标题（一）：楷体。
    "h2_cn": (
        ("楷体_GB2312", ("楷体_gb2312.ttf",)),
        ("KaiTi", ("simkai.ttf",)),
    ),
    # 一级层次标题（一、）：黑体。
    "h1_cn": (
        ("SimHei", ("simhei.ttf",)),
    ),
    # 页码：4 号宋体。
    "page_cn": (
        ("SimSun", ("simsun.ttc", "simsun.ttf")),
        ("FangSong", ("simfang.ttf",)),
    ),
}


def _font_search_dirs():
    """返回 Windows 实际存放字体的目录：系统级 + 当前用户级。

    正版字库常被单独装在用户字体目录（%LOCALAPPDATA%\\Microsoft\\Windows\\Fonts），
    只扫系统目录会漏判——这正是 v2.3.4 之前"误以为本机无小标宋"的原因。
    """
    dirs = []
    windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot") or r"C:\Windows"
    dirs.append(os.path.join(windir, "Fonts"))
    local = os.environ.get("LOCALAPPDATA")
    if local:
        dirs.append(os.path.join(local, "Microsoft", "Windows", "Fonts"))
    return [d for d in dirs if d and os.path.isdir(d)]


def _installed_font_files():
    """列出已安装字体的文件名（统一转小写比较）。目录不可读时静默跳过，绝不中断导出。"""
    names = set()
    for d in _font_search_dirs():
        try:
            for entry in os.listdir(d):
                names.add(entry.lower())
        except OSError:
            continue
    return names


_INSTALLED_FONT_FILES = _installed_font_files()


def _pick_font(slot: str) -> str:
    """返回该槽位在本机命中的第一个字体名；全部未命中则取末位兜底。"""
    for display_name, filenames in _FONT_CANDIDATES[slot]:
        if any(f.lower() in _INSTALLED_FONT_FILES for f in filenames):
            return display_name
    return _FONT_CANDIDATES[slot][-1][0]


# 4) 字体映射（中文走 eastAsia，西文数字走 Times New Roman）
# 已按 3) 的优先级探测，落在本机真实存在的字体上。
FONT = {
    "body_cn": _pick_font("body_cn"),
    "body_en": "Times New Roman",
    "title_cn": _pick_font("title_cn"),
    "title_en": "Times New Roman",
    "h1_cn": _pick_font("h1_cn"),
    "h2_cn": _pick_font("h2_cn"),
    "h3_cn": _pick_font("h3_cn"),
}

# 页码字体单独取，不放进 FONT（它不是正文层级，混进去会误导调用方）
PAGE_FONT = _pick_font("page_cn")

# 标题是否命中正版小标宋——供交付说明判断口径，避免把替代字体说成国标正版
TITLE_FONT_IS_STANDARD = FONT["title_cn"] == "方正小标宋简体"


def describe_fonts() -> str:
    """一行人类可读的字体说明，供导出后回显与交付说明引用。"""
    title = FONT["title_cn"]
    if title == "方正小标宋简体":
        head = "标题=方正小标宋简体（国标正版）"
    elif title == "Noto Serif SC":
        head = "标题=思源宋体（小标宋替代，开源可商用）"
    elif title.startswith("仿宋"):
        head = "标题={0}（小标宋替代）".format(title)
    else:
        head = "标题={0}（非小标宋，正式件建议换正版字库）".format(title)
    return "{0}｜正文={1}｜二级标题={2}".format(head, FONT["body_cn"], FONT["h2_cn"])


# 5) 行距：标准"每面 22 行、每行 28 字，撑满版心"，对应固定值 28 磅
LINE_SPACING_PT = 28

# 6) 公文标题（§7.3.1）
# 标准为 2 号小标宋、居中、黑色（红色只属于发文机关标志，不得套到标题上）。
TITLE = {
    "size_pt": FONT_SIZE_PT["二号"],
    "font_cn": FONT["title_cn"],
    "color": "000000",
}

# 7) 发文机关标志（版头，§7.2）——预留参数，当前工具**不渲染红头**，仅供文档引用
# 2026-10-27 boss 决定：红头、发文字号、主送机关等版式部件由专家团承接，单专家不再实现。
REDHEAD = {
    "font_cn": FONT["title_cn"],
    "size_pt": FONT_SIZE_PT["二号"],
    "color": "FF0000",
    "rendered": False,       # 明确标注：未实现渲染，调用方必须如实告知用户
}

# 8) 页码（§7.5）：4 号宋体，数字左右各一条一字线，一字线上距版心下边缘 7mm
PAGE_NUMBER = {
    "size_pt": FONT_SIZE_PT["四号"],
    "font_cn": PAGE_FONT,
    "footer_distance_mm": 7,
}

# 9) 密级与紧急程度（§7.2.2 / §7.2.4）
SECRET_LEVELS = ["绝密", "机密", "秘密"]
URGENCY_LEVELS = ["特急", "加急", "平急"]

# 10) 版头参数允许值（唯一来源，由 export 的 _validate_head_meta 使用）
ALLOWED = {
    "secret_prefix": SECRET_LEVELS,
    "urgency": URGENCY_LEVELS,
    "copies_digits": 6,        # 份号 6 位阿拉伯数字
}
