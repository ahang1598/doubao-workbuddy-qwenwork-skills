#!/usr/bin/env python3
"""Validate completed outcome-eval grading records against a bundled suite."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def audit_results(suite: Any, results: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(suite, dict) or not isinstance(suite.get("evals"), list):
        return ["suite.evals must be an array"]
    if not isinstance(results, dict) or not isinstance(results.get("results"), list):
        return ["results.results must be an array"]
    expected = {item.get("id"): item for item in suite["evals"] if isinstance(item, dict) and isinstance(item.get("id"), str)}
    actual: dict[str, dict[str, Any]] = {}
    for idx, item in enumerate(results["results"]):
        if not isinstance(item, dict) or not isinstance(item.get("eval_id"), str):
            errors.append(f"results[{idx}] needs eval_id")
            continue
        if item["eval_id"] in actual:
            errors.append(f"duplicate result {item['eval_id']}")
        actual[item["eval_id"]] = item
    for eval_id, spec in expected.items():
        result = actual.get(eval_id)
        if result is None:
            errors.append(f"missing result {eval_id}")
            continue
        grades = result.get("assertions")
        if not isinstance(grades, list):
            errors.append(f"{eval_id}: assertions must be an array")
            continue
        by_text = {g.get("text"): g for g in grades if isinstance(g, dict) and isinstance(g.get("text"), str)}
        for assertion in spec.get("assertions", []):
            grade = by_text.get(assertion)
            if grade is None:
                errors.append(f"{eval_id}: missing assertion grade")
            elif type(grade.get("passed")) is not bool or not isinstance(grade.get("evidence"), str) or not grade["evidence"].strip():
                errors.append(f"{eval_id}: assertion needs passed boolean and evidence")
        expected_overall = bool(spec.get("assertions")) and all(by_text.get(a, {}).get("passed") is True for a in spec.get("assertions", []))
        if result.get("overall_pass") is not expected_overall:
            errors.append(f"{eval_id}: overall_pass does not match assertion grades")
        for field in ("run_id", "model", "version"):
            if not isinstance(result.get(field), str) or not result[field].strip():
                errors.append(f"{eval_id}: {field} is required")
    for extra in set(actual) - set(expected):
        errors.append(f"unexpected result {extra}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit completed outcome evaluation results")
    parser.add_argument("suite", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        suite = json.loads(args.suite.read_text(encoding="utf-8"))
        results = json.loads(args.results.read_text(encoding="utf-8"))
        errors = audit_results(suite, results)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        errors = ["cannot load UTF-8 JSON inputs"]
    output = {"ok": not errors, "errors": errors}
    print(json.dumps(output, ensure_ascii=False, indent=2) if args.json else ("PASS" if not errors else "FAIL\n- " + "\n- ".join(errors)))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
