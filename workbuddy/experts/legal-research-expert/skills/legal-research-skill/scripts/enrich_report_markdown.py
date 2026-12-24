
from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
from pathlib import Path

from case_research_contract import (
    CASE_RESEARCH_FILENAME,
    case_identity_index,
    is_report_eligible,
    load_case_research,
)
from ledger_contract import (
    CONTROLLED_NORM_STATUSES,
    article_conflict,
    is_formal_norm_type,
    normalize_nested_bookmarks,
    parse_evidence_ledger,
    resolve_norm_locator,
)

_CN = "零一二三四五六七八九十"

def to_cn(n: int) -> str:
    if n <= 0:
        return str(n)
    if n < 10:
        return _CN[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + _CN[n % 10]
    t, o = divmod(n, 10)
    return _CN[t] + "十" + (_CN[o] if o else "")

_QUOTE_PROTECT_RE = re.compile(r"`[^`]*`|<[^>]+>")

def _normalize_cjk_quotes_segment_with_state(
    text: str, is_open: bool
) -> tuple[str, bool]:
    result: list[str] = []
    for ch in text:
        if ch != '"':
            result.append(ch)
            continue
        result.append("\u201c" if is_open else "\u201d")
        is_open = not is_open
    return "".join(result), is_open

def _normalize_cjk_quotes_segment(text: str) -> str:
    normalized, _ = _normalize_cjk_quotes_segment_with_state(text, True)
    return normalized

def normalize_cjk_quotes(text: str) -> str:
    out_lines: list[str] = []
    for line in text.split("\n"):
        parts: list[str] = []
        last = 0
        is_open = True
        for m in _QUOTE_PROTECT_RE.finditer(line):
            normalized, is_open = _normalize_cjk_quotes_segment_with_state(
                line[last:m.start()], is_open
            )
            parts.append(normalized)
            parts.append(m.group(0))
            last = m.end()
        normalized, _ = _normalize_cjk_quotes_segment_with_state(line[last:], is_open)
        parts.append(normalized)
        out_lines.append("".join(parts))
    return "\n".join(out_lines)

def _normalize_report_quotes_preserving_case_blocks(text: str) -> str:
    lines = text.splitlines(keepends=True)
    case_link_re = re.compile(
        r"\[（见案例[^\]\n]+）\]\(#case-[1-9]\d*\)"
    )
    protected: dict[str, str] = {}
    output: list[str] = []
    in_reference_cases = False
    index = 0

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if re.match(r"^##\s+", stripped):
            in_reference_cases = stripped == "## 四、参考案例"

        if not re.match(r"^\s*>", line):
            output.append(line)
            index += 1
            continue

        block_lines = [line]
        next_index = index + 1
        while next_index < len(lines) and re.match(r"^\s*>", lines[next_index]):
            block_lines.append(lines[next_index])
            next_index += 1
        block = "".join(block_lines)
        if in_reference_cases or case_link_re.search(block):
            token = f"\ue000CASE_BLOCK_{len(protected)}\ue001"
            while token in text:
                token += "_"
            protected[token] = block
            output.append(token)
        else:
            output.append(block)
        index = next_index

    normalized = normalize_cjk_quotes("".join(output))
    for token, block in protected.items():
        normalized = normalized.replace(token, block)
    return normalized

_CASE_REF_RE = re.compile(r"\{\{CASE_REF:([A-Za-z0-9_-]+)(?:@(Q[1-9]\d*))?\}\}")
_ANY_CASE_REF_RE = re.compile(r"\{\{CASE_REF:[^{}\n]+\}\}")
_NORM_NOTE_RE = re.compile(r"\{\{NORM_NOTE:([A-Za-z0-9_-]+)\}\}")
_NORM_STATUS_RE = re.compile(r"\{\{NORM_STATUS:([A-Za-z0-9_-]+)\}\}")
_CASE_ANCHOR_RE = re.compile(r"\{\{CASE_ANCHOR:([A-Za-z0-9_-]+)\}\}")
_NORM_ANCHOR_RE = re.compile(r"\{\{NORM_ANCHOR:([A-Za-z0-9_-]+)\}\}")
_CASE_QUOTE_RE = re.compile(r"\{\{CASE_QUOTE:([A-Za-z0-9_-]+)\}\}")

def _load_case_research_records(
    working_dir: str,
    required_case_ids: set[str],
    errors: list[str],
) -> dict[tuple[str, str], dict]:
    if not required_case_ids:
        return {}

    path = Path(working_dir) / CASE_RESEARCH_FILENAME
    records, issues = load_case_research(path)
    for issue in issues:
        location = f"{issue.path}:{issue.line_number}" if issue.line_number else str(issue.path)
        errors.append(f"ERROR: {location}: {issue.code} {issue.message}")
    if issues:
        return {}

    identities, identity_issues = case_identity_index(records)
    for issue in identity_issues:
        errors.append(f"ERROR: {CASE_RESEARCH_FILENAME}: {issue.code} {issue.message}")
    if identity_issues:
        return {}

    for case_id in sorted(required_case_ids - identities.keys()):
        errors.append(
            f"ERROR: {CASE_RESEARCH_FILENAME} 缺少 case_id '{case_id}' 的唯一身份记录"
        )
    return records

_RELATION_BR_RE = re.compile(r"(?i)<br\s*/?>")
_RELATION_QUOTE_TRANSLATION = str.maketrans(
    {"“": '"', "”": '"', "＂": '"', "‘": "'", "’": "'", "＇": "'"}
)

def _normalize_quote_for_relation(value: str) -> str:
    compact = re.sub(r"\s+", "", _RELATION_BR_RE.sub("", value or ""))
    return compact.translate(_RELATION_QUOTE_TRANSLATION)

def _normalize_reasoning_block(
    quote: str,
    cid: str,
    question_id: str,
    errors: list[str],
    source_name: str,
) -> str | None:
    quote = (quote or "").strip()
    if not quote:
        errors.append(
            f"ERROR: empty {source_name} for case '{cid}' question '{question_id}'"
        )
        return None
    quote = re.sub(r"(?i)<br\s*/?>\s*<br\s*/?>", "\n\n", quote)
    quote = quote.replace("\\n\\n", "\n\n")
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", quote) if p.strip()]
    if not paragraphs:
        errors.append(
            f"ERROR: empty {source_name} for case '{cid}' question '{question_id}'"
        )
        return None
    normalized_paragraphs = [
        re.sub(r"\s+", " ", re.sub(r"(?i)<br\s*/?>", " ", paragraph)).strip()
        for paragraph in paragraphs
    ]
    block = "\n\n".join(normalized_paragraphs)
    return block

def _case_body_quote(
    cid: str,
    question_id: str,
    cases: dict,
    case_body_uses: dict,
    case_records: dict[tuple[str, str], dict],
    errors: list[str],
) -> str | None:
    if cid not in cases:
        errors.append(f"ERROR: unknown case_id '{cid}' in CASE_REF")
        return None
    key = (cid, question_id)
    record = case_records.get(key)
    if record is None:
        errors.append(
            f"ERROR: CASE_REF '{cid}' question '{question_id}' lacks {CASE_RESEARCH_FILENAME} record"
        )
        return None
    if not is_report_eligible(record):
        errors.append(
            f"ERROR: CASE_REF '{cid}' question '{question_id}' is not report-eligible in {CASE_RESEARCH_FILENAME}"
        )
        return None
    row = case_body_uses.get(key)
    if row is None:
        errors.append(
            f"ERROR: CASE_REF '{cid}' question '{question_id}' lacks an evidence-ledger.md case_body_uses row"
        )
        return None
    body_quote = row.get("body_quote", "").strip()
    reasoning_unit = record.get("reasoning", {}).get("reasoning_unit", "")
    body_norm = _normalize_quote_for_relation(body_quote)
    reasoning_norm = _normalize_quote_for_relation(reasoning_unit)
    if body_norm and body_norm not in reasoning_norm:
        errors.append(
            f"ERROR: CASE_REF '{cid}' question '{question_id}' body_quote is not a substring "
            f"of {CASE_RESEARCH_FILENAME} reasoning_unit"
        )
        return None
    return _normalize_reasoning_block(
        body_quote, cid, question_id, errors, "body_quote"
    )

def _case_jsonl_reasoning(
    cid: str,
    question_id: str,
    cases: dict,
    case_records: dict[tuple[str, str], dict],
    errors: list[str],
) -> str | None:
    if cid not in cases:
        errors.append(f"ERROR: unknown case_id '{cid}' in CASE_QUOTE")
        return None
    record = case_records.get((cid, question_id))
    if record is None:
        errors.append(
            f"ERROR: CASE_QUOTE '{cid}' question '{question_id}' lacks {CASE_RESEARCH_FILENAME} record"
        )
        return None
    if not is_report_eligible(record):
        errors.append(
            f"ERROR: CASE_QUOTE '{cid}' question '{question_id}' is not report-eligible in {CASE_RESEARCH_FILENAME}"
        )
        return None
    reasoning = record.get("reasoning", {})
    if not reasoning.get("quote_locator", "").strip():
        errors.append(
            f"ERROR: empty quote_locator for case '{cid}' question '{question_id}'"
        )
        return None
    return _normalize_reasoning_block(
        reasoning.get("reasoning_unit", ""),
        cid,
        question_id,
        errors,
        "reasoning_unit",
    )

def _quote_preview(value: str, limit: int = 100) -> str:
    compact = re.sub(r"\s+", " ", value).strip()
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1] + "…"

def _demote_inner_double_quotes(value: str, evidence_id: str, errors: list[str]) -> str:
    value = value.strip()
    if len(value) >= 2 and (
        (value.startswith('"') and value.endswith('"'))
        or (value.startswith("“") and value.endswith("”"))
    ):
        value = value[1:-1]
    value = re.sub(r"“([^“”]*)”", r"‘\1’", value)
    if value.count('"') % 2:
        errors.append(
            f"ERROR: evidence_id '{evidence_id}' 的规范原文含未闭合半角双引号；"
            "请核对证据台账原文，不得由增强器猜测修复"
        )
        return value
    result: list[str] = []
    is_open = True
    for ch in value:
        if ch != '"':
            result.append(ch)
            continue
        result.append("‘" if is_open else "’")
        is_open = not is_open
    return "".join(result)

def _case_blockquote_before_marker(
    text: str, marker_start: int, marker_end: int
) -> tuple[str, str] | None:
    line_start = text.rfind("\n", 0, marker_start) + 1
    line_end = text.find("\n", marker_end)
    if line_end == -1:
        line_end = len(text)
    marker_prefix = text[line_start:marker_start]
    if not re.match(r"^\s*>\s?", marker_prefix):
        return None

    block_start = line_start
    while block_start > 0:
        previous_end = block_start - 1
        previous_start = text.rfind("\n", 0, previous_end) + 1
        previous_line = text[previous_start:previous_end]
        if not re.match(r"^\s*>", previous_line):
            break
        block_start = previous_start

    quote_lines: list[str] = []
    for line in text[block_start:marker_start].splitlines():
        quote_lines.append(re.sub(r"^\s*>\s?", "", line, count=1))
    return "\n".join(quote_lines).strip(), text[marker_end:line_end]

def _validate_case_ref_quotes(
    text: str,
    cases: dict,
    case_body_uses: dict,
    case_records: dict[tuple[str, str], dict],
    errors: list,
) -> tuple[dict[tuple[int, int], str], set[tuple[str, str]]]:
    occurrences: dict[str, int] = {}
    direct_citations: set[str] = set()
    used_case_questions: set[tuple[str, str]] = set()
    injections: dict[tuple[int, int], str] = {}

    for match in _CASE_REF_RE.finditer(text):
        cid = match.group(1)
        question_id = match.group(2) or cases.get(cid, {}).get("primary_question_id", "")
        occurrences[cid] = occurrences.get(cid, 0) + 1
        occurrence = occurrences[cid]
        line_number = text.count("\n", 0, match.start()) + 1

        record = case_records.get((cid, question_id))
        if record is None:
            errors.append(
                f"ERROR: draft line {line_number}: CASE_REF '{cid}' for "
                f"question '{question_id}' lacks a {CASE_RESEARCH_FILENAME} record"
            )
        elif not is_report_eligible(record):
            errors.append(
                f"ERROR: draft line {line_number}: CASE_REF '{cid}' for "
                f"question '{question_id}' is not report-eligible in {CASE_RESEARCH_FILENAME}"
            )

        blockquote = _case_blockquote_before_marker(text, match.start(), match.end())
        if blockquote is not None:
            direct_citations.add(cid)
            used_case_questions.add((cid, question_id))
            body_quote, trailing = blockquote
            if not body_quote:
                excerpt = _case_body_quote(
                    cid,
                    question_id,
                    cases,
                    case_body_uses,
                    case_records,
                    errors,
                )
                if excerpt is not None:
                    injections[(match.start(), match.end())] = excerpt
            else:
                errors.append(
                    f"ERROR: draft line {line_number}: CASE_REF '{cid}' occurrence "
                    f"{occurrence}: 手写法院说理原文格式已停用（实际内容="
                    f"{_quote_preview(body_quote)!r}）；请改为只含标记的引用块 "
                    f"> {{{{CASE_REF:{cid}}}}}，"
                    "由脚本从台账 body_quote 逐字注入"
                )
            if trailing.strip():
                errors.append(
                    f"ERROR: draft line {line_number}: CASE_REF '{cid}' occurrence "
                    f"{occurrence}: CASE_REF 引用块行只包含标记本身，标记后不得有其他内容；"
                    f"请改为只含标记的引用块 > {{{{CASE_REF:{cid}}}}}，"
                    "正文法院引文由脚本从台账 body_quote 注入"
                )
            continue

    for cid in sorted(cases):
        if cid not in direct_citations:
            errors.append(
                f"ERROR: report case '{cid}' has no court-opinion CASE_REF in a "
                "marker-only Markdown blockquote"
            )
    return injections, used_case_questions

def _section_slice(text: str, heading: str, next_heading: str | None = None) -> str | None:
    start = re.search(rf"^##\s+{re.escape(heading)}\s*$", text, re.MULTILINE)
    if not start:
        return None
    if next_heading is None:
        return text[start.end() :]
    end = re.search(rf"^##\s+{re.escape(next_heading)}\s*$", text[start.end() :], re.MULTILINE)
    if not end:
        return None
    return text[start.end() : start.end() + end.start()]

def _validate_case_marker_coverage(text: str, cases: dict, errors: list) -> None:
    body = _section_slice(text, "二、基本结论", "三、检索结果/法律规定")
    tail = _section_slice(text, "四、参考案例", "法律声明")
    if body is None:
        errors.append("ERROR: cannot verify case coverage because 二、基本结论 is missing")
        return
    if tail is None:
        errors.append("ERROR: cannot verify case coverage because 四、参考案例 is missing")
        return

    mapped = set(cases)
    body_refs = [match.group(1) for match in _CASE_REF_RE.finditer(body)]
    tail_quotes = _CASE_QUOTE_RE.findall(tail)
    tail_anchors = _CASE_ANCHOR_RE.findall(tail)

    for cid in sorted(mapped):
        if cid not in body_refs:
            errors.append(
                f"ERROR: report case '{cid}' appears in the mapping but has no CASE_REF in 二、基本结论"
            )
        if tail_quotes.count(cid) != 1:
            errors.append(
                f"ERROR: report case '{cid}' must have exactly one CASE_QUOTE in 四、参考案例"
            )
        if tail_anchors.count(cid) != 1:
            errors.append(
                f"ERROR: report case '{cid}' must have exactly one CASE_ANCHOR in 四、参考案例"
            )

    for cid in sorted(set(body_refs + tail_quotes + tail_anchors).difference(mapped)):
        errors.append(f"ERROR: case marker references unmapped case_id '{cid}'")

    if len(_CASE_QUOTE_RE.findall(text)) != len(tail_quotes):
        errors.append("ERROR: CASE_QUOTE markers may appear only in 四、参考案例")
    if len(_CASE_ANCHOR_RE.findall(text)) != len(tail_anchors):
        errors.append("ERROR: CASE_ANCHOR markers may appear only in 四、参考案例")

def _validate_norm_anchor_coverage(text: str, citations: dict, errors: list) -> None:
    anchors = _NORM_ANCHOR_RE.findall(text)
    for eid in anchors:
        if eid not in citations:
            errors.append(
                f"ERROR: NORM_ANCHOR references unknown evidence_id '{eid}'"
            )
    seen: dict[str, int] = {}
    for eid in anchors:
        seen[eid] = seen.get(eid, 0) + 1
    for eid, count in sorted(seen.items()):
        if count > 1:
            errors.append(
                f"ERROR: NORM_ANCHOR for '{eid}' appears {count} times; each norm anchor must be unique"
            )

def _replace_case_refs(
    text: str,
    cases: dict,
    injections: dict[tuple[int, int], str],
    errors: list,
) -> str:
    def repl(m):
        cid = m.group(1)
        if cid not in cases:
            errors.append(f"ERROR: unknown case_id '{cid}' in CASE_REF at pos {m.start()}")
            return m.group(0)
        e = cases[cid]
        link = f"[（见{e.get('report_case_label', '')}）](#{e.get('anchor_id', '')})"
        excerpt = injections.get((m.start(), m.end()))
        if excerpt is None:
            return link
        rendered_excerpt = excerpt.replace("\n\n", "\n>\n> ")
        return f"{rendered_excerpt}{link}"

    return _CASE_REF_RE.sub(repl, text)

def _replace_case_anchors(text: str, cases: dict, errors: list) -> str:
    def repl(m):
        cid = m.group(1)
        if cid not in cases:
            errors.append(f"ERROR: unknown case_id '{cid}' in CASE_ANCHOR at pos {m.start()}")
            return m.group(0)
        return f'<a id="{cases[cid].get("anchor_id", "")}"></a>'

    return _CASE_ANCHOR_RE.sub(repl, text)

def _replace_case_quotes(
    text: str,
    cases: dict,
    case_records: dict[tuple[str, str], dict],
    used_case_questions: set[tuple[str, str]],
    errors: list,
) -> str:

    def as_blockquote(reasoning_block: str) -> str:
        paragraphs = reasoning_block.split("\n\n")
        return "\n>\n".join(f"> {paragraph}" for paragraph in paragraphs)

    def repl(m):
        cid = m.group(1)
        if cid not in cases:
            errors.append(f"ERROR: unknown case_id '{cid}' in CASE_QUOTE")
            return m.group(0)
        primary_question_id = cases[cid].get("primary_question_id", "")
        question_ids = sorted(
            {
                question_id
                for case_id, question_id in used_case_questions
                if case_id == cid
            },
            key=lambda question_id: (
                question_id != primary_question_id,
                question_id,
            ),
        )
        if not question_ids:
            errors.append(
                f"ERROR: CASE_QUOTE '{cid}' has no actually used body question"
            )
            return m.group(0)

        blocks: list[str] = []
        seen_reasoning: set[str] = set()
        for question_id in question_ids:
            reasoning_block = _case_jsonl_reasoning(
                cid, question_id, cases, case_records, errors
            )
            if reasoning_block is None or reasoning_block in seen_reasoning:
                continue
            seen_reasoning.add(reasoning_block)
            quote = as_blockquote(reasoning_block)
            if blocks or question_id != primary_question_id:
                quote = f"**{question_id} 的法院说理：**\n\n{quote}"
            blocks.append(quote)
        if not blocks:
            return m.group(0)
        return "\n\n".join(blocks)

    return _CASE_QUOTE_RE.sub(repl, text)

def _replace_norm_anchors(text: str, errors: list) -> str:
    return _NORM_ANCHOR_RE.sub(
        lambda m: f'<a id="norm-{m.group(1)}"></a>', text
    )

def _replace_norm_notes(
    text: str, citations: dict, evidence: dict, errors: list
) -> str:
    seen_ids: list[str] = []

    def repl_ref(m):
        eid = m.group(1)
        if eid not in citations:
            errors.append(
                f"ERROR: unknown evidence_id '{eid}' in NORM_NOTE at pos {m.start()}"
            )
            return m.group(0)
        if eid not in seen_ids:
            seen_ids.append(eid)
        return f"[^{eid}]"

    text = _NORM_NOTE_RE.sub(repl_ref, text)

    if not seen_ids:
        return text

    defs: list[str] = []
    for eid in seen_ids:
        ev_row = evidence.get(eid, {})
        if not ev_row:
            errors.append(f"ERROR: unknown evidence_id '{eid}' in NORM_NOTE mapping")
            defs.append(f"[^{eid}]: （规范证据缺失）")
            continue
        if ev_row.get("admissible", "").strip().lower() != "yes":
            errors.append(f"ERROR: evidence_id '{eid}' is not admissible=yes")
            continue
        evidence_type = ev_row.get("type", "")
        if not is_formal_norm_type(evidence_type):
            errors.append(f"ERROR: evidence_id '{eid}' does not use a formal norm type")
            continue
        quote = ev_row.get("original_text_or_quote", "")
        if not quote:
            errors.append(f"ERROR: no original text found for evidence_id '{eid}'")
            continue
        display_quote = _demote_inner_double_quotes(quote, eid, errors)

        citation = citations[eid]
        if article_conflict(citation.get("article", ""), ev_row.get("quote_locator", "")):
            errors.append(
                f"ERROR: evidence_id '{eid}' 的 citations.article 与 quote_locator 冲突；"
                "citations.article 不参与渲染，请将完整定位写入 quote_locator 并保持条号一致"
            )
            continue
        try:
            norm_locator = resolve_norm_locator(
                ev_row.get("source_name", ""), ev_row.get("quote_locator", "")
            )
        except ValueError as exc:
            errors.append(f"ERROR: evidence_id '{eid}' 规范定位无效：{exc}")
            continue
        anchor = f"norm-{eid}"
        defs.append(
            f'[^{eid}]: {norm_locator}："{display_quote}" [完整法条](#{anchor})'
        )

    text = text.rstrip() + "\n\n" + "\n\n".join(defs) + "\n"
    return text

def _replace_norm_status(text: str, evidence: dict, errors: list) -> str:
    def repl(m):
        eid = m.group(1)
        row = evidence.get(eid, {})
        if not row:
            errors.append(f"ERROR: unknown evidence_id '{eid}' in NORM_STATUS")
            return m.group(0)
        if row.get("admissible", "").strip().lower() != "yes":
            errors.append(f"ERROR: evidence_id '{eid}' in NORM_STATUS is not admissible=yes")
            return m.group(0)
        status = row.get("verification_status", "").strip()
        if status not in CONTROLLED_NORM_STATUSES:
            errors.append(
                f"ERROR: evidence_id '{eid}' 的 verification_status '{status}' 不在受控枚举内"
            )
            return m.group(0)
        return f"（{status}）"

    return _NORM_STATUS_RE.sub(repl, text)

def _check_unresolved(text: str, errors: list):
    for pat, name in [
        (_ANY_CASE_REF_RE, "CASE_REF"),
        (_NORM_NOTE_RE, "NORM_NOTE"),
        (_NORM_STATUS_RE, "NORM_STATUS"),
        (_CASE_ANCHOR_RE, "CASE_ANCHOR"),
        (_NORM_ANCHOR_RE, "NORM_ANCHOR"),
        (_CASE_QUOTE_RE, "CASE_QUOTE"),
    ]:
        for m in pat.finditer(text):
            line = text[: m.start()].count("\n") + 1
            errors.append(f"ERROR: unresolved {name} at line {line}: {m.group(0)}")

def enrich(draft_path: str, working_dir: str, output_path: str) -> int:
    errors: list[str] = []

    draft = Path(draft_path).read_text(encoding="utf-8")
    try:
        ledger = parse_evidence_ledger(working_dir)
    except (OSError, ValueError) as exc:
        errors.append(f"ERROR: cannot parse evidence-ledger.md: {exc}")
        ledger = {
            "cases": {},
            "citations": {},
            "evidence": {},
            "case_body_uses": {},
        }
    cases = ledger["cases"]
    citations = ledger["citations"]
    evidence = ledger["evidence"]
    case_body_uses = ledger["case_body_uses"]

    if not cases and not citations:
        print("WARN: no case mappings or citation groups found in evidence-ledger.md")

    for cid in sorted(set(ledger.get("duplicate_cases", []))):
        errors.append(f"ERROR: 案例编号映射出现重复 case_id: {cid}")
    for eid in sorted(set(ledger.get("duplicate_citations", []))):
        errors.append(f"ERROR: 规范引用映射出现重复 evidence_id: {eid}")
    for eid in sorted(set(ledger.get("duplicate_evidence", []))):
        errors.append(f"ERROR: 证据表出现重复 evidence_id: {eid}")
    for case_id, question_id in sorted(
        set(ledger.get("duplicate_case_body_uses", []))
    ):
        errors.append(
            "ERROR: 案例正文使用出现重复 "
            f"case_id/question_id: {case_id}/{question_id}"
        )

    text = draft
    _validate_case_marker_coverage(text, cases, errors)
    _validate_norm_anchor_coverage(text, citations, errors)
    case_records = _load_case_research_records(working_dir, set(cases), errors)
    case_ref_injections, used_case_questions = _validate_case_ref_quotes(
        text,
        cases,
        case_body_uses,
        case_records,
        errors,
    )
    text = _replace_case_refs(text, cases, case_ref_injections, errors)
    text = _replace_case_anchors(text, cases, errors)
    text = _replace_case_quotes(
        text, cases, case_records, used_case_questions, errors
    )
    text = _replace_norm_anchors(text, errors)
    text = _replace_norm_status(text, evidence, errors)
    text = _replace_norm_notes(text, citations, evidence, errors)
    _check_unresolved(text, errors)

    text = _normalize_report_quotes_preserving_case_blocks(text)

    if errors:
        print(f"\n{'='*60}")
        print(f"FAILED: {len(errors)} error(s)")
        print(f"{'='*60}")
        for e in errors:
            print(f"  {e}")
        print(f"\nOutput not written: {output_path}")
        print(f"Draft preserved: {draft_path}")
        return 1

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=str(Path(output_path).parent), delete=False
    ) as f:
        f.write(text)
        tmp = f.name
    os.replace(tmp, output_path)

    print(f"OK: enriched Markdown → {output_path}")
    print(f"  Cases: {len(cases)}, Citations: {len(citations)}, Evidence: {len(evidence)}")
    return 0

def main():
    p = argparse.ArgumentParser(
        description="Enrich report Markdown with case links and norm footnotes"
    )
    p.add_argument("--draft", required=True, help="AI 起草的含标记 Markdown")
    p.add_argument("--working-dir", required=True, help="working 目录")
    p.add_argument("--output", required=True, help="输出 Markdown")
    args = p.parse_args()
    sys.exit(enrich(args.draft, args.working_dir, args.output))

if __name__ == "__main__":
    main()
