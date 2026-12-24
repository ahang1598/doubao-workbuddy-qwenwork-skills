#!/usr/bin/env python3
"""Offline artifact integrity check. This does not execute or grade API tests."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

STATUSES = ("PASS", "FAIL", "BLOCKED", "NOT_RUN", "SKIP")


def check(root, manifest):
    root = Path(root).resolve()
    errors = []

    def issue(message):
        errors.append(message)

    def file(relative, label):
        if not isinstance(relative, str) or not relative:
            issue(label + ": expected relative file path")
            return None
        path = (root / relative).resolve()
        if Path(relative).is_absolute() or root not in path.parents:
            issue(label + ": path outside delivery root")
            return None
        if not path.is_file() or path.stat().st_size == 0:
            issue(label + ": file missing or empty")
            return None
        try:
            with path.open("rb") as stream:
                stream.read(1)
        except OSError:
            issue(label + ": file unreadable")
            return None
        return path

    if not isinstance(manifest, dict):
        return {"ok": False, "errors": ["manifest must be an object"]}
    required = manifest.get("required")
    if not isinstance(required, list) or not required:
        issue("required must be a nonempty list")
    else:
        for i, relative in enumerate(required):
            file(relative, "required[%d]" % i)
    cases = []
    summary = None
    if "results" in manifest:
        result_path = file(manifest["results"], "results")
        if result_path:
            try:
                data = json.loads(result_path.read_text(encoding="utf-8"))
                cases = data.get("cases") if isinstance(data, dict) else data
                summary = data.get("summary") if isinstance(data, dict) else None
                if not isinstance(cases, list) or not cases:
                    issue("results must contain a nonempty cases array")
                    cases = []
            except (ValueError, OSError):
                issue("results cannot be read as JSON")
    by_id = {}
    counts = Counter()
    for i, case in enumerate(cases):
        label = "cases[%d]" % i
        if not isinstance(case, dict):
            issue(label + ": must be an object")
            continue
        case_id, status = case.get("caseId"), case.get("status")
        if not isinstance(case_id, str) or not case_id or case_id in by_id:
            issue(label + ": missing or duplicate caseId")
        else:
            by_id[case_id] = status
        if status not in STATUSES:
            issue(label + ": unsupported status")
        else:
            counts[status] += 1
        evidence = case.get("evidence", [])
        if not isinstance(evidence, list):
            issue(label + ": evidence must be a path array")
        elif not evidence and status in ("PASS", "FAIL", "BLOCKED"):
            issue(label + ": executed/blocked case needs evidence")
        else:
            for j, relative in enumerate(evidence):
                file(relative, label + ".evidence[%d]" % j)
    computed = {"total": len(cases), **{s: counts[s] for s in STATUSES}}
    if summary is not None:
        if not isinstance(summary, dict) or any(
            type(summary.get(k)) is not int or summary[k] != v
            for k, v in computed.items()
        ):
            issue("JSON summary differs from cases or lacks required counts")
    if "junit" in manifest:
        if "results" not in manifest:
            issue("JUnit comparison requires results")
        xml_path = file(manifest["junit"], "junit")
        if xml_path:
            try:
                tree = ET.parse(xml_path).getroot()
                if tree.tag not in ("testsuite", "testsuites"):
                    issue("JUnit root must be testsuite or testsuites")
                xml_ids = {}
                for i, case in enumerate(tree.iter("testcase")):
                    label = "JUnit testcase[%d]" % i
                    props = {p.get("name"): p.get("value") for p in case.findall("./properties/property")}
                    marks = [k for k in ("failure", "error", "skipped") if case.find(k) is not None]
                    if len(marks) > 1:
                        issue(label + ": conflicting result elements")
                    if "error" in marks:
                        issue(label + ": test error must be classified before delivery")
                    inferred = "FAIL" if "failure" in marks else "SKIP" if "skipped" in marks else "PASS"
                    status = props.get("status", inferred)
                    expected_mark = "failure" if status == "FAIL" else "skipped" if status in ("BLOCKED", "NOT_RUN", "SKIP") else None
                    if status not in STATUSES or marks != ([expected_mark] if expected_mark else []):
                        issue(label + ": status and XML result disagree")
                    name = case.get("name")
                    if not name or name in xml_ids:
                        issue(label + ": missing or duplicate case ID")
                    xml_ids[name] = status
                if xml_ids != by_id:
                    issue("JUnit case IDs/statuses differ from JSON")
                for suite in tree.iter():
                    if suite.tag not in ("testsuite", "testsuites"):
                        continue
                    children = list(suite.iter("testcase"))
                    actual = {"tests": len(children), "failures": sum(c.find("failure") is not None for c in children),
                              "errors": sum(c.find("error") is not None for c in children),
                              "skipped": sum(c.find("skipped") is not None for c in children)}
                    for key, value in actual.items():
                        if key in suite.attrib and suite.get(key) != str(value):
                            issue("JUnit suite declared " + key + " differs from cases")
            except (ET.ParseError, OSError, ValueError):
                issue("JUnit cannot be parsed")
    return {"ok": not errors, "scope": "artifact_structure_only", "counts": computed,
            "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--manifest", required=True)
    args = parser.parse_args()
    try:
        manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        result = check(args.root, manifest)
    except (OSError, ValueError, TypeError):
        result = {"ok": False, "errors": ["invalid or unreadable input"]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
