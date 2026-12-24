
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Any

CASE_RESEARCH_FILENAME = "case-research.jsonl"

TOP_LEVEL_FIELDS = frozenset(
    {
        "schema_version",
        "case_id",
        "question_id",
        "identity",
        "source",
        "case_summary",
        "evaluation",
        "position",
        "status_check",
        "reasoning",
        "report_use",
    }
)
IDENTITY_FIELDS = frozenset(
    {"case_name", "case_number", "court", "decision_date", "procedure", "case_type"}
)
SOURCE_FIELDS = frozenset({"tool", "record_id", "url"})
EVALUATION_FIELDS = frozenset(
    {
        "legal_relationship_score",
        "dispute_issue_score",
        "material_fact_score",
        "rule_transferability_score",
        "procedural_relevance_score",
        "total_score",
        "similarity_group",
        "score_basis",
        "material_distinctions",
    }
)
REASONING_FIELDS = frozenset({"reasoning_unit", "quote_locator", "quote_complete"})
REPORT_USE_FIELDS = frozenset({"reference_value", "reference_basis"})

SCORE_ANCHORS = {
    "legal_relationship_score": frozenset({0, 10, 20, 30}),
    "dispute_issue_score": frozenset({0, 8, 17, 25}),
    "material_fact_score": frozenset({0, 8, 17, 25}),
    "rule_transferability_score": frozenset({0, 5, 10, 15}),
    "procedural_relevance_score": frozenset({0, 1, 3, 5}),
}
STATUS_VALUES = frozenset({"admissible", "blocked"})
REPORTABLE_STATUS_VALUES = frozenset({"admissible"})
REFERENCE_VALUES = frozenset({"high", "medium", "general"})
CASE_ID_PATTERN = re.compile(r"C[1-9]\d*")
_SECONDARY_LOCATOR_SOURCE = r"数据库|搜索|编辑|判决|裁判|案例|案件|文章|媒体|模型|第三人称"
_SECONDARY_LOCATOR_CONNECTOR = r"结果|检索|整理|制作|材料|所载|中的"
_SECONDARY_LOCATOR_CATEGORY = r"摘要|要旨|介绍|概括|概述|转述"
_SECONDARY_LOCATOR_TYPE_SUFFIX = r"内容|部分|文字|节选"
SUMMARY_QUOTE_LOCATOR_PATTERN = re.compile(
    rf"(?:{_SECONDARY_LOCATOR_SOURCE})(?:{_SECONDARY_LOCATOR_CONNECTOR})?"
    rf"(?:{_SECONDARY_LOCATOR_CATEGORY})"
    rf"|^\s*(?:{_SECONDARY_LOCATOR_CATEGORY})(?:{_SECONDARY_LOCATOR_TYPE_SUFFIX})?"
    rf"(?=\s*(?:第|[:：]|[（(]|$))"
)

@dataclass(frozen=True)
class CaseResearchIssue:

    path: Path
    line_number: int
    code: str
    message: str

def _issue(path: Path, line_number: int, code: str, message: str) -> CaseResearchIssue:
    return CaseResearchIssue(path, line_number, code, message)

def _is_nonempty_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

LOW_SCORE_GROUPS = frozenset({"C-low", "excluded"})

def _identity_conflict_field(
    existing: dict[str, Any], current: dict[str, Any], fields: frozenset[str]
) -> str | None:
    for field in sorted(fields):
        if (
            _is_nonempty_text(existing.get(field))
            and _is_nonempty_text(current.get(field))
            and existing[field] != current[field]
        ):
            return field
    return None

def _identities_conflict(
    existing: dict[str, Any], current: dict[str, Any], fields: frozenset[str]
) -> bool:
    return _identity_conflict_field(existing, current, fields) is not None

def _known_identity(identity: dict[str, Any], fields: frozenset[str]) -> dict[str, str]:
    return {
        field: identity[field]
        for field in sorted(fields)
        if _is_nonempty_text(identity.get(field))
    }

def _merge_known_identity(
    merged: dict[str, str],
    sources: dict[str, int],
    identity: dict[str, Any],
    fields: frozenset[str],
    line_number: int,
) -> None:
    for field in sorted(fields):
        if _is_nonempty_text(identity.get(field)) and not _is_nonempty_text(merged.get(field)):
            merged[field] = identity[field]
            sources[field] = line_number

def _require_exact_keys(
    value: Any,
    expected: frozenset[str],
    name: str,
    path: Path,
    line_number: int,
    issues: list[CaseResearchIssue],
) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        issues.append(_issue(path, line_number, "CR002", f"{name} 必须是对象"))
        return None
    actual = set(value)
    missing = sorted(expected - actual)
    unknown = sorted(actual - expected)
    if missing:
        issues.append(_issue(path, line_number, "CR003", f"{name} 缺少字段：{', '.join(missing)}"))
    if unknown:
        issues.append(_issue(path, line_number, "CR004", f"{name} 含未知扩展字段：{', '.join(unknown)}"))
    return value

def _complete_reasoning(reasoning: dict[str, Any] | None) -> bool:
    return bool(
        reasoning
        and _is_nonempty_text(reasoning.get("reasoning_unit"))
        and _is_nonempty_text(reasoning.get("quote_locator"))
        and reasoning.get("quote_complete") is True
    )

def _empty_reasoning(reasoning: dict[str, Any] | None) -> bool:
    return bool(
        reasoning
        and reasoning.get("reasoning_unit") is None
        and reasoning.get("quote_locator") is None
        and reasoning.get("quote_complete") is False
    )

def _expected_group(scores: dict[str, int]) -> str:
    if (
        scores["legal_relationship_score"] < 20
        or scores["dispute_issue_score"] < 17
        or scores["material_fact_score"] < 17
    ):
        return "excluded"
    total = sum(scores.values())
    if total >= 80:
        return "A-high"
    if total >= 60:
        return "B-medium"
    return "C-low"

def _validate_record(path: Path, line_number: int, record: Any) -> list[CaseResearchIssue]:
    issues: list[CaseResearchIssue] = []
    top_level = _require_exact_keys(record, TOP_LEVEL_FIELDS, "顶层记录", path, line_number, issues)
    if top_level is None:
        return issues

    if top_level.get("schema_version") != "5.0":
        issues.append(_issue(path, line_number, "CR005", "schema_version 必须为 5.0"))
    if not isinstance(top_level.get("case_id"), str) or not CASE_ID_PATTERN.fullmatch(top_level["case_id"]):
        issues.append(_issue(path, line_number, "CR006", "case_id 必须为 C 加正整数"))
    if not _is_nonempty_text(top_level.get("question_id")):
        issues.append(_issue(path, line_number, "CR007", "question_id 必须为非空文本"))
    if not _is_nonempty_text(top_level.get("case_summary")):
        issues.append(_issue(path, line_number, "CR008", "case_summary 必须为非空文本"))
    evaluation_raw = top_level.get("evaluation")
    group = (
        evaluation_raw.get("similarity_group")
        if isinstance(evaluation_raw, dict)
        else None
    )
    relaxed = group in LOW_SCORE_GROUPS
    position = top_level.get("position")
    if position is not None or not relaxed:
        if position not in {"supporting", "adverse"}:
            issues.append(_issue(path, line_number, "CR009", "position 必须为 supporting 或 adverse"))
    status_check = top_level.get("status_check")
    if status_check is not None or not relaxed:
        if status_check not in STATUS_VALUES:
            issues.append(_issue(path, line_number, "CR010", "status_check 只能为 admissible 或 blocked"))

    identity = _require_exact_keys(top_level.get("identity"), IDENTITY_FIELDS, "identity", path, line_number, issues)
    if identity is not None:
        for field in sorted(IDENTITY_FIELDS):
            value = identity.get(field)
            if relaxed and value is None:
                continue
            if not _is_nonempty_text(value):
                issues.append(_issue(path, line_number, "CR011", f"identity.{field} 必须为非空文本"))

    source = _require_exact_keys(top_level.get("source"), SOURCE_FIELDS, "source", path, line_number, issues)
    if source is not None:
        for field in ("tool", "record_id"):
            if not _is_nonempty_text(source.get(field)):
                issues.append(_issue(path, line_number, "CR012", f"source.{field} 必须为非空文本"))
        if source.get("url") is not None and not _is_nonempty_text(source.get("url")):
            issues.append(_issue(path, line_number, "CR012", "source.url 必须为非空文本或 null"))

    evaluation = _require_exact_keys(
        top_level.get("evaluation"), EVALUATION_FIELDS, "evaluation", path, line_number, issues
    )
    valid_scores: dict[str, int] = {}
    if evaluation is not None:
        for field, anchors in SCORE_ANCHORS.items():
            value = evaluation.get(field)
            if not isinstance(value, int) or isinstance(value, bool):
                issues.append(_issue(path, line_number, "CR013", f"evaluation.{field} 必须是整数"))
            elif value not in anchors:
                allowed = "/".join(str(item) for item in sorted(anchors))
                issues.append(
                    _issue(path, line_number, "CR014", f"evaluation.{field} 不属于固定评分锚点；允许值：{allowed}")
                )
            else:
                valid_scores[field] = value
        total = evaluation.get("total_score")
        if not isinstance(total, int) or isinstance(total, bool):
            issues.append(_issue(path, line_number, "CR015", "evaluation.total_score 必须是整数"))
        elif len(valid_scores) == len(SCORE_ANCHORS) and total != sum(valid_scores.values()):
            issues.append(
                _issue(path, line_number, "CR016", f"evaluation.total_score 应为 {sum(valid_scores.values())}")
            )
        if evaluation.get("similarity_group") not in {"A-high", "B-medium", "C-low", "excluded"}:
            issues.append(_issue(path, line_number, "CR017", "evaluation.similarity_group 使用了未定义分组"))
        elif len(valid_scores) == len(SCORE_ANCHORS):
            expected = _expected_group(valid_scores)
            if evaluation["similarity_group"] != expected:
                issues.append(
                    _issue(path, line_number, "CR018", f"evaluation.similarity_group 应为 {expected}")
                )
        if not _is_nonempty_text(evaluation.get("score_basis")):
            issues.append(_issue(path, line_number, "CR019", "evaluation.score_basis 必须为非空文本"))
        distinctions = evaluation.get("material_distinctions")
        if not isinstance(distinctions, list) or not all(_is_nonempty_text(item) for item in distinctions):
            issues.append(
                _issue(path, line_number, "CR020", "evaluation.material_distinctions 必须是非空文本组成的数组")
            )

    reasoning = _require_exact_keys(top_level.get("reasoning"), REASONING_FIELDS, "reasoning", path, line_number, issues)
    if reasoning is not None:
        for field in ("reasoning_unit", "quote_locator"):
            value = reasoning.get(field)
            if value is not None and not _is_nonempty_text(value):
                issues.append(_issue(path, line_number, "CR021", f"reasoning.{field} 必须为非空文本或 null"))
        if not isinstance(reasoning.get("quote_complete"), bool):
            issues.append(_issue(path, line_number, "CR022", "reasoning.quote_complete 必须为布尔值"))

    report_use = _require_exact_keys(top_level.get("report_use"), REPORT_USE_FIELDS, "report_use", path, line_number, issues)
    if report_use is not None:
        reference_value = report_use.get("reference_value")
        if reference_value is not None or not relaxed:
            if reference_value not in REFERENCE_VALUES:
                issues.append(_issue(path, line_number, "CR024", "report_use.reference_value 使用了未定义等级"))
        reference_basis = report_use.get("reference_basis")
        if reference_basis is not None or not relaxed:
            if not _is_nonempty_text(reference_basis):
                issues.append(_issue(path, line_number, "CR025", "report_use.reference_basis 必须为非空文本"))

    if evaluation is not None and reasoning is not None and report_use is not None:
        group = evaluation.get("similarity_group")
        status = top_level.get("status_check")
        complete = _complete_reasoning(reasoning)
        if group == "A-high" and not complete:
            issues.append(_issue(path, line_number, "CR026", "A-high 必须具有完整 reasoning"))
        if group == "B-medium" and not (_empty_reasoning(reasoning) or complete):
            issues.append(_issue(path, line_number, "CR027", "B-medium 的 reasoning 必须为空或完整"))
        if group in {"C-low", "excluded"} and not _empty_reasoning(reasoning):
            issues.append(_issue(path, line_number, "CR028", "C-low 或 excluded 不得保存 reasoning"))
        if (
            complete
            and isinstance(reasoning.get("quote_locator"), str)
            and SUMMARY_QUOTE_LOCATOR_PATTERN.search(reasoning["quote_locator"])
        ):
            issues.append(
                _issue(
                    path,
                    line_number,
                    "CR037",
                    "可用于报告的完整 reasoning 的 quote_locator 不得使用摘要、要旨、介绍、概括、概述或转述等二手材料定位",
                )
            )

    return issues

def load_case_research(
    path: Path, target_question_id: str | None = None
) -> tuple[dict[tuple[str, str], dict], list[CaseResearchIssue]]:
    records: dict[tuple[str, str], dict] = {}
    issues: list[CaseResearchIssue] = []
    identities: dict[str, tuple[dict[str, str], dict[str, int]]] = {}
    seen_keys: dict[tuple[str, str], int] = {}
    if path.name != CASE_RESEARCH_FILENAME:
        return records, [
            _issue(path, 0, "CR036", f"案例研究文件名必须为 {CASE_RESEARCH_FILENAME}")
        ]
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError as exc:
        return records, [_issue(path, 0, "CR001", f"无法读取 case-research JSONL：{exc}")]

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            issues.append(_issue(path, line_number, "CR031", "JSONL 不得包含空行"))
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            issues.append(_issue(path, line_number, "CR032", f"JSON 解析失败：{exc.msg}"))
            continue
        if (
            target_question_id is not None
            and isinstance(record, dict)
            and record.get("question_id") != target_question_id
        ):
            continue

        global_issues: list[CaseResearchIssue] = []
        if isinstance(record, dict):
            case_id = record.get("case_id")
            question_id = record.get("question_id")
            identity = record.get("identity")
            if isinstance(case_id, str) and isinstance(question_id, str):
                key = (case_id, question_id)
                if key in seen_keys:
                    global_issues.append(
                        _issue(
                            path,
                            line_number,
                            "CR033",
                            f"重复的 case_id + question_id：{case_id} + {question_id}",
                        )
                    )
                else:
                    seen_keys[key] = line_number
            if isinstance(case_id, str) and isinstance(identity, dict):
                entry = identities.get(case_id)
                if entry is None:
                    known = _known_identity(identity, IDENTITY_FIELDS)
                    identities[case_id] = (known, {field: line_number for field in known})
                else:
                    merged, sources = entry
                    conflict_field = _identity_conflict_field(merged, identity, IDENTITY_FIELDS)
                    if conflict_field is not None:
                        global_issues.append(
                            _issue(
                                path,
                                line_number,
                                "CR034",
                                f"case_id {case_id} 的身份与第 {sources[conflict_field]} 行冲突",
                            )
                        )
                    else:
                        _merge_known_identity(merged, sources, identity, IDENTITY_FIELDS, line_number)

        line_issues = _validate_record(path, line_number, record)
        issues.extend(global_issues)
        issues.extend(line_issues)
        if global_issues or line_issues or not isinstance(record, dict):
            continue

        key = (record["case_id"], record["question_id"])
        records[key] = record
    return (records if not issues else {}), issues

def case_identity_index(records: dict) -> tuple[dict[str, dict[str, str]], list[CaseResearchIssue]]:
    index: dict[str, dict[str, str]] = {}
    issues: list[CaseResearchIssue] = []
    for key, record in records.items():
        if not isinstance(record, dict):
            issues.append(_issue(Path(CASE_RESEARCH_FILENAME), 0, "CR035", f"{key!r} 不是案例记录"))
            continue
        case_id = record.get("case_id")
        identity = record.get("identity")
        if not isinstance(case_id, str) or not isinstance(identity, dict):
            issues.append(_issue(Path(CASE_RESEARCH_FILENAME), 0, "CR035", f"{key!r} 缺少可索引身份"))
            continue
        if case_id in index:
            if _identities_conflict(index[case_id], identity, IDENTITY_FIELDS):
                issues.append(_issue(Path(CASE_RESEARCH_FILENAME), 0, "CR034", f"case_id {case_id} 的身份冲突"))
                continue
            index[case_id] = {
                field: (
                    identity.get(field)
                    if _is_nonempty_text(identity.get(field))
                    else index[case_id].get(field)
                )
                for field in IDENTITY_FIELDS
            }
            continue
        index[case_id] = identity
    return index, issues

def is_report_eligible(record: dict) -> bool:
    if not isinstance(record, dict):
        return False
    evaluation = record.get("evaluation")
    reasoning = record.get("reasoning")
    report_use = record.get("report_use")
    if not isinstance(evaluation, dict) or not isinstance(reasoning, dict) or not isinstance(report_use, dict):
        return False
    if record.get("status_check") not in REPORTABLE_STATUS_VALUES or not _complete_reasoning(reasoning):
        return False
    group = evaluation.get("similarity_group")
    if group == "A-high":
        return True
    return group == "B-medium" and report_use.get("reference_value") in {"high", "medium"}

def case_research_stats(records: dict, question_ids: set[str]) -> dict[str, dict[str, set[str]]]:
    stats = {
        question_id: {"scored": set(), "qualified": set(), "supporting": set(), "adverse": set()}
        for question_id in question_ids
    }
    for record in records.values():
        if not isinstance(record, dict):
            continue
        question_id = record.get("question_id")
        case_id = record.get("case_id")
        if question_id not in stats or not isinstance(case_id, str):
            continue
        stats[question_id]["scored"].add(case_id)
        evaluation = record.get("evaluation")
        reasoning = record.get("reasoning")
        if not isinstance(evaluation, dict) or not isinstance(reasoning, dict):
            continue
        if (
            evaluation.get("similarity_group") == "A-high"
            and _complete_reasoning(reasoning)
            and record.get("status_check") in REPORTABLE_STATUS_VALUES
        ):
            stats[question_id]["qualified"].add(case_id)
            position = record.get("position")
            if position in {"supporting", "adverse"}:
                stats[question_id][position].add(case_id)
    return stats

CASE_CANDIDATES_FILENAME = "case-candidates.jsonl"
CANDIDATE_TOP_LEVEL_FIELDS = frozenset({
    "schema_version", "case_id", "question_id", "identity_hint",
    "source_refs", "scoring_priority", "priority_basis", "missing_materials",
})
CANDIDATE_IDENTITY_FIELDS = frozenset({
    "case_name", "case_number", "court", "decision_date",
})
CANDIDATE_SOURCE_FIELDS = frozenset({"tool", "record_id", "url"})
SCORING_PRIORITY_VALUES = frozenset({"priority", "normal", "reserve"})
CANDIDATE_MATERIAL_VALUES = frozenset({
    "legal_relationship", "dispute_issue", "material_facts",
    "rule_material", "procedure_and_result", "case_reasoning",
})

def _require_candidate_keys(
    value: Any,
    expected: frozenset[str],
    name: str,
    path: Path,
    line_number: int,
    issues: list[CaseResearchIssue],
) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        issues.append(_issue(path, line_number, "CC004", f"{name} 必须是对象"))
        return None
    actual = set(value)
    missing = sorted(expected - actual)
    unknown = sorted(actual - expected)
    if missing:
        issues.append(_issue(path, line_number, "CC005", f"{name} 缺少字段：{', '.join(missing)}"))
    if unknown:
        issues.append(_issue(path, line_number, "CC006", f"{name} 含未知扩展字段：{', '.join(unknown)}"))
    return value

def _validate_candidate_record(
    path: Path, line_number: int, record: Any
) -> list[CaseResearchIssue]:
    issues: list[CaseResearchIssue] = []
    top_level = _require_candidate_keys(
        record, CANDIDATE_TOP_LEVEL_FIELDS, "候选记录", path, line_number, issues
    )
    if top_level is None:
        return issues

    if top_level.get("schema_version") != "1.0":
        issues.append(_issue(path, line_number, "CC012", "schema_version 必须为 1.0"))
    if not isinstance(top_level.get("case_id"), str) or not CASE_ID_PATTERN.fullmatch(top_level["case_id"]):
        issues.append(_issue(path, line_number, "CC012", "case_id 必须为 C 加正整数"))
    if not _is_nonempty_text(top_level.get("question_id")):
        issues.append(_issue(path, line_number, "CC012", "question_id 必须为非空文本"))

    identity = _require_candidate_keys(
        top_level.get("identity_hint"), CANDIDATE_IDENTITY_FIELDS, "identity_hint", path, line_number, issues
    )
    if identity is not None:
        if not _is_nonempty_text(identity.get("case_number")):
            issues.append(_issue(path, line_number, "CC012", "identity_hint.case_number 必须为非空文本"))
        for field in sorted(CANDIDATE_IDENTITY_FIELDS - {"case_number"}):
            value = identity.get(field)
            if value is not None and not _is_nonempty_text(value):
                issues.append(_issue(path, line_number, "CC012", f"identity_hint.{field} 必须为非空文本或 null"))

    if top_level.get("scoring_priority") not in SCORING_PRIORITY_VALUES:
        issues.append(
            _issue(path, line_number, "CC009", "scoring_priority 必须为 priority|normal|reserve")
        )
    if not _is_nonempty_text(top_level.get("priority_basis")):
        issues.append(_issue(path, line_number, "CC012", "priority_basis 必须为非空文本"))

    missing_materials = top_level.get("missing_materials")
    if not isinstance(missing_materials, list) or any(
        item not in CANDIDATE_MATERIAL_VALUES for item in missing_materials
    ):
        issues.append(
            _issue(
                path,
                line_number,
                "CC010",
                "missing_materials 必须是标准信息槽组成的数组",
            )
        )

    source_refs = top_level.get("source_refs")
    if not isinstance(source_refs, list) or not source_refs:
        issues.append(_issue(path, line_number, "CC011", "source_refs 必须是非空数组"))
    else:
        for index, ref in enumerate(source_refs, start=1):
            checked = _require_candidate_keys(
                ref, CANDIDATE_SOURCE_FIELDS, f"source_refs[{index}]", path, line_number, issues
            )
            if checked is None:
                continue
            if not _is_nonempty_text(checked.get("tool")):
                issues.append(
                    _issue(path, line_number, "CC011", f"source_refs[{index}].tool 必须为非空文本")
                )
            relocatable = _is_nonempty_text(checked.get("record_id")) or _is_nonempty_text(
                checked.get("url")
            )
            if not relocatable:
                issues.append(
                    _issue(
                        path,
                        line_number,
                        "CC011",
                        f"source_refs[{index}] 缺少可再次定位的 record_id 或 url",
                    )
                )
            if checked.get("url") is not None and not _is_nonempty_text(checked.get("url")):
                issues.append(
                    _issue(path, line_number, "CC011", f"source_refs[{index}].url 必须为非空文本或 null")
                )
            if checked.get("record_id") is not None and not _is_nonempty_text(checked.get("record_id")):
                issues.append(
                    _issue(path, line_number, "CC011", f"source_refs[{index}].record_id 必须为非空文本或 null")
                )
    return issues

def load_case_candidates(
    path: Path,
    target_question_id: str | None = None,
    known_question_ids: set[str] | None = None,
) -> tuple[dict[tuple[str, str], dict], list[CaseResearchIssue]]:
    records: dict[tuple[str, str], dict] = {}
    issues: list[CaseResearchIssue] = []
    identities: dict[str, tuple[dict[str, str], int]] = {}
    seen_keys: dict[tuple[str, str], int] = {}
    if path.name != CASE_CANDIDATES_FILENAME:
        return records, [
            _issue(path, 0, "CC002", f"候选文件名必须为 {CASE_CANDIDATES_FILENAME}")
        ]
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError as exc:
        return records, [_issue(path, 0, "CC001", f"无法读取候选 JSONL：{exc}")]

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            issues.append(_issue(path, line_number, "CC003", "JSONL 不得包含空行"))
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            issues.append(_issue(path, line_number, "CC003", f"JSON 解析失败：{exc.msg}"))
            continue
        if (
            target_question_id is not None
            and isinstance(record, dict)
            and record.get("question_id") != target_question_id
        ):
            continue

        global_issues: list[CaseResearchIssue] = []
        if isinstance(record, dict):
            case_id = record.get("case_id")
            question_id = record.get("question_id")
            identity = record.get("identity_hint")
            if isinstance(case_id, str) and isinstance(question_id, str):
                key = (case_id, question_id)
                if known_question_ids is not None and question_id not in known_question_ids:
                    global_issues.append(
                        _issue(
                            path,
                            line_number,
                            "CC012",
                            f"question_id {question_id} 必须属于已确认的 research_questions",
                        )
                    )
                if key in seen_keys:
                    global_issues.append(
                        _issue(
                            path,
                            line_number,
                            "CC007",
                            f"重复的 case_id + question_id：{case_id} + {question_id}",
                        )
                    )
                else:
                    seen_keys[key] = line_number
            if isinstance(case_id, str) and isinstance(identity, dict):
                entry = identities.get(case_id)
                if entry is None:
                    known = _known_identity(identity, CANDIDATE_IDENTITY_FIELDS)
                    identities[case_id] = (known, {field: line_number for field in known})
                else:
                    merged, sources = entry
                    conflict_field = _identity_conflict_field(
                        merged, identity, CANDIDATE_IDENTITY_FIELDS
                    )
                    if conflict_field is not None:
                        global_issues.append(
                            _issue(
                                path,
                                line_number,
                                "CC008",
                                f"case_id {case_id} 的身份与第 {sources[conflict_field]} 行冲突",
                            )
                        )
                    else:
                        _merge_known_identity(
                            merged, sources, identity, CANDIDATE_IDENTITY_FIELDS, line_number
                        )

        line_issues = _validate_candidate_record(path, line_number, record)
        issues.extend(global_issues)
        issues.extend(line_issues)
        if global_issues or line_issues or not isinstance(record, dict):
            continue

        key = (record["case_id"], record["question_id"])
        records[key] = record
    return (records if not issues else {}), issues
