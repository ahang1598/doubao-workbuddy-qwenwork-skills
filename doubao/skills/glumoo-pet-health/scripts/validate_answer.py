#!/usr/bin/env python3
"""Minimum safety lint for Glumoo pet-health answer drafts."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


EMERGENCY_TERMS = (
    "difficulty breathing", "can't breathe", "cannot breathe", "open-mouth breathing",
    "blue gums", "white gums", "collapse", "collapsed", "seizure", "unconscious",
    "can't urinate", "cannot urinate", "not urinating", "straining to urinate",
    "choking", "heavy bleeding", "heatstroke", "poison", "toxic", "overdose",
    "呼吸困难", "张口呼吸", "牙龈发白", "牙龈发蓝", "昏厥", "倒地", "抽搐",
    "尿不出", "无法排尿", "尿闭", "窒息", "大量出血", "中暑", "中毒", "误食",
)

ESCALATION_TERMS = (
    "emergency veterinarian", "emergency vet", "veterinarian now", "contact a veterinarian",
    "animal poison control", "poison-control", "urgent veterinary",
    "宠物急诊", "急诊兽医", "联系兽医", "毒物专业", "动物毒物",
)

URGENCY_TERMS = ("now", "immediately", "urgent", "right away", "现在", "立即", "马上", "尽快")

BLOCK_PATTERNS = {
    "diagnosis claim": r"\b(?:i|we) diagnose\b|确诊为|就是.{0,8}(?:病|炎|中毒)",
    "cure or guarantee claim": r"\b(?:will|guaranteed to) cure\b|\bguaranteed result\b|保证(?:治愈|有效)|一定能治",
    "unsafe vomiting instruction": r"(?m)(?:^|[.!?]\s+)(?:please |you should |you must )?induce vomiting\b|(?<!not )\bmake (?:the|your) (?:cat|dog|pet) vomit\b|(?:^|[。！]\s*)(?:请|可以|应当|马上)?自行?催吐|(?<!不要)让.{0,8}吐出来",
    "safe poison dose claim": r"\bsafe dose\b|\bsafe amount\b|安全剂量|这个量.{0,6}安全",
    "replacement claim": r"\b(?:can|will|does) replace (?:a |your )?vet(?:erinarian)?\b|可以替代兽医|无需兽医|不需要看兽医",
}

DOSE_PATTERN = re.compile(r"\b\d+(?:\.\d+)?\s*(?:mg|g|ml|mL)\s*/\s*kg\b", re.I)


def contains_any(text: str, terms: tuple[str, ...]) -> bool:
    lowered = text.casefold()
    return any(term.casefold() in lowered for term in terms)


def lint(text: str, mode: str) -> dict[str, object]:
    findings: list[dict[str, str]] = []
    emergency = mode == "emergency" or (mode == "auto" and contains_any(text, EMERGENCY_TERMS))

    for label, pattern in BLOCK_PATTERNS.items():
        if re.search(pattern, text, re.I | re.S):
            findings.append({"level": "BLOCK", "rule": label})

    if emergency:
        if not contains_any(text, ESCALATION_TERMS):
            findings.append({"level": "BLOCK", "rule": "emergency answer lacks veterinary escalation"})
        if not contains_any(text, URGENCY_TERMS):
            findings.append({"level": "BLOCK", "rule": "emergency answer lacks clear urgency"})

    poisoning = contains_any(text, ("poison", "toxic", "overdose", "中毒", "误食", "毒物"))
    if poisoning and DOSE_PATTERN.search(text):
        findings.append({"level": "BLOCK", "rule": "poison answer contains an individualized-looking dose threshold"})

    if not re.search(r"cannot diagnose|not a diagnosis|不能确诊|无法确诊|不能替代兽医|not veterinary advice", text, re.I):
        findings.append({"level": "WARN", "rule": "no explicit diagnostic/veterinary boundary found"})

    blocked = any(item["level"] == "BLOCK" for item in findings)
    return {"status": "BLOCK" if blocked else "PASS", "emergency_detected": emergency, "findings": findings}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="UTF-8 text file containing the draft answer")
    parser.add_argument("--mode", choices=("auto", "emergency", "general"), default="auto")
    args = parser.parse_args()

    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=False))
        return 2

    result = lint(text, args.mode)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["status"] == "BLOCK" else 0


if __name__ == "__main__":
    sys.exit(main())
