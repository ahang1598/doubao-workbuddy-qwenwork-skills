#!/usr/bin/env python3
"""写作阶段门卫（英文侧）：校验英文论文正文的确定性形态风险。

判定逻辑搬自旧 literature-verification/validate_run.py 的引用格式与章节顺序
检查，去掉 workflow 状态机依赖，改为读 meta.json + 直接扫正文。覆盖：
词数区间、章节顺序、引用体例（APA7/MLA9/Chicago18）标题与形态、
验真中间痕迹残留、默认体例禁 note 标记、正文禁列表。

不判断学术质量与论证对错。失败一次报全 + 可执行修复。
exit code: 0 通过 / 1 阻断 / 2 环境或参数错误。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any


def validate_revision(text: str, original: Path, contract: Path) -> tuple[list[str], dict[str, Any]]:
    """普通引用检查不依赖修订模块。实质性修订缺少依赖时明确阻断。"""
    if not (Path(__file__).resolve().with_name("revision_guard.py")).is_file():
        return ["实质性修订缺少本目录的 scripts/revision_guard.py，请恢复完整目录后重试。"], {}
    from revision_guard import validate_revision as check_revision
    return check_revision(text, original, contract)


# 验真中间字段，不得出现在正式论文正文/References 里。
VERIFICATION_ARTIFACTS = (
    "scout_handoff",
    "scout_verification_report",
    "verified_refs",
    "code_trace",
    "quality_basis",
    "authority_signal",
    "rejected_literature",
    "reverification",
)

PLACEHOLDER_PATTERNS = (
    (r"\bTODO\b", "TODO"),
    (r"\bTBD\b", "TBD"),
    (r"\bTK\b", "TK"),
    (r"\[\s*insert(?:[^\]]*)\]", "[insert]"),
    (r"\[\s*placeholder(?:[^\]]*)\]", "[placeholder]"),
    (r"\binsert here\b", "insert here"),
    (r"\byour text here\b", "your text here"),
)

YEAR_PATTERN = r"(?:(?:19|20)\d{2}[a-z]?|\bn\.?\s*d\.?)"
REFERENCE_HEADING_PATTERN = (
    r"(?im)^[ \t]*(?:#{1,3}[ \t]*)?(references|works cited|bibliography|reference list)[ \t]*$"
)


def emit(payload: dict[str, Any], exit_code: int = 0) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(exit_code)


def norm(value: Any) -> str:
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value).strip().lower()


def load_json_optional(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    p = Path(path)
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


# S378: normalize for comparison only. Never rewrite author names in the paper.
_NAME_PUNCT = str.maketrans({"‑": "-", "‐": "-", "–": "-", "’": "'", "‘": "'", "ʼ": "'"})
_LETTER = r"[^\W\d_]"
_NAME_WORD = rf"{_LETTER}(?:{_LETTER}|[-'’‘ʼ‐‑–])*"
_PARTICLES = {"van", "von", "der", "den", "de", "da", "do", "dos", "das", "di",
              "del", "della", "des", "du", "la", "le", "los", "las", "zu", "zur", "ter"}
_CONNECTORS = {"and", "&", "for", "of", "the", "on", "in", "to"}


def normalize_bibliographic_text(value: str) -> str:
    # Keep Unicode letters and combining marks. Punctuation in titles is still a separator.
    value = unicodedata.normalize("NFC", value).casefold()
    return " ".join("".join(ch if ch.isalnum() or unicodedata.category(ch).startswith("M")
                            else " " for ch in value).split())


def _name_key(value: str) -> str:
    value = unicodedata.normalize("NFC", value).translate(_NAME_PUNCT).casefold()
    # A name-internal hyphen/apostrophe carries information, unlike title punctuation.
    return " ".join("".join(ch if ch.isalnum() or ch in "-'" or unicodedata.category(ch).startswith("M")
                            else " " for ch in value).split())


def normalize_doi(value: str) -> str:
    value = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", value.strip(), flags=re.I)
    value = re.sub(r"^doi:\s*", "", value, flags=re.I)
    value = value.rstrip(".,;")
    while value.endswith(")") and value.count(")") > value.count("("):
        value = value[:-1]
    return value.casefold()


def normalize_year(value: str) -> str:
    normalized = re.sub(r"[\s.]+", "", value.casefold())
    return "nd" if normalized == "nd" else normalized


def text_sha256_optional(path: str | None) -> str:
    if not path:
        return ""
    candidate = Path(path)
    if not candidate.exists():
        return ""
    text = candidate.read_text(encoding="utf-8-sig")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def extract_reference_entries(text: str, style: str) -> list[str]:
    match = re.search(REFERENCE_HEADING_PATTERN, text)
    if not match:
        return []
    entries: list[str] = []
    for line in text[match.end():].splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        entries.append(stripped)
    return entries


def _narrative_author(prefix: str) -> tuple[str, int] | None:
    """Read the name immediately before (year), stopping at prose or punctuation."""
    prefix = re.sub(r"(?:\s*\[[^\[\]\n]{1,16}\])?(?:\s+et\s+al\.?)?$", "", prefix.rstrip(), flags=re.I)
    tokens = list(re.finditer(r"[^\s,;:()（）]+", prefix))
    if not tokens or tokens[-1].end() != len(prefix):
        return None
    selected: list[re.Match[str]] = []
    for token in reversed(tokens[-12:]):
        if selected and not prefix[token.end():selected[-1].start()].isspace():
            break
        word = token.group()
        if word in _PARTICLES or word in _CONNECTORS:
            if not selected:
                return None
        elif not (re.fullmatch(_NAME_WORD, word) and (
            word[0].isupper() or word[0].lower() == word[0].upper()
            or re.match(r"^[dl]['’]", word, flags=re.I)
        )):
            break
        selected.append(token)
    selected.reverse()
    while len(selected) > 1 and selected[0].group().casefold() in (
        _CONNECTORS | {"see", "as", "according", "by", "from", "unlike", "compare", "following", "also"}
    ):
        selected.pop(0)
    if not selected or selected[0].group().casefold() in _CONNECTORS:
        return None
    start = selected[0].start()
    return prefix[start:], start


def extract_author_year_citations(text: str, style: str) -> list[tuple[str, str, str]]:
    text = unicodedata.normalize("NFC", text)
    citations: list[tuple[str, str, str]] = []
    separator = r"\s*,\s*" if style == "apa7" else r"\s+"
    name = rf"{_LETTER}[\w'’‘ʼ‐‑–& .\t\n-]*?(?:\s*\[[\w.-]+\])?"
    parenthetical = re.compile(rf"\s*({name}){separator}({YEAR_PATTERN})(?!\w)", re.I)
    for group in re.finditer(r"[（(]([^()（）]*)[）)]", text):
        inner = group.group(1).strip()
        if re.fullmatch(YEAR_PATTERN, inner, flags=re.I):
            # Bounded look-behind avoids traversing the whole paper for every year.
            offset = max(0, group.start() - 256)
            # A preceding title or heading cannot be part of the next author's name.
            prefix = text[offset:group.start()]
            for boundary in re.finditer(r"(?m)^#{1,6}[ \t]+[^\n]*\n|\n[ \t\r]*\n", prefix):
                last = boundary.end()
                offset = group.start() - len(prefix) + last
            found = _narrative_author(text[offset:group.start()])
            if found:
                author, start = found
                citations.append((author, inner, text[offset + start:group.end()]))
            continue
        for segment in re.split(r"[;；]", inner):
            match = parenthetical.match(segment)
            if match:
                citations.append((match.group(1).strip(), match.group(2), group.group(0)))
    return citations


def extract_mla_citations(text: str) -> list[tuple[str, str]]:
    text = unicodedata.normalize("NFC", text)
    citations: list[tuple[str, str]] = []
    for match in re.finditer(r"[\(（]([^()（）]{1,180})[\)）]", text):
        inner = match.group(1).strip()
        quoted = bool(re.match(r"^[\"'“‘]", inner))
        quoted_source = re.match(r"^[\"'“‘]([^\"'”’]+)[\"'”’]", inner)
        if quoted_source:
            key = quoted_source.group(1)
        else:
            key = re.sub(r"^qtd\.\s+in\s+", "", inner, flags=re.I)
            key = re.sub(
                r"\s+(?:p{1,2}\.\s*)?\d+(?:\s*[-\u2012\u2013\u2014]\s*\d+)?\s*$",
                "",
                key,
                flags=re.I,
            )
        key = key.strip(" \t.,;:\"'“”‘’")
        if not key or re.fullmatch(YEAR_PATTERN, key, flags=re.I):
            continue
        has_locator = bool(re.search(r"\d+\s*$", inner))
        is_qtd = bool(re.match(r"^qtd\.\s+in\s+", inner, flags=re.I))
        if quoted or has_locator or is_qtd or (re.fullmatch(_NAME_WORD, key) and key[0].isupper()):
            citations.append((key, match.group(0)))
            continue
        parts = key.split()
        connectors = _CONNECTORS | _PARTICLES
        if len(parts) >= 2 and all(
            part.casefold() in connectors or part[:1].isupper()
            for part in parts
            if part
        ):
            citations.append((key, match.group(0)))
    return citations


def extract_institutional_aliases(text: str) -> dict[str, str]:
    aliases: dict[str, str] = {}
    full_name_pattern = (
        r"([A-Z][A-Za-z'&.-]+"
        r"(?:\s+(?:[A-Z][A-Za-z'&.-]+|and|for|of|the|on|in|to)){1,11})"
    )
    alias_pattern = r"([A-Z][A-Z0-9.-]{1,15})"
    patterns = (
        rf"\b{full_name_pattern}\s*\[\s*{alias_pattern}\s*\]\s*[\(（]{YEAR_PATTERN}[\)）]",
        rf"\b{full_name_pattern}\s*[\(（]\s*{alias_pattern}\s*,\s*{YEAR_PATTERN}\s*[\)）]",
        rf"[\(（]\s*{full_name_pattern}\s*\[\s*{alias_pattern}\s*\]\s*,\s*{YEAR_PATTERN}",
    )
    for pattern in patterns:
        for full_name, alias in re.findall(pattern, text):
            normalized_name = re.sub(
                r"^the\s+",
                "",
                normalize_bibliographic_text(full_name),
            )
            aliases[normalize_bibliographic_text(alias)] = normalized_name
    return aliases


def is_institutional_author(author: str) -> bool:
    words = set(normalize_bibliographic_text(author).split())
    markers = {
        "administration", "agency", "association", "bank", "center", "centers",
        "centre", "committee", "council", "department", "foundation", "fund",
        "government", "institute", "ministry", "nations", "office",
        "organization", "society", "university",
    }
    return bool(words & markers)


def author_family_name(author: str) -> str:
    """Prefer inverted names. For display names keep hyphens and surname particles."""
    if "," in author:
        return _name_key(author.split(",", 1)[0])
    words = _name_key(author).split()
    if not words:
        return ""
    i = len(words) - 1
    while i and words[i - 1] in _PARTICLES:
        i -= 1
    return " ".join(words[i:])


def _leading_surname(entry: str) -> str:
    # In APA/Chicago/MLA the first author is inverted. The comma supplies
    # a surname boundary even for multiword surnames without particles.
    raw = re.sub(r"^(?:\[\d+\]|\d+[.)])\s*", "", entry.strip())
    first = re.split(r"\s*[（(]|\.\s+|,", raw, maxsplit=1)[0]
    return _name_key(re.split(r"\s+(?:and|&)\s+", first, maxsplit=1, flags=re.I)[0])


def author_matches_reference(expected_author: str, entry: str, family: str = "") -> bool:
    if not _name_key(expected_author):
        return False
    if is_institutional_author(expected_author):
        expected = re.sub(r"^the ", "", normalize_bibliographic_text(expected_author))
        raw = re.sub(r"^(?:\[\d+\]|\d+[.)])\s*", "", entry.strip())
        leading = re.sub(r"^the ", "", normalize_bibliographic_text(re.split(
            r"\s*[（(]|\.\s+|,", raw, maxsplit=1)[0]))
        return leading == expected
    leading = _leading_surname(entry)
    if not leading:
        return False
    if family or "," in expected_author:
        return leading == (_name_key(family) or author_family_name(expected_author))
    # Full display names do not mark the boundary between given and family
    # names. Accept a complete suffix from the inverted reference, never
    # a fragment of a hyphenated or particle-prefixed surname.
    display = _name_key(expected_author)
    inferred = author_family_name(expected_author)
    return (leading == inferred or leading == display or
            (display.endswith(" " + leading) and leading.endswith(" " + inferred)))


def reference_year(entry: str) -> str:
    match = re.search(YEAR_PATTERN, entry, flags=re.I)
    return normalize_year(match.group(0)) if match else ""


def reference_title(entry: str, style: str = "apa7") -> str:
    without_url = re.sub(r"https?://\S+", "", entry)
    if style == "mla9":
        # MLA places the article/book title before publisher and date.
        quoted = re.search(r'["“]([^"”]+)["”]', without_url)
        if quoted:
            return normalize_bibliographic_text(quoted.group(1))
        book = re.search(r"\*([^*]+)\*", without_url)
        if book:
            return normalize_bibliographic_text(book.group(1))
        parts = re.split(r"\.\s+", without_url, maxsplit=2)
        if len(parts) >= 2:
            return normalize_bibliographic_text(parts[1])
    year_match = re.search(YEAR_PATTERN, without_url, flags=re.I)
    if year_match:
        tail = without_url[year_match.end():].lstrip(" ).,")
        return normalize_bibliographic_text(re.split(r"\.\s+", tail, maxsplit=1)[0])
    parts = [part.strip() for part in re.split(r"\.\s+", without_url) if part.strip()]
    return normalize_bibliographic_text(parts[1]) if len(parts) > 1 else ""


def _entry_dois(entry: str) -> set[str]:
    return {normalize_doi(v) for v in re.findall(r"10\.\d{4,9}/[-._;()/:A-Z0-9+]+", entry, re.I)}


def _matches_title(entry: str, item: dict[str, Any], style: str) -> bool:
    # Compare against the WHOLE verified title. A period inside it is not a delimiter.
    expected = normalize_bibliographic_text(str(item.get("title") or ""))
    if not expected:
        return False
    if style == "mla9":
        if reference_title(entry, style) == expected:
            return True
        tail = re.split(r"\.\s+", entry, maxsplit=1)[-1]
    else:
        match = re.search(YEAR_PATTERN, entry, re.I)
        if not match:
            return False
        tail = entry[match.end():].lstrip(" ).,")
    # Require an actual title boundary, never a partial-word or arbitrary substring hit.
    for end in re.finditer(r"""[.!?](?:["'”’*]+)?(?=\s|$)|$""", tail):
        candidate = normalize_bibliographic_text(tail[:end.start()])
        if candidate == expected:
            return True
        if len(candidate) > len(expected):
            break
    return False


def reference_matches_verified(entry: str, item: dict[str, Any], style: str = "apa7") -> bool:
    doi = normalize_doi(str(item.get("doi") or ""))
    if _entry_dois(entry) != ({doi} if doi else set()):
        return False
    actual = reference_year(entry)
    year = normalize_year(str(item.get("year") or "n.d."))
    return bool(actual and actual[:4] == year[:4]
                and _matches_title(entry, item, style)
                and author_matches_reference(str(item.get("first_author") or ""), entry,
                                             str(item.get("first_author_family") or "")))


def _apa_issue(raw: str, author: str, year: str, item: dict[str, Any], family: str) -> str:
    """Only enforce known authorship. Suppress uncertain inferences for incomplete metadata."""
    n = item.get("author_count")
    if not isinstance(n, int) or n < 1 or is_institutional_author(str(item.get("first_author") or "")):
        return ""
    narrative = not raw.startswith(("(", "（"))
    head = raw.rsplit("(", 1)[0].rsplit("（", 1)[0].strip() if narrative else author
    short = bool(re.search(r"\bet\s+al\.?(?:\s|$)", head, re.I))
    names = re.split(r"\s+and\s+|\s*&\s*|,\s*", head, flags=re.I)
    if n >= 3 and not short:
        return f"{family} ({year}) 有 {n} 位作者，APA 7 文内引用应包含 et al."
    if n < 3 and short:
        return f"{family} ({year}) 仅有 {n} 位作者，不能使用 et al."
    if n == 1 and len(names) > 1:
        return f"{family} ({year}) 单作者引文出现额外作者。"
    if n == 2:
        if len(names) != 2 or (narrative and "&" in head) or (not narrative and "&" not in head):
            return f"{family} ({year}) 需列出两位作者，叙述式用 and，括号式用 &。"
        families = item.get("author_families") or []
        if len(families) == 2 and families[1] and _name_key(names[1]) != _name_key(families[1]):
            return f"{family} ({year}) 第二作者与已核验题录不符。"
    return ""


def citation_author_matches(citation_author: str, expected_author: str, family: str = "") -> bool:
    # Split before normalization: '&' and 'et al.' must not become part of the surname.
    raw = re.sub(r"\s+et\s+al\.?\s*$", "", citation_author.strip(), flags=re.I)
    if not _name_key(raw) or not _name_key(expected_author):
        return False
    if is_institutional_author(expected_author):
        return (re.sub(r"^the ", "", normalize_bibliographic_text(raw)) ==
                re.sub(r"^the ", "", normalize_bibliographic_text(expected_author)))
    first = re.split(r"\s+and\s+|&|,", raw, maxsplit=1, flags=re.I)[0]
    cited = _name_key(first)
    if family:
        return cited == _name_key(family)
    return cited in {_name_key(expected_author), author_family_name(expected_author)}


def mla_key_matches_record(key: str, record: dict[str, Any]) -> bool:
    item = record["item"]
    key_norm = normalize_bibliographic_text(key)
    title_norm = normalize_bibliographic_text(str(item.get("title") or ""))
    return (citation_author_matches(key, str(item.get("first_author") or ""), record.get("family", ""))
            or (len(key_norm) >= 4 and key_norm in title_norm))


def check_reference_traceability(
    text: str,
    verified_refs: dict[str, Any],
    failures: list[str],
    style: str,
) -> None:
    core = verified_refs.get("core_literature") if isinstance(verified_refs, dict) else None
    if not isinstance(core, list) or not core:
        failures.append("需要引用但 verified_refs.json 缺少非空 core_literature。")
        return

    entries = extract_reference_entries(text, style)
    if not entries:
        failures.append("需要引用但未检测到可解析的 References 条目。")
        return

    records: list[dict[str, Any]] = []
    unmatched: list[str] = []
    by_doi: dict[str, list[dict]] = {}
    for item in core:
        if isinstance(item, dict):
            by_doi.setdefault(normalize_doi(str(item.get("doi") or "")), []).append(item)
    for entry in entries:
        keys = _entry_dois(entry)
        pool = by_doi.get(next(iter(keys), ""), []) if len(keys) <= 1 else []
        matches = [
            item for item in pool
            if isinstance(item, dict) and reference_matches_verified(entry, item, style)
        ]
        if len(matches) != 1:
            detail = "DOI 缺失或冲突" if not pool else "作者、年份或完整题名需复核"
            if keys and len(pool) == 1 and not _matches_title(entry, pool[0], style):
                detail = "DOI 已定位，题名可能有差异或解析失败，保留原文复核"
            unmatched.append(detail + " " + entry[:160])
            continue
        records.append(
            {
                "entry": entry,
                "item": matches[0],
                "citation_year": reference_year(entry),
                "family": _leading_surname(entry),
            }
        )
    if unmatched:
        failures.append(
            "References 条目未唯一绑定 verified_refs 的作者、标题、年份及 DOI（存在时）："
            + " | ".join(unmatched[:5])
        )

    body = re.split(REFERENCE_HEADING_PATTERN, text)[0]
    institutional_aliases = extract_institutional_aliases(body)
    missing_in_bibliography: list[str] = []
    cited_record_ids: set[int] = set()
    if style in {"apa7", "chicago18_author_date"}:
        for author_value, year_value, raw in extract_author_year_citations(body, style):
            author = re.sub(r"\s*\[[^\]]+\]", "", author_value)
            author = institutional_aliases.get(normalize_bibliographic_text(author), author)
            year = normalize_year(year_value)
            matches = [
                index for index, record in enumerate(records)
                if record["citation_year"] == year
                and citation_author_matches(author, str(record["item"].get("first_author") or ""), record["family"])
            ]
            if len(matches) != 1:
                missing_in_bibliography.append(raw)
            else:
                cited_record_ids.add(matches[0])
                record = records[matches[0]]
                if style == "apa7":
                    issue = _apa_issue(raw, author, year, record["item"], record["family"])
                    if issue and issue not in failures:
                        failures.append(issue)
    elif style == "mla9":
        for key, raw in extract_mla_citations(body):
            matches = [
                index for index, record in enumerate(records)
                if mla_key_matches_record(key, record)
            ]
            if len(matches) != 1:
                missing_in_bibliography.append(raw)
            else:
                cited_record_ids.add(matches[0])
    if missing_in_bibliography:
        failures.append(
            "正文引用在 References 中无唯一对应条目："
            + ", ".join(sorted(set(missing_in_bibliography))[:10])
        )
    uncited_entries = [
        record["entry"][:160]
        for index, record in enumerate(records)
        if index not in cited_record_ids
    ]
    if uncited_entries:
        failures.append(
            "未能在正文中匹配以下条目，请复核姓名、年份和解析结果，勿仅为通过检查而替换文献："
            + " | ".join(uncited_entries[:5])
        )


def nonempty_lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def strip_markdown_heading(line: str) -> str:
    return re.sub(r"^#+\s*", "", line.strip()).strip()


def normalize_heading(value: str) -> str:
    value = re.sub(r"<[^>]+>", " ", value)
    value = strip_markdown_heading(value)
    value = re.sub(r"^[IVXLC]+\.\s+", "", value, flags=re.I)
    value = re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", value)
    value = re.sub(r"\s+", " ", value).strip().casefold()
    return value


def extract_headings(text: str) -> list[str]:
    headings: list[str] = []
    for match in re.finditer(r"<h[1-6][^>]*>(.*?)</h[1-6]>", text, flags=re.I | re.S):
        heading = normalize_heading(match.group(1))
        if heading:
            headings.append(heading)
    if headings:
        return headings
    for line in text.splitlines():
        if re.match(r"^\s{0,3}#{1,6}\s+", line):
            heading = normalize_heading(line)
            if heading:
                headings.append(heading)
    return headings


def first_heading_index(headings: list[str], patterns: list[str]) -> int:
    for index, heading in enumerate(headings):
        for pattern in patterns:
            if re.search(pattern, heading, flags=re.I):
                return index
    return -1


def check_section_order(text: str, failures: list[str]) -> None:
    """只检查跨体例都成立的依赖，不强制单一期刊章节模板。"""
    headings = extract_headings(text)
    if not headings:
        return
    method_idx = first_heading_index(headings, [r"\bmethodology\b", r"\bresearch design\b", r"\bmethods?\b"])
    analysis_idx = first_heading_index(headings, [r"\banalysis\b", r"\bresults?\b", r"\bfindings?\b"])
    discussion_idx = first_heading_index(headings, [r"\bdiscussion\b"])
    conclusion_idx = first_heading_index(headings, [r"\bconclusion\b"])
    references_idx = first_heading_index(headings, [r"\breferences\b", r"\bworks cited\b", r"\bbibliography\b", r"\bnotes\b"])

    if method_idx != -1 and analysis_idx != -1 and method_idx > analysis_idx:
        failures.append("section dependency invalid: Methodology/Research Design appears after Results/Analysis.")
    if analysis_idx != -1 and discussion_idx != -1 and analysis_idx > discussion_idx:
        failures.append("section dependency invalid: Results/Analysis appears after Discussion.")
    if discussion_idx != -1 and conclusion_idx != -1 and discussion_idx > conclusion_idx:
        failures.append("section dependency invalid: Discussion appears after Conclusion.")
    if references_idx != -1:
        last_body_idx = max(method_idx, analysis_idx, discussion_idx, conclusion_idx)
        if references_idx < last_body_idx:
            failures.append("section dependency invalid: References appears before the final body section.")


def check_verification_artifacts(text: str, failures: list[str]) -> None:
    lowered = text.lower()
    for term in VERIFICATION_ARTIFACTS:
        if term in lowered:
            failures.append(f"正文残留验真中间字段：{term}（正式论文不得出现验真留痕）")


def check_placeholders(text: str, failures: list[str]) -> None:
    found = [
        label for pattern, label in PLACEHOLDER_PATTERNS
        if re.search(pattern, text, flags=re.I)
    ]
    if found:
        failures.append(f"正文存在占位或未完成标记：{sorted(set(found))}")


def check_forbidden_notes(lines: list[str], failures: list[str], style: str) -> None:
    """默认 APA/MLA/Chicago 作者-年份不得用编号脚注或 Id./Ibid./supra note。"""
    for pattern, name in ((r"\bId\.", "Id."), (r"\b[Ii]bid\.", "Ibid."), (r"\bsupra note\b", "supra note")):
        for idx, line in enumerate(lines, start=1):
            if re.search(pattern, line):
                failures.append(f"line {idx} contains forbidden notes marker for {style}: {name}")
                break


def check_references_title(lines: list[str], style: str, failures: list[str]) -> None:
    """References 段标题与形态按体例校验。"""
    ref_idx = next((i for i, l in enumerate(lines) if strip_markdown_heading(l).lower() in
                    {"references", "works cited", "bibliography", "notes", "reference list"}), -1)
    if ref_idx == -1:
        return  # 无 References 段由 needs_citation 逻辑另管
    title = strip_markdown_heading(lines[ref_idx]).lower()
    if style == "apa7" and title not in {"references"}:
        failures.append("APA 7 参考文献段标题必须是 'References'。")
    if style == "mla9" and title not in {"works cited"}:
        failures.append("MLA 9 参考文献段标题必须是 'Works Cited'。")
    if style == "chicago18_author_date" and title not in {"references", "reference list"}:
        failures.append("Chicago 18 author-date 参考文献段标题应为 References 或 Reference List。")
    entries = [l for l in lines[ref_idx + 1:] if l]
    if style in {"apa7", "chicago18_author_date"} and entries:
        if any(re.match(r"^\d+\.\s+", e) for e in entries):
            failures.append(f"{style} 参考文献不得为编号 notes 列表。")


def check_no_lists(text: str, failures: list[str]) -> None:
    """英文论文正文不得用有序/无序列表（主 SKILL 规则），References 段除外。"""
    body = re.split(r"(?im)^#{1,3}\s*(references|works cited|bibliography|notes)\s*$", text)[0]
    bullet = len(re.findall(r"(?m)^\s{0,3}[-*+]\s+\S", body))
    ordered = len(re.findall(r"(?m)^\s{0,3}\d+\.\s+\S", body))
    if bullet + ordered >= 3:
        failures.append(
            f"正文疑似使用列表拼凑（无序 {bullet} 项、有序 {ordered} 项）；"
            f"英文论文正文应为连贯论述，类别/变量/步骤改用表格"
        )


def _words(text: str) -> int:
    return len(re.findall(r"[^\W\d_]+(?:[’'‑-][^\W\d_]+)*", unicodedata.normalize("NFC", text)))


def count_words(text: str, scope: str = "full_paper") -> int:
    """Count prose in the Markdown source. Abstract-only and table-only tasks are separate."""
    body = re.split(REFERENCE_HEADING_PATTERN, text)[0]
    if scope != "full_paper":
        return _words(body)
    kept = []
    skip = False
    for line in body.splitlines():
        clean = line.strip().strip("*").strip()
        heading = re.match(r"^#{1,6}\s+(.+)", clean)
        label = (heading[1] if heading else clean).strip("* ").casefold()
        if re.fullmatch(r"(?:appendix|appendices)(?:\s+.*)?", label) and (heading or len(label)<14):
            break
        if label in {"contents", "table of contents", "abstract"}:
            skip = True
            continue
        if re.match(r"^(?:key\s*words|abstract)\s*[*:—]", label):
            skip = False
            continue
        if heading or re.fullmatch(r"(?:1[. ]+)?introduction", label):
            skip = False
            continue
        if skip or clean.startswith(("|", "[^", "![")) or re.match(r"^(?:Table|Figure)\s+\d+\b", clean):
            continue
        kept.append(line)
    return _words("\n".join(kept))


def resolve_word_limits(
    meta: dict[str, Any],
    explicit_min: int | None,
    explicit_max: int | None,
) -> tuple[int, int]:
    scope = norm(meta.get("task_scope", "full_paper")) or "full_paper"
    paper_type = norm(meta.get("paper_type", "other")) or "other"
    defaults = {
        "abstract": (100, 1200),
        "section": (150, 15000),
        "revise": (100, 100000),
    }
    default_min, default_max = defaults.get(scope, (800, 30000))
    if scope == "full_paper" and paper_type == "thesis":
        default_min, default_max = 1500, 100000
    elif scope == "full_paper" and paper_type == "proposal":
        default_min, default_max = 500, 30000
    meta_min = meta.get("min_words")
    meta_max = meta.get("max_words")
    if meta_min not in (None, ""):
        contract_min = int(meta_min)
        minimum = (
            max(contract_min, explicit_min)
            if explicit_min is not None
            else contract_min
        )
    else:
        minimum = explicit_min if explicit_min is not None else default_min
    if meta_max not in (None, ""):
        contract_max = int(meta_max)
        maximum = (
            min(contract_max, explicit_max)
            if explicit_max is not None
            else contract_max
        )
    else:
        maximum = explicit_max if explicit_max is not None else default_max
    if meta_min in (None, "") and explicit_min is None and maximum < minimum:
        minimum = 1
    if meta_max in (None, "") and explicit_max is None and maximum < minimum:
        maximum = max(minimum * 2, default_max)
    if minimum < 0 or maximum < 1 or minimum > maximum:
        raise ValueError(f"invalid word limits: min={minimum}, max={maximum}")
    return minimum, maximum


def has_in_text_citation(text: str, style: str) -> bool:
    if style in {"apa7", "chicago18_author_date"}:
        return bool(extract_author_year_citations(text, style))
    if style == "mla9":
        return bool(extract_mla_citations(text))
    return False


def validate(
    text: str,
    meta: dict[str, Any],
    min_words: int,
    max_words: int,
    verified_refs: dict[str, Any] | None = None,
    meta_sha256: str = "",
    verified_refs_sha256: str = "",
    original_path: Path | None = None,
    revision_contract_path: Path | None = None,
) -> dict[str, Any]:
    failures: list[str] = []
    warnings: list[str] = []
    style = norm(meta.get("citation_style", "apa7")) or "apa7"
    mode = norm(meta.get("mode", "draft")) or "draft"
    needs_citation = norm(meta.get("needs_citation", "yes")) == "yes"

    if not text.strip():
        emit(
            {
                "status": "fail",
                "stage": "write",
                "failures": ["正文为空；请把论文正文写入 paper_draft.md"],
                "fix": "在 .workflow/paper_draft.md 写入正文后重跑 make write。",
            },
            1,
        )

    lines = nonempty_lines(text)
    word_count = count_words(text, norm(meta.get("task_scope", "full_paper")))
    if word_count < min_words:
        failures.append(f"正文词数 {word_count}，低于下限 {min_words}；还需补约 {min_words - word_count} 词的实质内容")
    if word_count > max_words:
        failures.append(f"正文词数 {word_count}，超过上限 {max_words}；需删约 {word_count - max_words} 词")

    check_section_order(text, failures)
    check_verification_artifacts(text, failures)
    check_placeholders(text, failures)
    if mode == "final" and re.search(
        r"\b(?:simulated|constructed|hypothetical|placeholder)\s+data\b"
        r"|\bfor demonstration purposes only\b",
        text,
        flags=re.I,
    ):
        failures.append("Final模式不得保留模拟、构造、假设或占位数据。")
    check_forbidden_notes(lines, failures, style)
    check_no_lists(text, failures)
    revision_result: dict[str, Any] = {}
    if norm(meta.get("task_scope", "")) == "revise":
        if original_path is None or revision_contract_path is None:
            failures.append("实质性修订必须提供 original_draft.md 与 revision_contract.json。")
        else:
            revision_failures, revision_result = validate_revision(
                text,
                original_path,
                revision_contract_path,
            )
            failures.extend(revision_failures)

    if not needs_citation and (re.search(REFERENCE_HEADING_PATTERN, text)
                               or (style != "mla9" and has_in_text_citation(text, style))):
        failures.append("检测到引用或文献表，需核对 needs_citation 并完成来源核验，勿删除正确引用。")
    if needs_citation:
        has_ref_section = any(strip_markdown_heading(l).lower() in
                              {"references", "works cited", "bibliography", "notes", "reference list"} for l in lines)
        has_in_text = has_in_text_citation(re.split(REFERENCE_HEADING_PATTERN, text)[0], style)
        if not has_ref_section:
            failures.append("需要引用但正文缺少 References 段。")
        if not has_in_text:
            failures.append(f"未检测到符合 {style} 的文内引用。")
        check_references_title(lines, style, failures)
        check_reference_traceability(text, verified_refs or {}, failures, style)

    result = {
        "mode": mode,
        "citation_style": style,
        "word_count": word_count,
        "body_word_count": word_count,
        "total_word_count": _words(text),
        "min_words": min_words,
        "max_words": max_words,
        "headings": extract_headings(text)[:20],
        "input_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "meta_sha256": meta_sha256,
        "verified_refs_sha256": verified_refs_sha256,
    }
    result.update(revision_result)
    payload = {
        "status": "pass" if not failures else "fail",
        "stage": "write",
        "failures": failures,
        "warnings": warnings,
        "result": result,
    }
    if failures:
        payload["fix"] = "按 failures 核对实际错误后再运行 make write。"
        if any("引用" in issue or "References" in issue or "匹配" in issue for issue in failures):
            payload["fix"] += ("引用匹配失败时核对原文、题录和已核验来源，只改确有错误的内容。"
                               "若原引用正确，保留原文并报告解析异常，不要反复换文献。")
    return payload


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="正文 Markdown 文件")
    parser.add_argument("--meta", default=None, help="meta.json 路径")
    parser.add_argument("--citation-style", default=None, choices=("apa7", "mla9", "chicago18_author_date"))
    parser.add_argument("--min-words", type=int, default=None, help="用户明确要求的正文英文词数下限")
    parser.add_argument("--max-words", type=int, default=None, help="用户明确要求的正文英文词数上限")
    parser.add_argument("--verified-refs", default=None, help="prepare 阶段产出的 verified_refs.json")
    parser.add_argument("--original", default=None, help="revise任务的原稿 original_draft.md")
    parser.add_argument("--revision-contract", default=None, help="revise任务的保真与授权变更合同")
    parser.add_argument("--write-report", default=None)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    text = Path(args.input).read_text(encoding="utf-8-sig")
    meta = load_json_optional(args.meta)
    verified_refs = load_json_optional(args.verified_refs)
    if args.citation_style:
        if args.meta and meta.get("citation_style") != args.citation_style:
            emit(
                {
                    "status": "error",
                    "stage": "write",
                    "reason": "--citation-style不能覆盖meta.json中已冻结的citation_style",
                },
                2,
            )
        meta["citation_style"] = args.citation_style

    try:
        min_words, max_words = resolve_word_limits(meta, args.min_words, args.max_words)
    except ValueError as exc:
        emit({"status": "error", "stage": "write", "reason": str(exc)}, 2)
    payload = validate(
        text,
        meta,
        min_words,
        max_words,
        verified_refs,
        meta_sha256=text_sha256_optional(args.meta),
        verified_refs_sha256=text_sha256_optional(args.verified_refs),
        original_path=Path(args.original) if args.original else None,
        revision_contract_path=Path(args.revision_contract) if args.revision_contract else None,
    )
    if args.write_report:
        report = Path(args.write_report)
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    emit(payload, 0 if payload["status"] == "pass" else 1)


if __name__ == "__main__":
    main()
