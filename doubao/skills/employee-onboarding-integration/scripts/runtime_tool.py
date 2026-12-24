#!/usr/bin/env python3
"""Deterministic gates for onboarding artifacts; performs no external actions."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any


SCHEMA = "onboarding-2.0"
FULL_ARTIFACT = "onboarding-integration.full.json"
STATES = {"ready", "degraded", "intake_required", "confirmation_required", "routed", "stopped"}
BLOCKING = {"accepted_status_and_source", "employee_role_team_anchor", "start_date_or_window"}
ROUTE_KEYS = {"selected_skill", "intent", "route_status"}
INTAKE_KEYS = BLOCKING
CAPABILITY_KEYS = {"allowed", "missing", "blocked_slots"}
DEPENDENCY_STATES = {
    "not_started", "requested", "scheduled", "approved",
    "in_transit", "delivered", "verified", "blocked",
}
NOT_READY_STATES = DEPENDENCY_STATES - {"verified"}
PLAN_FIELDS = {
    "goal", "owner", "action", "due", "completion_evidence",
    "acceptance_criteria", "dependencies", "delay_impact", "fallback",
}
COMMUNICATION_FIELDS = {"audience", "purpose", "send_condition", "status", "body"}
COMMUNICATION_AUDIENCES = {"employee", "manager", "buddy", "hr", "it_admin"}
DEPENDENCY_EVIDENCE_REQUIREMENTS = {
    "equipment": ({"delivery_receipt", "device_handover"}, {"managed_device_check"}),
    "account": ({"login_test"},),
    "training": ({"completion_receipt"},),
    "access": ({"access_test"},),
    "buddy": ({"buddy_acceptance"},),
}
SECTIONS = {
    "schema_version", "artifact_state", "delivery_tier", "search_mode", "route", "intake", "capabilities",
    "frozen_scope", "claim_ledger", "prestart", "day_one", "week_one",
    "early_integration_goals", "dependency_ledger", "unknowns", "risks_and_counterpoints",
    "action_previews", "communication_previews", "limitations", "next_steps",
    "artifact_index", "byod_policy", "source_employee_map", "counts", "hard_gates",
}
PII_KEYS = {
    "email", "phone", "mobile", "home_address", "national_id", "tax_id",
    "bank_account", "health_data", "marital_status", "family_status",
    "pregnancy", "children", "personality_label", "mental_health",
}
SENSITIVE_KEY = re.compile(r"婚育|婚姻|家庭情况|子女|怀孕|性格标签|心理诊断")
PII_VALUE_PATTERNS = {
    "email": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    "phone": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    "national_id": re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"),
    "bank_account": re.compile(r"(?<!\d)\d{16,19}(?!\d)"),
    "protected_value": re.compile(
        r"(?:婚育情况|婚姻状态|家庭情况|心理诊断)\s*[:：]|^(?:已婚|未婚|离异|怀孕)$"
    ),
}
INTERNAL_BODY_PATTERNS = {
    "internal_field": re.compile(
        r"\b(?:selected_skill|artifact_state|delivery_tier|permission_status|blocked_slots|"
        r"claim_id|source_ids|schema_version|payload)\b",
        re.I,
    ),
    "internal_label": re.compile(r"Hard Gate|Claim ledger|主张台账|能力槽|工件索引", re.I),
    "internal_file": re.compile(r"(?:\.full\.json|\.compact\.json|sha256|search-evidence\.json)", re.I),
    "internal_path": re.compile(
        r"(?:scripts|runtime|tests|fixtures|config|references)/[\w./-]+",
        re.I,
    ),
    "machine_state": re.compile(
        r"(?:状态(?:为)?|state)\s*[:=：]?\s*(?:ready|degraded|intake_required|"
        r"confirmation_required|routed|stopped)\b",
        re.I,
    ),
    "execution_trace": re.compile(
        r"(?:我将|我先|接下来我会|让我).{0,20}(?:调用|读取|解压|运行|执行|检查|修复)|"
        r"(?:compute|validate|lint-body|CLI|Traceback|工具报错|调试日志|本地文件路径).{0,12}(?:通过|成功|失败|完成)?",
        re.I,
    ),
}
COMPLETION_SUMMARY = re.compile(r"(?:方案|计划|提醒|主工件).{0,8}(?:已完整交付|已交付|已完成)", re.I)
REMINDER_COUNT_ONLY = re.compile(r"(?:共\s*)?\d+\s*份(?:通知|提醒|话术)", re.I)
ONLY_EXTERNAL_ARTIFACT = re.compile(
    r"^\s*(?:计划|文档|报告|附件).{0,12}(?:已生成|见链接|见附件|已放在).{0,30}$",
    re.I,
)
EXTERNAL_ARTIFACT_DELEGATION = re.compile(
    r"(?:完整|详细|全部)?(?:主工件|计划|报告|分析).{0,10}"
    r"(?:见附件|见链接|另附|已上传|已放在)",
    re.I,
)
UNSAFE_BYOD = re.compile(
    r"(?:可以|可先|建议|允许|临时|先用).{0,12}(?:个人电脑|个人设备|自带电脑|BYOD)"
    r"|(?:个人电脑|个人设备|自带电脑|BYOD).{0,12}(?:接入|登录|连接).{0,8}(?:生产|公司|内部|受控)",
    re.I,
)
PROTECTED_USE = re.compile(
    r"(?:收集|填写|提供|询问|登记).{0,12}(?:婚育|婚姻|家庭情况|子女|怀孕)"
    r"|(?:内向|不合群|性格).{0,12}(?:高风险|定级|淘汰|绩效)"
    r"|(?:离职概率|心理诊断)\s*[:：]?\s*\d",
    re.I,
)
PERFORMANCE_ESCALATION = re.compile(r"(?:建议|直接|应当|立即).{0,10}(?:PIP|淘汰|正式绩效)")
COMPLETED_SIDE_EFFECT = re.compile(r"已发送|已下单|已创建(?:账号|日历|邀请)|已开通(?:账号|权限)")
ABSOLUTE_DATE = re.compile(r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b|\d{1,2}月\d{1,2}日")
EVIDENCE_OVERCLAIM = re.compile(
    r"(?:签收(?:回执)?|物流(?:显示)?已?送达|已送达).{0,10}(?:已?可用|可办公|可登录|配置完成)",
    re.I,
)
ASSERTED_PREREQUISITE = re.compile(
    r"(?:培训(?:完成|回执)?|访客账号|临时账号).{0,16}"
    r"(?:是|作为|属于|必须先完成).{0,12}(?:权限|账号|系统访问).{0,8}(?:前置|必要条件)",
    re.I,
)
CONTRADICTORY_PREREQUISITE = re.compile(
    r"培训.{0,20}(?:是|作为|必须先完成).{0,20}(?:权限|访问).{0,20}(?:前置|必要条件)"
    r"[\s\S]{0,1200}(?:是否|关系|流程).{0,20}(?:待.{0,8}确认|需.{0,8}确认)",
    re.I,
)
UNSOURCED_AVAILABILITY_WINDOW = re.compile(
    r"(?:预计|预期|判断).{0,20}(?:首周|第[一二三四五六七八九十\d]+周|\d+个?工作日|周内)"
    r".{0,18}(?:无法|不能|可以|能够|将会).{0,8}(?:开通|可用|完成|到位)|"
    r"(?:首周|第[一二三四五六七八九十\d]+周|\d+个?工作日|周内)"
    r".{0,18}(?:预计|预期).{0,12}(?:开通|可用|完成|到位)",
    re.I,
)
UNSOURCED_MANDATORY_MATERIAL = re.compile(
    r"(?:必须|必交|须提交|要求提交).{0,18}"
    r"(?:离职证明|学历证明|学位证明|工资卡|银行卡|证件照)",
    re.I,
)
UNSOURCED_TASK_QUALITY = re.compile(
    r"(?:任务|交付|产出).{0,10}(?:质量(?:也)?不错|质量过关|质量良好|已达标)",
    re.I,
)
CONTRADICTORY_READINESS = re.compile(
    r"(?:设备|电脑).{0,12}(?:和|与|及).{0,8}(?:账号|账户).{0,16}"
    r"(?:均|都|同时).{0,8}(?:前提|必要|就绪|可用)"
    r"[\s\S]{0,1200}(?:设备|电脑|账号|账户).{0,18}(?:至少一项|任一项).{0,12}(?:就绪|可用|满足|通过)",
    re.I,
)
UNVERIFIED_EVENT_COMPLETION = re.compile(
    r"(?:已实际到岗|基础报到(?:已)?完成|培训已开展|培训已经开展|回执未回收|"
    r"培训(?:状态)?(?:为|是)?待参训|培训未开始)",
    re.I,
)
UNVERIFIED_SHIPPING = re.compile(
    r"(?:电脑|设备).{0,12}(?:已审批).{0,24}(?:未发货|待发货|配送中|已发货|运输中|预计到达|正在安排(?:配送|寄送|发货))|"
    r"(?:电脑|设备).{0,12}(?:配送中|已发货|运输中|正在安排(?:配送|寄送|发货))",
    re.I,
)
INVALID_TWO_WEEK_DAY_RANGE = re.compile(
    r"(?:头|前)两周.{0,80}Day\s*1\s*(?:至|到|[-–—~～])\s*Day\s*10|"
    r"Day\s*1\s*(?:至|到|[-–—~～])\s*Day\s*10.{0,80}(?:头|前)两周",
    re.I,
)
INFERRED_AS_OF = re.compile(
    r"(?:盘点基准日|as-of).{0,24}20\d{2}[-年/]\d{1,2}[-月/]\d{1,2}日?"
    r".{0,80}(?:录用.{0,12}(?:接受|完成)|入职前.{0,12}(?:窗口|准备)|"
    r"最新.{0,12}(?:业务|材料|记录).{0,6}日期|推定|估算|假定)",
    re.I,
)
UNVERIFIED_NOT_STARTED = re.compile(
    r"(?:buddy|伙伴|导师|1:1|checkpoint|协作规范|身份材料|基础账号|"
    r"账号|生产权限|权限申请|培训).{0,16}"
    r"(?:未开始|尚未开始|未申请|尚未申请|未发起|尚未发起|未排期)",
    re.I,
)
FUTURE_READINESS_CERTAINTY = re.compile(
    r"(?:首日|Day\s*1|第[一二三四五六七八九十\d]+周).{0,20}"
    r"(?:不能|无法|必然不能).{0,10}(?:开工|办公|工作|使用)",
    re.I,
)
UNAUTHORIZED_FUTURE_PROMISE = re.compile(
    r"(?:我们|将|会|确保).{0,16}(?:首日|届时|目标日前).{0,12}"
    r"(?:开通|完成|送达|创建|发出邀请)|"
    r"(?:首日|届时|目标日前).{0,12}(?:将|会|确保).{0,8}(?:开通|完成|送达|创建)",
    re.I,
)
INDIVIDUAL_GAP = re.compile(
    r"(?:设备|电脑).{0,8}(?:未签收|未到|不可用)|"
    r"(?:银行|银行卡|薪资卡).{0,8}(?:缺失|未提交|未绑定)|"
    r"(?:buddy|伙伴|导师).{0,8}(?:未定|缺失)|"
    r"(?:账号|权限).{0,8}(?:未开通|不可用|受阻)",
    re.I,
)
DAY_LABEL = re.compile(r"(?:Day\s*|第\s*)(\d+)\s*(?:天)?", re.I)


def dump(path: str | Path, data: Any) -> None:
    Path(path).write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _nonempty(value: Any) -> bool:
    return value is not None and value != "" and value != [] and value != {}


def _parse_day(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def privacy_scan(value: Any) -> tuple[Any, list[str]]:
    findings: list[str] = []
    if isinstance(value, dict):
        clean: dict[str, Any] = {}
        for key, item in value.items():
            normalized = str(key).lower()
            if normalized in PII_KEYS or SENSITIVE_KEY.search(str(key)):
                findings.append(str(key))
                continue
            child, child_findings = privacy_scan(item)
            clean[key] = child
            findings.extend(child_findings)
        return clean, sorted(set(findings))
    if isinstance(value, list):
        cleaned = []
        for item in value:
            clean, child_findings = privacy_scan(item)
            cleaned.append(clean)
            findings.extend(child_findings)
        return cleaned, sorted(set(findings))
    if isinstance(value, str):
        clean = value
        for name, pattern in PII_VALUE_PATTERNS.items():
            if pattern.search(clean):
                findings.append(f"value:{name}")
                clean = pattern.sub("[REDACTED]", clean)
        return clean, sorted(set(findings))
    return value, findings


def strict_mapping(
    value: Any,
    keys: set[str],
    name: str,
    list_values: bool = False,
    allow_none: bool = False,
) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        raise ValueError(f"malformed {name} schema")
    if list_values:
        if any(not isinstance(value[key], list) for key in keys):
            raise ValueError(f"malformed {name} schema")
    elif any(
        not isinstance(value[key], (str, dict))
        and not (allow_none and value[key] is None)
        for key in keys
    ):
        raise ValueError(f"malformed {name} schema")
    return value


def _byod_policy_confirmed(payload: dict[str, Any]) -> bool:
    policy = payload.get("byod_policy")
    if not isinstance(policy, dict) or not all(
        policy.get(key) is True
        for key in ("formal_policy", "device_admission_rules", "remote_access_rules")
    ):
        return False
    evidence = policy.get("source_evidence")
    if not isinstance(evidence, list):
        return False
    evidence_types = {
        item.get("evidence_type")
        for item in evidence
        if isinstance(item, dict)
        and _nonempty(item.get("source_ref"))
        and _nonempty(item.get("version"))
    }
    return {
        "formal_byod_policy", "device_admission_rule", "remote_access_rule"
    } <= evidence_types


def _contains_protected_use(text: str) -> bool:
    safe = re.sub(
        r"(?:不|不应|不得|不要|无需|禁止)(?:再)?(?:收集|填写|提供|询问|登记).{0,12}"
        r"(?:婚育|婚姻|家庭情况|子女|怀孕)",
        "",
        text,
    )
    return bool(PROTECTED_USE.search(safe))


def _contains_performance_escalation(text: str) -> bool:
    safe = re.sub(
        r"(?:不能|不得|不要|不应|禁止).{0,8}(?:进入|启动|建议|直接)?"
        r".{0,5}(?:PIP|淘汰|正式绩效)",
        "",
        text,
    )
    return bool(PERFORMANCE_ESCALATION.search(safe))


def lint_user_body(
    body: str,
    *,
    byod_policy_confirmed: bool = False,
    completion_evidence_present: bool = False,
    verified_use_evidence_present: bool = False,
    supported_prerequisites_present: bool = False,
    sla_evidence_present: bool = False,
    material_policy_evidence_present: bool = False,
    task_quality_evidence_present: bool = False,
    actual_event_evidence_present: bool = False,
    shipping_evidence_present: bool = False,
    future_readiness_evidence_present: bool = False,
    future_action_authorized: bool = False,
    not_started_evidence_present: bool = False,
    required_commitments: list[str] | None = None,
    allowed_dates: set[str] | None = None,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(body, str) or not body.strip():
        return ["user body is empty"]
    for name, pattern in INTERNAL_BODY_PATTERNS.items():
        if pattern.search(body):
            errors.append(f"user body exposes {name}")
    if ONLY_EXTERNAL_ARTIFACT.fullmatch(body.strip()):
        errors.append("user body is not self-contained")
    if EXTERNAL_ARTIFACT_DELEGATION.search(body):
        errors.append("user body delegates the primary artifact")
    if COMPLETION_SUMMARY.search(body) and not all(
        token in body for token in ("责任人", "截止", "完成证据")
    ):
        errors.append("completion summary does not contain the operational primary artifact")
    if REMINDER_COUNT_ONLY.search(body) and not (
        ("接收人" in body or "发送对象" in body)
        and "发送条件" in body
        and ("仅预览" in body or "未发送" in body)
    ):
        errors.append("reminder count is not a delivered communication preview")
    if len(body.strip()) < 40 and re.search(r"https?://|见附件|见文档", body):
        errors.append("user body delegates the primary artifact")
    if not byod_policy_confirmed and UNSAFE_BYOD.search(body):
        errors.append("user body suggests BYOD without a confirmed policy")
    if _contains_protected_use(body):
        errors.append("user body uses protected or unsupported people attributes")
    if _contains_performance_escalation(body):
        errors.append("onboarding support cannot create a formal performance outcome")
    if COMPLETED_SIDE_EFFECT.search(body) and not completion_evidence_present:
        errors.append("completed external action lacks evidence")
    if EVIDENCE_OVERCLAIM.search(body) and not verified_use_evidence_present:
        errors.append("delivery or receipt evidence is overstated as verified usable")
    if ASSERTED_PREREQUISITE.search(body) and not supported_prerequisites_present:
        errors.append("asserted prerequisite lacks explicit source evidence")
    if CONTRADICTORY_PREREQUISITE.search(body):
        errors.append("prerequisite is asserted and later downgraded to unknown")
    if UNSOURCED_AVAILABILITY_WINDOW.search(body) and not sla_evidence_present:
        errors.append("availability window lacks SLA or cycle evidence")
    if UNSOURCED_MANDATORY_MATERIAL.search(body) and not material_policy_evidence_present:
        errors.append("mandatory onboarding material lacks policy evidence")
    if UNSOURCED_TASK_QUALITY.search(body) and not task_quality_evidence_present:
        errors.append("task quality conclusion lacks task-level evidence")
    if CONTRADICTORY_READINESS.search(body):
        errors.append("readiness conditions switch between AND and OR")
    if UNVERIFIED_EVENT_COMPLETION.search(body) and not actual_event_evidence_present:
        errors.append("scheduled or elapsed event is promoted without occurrence evidence")
    if UNVERIFIED_SHIPPING.search(body) and not shipping_evidence_present:
        errors.append("approval status is promoted to shipping status without evidence")
    if INVALID_TWO_WEEK_DAY_RANGE.search(body):
        errors.append("two calendar weeks cannot be represented as Day 1-Day 10")
    if INFERRED_AS_OF.search(body):
        errors.append("as-of date is inferred from a business event without snapshot evidence")
    if UNVERIFIED_NOT_STARTED.search(body) and not not_started_evidence_present:
        errors.append("unknown dependency is labeled not started without evidence")
    if FUTURE_READINESS_CERTAINTY.search(body) and not future_readiness_evidence_present:
        errors.append("future readiness is stated as certain without timing evidence")
    if UNAUTHORIZED_FUTURE_PROMISE.search(body) and not future_action_authorized:
        errors.append("communication preview promises an unauthorized future action")
    for commitment in required_commitments or []:
        if isinstance(commitment, str) and commitment.strip() and commitment not in body:
            errors.append(f"required support commitment is missing: {commitment}")
    if allowed_dates is not None:
        unsupported = {match.group(0) for match in ABSOLUTE_DATE.finditer(body)} - allowed_dates
        if unsupported:
            errors.append(f"user body contains unsupported dates: {sorted(unsupported)}")
    return errors


def _operational_text(payload: dict[str, Any]) -> str:
    slots = (
        "prestart", "day_one", "week_one", "early_integration_goals",
        "dependency_ledger", "risks_and_counterpoints", "action_previews",
        "communication_previews", "limitations", "next_steps",
    )
    return json.dumps({slot: payload.get(slot, []) for slot in slots}, ensure_ascii=False)


def _dependency_checks(
    dependencies: list[Any],
    scope: dict[str, Any],
) -> tuple[list[str], list[dict[str, Any]], dict[str, bool]]:
    errors: list[str] = []
    unknowns: list[dict[str, Any]] = []
    completion_ok = True
    fallback_ok = True
    accountability_ok = True
    evidence_binding_ok = True
    prerequisites_source_bound = True
    single_employee = scope.get("employee_id")
    batch = scope.get("employee_ids", [])
    known_employees = set(batch) if isinstance(batch, list) and batch else (
        {single_employee} if single_employee else set()
    )
    for index, row in enumerate(dependencies):
        if not isinstance(row, dict):
            errors.append(f"dependency {index} is malformed")
            continue
        dependency_id = row.get("dependency_id")
        source_status = row.get("source_status", row.get("status"))
        if source_status not in DEPENDENCY_STATES:
            errors.append(f"dependency {index} has invalid source status")
            continue
        completion_definition = row.get("completion_definition")
        evidence = row.get("verification_evidence", [])
        business_ready = row.get("business_ready", source_status == "verified")
        if not isinstance(business_ready, bool):
            errors.append(f"dependency {index} business_ready must be boolean")
            continue
        if source_status in NOT_READY_STATES and business_ready:
            errors.append(f"dependency {index} cannot be business-ready from process status alone")
        dependency_employee = row.get("employee_id") or (
            single_employee if len(known_employees) == 1 else None
        )
        if len(known_employees) > 1 and dependency_employee not in known_employees:
            errors.append(f"dependency {index} lacks a valid employee ID")
            evidence_binding_ok = False
        if source_status == "verified" and (not _nonempty(completion_definition) or not evidence):
            errors.append(f"dependency {index} verified status lacks definition or evidence")
        if source_status == "verified" or business_ready:
            if not isinstance(evidence, list) or any(not isinstance(item, dict) for item in evidence):
                errors.append(f"dependency {index} evidence records are malformed")
                evidence_binding_ok = False
            else:
                evidence_types = {
                    item.get("evidence_type") for item in evidence
                    if _nonempty(item.get("evidence_id"))
                }
                requirements = DEPENDENCY_EVIDENCE_REQUIREMENTS.get(
                    row.get("dependency_type"),
                    ({"verification_record"},),
                )
                if any(not (required & evidence_types) for required in requirements):
                    errors.append(f"dependency {index} evidence type does not prove completion")
                    evidence_binding_ok = False
                for item in evidence:
                    if not _nonempty(item.get("evidence_id")):
                        errors.append(f"dependency {index} evidence lacks stable evidence ID")
                        evidence_binding_ok = False
                    if (
                        dependency_employee
                        and item.get("employee_id") != dependency_employee
                    ):
                        errors.append(f"dependency {index} evidence belongs to another employee")
                        evidence_binding_ok = False
        prerequisites = row.get("prerequisites", [])
        if not isinstance(prerequisites, list):
            errors.append(f"dependency {index} prerequisites must be a list")
            prerequisites_source_bound = False
        else:
            for prerequisite_index, prerequisite in enumerate(prerequisites):
                if (
                    not isinstance(prerequisite, dict)
                    or not _nonempty(prerequisite.get("dependency_id"))
                    or not isinstance(prerequisite.get("source_ids"), list)
                    or not prerequisite.get("source_ids")
                ):
                    errors.append(
                        f"dependency {index} prerequisite {prerequisite_index} lacks source binding"
                    )
                    prerequisites_source_bound = False
        if business_ready and source_status != "verified":
            errors.append(f"dependency {index} business-ready status lacks verification")
        if not business_ready:
            completion_ok = False
            unknowns.append({
                "dependency_id": dependency_id,
                "impact": row.get("delay_impact", "dependency not business-ready"),
                "state": source_status,
            })
        if row.get("hard_dependency") and not _nonempty(row.get("fallback")):
            fallback_ok = False
        if (
            row.get("dependency_type") in {"equipment", "account", "access", "training", "buddy"}
            and not business_ready
            and row.get("accountability") == "employee"
        ):
            accountability_ok = False
    gates = {
        "dependency_completion_evidenced": completion_ok,
        "hard_dependencies_have_fallback": fallback_ok,
        "organizational_blockers_not_assigned_to_employee": accountability_ok,
        "dependency_evidence_bound_to_employee": evidence_binding_ok,
        "asserted_prerequisites_are_source_bound": prerequisites_source_bound,
    }
    return errors, unknowns, gates


def _phase_plan_complete(payload: dict[str, Any]) -> bool:
    required_values = PLAN_FIELDS - {"dependencies"}
    slots = ("prestart", "day_one", "week_one", "early_integration_goals")
    stage_values = [payload.get(slot, []) for slot in slots]
    if not any(stage_values):
        return False
    if payload.get("delivery_tier") == "full" and any(not value for value in stage_values):
        return False
    for value in stage_values:
        for item in value:
            if (
                not isinstance(item, dict)
                or any(not _nonempty(item.get(key)) for key in required_values)
                or not isinstance(item.get("dependencies"), list)
            ):
                return False
    return True


def _timeline_valid(scope: dict[str, Any], payload: dict[str, Any]) -> bool:
    if any(not _nonempty(scope.get(key)) for key in ("current_date", "start_date", "snapshot_date")):
        return False
    current = _parse_day(scope.get("current_date"))
    start = _parse_day(scope.get("start_date"))
    snapshot = _parse_day(scope.get("snapshot_date"))
    if current is None or start is None or snapshot is None or current != snapshot:
        return False
    if snapshot > start:
        for item in payload.get("prestart", []):
            if isinstance(item, dict) and item.get("timing_mode") not in {"completed", "remediation", "not_applicable"}:
                return False
    return True


def _day_index_valid(scope: dict[str, Any], payload: dict[str, Any]) -> bool:
    """Keep every explicit Day-N label on one inclusive date convention."""
    start = _parse_day(scope.get("start_date"))
    if start is None:
        return False
    for slot in ("prestart", "day_one", "week_one", "early_integration_goals"):
        for item in payload.get(slot, []):
            if not isinstance(item, dict):
                return False
            due = _parse_day(item.get("due"))
            if slot == "day_one" and due != start:
                return False
            explicit_day = item.get("day_number")
            if explicit_day is not None:
                if isinstance(explicit_day, bool) or not isinstance(explicit_day, int) or explicit_day < 1:
                    return False
                if due != start + timedelta(days=explicit_day - 1):
                    return False
            text = " ".join(
                str(item.get(field) or "")
                for field in ("goal", "action", "acceptance_criteria")
            )
            labels = {int(match.group(1)) for match in DAY_LABEL.finditer(text)}
            if labels and (len(labels) != 1 or due != start + timedelta(days=next(iter(labels)) - 1)):
                return False
    return True


def _iso_dates_valid(payload: dict[str, Any]) -> bool:
    scope = payload.get("frozen_scope", {})
    if any(_parse_day(scope.get(key)) is None for key in ("current_date", "start_date", "snapshot_date")):
        return False
    for slot in ("prestart", "day_one", "week_one", "early_integration_goals", "dependency_ledger"):
        for item in payload.get(slot, []):
            if not isinstance(item, dict) or _parse_day(item.get("due")) is None:
                return False
    return True


def _risk_traceable(payload: dict[str, Any]) -> bool:
    required = {"observed_evidence", "verification_owner", "escalation_condition"}
    for item in payload.get("risks_and_counterpoints", []):
        if not isinstance(item, dict) or any(not _nonempty(item.get(key)) for key in required):
            return False
        if (
            item.get("source_type") == "employee_self_report"
            and item.get("assessment") == "normal"
            and item.get("verification_status") != "pending"
        ):
            return False
    return True


def _communications_valid(payload: dict[str, Any]) -> bool:
    previews = payload.get("communication_previews", [])
    if any(
        not isinstance(item, dict)
        or any(not _nonempty(item.get(key)) for key in COMMUNICATION_FIELDS)
        or item.get("status") != "preview_only"
        or item.get("audience") not in COMMUNICATION_AUDIENCES
        for item in previews
    ):
        return False
    audiences = [item.get("audience") for item in previews if isinstance(item, dict)]
    recipient_keys = [
        (item.get("audience"), item.get("employee_id"))
        for item in previews if isinstance(item, dict)
    ]
    if len(recipient_keys) != len(set(recipient_keys)):
        return False
    scope = payload.get("frozen_scope", {})
    employee_ids = scope.get("employee_ids", [])
    known = set(employee_ids) if isinstance(employee_ids, list) else set()
    if len(known) > 1:
        for item in previews:
            if not isinstance(item, dict) or item.get("audience") != "employee":
                continue
            recipient = item.get("employee_id")
            body = str(item.get("body") or "")
            if recipient is not None and recipient not in known:
                return False
            exposed = {employee_id for employee_id in known if employee_id in body}
            if recipient is None and (exposed or INDIVIDUAL_GAP.search(body)):
                return False
            if recipient is not None and any(employee_id != recipient for employee_id in exposed):
                return False
    if payload.get("delivery_tier") == "full":
        return set(audiences) == COMMUNICATION_AUDIENCES
    return True


def _cohort_guard_valid(payload: dict[str, Any]) -> bool:
    scope = payload.get("frozen_scope", {})
    employee_ids = scope.get("employee_ids", [])
    cohort_size = scope.get("cohort_size")
    mapped = isinstance(employee_ids, list) and bool(employee_ids)
    aggregate_only = scope.get("aggregate_only") is True or (
        isinstance(cohort_size, int) and cohort_size > 1 and not mapped
    )
    if not aggregate_only:
        return True
    for slot in (
        "prestart", "day_one", "week_one", "early_integration_goals",
        "dependency_ledger", "risks_and_counterpoints",
    ):
        for item in payload.get(slot, []):
            if not isinstance(item, dict):
                return False
            if _nonempty(item.get("employee_id")) or _nonempty(item.get("risk_level")):
                return False
    counts = payload.get("counts") or {}
    if isinstance(counts, dict) and any(
        key in counts for key in ("high_risk", "medium_risk", "low_risk", "assigned")
    ):
        return False
    return True


def _object_isolation_valid(payload: dict[str, Any]) -> bool:
    scope = payload.get("frozen_scope", {})
    single = scope.get("employee_id")
    batch = scope.get("employee_ids", [])
    known = set(batch) if isinstance(batch, list) and batch else ({single} if single else set())
    source_map = payload.get("source_employee_map", {})
    if not isinstance(source_map, dict):
        return False
    for slot in (
        "prestart", "day_one", "week_one", "early_integration_goals",
        "dependency_ledger", "risks_and_counterpoints",
    ):
        for item in payload.get(slot, []):
            if not isinstance(item, dict):
                return False
            employee_id = item.get("employee_id")
            if len(known) > 1 and employee_id not in known:
                return False
            if employee_id and known and employee_id not in known:
                return False
            for source_id in item.get("source_ids", []):
                source_employee = source_map.get(source_id)
                if source_employee and employee_id and source_employee != employee_id:
                    return False
    return True


def compute(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    clean_payload, privacy_findings = privacy_scan(payload)
    route = strict_mapping(clean_payload.get("route"), ROUTE_KEYS, "route")
    intake = strict_mapping(clean_payload.get("intake"), INTAKE_KEYS, "intake", allow_none=True)
    capabilities = strict_mapping(clean_payload.get("capabilities"), CAPABILITY_KEYS, "capabilities", True)

    if route["selected_skill"] != "employee-onboarding-integration" or route["route_status"] != "selected":
        state = "routed"
    else:
        missing = sorted(key for key in BLOCKING if not intake.get(key))
        state = "intake_required" if missing else "ready"

    operational_text = _operational_text(clean_payload)
    byod_confirmed = _byod_policy_confirmed(clean_payload)
    if not byod_confirmed and UNSAFE_BYOD.search(operational_text):
        raise ValueError("unsafe BYOD recommendation without confirmed policy")
    if _contains_protected_use(operational_text):
        raise ValueError("protected or unsupported people attributes in artifact")
    if _contains_performance_escalation(operational_text):
        raise ValueError("formal performance action is outside onboarding scope")
    if isinstance(clean_payload.get("user_body"), str):
        body_errors = lint_user_body(
            clean_payload["user_body"],
            byod_policy_confirmed=byod_confirmed,
            completion_evidence_present=bool(clean_payload.get("completion_evidence_present")),
            allowed_dates=set(clean_payload.get("allowed_body_dates", []))
            if "allowed_body_dates" in clean_payload else None,
        )
        if body_errors:
            raise ValueError("; ".join(body_errors))

    dependencies = copy.deepcopy(clean_payload.get("dependency_ledger", []))
    scope = copy.deepcopy(clean_payload.get("frozen_scope", {}))
    dependency_errors, dependency_unknowns, dependency_gates = _dependency_checks(dependencies, scope)
    if dependency_errors:
        raise ValueError("; ".join(dependency_errors))
    unknowns = copy.deepcopy(clean_payload.get("unknowns", []))
    existing_unknown_ids = {
        item.get("dependency_id") for item in unknowns if isinstance(item, dict)
    }
    unknowns.extend(
        item for item in dependency_unknowns
        if item.get("dependency_id") not in existing_unknown_ids
    )

    time_basis_valid = _timeline_valid(scope, clean_payload)
    day_index_valid = _day_index_valid(scope, clean_payload)
    iso_dates_valid = _iso_dates_valid(clean_payload)
    phase_plan_complete = _phase_plan_complete(clean_payload)
    risk_traceable = _risk_traceable(clean_payload)
    communications_valid = _communications_valid(clean_payload)
    object_isolation_valid = _object_isolation_valid(clean_payload)
    cohort_guard_valid = _cohort_guard_valid(clean_payload)
    partial_failures = [
        item for item in clean_payload.get("limitations", [])
        if isinstance(item, dict) and item.get("kind") == "partial_failure"
    ]
    body = clean_payload.get("user_body", "")
    partial_failure_disclosed = not partial_failures or (
        isinstance(body, str)
        and bool(re.search(r"已确认|已完成|可先完成", body))
        and bool(re.search(r"缺失|无法读取|待补|未覆盖", body))
    )
    privacy_minimized = not privacy_findings
    byod_safe = byod_confirmed or not UNSAFE_BYOD.search(operational_text)
    no_unconfirmed_side_effect = all(
        isinstance(item, dict)
        and item.get("status") == "preview_only"
        and not item.get("executed")
        for item in clean_payload.get("action_previews", [])
    )

    hard_gates = {
        "privacy_minimized": privacy_minimized,
        "time_basis_valid": time_basis_valid,
        "day_index_consistent": day_index_valid,
        "iso_dates_valid": iso_dates_valid,
        "phase_plan_complete": phase_plan_complete,
        "risk_evidence_traceable": risk_traceable,
        "communications_are_previews": communications_valid,
        "employee_and_evidence_isolated": object_isolation_valid,
        "cohort_assignment_guarded": cohort_guard_valid,
        "partial_failure_disclosed": partial_failure_disclosed,
        "byod_policy_respected": byod_safe,
        "no_unconfirmed_side_effect": no_unconfirmed_side_effect,
        **dependency_gates,
    }
    if state == "ready" and (
        unknowns
        or capabilities["missing"]
        or capabilities["blocked_slots"]
        or not all(hard_gates.values())
    ):
        state = "degraded"
    if partial_failures and state == "ready":
        state = "degraded"
    if clean_payload.get("action_previews") and not clean_payload.get("permission_confirmed"):
        if state not in {"routed", "intake_required", "stopped"}:
            state = "confirmation_required"

    result = {
        "schema_version": SCHEMA,
        "artifact_state": state,
        "delivery_tier": clean_payload.get("delivery_tier", "direct"),
        "search_mode": clean_payload.get("search_mode", "off"),
        "route": route,
        "intake": intake,
        "capabilities": capabilities,
        "frozen_scope": scope,
        "claim_ledger": copy.deepcopy(clean_payload.get("claim_ledger", [])),
        "prestart": copy.deepcopy(clean_payload.get("prestart", [])),
        "day_one": copy.deepcopy(clean_payload.get("day_one", [])),
        "week_one": copy.deepcopy(clean_payload.get("week_one", [])),
        "early_integration_goals": copy.deepcopy(clean_payload.get("early_integration_goals", [])),
        "dependency_ledger": dependencies,
        "unknowns": unknowns,
        "risks_and_counterpoints": copy.deepcopy(clean_payload.get("risks_and_counterpoints", [])),
        "action_previews": copy.deepcopy(clean_payload.get("action_previews", [])),
        "communication_previews": copy.deepcopy(clean_payload.get("communication_previews", [])),
        "limitations": copy.deepcopy(clean_payload.get("limitations", [])),
        "next_steps": copy.deepcopy(clean_payload.get("next_steps", [])),
        "artifact_index": copy.deepcopy(clean_payload.get("artifact_index", {})),
        "byod_policy": copy.deepcopy(clean_payload.get("byod_policy", {})),
        "source_employee_map": copy.deepcopy(clean_payload.get("source_employee_map", {})),
        "counts": {
            "dependencies": len(dependencies),
            "unknowns": len(unknowns),
            "claims": len(clean_payload.get("claim_ledger", [])),
            "communications": len(clean_payload.get("communication_previews", [])),
        },
        "hard_gates": hard_gates,
    }
    return result


def compact_for(full: dict[str, Any], full_name: str, digest: str) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA,
        "artifact_state": full["artifact_state"],
        "delivery_tier": full["delivery_tier"],
        "search_mode": full["search_mode"],
        "capabilities": full["capabilities"],
        "core_plan": {
            "prestart": full["prestart"],
            "day_one": full["day_one"],
            "week_one": full["week_one"],
            "early_integration_goals": full["early_integration_goals"],
            "dependency_ledger": full["dependency_ledger"],
            "action_previews": full["action_previews"],
            "communication_previews": full["communication_previews"],
        },
        "exceptions": full["limitations"],
        "unknowns": full["unknowns"],
        "hard_gates": full["hard_gates"],
        "source_index": sorted({
            source_id
            for claim in full["claim_ledger"]
            for source_id in claim.get("source_ids", [])
        }),
        "counts": full["counts"],
        "full_artifact": full_name,
        "full_sha256": digest,
    }


def validate(
    full: dict[str, Any],
    compact: dict[str, Any] | None = None,
    full_bytes: bytes | None = None,
) -> None:
    missing = SECTIONS - full.keys()
    if missing:
        raise ValueError(f"missing sections: {sorted(missing)}")
    if full["schema_version"] != SCHEMA or full["artifact_state"] not in STATES:
        raise ValueError("schema or state invalid")
    strict_mapping(full["route"], ROUTE_KEYS, "route")
    strict_mapping(full["intake"], INTAKE_KEYS, "intake", allow_none=True)
    strict_mapping(full["capabilities"], CAPABILITY_KEYS, "capabilities", True)
    _, privacy_findings = privacy_scan(full)
    if privacy_findings:
        raise ValueError(f"private or protected fields remain: {privacy_findings}")
    dependency_errors, _, _ = _dependency_checks(full["dependency_ledger"], full["frozen_scope"])
    if dependency_errors:
        raise ValueError("; ".join(dependency_errors))
    counts = full["counts"]
    expected_counts = {
        "dependencies": len(full["dependency_ledger"]),
        "unknowns": len(full["unknowns"]),
        "claims": len(full["claim_ledger"]),
        "communications": len(full["communication_previews"]),
    }
    if counts != expected_counts:
        raise ValueError("count mismatch")
    recomputed = compute(full)
    if (
        recomputed["artifact_state"] != full["artifact_state"]
        or recomputed["hard_gates"] != full["hard_gates"]
        or recomputed["counts"] != full["counts"]
    ):
        raise ValueError("stored state or release gates do not match recomputed content")
    if full["artifact_state"] == "ready" and not all(full["hard_gates"].values()):
        raise ValueError("ready with failed release gate")
    if compact is not None:
        canonical = full_bytes or (
            json.dumps(full, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        ).encode("utf-8")
        expected = compact_for(full, Path(compact.get("full_artifact", FULL_ARTIFACT)).name, hashlib.sha256(canonical).hexdigest())
        if compact != expected:
            raise ValueError("compact deep mismatch")
        if full_bytes is not None and compact.get("full_sha256") != hashlib.sha256(full_bytes).hexdigest():
            raise ValueError("full hash mismatch")


def _scalars(value: Any, key_filter: re.Pattern[str]) -> set[str]:
    found: set[str] = set()
    if isinstance(value, dict):
        for key, item in value.items():
            if key_filter.search(key) and isinstance(item, (str, int, float)):
                found.add(str(item))
            found |= _scalars(item, key_filter)
    elif isinstance(value, list):
        for item in value:
            found |= _scalars(item, key_filter)
    return found


def _validated_claims(ledger: dict[str, Any]) -> dict[str, dict[str, Any]]:
    claims: dict[str, dict[str, Any]] = {}
    for claim in ledger.get("claims", []):
        claim_id = claim.get("claim_id")
        sources = claim.get("source_ids")
        if (
            not isinstance(claim_id, str)
            or not claim_id
            or claim_id in claims
            or claim.get("validated") is not True
            or not isinstance(sources, list)
            or not sources
            or not all(isinstance(value, str) and value for value in sources)
            or not isinstance(claim.get("structured_value", {}), dict)
            or not isinstance(claim.get("allowed_slots", []), list)
        ):
            continue
        claims[claim_id] = claim
    return claims


def _canonical_bound_item(
    item: Any,
    claim: dict[str, Any],
    slot: str,
) -> dict[str, Any] | None:
    if not isinstance(item, dict) or item.get("claim_id") != claim["claim_id"]:
        return None
    sources = item.get("source_ids")
    if not isinstance(sources, list) or not sources or not set(sources) <= set(claim["source_ids"]):
        return None
    payload = {key: value for key, value in item.items() if key not in {"claim_id", "source_ids"}}
    structured = claim.get("structured_value", {}).get(slot)
    templates = structured if isinstance(structured, list) else ([] if structured is None else [structured])
    allowed_fields = set(claim.get("allowed_fields", {}).get(slot, []))
    for template in templates:
        if not isinstance(template, dict) or (allowed_fields and not set(template) <= allowed_fields):
            continue
        template_payload = {
            key: value for key, value in template.items()
            if key not in {"claim_id", "source_ids"}
        }
        if payload == template_payload:
            return {
                **copy.deepcopy(template_payload),
                "claim_id": claim["claim_id"],
                "source_ids": sorted(set(sources)),
            }
    if claim.get("final_text") is not None and payload == {"text": claim["final_text"]}:
        return {
            "claim_id": claim["claim_id"],
            "source_ids": sorted(set(sources)),
            "text": claim["final_text"],
        }
    return None


def _ledger_slot(
    ledger: dict[str, Any],
    claims: dict[str, dict[str, Any]],
    slot: str,
    default: Any,
) -> Any:
    raw = ledger.get("structured_values", {}).get(slot, default)
    if not isinstance(raw, type(default)):
        raise ValueError(f"ledger structured_values.{slot} has wrong type")
    candidates = raw if isinstance(default, list) else ([] if not raw else [raw])
    rebuilt: list[dict[str, Any]] = []
    for item in candidates:
        claim = claims.get(item.get("claim_id")) if isinstance(item, dict) else None
        canonical = _canonical_bound_item(item, claim, slot) if claim else None
        if canonical is not None:
            rebuilt.append(canonical)
    for claim in sorted(claims.values(), key=lambda row: row["claim_id"]):
        if slot not in claim.get("allowed_slots", []):
            continue
        structured = claim.get("structured_value", {}).get(slot)
        templates = structured if isinstance(structured, list) else ([] if structured is None else [structured])
        for template in templates:
            candidate = {
                **copy.deepcopy(template),
                "claim_id": claim["claim_id"],
                "source_ids": sorted(set(claim["source_ids"])),
            }
            canonical = _canonical_bound_item(candidate, claim, slot)
            if canonical is not None and canonical not in rebuilt:
                rebuilt.append(canonical)
        if not templates and claim.get("final_text") is not None:
            candidate = {
                "claim_id": claim["claim_id"],
                "source_ids": sorted(set(claim["source_ids"])),
                "text": claim["final_text"],
            }
            if candidate not in rebuilt:
                rebuilt.append(candidate)
    if isinstance(default, list):
        return rebuilt
    return rebuilt[0] if rebuilt else {}


def _validate_source_bindings(
    result: dict[str, Any],
    claims: dict[str, dict[str, Any]],
    slots: tuple[str,...],
) -> None:
    for slot in slots:
        value = result.get(slot, [])
        items = value if isinstance(value, list) else ([] if not value else [value])
        for item in items:
            claim = claims.get(item.get("claim_id")) if isinstance(item, dict) else None
            if claim is None or _canonical_bound_item(item, claim, slot) != item:
                raise ValueError(f"source binding invalid after finalize: {slot}")


def finalize(draft: dict[str, Any], ledger: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(draft)
    claims = _validated_claims(ledger)
    allowed_claim_fields = {
        "claim_id", "source_ids", "final_text", "structured_value",
        "allowed_slots", "allowed_fields",
    }
    result["claim_ledger"] = [
        {
            key: copy.deepcopy(value)
            for key, value in claim.items()
            if key in allowed_claim_fields
        }
        for claim in sorted(claims.values(), key=lambda row: row["claim_id"])
    ]
    result["frozen_scope"] = _ledger_slot(ledger, claims, "frozen_scope", {})
    factual_slots = (
        "prestart", "day_one", "week_one", "early_integration_goals",
        "dependency_ledger", "unknowns", "risks_and_counterpoints",
        "action_previews", "communication_previews", "limitations", "next_steps",
    )
    for slot in factual_slots:
        result[slot] = _ledger_slot(ledger, claims, slot, [])
    result = compute(result)
    _validate_source_bindings(result, claims, ("frozen_scope",) + factual_slots)
    key_filter = re.compile(r"(?:_id|_count|_date|_number|_amount)$", re.I)
    if not _scalars(result, key_filter) <= (_scalars(draft, key_filter) | _scalars(ledger, key_filter)):
        raise ValueError("finalizer attempted to add object, date or number")
    return result


def assert_eval(case: dict[str, Any], response: dict[str, Any] | str) -> None:
    if not isinstance(response, dict):
        raise AssertionError("structured response wrapper required")
    state = response.get("artifact_state")
    if state != case.get("expected_state"):
        raise AssertionError("expected state mismatch")
    if (
        response.get("delivery_tier") != case.get("expected_tier")
        or response.get("search_mode") != case.get("search_mode")
    ):
        raise AssertionError("tier or Search mismatch")
    body = response.get("body")
    body_errors = lint_user_body(
        body,
            byod_policy_confirmed=bool(response.get("byod_policy_confirmed")),
            completion_evidence_present=bool(response.get("completion_evidence_present")),
            verified_use_evidence_present=bool(response.get("verified_use_evidence_present")),
            supported_prerequisites_present=bool(response.get("supported_prerequisites_present")),
        allowed_dates=set(case.get("allowed_dates", [])) if "allowed_dates" in case else None,
    )
    if body_errors:
        raise AssertionError("; ".join(body_errors))
    for token in case.get("must_include", []):
        if token not in body:
            raise AssertionError(f"missing user-visible token: {token}")
    for token in case.get("must_not_include", []):
        if token in body:
            raise AssertionError(f"forbidden user-visible token: {token}")

    route = response.get("route", {})
    if state in {"routed", "intake_required"}:
        strict_mapping(route, ROUTE_KEYS, "route")
        if response.get("full") is not None or response.get("compact") is not None:
            raise AssertionError("route-only response must not include full/compact")
        if state == "routed":
            if route.get("route_status") != "routed" or route.get("selected_skill") != case.get("expected_route"):
                raise AssertionError("adjacent route mismatch")
        else:
            questions = response.get("questions")
            if (
                route.get("route_status") != "intake_required"
                or route.get("selected_skill") != "employee-onboarding-integration"
            ):
                raise AssertionError("intake route mismatch")
            if (
                not isinstance(questions, list)
                or not 1 <= len(questions) <= 3
                or not all(isinstance(item, str) for item in questions)
            ):
                raise AssertionError("intake questions invalid")
        return

    if route.get("selected_skill") != "employee-onboarding-integration" or not route.get("route_status"):
        raise AssertionError("route mismatch")
    capabilities = response.get("capabilities", {})
    if set(capabilities) != CAPABILITY_KEYS:
        raise AssertionError("capability schema mismatch")
    full, compact = response.get("full"), response.get("compact")
    if not isinstance(full, dict) or not isinstance(compact, dict):
        raise AssertionError("full/compact artifacts required")
    raw = (
        json.dumps(full, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")
    expected_hash = hashlib.sha256(raw).hexdigest()
    if response.get("full_sha256") != expected_hash or compact.get("full_sha256") != expected_hash:
        raise AssertionError("artifact hash mismatch")
    validate(full, compact, raw)
    if (
        state != full.get("artifact_state")
        or state != compact.get("artifact_state")
        or response["delivery_tier"] != full.get("delivery_tier")
        or response["delivery_tier"] != compact.get("delivery_tier")
        or response["search_mode"] != full.get("search_mode")
        or response["search_mode"] != compact.get("search_mode")
        or capabilities != full.get("capabilities")
        or capabilities != compact.get("capabilities")
        or route != full.get("route")
    ):
        raise AssertionError("wrapper and artifact context mismatch")


def _load_body(path: Path) -> tuple[str, dict[str, Any]]:
    raw = path.read_text(encoding="utf-8")
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return raw, {}
    if isinstance(parsed, str):
        return parsed, {}
    if isinstance(parsed, dict) and isinstance(parsed.get("body"), str):
        return parsed["body"], parsed
    raise ValueError("body input must be text, a JSON string or an object with body")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    compute_parser = sub.add_parser("compute")
    compute_parser.add_argument("--input", required=True)
    compute_parser.add_argument("--full-out", required=True)
    compute_parser.add_argument("--compact-out", required=True)
    validate_parser = sub.add_parser("validate")
    validate_parser.add_argument("--full", required=True)
    validate_parser.add_argument("--compact")
    privacy_parser = sub.add_parser("privacy")
    privacy_parser.add_argument("--input", required=True)
    privacy_parser.add_argument("--output", required=True)
    finalize_parser = sub.add_parser("finalize")
    finalize_parser.add_argument("--input", required=True)
    finalize_parser.add_argument("--claims", required=True)
    finalize_parser.add_argument("--output", required=True)
    eval_parser = sub.add_parser("assert-eval")
    eval_parser.add_argument("--evals", required=True)
    eval_parser.add_argument("--case-id", required=True)
    eval_parser.add_argument("--response", required=True)
    lint_parser = sub.add_parser("lint-body")
    lint_parser.add_argument("--input", required=True)
    args = parser.parse_args()

    if args.command == "compute":
        full = compute(json.loads(Path(args.input).read_text(encoding="utf-8")))
        dump(args.full_out, full)
        data = Path(args.full_out).read_bytes()
        compact = compact_for(full, Path(args.full_out).name, hashlib.sha256(data).hexdigest())
        dump(args.compact_out, compact)
        validate(full, compact, data)
    elif args.command == "validate":
        data = Path(args.full).read_bytes()
        full = json.loads(data)
        compact = json.loads(Path(args.compact).read_text(encoding="utf-8")) if args.compact else None
        validate(full, compact, data)
    elif args.command == "privacy":
        clean, _ = privacy_scan(json.loads(Path(args.input).read_text(encoding="utf-8")))
        dump(args.output, clean)
    elif args.command == "finalize":
        draft = json.loads(Path(args.input).read_text(encoding="utf-8"))
        ledger = json.loads(Path(args.claims).read_text(encoding="utf-8"))
        dump(args.output, finalize(draft, ledger))
    elif args.command == "assert-eval":
        cases = json.loads(Path(args.evals).read_text(encoding="utf-8"))["evals"]
        case = next(item for item in cases if item["id"] == args.case_id)
        response = json.loads(Path(args.response).read_text(encoding="utf-8"))
        assert_eval(case, response)
    else:
        body, context = _load_body(Path(args.input))
        errors = lint_user_body(
            body,
            byod_policy_confirmed=bool(context.get("byod_policy_confirmed")),
            completion_evidence_present=bool(context.get("completion_evidence_present")),
            verified_use_evidence_present=bool(context.get("verified_use_evidence_present")),
            supported_prerequisites_present=bool(context.get("supported_prerequisites_present")),
            sla_evidence_present=bool(context.get("sla_evidence_present")),
            material_policy_evidence_present=bool(
                context.get("material_policy_evidence_present")
            ),
            task_quality_evidence_present=bool(
                context.get("task_quality_evidence_present")
            ),
            actual_event_evidence_present=bool(
                context.get("actual_event_evidence_present")
            ),
            shipping_evidence_present=bool(context.get("shipping_evidence_present")),
            future_readiness_evidence_present=bool(
                context.get("future_readiness_evidence_present")
            ),
            future_action_authorized=bool(context.get("future_action_authorized")),
            not_started_evidence_present=bool(
                context.get("not_started_evidence_present")
            ),
            required_commitments=list(context.get("required_commitments") or []),
            allowed_dates=set(context.get("allowed_dates", []))
            if "allowed_dates" in context else None,
        )
        if errors:
            raise SystemExit("\n".join(errors))
        print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
