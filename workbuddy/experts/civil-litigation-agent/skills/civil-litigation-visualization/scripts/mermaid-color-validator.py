#!/usr/bin/env python3
"""
Mermaid 色值校验器 — civil-litigation-visualization v2.5.0
========================================================
校验 HTML 输出中的 Mermaid classDef 色值 和 themeVariables 色值
是否与壳层色板 SSOT 对齐，并检出已废止的 v2.1.1 info 蓝 / 冷灰残留。

SSOT: rules/mermaid-color-mapping.md v2.0.0
壳层色板: ../../civil-litigation/references/html-output-style-spec.md §2.1

用法:
    python mermaid-color-validator.py <html_file_or_dir>
    python mermaid-color-validator.py --version
    python mermaid-color-validator.py --dump-ssot

退出码:
    0 — 全部通过
    1 — 警告（色值差异但视觉接近）
    2 — 阻断（致命色值偏离，或检出已废止旧色板）
"""

import re
import sys
import os
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


# =============================================================================
# SSOT: 壳层色板 + 语义色（与 rules/mermaid-color-mapping.md §1-§5 同步）
# =============================================================================

# 通用语义体系 classDef
UNIVERSAL_CLASSDEF: Dict[str, str] = {
    "key":     "fill:#141413,color:#ffffff,stroke:#202020,stroke-width:2px",
    "normal":  "fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px",
    "warn":    "fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px",
    "success": "fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:2px",
    "weak":    "fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5",
    "accent":  "fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:2px",
}

# 法律角色体系 classDef
LEGAL_ROLE_CLASSDEF: Dict[str, str] = {
    "client":       "fill:#141413,color:#ffffff,stroke:#141413,stroke-width:3px",
    "counterparty": "fill:#4e4d49,color:#ffffff,stroke:#202020,stroke-width:2px",
    "thirdparty":   "fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:2px",
    "contract":     "fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px,stroke-dasharray:3 3",
    "dispute":      "fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px,stroke-dasharray:5 3",
    "note":         "fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5",
}

# 证据强度体系 classDef
EVIDENCE_CLASSDEF: Dict[str, str] = {
    "evidence-strong": "fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:2px",
    "evidence-medium": "fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:1px",
    "evidence-weak":   "fill:#fef3f2,color:#b42318,stroke:#fecdca,stroke-width:1px",
}

# 流程/争议 classDef
MISC_CLASSDEF: Dict[str, str] = {
    "startend":       "fill:#141413,color:#ffffff,stroke:#202020,stroke-width:2px",
    "process":        "fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px",
    "decision":       "fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:2px",
    "loop":           "fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5",
    "fact":           "fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:2px",
    "fact_node":      "fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px",
    "contract_node":  "fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px",
    "dispute_node":   "fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px",
    "support_node":   "fill:#ecfdf3,stroke:#12b76a,stroke-width:1px",
    "counter_node":   "fill:#fffaeb,stroke:#f79009,stroke-width:1px",
    "support":        "fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px",
    "counter":        "fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:1px",
    "link":           "fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5",
    "gap":            "fill:#fef3f2,stroke:#d92d20,stroke-width:2px,stroke-dasharray:5 5",
    "high_risk":      "fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:3px",
}

ALL_CLASSDEF = {**UNIVERSAL_CLASSDEF, **LEGAL_ROLE_CLASSDEF, **EVIDENCE_CLASSDEF, **MISC_CLASSDEF}

# themeVariables SSOT：六种风格共用壳层色板，差异只在底色深浅与描边轻重
THEME_KEYS = [
    "primaryColor", "primaryTextColor", "primaryBorderColor",
    "lineColor", "secondaryColor", "tertiaryColor",
]

THEME_VARIABLES_BY_STYLE: Dict[str, Dict[str, str]] = {
    "正式": {
        "primaryColor": "#efefe8", "primaryTextColor": "#202020",
        "primaryBorderColor": "#d0d0c9", "lineColor": "#d0d0c9",
        "secondaryColor": "#f7f7f2", "tertiaryColor": "#ffffff",
    },
    "商务": {
        "primaryColor": "#efefe8", "primaryTextColor": "#202020",
        "primaryBorderColor": "#4e4d49", "lineColor": "#4e4d49",
        "secondaryColor": "#f7f7f2", "tertiaryColor": "#ffffff",
    },
    "法律": {
        "primaryColor": "#f7f7f2", "primaryTextColor": "#141413",
        "primaryBorderColor": "#565653", "lineColor": "#565653",
        "secondaryColor": "#f7f7f2", "tertiaryColor": "#ffffff",
    },
    "极简": {
        "primaryColor": "#f7f7f2", "primaryTextColor": "#141413",
        "primaryBorderColor": "#d0d0c9", "lineColor": "#898985",
        "secondaryColor": "#f7f7f2", "tertiaryColor": "#ffffff",
    },
    "科技": {
        "primaryColor": "#141413", "primaryTextColor": "#f7f7f2",
        "primaryBorderColor": "#0b7f59", "lineColor": "#0b7f59",
        "secondaryColor": "#202020", "tertiaryColor": "#141413",
    },
    "演示": {
        "primaryColor": "#efefe8", "primaryTextColor": "#202020",
        "primaryBorderColor": "#141413", "lineColor": "#141413",
        "secondaryColor": "#efefe8", "tertiaryColor": "#ffffff",
    },
}

THEME_VARIABLES_SSOT = THEME_VARIABLES_BY_STYLE["正式"]
THEME_FONT_SIZE = "15px"

# 已废止色板：v2.1.1 info 蓝 + 冷灰（检出即阻断）
RETIRED_PALETTE = {
    "#eff8ff": "info-50 浅蓝底",
    "#175cd3": "info-700 深蓝字",
    "#b2ddff": "info-300 蓝色描边",
    "#1570ef": "info-600 蓝色实心",
    "#2e90fa": "info-500 中蓝",
    "#6b7280": "Tailwind 冷灰字",
    "#9aa2ae": "Tailwind 冷灰浅",
    "#c9ced6": "Tailwind 冷灰描边",
    "#f6f7f9": "Tailwind 冷灰底",
    "#0a0d12": "冷调深墨",
    "#384152": "冷调深灰",
    "#e2e5ea": "冷调分隔线",
}

# v2.1.0 旧色值对照（更早的 Tailwind 体系，出现时为警告）
OLD_TAILWIND_FILLS = {
    "#1d4ed8", "#0369a1", "#eff6ff", "#dcfce7", "#fee2e2", "#f9fafb",
    "#fef3c7", "#fef9c3", "#f8fafc", "#e0f2fe", "#fff7ed", "#fef2f2",
    "#fefce8", "#f0fdfa", "#faf5ff", "#0f766e", "#2563eb", "#374151",
    "#f0f9ff", "#fffbeb",
}
OLD_TAILWIND_STROKES = {
    "#1e3a8a", "#3b82f6", "#93c5fd", "#0f172a", "#075985", "#60a5fa",
    "#22c55e", "#dc2626", "#d1d5db", "#d97706", "#fbbf24", "#fde047",
    "#fca5a5", "#ca8a04", "#16a34a", "#115e59", "#fdba74", "#c084fc",
    "#5eead4", "#4ade80", "#f87171", "#0284c7", "#38bdf8", "#e2e8f0",
    "#e5e7eb", "#f04438",
}


@dataclass
class Violation:
    level: str        # "BLOCK" | "WARN" | "INFO"
    line: int
    file: str
    message: str
    expected: Optional[str] = None
    actual: Optional[str] = None


def parse_classdef(text: str) -> Dict[str, str]:
    """解析 Mermaid 代码中的 classDef 定义"""
    result = {}
    pattern = re.compile(
        r'classDef\s+(\S+)\s+(fill:[^,\s]+(?:,color:[^,\s]+)?(?:,stroke:[^,\s]+)?(?:,stroke-width:[^,\s]+)?(?:,stroke-dasharray:[^,\s]+)?)',
        re.IGNORECASE,
    )
    for match in pattern.finditer(text):
        name = match.group(1)
        value = match.group(2).strip()
        result[name] = value
    return result


def parse_theme_variables(text: str) -> Dict[str, str]:
    """解析 mermaid.initialize() 中的 themeVariables"""
    tv_match = re.search(r'themeVariables:\s*\{([^}]+)\}', text, re.DOTALL)
    if not tv_match:
        return {}

    tv_text = tv_match.group(1)
    result = {}
    for key_match in re.finditer(r"(\w+):\s*'([^']*)'", tv_text):
        result[key_match.group(1)] = key_match.group(2)
    return result


def color_diff_severity(a: str, b: str) -> str:
    """计算两个色值的差异程度"""
    if a == b:
        return "ok"
    if not a or not b:
        return "missing"

    def rgb(c: str):
        c = c.lstrip("#")
        return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))

    try:
        r1, g1, b1 = rgb(a)
        r2, g2, b2 = rgb(b)
    except (ValueError, IndexError):
        return "unknown"

    dist = ((r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2) ** 0.5
    if dist < 30:
        return "warn"   # 视觉接近，但值不同
    return "block"       # 显著差异


def check_classdefs(text: str, filepath: str) -> List[Violation]:
    """检查 Mermaid classDef 色值"""
    violations = []

    for line_no, line in enumerate(text.split("\n"), 1):
        if "classDef" not in line:
            continue

        cd_match = re.search(r'classDef\s+(\S+)\s+(.+)', line, re.IGNORECASE)
        if not cd_match:
            continue

        name, actual_value = cd_match.group(1), cd_match.group(2).strip()

        if name in ALL_CLASSDEF:
            expected = ALL_CLASSDEF[name]
            actual_fill = re.search(r'fill:(#[0-9a-fA-F]{6})', actual_value)
            expected_fill = re.search(r'fill:(#[0-9a-fA-F]{6})', expected)
            actual_stroke = re.search(r'stroke:(#[0-9a-fA-F]{6})', actual_value)
            expected_stroke = re.search(r'stroke:(#[0-9a-fA-F]{6})', expected)

            fill_diff = "ok"
            stroke_diff = "ok"

            if actual_fill and expected_fill:
                fill_diff = color_diff_severity(actual_fill.group(1), expected_fill.group(1))
            if actual_stroke and expected_stroke:
                stroke_diff = color_diff_severity(actual_stroke.group(1), expected_stroke.group(1))

            if actual_value.strip().rstrip(",") != expected.rstrip(","):
                severity = "BLOCK" if fill_diff == "block" or stroke_diff == "block" else "WARN"
                violations.append(Violation(
                    level=severity,
                    line=line_no,
                    file=filepath,
                    message=f"classDef '{name}' 色值与 SSOT 不符",
                    expected=expected,
                    actual=actual_value,
                ))
        else:
            old_fills = [c for c in OLD_TAILWIND_FILLS if c in actual_value]
            old_strokes = [c for c in OLD_TAILWIND_STROKES if c in actual_value]
            if old_fills or old_strokes:
                violations.append(Violation(
                    level="WARN",
                    line=line_no,
                    file=filepath,
                    message=f"classDef '{name}' 使用了 Tailwind 旧色值 (fill: {old_fills}, stroke: {old_strokes})，应改用壳层色板",
                ))

    return violations


def check_theme_variables(text: str, filepath: str) -> List[Violation]:
    """检查 themeVariables 色值：先按六种风格取最接近的一套，再逐键比对"""
    violations = []
    tv = parse_theme_variables(text)

    if not tv:
        return violations

    tv_line = 0
    for line_no, line in enumerate(text.split("\n"), 1):
        if "themeVariables:" in line:
            tv_line = line_no
            break

    present = [k for k in THEME_KEYS if k in tv]
    if not present:
        return violations

    best_style, best_hits = None, -1
    for style, values in THEME_VARIABLES_BY_STYLE.items():
        hits = sum(1 for k in present if tv.get(k) == values[k])
        if hits > best_hits:
            best_style, best_hits = style, hits

    expected_set = THEME_VARIABLES_BY_STYLE[best_style]
    for key in present:
        actual_val = tv[key]
        expected_val = expected_set[key]
        diff = color_diff_severity(actual_val, expected_val)
        if diff != "ok":
            severity = "BLOCK" if diff == "block" else "WARN"
            violations.append(Violation(
                level=severity,
                line=tv_line,
                file=filepath,
                message=f"themeVariables '{key}' 与「{best_style}」风格色值不符",
                expected=expected_val,
                actual=actual_val,
            ))

    if "fontSize" in tv and tv["fontSize"] != THEME_FONT_SIZE:
        violations.append(Violation(
            level="WARN",
            line=tv_line,
            file=filepath,
            message="themeVariables 'fontSize' 应为统一值",
            expected=THEME_FONT_SIZE,
            actual=tv["fontSize"],
        ))

    return violations


def check_retired_palette(text: str, filepath: str) -> List[Violation]:
    """检出已废止的 v2.1.1 info 蓝 / 冷灰（无论出现在 classDef、themeVariables 还是内联样式）"""
    violations = []
    for line_no, line in enumerate(text.split("\n"), 1):
        lowered = line.lower()
        hits = [f"{c}（{desc}）" for c, desc in RETIRED_PALETTE.items() if c in lowered]
        if hits:
            violations.append(Violation(
                level="BLOCK",
                line=line_no,
                file=filepath,
                message="检出已废止色板：" + "、".join(hits) + "，应改用暖纸墨色壳层",
                expected="见主技能 civil-litigation 的 references/html-output-style-spec.md §2.1",
                actual=line.strip()[:120],
            ))
    return violations


def validate_file(filepath: str) -> Tuple[List[Violation], int, int]:
    """校验单个文件"""
    violations = []

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()
    except Exception as e:
        return [Violation("BLOCK", 0, filepath, f"无法读取文件: {e}")], 1, 0

    violations += check_retired_palette(text, filepath)
    violations += check_classdefs(text, filepath)
    violations += check_theme_variables(text, filepath)

    blocks = sum(1 for v in violations if v.level == "BLOCK")
    warns = sum(1 for v in violations if v.level == "WARN")

    return violations, blocks, warns


def validate_path(target_path: str) -> Tuple[List[Violation], int, int]:
    """校验文件或目录"""
    violations = []
    total_blocks = 0
    total_warns = 0

    path = Path(target_path)
    if path.is_file():
        v, b, w = validate_file(str(path))
        violations += v
        total_blocks += b
        total_warns += w
    elif path.is_dir():
        for html_file in sorted(path.rglob("*.html")):
            v, b, w = validate_file(str(html_file))
            violations += v
            total_blocks += b
            total_warns += w
    else:
        print(f"✗ 路径不存在: {target_path}")
        return [], 0, 0

    return violations, total_blocks, total_warns


def print_report(violations: List[Violation], blocks: int, warns: int):
    """打印校验报告"""
    print(f"\n{'='*70}")
    print(f"  Mermaid 色值校验报告 — civil-litigation-visualization v2.5.0")
    print(f"{'='*70}")
    print(f"  SSOT: rules/mermaid-color-mapping.md v2.0.0")
    print(f"  检查项: classDef 色值 + themeVariables 色值 + 已废止色板")
    print(f"  总计: {len(violations)} 违规 | {blocks} 阻断 | {warns} 警告")
    print(f"{'='*70}")

    if not violations:
        print("  [OK] 全部通过 — 所有色值与壳层色板 SSOT 对齐")
        return

    current_file = ""
    for v in violations:
        if v.file != current_file:
            current_file = v.file
            print(f"\n  [FILE] {current_file}")

        icon = "[BLOCK]" if v.level == "BLOCK" else "[WARN]"
        print(f"    {icon} L{v.line}: [{v.level}] {v.message}")
        if v.expected and v.actual:
            print(f"       expected: {v.expected}")
            print(f"       actual:   {v.actual}")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)

    arg = sys.argv[1]

    if arg == "--version":
        print("mermaid-color-validator v2.0.0 | civil-litigation-visualization v2.5.0")
        sys.exit(0)

    if arg == "--dump-ssot":
        print("=== SSOT: 壳层色板 classDef 映射 ===")
        for name, value in ALL_CLASSDEF.items():
            print(f"  {name}: {value}")
        print("\n=== SSOT: themeVariables 六风格映射 ===")
        for style, values in THEME_VARIABLES_BY_STYLE.items():
            print(f"  [{style}] " + ", ".join(f"{k}={v}" for k, v in values.items()))
        print(f"\n  fontSize: {THEME_FONT_SIZE}")
        print("\n=== 已废止色板（检出即阻断）===")
        for c, desc in RETIRED_PALETTE.items():
            print(f"  {c}: {desc}")
        sys.exit(0)

    target = arg
    if not os.path.exists(target):
        print(f"✗ 路径不存在: {target}")
        sys.exit(2)

    violations, blocks, warns = validate_path(target)
    print_report(violations, blocks, warns)

    if blocks > 0:
        sys.exit(2)    # 致命偏离
    elif warns > 0:
        sys.exit(1)    # 警告
    else:
        sys.exit(0)    # 通过


if __name__ == "__main__":
    main()
