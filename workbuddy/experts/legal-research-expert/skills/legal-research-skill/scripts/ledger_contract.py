
from __future__ import annotations

import re
from pathlib import Path

LEDGER_TITLE = "## 证据准入台账"
SECTION_QUESTION = "### 研究问题"
SECTION_EVIDENCE = "### 规范与其他证据"
SECTION_CASE_BODY_USE = "### 案例正文使用"
SECTION_PFC = "### P-F-C 映射"
SECTION_GAP = "### 缺口与限制"

SECTION_CASE_MAPPING = "## 案例编号映射"
SECTION_CITATION_MAPPING = "## 规范引用映射"

LEDGER_SECTIONS = (
    SECTION_QUESTION,
    SECTION_EVIDENCE,
    SECTION_CASE_BODY_USE,
    SECTION_PFC,
    SECTION_GAP,
)

QUESTION_TABLE_HEADER = "| question_id | confirmed_question | target_section |"

EVIDENCE_TABLE_HEADER = (
    "| evidence_id | type | source_name | source_record_id | source_url | "
    "original_text_or_quote | quote_locator | verification_status | admissible | "
    "supports_question | target_section | exclusion_reason |"
)

CASE_BODY_USE_TABLE_HEADER = (
    "| case_id | question_id | body_quote | target_proposition |"
)

PFC_TABLE_HEADER = (
    "| question_id | target_proposition | provision_nodes | fact_or_object_nodes | "
    "subsumption_nodes | intermediate_conclusions | case_support | final_conclusion | evidence_ids |"
)

LEDGER_REQUIRED_MARKERS: tuple[str, ...] = (
    *LEDGER_SECTIONS,
    QUESTION_TABLE_HEADER,
    EVIDENCE_TABLE_HEADER,
    CASE_BODY_USE_TABLE_HEADER,
    PFC_TABLE_HEADER,
)

CONTROLLED_NORM_STATUSES = frozenset(
    {"现行有效", "尚未生效", "已修订", "部分失效", "已废止", "已过期"}
)

CONTROLLED_NORM_TYPES = frozenset(
    {
        "法律",
        "行政法规",
        "地方性法规",
        "自治条例",
        "单行条例",
        "经济特区法规",
        "部门规章",
        "地方政府规章",
        "司法解释",
        "其他规范性文件",
    }
)

def is_formal_norm_type(value: str) -> bool:
    return value.strip() in CONTROLLED_NORM_TYPES

_CN_DIGITS = {
    "零": 0,
    "〇": 0,
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
}
_CN_UNITS = {"十": 10, "百": 100, "千": 1000, "万": 10000}
_CN_NUMERAL_CHARS = "零〇一二两三四五六七八九十百千万"
_NUMERAL_TOKEN = rf"(?:[0-9]+|[{_CN_NUMERAL_CHARS}]+)"
_ARTICLE_TOKEN = rf"第{_NUMERAL_TOKEN}条(?:之{_NUMERAL_TOKEN})?"
_SUBUNIT_TOKEN = (
    rf"第(?:{_NUMERAL_TOKEN}|[（(]{_NUMERAL_TOKEN}[）)])(?:款|项|目)"
)
_PROVISION_COMPONENT_TOKEN = rf"(?:{_ARTICLE_TOKEN}|{_SUBUNIT_TOKEN})"
_PROVISION_SEPARATOR_TOKEN = r"(?:[、，,；;]|至|到|及|和|与|[-—–])"
_PROVISION_RE = re.compile(
    rf"^{_ARTICLE_TOKEN}"
    rf"(?:(?:{_SUBUNIT_TOKEN})|(?:{_PROVISION_SEPARATOR_TOKEN}{_PROVISION_COMPONENT_TOKEN}))*$"
)
_ARTICLE_RE = re.compile(
    rf"第(?P<base>{_NUMERAL_TOKEN})条(?:之(?P<suffix>{_NUMERAL_TOKEN}))?"
)

def _cn_to_int(text: str) -> int:
    if text.isdigit():
        return int(text)

    normalized = text.replace("〇", "零").replace("两", "二")
    if not any(ch in _CN_UNITS for ch in normalized):
        return int("".join(str(_CN_DIGITS[ch]) for ch in normalized))

    total = 0
    section = 0
    number = 0
    for ch in normalized:
        if ch in _CN_DIGITS:
            number = _CN_DIGITS[ch]
            continue
        unit = _CN_UNITS[ch]
        if unit == 10000:
            section += number
            total += (section or 1) * unit
            section = 0
            number = 0
            continue
        section += (number or 1) * unit
        number = 0
    return total + section + number

def _article_numbers(text: str) -> tuple[tuple[int, int], ...]:
    result: list[tuple[int, int]] = []
    for match in _ARTICLE_RE.finditer(text):
        base = _cn_to_int(match.group("base"))
        suffix_text = match.group("suffix")
        suffix = _cn_to_int(suffix_text) if suffix_text else 0
        result.append((base, suffix))
    return tuple(result)

def has_exact_line(text: str, marker: str) -> bool:
    return any(line.rstrip() == marker for line in text.splitlines())

def normalize_nested_bookmarks(name: str) -> str:
    result: list[str] = []
    depth = 0
    for ch in name:
        if ch == "《":
            depth += 1
            result.append("《" if depth == 1 else "\u3008")
        elif ch == "》":
            result.append("》" if depth == 1 else "\u3009")
            if depth > 0:
                depth -= 1
        else:
            result.append(ch)
    return "".join(result)

def _validate_inner_bookmarks(title: str) -> None:
    depth = 0
    for ch in title:
        if ch == "〈":
            depth += 1
            if depth > 1:
                raise ValueError("规范名称中的单书名号不得嵌套")
        elif ch == "〉":
            if depth == 0:
                raise ValueError("规范名称含未配对的单书名号")
            depth -= 1
    if depth:
        raise ValueError("规范名称含未闭合的单书名号")

def _parse_full_norm_locator(locator: str) -> tuple[str, str]:
    loc = (locator or "").strip()
    if not loc:
        raise ValueError("quote_locator 为空，无法生成规范定位")
    if not loc.startswith("《"):
        raise ValueError("quote_locator 必须是完整规范定位（《规范名称》+第X条），不得仅写条款")
    if loc.count("《") != 1 or loc.count("》") != 1:
        raise ValueError("quote_locator 必须且只能包含一个成对的外层《规范名称》")

    title_end = loc.index("》")
    title = loc[1:title_end]
    if not title or title != title.strip():
        raise ValueError("quote_locator 的规范名称为空或含首尾空白")
    if "《" in title or "》" in title:
        raise ValueError("嵌套规范名必须使用单书名号〈…〉")
    _validate_inner_bookmarks(title)

    rest = loc[title_end + 1 :].lstrip(" \t\u3000")
    version = ""
    if rest.startswith(("（", "(")):
        opener = rest[0]
        closer = "）" if opener == "（" else ")"
        close_index = rest.find(closer, 1)
        if close_index < 0:
            raise ValueError("quote_locator 的版本括号未闭合")
        inner = rest[1:close_index]
        if not inner.strip():
            raise ValueError("quote_locator 的版本信息不能为空")
        if any(ch in inner for ch in "（）()"):
            raise ValueError("quote_locator 的版本信息不得包含嵌套括号")
        version = rest[: close_index + 1]
        rest = rest[close_index + 1 :].lstrip(" \t\u3000")
    elif rest.startswith(("）", ")")):
        raise ValueError("quote_locator 含多余的版本闭括号")

    provision = re.sub(r"[ \t\u3000]+", "", rest)
    if not provision:
        raise ValueError("quote_locator 缺少条款定位（第X条）")
    if not _PROVISION_RE.fullmatch(provision):
        raise ValueError("quote_locator 条款结构无效；须以第X条开头，并仅使用条、款、项、目或并列/区间定位")

    canonical = f"《{title}》{version}{provision}"
    return canonical, provision

def parse_full_norm_locator(locator: str) -> str:
    return _parse_full_norm_locator(locator)[0]

def resolve_norm_locator(source_name: str, quote_locator: str) -> str:
    _ = source_name
    return parse_full_norm_locator(quote_locator)

def article_conflict(article: str, quote_locator: str) -> bool:
    article = (article or "").strip()
    loc = (quote_locator or "").strip()
    if not article or not loc:
        return False

    try:
        _, loc_provision = _parse_full_norm_locator(loc)
    except ValueError:
        return False

    article_provision = article
    if article.startswith("《"):
        try:
            _, article_provision = _parse_full_norm_locator(article)
        except ValueError:
            article_provision = article

    article_numbers = _article_numbers(article_provision)
    locator_numbers = _article_numbers(loc_provision)
    if not article_numbers:
        return True
    return article_numbers != locator_numbers

def extract_section(text: str, start_marker: str, end_marker: str) -> str | None:
    lines = text.splitlines()
    start_idx = None
    for i, line in enumerate(lines):
        if line.rstrip() == start_marker:
            start_idx = i
            break
    if start_idx is None:
        return None
    for j in range(start_idx + 1, len(lines)):
        if lines[j].rstrip() == end_marker:
            return "\n".join(lines[start_idx + 1:j])
    return "\n".join(lines[start_idx + 1:])

_EMPTY_ROOT_LIST_RE = re.compile(r"[^\s:]+:\s*\[\s*\]")

def _parse_yaml_block(text: str) -> list[dict]:
    entries: list[dict] = []
    current: dict | None = None
    entry_indent: int | None = None
    nested_name: str | None = None
    nested_indent: int | None = None
    nested_item: dict | None = None
    nested_item_indent: int | None = None

    def scalar(value: str) -> str:
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            return value[1:-1]
        return value

    def assign(target: dict, content: str) -> tuple[str, str]:
        if ":" not in content:
            raise ValueError(f"invalid mapping line: {content}")
        key, value = content.split(":", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"empty mapping key: {content}")
        target[key] = scalar(value)
        return key, value.strip()

    empty_root_list = False
    for line_number, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()

        if indent == 0 and not stripped.startswith("- "):
            if _EMPTY_ROOT_LIST_RE.fullmatch(stripped):
                empty_root_list = True
                continue
            if stripped.endswith(":"):
                empty_root_list = False
                continue

        if stripped.startswith("- "):
            if empty_root_list:
                raise ValueError(
                    f"line {line_number}: empty root list must not be followed by records"
                )
            content = stripped[2:].strip()
            if entry_indent is None or indent == entry_indent:
                current = {}
                entries.append(current)
                entry_indent = indent
                nested_name = None
                nested_indent = None
                nested_item = None
                nested_item_indent = None
                assign(current, content)
                continue
            if (
                current is not None
                and nested_name is not None
                and nested_indent is not None
                and indent > nested_indent
            ):
                nested_item = {}
                current[nested_name].append(nested_item)
                nested_item_indent = indent
                assign(nested_item, content)
                continue
            raise ValueError(f"line {line_number}: unexpected list indentation")

        if current is None or entry_indent is None or indent <= entry_indent:
            raise ValueError(f"line {line_number}: mapping is outside a list entry")
        if ":" not in stripped:
            raise ValueError(f"line {line_number}: invalid mapping line")

        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()
        if not value:
            nested_name = key
            nested_indent = indent
            nested_item = None
            nested_item_indent = None
            current[key] = []
        elif (
            nested_item is not None
            and nested_item_indent is not None
            and indent > nested_item_indent
        ):
            nested_item[key] = scalar(value)
        else:
            nested_name = None
            nested_indent = None
            nested_item = None
            nested_item_indent = None
            current[key] = scalar(value)

    return entries

_EVIDENCE_TABLE_RE = re.compile(
    re.escape(SECTION_EVIDENCE) + r"\s*\n(\|.*\n\|[-\s|]+\n(?:\|.*\n?)*)"
)
_CASE_BODY_USE_TABLE_RE = re.compile(
    re.escape(SECTION_CASE_BODY_USE)
    + r"\s*\n(\|.*\n\|[-\s|]+\n(?:\|.*\n?)*)"
)

def split_markdown_row(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", body)]

def _parse_evidence_table(content: str) -> tuple[dict[str, dict], list[str]]:
    table_match = _EVIDENCE_TABLE_RE.search(content)
    if not table_match:
        return {}, []

    table_text = table_match.group(1)
    lines = [l for l in table_text.strip().split("\n") if l.strip().startswith("|")]
    if len(lines) < 2:
        return {}, []

    headers = split_markdown_row(lines[0])
    result: dict[str, dict] = {}
    duplicate_ids: list[str] = []

    for line in lines[2:]:
        cells = split_markdown_row(line)
        if len(cells) < len(headers):
            continue
        row = dict(zip(headers, cells))
        eid = row.get("evidence_id", "")
        if not eid:
            continue
        if eid in result:
            duplicate_ids.append(eid)
        else:
            result[eid] = row

    return result, duplicate_ids

def _parse_case_body_uses(
    content: str,
) -> tuple[dict[tuple[str, str], dict], list[tuple[str, str]]]:
    section = extract_section(content, SECTION_CASE_BODY_USE, SECTION_PFC)
    if section is None:
        return {}, []

    table_match = _CASE_BODY_USE_TABLE_RE.search(content)
    if not table_match:
        raise ValueError("案例正文使用表无法按固定格式解析")

    lines = [
        line
        for line in table_match.group(1).strip().split("\n")
        if line.strip().startswith("|")
    ]
    if len(lines) < 2:
        raise ValueError("案例正文使用表缺少表头或分隔行")

    if lines[0].rstrip() != CASE_BODY_USE_TABLE_HEADER:
        raise ValueError("案例正文使用表表头必须与固定字段合同完全一致")

    headers = split_markdown_row(lines[0])
    result: dict[tuple[str, str], dict] = {}
    duplicates: list[tuple[str, str]] = []
    for line in lines[2:]:
        cells = split_markdown_row(line)
        if len(cells) != len(headers):
            raise ValueError("案例正文使用表行列数与表头不一致")
        row = dict(zip(headers, cells))
        case_id = row.get("case_id", "")
        question_id = row.get("question_id", "")
        for field in ("case_id", "question_id", "body_quote", "target_proposition"):
            if not row.get(field, "").strip():
                raise ValueError(f"案例正文使用表 {field} 不得为空")
        key = (case_id, question_id)
        if key in result:
            duplicates.append(key)
        else:
            result[key] = row
    return result, duplicates

def parse_evidence_ledger(working_dir: str) -> dict:
    ledger_path = Path(working_dir) / "evidence-ledger.md"
    if not ledger_path.exists():
        return {
            "cases": {},
            "citations": {},
            "evidence": {},
            "case_entries": [],
            "citation_entries": [],
            "duplicate_cases": [],
            "duplicate_citations": [],
            "duplicate_evidence": [],
            "case_body_uses": {},
            "duplicate_case_body_uses": [],
        }

    content = ledger_path.read_text(encoding="utf-8")

    cases: dict[str, dict] = {}
    citations: dict[str, dict] = {}
    evidence: dict[str, dict] = {}
    case_entries: list[dict] = []
    citation_entries: list[dict] = []
    duplicate_cases: list[str] = []
    duplicate_citations: list[str] = []

    case_block = re.search(
        r"## 案例编号映射\s*```(?:yaml)?\s*(.*?)```", content, re.DOTALL
    )
    if case_block:
        for entry in _parse_yaml_block(case_block.group(1)):
            if "case_id" not in entry:
                continue
            cid = entry["case_id"]
            index_text = entry.get("report_case_index", "")
            try:
                index = int(index_text)
            except (TypeError, ValueError):
                pass
            else:
                if index > 0:
                    entry["report_case_label"] = f"案例{_index_to_cn(index)}"
                    entry["anchor_id"] = f"case-{index}"
            case_entries.append(entry)
            if cid in cases:
                duplicate_cases.append(cid)
            else:
                cases[cid] = entry

    cit_block = re.search(
        r"## 规范引用映射\s*```(?:yaml)?\s*(.*?)```", content, re.DOTALL
    )
    if cit_block:
        for entry in _parse_yaml_block(cit_block.group(1)):
            if "evidence_id" not in entry:
                continue
            eid = entry["evidence_id"]
            citation_entries.append(entry)
            if eid in citations:
                duplicate_citations.append(eid)
            else:
                citations[eid] = entry

    evidence, duplicate_evidence = _parse_evidence_table(content)
    case_body_uses, duplicate_case_body_uses = _parse_case_body_uses(content)

    return {
        "cases": cases,
        "citations": citations,
        "evidence": evidence,
        "case_entries": case_entries,
        "citation_entries": citation_entries,
        "duplicate_cases": duplicate_cases,
        "duplicate_citations": duplicate_citations,
        "duplicate_evidence": duplicate_evidence,
        "case_body_uses": case_body_uses,
        "duplicate_case_body_uses": duplicate_case_body_uses,
    }

def _separator_for(header: str) -> str:
    column_count = header.count("|") - 1
    return "|" + "---|" * column_count

def _index_to_cn(index: int) -> str:
    if not 0 <= index <= 99:
        raise ValueError("报告案例顺序号只支持 0–99")
    digits = "零一二三四五六七八九"
    if index < 10:
        return digits[index]
    if index == 10:
        return "十"
    if index < 20:
        return f"十{digits[index % 10]}"
    tens, ones = divmod(index, 10)
    return f"{digits[tens]}十{digits[ones] if ones else ''}"

def render_evidence_ledger_template() -> str:
    return (
        f"{LEDGER_TITLE}\n"
        f"\n"
        f"{SECTION_QUESTION}\n"
        f"\n"
        f"{QUESTION_TABLE_HEADER}\n"
        f"{_separator_for(QUESTION_TABLE_HEADER)}\n"
        f"\n"
        f"{SECTION_EVIDENCE}\n"
        f"\n"
        f"{EVIDENCE_TABLE_HEADER}\n"
        f"{_separator_for(EVIDENCE_TABLE_HEADER)}\n"
        "> 填写提醒：正式规范的 `type` 仅写法律位阶（如“法律”“行政法规”“部门规章”“司法解释”）；"
        "`verification_status` 单独填写效力状态。会进入规范脚注的证据须有完整原文、"
        "完整 `quote_locator`、`admissible=yes` 和后续 `citations` 映射。\n"
        f"\n"
        f"{SECTION_CASE_BODY_USE}\n"
        f"\n"
        f"{CASE_BODY_USE_TABLE_HEADER}\n"
        f"{_separator_for(CASE_BODY_USE_TABLE_HEADER)}\n"
        "> 填写提醒：`body_quote` 是将由 `CASE_REF` 确定性注入正文的连续法院原话；"
        "不得写摘要、转述或模型概括。\n"
        f"\n"
        f"{SECTION_PFC}\n"
        f"\n"
        f"{PFC_TABLE_HEADER}\n"
        f"{_separator_for(PFC_TABLE_HEADER)}\n"
        "> 填写提醒：`evidence_ids` 只列当前 Q 实际使用的准入证据，多个 ID 用英文逗号分隔，"
        "如 `N1, N2, C3`。一个 Q 有多个论证节点时，各列用“节点1、节点2……”保持规范、事实、"
        "涵摄、结论与案例作用的对应关系。\n"
        f"\n"
        f"{SECTION_GAP}\n"
        "\n"
        "> 填写提醒：尚无研究结果时建议写明待完成检索；"
        "研究过程中记录未解决问题、失败路径或排除材料。\n"
        f"\n"
        f"{SECTION_CASE_MAPPING}\n"
        "\n"
        "```yaml\n"
        "cases:\n"
        "```\n"
        f"\n"
        f"{SECTION_CITATION_MAPPING}\n"
        "\n"
        "```yaml\n"
        "citations:\n"
        "```\n"
    )
