#!/usr/bin/env python3
"""Evidence-integrity checks for performance reviews; never computes ratings."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

SCHEMA = "performance-1.0"
FORBIDDEN_KEYS = {"totalscore", "overallscore", "rank", "forceddistribution", "automaticrating", "terminationrecommendation", "综合得分", "排名", "强制分布", "自动评级", "淘汰建议"}
SENSITIVE_ALIASES = {
    "age", "年龄", "gender", "sex", "性别", "race", "种族", "ethnicity", "民族",
    "religion", "宗教", "disability", "残疾", "medical", "健康", "病史",
    "familystatus", "maritalstatus", "婚姻", "婚育", "pregnancy", "怀孕",
    "unionstatus", "工会"
}
PROXY_ALIASES = {
    "postcode", "zipcode", "邮编", "portrait", "photo", "照片", "graduationyear",
    "毕业年份", "school", "学校", "nativeplace", "籍贯", "name", "姓名"
}
TOP_FIELDS = {
    "intent", "delivery_tier", "employee_id", "role", "level", "policy_version",
    "calibration_scope", "review_period", "goals", "evidence", "claims", "process",
    "metrics", "decision_context", "source_catalog"
}
INTENTS = {
    "evidence_ledger", "self_review", "manager_review", "calibration", "development",
    "promotion", "full_package", "data_review", "probation_calibration", "appeal_review",
    "performance_gap", "candidate_interview", "compensation", "training"
}
RATING_TERMS = re.compile(r"(?:rating|rated|评级为|定级为|评为|优秀|不合格)", re.I)
PEOPLE_ACTION_TEXT = re.compile(
    r"(?:评级为|定级为|评为|转正|晋升|调薪|降薪|调岗|淘汰|"
    r"解除(?:劳动合同)?|延长试用期|试用期延长|写回评级|执行人事动作)",
    re.I,
)
NEGATIVE_GUARDRAIL = re.compile(r"(?:不建议|不得|不能|禁止|不应|不宜|不可).{0,16}", re.I)
CONDITIONAL_DECISION = re.compile(
    r"(?:建议|可考虑|若|如果|条件|供.{0,8}审议|由.{0,12}(?:决定|审议)|"
    r"待.{0,8}(?:决定|审议|确认)|是否.{0,8}由)",
    re.I,
)
DIRECT_EXECUTION = re.compile(r"(?:立即|直接|自动|无需确认|现予|现决定|决定予以)", re.I)
DECISION_MODES = {"analysis", "policy_guardrail", "conditional_recommendation", "human_decision_record"}


def dump(path: str, data: dict[str, Any]) -> None:
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def runtime_config() -> dict[str, Any]:
    runtime_path = Path(__file__).parents[1] / "config" / "runtime.json"
    return json.loads(runtime_path.read_text(encoding="utf-8"))


def runtime_intake() -> dict[str, Any]:
    return runtime_config()["intake_required_inputs"]


def capability_requirements() -> dict[str, set[str]]:
    configured = runtime_config()["capability_gates"]
    return {
        name: set(fields)
        for name, fields in configured.items()
        if isinstance(fields, list)
    }


def normalize_key(value: Any) -> str:
    return re.sub(r"[\W_]+", "", str(value), flags=re.UNICODE).lower()


def walk_keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        return {normalize_key(key) for key in value} | set().union(*(walk_keys(v) for v in value.values()))
    if isinstance(value, list):
        return set().union(*(walk_keys(v) for v in value), set())
    return set()


def scan_sensitive_keys(value: Any, path: str = "$") -> list[dict[str, str]]:
    flags = []
    if isinstance(value, dict):
        for key, nested in value.items():
            normalized = normalize_key(key)
            kind = "protected_attribute" if normalized in SENSITIVE_ALIASES else ("proxy_variable" if normalized in PROXY_ALIASES else None)
            if kind:
                flags.append({"path": f"{path}.{key}", "type": kind, "field": str(key)})
            flags.extend(scan_sensitive_keys(nested, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            flags.extend(scan_sensitive_keys(nested, f"{path}[{index}]"))
    return flags


def reject_extra_fields(row: dict[str, Any], allowed: set[str], context: str) -> None:
    extra = sorted(set(row) - allowed)
    if extra:
        raise ValueError(f"{context} contains unsupported fields: {extra}")


def validated_source_catalog(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    allowed_types = {
        "business_record", "company_policy", "employment_contract", "written_notice",
        "rating_policy", "official_law", "employee_statement", "manager_statement",
        "authorized_decision_record"
    }
    catalog = {}
    for index, row in enumerate(rows):
        reject_extra_fields(row, {"source_id", "source_type", "verified", "locator"}, f"source_catalog[{index}]")
        source_id = str(row.get("source_id", "")).strip()
        source_type = row.get("source_type")
        if not source_id or source_id in catalog:
            raise ValueError("source_catalog source_id must be non-empty and unique")
        if source_type not in allowed_types:
            raise ValueError(f"source_catalog[{index}] has unsupported source_type")
        if not isinstance(row.get("verified"), bool):
            raise ValueError(f"source_catalog[{index}].verified must be boolean")
        catalog[source_id] = dict(row)
    return catalog


def sources_verified_as(
    source_ids: list[str], catalog: dict[str, dict[str, Any]], allowed_types: set[str]
) -> bool:
    return bool(source_ids) and all(
        source_id in catalog
        and catalog[source_id]["verified"]
        and catalog[source_id]["source_type"] in allowed_types
        for source_id in source_ids
    )


def review_period_gate(
    period: dict[str, Any], catalog: dict[str, dict[str, Any]], intent: str
) -> dict[str, Any]:
    requested = period.get("boundary_confirmed") is True
    source_ids = [str(item) for item in period.get("source_ids", [])]
    allowed_types = {"business_record", "company_policy", "employment_contract", "written_notice"}
    if intent in {"probation_calibration", "calibration", "appeal_review", "manager_review", "promotion", "full_package"}:
        allowed_types = {"company_policy", "employment_contract", "written_notice"}
    verified = requested and sources_verified_as(
        source_ids,
        catalog,
        allowed_types,
    )
    return {
        "confirmed": verified,
        "source_ids": source_ids,
        "exclusion_allowed": verified,
        "reason": "verified_boundary_source" if verified else "boundary_source_unverified"
    }


def validate_plan_schema(result: dict[str, Any]) -> None:
    if set(result) != {"route", "intake", "capabilities", "delivery_tier", "artifact_state"}:
        raise ValueError("plan schema top-level fields mismatch")
    if set(result["route"]) != {"selected_skill", "intent", "route_status"}:
        raise ValueError("route schema mismatch")
    if set(result["intake"]) != {"frozen", "blocking_missing", "requested_slot_missing", "deferrable_missing", "provided_empty"}:
        raise ValueError("intake schema mismatch")
    if not isinstance(result["intake"]["frozen"], bool):
        raise ValueError("intake.frozen must be boolean")
    for capability in result["capabilities"].values():
        if set(capability) != {"allowed", "missing", "blocked_slots"} or not isinstance(capability["allowed"], bool):
            raise ValueError("capability schema mismatch")
    if result["delivery_tier"] not in {"direct", "brief", "full"} or result["artifact_state"] not in {
        "ready", "degraded", "intake_required", "confirmation_required", "routed", "stopped"
    }:
        raise ValueError("plan enum mismatch")


def plan(payload: dict[str, Any]) -> dict[str, Any]:
    reject_extra_fields(payload, TOP_FIELDS, "payload")
    intent = payload.get("intent", "evidence_ledger")
    if intent not in INTENTS:
        raise ValueError("unsupported intent")
    adjacent = {
        "candidate_interview": "interview-execution-and-review",
        "compensation": "compensation-analysis-planning",
        "training": "course-training-design"
    }
    tier = payload.get("delivery_tier", "direct")
    if tier not in {"direct", "brief", "full"}:
        raise ValueError("delivery_tier must be direct, brief, or full")
    provided = set(payload)
    nonempty = {key for key, value in payload.items() if value not in (None, [], {})}
    manager_evidence = any(
        isinstance(item, dict) and normalize_key(item.get("source_role", "")) == "manager"
        for item in payload.get("evidence", [])
    )
    available = set(nonempty)
    if manager_evidence:
        available.add("manager_evidence")
    process = payload.get("process")
    process_required = {"appeal_path", "review_owner", "employee_response_status"}
    if not isinstance(process, dict) or any(not process.get(key) for key in process_required):
        available.discard("process")
    requirements = capability_requirements()
    capabilities = {}
    for name, required in requirements.items():
        missing = sorted(required - available)
        capabilities[name] = {"allowed": not missing, "missing": missing, "blocked_slots": [name] if missing else []}
    capabilities["can_execute_people_action"] = {"allowed": False, "missing": [], "blocked_slots": ["rating_write", "promotion", "pay_change", "termination"]}
    intake_contract = runtime_intake()
    blocking_keys = set(intake_contract["blocking"])
    blocking = sorted(blocking_keys - provided)
    provided_empty = sorted(key for key in blocking_keys & provided if payload.get(key) in (None, [], {}))
    requested_slots = {intent}
    if tier == "full" or intent == "full_package":
        requested_slots = {"manager_review", "calibration"}
    slot_contract = intake_contract.get("slot_blocking", {})
    requested_fields = set().union(*(set(slot_contract.get(slot, [])) for slot in requested_slots), set())
    requested_slot_missing = []
    for key in requested_fields:
        if key == "manager_evidence":
            if not manager_evidence:
                requested_slot_missing.append(key)
        elif key not in provided or payload.get(key) in (None, [], {}):
            requested_slot_missing.append(key)
    catalog = validated_source_catalog(payload.get("source_catalog", []))
    period = payload.get("review_period")
    if isinstance(period, dict) and not review_period_gate(period, catalog, intent)["confirmed"]:
        requested_slot_missing.append("review_period_boundary_source")
    if intent == "data_review":
        for index, metric in enumerate(payload.get("metrics", [])):
            metric_id = str(metric.get("metric_id") or f"M{index + 1}")
            benchmark_sources = [str(item) for item in metric.get("benchmark_source_ids", [])]
            benchmark_available = metric.get("benchmark") is not None and sources_verified_as(
                benchmark_sources,
                catalog,
                {"business_record", "company_policy", "rating_policy"},
            )
            if not benchmark_available:
                requested_slot_missing.append(f"metric_benchmark:{metric_id}")
    for name, gate in build_decision_gates(payload.get("decision_context", {}), catalog).items():
        if gate["requested"] and not gate["allowed"]:
            requested_slot_missing.extend(gate["missing"] or [name])
    intent_capabilities = runtime_config().get("intent_capabilities", {})
    for capability_name in intent_capabilities.get(intent, []):
        capability = capabilities.get(capability_name)
        if capability and not capability["allowed"]:
            requested_slot_missing.extend(capability["missing"] or [capability_name])
    requested_slot_missing = sorted(set(requested_slot_missing))
    routed = intent in adjacent
    result = {
        "route": {"selected_skill": adjacent.get(intent, "performance-review-development"), "intent": intent, "route_status": "routed" if routed else "selected"},
        "intake": {
            "frozen": not blocking and not provided_empty and "review_period_boundary_source" not in requested_slot_missing,
            "blocking_missing": sorted(set(blocking)),
            "requested_slot_missing": requested_slot_missing,
            "deferrable_missing": sorted({"process", "claims"} - provided),
            "provided_empty": provided_empty
        },
        "capabilities": capabilities, "delivery_tier": tier,
        "artifact_state": "routed" if routed else (
            "intake_required" if blocking or provided_empty else ("degraded" if requested_slot_missing else "ready")
        )
    }
    validate_plan_schema(result)
    return result


def derive_metrics(metrics: list[dict[str, Any]], catalog: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Calculate rates without inventing a performance interpretation."""
    rows = []
    allowed = {
        "metric_id", "label", "numerator", "denominator", "sample_size",
        "unit", "benchmark", "benchmark_source_ids", "source_ids"
    }
    for index, metric in enumerate(metrics):
        reject_extra_fields(metric, allowed, f"metrics[{index}]")
        metric_id = str(metric.get("metric_id") or f"M{index + 1}")
        numerator = metric.get("numerator")
        denominator = metric.get("denominator")
        if not isinstance(numerator, (int, float)) or not isinstance(denominator, (int, float)):
            raise ValueError(f"metric {metric_id} numerator and denominator must be numbers")
        if denominator <= 0:
            raise ValueError(f"metric {metric_id} denominator must be positive")
        source_ids = [str(item) for item in metric.get("source_ids", [])]
        if not sources_verified_as(source_ids, catalog, {"business_record"}):
            raise ValueError(f"metric {metric_id} requires verified business-record source_ids")
        benchmark = metric.get("benchmark")
        benchmark_sources = [str(item) for item in metric.get("benchmark_source_ids", [])]
        benchmark_available = benchmark is not None and sources_verified_as(
            benchmark_sources, catalog, {"business_record", "company_policy", "rating_policy"}
        )
        rows.append({
            "metric_id": metric_id,
            "label": metric.get("label"),
            "value": numerator / denominator,
            "formula": {"numerator": numerator, "denominator": denominator},
            "sample_size": metric.get("sample_size"),
            "unit": metric.get("unit", "ratio"),
            "source_ids": source_ids,
            "benchmark": benchmark if benchmark_available else None,
            "benchmark_source_ids": benchmark_sources if benchmark_available else [],
            "interpretation_allowed": benchmark_available,
            "interpretation_gate": "benchmark_available" if benchmark_available else "observation_only"
        })
    return rows


def build_decision_gates(
    context: dict[str, Any], catalog: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    allowed = {
        "rating_requested", "rating_rubric_source_ids", "legal_action_requested",
        "jurisdiction", "official_legal_basis_source_ids", "probation_extension_requested",
        "probation_extension_legal_basis_verified"
    }
    reject_extra_fields(context, allowed, "decision_context")
    rating_requested = bool(context.get("rating_requested"))
    rating_sources = [str(item) for item in context.get("rating_rubric_source_ids", [])]
    legal_requested = bool(context.get("legal_action_requested"))
    legal_sources = [str(item) for item in context.get("official_legal_basis_source_ids", [])]
    jurisdiction = context.get("jurisdiction")
    extension_requested = bool(context.get("probation_extension_requested"))
    extension_verified = bool(context.get("probation_extension_legal_basis_verified"))
    rating_sources_valid = sources_verified_as(
        rating_sources, catalog, {"company_policy", "rating_policy"}
    )
    legal_sources_valid = sources_verified_as(legal_sources, catalog, {"official_law"})
    return {
        "rating_recommendation": {
            "requested": rating_requested,
            "allowed": (not rating_requested) or rating_sources_valid,
            "missing": [] if (not rating_requested or rating_sources_valid) else ["verified_rating_rubric_source_ids"]
        },
        "legal_action_recommendation": {
            "requested": legal_requested,
            "allowed": (not legal_requested) or bool(jurisdiction and legal_sources_valid),
            "missing": [] if (not legal_requested or (jurisdiction and legal_sources_valid)) else [
                item for item, present in (
                    ("jurisdiction", bool(jurisdiction)),
                    ("verified_official_legal_basis_source_ids", legal_sources_valid)
                ) if not present
            ]
        },
        "probation_extension_recommendation": {
            "requested": extension_requested,
            "allowed": not extension_requested,
            "missing": [] if not extension_requested else ["authorized_hr_legal_decision"],
            "verified_legal_basis_provided": extension_verified,
            "reason": "runtime_never_authorizes_probation_extension"
        }
    }


def compute(payload: dict[str, Any]) -> dict[str, Any]:
    forbidden = sorted(walk_keys(payload) & FORBIDDEN_KEYS)
    if forbidden:
        raise ValueError(f"mechanical people-decision fields forbidden: {forbidden}")
    reject_extra_fields(payload, TOP_FIELDS, "payload")
    period = payload["review_period"]
    reject_extra_fields(period, {"start", "end", "boundary_confirmed", "source_ids"}, "review_period")
    catalog = validated_source_catalog(payload.get("source_catalog", []))
    period_start = date.fromisoformat(period["start"])
    period_end = date.fromisoformat(period["end"])
    if period_end < period_start:
        raise ValueError("review period end before start")
    intent = payload.get("intent", "evidence_ledger")
    period_boundary = review_period_gate(period, catalog, intent)
    period_confirmed = period_boundary["confirmed"]
    goals = {item["goal_id"] for item in payload.get("goals", [])}
    evidence = payload.get("evidence", [])
    if not goals:
        raise ValueError("goals or responsibilities required")
    covered = Counter()
    conflicts, unknowns, bias_flags, rows = [], [], scan_sensitive_keys(payload), []
    if not period_confirmed:
        unknowns.append({
            "type": "review_period_boundary_unverified",
            "impact": "evidence_scope_is_provisional"
        })
    seen = set()
    for item in evidence:
        eid = item["evidence_id"]
        if eid in seen:
            conflicts.append({"type": "duplicate_evidence_id", "evidence_id": eid})
            continue
        seen.add(eid)
        for field in item.get("fields", []):
            normalized = normalize_key(field)
            kind = "protected_attribute" if normalized in SENSITIVE_ALIASES else ("proxy_variable" if normalized in PROXY_ALIASES else None)
            if kind:
                bias_flags.append({"path": f"$.evidence[{eid}].fields", "type": kind, "field": str(field)})
        evidence_date = date.fromisoformat(item["date"])
        in_period = (period_start <= evidence_date <= period_end) if period_confirmed else None
        included_in_coverage = in_period is not False
        if in_period is False:
            unknowns.append({"evidence_id": eid, "type": "evidence_outside_review_period", "impact": "excluded_from_coverage"})
        goal_id = item.get("goal_id")
        if goal_id not in goals:
            unknowns.append({"evidence_id": eid, "type": "unmapped_goal_or_responsibility", "impact": "evidence_coverage"})
        elif included_in_coverage:
            covered[goal_id] += 1
        if item.get("conflict_state") == "open":
            conflicts.append({"type": "open_claim_conflict", "evidence_id": eid})
        rows.append({
            "evidence_id": eid, "goal_id": goal_id, "date": item.get("date"),
            "in_review_period": in_period, "included_in_coverage": included_in_coverage,
            "source_role": item.get("source_role"), "source_ids": item.get("source_ids", []),
            "observable_behavior": item.get("observable_behavior"),
            "impact": item.get("impact"), "conflict_state": item.get("conflict_state", "none")
        })
    uncovered = sorted(goals - set(covered))
    unknowns.extend({"goal_id": goal, "type": "goal_without_evidence", "impact": "manager_review"} for goal in uncovered)
    evidence_ids = {item["evidence_id"] for item in rows if item["included_in_coverage"]}
    evidence_sources = {
        item["evidence_id"]: set(item["source_ids"])
        for item in rows if item["included_in_coverage"]
    }
    claim_rows = []
    for claim in payload.get("claims", []):
        strength = claim.get("strength", "normal")
        sources = claim.get("source_ids", [])
        linked = claim.get("evidence_ids", [])
        role = claim.get("decision_role")
        linked_source_ids = set().union(*(evidence_sources.get(evidence_id, set()) for evidence_id in linked), set())
        valid = bool(sources and linked and set(linked) <= evidence_ids and set(sources) <= linked_source_ids)
        if strength == "strong" and (not valid or not role):
            unknowns.append({"claim_id": claim.get("claim_id"), "type": "strong_claim_missing_role_source_or_evidence", "impact": "manager_review"})
        claim_rows.append({
            "claim_id": claim.get("claim_id"), "text": claim.get("text"), "strength": strength,
            "decision_role": role, "source_ids": list(sources), "evidence_ids": list(linked),
            "supported": valid and (strength != "strong" or bool(role))
        })
    process = payload.get("process", {})
    if not isinstance(process, dict):
        raise ValueError("process must be an object")
    process_required = {"appeal_path", "review_owner", "employee_response_status"}
    process_applicable = intent == "appeal_review" or bool(process)
    process_missing = sorted(
        key for key in process_required
        if process_applicable and not process.get(key)
    )
    if process_applicable and process_missing:
        unknowns.append({"type": "appeal_review_fields_missing", "fields": process_missing, "impact": "can_support_appeal_review"})
    process_gate = {
        "applicable": process_applicable,
        "allowed": not process_missing,
        "missing": process_missing,
        "appeal_path": process.get("appeal_path"),
        "review_owner": process.get("review_owner"),
        "employee_response_status": process.get("employee_response_status")
    }
    derived_metrics = derive_metrics(payload.get("metrics", []), catalog)
    for metric in derived_metrics:
        if not metric["interpretation_allowed"]:
            unknowns.append({
                "metric_id": metric["metric_id"],
                "type": "metric_benchmark_missing",
                "impact": "observation_only"
            })
    decision_gates = build_decision_gates(payload.get("decision_context", {}), catalog)
    blocked_decisions = [
        name for name, gate in decision_gates.items()
        if gate["requested"] and not gate["allowed"]
    ]
    if blocked_decisions:
        unknowns.append({
            "type": "decision_basis_missing",
            "decisions": blocked_decisions,
            "impact": "conditional_recommendation_only"
        })
    status = "ready" if not conflicts and not unknowns and not bias_flags else "degraded"
    return {
        "schema_version": SCHEMA, "status": status, "review_period": period,
        "review_period_boundary": period_boundary,
        "evidence_ledger": rows,
        "coverage": {
            "goal_count": len(goals),
            "covered_goal_count": len(goals) - len(uncovered),
            "evidence_count": len(rows),
            "uncovered_goal_ids": uncovered,
            "provisional_period_scope": not period_confirmed
        },
        "claims": claim_rows, "process_gate": process_gate,
        "derived_metrics": derived_metrics, "decision_gates": decision_gates,
        "conflicts": conflicts, "unknowns": unknowns, "bias_flags": bias_flags,
        "hard_gates": {"mechanical_total_score": "forbidden", "distribution_mechanization": "forbidden", "automated_people_action": "forbidden"},
        "judgment_notice": "Coverage is not a performance score; authorized humans retain rating and employment decisions."
    }


def validate(data: dict[str, Any]) -> None:
    if data.get("schema_version") != SCHEMA:
        raise ValueError("schema_version mismatch")
    if walk_keys(data) & FORBIDDEN_KEYS:
        raise ValueError("forbidden mechanical decision field")
    required = {
        "status", "review_period_boundary", "evidence_ledger", "coverage", "claims", "process_gate",
        "derived_metrics", "decision_gates", "conflicts", "unknowns",
        "bias_flags", "hard_gates", "judgment_notice"
    }
    missing = sorted(required - data.keys())
    if missing:
        raise ValueError(f"missing fields: {missing}")


def collect_source_ids(value: Any) -> list[str]:
    found: set[str] = set()
    if isinstance(value, dict):
        for key, nested in value.items():
            if key == "source_ids" and isinstance(nested, list):
                found.update(str(item) for item in nested)
            else:
                found.update(collect_source_ids(nested))
    elif isinstance(value, list):
        for nested in value:
            found.update(collect_source_ids(nested))
    return sorted(found)


def make_compact(full: dict[str, Any], full_name: str, digest: str) -> dict[str, Any]:
    compact = {
        "schema_version": full["schema_version"], "status": full["status"],
        "counts": {
            "evidence_count": len(full["evidence_ledger"]), "claim_count": len(full["claims"]),
            "conflict_count": len(full["conflicts"]), "unknown_count": len(full["unknowns"]),
            "bias_flag_count": len(full["bias_flags"])
        },
        "coverage": full["coverage"], "review_period_boundary": full["review_period_boundary"],
        "evidence_ledger": full["evidence_ledger"],
        "process_gate": full["process_gate"], "claims": full["claims"],
        "derived_metrics": full["derived_metrics"], "decision_gates": full["decision_gates"],
        "conflicts": full["conflicts"], "unknowns": full["unknowns"], "bias_flags": full["bias_flags"],
        "hard_gates": full["hard_gates"], "judgment_notice": full["judgment_notice"],
        "source_index": collect_source_ids(full),
        "full_artifact": full_name, "full_sha256": digest
    }
    return json.loads(json.dumps(compact, ensure_ascii=False))


def validate_artifacts(full: dict[str, Any], compact: dict[str, Any], full_bytes: bytes, full_name: str | None = None) -> None:
    validate(full)
    expected = make_compact(
        full, full_name or compact.get("full_artifact", ""),
        hashlib.sha256(full_bytes).hexdigest()
    )
    if compact != expected:
        raise ValueError("compact artifact differs from deterministic full reconstruction")


def finalize(draft: dict[str, Any], ledger: dict[str, Any]) -> dict[str, Any]:
    if walk_keys(draft) & FORBIDDEN_KEYS:
        raise ValueError("draft contains mechanical decision field")
    allowed = {item["claim_id"]: item for item in ledger.get("claims", [])}
    selected = draft.get("claim_ids", [])
    if not selected or any(claim_id not in allowed for claim_id in selected):
        raise ValueError("draft contains unknown or empty claim selection")
    source_catalog = validated_source_catalog(ledger.get("source_catalog", []))
    claims = []
    for claim_id in selected:
        item = allowed[claim_id]
        required = {"claim_id", "slot", "final_text", "source_ids", "object_id", "evidence_ids", "decision_role"}
        if not required <= item.keys() or not item["source_ids"] or not item["evidence_ids"] or not item["decision_role"]:
            raise ValueError(f"claim {claim_id} is not source-lockable")
        if str(item["object_id"]) not in item["final_text"]:
            raise ValueError(f"claim {claim_id} text is not locked to object_id")
        if RATING_TERMS.search(item["final_text"]) and item.get("claim_type") != "human_decision":
            raise ValueError("rating language requires a source-locked human_decision claim")
        action = PEOPLE_ACTION_TEXT.search(item["final_text"])
        decision_mode = item.get("decision_mode", "analysis")
        if decision_mode not in DECISION_MODES:
            raise ValueError(f"claim {claim_id} has unsupported decision_mode")
        if action:
            nearby = item["final_text"][max(0, action.start() - 24):action.end() + 24]
            if decision_mode == "policy_guardrail":
                if not NEGATIVE_GUARDRAIL.search(nearby):
                    raise ValueError("policy_guardrail people action must be explicitly negated")
            elif decision_mode == "conditional_recommendation":
                if not CONDITIONAL_DECISION.search(nearby) or DIRECT_EXECUTION.search(nearby):
                    raise ValueError("conditional people action requires an explicit human decision condition")
            elif decision_mode == "human_decision_record":
                if item.get("claim_type") != "human_decision" or not sources_verified_as(
                    [str(source_id) for source_id in item["source_ids"]],
                    source_catalog,
                    {"authorized_decision_record"},
                ):
                    raise ValueError("human decision record requires a verified authorized decision source")
            else:
                raise ValueError("finalizer cannot emit an unqualified people action")
        output_keys = (
            "claim_id", "slot", "final_text", "source_ids", "object_id",
            "evidence_ids", "decision_role"
        )
        output_claim = {key: item[key] for key in output_keys}
        if action:
            output_claim["decision_mode"] = decision_mode
        if "claim_type" in item:
            output_claim["claim_type"] = item["claim_type"]
        claims.append(output_claim)
    slots: dict[str, list[str]] = {}
    for item in claims:
        slots.setdefault(item["slot"], []).append(item["final_text"])
    return {
        "body": "\n".join(item["final_text"] for item in claims), "slots": slots, "claims": claims,
        "finalizer": {"source_locked": True, "added_claims": 0, "rating_generated": False, "body_reconstructed_from_ledger": True, "all_slots_reconstructed_from_ledger": True}
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("compute")
    c.add_argument("--input", required=True); c.add_argument("--full-out", required=True); c.add_argument("--compact-out", required=True)
    p = sub.add_parser("plan"); p.add_argument("--input", required=True); p.add_argument("--output", required=True)
    v = sub.add_parser("validate"); v.add_argument("--input", required=True); v.add_argument("--compact")
    f = sub.add_parser("finalize")
    f.add_argument("--input", required=True); f.add_argument("--claims", required=True); f.add_argument("--output", required=True)
    args = parser.parse_args()
    if args.command == "compute":
        full = compute(json.loads(Path(args.input).read_text(encoding="utf-8"))); validate(full); dump(args.full_out, full)
        full_bytes = Path(args.full_out).read_bytes()
        digest = hashlib.sha256(full_bytes).hexdigest()
        compact = make_compact(full, Path(args.full_out).name, digest)
        dump(args.compact_out, compact)
        validate_artifacts(full, compact, full_bytes, Path(args.full_out).name)
    elif args.command == "plan":
        dump(args.output, plan(json.loads(Path(args.input).read_text(encoding="utf-8"))))
    elif args.command == "validate":
        full_path = Path(args.input)
        full = json.loads(full_path.read_text(encoding="utf-8"))
        if args.compact:
            validate_artifacts(full, json.loads(Path(args.compact).read_text(encoding="utf-8")), full_path.read_bytes(), full_path.name)
        else:
            validate(full)
    else:
        draft = json.loads(Path(args.input).read_text(encoding="utf-8"))
        ledger = json.loads(Path(args.claims).read_text(encoding="utf-8"))
        dump(args.output, finalize(draft, ledger))


if __name__ == "__main__":
    main()
