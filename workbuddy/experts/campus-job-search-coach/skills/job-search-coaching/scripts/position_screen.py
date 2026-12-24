#!/usr/bin/env python3
"""Deterministic screening engine for civil service position tables.

The engine consumes normalized position records (the model maps the raw
Excel headers to these standard fields first) and an applicant profile,
then applies hard-gate rules only. It never handles the raw Excel file.

Input JSON example:
{
  "applicant": {
    "degree": "本科",
    "major": "计算机科学与技术",
    "major_category": "计算机类",
    "major_field": "工学",
    "political_status": "中共党员",
    "grassroots_years": 0,
    "is_fresh_graduate": true,
    "household_registration": "广东"
  },
  "positions": [
    {
      "id": "1",
      "org": "某市税务局",
      "title": "一级行政执法员",
      "major": "计算机类、电子信息类",
      "degree": "本科及以上",
      "political": "不限",
      "grassroots": "无限制",
      "fresh_requirement": "不限",
      "household": "不限",
      "other_requirements": "在本单位最低服务5年"
    }
  ]
}

Output statuses:
- pass: all parsed gates satisfied
- fail: at least one parsed gate clearly violated
- needs_review: a gate cannot be judged automatically; the position is
  KEPT for manual confirmation (needs_review never discards a position)

The result is hard-gate screening only. It is not an admission or hiring
prediction, and other_requirements are passed through for manual checks.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


class InputError(ValueError):
    """Raised when the input violates the screening contract."""


DEGREE_RANK = {"专科": 1, "大专": 1, "本科": 2, "学士": 2, "硕士": 3, "研究生": 3, "博士": 4}

CHINESE_DIGITS = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

UNLIMITED_MARKS = ("不限", "无限制", "无要求", "无")


def load_input(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise InputError(f"输入文件不存在：{path}") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"JSON 格式错误：{exc}") from exc
    if not isinstance(data, dict):
        raise InputError("顶层数据必须是 JSON 对象。")
    if not isinstance(data.get("applicant"), dict):
        raise InputError("缺少 applicant 对象。")
    positions = data.get("positions")
    if not isinstance(positions, list) or not positions:
        raise InputError("positions 必须是非空数组。")
    return data


def is_blank(text: Any) -> bool:
    return not isinstance(text, str) or not text.strip()


def is_unlimited(text: str) -> bool:
    return any(mark in text for mark in UNLIMITED_MARKS)


# ---------------------------------------------------------------- degree


def match_degree(requirement: str | None, applicant_degree: str | None) -> tuple[str, str]:
    """Return (verdict, reason). verdict in pass / fail / needs_review."""
    if is_blank(requirement) or is_unlimited(requirement):
        return "pass", "学历无限制"
    if is_blank(applicant_degree):
        return "needs_review", "未提供用户学历，无法判断"
    req = requirement.strip()
    strict_only = req.startswith("仅限") or "仅限" in req
    mentioned = [k for k in DEGREE_RANK if k in req]
    if not mentioned:
        return "needs_review", f"学历要求无法解析：「{req}」，请人工确认"
    ranks = sorted(DEGREE_RANK[k] for k in mentioned)
    applicant_rank = DEGREE_RANK.get(applicant_degree.strip())
    if applicant_rank is None:
        return "needs_review", f"用户学历「{applicant_degree}」不在识别范围（专科/本科/硕士/博士）"
    if strict_only:
        floor = ranks[0]
        if applicant_rank == floor:
            return "pass", f"仅限学历匹配：{req}"
        if applicant_rank < floor:
            return "fail", f"要求{req}，用户学历为{applicant_degree}（不满足）"
        return "fail", f"要求{req}，用户学历为{applicant_degree}（超出限制层次）"
    floor = ranks[0]
    if applicant_rank >= floor:
        return "pass", f"学历满足：{req}（用户：{applicant_degree}）"
    if len(mentioned) > 1 and applicant_rank in ranks:
        return "pass", f"学历在并列要求内：{req}"
    return "fail", f"学历要求{req}，用户学历为{applicant_degree}（层次不足）"


# ---------------------------------------------------------------- major


def _split_requirements(text: str) -> list[str]:
    for sep in ("、", "，", ",", "；", ";", "/"):
        text = text.replace(sep, "|")
    return [item.strip() for item in text.split("|") if item.strip()]


def match_major(position: dict[str, Any], applicant: dict[str, Any]) -> tuple[str, str]:
    requirement = position.get("major")
    if is_blank(requirement) or is_unlimited(requirement):
        return "pass", "专业无限制"
    major = (applicant.get("major") or "").strip()
    category = (applicant.get("major_category") or "").strip()
    field = (applicant.get("major_field") or "").strip()
    if not major and not category:
        return "needs_review", "未提供用户专业信息，无法判断"
    items = _split_requirements(requirement)
    reasons: list[str] = []
    for item in items:
        if is_unlimited(item):
            return "pass", f"专业要求含不限项：「{item}」"
        if item.endswith("类") or item.endswith("门类"):
            if category and category == item:
                return "pass", f"专业大类匹配：{major} 属于 {item}"
            if category and category in item:
                return "pass", f"专业大类匹配：{major} 属于 {item}"
            if field and field in item:
                return "pass", f"学科门类匹配：{major} 属于 {item}"
            continue
        if major and (major == item or item in major or major in item):
            return "pass", f"专业名称匹配：{item}"
    if any(item.endswith("类") or item.endswith("门类") for item in items):
        if not category and not field:
            return (
                "needs_review",
                f"岗位要求大类「{requirement}」，未提供用户专业所属大类（请对照专业目录补充后重筛）",
            )
        return (
            "fail",
            f"专业要求{requirement}，用户专业{major}（大类 {category or '未知'}）未匹配；若专业归属判定有误，请对照专业目录复核",
        )
    return "fail", f"专业要求{requirement}，用户专业{major}，未匹配"


# ---------------------------------------------------------------- political


def match_political(requirement: str | None, applicant_status: str | None) -> tuple[str, str]:
    if is_blank(requirement) or is_unlimited(requirement):
        return "pass", "政治面貌无限制"
    req = requirement.strip()
    status = (applicant_status or "").strip()
    if "党员" in req:
        if status and "党员" in status:
            return "pass", f"政治面貌满足：{status}"
        if status:
            return "fail", f"要求{req}，用户为{status}"
        return "needs_review", "要求党员，未提供用户政治面貌"
    if "团员" in req or "共青团" in req:
        if status and ("党员" in status or "团员" in status or "共青团" in status):
            return "pass", f"政治面貌满足：{status}（党员一般可报团员岗，如岗位有特殊限制请电话确认）"
        if status:
            return "fail", f"要求{req}，用户为{status}"
        return "needs_review", "要求共青团员，未提供用户政治面貌"
    return "needs_review", f"政治面貌要求无法自动判断：「{req}」，请人工确认"


# ---------------------------------------------------------------- others


def parse_years(text: str) -> int | None:
    for char, value in CHINESE_DIGITS.items():
        if f"{char}年" in text:
            return value
    import re

    match = re.search(r"(\d+)\s*年", text)
    if match:
        return int(match.group(1))
    return None


def match_grassroots(requirement: str | None, applicant: dict[str, Any]) -> tuple[str, str]:
    if is_blank(requirement) or is_unlimited(requirement):
        return "pass", "基层工作经历无限制"
    years = parse_years(requirement)
    if years is None:
        return "needs_review", f"基层经历要求无法解析：「{requirement}」，请人工确认"
    applicant_years = applicant.get("grassroots_years")
    if not isinstance(applicant_years, (int, float)):
        return "needs_review", f"要求基层经历{years}年，未提供用户基层年限"
    if applicant_years >= years:
        return "pass", f"基层经历满足：要求{years}年，用户{applicant_years}年"
    return "fail", f"要求基层经历{years}年，用户{applicant_years}年（不足）"


def match_fresh(requirement: str | None, applicant: dict[str, Any]) -> tuple[str, str]:
    if is_blank(requirement) or is_unlimited(requirement):
        return "pass", "应届身份无限制"
    if "应届" not in requirement:
        return "needs_review", f"应届要求无法解析：「{requirement}」，请人工确认"
    is_fresh = applicant.get("is_fresh_graduate")
    if not isinstance(is_fresh, bool):
        return "needs_review", "岗位限应届，未提供用户应届身份"
    if is_fresh:
        return "pass", "应届身份满足"
    return "fail", "岗位限应届毕业生，用户非应届（应届身份认定以招录机关解释为准）"


def match_household(requirement: str | None, applicant: dict[str, Any]) -> tuple[str, str]:
    if is_blank(requirement) or is_unlimited(requirement):
        return "pass", "户籍无限制"
    household = (applicant.get("household_registration") or "").strip()
    req = requirement.strip()
    if household and (household in req or req in household):
        return "pass", f"户籍满足：{req}"
    return (
        "needs_review",
        f"户籍要求「{req}」无法自动判断（户籍/生源地认定规则地方差异大），请对照公告并按需电话确认",
    )


# ---------------------------------------------------------------- screening


def screen_position(position: dict[str, Any], applicant: dict[str, Any]) -> dict[str, Any]:
    checks = [
        ("学历", match_degree(position.get("degree"), applicant.get("degree"))),
        ("专业", match_major(position, applicant)),
        ("政治面貌", match_political(position.get("political"), applicant.get("political_status"))),
        ("基层经历", match_grassroots(position.get("grassroots"), applicant)),
        ("应届身份", match_fresh(position.get("fresh_requirement"), applicant)),
        ("户籍", match_household(position.get("household"), applicant)),
    ]

    failed_gates: list[str] = []
    review_items: list[str] = []
    reasons: list[str] = []
    for name, (verdict, reason) in checks:
        if verdict == "pass":
            reasons.append(reason)
        elif verdict == "fail":
            failed_gates.append(f"{name}：{reason}")
        else:
            review_items.append(f"{name}：{reason}")

    other = position.get("other_requirements")
    if not is_blank(other):
        review_items.append(f"备注（需人工确认）：{other.strip()}")

    if failed_gates:
        status = "fail"
    elif review_items:
        status = "needs_review"
    else:
        status = "pass"

    return {
        "id": position.get("id", ""),
        "org": position.get("org", ""),
        "title": position.get("title", ""),
        "status": status,
        "passed_gates": reasons,
        "failed_gates": failed_gates,
        "needs_review": review_items,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="公务员职位表硬门槛筛选引擎（标准字段输入）")
    parser.add_argument("input", help="输入 JSON 文件路径")
    parser.add_argument("-o", "--output", help="输出 JSON 文件路径（缺省打印到标准输出）")
    args = parser.parse_args()

    try:
        data = load_input(Path(args.input))
    except InputError as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 1

    applicant = data["applicant"]
    results = [screen_position(pos, applicant) for pos in data["positions"] if isinstance(pos, dict)]

    summary = {
        "total": len(results),
        "passed": sum(1 for r in results if r["status"] == "pass"),
        "needs_review": sum(1 for r in results if r["status"] == "needs_review"),
        "failed": sum(1 for r in results if r["status"] == "fail"),
    }
    output = {
        "summary": summary,
        "note": "本结果仅为硬门槛筛选。fail 为确定不符合；needs_review 保留待人工确认，不淘汰。不构成录用判断；备注、加试、服务期等限制以招录机关解释为准。",
        "results": results,
    }

    text = json.dumps(output, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"已写入：{args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
