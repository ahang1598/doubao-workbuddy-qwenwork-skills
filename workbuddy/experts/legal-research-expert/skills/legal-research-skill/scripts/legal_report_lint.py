
from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from ledger_contract import CONTROLLED_NORM_STATUSES, parse_full_norm_locator

SECTION_RE = re.compile(r"^##\s+(.+?)\s*$")
CASE_HEADING_RE = re.compile(r"^###\s+(.+?)\s*$")
CASE_ENTRY_HEADING_RE = re.compile(
    r'^###\s+案例[一二三四五六七八九十百]+\s*｜\s*\S(?:.*?\S)?\s+'
    r'<a id="case-[1-9]\d*"></a>\s*$'
)
CONCLUSION_QUESTION_RE = re.compile(r"^#{3,4}\s+\S(?:.*\S)?\s*$")
REPORT_H1_RE = re.compile(r"^#\s+\S(?:.*\S)?\s*$")
DOUBLE_CASE_SUFFIX_RE = re.compile(r"案(?:[\"”'’])?案\s*【")
_NORM_STATUS_PATTERN = "|".join(
    re.escape(status) for status in sorted(CONTROLLED_NORM_STATUSES)
)
NORM_HEADING_RE = re.compile(
    rf'^\*\*(?P<locator>《.+)\*\*[ \t\u3000]*'
    rf'[（(](?P<status>{_NORM_STATUS_PATTERN})[）)]'
    rf'[ \t]+<a id="(?P<anchor>norm-[A-Za-z0-9_-]+)"></a>[ \t]*$'
)
NORM_HEADING_CANDIDATE_RE = re.compile(r"^\*\*《")
CASE_LINK_RE = re.compile(r"\[（见案例[一二三四五六七八九十百]+）\]\(#(case-\d+)\)")
CONTROLLED_ANCHOR_RE = re.compile(
    r'<a id="(?:case-[1-9]\d*|norm-[A-Za-z0-9_-]+)"></a>'
)
GENERATED_BR_RE = re.compile(r"(?i)<br\s*/?>")
NON_ADMISSIBLE_LABELS = (
    "[北大法宝检索·摘要]",
    "[网络检索·非正式引用]",
    "[辅助信源·非正式法源]",
    "[辅助信源·检索线索]",
    "[模型知识·需验证]",
    "[用户提供·待核验]",
    "[待检索]",
    "[待核验]",
)

ALLOWED_SOURCE_LABELS: set[str] = set()

NORM_SOURCE_LABELS = {
    "[法条原文·现行有效]",
    "[法条原文·尚未生效]",
    "[法条原文·已修订]",
    "[法条原文·部分失效]",
    "[法条原文·已废止]",
    "[司法解释原文·现行有效]",
}

CASE_SOURCE_LABELS = {
    "[指导性案例·应当参照]",
    "[人民法院案例库·参考]",
    "[典型案例·参考]",
    "[案例原文]",
}

EMPTY_CASE_SECTION_NOTICE = "经案例检索与筛选，本报告未纳入可作为类案依据的案例。本部分无报告案例。"

NORM_STATUSES = {
    "现行有效",
    "尚未生效",
    "已修订",
    "部分失效",
    "已废止",
    "已过期",
}

SOURCE_LABEL_RE = re.compile(
    r"\[(?:法条原文|司法解释原文|指导性案例|人民法院案例库|典型案例|案例原文|"
    r"权威解释资料|辅助信源|用户提供|北大法宝检索|网络检索|模型知识|待检索|待核验)"
    r"[^\]\n]*\]"
)

VISIBLE_METADATA_LINE_RE = re.compile(
    r"^\s*(?:>\s*)?"
    r"(?:来源|数据库|记录\s*ID|制定机关|发布机关)"
    r"(?:[（(][^）)]*[）)])?\s*[:：]",
    re.IGNORECASE,
)
VISIBLE_DATABASE_NAME_RE = re.compile(
    r"(?:华宇元典|北大法宝|威科先行|法研)"
)
STANDALONE_NORM_STATUS_RE = re.compile(
    r"^\s*(?:>\s*)?效力状态(?:[（(][^）)]*[）)])?\s*[:：]"
)

NORM_EXPLANATION_RE = re.compile(
    r"^\s*(?:[-*]\s*)?(?:解读|释义|要点|分析|条文理解|适用说明)\s*[:：]"
)

ROLE_NAME_PATTERN = (
    r"(?:回答段|规范段|案例印证段|案例段|总结段|"
    r"涵摄段(?:[一二三四五六七八九十百\d]+)?(?:（[^）]*）|\([^)]*\))?)"
)
ROLE_LABEL_RE = re.compile(
    rf"^\s*(?:#{{1,6}}\s+)?(?:"
    rf"\*\*{ROLE_NAME_PATTERN}\*\*\s*[:：]?|"
    rf"{ROLE_NAME_PATTERN}\s*[:：]|"
    rf"{ROLE_NAME_PATTERN}\s*$)"
)

PFC_NAME_PATTERN = (
    r"(?:P\d*|F\d*|C\d*|Final\s+C|provision_nodes|fact_or_object_nodes|"
    r"subsumption_nodes|intermediate_conclusions|final_conclusion)"
)
PFC_LABEL_RE = re.compile(
    rf"^\s*(?:#{{1,6}}\s+)?(?:"
    rf"\*\*{PFC_NAME_PATTERN}\*\*\s*[:：]?|"
    rf"{PFC_NAME_PATTERN}\s*[:：]|"
    rf"{PFC_NAME_PATTERN}\s*$)"
)

WARN_CODES: frozenset[str] = frozenset(
    {
        "E205", "E207", "E209", "E210",
        "E251",
        "E308", "E309", "E310",
    }
)

@dataclass(frozen=True)
class LintIssue:
    code: str
    line: int
    message: str
    severity: str = ""

    def __post_init__(self) -> None:
        if not self.severity:
            object.__setattr__(
                self, "severity", "warn" if self.code in WARN_CODES else "error"
            )

@dataclass(frozen=True)
class Section:
    title: str
    start: int
    end: int

def _sections(lines: list[str]) -> list[Section]:
    starts: list[tuple[str, int]] = []
    for index, line in enumerate(lines):
        match = SECTION_RE.match(line)
        if match:
            starts.append((match.group(1).strip(), index))

    sections: list[Section] = []
    for index, (title, start) in enumerate(starts):
        end = starts[index + 1][1] if index + 1 < len(starts) else len(lines)
        sections.append(Section(title=title, start=start, end=end))
    return sections

def _find_section(sections: list[Section], prefixes: tuple[str, ...]) -> Section | None:
    for section in sections:
        if section.title.startswith(prefixes):
            return section
    return None

def _line_number(index: int) -> int:
    return index + 1

def _check_required_structure(lines: list[str], sections: list[Section]) -> list[LintIssue]:
    issues: list[LintIssue] = []
    first_heading = next((line for line in lines if line.startswith("# ")), "")
    if not REPORT_H1_RE.fullmatch(first_heading.strip()) or "法律研究报告" not in first_heading:
        issues.append(
            LintIssue(
                "E001",
                1,
                "一级标题须为包含“法律研究报告”的非空 H1；主题可使用「」或中文双引号",
            )
        )

    required = (
        (("一、研究背景",), "E002", "缺少“一、研究背景”"),
        (("二、基本结论", "二、法律分析意见"), "E003", "缺少结论或法律分析章节"),
        (("三、检索结果/法律规定",), "E004", "缺少“三、检索结果/法律规定”"),
        (("四、参考案例",), "E005", "缺少“四、参考案例”"),
        (("法律声明",), "E006", "缺少“法律声明”"),
    )
    for prefixes, code, message in required:
        if _find_section(sections, prefixes) is None:
            issues.append(LintIssue(code, 1, message))

    source_legend = _find_section(sections, ("来源标签说明",))
    if source_legend is not None:
        issues.append(
            LintIssue("E008", _line_number(source_legend.start), "报告不得包含独立的来源标签说明章节")
        )

    placeholder_re = re.compile(r"<[^>]+>|\bXXX\b|YYYY年MM月DD日")
    injected_quote_lines = _injected_quote_line_indexes(lines, sections)
    for index, line in enumerate(lines):
        if index in injected_quote_lines:
            continue
        line_without_controlled_anchors = CONTROLLED_ANCHOR_RE.sub("", line)
        line_without_generated_br = GENERATED_BR_RE.sub(
            "", line_without_controlled_anchors
        )
        if placeholder_re.search(line_without_generated_br):
            issues.append(LintIssue("E007", _line_number(index), "报告仍包含模板占位符"))
    return issues

def _injected_quote_line_indexes(
    lines: list[str], sections: list[Section]
) -> set[int]:
    indexes: set[int] = set()
    cases_section = _find_section(sections, ("四、参考案例",))
    for index, line in enumerate(lines):
        if not re.match(r"^\s*>", line):
            continue
        in_cases = (
            cases_section is not None
            and cases_section.start < index < cases_section.end
        )
        if in_cases or CASE_LINK_RE.search(line):
            indexes.add(index)
    return indexes

def _check_conclusions(lines: list[str], section: Section | None) -> list[LintIssue]:
    if section is None:
        return []
    issues: list[LintIssue] = []
    for index in range(section.start + 1, section.end):
        line = lines[index]
        if DOUBLE_CASE_SUFFIX_RE.search(line):
            issues.append(
                LintIssue(
                    "E108",
                    _line_number(index),
                    "避免案件名称后重复“案”；案例援引可按上下文自然表述",
                )
            )
        if ROLE_LABEL_RE.match(line):
            issues.append(
                LintIssue("E104", _line_number(index), "基本结论不得外显内部段落职责标签")
            )
        if PFC_LABEL_RE.match(line):
            issues.append(
                LintIssue("E105", _line_number(index), "基本结论不得外显 P-F-C 过程标签")
            )
        for label in NON_ADMISSIBLE_LABELS:
            if label in line:
                issues.append(
                    LintIssue("E101", _line_number(index), f"结论章节不得使用非准入证据标签：{label}")
                )
    question_starts = [
        index
        for index in range(section.start + 1, section.end)
        if CONCLUSION_QUESTION_RE.match(lines[index])
    ]
    if not question_starts:
        issues.append(
            LintIssue("E106", _line_number(section.start), "基本结论未识别到非空的 H3/H4 问题标题")
        )
    return issues

def _check_source_labels(lines: list[str]) -> list[LintIssue]:
    issues: list[LintIssue] = []
    for index, line in enumerate(lines):
        for label in SOURCE_LABEL_RE.findall(line):
            if label not in ALLOWED_SOURCE_LABELS and not label.startswith("[来源"):
                issues.append(
                    LintIssue("E103", _line_number(index), f"使用了未定义的来源标签：{label}")
                )
    return issues

def _check_visible_metadata_lines(lines: list[str]) -> list[LintIssue]:
    issues: list[LintIssue] = []
    for index, line in enumerate(lines):
        if VISIBLE_METADATA_LINE_RE.match(line) or VISIBLE_DATABASE_NAME_RE.search(line):
            issues.append(
                LintIssue(
                    "E208",
                    _line_number(index),
                    "最终报告不得包含可见来源元数据或数据库名称",
                )
            )
    return issues

def _norm_blocks(lines: list[str], section: Section) -> list[tuple[int, int]]:
    starts = [
        index
        for index in range(section.start + 1, section.end)
        if NORM_HEADING_CANDIDATE_RE.match(lines[index].strip())
    ]
    return [
        (start, starts[index + 1] if index + 1 < len(starts) else section.end)
        for index, start in enumerate(starts)
    ]

def _check_norm_section(lines: list[str], section: Section | None) -> list[LintIssue]:
    if section is None:
        return []
    issues: list[LintIssue] = []
    for index in range(section.start + 1, section.end):
        line = lines[index]
        if NORM_EXPLANATION_RE.match(line):
            issues.append(
                LintIssue("E201", _line_number(index), "法律规定章节不得包含解读、释义、要点或分析")
            )
        if "规定原文" in line:
            issues.append(
                LintIssue("E207", _line_number(index), "法律规定章节不得出现「规定原文」字样")
            )
        if STANDALONE_NORM_STATUS_RE.match(line):
            issues.append(
                LintIssue("E210", _line_number(index), "效力状态必须只跟在法条标题后，不得另起一行重复展示")
            )
        if NORM_HEADING_CANDIDATE_RE.match(line.strip()):
            heading_match = NORM_HEADING_RE.fullmatch(line.strip())
            locator_error = None
            if heading_match:
                try:
                    parse_full_norm_locator(heading_match.group("locator"))
                except ValueError as exc:
                    locator_error = str(exc)
            if not heading_match or locator_error:
                detail = f"：{locator_error}" if locator_error else ""
                issues.append(
                    LintIssue(
                        "E206",
                        _line_number(index),
                        "法条标题格式错误；须为 **《规范》第X条**（受控效力状态） <a id=\"norm-ID\"></a>"
                        + detail,
                    )
                )

    blocks = _norm_blocks(lines, section)
    if not blocks:
        issues.append(LintIssue("E202", _line_number(section.start), "法律规定章节未识别到法条条目（标题须为 **《规范》第X条** + 同行（效力状态））"))
        return issues

    for start, end in blocks:
        heading = lines[start]
        block = "\n".join(lines[start:end])
        if SOURCE_LABEL_RE.search(heading):
            issues.append(
                LintIssue("E205", _line_number(start), "法条标题不得包含来源标签（效力状态已在标题同行）")
            )
        if re.search(r"《《|》《", block):
            issues.append(
                LintIssue("E209", _line_number(start), "法条条目出现重复或相邻书名号")
            )
    return issues

def _case_blocks(lines: list[str], section: Section) -> list[tuple[int, int]]:
    starts = [
        index
        for index in range(section.start + 1, section.end)
        if CASE_HEADING_RE.match(lines[index])
    ]
    return [
        (start, starts[index + 1] if index + 1 < len(starts) else section.end)
        for index, start in enumerate(starts)
    ]

def _check_case_section(lines: list[str], section: Section | None) -> list[LintIssue]:
    if section is None:
        return []
    issues: list[LintIssue] = []
    content = lines[section.start + 1 : section.end]

    for offset, line in enumerate(content, start=section.start + 1):
        for label in NON_ADMISSIBLE_LABELS:
            if label in line:
                issues.append(
                    LintIssue("E303", _line_number(offset), f"参考案例章节不得使用非原文证据标签：{label}")
                )

    blocks = _case_blocks(lines, section)
    if not blocks:
        nonempty_lines = [line.strip() for line in content if line.strip()]
        if nonempty_lines == [EMPTY_CASE_SECTION_NOTICE]:
            return issues
        issues.append(
            LintIssue("E304", _line_number(section.start), "参考案例章节未识别到案例条目")
        )
        return issues

    for start, end in blocks:
        heading = lines[start]
        block_lines = lines[start:end]
        block = "\n".join(block_lines)
        if not CASE_ENTRY_HEADING_RE.fullmatch(heading):
            issues.append(
                LintIssue(
                    "E305",
                    _line_number(start),
                    '案例标题必须使用“### 案例X｜案件名称 <a id="case-N"></a>”格式',
                )
            )
        if re.search(r"【[^】\n]*\d{4}[^】\n]*号】", heading) or re.search(
            r"[（(]\d{4}[^）)\n]{0,60}号[）)]", heading
        ):
            issues.append(
                LintIssue("E309", _line_number(start), "案例标题不得重复案号（案号只出现在案件信息行）")
            )
        if SOURCE_LABEL_RE.search(heading):
            issues.append(
                LintIssue("E308", _line_number(start), "案例标题不得包含来源标签（如 [案例原文]）")
            )
        if not all(field in block for field in ("案号", "法院", "日期", "程序")):
            issues.append(LintIssue("E306", _line_number(start), "案例条目缺少案号、法院、日期或程序信息"))
        if VISIBLE_DATABASE_NAME_RE.search(block) and not any(
            VISIBLE_METADATA_LINE_RE.match(line) for line in block_lines
        ):
            issues.append(
                LintIssue("E310", _line_number(start), "案例条目不得显示数据库名称")
            )
        quote_lines = [line for line in block_lines if re.match(r"^>\s*\S", line)]
        if not quote_lines:
            issues.append(LintIssue("E307", _line_number(start), "案例条目缺少法院说理原文 blockquote"))
    return issues

def _check_unresolved_markers(lines: list[str]) -> list[LintIssue]:
    issues: list[LintIssue] = []
    patterns = [
        (re.compile(r"\{\{CASE_REF:[^}]*\}\}"), "E241", "未解析的 CASE_REF 标记"),
        (re.compile(r"\{\{NORM_NOTE:[^}]*\}\}"), "E242", "未解析的 NORM_NOTE 标记"),
        (re.compile(r"\{\{NORM_STATUS:[^}]*\}\}"), "E246", "未解析的 NORM_STATUS 标记"),
        (re.compile(r"\{\{CASE_ANCHOR:[^}]*\}\}"), "E243", "未解析的 CASE_ANCHOR 标记"),
        (re.compile(r"\{\{NORM_ANCHOR:[^}]*\}\}"), "E244", "未解析的 NORM_ANCHOR 标记"),
        (re.compile(r"\{\{CASE_QUOTE:[^}]*\}\}"), "E245", "未解析的 CASE_QUOTE 标记"),
    ]
    for i, line in enumerate(lines, 1):
        for pattern, code, msg in patterns:
            if pattern.search(line):
                issues.append(LintIssue(code, i, msg))
    return issues

def _check_case_link_targets(lines: list[str]) -> list[LintIssue]:
    issues: list[LintIssue] = []
    link_re = CASE_LINK_RE
    anchor_re = re.compile(r'id="(case-\d+)"')

    targets: set[str] = set()
    for line in lines:
        for m in anchor_re.finditer(line):
            targets.add(m.group(1))

    for i, line in enumerate(lines, 1):
        for m in link_re.finditer(line):
            target = m.group(1)
            if target not in targets:
                issues.append(LintIssue("E221", i, f"案例链接目标不存在: #{target}"))
    return issues

def _check_footnotes(lines: list[str]) -> list[LintIssue]:
    issues: list[LintIssue] = []
    ref_re = re.compile(r"\[\^([A-Za-z0-9_-]+)\](?!:)")
    def_re = re.compile(r"^\[\^([A-Za-z0-9_-]+)\]:")

    refs: list[tuple[str, int]] = []
    definitions: set[str] = set()

    for line_number, line in enumerate(lines, start=1):
        if def_re.match(line):
            definitions.add(def_re.match(line).group(1))
        else:
            refs.extend((match.group(1), line_number) for match in ref_re.finditer(line))

    for footnote_id, line_number in refs:
        if footnote_id not in definitions:
            issues.append(
                LintIssue("E232", line_number, f"脚注引用缺少定义：{footnote_id}")
            )
    return issues

def _check_bold_markers(lines: list[str]) -> list[LintIssue]:
    issues: list[LintIssue] = []
    inline_code_re = re.compile(r"`[^`]*`")
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("```"):
            continue
        cleaned = inline_code_re.sub("", line)
        if cleaned.count("**") % 2 == 1:
            issues.append(
                LintIssue(
                    "E251",
                    _line_number(index),
                    "存在未闭合的加粗标记 **，请成对闭合（如 **【…】**）",
                )
            )
    return issues

def lint_report(path: Path) -> list[LintIssue]:
    lines = path.read_text(encoding="utf-8").splitlines()
    sections = _sections(lines)
    conclusion = _find_section(sections, ("二、基本结论", "二、法律分析意见"))
    norms = _find_section(sections, ("三、检索结果/法律规定",))
    cases = _find_section(sections, ("四、参考案例",))

    issues: list[LintIssue] = []
    issues.extend(_check_required_structure(lines, sections))
    issues.extend(_check_source_labels(lines))
    issues.extend(_check_visible_metadata_lines(lines))
    issues.extend(_check_conclusions(lines, conclusion))
    issues.extend(_check_norm_section(lines, norms))
    issues.extend(_check_case_section(lines, cases))
    issues.extend(_check_unresolved_markers(lines))
    issues.extend(_check_case_link_targets(lines))
    issues.extend(_check_footnotes(lines))
    issues.extend(_check_bold_markers(lines))
    return sorted(issues, key=lambda issue: (issue.line, issue.code))

def main() -> int:
    parser = argparse.ArgumentParser(description="Lint legal research report Markdown")
    parser.add_argument("input", type=Path, help="Markdown report to lint")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = parser.parse_args()

    issues = lint_report(args.input)
    errors = [issue for issue in issues if issue.severity == "error"]
    warnings = [issue for issue in issues if issue.severity == "warn"]
    if args.json:
        print(json.dumps([asdict(issue) for issue in issues], ensure_ascii=False, indent=2))
    else:
        for issue in issues:
            marker = "WARN " if issue.severity == "warn" else "ERROR"
            print(f"{args.input}:{issue.line}: {marker} {issue.code} {issue.message}")
        if errors:
            print(f"lint failed: {len(errors)} error(s), {len(warnings)} warning(s)")
        elif warnings:
            print(f"lint passed with warnings: {len(warnings)} warning(s)")
        else:
            print(f"lint passed: {args.input}")
    return 1 if errors else 0

if __name__ == "__main__":
    raise SystemExit(main())
