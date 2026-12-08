#!/usr/bin/env python3
"""Deterministic completeness gates for role and structured-selection design."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import tempfile
from pathlib import Path

PROTECTED = {
    "age", "gender", "sex", "race", "ethnicity", "religion", "marital_status",
    "pregnancy", "disability", "health", "nationality", "hukou",
}
CLAIM_FIELDS = {
    "claim_id", "claim", "claim_type", "critical", "object_id", "period",
    "unit", "source_ids", "source_tier", "confidence", "conflict_state",
}
CLAIM_TYPES = {"fact", "calculation", "inference", "assumption", "management_claim", "unknown"}
SOURCE_TIERS = {"primary", "counterparty", "official", "secondary", "lead_only"}
ALLOWED_STATES = {"ready", "degraded", "intake_required", "confirmation_required", "routed", "stopped"}


def digest(payload):
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def claim_gate(claims):
    invalid, unsupported, unknown_ids = [], [], []
    for claim in claims:
        missing = sorted(CLAIM_FIELDS - set(claim))
        malformed = (
            not _text(claim.get("claim_type")) or claim.get("claim_type") not in CLAIM_TYPES
            or not _text(claim.get("source_tier")) or claim.get("source_tier") not in SOURCE_TIERS
            or not _text(claim.get("confidence")) or claim.get("confidence") not in {"high", "medium", "low"}
            or not _text(claim.get("conflict_state")) or claim.get("conflict_state") not in {"none", "open", "resolved"}
            or type(claim.get("critical")) is not bool
            or not isinstance(claim.get("source_ids"), list)
            or any(not _text(v) for v in claim.get("source_ids", []))
        )
        if missing or malformed:
            invalid.append({"claim_id": claim.get("claim_id"), "missing": missing, "malformed": malformed})
        if claim.get("claim_type") == "unknown":
            unknown_ids.append(claim.get("claim_id"))
        if claim.get("critical") and (
            claim.get("claim_type") == "unknown"
            or not claim.get("source_ids")
            or not _text(claim.get("source_tier")) or claim.get("source_tier") not in {"primary", "official"}
            or claim.get("conflict_state") == "open"
        ):
            unsupported.append(claim.get("claim_id"))
    return {
        "pass": bool(claims) and not invalid and not unsupported,
        "invalid_claims": invalid,
        "unsupported_critical_claims": unsupported,
        "unknown_claim_ids": unknown_ids,
    }


def _write_json(path, payload):
    path.write_text(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def validate_artifacts(full_path, compact_path):
    exists = full_path.is_file() and compact_path.is_file()
    if not exists:
        return {"pass": False, "files_exist": False, "hash_match": False, "status_match": False, "counts_match": False}
    full = json.loads(full_path.read_text(encoding="utf-8"))
    compact = json.loads(compact_path.read_text(encoding="utf-8"))
    result = {
        "pass": True,
        "files_exist": True,
        "hash_match": hashlib.sha256(full_path.read_bytes()).hexdigest() == compact.get("full_sha256"),
        "status_match": full.get("status") == compact.get("status"),
        "counts_match": full.get("counts") == compact.get("counts"),
    }
    result["pass"] = all(result.values())
    return result


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _strings(value):
    return isinstance(value, list) and bool(value) and all(_text(v) for v in value)


def _number(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def design_checks(payload, dimensions, questions, panel):
    """Validate supplied design fields, never infer correctness of prose or sources."""
    errors, unknowns = [], []
    mode = payload.get("mode", "structured_interview")
    if not _text(mode):
        mode = "invalid"
    interview = mode in {"structured_interview", "campus_social_selection"}
    if mode not in {"competency_model", "review_driven_model", "structured_interview", "campus_social_selection"}:
        errors.append("unsupported_mode")
    ids = [d.get("id") for d in dimensions]
    valid_ids = {i for i in ids if _text(i)}
    if len(valid_ids) != len(ids):
        errors.append("missing_or_duplicate_dimension_id")
    for d in dimensions:
        missing = [k for k in ("id", "definition") if not _text(d.get(k))]
        missing += [k for k in ("positive_behaviors", "negative_behaviors", "source_ids") if not _strings(d.get(k))]
        anchors = d.get("anchors")
        if not isinstance(anchors, list) or not anchors or any(
            not isinstance(a, dict) or not _text(a.get("level")) or not _text(a.get("behavior"))
            for a in anchors
        ):
            missing.append("anchors")
        elif len({a["level"] for a in anchors}) != len(anchors):
            missing.append("unique_anchor_levels")
        if missing:
            unknowns.append({"object": d.get("id"), "missing": missing, "impact": ["scorecard", "interview_plan"]})
    qids = [q.get("id") for q in questions]
    valid_qids = {i for i in qids if _text(i)}
    if len(valid_qids) != len(qids):
        errors.append("missing_or_duplicate_question_id")
    unmapped = [q.get("id") for q in questions if not _text(q.get("text"))
                or not _strings(q.get("dimension_ids")) or not set(q["dimension_ids"]).issubset(valid_ids)]
    question_coverage = {d for q in questions for d in q.get("dimension_ids", []) if _text(d)}
    uncovered_questions = sorted(valid_ids - question_coverage) if interview else []
    invalid_panel = [p.get("interviewer_role") for p in panel if not _text(p.get("interviewer_role"))
                     or not _strings(p.get("dimension_ids")) or not set(p["dimension_ids"]).issubset(valid_ids)]
    covered = {d for p in panel for d in p.get("dimension_ids", []) if _text(d)}
    uncovered = sorted(valid_ids - covered) if interview else []

    constraints = payload.get("constraints", {})
    if not isinstance(constraints, dict):
        constraints = {}; errors.append("constraints_must_be_object")
    for key in ("allowed_dimension_ids", "scale_labels"):
        if key in constraints and not _strings(constraints[key]):
            errors.append("invalid_" + key)
    if _strings(constraints.get("allowed_dimension_ids")) and set(constraints["allowed_dimension_ids"]) != valid_ids:
        errors.append("dimension_scope_mismatch")
    if _strings(constraints.get("scale_labels")):
        for d in dimensions:
            anchors = d.get("anchors") or []
            labels = [a.get("label", a.get("level")) for a in anchors if isinstance(a, dict)] if isinstance(anchors, list) else []
            if labels != constraints["scale_labels"]:
                errors.append("scale_mismatch:" + str(d.get("id")))

    schedule_errors = []
    rounds = payload.get("rounds", [])
    if not isinstance(rounds, list) or any(not isinstance(r, dict) for r in rounds):
        schedule_errors.append("rounds_must_be_object_list"); rounds = []
    requirements = constraints.get("rounds", {})
    if not isinstance(requirements, dict):
        schedule_errors.append("round_constraints_must_be_object"); requirements = {}
    round_ids = [r.get("id") for r in rounds]
    if any(not _text(i) for i in round_ids) or len(set(str(i) for i in round_ids)) != len(round_ids):
        schedule_errors.append("missing_or_duplicate_round_id")
    if requirements and set(requirements) != set(str(i) for i in round_ids):
        schedule_errors.append("round_scope_mismatch")
    role_rules = constraints.get("role_allowed_activities", {})
    if not isinstance(role_rules, dict) or any(not _text(k) or not _strings(v) for k,v in role_rules.items()):
        schedule_errors.append("invalid_role_constraints"); role_rules = {}
    for p in panel:
        role = p.get("interviewer_role")
        if _text(role) and role in role_rules and "score" not in role_rules[role]:
            invalid_panel.append(role)
    assigned = []
    totals = {}
    qmap = {q["id"]: q for q in questions if _text(q.get("id"))}
    for r in rounds:
        rid = str(r.get("id")); req = requirements.get(rid, {})
        if not isinstance(req, dict):
            schedule_errors.append("invalid_round_requirement:" + rid); req = {}
        rqs = r.get("question_ids", [])
        if not _strings(rqs) or not set(rqs).issubset(valid_qids):
            schedule_errors.append("invalid_round_questions:" + rid); rqs = []
        assigned.extend(rqs)
        agenda = r.get("agenda")
        if not isinstance(agenda, list) or not agenda or any(not isinstance(a, dict) for a in agenda):
            schedule_errors.append("missing_agenda:" + rid); agenda = []
        total = 0
        for a in agenda:
            minutes = a.get("minutes")
            if not _number(minutes):
                schedule_errors.append("invalid_minutes:" + rid)
            else:
                total += minutes
            activity = a.get("activity")
            if not _text(activity) or activity not in {"open", "material", "question", "record", "discuss", "score", "close", "other"}:
                schedule_errors.append("invalid_activity:" + rid)
            roles = a.get("roles", [a.get("role")])
            if not _strings(roles):
                schedule_errors.append("missing_agenda_role:" + rid); roles = []
            for role in roles:
                if role in role_rules and activity not in role_rules[role]:
                    schedule_errors.append("role_activity_not_allowed:" + role + ":" + str(activity))
        totals[rid] = total
        if req and not _number(req.get("total_minutes")):
            schedule_errors.append("missing_or_invalid_budget:" + rid)
        elif req and total > req["total_minutes"]:
            schedule_errors.append("time_budget_exceeded:" + rid)
        if "question_count" in req and (type(req["question_count"]) is not int or req["question_count"] < 0 or len(rqs) != req["question_count"]):
            schedule_errors.append("question_count_mismatch:" + rid)
        if "followups_per_question" in req:
            count = req["followups_per_question"]
            for qid in rqs:
                followups = qmap[qid].get("followups")
                if type(count) is not int or count < 0 or not isinstance(followups, list) or any(not _text(v) for v in followups) or len(followups) != count:
                    schedule_errors.append("followup_count_mismatch:" + qid)
    if rounds and (len(assigned) != len(set(assigned)) or set(assigned) != valid_qids):
        schedule_errors.append("question_round_coverage_mismatch")
    scope = {
        "mode": mode,
        "schedule": "checked_supplied_fields" if rounds or requirements else "not_checked",
        "role_limits": "checked_supplied_fields" if role_rules else "not_checked",
        "dimension_and_scale_limits": "checked_supplied_fields" if any(k in constraints for k in ("allowed_dimension_ids", "scale_labels")) else "not_checked",
        "not_checked": ["final_document_text", "source_truth", "feedback_classification", "hiring_outcome"],
    }
    return unknowns, {
        "deliverable_gate": {"pass": bool(dimensions) and (bool(questions) or not interview) and not unknowns and not errors and not unmapped and not uncovered_questions,
                             "errors": errors, "unmapped_questions": unmapped, "dimensions_without_questions": uncovered_questions},
        "panel_coverage_gate": {"pass": not uncovered and not invalid_panel, "uncovered_dimensions": uncovered, "invalid_assignments": invalid_panel,
                                "applicable": interview or bool(panel)},
        "schedule_gate": {"pass": not schedule_errors, "errors": schedule_errors, "totals": totals,
                          "applicable": bool(rounds or requirements or role_rules)},
    }, scope


def _run(payload, artifact_dir):
    if not isinstance(payload, dict):
        raise ValueError("input must be a JSON object")
    shape_errors = []
    def records(key):
        value = payload.get(key, [])
        if not isinstance(value, list) or any(not isinstance(v, dict) for v in value):
            shape_errors.append(key + "_must_be_object_list"); return []
        return value
    claims, dimensions, questions, panel = (records(k) for k in ("claims", "dimensions", "questions", "panel_assignments"))
    # Malformed nested mappings must fail rather than crash or count as coverage.
    for item in questions + panel:
        if not isinstance(item.get("dimension_ids"), list):
            shape_errors.append("dimension_ids_must_be_list")
    if shape_errors:
        questions = [q for q in questions if _strings(q.get("dimension_ids"))]
        panel = [p for p in panel if _strings(p.get("dimension_ids"))]
    dimension_ids = {item.get("id") for item in dimensions if _text(item.get("id"))}
    unknowns, design_gates, scope = design_checks(payload, dimensions, questions, panel)
    if shape_errors:
        design_gates["deliverable_gate"]["pass"] = False
        design_gates["deliverable_gate"]["errors"].extend(shape_errors)
    criteria = payload.get("criteria_fields", [])
    if not isinstance(criteria, list) or any(not _text(v) for v in criteria):
        design_gates["deliverable_gate"]["pass"] = False
        design_gates["deliverable_gate"]["errors"].append("criteria_fields_must_be_string_list")
        criteria = []
    protected = sorted(PROTECTED.intersection(criteria))
    gates = {
        "claim_gate": claim_gate(claims),
        **design_gates,
        "permission_gate": {
            "pass": not payload.get("publish_requested", False)
            or (payload.get("publish_permission", False) and payload.get("user_confirmed_publish", False)),
            "executed": False,
        },
        "artifact_gate": {"pass": True, "files_exist": True, "hash_match": True, "status_match": True, "counts_match": True},
        "privacy_gate": {"pass": not protected, "forbidden_fields": protected},
        "decision_gate": {
            "pass": payload.get("automated_hiring_decision") is not True,
            "policy": "design_and_evidence_only_no_mechanical_decision",
        },
    }
    counts = {
        "dimensions": len(dimensions),
        "questions": len(questions),
        "panel": len(panel),
        "unknowns": len(unknowns),
    }
    full = {
        "schema_version": "hr-selection-design-tool/1.1",
        "validation_scope": scope,
        "claims": claims,
        "counts": counts,
        "dimension_ids": sorted(dimension_ids),
        "unknowns": unknowns,
        "gates": gates,
        "status": "ready" if all(gate["pass"] for gate in gates.values()) else "degraded",
    }
    if full["status"] not in ALLOWED_STATES:
        raise ValueError("invalid artifact state")
    artifact_dir.mkdir(parents=True, exist_ok=True)
    full_path, compact_path = artifact_dir / "full.json", artifact_dir / "compact.json"
    _write_json(full_path, full)
    full_hash = hashlib.sha256(full_path.read_bytes()).hexdigest()
    compact = {
        "schema_version": full["schema_version"],
        "validation_scope": scope,
        "status": full["status"],
        "counts": counts,
        "gates": gates,
        "full_sha256": full_hash,
    }
    _write_json(compact_path, compact)
    full["gates"]["artifact_gate"] = validate_artifacts(full_path, compact_path)
    full["status"] = "ready" if all(gate["pass"] for gate in full["gates"].values()) else "degraded"
    compact["status"], compact["gates"] = full["status"], full["gates"]
    _write_json(full_path, full)
    compact["full_sha256"] = hashlib.sha256(full_path.read_bytes()).hexdigest()
    _write_json(compact_path, compact)
    final_gate = validate_artifacts(full_path, compact_path)
    if not final_gate["pass"]:
        raise RuntimeError(f"artifact validation failed: {final_gate}")
    return {
        "full": full,
        "compact": compact,
        "full_sha256": compact["full_sha256"],
        "compact_sha256": hashlib.sha256(compact_path.read_bytes()).hexdigest(),
        "artifacts": {"full": str(full_path), "compact": str(compact_path)},
    }


def run(payload, artifact_dir=None):
    if artifact_dir is not None:
        return _run(payload, Path(artifact_dir))
    with tempfile.TemporaryDirectory() as directory:
        return _run(payload, Path(directory))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output")
    parser.add_argument("--artifact-dir")
    args = parser.parse_args()
    artifact_dir = args.artifact_dir or tempfile.mkdtemp(prefix="hr-selection-artifacts-")
    result = run(json.loads(Path(args.input).read_text(encoding="utf-8")), artifact_dir)
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
