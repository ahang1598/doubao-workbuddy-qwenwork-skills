
from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from case_research_contract import is_report_eligible

from ledger_contract import (
    CASE_BODY_USE_TABLE_HEADER,
    CONTROLLED_NORM_STATUSES,
    CONTROLLED_NORM_TYPES,
    EVIDENCE_TABLE_HEADER,
    LEDGER_REQUIRED_MARKERS,
    PFC_TABLE_HEADER,
    QUESTION_TABLE_HEADER,
    SECTION_CASE_BODY_USE,
    SECTION_CASE_MAPPING,
    SECTION_CITATION_MAPPING,
    SECTION_EVIDENCE,
    SECTION_GAP,
    SECTION_PFC,
    SECTION_QUESTION,
    article_conflict,
    extract_section,
    has_exact_line,
    is_formal_norm_type,
    parse_evidence_ledger,
    split_markdown_row,
    resolve_norm_locator,
)

QUESTION_ID_RE = re.compile(r"^Q[1-9]\d*$")
QUESTION_ID_IN_TEXT_RE = re.compile(r"\bQ[1-9]\d*\b")
CASE_RESEARCH_FILENAME = "case-research.jsonl"
REQUIRED_FILES = (
    "question-analysis.json",
    "retrieval-log.jsonl",
    CASE_RESEARCH_FILENAME,
    "evidence-ledger.md",
)
RESEARCH_READY_FILES = (
    "question-analysis.json",
    "evidence-ledger.md",
)

QUESTION_FIELDS = (
    "research_type",
    "neutral_background",
    "jurisdiction",
    "temporal_scope",
    "concept_boundaries",
    "legal_relationships",
    "claim_or_norm_paths",
    "research_questions",
    "presearch_terms",
)

LOG_FIELDS = frozenset({"question_id", "saturation", "limitations"})
COVERAGE_INTENSITIES = {"basic", "standard", "enhanced"}
COVERAGE_PLAN_RANGES = {
    "basic": (5, 9),
    "standard": (7, 12),
    "enhanced": (10, 15),
}
COVERAGE_SATURATIONS = {"yes", "limited"}

CATEGORY_STRUCTURE = "STRUCTURE"
CATEGORY_NUMBERING = "NUMBERING"
CATEGORY_RETRIEVAL = "RETRIEVAL"
CATEGORY_SCORING = "SCORING"
CATEGORY_EVIDENCE_LINK = "EVIDENCE_LINK"
CATEGORY_REPORT = "REPORT"
CATEGORIES = (
    CATEGORY_STRUCTURE,
    CATEGORY_NUMBERING,
    CATEGORY_RETRIEVAL,
    CATEGORY_SCORING,
    CATEGORY_EVIDENCE_LINK,
    CATEGORY_REPORT,
)

REASON_CATEGORIES: dict[str, str] = {
    "Q001": CATEGORY_STRUCTURE, "Q002": CATEGORY_STRUCTURE, "Q003": CATEGORY_STRUCTURE,
    "Q010": CATEGORY_STRUCTURE, "Q011": CATEGORY_STRUCTURE, "Q012": CATEGORY_STRUCTURE,
    "Q004": CATEGORY_STRUCTURE, "Q005": CATEGORY_STRUCTURE, "Q006": CATEGORY_STRUCTURE,
    "Q007": CATEGORY_NUMBERING, "Q008": CATEGORY_NUMBERING, "Q009": CATEGORY_STRUCTURE,
    "R001": CATEGORY_STRUCTURE, "R002": CATEGORY_STRUCTURE, "R003": CATEGORY_STRUCTURE,
    "R004": CATEGORY_STRUCTURE, "R005": CATEGORY_STRUCTURE,
    "R006": CATEGORY_RETRIEVAL, "R007": CATEGORY_RETRIEVAL,
    "R010": CATEGORY_RETRIEVAL,
    "C005": CATEGORY_NUMBERING,
    "CR001": CATEGORY_STRUCTURE, "CR002": CATEGORY_STRUCTURE,
    "CR003": CATEGORY_STRUCTURE, "CR004": CATEGORY_STRUCTURE,
    "CR005": CATEGORY_STRUCTURE,
    "CR006": CATEGORY_NUMBERING, "CR007": CATEGORY_NUMBERING,
    "CR008": CATEGORY_SCORING, "CR009": CATEGORY_SCORING,
    "CR010": CATEGORY_SCORING,
    "CR011": CATEGORY_STRUCTURE, "CR012": CATEGORY_STRUCTURE,
    "CR013": CATEGORY_SCORING,
    "CR014": CATEGORY_SCORING, "CR015": CATEGORY_SCORING,
    "CR016": CATEGORY_SCORING, "CR017": CATEGORY_SCORING,
    "CR018": CATEGORY_SCORING, "CR019": CATEGORY_SCORING,
    "CR020": CATEGORY_SCORING,
    "CR021": CATEGORY_REPORT, "CR022": CATEGORY_REPORT,
    "CR024": CATEGORY_REPORT,
    "CR025": CATEGORY_REPORT, "CR026": CATEGORY_REPORT,
    "CR027": CATEGORY_REPORT, "CR028": CATEGORY_REPORT,
    "CR031": CATEGORY_STRUCTURE, "CR032": CATEGORY_STRUCTURE,
    "CR033": CATEGORY_NUMBERING, "CR034": CATEGORY_NUMBERING,
    "CR035": CATEGORY_STRUCTURE, "CR036": CATEGORY_STRUCTURE,
    "CR037": CATEGORY_REPORT, "CR038": CATEGORY_REPORT,
    "CC001": CATEGORY_STRUCTURE, "CC002": CATEGORY_STRUCTURE,
    "CC003": CATEGORY_STRUCTURE, "CC004": CATEGORY_STRUCTURE,
    "CC005": CATEGORY_STRUCTURE, "CC006": CATEGORY_STRUCTURE,
    "CC007": CATEGORY_NUMBERING, "CC008": CATEGORY_NUMBERING,
    "CC009": CATEGORY_STRUCTURE, "CC010": CATEGORY_STRUCTURE,
    "CC011": CATEGORY_STRUCTURE, "CC012": CATEGORY_STRUCTURE,
    "CC013": CATEGORY_STRUCTURE, "CC014": CATEGORY_EVIDENCE_LINK,
    "E001": CATEGORY_STRUCTURE, "E002": CATEGORY_STRUCTURE,
    "E003": CATEGORY_EVIDENCE_LINK, "E004": CATEGORY_EVIDENCE_LINK,
    "E005": CATEGORY_EVIDENCE_LINK, "E008": CATEGORY_EVIDENCE_LINK,
    "E009": CATEGORY_EVIDENCE_LINK,
    "E007": CATEGORY_EVIDENCE_LINK,
    "F001": CATEGORY_STRUCTURE,
    "F100": CATEGORY_STRUCTURE, "F105": CATEGORY_STRUCTURE,
    "F101": CATEGORY_NUMBERING, "F106": CATEGORY_NUMBERING,
    "F110": CATEGORY_REPORT,
    "F109": CATEGORY_EVIDENCE_LINK,
    "F111": CATEGORY_EVIDENCE_LINK, "F113": CATEGORY_EVIDENCE_LINK,
    "F120": CATEGORY_STRUCTURE, "F121": CATEGORY_STRUCTURE,
    "F122": CATEGORY_EVIDENCE_LINK, "F124": CATEGORY_EVIDENCE_LINK,
    "F125": CATEGORY_EVIDENCE_LINK, "F126": CATEGORY_EVIDENCE_LINK,
    "F127": CATEGORY_REPORT,
    "F128": CATEGORY_STRUCTURE, "F129": CATEGORY_STRUCTURE,
    "F130": CATEGORY_EVIDENCE_LINK,
    "F131": CATEGORY_NUMBERING, "F132": CATEGORY_NUMBERING,
    "F133": CATEGORY_NUMBERING, "F134": CATEGORY_REPORT,
    "F135": CATEGORY_REPORT,
}

def category_of(code: str) -> str:
    return REASON_CATEGORIES.get(code, CATEGORY_STRUCTURE)

@dataclass(frozen=True)
class ValidationIssue:
    file: str
    line: int
    code: str
    message: str
    category: str = ""

    def __post_init__(self) -> None:
        if not self.category:
            object.__setattr__(self, "category", category_of(self.code))

def _issue(path: Path, code: str, message: str, line: int = 1) -> ValidationIssue:
    return ValidationIssue(path.name, line, code, message)

def _validate_question_analysis(path: Path) -> tuple[list[ValidationIssue], set[str]]:
    issues: list[ValidationIssue] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [_issue(path, "Q001", f"无法读取有效 JSON：{exc}")], set()

    if not isinstance(data, dict):
        return [_issue(path, "Q002", "顶层结构必须是 JSON 对象")], set()

    for field in QUESTION_FIELDS:
        if field not in data:
            issues.append(_issue(path, "Q003", f"缺少字段：{field}"))

    if data.get("research_type") not in {"纯法律问题", "事实争议", "混合研究"}:
        issues.append(_issue(path, "Q004", "research_type 必须使用规定的三类分型"))

    questions = data.get("research_questions")
    if not isinstance(questions, list) or not questions:
        issues.append(_issue(path, "Q005", "research_questions 必须是非空数组"))
        return issues, set()

    question_ids: set[str] = set()
    for index, question in enumerate(questions, start=1):
        if not isinstance(question, dict):
            issues.append(_issue(path, "Q006", f"第 {index} 个研究问题必须是对象"))
            continue
        question_id = question.get("question_id")
        text = question.get("question")
        if not isinstance(question_id, str) or not QUESTION_ID_RE.fullmatch(question_id):
            issues.append(_issue(path, "Q007", f"第 {index} 个问题缺少有效 question_id"))
            continue
        if question_id in question_ids:
            issues.append(_issue(path, "Q008", f"question_id 重复：{question_id}"))
        question_ids.add(question_id)
        if not isinstance(text, str) or not text.strip():
            issues.append(_issue(path, "Q009", f"{question_id} 缺少问题文本"))
        if question.get("case_research_intensity") not in COVERAGE_INTENSITIES:
            issues.append(
                _issue(
                    path,
                    "Q003",
                    f"{question_id} 的 case_research_intensity 必须为 basic、standard 或 enhanced",
                )
            )

    return issues, question_ids

def _table_rows(content: str, section: str, next_section: str) -> list[dict[str, str]]:
    body = extract_section(content, section, next_section)
    if body is None:
        return []
    lines = [line for line in body.splitlines() if line.strip().startswith("|")]
    if len(lines) < 2:
        return []
    headers = split_markdown_row(lines[0])
    return [
        dict(zip(headers, split_markdown_row(line)))
        for line in lines[2:]
        if len(split_markdown_row(line)) == len(headers)
    ]

def _has_required_table_divider(
    content: str, section: str, next_section: str, header: str
) -> bool:
    body = extract_section(content, section, next_section)
    if body is None:
        return False
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    if len(lines) < 2 or lines[0] != header:
        return False
    cells = split_markdown_row(lines[1])
    return len(cells) == len(split_markdown_row(header)) and all(
        re.fullmatch(r":?-{3,}:?", cell) for cell in cells
    )

def _has_fenced_mapping_block(text: str, heading: str, root: str) -> bool:
    lines = text.splitlines()
    try:
        heading_index = next(i for i, line in enumerate(lines) if line.rstrip() == heading)
    except StopIteration:
        return False
    index = heading_index + 1
    while index < len(lines) and not lines[index].strip():
        index += 1
    if index == len(lines) or lines[index].strip() not in {"```", "```yaml"}:
        return False
    index += 1
    mapping_lines: list[str] = []
    while index < len(lines) and lines[index].strip() != "```":
        mapping_lines.append(lines[index])
        index += 1
    if index == len(lines):
        return False
    meaningful_lines = [
        line.strip() for line in mapping_lines
        if line.strip() and not line.lstrip().startswith("#")
    ]
    if not meaningful_lines:
        return False
    first = meaningful_lines[0]
    if first == root:
        return True
    if re.fullmatch(rf"{re.escape(root)}\s*\[\s*\]", first):
        return len(meaningful_lines) == 1
    return False

def _validate_formal_queries(
    path: Path, data: dict, question_ids: set[str]
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    presearch = data.get("presearch_terms")
    if not isinstance(presearch, dict):
        return [_issue(path, "Q010", "presearch_terms 必须是对象")]
    for field in ("statute_queries", "case_queries"):
        queries = presearch.get(field)
        covered: set[str] = set()
        if not isinstance(queries, list):
            issues.append(_issue(path, "Q010", f"presearch_terms.{field} 必须是数组"))
            continue
        for item in queries:
            if not isinstance(item, dict):
                issues.append(_issue(path, "Q010", f"{field} 每项必须是对象"))
                continue
            question_id = item.get("question_id")
            query = item.get("query")
            if question_id not in question_ids or not isinstance(query, str) or not query.strip():
                issues.append(_issue(path, "Q010", f"{field} 必须提供每个已确认 Q 的非空正式检索式"))
                continue
            covered.add(question_id)
        for question_id in sorted(question_ids - covered):
            issues.append(_issue(path, "Q010", f"{question_id} 缺少 {field} 正式检索式"))
    return issues

PROBE_FIELDS = frozenset(
    {"tool", "arguments", "verified_capabilities", "result_map", "limitations"}
)
SEARCH_FEATURE_FIELDS = frozenset(
    {"feature", "question_ids", "tool", "arguments", "result_map", "limitations"}
)
CASE_SCORING_SLOTS = {
    "legal_relationship", "dispute_issue", "material_facts",
    "rule_material", "procedure_and_result",
}

def _validate_mcp_probe(path: Path, data: dict) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    probe_data = data.get("mcp_capability_probe")
    if not isinstance(probe_data, dict):
        return [_issue(path, "Q011", "缺少 mcp_capability_probe")]
    required = probe_data.get("required_capabilities")
    probes = probe_data.get("probes")
    status = probe_data.get("coverage_status")
    if not isinstance(required, list) or not all(isinstance(item, str) and item for item in required):
        issues.append(_issue(path, "Q011", "required_capabilities 必须是非空能力名称数组"))
        return issues
    if status not in {"covered", "blocked"}:
        issues.append(_issue(path, "Q011", "coverage_status 必须为 covered 或 blocked"))
    if not isinstance(probes, list):
        return issues + [_issue(path, "Q011", "probes 必须是数组")]
    confirmed_question_ids = {
        item.get("question_id")
        for item in data.get("research_questions", [])
        if isinstance(item, dict) and isinstance(item.get("question_id"), str)
    }
    verified: set[str] = set()
    for index, probe in enumerate(probes, start=1):
        if not isinstance(probe, dict):
            issues.append(_issue(path, "Q011", f"第 {index} 条 probe 必须是对象"))
            continue
        fields = set(probe)
        if fields != PROBE_FIELDS:
            details = []
            missing_fields = sorted(PROBE_FIELDS - fields)
            unknown_fields = sorted(fields - PROBE_FIELDS)
            if missing_fields:
                details.append(f"缺少字段：{', '.join(missing_fields)}")
            if unknown_fields:
                details.append(f"含未定义扩展字段：{', '.join(unknown_fields)}")
            issues.append(
                _issue(path, "Q011", f"第 {index} 条 probe 字段集不精确：{'；'.join(details)}")
            )
            continue
        capabilities = probe.get("verified_capabilities")
        result_map = probe.get("result_map")
        if (
            not isinstance(probe.get("tool"), str)
            or not probe["tool"].strip()
            or not isinstance(probe.get("arguments"), dict)
            or not isinstance(result_map, dict)
            or not result_map
            or not isinstance(capabilities, list)
            or not capabilities
            or not all(isinstance(item, str) and item.strip() for item in capabilities)
            or not isinstance(probe.get("limitations"), list)
        ):
            issues.append(_issue(path, "Q011", f"第 {index} 条 probe 缺少可复用调用映射"))
            continue
        keys = set(result_map)
        slot_issues = []
        if "norm_detail" in capabilities and not ({"record_id", "original_text"} & keys):
            slot_issues.append("norm_detail 需要 record_id 或 original_text")
        if "case_search" in capabilities and not {"record_id", "case_identity"} <= keys:
            slot_issues.append("case_search 需要 record_id 与 case_identity")
        if "case_scoring_material" in capabilities and not CASE_SCORING_SLOTS <= keys:
            slot_issues.append("case_scoring_material 需要五个评分材料槽")
        if "case_reasoning" in capabilities and not {"record_id", "case_reasoning"} <= keys:
            slot_issues.append("case_reasoning 需要 record_id 与 case_reasoning")
        if slot_issues:
            issues.append(
                _issue(path, "Q011", f"第 {index} 条 probe 结果槽不完整：{'；'.join(slot_issues)}")
            )
            continue
        verified.update(capabilities)
    features = probe_data.get("search_features")
    if not isinstance(features, list):
        issues.append(_issue(path, "Q011", "search_features 必须是数组"))
    else:
        for index, feature in enumerate(features, start=1):
            if not isinstance(feature, dict) or set(feature) != SEARCH_FEATURE_FIELDS:
                issues.append(
                    _issue(
                        path,
                        "Q011",
                        f"第 {index} 条 search_features 字段集必须精确为 "
                        "feature/question_ids/tool/arguments/result_map/limitations",
                    )
                )
                continue
            question_refs = feature.get("question_ids")
            if (
                not isinstance(question_refs, list)
                or not question_refs
                or any(ref not in confirmed_question_ids for ref in question_refs)
            ):
                issues.append(
                    _issue(
                        path,
                        "Q011",
                        f"第 {index} 条 search_features 的 question_ids 只能引用已确认 Q",
                    )
                )
    missing = sorted(set(required) - verified)
    if missing or status == "blocked":
        details = []
        if missing:
            details.append(f"MCP 能力缺口：{', '.join(missing)}")
        if status == "covered" and missing:
            details.append("coverage_status=covered 但仍有能力缺口")
        if status == "blocked":
            details.append("coverage_status=blocked，不能进入正式研究")
        issues.append(_issue(path, "Q012", "；".join(details)))
    return issues

def _validate_retrieval_log(
    path: Path,
    question_ids: set[str],
    target_question_id: str | None = None,
) -> tuple[list[ValidationIssue], list[tuple[int, dict]]]:
    issues: list[ValidationIssue] = []
    records: list[tuple[int, dict]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        return [_issue(path, "R001", f"无法读取检索日志：{exc}")], records

    if not lines:
        return [_issue(path, "R002", "检索日志至少需要一条记录")], records

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            issues.append(_issue(path, "R003", "JSONL 中存在空行", line_number))
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            issues.append(_issue(path, "R004", f"不是有效 JSON：{exc}", line_number))
            continue
        if not isinstance(record, dict):
            issues.append(_issue(path, "R005", "每行必须是 JSON 对象", line_number))
            continue
        if (
            target_question_id is not None
            and record.get("question_id") != target_question_id
        ):
            continue
        records.append((line_number, record))
        fields_valid = set(record) == LOG_FIELDS
        if not fields_valid:
            issues.append(
                _issue(
                    path,
                    "R006",
                    "日志字段必须精确为：question_id, saturation, limitations",
                    line_number,
                )
            )
            continue
        question_id = record.get("question_id")
        if question_id not in question_ids:
            issues.append(_issue(path, "R007", f"未知 question_id：{question_id}", line_number))
        if record.get("saturation") not in COVERAGE_SATURATIONS:
            issues.append(
                _issue(path, "R010", "saturation 只能为 yes 或 limited", line_number)
            )
        if not isinstance(record.get("limitations"), str):
            issues.append(
                _issue(path, "R010", "limitations 必须是字符串", line_number)
            )
    return issues, records

ScorecardStats = dict[str, dict[str, set[str]]]

def _validate_retrieval_coverage(
    path: Path,
    records: list[tuple[int, dict]],
    question_ids: set[str],
    scorecard_stats: ScorecardStats,
    confirmed_intensities: dict[str, str],
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    coverage_by_question: dict[str, list[tuple[int, dict]]] = {
        question_id: [] for question_id in question_ids
    }
    for line_number, record in records:
        if set(record) != LOG_FIELDS:
            continue
        question_id = record.get("question_id")
        if question_id in coverage_by_question:
            coverage_by_question[question_id].append((line_number, record))

    for question_id in sorted(question_ids):
        summaries = coverage_by_question[question_id]
        if len(summaries) != 1:
            issues.append(
                _issue(
                    path,
                    "R010",
                    f"{question_id} 缺少唯一覆盖记录；实际记录数：{len(summaries)}；"
                    "请用 scripts/build_coverage_check.py 生成该记录",
                    summaries[0][0] if summaries else 1,
                )
            )
            continue

        line_number, record = summaries[0]
        intensity = confirmed_intensities.get(question_id, "")
        plan_range = COVERAGE_PLAN_RANGES.get(intensity)
        if plan_range is None:
            continue
        scored = len(scorecard_stats[question_id]["scored"])
        lower, _upper = plan_range
        limitations = record.get("limitations")
        if scored < lower and not _has_nonempty_limitations(limitations):
            issues.append(
                _issue(
                    path,
                    "R010",
                    f"{question_id} scored={scored} 低于 {intensity} 下限 {lower} 时，"
                    "limitations 必须非空，并说明实际停止原因或覆盖边界",
                    line_number,
                )
            )
    return issues

def _validate_case_research(
    path: Path,
    question_ids: set[str],
    target_question_id: str | None = None,
) -> tuple[
    list[ValidationIssue],
    dict[str, set[str]],
    ScorecardStats,
    dict[tuple[str, str], dict],
]:
    from case_research_contract import (
        case_research_stats,
        is_report_eligible,
        load_case_research,
    )

    records, contract_issues = load_case_research(path, target_question_id)
    issues = [
        ValidationIssue(
            issue.path.name,
            issue.line_number,
            issue.code,
            issue.message,
        )
        for issue in contract_issues
    ]
    stats = case_research_stats(records, question_ids)
    report_eligible_case_ids: dict[str, set[str]] = {
        question_id: set() for question_id in question_ids
    }
    for line_number, ((case_id, question_id), record) in enumerate(
        records.items(), start=1
    ):
        if question_id not in report_eligible_case_ids:
            issues.append(
                _issue(
                    path,
                    "C005",
                    f"未知 question_id：{question_id}",
                    line_number,
                )
            )
        elif is_report_eligible(record):
            report_eligible_case_ids[question_id].add(case_id)

    return (
        issues,
        report_eligible_case_ids,
        stats,
        records,
    )

def _validate_case_candidates(
    working_dir: Path,
    case_research_records: dict[tuple[str, str], dict],
    *,
    target_question_id: str | None = None,
    require_when_scored: bool = False,
    known_question_ids: set[str] | None = None,
) -> tuple[list[ValidationIssue], dict[tuple[str, str], dict]]:
    from case_research_contract import CASE_CANDIDATES_FILENAME, load_case_candidates

    path = working_dir / CASE_CANDIDATES_FILENAME
    if not path.is_file():
        if require_when_scored and case_research_records:
            return [
                _issue(path, "CC013", "正式评分非空时必须存在 case-candidates.jsonl")
            ], {}
        return [], {}
    candidates, contract_issues = load_case_candidates(
        path,
        target_question_id,
        known_question_ids,
    )
    issues = [
        ValidationIssue(issue.path.name, issue.line_number, issue.code, issue.message)
        for issue in contract_issues
    ]
    if contract_issues:
        return issues, {}
    for case_id, question_id in case_research_records:
        if target_question_id is not None and question_id != target_question_id:
            continue
        if (case_id, question_id) not in candidates:
            issues.append(
                _issue(
                    path,
                    "CC014",
                    f"{case_id}/{question_id} 已正式评分但缺少同键候选记录",
                )
            )
    return issues, candidates

def _validate_reportable_case_source_tools(
    path: Path,
    question_data: dict,
    case_research_records: dict[tuple[str, str], dict],
) -> list[ValidationIssue]:
    probe_data = question_data.get("mcp_capability_probe")
    probes = probe_data.get("probes") if isinstance(probe_data, dict) else []
    case_reasoning_tools = {
        probe.get("tool").strip()
        for probe in probes
        if isinstance(probe, dict)
        and isinstance(probe.get("tool"), str)
        and probe["tool"].strip()
        and isinstance(probe.get("verified_capabilities"), list)
        and "case_reasoning" in probe["verified_capabilities"]
        and isinstance(probe.get("result_map"), dict)
        and {"record_id", "case_reasoning"} <= set(probe["result_map"])
    }
    line_numbers: dict[tuple[str, str], int] = {}
    try:
        for line_number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            record = json.loads(line)
            if not isinstance(record, dict):
                continue
            key = (record.get("case_id"), record.get("question_id"))
            if all(isinstance(item, str) for item in key):
                line_numbers.setdefault(key, line_number)
    except (OSError, json.JSONDecodeError):
        pass
    issues: list[ValidationIssue] = []
    for (case_id, question_id), record in case_research_records.items():
        source_tool = record.get("source", {}).get("tool")
        if not is_report_eligible(record):
            continue
        line_number = line_numbers.get((case_id, question_id), 1)
        if source_tool not in case_reasoning_tools:
            issues.append(
                _issue(
                    path,
                    "CR038",
                    f"{case_id}/{question_id} 的 source.tool 必须匹配已验证 case_reasoning 的 MCP probe 工具",
                    line_number,
                )
            )
    return issues

def _markdown_table_rows(section: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in section.splitlines():
        stripped = line.strip()
        if not (stripped.startswith("|") and stripped.endswith("|")):
            continue
        cells = split_markdown_row(stripped)
        if cells and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        rows.append(cells)
    return rows

def _split_evidence_ids(value: str) -> set[str]:
    return {item for item in re.split(r"[,，、;；\s]+", value.strip()) if item}

def _validate_ledger(
    path: Path,
    question_ids: set[str],
    known_question_ids: set[str] | None = None,
    evidence_scope_question_ids: set[str] | None = None,
) -> tuple[list[ValidationIssue], bool]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return [_issue(path, "E001", f"无法读取证据台账：{exc}")], False

    issues: list[ValidationIssue] = []
    declared_question_ids = known_question_ids or question_ids
    marker_present = {marker: has_exact_line(text, marker) for marker in LEDGER_REQUIRED_MARKERS}
    for marker, present in marker_present.items():
        if not present:
            issues.append(_issue(path, "E002", f"缺少台账结构：{marker}"))

    question_section = extract_section(text, SECTION_QUESTION, SECTION_EVIDENCE)
    evidence_section = extract_section(text, SECTION_EVIDENCE, SECTION_CASE_BODY_USE)
    case_body_use_section = extract_section(text, SECTION_CASE_BODY_USE, SECTION_PFC)
    pfc_section = extract_section(text, SECTION_PFC, SECTION_GAP)

    question_section_ok = (
        question_section is not None
        and marker_present[SECTION_QUESTION]
        and marker_present[QUESTION_TABLE_HEADER]
    )
    evidence_section_ok = (
        evidence_section is not None
        and marker_present[SECTION_EVIDENCE]
        and marker_present[EVIDENCE_TABLE_HEADER]
    )
    case_body_use_section_ok = (
        case_body_use_section is not None
        and marker_present[SECTION_CASE_BODY_USE]
        and marker_present[CASE_BODY_USE_TABLE_HEADER]
    )
    pfc_section_ok = (
        pfc_section is not None
        and marker_present[SECTION_PFC]
        and marker_present[PFC_TABLE_HEADER]
    )

    question_text = question_section or ""
    pfc_text = pfc_section or ""

    parsed_evidence: dict[str, dict[str, str]] = {}
    if evidence_section_ok and case_body_use_section_ok:
        try:
            ledger_parsed = parse_evidence_ledger(str(path.parent))
        except ValueError as exc:
            issues.append(_issue(path, "E002", f"台账表格无法按固定格式解析：{exc}"))
            return issues, False
        parsed_evidence = ledger_parsed["evidence"]
        if not parsed_evidence:
            issues.append(_issue(path, "E002", "证据表无法按固定格式解析"))
            evidence_section_ok = False
        for eid in sorted(set(ledger_parsed["duplicate_evidence"])):
            issues.append(
                _issue(
                    path,
                    "F133",
                    f"证据表中出现重复 evidence_id: {eid}；请合并为单行证据",
                )
            )

    for evidence_id, row in parsed_evidence.items():
        supports_question = row.get("supports_question", "")
        supported_question_ids = set(
            QUESTION_ID_IN_TEXT_RE.findall(supports_question)
        )
        if (
            evidence_scope_question_ids is not None
            and supported_question_ids.isdisjoint(evidence_scope_question_ids)
        ):
            continue
        evidence_type = row.get("type", "")
        if any(
            token in evidence_type.lower()
            for token in ("case", "judgment", "案例", "裁判")
        ):
            issues.append(
                _issue(
                    path,
                    "E007",
                    f"证据 {evidence_id} 为案例类型；规范与其他证据表不得保存案例记录",
                )
            )
        for qid in supported_question_ids:
            if qid not in declared_question_ids:
                issues.append(_issue(path, "E007", f"证据 {evidence_id} 的 supports_question 引用了未声明的 {qid}"))

    pfc_rows = {
        cells[0]: cells
        for cells in _markdown_table_rows(pfc_text)
        if len(cells) >= 9 and QUESTION_ID_RE.fullmatch(cells[0])
    }
    for question_id in sorted(question_ids):
        row_pattern = rf"\|\s*{re.escape(question_id)}\s*\|"
        if question_section_ok and not re.search(row_pattern, question_text):
            issues.append(_issue(path, "E003", f"研究问题表没有记录：{question_id}"))
        if not pfc_section_ok:
            continue
        if not re.search(row_pattern, pfc_text):
            issues.append(_issue(path, "E004", f"P-F-C 映射表没有记录：{question_id}"))
            continue
        pfc_row = pfc_rows.get(question_id)
        if pfc_row is None:
            continue
    return issues, evidence_section_ok and case_body_use_section_ok

_WHITESPACE_RE = re.compile(r"\s+")
EMPTY_CASE_SUPPORT_VALUES = frozenset({"", "-", "—", "无", "n/a", "none"})
_BR_TAG_RE = re.compile(r"(?i)<br\s*/?>")
_QUOTE_TRANSLATION = str.maketrans(
    {
        "“": '"',
        "”": '"',
        "＂": '"',
        "‘": "'",
        "’": "'",
        "＇": "'",
    }
)

def _normalize_quote_for_relation(text: str | None) -> str:
    compact = _WHITESPACE_RE.sub("", _BR_TAG_RE.sub("", text or ""))
    return compact.translate(_QUOTE_TRANSLATION)

def _pfc_case_links_by_question(
    ledger_path: Path,
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    text = ledger_path.read_text(encoding="utf-8")
    section = extract_section(text, SECTION_PFC, SECTION_GAP) or ""
    support_by_question: dict[str, set[str]] = {}
    evidence_by_question: dict[str, set[str]] = {}
    for cells in _markdown_table_rows(section):
        if len(cells) < 9 or not QUESTION_ID_RE.fullmatch(cells[0]):
            continue
        support_by_question.setdefault(cells[0], set()).update(
            re.findall(r"\bC[1-9]\d*\b", cells[6])
        )
        evidence_by_question.setdefault(cells[0], set()).update(
            re.findall(r"\bC[1-9]\d*\b", cells[8])
        )
    return support_by_question, evidence_by_question

def _pfc_evidence_ids_by_question(ledger_path: Path) -> dict[str, set[str]]:
    text = ledger_path.read_text(encoding="utf-8")
    section = extract_section(text, SECTION_PFC, SECTION_GAP) or ""
    evidence_ids_by_question: dict[str, set[str]] = {}
    for cells in _markdown_table_rows(section):
        if len(cells) < 9 or not QUESTION_ID_RE.fullmatch(cells[0]):
            continue
        evidence_ids_by_question.setdefault(cells[0], set()).update(
            _split_evidence_ids(cells[8])
        )
    return evidence_ids_by_question

def _pfc_case_support_is_empty(ledger_path: Path, question_id: str) -> bool:
    text = ledger_path.read_text(encoding="utf-8")
    section = extract_section(text, SECTION_PFC, SECTION_GAP) or ""
    for cells in _markdown_table_rows(section):
        if len(cells) >= 9 and cells[0] == question_id:
            return cells[6].strip().lower() in EMPTY_CASE_SUPPORT_VALUES
    return False

def _has_documented_empty_case_path(ledger_path: Path, question_id: str) -> bool:
    coverage_path = ledger_path.parent / "retrieval-log.jsonl"
    try:
        records = [
            json.loads(line)
            for line in coverage_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    except (OSError, json.JSONDecodeError):
        return False
    matches = [
        record for record in records
        if isinstance(record, dict)
        and set(record) == LOG_FIELDS
        and record.get("question_id") == question_id
    ]
    return (
        len(matches) == 1
        and _has_nonempty_limitations(matches[0].get("limitations"))
    )

def _has_nonempty_limitations(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())

def _validate_pfc_consumption(
    ledger_path: Path,
    question_ids: set[str],
    case_research_records: dict[tuple[str, str], dict],
    structure_ok: bool = True,
) -> list[ValidationIssue]:
    if not structure_ok or not has_exact_line(
        ledger_path.read_text(encoding="utf-8"), PFC_TABLE_HEADER
    ):
        return []
    try:
        parsed = parse_evidence_ledger(str(ledger_path.parent))
    except ValueError:
        return []

    from case_research_contract import is_report_eligible

    issues: list[ValidationIssue] = []
    case_body_uses = set(parsed["case_body_uses"])
    citations = parsed["citations"]
    evidence = parsed["evidence"]
    support_by_question, evidence_by_question = _pfc_case_links_by_question(ledger_path)
    evidence_ids_by_question = _pfc_evidence_ids_by_question(ledger_path)

    for question_id in sorted(question_ids):
        support_cases = support_by_question.get(question_id, set())
        evidence_cases = evidence_by_question.get(question_id, set())
        pfc_cases = support_cases | evidence_cases

        for case_id in sorted(pfc_cases):
            record = case_research_records.get((case_id, question_id))
            if record is None:
                issues.append(
                    ValidationIssue(
                        ledger_path.name,
                        0,
                        "F113",
                        f"{case_id}/{question_id} 被 P-F-C 使用但缺少同 C＋Q 案例研究记录",
                    )
                )
            elif not is_report_eligible(record):
                issues.append(
                    ValidationIssue(
                        ledger_path.name,
                        0,
                        "F113",
                        f"{case_id}/{question_id} 被 P-F-C 使用但不具报告准入资格",
                    )
                )
            if (case_id, question_id) not in case_body_uses:
                issues.append(
                    ValidationIssue(
                        ledger_path.name,
                        0,
                        "F111",
                        f"{case_id}/{question_id} 被 P-F-C 使用但缺少案例正文使用记录",
                    )
                )

        has_report_eligible_case = any(
            record_question_id == question_id
            and is_report_eligible(record)
            for (_, record_question_id), record in case_research_records.items()
        )
        if (
            _pfc_case_support_is_empty(ledger_path, question_id)
            and not has_report_eligible_case
            and not _has_documented_empty_case_path(ledger_path, question_id)
        ):
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "E005",
                    f"{question_id} 的空案例路径缺少唯一且已说明限制的覆盖记录",
                )
            )
        elif not _pfc_case_support_is_empty(ledger_path, question_id) and not has_report_eligible_case:
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "E005",
                    f"{question_id} 没有报告资格案例时，case_support 必须为空值",
                )
            )

        for evidence_id in sorted(
            evidence_ids_by_question.get(question_id, set()) - evidence_cases
        ):
            row = evidence.get(evidence_id)
            if not row:
                issues.append(
                    ValidationIssue(
                        ledger_path.name,
                        0,
                        "F124",
                        f"{question_id} 的 P-F-C evidence_ids 引用了未知 evidence_id: {evidence_id}",
                    )
                )
                continue
            if row.get("admissible", "").lower() != "yes":
                issues.append(
                    ValidationIssue(
                        ledger_path.name,
                        0,
                        "F125",
                        f"{question_id} 的 P-F-C evidence_ids 使用了未准入证据：{evidence_id}",
                    )
                )
            if question_id not in set(
                QUESTION_ID_IN_TEXT_RE.findall(row.get("supports_question", ""))
            ):
                issues.append(
                    ValidationIssue(
                        ledger_path.name,
                        0,
                        "E005",
                        f"{evidence_id} 未声明支持 {question_id}，不得写入该 P-F-C evidence_ids",
                    )
                )
            if evidence_id not in citations:
                issues.append(
                    ValidationIssue(
                        ledger_path.name,
                        0,
                        "F124",
                        f"{question_id} 的 P-F-C evidence_ids 缺少正式引用映射：{evidence_id}",
                    )
                )
    return issues

def _validate_case_numbering(
    ledger_path: Path,
    question_ids: set[str],
    report_eligible_case_ids: dict[str, set[str]],
    case_research_records: dict[tuple[str, str], dict],
    structure_ok: bool = True,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    try:
        parsed = parse_evidence_ledger(str(ledger_path.parent))
    except ValueError as exc:
        return [ValidationIssue(ledger_path.name, 0, "F100", f"引用映射格式错误：{exc}")]

    cases = parsed["cases"]
    case_body_uses = parsed["case_body_uses"]
    if not cases:
        return []

    for cid in sorted(set(parsed["duplicate_cases"])):
        issues.append(
            ValidationIssue(
                ledger_path.name, 0, "F131",
                f"案例编号映射中出现重复 case_id: {cid}；请合并为单条映射",
            )
        )

    indices: set[int] = set()
    report_eligible = (
        set().union(*report_eligible_case_ids.values())
        if report_eligible_case_ids
        else set()
    )
    f109_cases: set[str] = set()
    pfc_case_support, pfc_evidence_ids = _pfc_case_links_by_question(ledger_path)
    required_fields = {
        "case_id",
        "report_case_index",
        "primary_question_id",
    }

    for case_id, entry in cases.items():
        missing = sorted(field for field in required_fields if not entry.get(field))
        if missing:
            issues.append(ValidationIssue(ledger_path.name, 0, "F105", f"{case_id} 缺少字段：{', '.join(missing)}"))
            continue
        try:
            index = int(entry["report_case_index"])
        except ValueError:
            issues.append(ValidationIssue(ledger_path.name, 0, "F106", f"{case_id} 的 report_case_index 不是整数"))
            continue
        if index <= 0:
            issues.append(ValidationIssue(ledger_path.name, 0, "F106", f"{case_id} 的 report_case_index 必须为正整数"))
        if index in indices:
            issues.append(ValidationIssue(ledger_path.name, 0, "F101", f"重复的 report_case_index: {index}"))
        indices.add(index)
        primary_question_id = entry["primary_question_id"]
        if primary_question_id not in question_ids:
            issues.append(ValidationIssue(ledger_path.name, 0, "F109", f"{case_id} 的 primary_question_id 必须为 question-analysis.json 中已定义的单个 Q 编号（当前值：{primary_question_id}）"))
            f109_cases.add(case_id)
        if case_id in f109_cases:
            pass
        elif (
            case_id in report_eligible
            and case_id not in report_eligible_case_ids.get(primary_question_id, set())
        ):
            issues.append(ValidationIssue(ledger_path.name, 0, "F113", f"{case_id} 与 primary_question_id 不一致"))
        elif (
            primary_question_id in question_ids
            and case_id not in report_eligible_case_ids.get(primary_question_id, set())
        ):
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "F110",
                    f"{case_id} 不满足报告案例最低资格：须为证据完整、状态合格的 A-high，或满足 reference_value=high/medium 条件的 B-medium",
                )
            )
        if (
            primary_question_id in question_ids
            and case_id not in pfc_case_support.get(primary_question_id, set())
        ):
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "E005",
                    f"{case_id} 的 primary_question_id {primary_question_id} 的 P-F-C "
                    "case_support 未实际使用该案",
                )
            )
        if structure_ok and (case_id, primary_question_id) not in case_body_uses:
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "F111",
                    f"{case_id}/{primary_question_id} 缺少案例正文使用记录",
                )
            )

    for case_id, question_id in sorted(
        set(parsed["duplicate_case_body_uses"])
    ):
        issues.append(
            ValidationIssue(
                ledger_path.name,
                0,
                "F131",
                f"案例正文使用表出现重复 case_id/question_id: {case_id}/{question_id}",
            )
        )

    for (case_id, question_id), body_use in case_body_uses.items():
        entry = cases.get(case_id)
        if not entry:
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "F113",
                    f"案例正文使用表引用了未知 case_id: {case_id}",
                )
            )
            continue
        if question_id not in question_ids:
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "E007",
                    f"{case_id} 的案例正文使用 question_id 必须为已定义的单个 Q 编号（当前值：{question_id}）",
                )
            )
            continue

        if case_id not in report_eligible_case_ids.get(question_id, set()):
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "F113",
                    f"{case_id} 的案例正文使用缺少 {question_id} 的报告准入记录",
                )
            )
        case_record = case_research_records.get((case_id, question_id))

        if case_id not in pfc_case_support.get(question_id, set()):
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "E005",
                    f"{case_id}/{question_id} 的案例正文使用未在 P-F-C case_support 中实际使用该案",
                )
            )
        if case_id not in pfc_evidence_ids.get(question_id, set()):
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "E005",
                    f"{case_id}/{question_id} 的案例正文使用未在 P-F-C evidence_ids 中实际使用该案",
                )
            )

        body_quote = body_use.get("body_quote", "").strip()
        if structure_ok:
            reasoning = (
                case_record.get("reasoning", {})
                if isinstance(case_record, dict)
                else {}
            )
            original_norm = _normalize_quote_for_relation(
                reasoning.get("reasoning_unit", "")
            )
            body_norm = _normalize_quote_for_relation(body_quote)
            if case_record is not None and body_norm and body_norm not in original_norm:
                issues.append(
                    ValidationIssue(
                        ledger_path.name,
                        0,
                        "F135",
                        f"{case_id}/{question_id} 的 body_quote 归一化后未落在 "
                        "case-research.jsonl 的 reasoning_unit 中；请回看 case_reasoning 路径",
                    )
                )

    return issues

def _validate_citation_groups(
    ledger_path: Path,
    question_ids: set[str],
    structure_ok: bool = True,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    try:
        parsed = parse_evidence_ledger(str(ledger_path.parent))
    except ValueError as exc:
        return [ValidationIssue(ledger_path.name, 0, "F120", f"规范引用映射格式错误：{exc}")]
    citations = parsed["citations"]
    evidence = parsed["evidence"]
    if not citations:
        return [ValidationIssue(ledger_path.name, 0, "F121", "缺少规范引用映射")]

    for eid in sorted(set(parsed["duplicate_citations"])):
        issues.append(
            ValidationIssue(
                ledger_path.name, 0, "F132",
                f"规范引用映射中出现重复 evidence_id: {eid}；请合并为单条映射",
            )
        )

    for evidence_id, entry in citations.items():
        qid = entry.get("question_id", "")
        if qid not in question_ids:
            issues.append(ValidationIssue(ledger_path.name, 0, "F122", f"{evidence_id} 的 question_id 必须为单个 Q 编号，不能写多值"))
        if not structure_ok:
            continue
        row = evidence.get(evidence_id, {})
        if not row:
            issues.append(ValidationIssue(ledger_path.name, 0, "F124", f"引用了未知 evidence_id: {evidence_id}"))
            continue
        if row.get("admissible", "").lower() != "yes":
            issues.append(ValidationIssue(ledger_path.name, 0, "F125", f"使用了未准入规范：{evidence_id}"))
            continue
        evidence_type = row.get("type", "")
        if not is_formal_norm_type(evidence_type):
            allowed = "、".join(sorted(CONTROLLED_NORM_TYPES))
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "F126",
                    f"{evidence_id} 的 type 必须为正式规范类别之一：{allowed}",
                )
            )
            continue
        if not row.get("original_text_or_quote", "").strip():
            issues.append(ValidationIssue(ledger_path.name, 0, "F127", f"规范原文为空：{evidence_id}"))
            continue

        status = row.get("verification_status", "").strip()
        if status not in CONTROLLED_NORM_STATUSES:
            issues.append(
                ValidationIssue(
                    ledger_path.name, 0, "F130",
                    f"{evidence_id} 的 verification_status '{status}' 不在受控枚举内；"
                    f"待核验/空值不得进入最终报告",
                )
            )

        source_name = row.get("source_name", "").strip()
        quote_locator = row.get("quote_locator", "").strip()
        if not quote_locator:
            issues.append(
                ValidationIssue(
                    ledger_path.name, 0, "F128",
                    f"{evidence_id} 的 quote_locator 为空，无法生成规范定位",
                )
            )
            continue
        if article_conflict(entry.get("article", ""), quote_locator):
            issues.append(
                ValidationIssue(
                    ledger_path.name, 0, "F134",
                    f"{evidence_id} 的 citations.article 与 quote_locator 冲突；"
                    "citations.article 不参与渲染，请将完整定位写入 quote_locator 并保持条号一致",
                )
            )
        try:
            resolve_norm_locator(source_name, quote_locator)
        except ValueError as exc:
            issues.append(
                ValidationIssue(ledger_path.name, 0, "F129", f"{evidence_id} 规范定位无效：{exc}")
            )

    return issues

def validate_working_dir(working_dir: Path) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for name in REQUIRED_FILES:
        if not (working_dir / name).is_file():
            issues.append(ValidationIssue(name, 1, "F001", "缺少过程文件"))
    if issues:
        return issues

    question_path = working_dir / "question-analysis.json"
    question_issues, question_ids = _validate_question_analysis(question_path)
    issues.extend(question_issues)
    try:
        question_data = json.loads(question_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        question_data = None
    confirmed_intensities: dict[str, str] = {}
    if isinstance(question_data, dict) and question_ids:
        issues.extend(_validate_formal_queries(question_path, question_data, question_ids))
        issues.extend(_validate_mcp_probe(question_path, question_data))
        confirmed_intensities = {
            item["question_id"]: item.get("case_research_intensity", "")
            for item in question_data.get("research_questions", [])
            if isinstance(item, dict) and item.get("question_id") in question_ids
        }
    retrieval_issues, retrieval_records = _validate_retrieval_log(
        working_dir / "retrieval-log.jsonl", question_ids
    )
    issues.extend(retrieval_issues)
    (
        case_research_issues,
        report_eligible_case_ids,
        scorecard_stats,
        case_research_records,
    ) = _validate_case_research(
        working_dir / CASE_RESEARCH_FILENAME, question_ids
    )
    issues.extend(case_research_issues)
    if not case_research_issues:
        candidate_issues, _ = _validate_case_candidates(
            working_dir,
            case_research_records,
            require_when_scored=True,
            known_question_ids=question_ids,
        )
        issues.extend(candidate_issues)
    if isinstance(question_data, dict) and not case_research_issues:
        issues.extend(
            _validate_reportable_case_source_tools(
                working_dir / CASE_RESEARCH_FILENAME,
                question_data,
                case_research_records,
            )
        )
    retrieval_allows_coverage_check = all(
        issue.code == "R002" for issue in retrieval_issues
    )
    if retrieval_allows_coverage_check and not case_research_issues:
        issues.extend(
            _validate_retrieval_coverage(
                working_dir / "retrieval-log.jsonl",
                retrieval_records,
                question_ids,
                scorecard_stats,
                confirmed_intensities,
            )
        )
    ledger_issues, structure_ok = _validate_ledger(
        working_dir / "evidence-ledger.md", question_ids
    )
    issues.extend(ledger_issues)
    issues.extend(
        _validate_case_numbering(
            working_dir / "evidence-ledger.md",
            question_ids,
            report_eligible_case_ids,
            case_research_records,
            structure_ok=structure_ok,
        )
    )
    issues.extend(
        _validate_pfc_consumption(
            working_dir / "evidence-ledger.md",
            question_ids,
            case_research_records,
            structure_ok=structure_ok,
        )
    )
    issues.extend(
        _validate_citation_groups(
            working_dir / "evidence-ledger.md", question_ids, structure_ok=structure_ok
        )
    )
    return sorted(issues, key=lambda item: (item.file, item.line, item.code))

def validate_research_ready(working_dir: Path) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for name in RESEARCH_READY_FILES:
        if not (working_dir / name).is_file():
            issues.append(ValidationIssue(name, 1, "F001", "研究前提缺少过程文件"))
    if issues:
        return issues

    question_path = working_dir / "question-analysis.json"
    question_issues, question_ids = _validate_question_analysis(question_path)
    issues.extend(question_issues)
    try:
        question_data = json.loads(question_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return sorted(issues, key=lambda item: (item.file, item.line, item.code))
    case_path = working_dir / CASE_RESEARCH_FILENAME
    if case_path.is_file():
        case_issues, _, _, _ = _validate_case_research(
            case_path, question_ids
        )
        issues.extend(case_issues)
    candidate_issues, _ = _validate_case_candidates(
        working_dir,
        {},
        known_question_ids=question_ids,
    )
    issues.extend(candidate_issues)
    if isinstance(question_data, dict) and question_ids:
        issues.extend(_validate_formal_queries(question_path, question_data, question_ids))
        issues.extend(_validate_mcp_probe(question_path, question_data))

    ledger_path = working_dir / "evidence-ledger.md"
    try:
        ledger_text = ledger_path.read_text(encoding="utf-8")
    except OSError as exc:
        return sorted(issues + [_issue(ledger_path, "E001", f"无法读取台账：{exc}")], key=lambda item: (item.file, item.line, item.code))
    for marker in (
        *LEDGER_REQUIRED_MARKERS,
        SECTION_CASE_MAPPING,
        SECTION_CITATION_MAPPING,
    ):
        if not has_exact_line(ledger_text, marker):
            issues.append(_issue(ledger_path, "E002", f"研究前提缺少台账标记：{marker}"))
    for section, next_section, header in (
        (SECTION_QUESTION, SECTION_EVIDENCE, QUESTION_TABLE_HEADER),
        (SECTION_EVIDENCE, SECTION_CASE_BODY_USE, EVIDENCE_TABLE_HEADER),
        (SECTION_CASE_BODY_USE, SECTION_PFC, CASE_BODY_USE_TABLE_HEADER),
        (SECTION_PFC, SECTION_GAP, PFC_TABLE_HEADER),
    ):
        if not _has_required_table_divider(ledger_text, section, next_section, header):
            issues.append(_issue(ledger_path, "E002", f"研究前提台账表格分隔行无效：{section}"))
    for heading, mapping_root in (
        (SECTION_CASE_MAPPING, "cases:"),
        (SECTION_CITATION_MAPPING, "citations:"),
    ):
        if not _has_fenced_mapping_block(ledger_text, heading, mapping_root):
            issues.append(
                _issue(ledger_path, "E002", f"研究前提台账映射块无效：{mapping_root}")
            )
    if not issues:
        try:
            parse_evidence_ledger(str(working_dir))
        except ValueError as exc:
            issues.append(_issue(ledger_path, "E002", f"研究前提台账无法解析：{exc}"))
    question_rows = _table_rows(ledger_text, SECTION_QUESTION, SECTION_EVIDENCE)
    pfc_rows = _table_rows(ledger_text, SECTION_PFC, SECTION_GAP)
    questions_by_id = {
        item.get("question_id"): item
        for item in question_data.get("research_questions", [])
        if isinstance(item, dict)
    } if isinstance(question_data, dict) else {}
    ledger_questions = {row.get("question_id", ""): row for row in question_rows}
    pfc_by_question = {row.get("question_id", ""): row for row in pfc_rows}
    for question_id in sorted(question_ids):
        question_row = ledger_questions.get(question_id)
        if not question_row:
            issues.append(_issue(ledger_path, "E008", f"{question_id} 缺少研究问题台账行"))
        elif question_row.get("confirmed_question", "") != questions_by_id[question_id].get("question", ""):
            issues.append(_issue(ledger_path, "E008", f"{question_id} 的 confirmed_question 与确认卡回写问题不一致"))
        pfc_row = pfc_by_question.get(question_id)
        if not pfc_row:
            issues.append(_issue(ledger_path, "E009", f"{question_id} 缺少 P-F-C 骨架行"))
    return sorted(issues, key=lambda item: (item.file, item.line, item.code))

def _validate_target_case_body_uses(
    ledger_path: Path,
    question_id: str,
    case_research_records: dict[tuple[str, str], dict],
    structure_ok: bool,
) -> list[ValidationIssue]:
    if not structure_ok:
        return []
    try:
        parsed = parse_evidence_ledger(str(ledger_path.parent))
    except ValueError:
        return []

    from case_research_contract import is_report_eligible

    issues: list[ValidationIssue] = []
    support_by_question, evidence_by_question = _pfc_case_links_by_question(
        ledger_path
    )
    support_cases = support_by_question.get(question_id, set())
    evidence_cases = evidence_by_question.get(question_id, set())
    for case_id, use_question_id in sorted(
        set(parsed["duplicate_case_body_uses"])
    ):
        if use_question_id == question_id:
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "F131",
                    f"案例正文使用表出现重复 case_id/question_id: {case_id}/{question_id}",
                )
            )

    for (case_id, use_question_id), body_use in parsed["case_body_uses"].items():
        if use_question_id != question_id:
            continue
        record = case_research_records.get((case_id, question_id))
        if record is None or not is_report_eligible(record):
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "F113",
                    f"{case_id}/{question_id} 的案例正文使用缺少报告准入记录",
                )
            )
            continue
        if case_id not in support_cases:
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "E005",
                    f"{case_id}/{question_id} 的案例正文使用未进入 P-F-C case_support",
                )
            )
        if case_id not in evidence_cases:
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "E005",
                    f"{case_id}/{question_id} 的案例正文使用未进入 P-F-C evidence_ids",
                )
            )
        body_norm = _normalize_quote_for_relation(body_use.get("body_quote", ""))
        original_norm = _normalize_quote_for_relation(
            record.get("reasoning", {}).get("reasoning_unit", "")
        )
        if body_norm and body_norm not in original_norm:
            issues.append(
                ValidationIssue(
                    ledger_path.name,
                    0,
                    "F135",
                    f"{case_id}/{question_id} 的 body_quote 归一化后未落在 "
                    "case-research.jsonl 的 reasoning_unit 中；请回看 case_reasoning 路径",
                )
            )
    return issues

def validate_question_complete(
    working_dir: Path, question_id: str
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for name in REQUIRED_FILES:
        if not (working_dir / name).is_file():
            issues.append(ValidationIssue(name, 1, "F001", "逐 Q 验收缺少过程文件"))
    if issues:
        return sorted(issues, key=lambda item: (item.file, item.line, item.code))

    question_path = working_dir / "question-analysis.json"
    question_issues, question_ids = _validate_question_analysis(question_path)
    issues.extend(question_issues)
    if question_id not in question_ids:
        issues.append(
            _issue(question_path, "Q007", f"未知 question_id：{question_id}")
        )
        return sorted(issues, key=lambda item: (item.file, item.line, item.code))
    try:
        question_data = json.loads(question_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return sorted(issues, key=lambda item: (item.file, item.line, item.code))
    issues.extend(_validate_mcp_probe(question_path, question_data))
    intensity = next(
        (
            item.get("case_research_intensity", "")
            for item in question_data.get("research_questions", [])
            if isinstance(item, dict) and item.get("question_id") == question_id
        ),
        "",
    )

    retrieval_issues, retrieval_records = _validate_retrieval_log(
        working_dir / "retrieval-log.jsonl",
        question_ids,
        target_question_id=question_id,
    )
    issues.extend(retrieval_issues)
    (
        case_research_issues,
        _report_eligible_case_ids,
        scorecard_stats,
        case_research_records,
    ) = _validate_case_research(
        working_dir / CASE_RESEARCH_FILENAME,
        {question_id},
        target_question_id=question_id,
    )
    issues.extend(case_research_issues)
    if not case_research_issues:
        candidate_issues, _ = _validate_case_candidates(
            working_dir,
            case_research_records,
            target_question_id=question_id,
            known_question_ids=question_ids,
        )
        issues.extend(candidate_issues)
    if not case_research_issues:
        issues.extend(
            _validate_reportable_case_source_tools(
                working_dir / CASE_RESEARCH_FILENAME,
                question_data,
                case_research_records,
            )
        )
    retrieval_allows_coverage_check = all(
        issue.code == "R002" for issue in retrieval_issues
    )
    if retrieval_allows_coverage_check and not case_research_issues:
        issues.extend(
            _validate_retrieval_coverage(
                working_dir / "retrieval-log.jsonl",
                retrieval_records,
                {question_id},
                scorecard_stats,
                {question_id: intensity},
            )
        )

    ledger_path = working_dir / "evidence-ledger.md"
    ledger_issues, structure_ok = _validate_ledger(
        ledger_path,
        {question_id},
        known_question_ids=question_ids,
        evidence_scope_question_ids={question_id},
    )
    issues.extend(ledger_issues)
    if not case_research_issues:
        issues.extend(
            _validate_pfc_consumption(
                ledger_path,
                {question_id},
                case_research_records,
                structure_ok=structure_ok,
            )
        )
        issues.extend(
            _validate_target_case_body_uses(
                ledger_path,
                question_id,
                case_research_records,
                structure_ok,
            )
        )
    return sorted(issues, key=lambda item: (item.file, item.line, item.code))

def main() -> int:
    parser = argparse.ArgumentParser(description="校验法律研究任务的五份过程文件")
    parser.add_argument("working_dir", type=Path, help="包含五份过程文件的 working 目录")
    parser.add_argument(
        "--phase",
        choices=("all", "research-ready", "question-complete"),
        default="all",
        help=(
            "all 校验五份过程文件；research-ready 校验正式研究前提；"
            "question-complete 验收单个已完成 Q"
        ),
    )
    parser.add_argument("--question", help="question-complete 的目标 question_id")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()

    if args.phase == "question-complete" and not args.question:
        parser.error("--phase question-complete 必须同时提供 --question Qn")

    if args.phase == "research-ready":
        issues, label = validate_research_ready(args.working_dir), "研究前提校验"
    elif args.phase == "question-complete":
        issues, label = (
            validate_question_complete(args.working_dir, args.question),
            f"逐 Q 验收（{args.question}）",
        )
    else:
        issues, label = validate_working_dir(args.working_dir), "过程文件校验"
    if args.json:
        payload = [asdict(issue) for issue in issues]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif issues:
        for issue in issues:
            print(f"{issue.file}:{issue.line}: [{issue.category}] {issue.code} {issue.message}")
        print(f"{label}失败：{len(issues)} 个阻断问题")
    else:
        print(f"{label}通过：{args.working_dir}")
    return 1 if issues else 0

if __name__ == "__main__":
    raise SystemExit(main())
