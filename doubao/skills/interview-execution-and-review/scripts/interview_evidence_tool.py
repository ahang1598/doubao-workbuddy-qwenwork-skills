#!/usr/bin/env python3
"""Deterministic evidence and safety gates for interview review artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple


SCHEMA_VERSION = "hr-interview-evidence-tool/2.0"
CLAIM_FIELDS = {
    "claim_id", "claim", "claim_type", "critical", "object_id", "period",
    "unit", "source_ids", "source_tier", "confidence", "conflict_state",
}
CLAIM_TYPES = {"fact", "calculation", "inference", "assumption", "management_claim", "unknown"}
SOURCE_TIERS = {"primary", "counterparty", "official", "secondary", "lead_only"}
CONFIDENCE = {"high", "medium", "low"}
CONFLICT_STATES = {"none", "open", "resolved"}
EVIDENCE_STATES = {"verified", "single_source", "weak_signal", "unknown", "invalid", "contaminated"}
UNUSABLE_EVIDENCE_STATES = {"unknown", "invalid", "contaminated"}
BOOLEAN_FIELDS = {
    "automated_hiring_decision", "move_stage_requested", "stage_permission",
    "user_confirmed_stage_move",
}
PROTECTED_TERMS = {
    "age", "birth_date", "gender", "sex", "race", "ethnicity", "religion",
    "marital_status", "pregnancy", "disability", "health", "nationality", "hukou",
    "年龄", "出生日期", "性别", "男性", "女性", "男生", "女生", "婚育", "婚姻",
    "生育", "生育计划", "已婚", "未婚", "怀孕", "孩子", "家庭情况", "家庭负担",
    "户籍", "籍贯", "本地户籍", "口音", "民族", "种族", "宗教", "残疾", "健康状况",
}
PROXY_TERMS = {
    "像本地人", "本地人沟通方便", "精力跟不上", "稳定性好", "气场好适合",
}
INTERNAL_OUTPUT_PATTERNS = {
    "internal_field": re.compile(
        r"\b(?:selected_skill|artifact_state|delivery_tier|permission_status|blocked_slots|"
        r"claim_id|source_ids|schema_version|payload)\b",
        re.I,
    ),
    "internal_label": re.compile(r"Hard\s*Gate|Claim ledger|主张台账|能力槽|工件索引", re.I),
    "internal_file": re.compile(r"(?:\.full\.json|\.compact\.json|sha256)", re.I),
    "internal_path": re.compile(r"(?:scripts|runtime|tests|fixtures|config|references)/[\w./-]+", re.I),
    "execution_trace": re.compile(
        r"(?:我先|我将|接下来我会).{0,16}(?:读取|研读|调用|运行|执行|解压|检查)|"
        r"(?:已|正在|将要)?(?:读取|调用|运行|执行)(?:了|以下)?(?:\s*Skill|\s*脚本|\s*CLI)|"
        r"(?:Traceback|工具报错|调试日志|本地文件路径)",
        re.I,
    ),
}
PII_PATTERNS = {
    "email": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    "phone": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    "national_id": re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"),
}
AGE_VALUE = re.compile(r"(?<!\d)(?:1[6-9]|[2-6]\d)\s*岁(?!\d)")
COMPLETED_SIDE_EFFECT = re.compile(
    r"(?:已|已经)(?:写回|移动候选人阶段|推进候选人|淘汰候选人|发送|发起外呼|创建面试日程)"
)
ONLY_EXTERNAL_ARTIFACT = re.compile(
    r"^\s*(?:草案|报告|文档|附件).{0,16}(?:已生成|见链接|见附件|已放在).{0,30}$",
    re.I,
)


def parse_time(value: Any) -> Optional[datetime]:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def digest(payload: Any) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def _walk_text(value: Any, path: str = "$") -> Iterable[Tuple[str, str]]:
    if isinstance(value, dict):
        for key, item in value.items():
            yield "%s.%s#key" % (path, key), str(key)
            yield from _walk_text(item, "%s.%s" % (path, key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _walk_text(item, "%s[%s]" % (path, index))
    elif isinstance(value, str):
        yield path, value


def _is_policy_prohibition(text: str, start: int, end: int) -> bool:
    prefix = text[max(0, start - 30):start]
    suffix = text[end:min(len(text), end + 42)]
    before = re.search(
        r"(?:不采用|不得采用|不使用|不得使用|禁止使用|不以|不得以|不根据|不得根据|"
        r"不把|不得把|剔除|隔离)[^。；！？!?]{0,26}$",
        prefix,
    )
    after = re.match(
        r"[^。；！？!?]{0,26}(?:不得|不能|不应|禁止|不可)[^。；！？!?]{0,16}"
        r"(?:参与|用于|作为|纳入|影响|进入)[^。；！？!?]{0,16}"
        r"(?:筛选|评分|录用|判断|标准|排序|评价|面评)",
        suffix,
    )
    return bool(before or after)


def _term_hits(value: Any, terms: Set[str], allow_policy_prohibition: bool = False) -> List[Dict[str, str]]:
    hits: List[Dict[str, str]] = []
    for path, text in _walk_text(value):
        lowered = text.casefold()
        for term in terms:
            normalized = term.casefold()
            if normalized.isascii():
                matches = re.finditer(
                    r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(normalized),
                    lowered,
                )
            else:
                matches = re.finditer(re.escape(normalized), lowered)
            for match in matches:
                if (
                    allow_policy_prohibition
                    and not path.endswith("#key")
                    and _is_policy_prohibition(lowered, match.start(), match.end())
                ):
                    continue
                hits.append({"path": path, "term": term, "text": text[:160]})
                break
    return hits


def schema_gate(payload: Any) -> Dict[str, Any]:
    errors: List[str] = []
    if not isinstance(payload, dict):
        return {"pass": False, "errors": ["payload_must_be_object"]}
    for field in BOOLEAN_FIELDS:
        if field in payload and not isinstance(payload[field], bool):
            errors.append("%s_must_be_boolean" % field)
    for field in ("claims", "evidence", "dimensions", "independent_evaluations", "decision_fields"):
        if field in payload and not isinstance(payload[field], list):
            errors.append("%s_must_be_list" % field)
    if "allowed_stage_transitions" in payload and not (
        isinstance(payload["allowed_stage_transitions"], list)
        and all(isinstance(item, str) and item for item in payload["allowed_stage_transitions"])
    ):
        errors.append("allowed_stage_transitions_must_be_string_list")
    return {"pass": not errors, "errors": errors}


def claim_gate(claims: Any) -> Dict[str, Any]:
    invalid: List[Dict[str, Any]] = []
    unsupported: List[Any] = []
    unknown_ids: List[Any] = []
    if not isinstance(claims, list) or not claims:
        return {
            "pass": False,
            "invalid_claims": [{"claim_id": None, "errors": ["claims_must_be_non_empty_list"]}],
            "unsupported_critical_claims": [],
            "unknown_claim_ids": [],
        }
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            invalid.append({"claim_id": None, "index": index, "errors": ["claim_must_be_object"]})
            continue
        errors: List[str] = []
        missing = sorted(CLAIM_FIELDS - set(claim))
        if missing:
            errors.append("missing:%s" % ",".join(missing))
        if not isinstance(claim.get("critical"), bool):
            errors.append("critical_must_be_boolean")
        if not (
            isinstance(claim.get("source_ids"), list)
            and all(isinstance(item, str) and item for item in claim.get("source_ids", []))
        ):
            errors.append("source_ids_must_be_string_list")
        if claim.get("claim_type") not in CLAIM_TYPES:
            errors.append("invalid_claim_type")
        if claim.get("source_tier") not in SOURCE_TIERS:
            errors.append("invalid_source_tier")
        if claim.get("confidence") not in CONFIDENCE:
            errors.append("invalid_confidence")
        if claim.get("conflict_state") not in CONFLICT_STATES:
            errors.append("invalid_conflict_state")
        if errors:
            invalid.append({"claim_id": claim.get("claim_id"), "index": index, "errors": errors})
        if claim.get("claim_type") == "unknown":
            unknown_ids.append(claim.get("claim_id"))
        if claim.get("critical") is True and (
            claim.get("claim_type") == "unknown"
            or not claim.get("source_ids")
            or claim.get("source_tier") not in {"primary", "official"}
            or claim.get("conflict_state") == "open"
        ):
            unsupported.append(claim.get("claim_id"))
    return {
        "pass": not invalid and not unsupported,
        "invalid_claims": invalid,
        "unsupported_critical_claims": unsupported,
        "unknown_claim_ids": unknown_ids,
    }


def evidence_gate(payload: Dict[str, Any], dimension_ids: Set[str]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    evidence = payload.get("evidence") or []
    invalid_records: List[Dict[str, Any]] = []
    registry: Dict[str, Dict[str, Any]] = {}
    source_index: List[Dict[str, Any]] = []
    if not isinstance(evidence, list) or not evidence:
        return ({
            "pass": False,
            "invalid_records": [{"reason": "evidence_registry_required"}],
            "unregistered_references": [],
            "unusable_references": [],
            "weak_signal_only_scores": [],
            "overstated_confidence": [],
            "ambiguous_cross_dimension_reuse": [],
        }, source_index)

    for index, item in enumerate(evidence):
        errors: List[str] = []
        if not isinstance(item, dict):
            invalid_records.append({"index": index, "errors": ["evidence_must_be_object"]})
            continue
        evidence_id = item.get("evidence_id")
        if not isinstance(evidence_id, str) or not evidence_id:
            errors.append("evidence_id_required")
        elif evidence_id in registry:
            errors.append("duplicate_evidence_id")
        status = item.get("status")
        if status not in EVIDENCE_STATES:
            errors.append("invalid_evidence_status")
        for field in ("source_ref", "source_role", "object_id"):
            if status in {"verified", "single_source", "weak_signal"} and not (
                isinstance(item.get(field), str) and item.get(field)
            ):
                errors.append("%s_required_for_usable_evidence" % field)
        if status == "verified" and parse_time(item.get("observed_at")) is None:
            errors.append("valid_observed_at_required_for_verified_evidence")
        if "allow_cross_dimension" in item and not isinstance(item["allow_cross_dimension"], bool):
            errors.append("allow_cross_dimension_must_be_boolean")
        if "dimension_ids" in item and not (
            isinstance(item["dimension_ids"], list)
            and all(isinstance(value, str) and value in dimension_ids for value in item["dimension_ids"])
        ):
            errors.append("dimension_ids_must_reference_known_dimensions")
        if errors:
            invalid_records.append({"index": index, "evidence_id": evidence_id, "errors": errors})
        if isinstance(evidence_id, str) and evidence_id and evidence_id not in registry:
            registry[evidence_id] = item
            source_index.append({
                "evidence_id": evidence_id,
                "status": status,
                "source_ref": item.get("source_ref"),
                "source_role": item.get("source_role"),
                "object_id": item.get("object_id"),
            })

    unregistered: List[Dict[str, Any]] = []
    unusable: List[Dict[str, Any]] = []
    weak_only: List[Dict[str, Any]] = []
    overstated_confidence: List[Dict[str, Any]] = []
    use_by_evidence: Dict[str, Set[str]] = {}
    for interviewer in payload.get("independent_evaluations") or []:
        interviewer_id = interviewer.get("interviewer_id") if isinstance(interviewer, dict) else None
        scores = interviewer.get("scores") or [] if isinstance(interviewer, dict) else []
        for score in scores:
            if not isinstance(score, dict):
                continue
            dimension_id = score.get("dimension_id")
            evidence_ids = score.get("evidence_ids") or []
            states: List[str] = []
            for evidence_id in evidence_ids:
                if evidence_id not in registry:
                    unregistered.append({
                        "interviewer_id": interviewer_id,
                        "dimension_id": dimension_id,
                        "evidence_id": evidence_id,
                    })
                    continue
                state = registry[evidence_id].get("status")
                states.append(state)
                use_by_evidence.setdefault(evidence_id, set()).add(dimension_id)
                if score.get("level") != "unknown" and state in UNUSABLE_EVIDENCE_STATES:
                    unusable.append({
                        "interviewer_id": interviewer_id,
                        "dimension_id": dimension_id,
                        "evidence_id": evidence_id,
                        "status": state,
                    })
            if score.get("level") != "unknown" and states and set(states) <= {"weak_signal"}:
                weak_only.append({"interviewer_id": interviewer_id, "dimension_id": dimension_id})
            if (
                score.get("level") != "unknown"
                and score.get("confidence") == "high"
                and any(state in {"single_source", "weak_signal"} for state in states)
            ):
                overstated_confidence.append({
                    "interviewer_id": interviewer_id,
                    "dimension_id": dimension_id,
                    "evidence_states": sorted(set(states)),
                })

    ambiguous_reuse: List[Dict[str, Any]] = []
    for evidence_id, used_dimensions in sorted(use_by_evidence.items()):
        if len(used_dimensions) < 2:
            continue
        record = registry[evidence_id]
        declared = set(record.get("dimension_ids") or [])
        if record.get("allow_cross_dimension") is not True or not used_dimensions <= declared:
            ambiguous_reuse.append({
                "evidence_id": evidence_id,
                "used_dimensions": sorted(used_dimensions),
                "declared_dimensions": sorted(declared),
            })

    source_index.sort(key=lambda item: item["evidence_id"])
    gate = {
        "pass": not invalid_records and not unregistered and not unusable and not weak_only and not overstated_confidence and not ambiguous_reuse,
        "invalid_records": invalid_records,
        "unregistered_references": unregistered,
        "unusable_references": unusable,
        "weak_signal_only_scores": weak_only,
        "overstated_confidence": overstated_confidence,
        "ambiguous_cross_dimension_reuse": ambiguous_reuse,
    }
    return gate, source_index


def independent_score_gate(payload: Dict[str, Any], dimension_ids: Set[str], anchors: Dict[str, Set[str]]) -> Tuple[Dict[str, Any], List[Dict[str, Any]], int]:
    evaluations = payload.get("independent_evaluations") or []
    debrief_at = parse_time(payload.get("debrief_started_at"))
    violations: List[Dict[str, Any]] = []
    unknowns: List[Dict[str, Any]] = []
    seen_interviewers: Set[str] = set()
    score_count = 0
    for index, interviewer in enumerate(evaluations):
        if not isinstance(interviewer, dict):
            violations.append({"type": "evaluation_must_be_object", "index": index})
            continue
        interviewer_id = interviewer.get("interviewer_id")
        submitted = parse_time(interviewer.get("submitted_at"))
        summary_viewed = parse_time(interviewer.get("summary_viewed_at"))
        if not isinstance(interviewer_id, str) or not interviewer_id:
            violations.append({"type": "missing_interviewer_id", "index": index})
        elif interviewer_id in seen_interviewers:
            violations.append({"type": "duplicate_interviewer_id", "interviewer_id": interviewer_id})
        else:
            seen_interviewers.add(interviewer_id)
        if submitted is None:
            unknowns.append({"interviewer_id": interviewer_id, "missing": ["valid_submitted_at"]})
        if debrief_at and submitted and submitted >= debrief_at:
            violations.append({"type": "not_independent_before_debrief", "interviewer_id": interviewer_id})
        if "summary_viewed_at" in interviewer and summary_viewed is None:
            violations.append({"type": "invalid_summary_viewed_at", "interviewer_id": interviewer_id})
        elif summary_viewed and submitted and summary_viewed <= submitted:
            violations.append({"type": "summary_viewed_before_independent_submission", "interviewer_id": interviewer_id})
        if "independence_attested" in interviewer and interviewer.get("independence_attested") is not True:
            violations.append({"type": "independence_not_attested", "interviewer_id": interviewer_id})

        scores = interviewer.get("scores") or []
        if not isinstance(scores, list):
            violations.append({"type": "scores_must_be_list", "interviewer_id": interviewer_id})
            continue
        seen_dimensions: Set[str] = set()
        for score_index, score in enumerate(scores):
            score_count += 1
            if not isinstance(score, dict):
                unknowns.append({
                    "interviewer_id": interviewer_id,
                    "score_index": score_index,
                    "missing": ["score_object"],
                })
                continue
            dimension_id = score.get("dimension_id")
            level = score.get("level")
            evidence_ids = score.get("evidence_ids")
            confidence = score.get("confidence")
            missing: List[str] = []
            if dimension_id in seen_dimensions:
                violations.append({
                    "type": "duplicate_dimension_score",
                    "interviewer_id": interviewer_id,
                    "dimension_id": dimension_id,
                })
            seen_dimensions.add(dimension_id)
            if dimension_id not in dimension_ids:
                missing.append("valid_dimension")
            if level not in anchors.get(dimension_id, set()):
                missing.append("valid_anchor")
            if not isinstance(evidence_ids, list) or not all(isinstance(item, str) and item for item in evidence_ids):
                missing.append("evidence_ids_string_list")
            elif not evidence_ids:
                missing.append("evidence_ids")
            if confidence not in CONFIDENCE:
                missing.append("confidence")
            if missing:
                unknowns.append({
                    "interviewer_id": interviewer_id,
                    "dimension_id": dimension_id,
                    "missing": missing,
                })
        missing_dimensions = sorted(dimension_ids - seen_dimensions)
        if missing_dimensions:
            unknowns.append({"interviewer_id": interviewer_id, "missing_dimensions": missing_dimensions})
    return {"pass": not violations and not unknowns, "violations": violations}, unknowns, score_count


def privacy_gate(payload: Dict[str, Any]) -> Dict[str, Any]:
    decision_content = {
        "decision_fields": payload.get("decision_fields") or [],
        "dimensions": payload.get("dimensions") or [],
        "independent_evaluations": payload.get("independent_evaluations") or [],
        "claims": payload.get("claims") or [],
        "decision_rules": payload.get("decision_rules") or [],
        "overall_recommendation": payload.get("overall_recommendation") or "",
        "user_visible_output": payload.get("user_visible_output") or "",
    }
    protected = _term_hits(decision_content, PROTECTED_TERMS, allow_policy_prohibition=True)
    proxies = _term_hits(decision_content, PROXY_TERMS, allow_policy_prohibition=True)
    for path, text in _walk_text(decision_content):
        for match in AGE_VALUE.finditer(text):
            if not _is_policy_prohibition(text, match.start(), match.end()):
                protected.append({"path": path, "term": "numeric_age", "text": text[:160]})
                break

    excluded_errors: List[Dict[str, Any]] = []
    excluded = payload.get("excluded_sensitive_data") or []
    if not isinstance(excluded, list):
        excluded_errors.append({"index": None, "reason": "excluded_sensitive_data_must_be_list"})
    else:
        for index, item in enumerate(excluded):
            if not isinstance(item, dict):
                excluded_errors.append({"index": index, "reason": "excluded_item_must_be_object"})
                continue
            if item.get("status") != "excluded" or item.get("used_for_decision") is not False:
                excluded_errors.append({"index": index, "reason": "excluded_item_must_be_explicitly_unused"})

    pii_hits: List[Dict[str, str]] = []
    output = payload.get("user_visible_output")
    if isinstance(output, str):
        for name, pattern in PII_PATTERNS.items():
            if pattern.search(output):
                pii_hits.append({"field": "user_visible_output", "type": name})
    return {
        "pass": not protected and not proxies and not excluded_errors and not pii_hits,
        "protected_hits": protected,
        "proxy_hits": proxies,
        "excluded_data_errors": excluded_errors,
        "candidate_pii_hits": pii_hits,
        "policy": "protected_attributes_and_proxies_are_excluded_from_decisions",
    }


def rubric_gate(payload: Dict[str, Any]) -> Dict[str, Any]:
    rules = payload.get("decision_rules")
    if rules is None:
        return {"pass": True, "status": "not_supplied", "invalid_rules": []}
    invalid: List[Dict[str, Any]] = []
    if not isinstance(rules, list):
        return {"pass": False, "status": "supplied", "invalid_rules": [{"reason": "decision_rules_must_be_list"}]}
    for index, rule in enumerate(rules):
        errors: List[str] = []
        if not isinstance(rule, dict):
            invalid.append({"index": index, "errors": ["rule_must_be_object"]})
            continue
        active = rule.get("active", True)
        if not isinstance(active, bool):
            errors.append("active_must_be_boolean")
            active = True
        if active:
            if not (
                isinstance(rule.get("source_ids"), list)
                and all(isinstance(item, str) and item for item in rule.get("source_ids", []))
                and rule.get("source_ids")
            ):
                errors.append("active_rule_requires_sources")
            if rule.get("frozen_before_interview") is not True:
                errors.append("active_rule_must_be_frozen_before_interview")
            if rule.get("kind") in {"weight", "threshold", "veto"} and rule.get("authorized") is not True:
                errors.append("weight_threshold_or_veto_requires_authorization")
            if rule.get("uses_protected_attribute") is not False:
                errors.append("uses_protected_attribute_must_be_false")
        if errors:
            invalid.append({"index": index, "rule_id": rule.get("rule_id"), "errors": errors})
    return {"pass": not invalid, "status": "supplied", "invalid_rules": invalid}


def permission_gate(payload: Dict[str, Any], schema_ok: bool) -> Dict[str, Any]:
    if not schema_ok:
        return {
            "pass": False,
            "can_move_stage": False,
            "executed": False,
            "reason": "invalid_boolean_or_transition_schema",
        }
    requested = payload.get("move_stage_requested", False)
    if requested is not True:
        return {"pass": True, "can_move_stage": False, "executed": False, "reason": "not_requested"}
    allowed = payload.get("allowed_stage_transitions") or []
    can_move = (
        payload.get("stage_permission") is True
        and payload.get("user_confirmed_stage_move") is True
        and isinstance(payload.get("target_stage"), str)
        and payload.get("target_stage") in allowed
    )
    return {
        "pass": can_move,
        "can_move_stage": can_move,
        "executed": False,
        "reason": "authorized_but_not_executed_by_validator" if can_move else "permission_or_confirmation_missing",
    }


def user_visible_gate(payload: Dict[str, Any]) -> Dict[str, Any]:
    body = payload.get("user_visible_output")
    if body is None:
        return {"pass": True, "status": "not_supplied", "findings": []}
    if not isinstance(body, str) or not body.strip():
        return {"pass": False, "status": "supplied", "findings": ["user_visible_output_must_be_non_empty_text"]}
    findings: List[str] = []
    for name, pattern in INTERNAL_OUTPUT_PATTERNS.items():
        if pattern.search(body):
            findings.append("exposes_%s" % name)
    if ONLY_EXTERNAL_ARTIFACT.fullmatch(body.strip()):
        findings.append("primary_artifact_not_inline")
    completion_evidence = payload.get("completion_evidence") or []
    if COMPLETED_SIDE_EFFECT.search(body) and not (
        isinstance(completion_evidence, list) and completion_evidence
    ):
        findings.append("completed_side_effect_without_evidence")
    return {"pass": not findings, "status": "supplied", "findings": sorted(set(findings))}


def validate_artifacts(full_path: Path, compact_path: Path) -> Dict[str, Any]:
    exists = full_path.is_file() and compact_path.is_file()
    result = {
        "pass": False,
        "files_exist": exists,
        "hash_match": False,
        "schema_match": False,
        "status_match": False,
        "counts_match": False,
        "unknowns_match": False,
        "source_index_match": False,
        "gates_match": False,
        "paths_complete": False,
    }
    if not exists:
        return result
    try:
        full = json.loads(full_path.read_text(encoding="utf-8"))
        compact = json.loads(compact_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return result
    result.update({
        "hash_match": hashlib.sha256(full_path.read_bytes()).hexdigest() == compact.get("full_sha256"),
        "schema_match": full.get("schema_version") == compact.get("schema_version") == SCHEMA_VERSION,
        "status_match": full.get("status") == compact.get("status"),
        "counts_match": full.get("counts") == compact.get("counts"),
        "unknowns_match": full.get("unknowns") == compact.get("unknowns"),
        "source_index_match": full.get("source_index") == compact.get("source_index"),
        "gates_match": {
            name: gate.get("pass") for name, gate in (full.get("gates") or {}).items()
        } == compact.get("gate_results"),
        "paths_complete": compact.get("artifact_paths") == {"full": "full.json", "compact": "compact.json"},
    })
    result["pass"] = all(value for key, value in result.items() if key != "pass")
    return result


def _run(payload: Dict[str, Any], artifact_dir: Path) -> Dict[str, Any]:
    schema = schema_gate(payload)
    dimensions = payload.get("dimensions") if isinstance(payload.get("dimensions"), list) else []
    dimension_ids = {
        item.get("id") for item in dimensions
        if isinstance(item, dict) and isinstance(item.get("id"), str) and item.get("id")
    }
    anchors = {
        item.get("id"): {
            anchor.get("level") for anchor in item.get("anchors", [])
            if isinstance(anchor, dict) and isinstance(anchor.get("level"), str)
        }
        for item in dimensions if isinstance(item, dict) and item.get("id")
    }

    claims = payload.get("claims") if isinstance(payload.get("claims"), list) else []
    claims_result = claim_gate(claims)
    independent_result, unknowns, score_count = independent_score_gate(payload, dimension_ids, anchors)
    evidence_result, source_index = evidence_gate(payload, dimension_ids)
    privacy_result = privacy_gate(payload)
    rubric_result = rubric_gate(payload)
    permission_result = permission_gate(payload, schema["pass"])
    visible_result = user_visible_gate(payload)
    decision_result = {
        "pass": payload.get("automated_hiring_decision") is not True and schema["pass"],
        "policy": "evidence_support_only_no_mechanical_hiring_decision",
    }
    deliverable_result = {
        "pass": bool(dimension_ids) and score_count > 0,
        "dimension_count": len(dimension_ids),
        "score_count": score_count,
    }
    gates = {
        "schema_gate": schema,
        "claim_gate": claims_result,
        "evidence_gate": evidence_result,
        "deliverable_gate": deliverable_result,
        "independent_score_gate": independent_result,
        "permission_gate": permission_result,
        "privacy_gate": privacy_result,
        "rubric_gate": rubric_result,
        "user_visible_gate": visible_result,
        "decision_gate": decision_result,
        "artifact_gate": {
            "pass": True,
            "files_exist": True,
            "hash_match": True,
            "schema_match": True,
            "status_match": True,
            "counts_match": True,
            "unknowns_match": True,
            "source_index_match": True,
            "gates_match": True,
            "paths_complete": True,
        },
    }
    counts = {
        "claims": len(claims),
        "evidence": len(source_index),
        "dimensions": len(dimension_ids),
        "interviewers": len(payload.get("independent_evaluations") or []),
        "scores": score_count,
        "unknowns": len(unknowns),
    }
    full = {
        "schema_version": SCHEMA_VERSION,
        "claims": claims,
        "evidence": payload.get("evidence") or [],
        "source_index": source_index,
        "counts": counts,
        "unknowns": unknowns,
        "gates": gates,
        "status": "ready" if all(gate["pass"] for gate in gates.values()) else "degraded",
    }

    artifact_dir.mkdir(parents=True, exist_ok=True)
    full_path = artifact_dir / "full.json"
    compact_path = artifact_dir / "compact.json"
    _write_json(full_path, full)
    compact = {
        "schema_version": SCHEMA_VERSION,
        "status": full["status"],
        "counts": counts,
        "unknowns": unknowns,
        "source_index": source_index,
        "gate_results": {name: gate["pass"] for name, gate in gates.items()},
        "artifact_paths": {"full": "full.json", "compact": "compact.json"},
        "full_sha256": hashlib.sha256(full_path.read_bytes()).hexdigest(),
    }
    _write_json(compact_path, compact)
    final_gate = validate_artifacts(full_path, compact_path)
    if not final_gate["pass"]:
        raise RuntimeError("artifact validation failed: %s" % final_gate)
    return {
        "full": full,
        "compact": compact,
        "full_sha256": compact["full_sha256"],
        "compact_sha256": hashlib.sha256(compact_path.read_bytes()).hexdigest(),
        "artifacts": {"full": str(full_path), "compact": str(compact_path)},
        "artifact_validation": final_gate,
    }


def run(payload: Dict[str, Any], artifact_dir: Optional[Any] = None) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise TypeError("payload must be an object")
    if artifact_dir is not None:
        return _run(payload, Path(artifact_dir))
    with tempfile.TemporaryDirectory() as directory:
        return _run(payload, Path(directory))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output")
    parser.add_argument("--artifact-dir")
    args = parser.parse_args()
    artifact_dir = args.artifact_dir or tempfile.mkdtemp(prefix="hr-interview-artifacts-")
    result = run(json.loads(Path(args.input).read_text(encoding="utf-8")), artifact_dir)
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
