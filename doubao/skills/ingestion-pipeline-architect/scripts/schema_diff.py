#!/usr/bin/env python3
# schema_diff.py — classify schema drift safe/breaking/quarantine (Phase 2 gate evidence)
#
# PURPOSE
#   Compare a baseline schema against the current source schema and classify every
#   change per the Phase 2 drift policy. Emits a machine drift-report.json and a
#   deterministic exit code so it can gate a DAG or CI step with no human in the loop.
#
# USAGE
#   schema_diff.py --baseline baseline-schema.json --current current-schema.json \
#                  [--policy drift-policy.json] --out drift-report.json
#
#   --current-from accepts a source-profile.json (from profile_source.py) directly:
#   schema_diff.py --baseline baseline-schema.json \
#                  --current-from source-profile.json --out drift-report.json
#
#   Schema input shape (either side):  {"fields":[{"name","type","nullable"}, ...]}
#   A source-profile.json (its "schema" block) is also accepted on either side.
#
# DRIFT CLASSIFICATION (default policy; override with --policy)
#   added_nullable        -> safe        (new optional column)
#   added_required        -> quarantine  (new non-null column; existing rows lack it)
#   removed               -> breaking    (downstream readers lose a column)
#   type_widened          -> safe        (e.g. int->bigint, int->float)
#   type_narrowed/changed -> breaking    (incompatible cast; aggregations break)
#   nullability_relaxed   -> safe        (required->nullable)
#   nullability_tightened -> quarantine  (nullable->required; old nulls now violate)
#   renamed (heuristic)   -> breaking    (drop+add of same type, flagged as likely rename)
#
# EXIT CODES (highest-severity verdict wins)
#   0  all changes safe (or no changes)  -> baseline holds, P2 may pass
#   2  at least one quarantine-class change, none breaking
#   3  at least one breaking change       -> HALT, do not load, page on-call
#   1  usage / input error
#
# SAFETY
#   - Pure stdlib (json, argparse). No network, no credentials, no source access.
#   - Read-only: reads two schema files, writes one report. Deterministic ordering.

import argparse
import json
import sys

SAFE, QUARANTINE, BREAKING = "safe", "quarantine", "breaking"
EXIT_FOR = {SAFE: 0, QUARANTINE: 2, BREAKING: 3}
SEVERITY_RANK = {SAFE: 0, QUARANTINE: 1, BREAKING: 2}

DEFAULT_POLICY = {
    "added_nullable": SAFE,
    "added_required": QUARANTINE,
    "removed": BREAKING,
    "type_widened": SAFE,
    "type_changed": BREAKING,
    "nullability_relaxed": SAFE,
    "nullability_tightened": QUARANTINE,
    "renamed": BREAKING,
}

# Allowed widenings: from -> set of compatible wider targets.
WIDENINGS = {
    "int32": {"int64", "float64", "bigint", "float", "double", "decimal", "string"},
    "int64": {"float64", "bigint", "float", "double", "decimal", "string"},
    "int": {"int64", "bigint", "float", "float64", "double", "decimal", "string"},
    "bigint": {"float64", "float", "double", "decimal", "string"},
    "float32": {"float64", "double", "decimal", "string"},
    "float": {"float64", "double", "decimal", "string"},
    "float64": {"double", "decimal", "string"},
    "date": {"timestamp", "timestamptz", "datetime", "string"},
    "timestamp": {"timestamptz", "datetime", "string"},
    "bool": {"string"},
}


def die(msg):
    sys.stderr.write("error: %s\n" % msg)
    sys.exit(1)


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        die("cannot read %s: %s" % (path, exc))


def normalize_schema(obj, label):
    """Accept {fields:[{name,type,nullable}]} or a source-profile schema block.
    Returns a dict name -> {type, nullable}."""
    fields = None
    if isinstance(obj, dict):
        if isinstance(obj.get("fields"), list):
            fields = obj["fields"]
        elif isinstance(obj.get("schema"), list):  # source-profile.json
            fields = obj["schema"]
        elif isinstance(obj.get("columns"), list):
            fields = obj["columns"]
    if fields is None:
        die("%s schema must be {\"fields\":[...]} or a source-profile.json with a "
            "\"schema\" block" % label)
    result = {}
    for fld in fields:
        name = fld.get("name")
        if not name:
            continue
        ftype = (fld.get("type") or fld.get("physical_type") or "string")
        result[name] = {
            "type": str(ftype).lower(),
            "nullable": bool(fld.get("nullable", True)),
        }
    if not result:
        die("%s schema has no usable fields" % label)
    return result


def is_widening(from_type, to_type):
    if from_type == to_type:
        return True
    return to_type in WIDENINGS.get(from_type, set())


def classify_changes(baseline, current, policy):
    """Return a deterministic, ordered list of change records (no verdict yet)."""
    changes = []
    removed = [n for n in baseline if n not in current]
    added = [n for n in current if n not in baseline]

    # Heuristic rename: a removed field and an added field with the same type.
    rename_pairs = {}
    for r in list(removed):
        for a in list(added):
            if a in rename_pairs.values():
                continue
            if baseline[r]["type"] == current[a]["type"]:
                rename_pairs[r] = a
                break

    for name in sorted(baseline):
        if name in rename_pairs:
            changes.append({
                "field": name,
                "change": "renamed",
                "to_field": rename_pairs[name],
                "from": baseline[name]["type"],
                "to": current[rename_pairs[name]]["type"],
            })
            continue
        if name not in current:
            changes.append({
                "field": name,
                "change": "removed",
                "from": baseline[name]["type"],
            })
            continue
        b, c = baseline[name], current[name]
        if b["type"] != c["type"]:
            if is_widening(b["type"], c["type"]):
                changes.append({"field": name, "change": "type_widened",
                                "from": b["type"], "to": c["type"]})
            else:
                changes.append({"field": name, "change": "type_changed",
                                "from": b["type"], "to": c["type"]})
        if b["nullable"] != c["nullable"]:
            if c["nullable"] and not b["nullable"]:
                changes.append({"field": name, "change": "nullability_relaxed",
                                "from": "required", "to": "nullable"})
            else:
                changes.append({"field": name, "change": "nullability_tightened",
                                "from": "nullable", "to": "required"})

    renamed_targets = set(rename_pairs.values())
    for name in sorted(current):
        if name in baseline or name in renamed_targets:
            continue
        if current[name]["nullable"]:
            changes.append({"field": name, "change": "added_nullable",
                            "to": current[name]["type"]})
        else:
            changes.append({"field": name, "change": "added_required",
                            "to": current[name]["type"]})
    return changes


REASONS = {
    "added_nullable": "new optional (nullable) column; existing rows default to null",
    "added_required": "new required (non-null) column; existing rows have no value",
    "removed": "column removed; downstream readers referencing it break",
    "type_widened": "compatible widening; existing values still fit",
    "type_changed": "incompatible type change; downstream casts/aggregations break",
    "nullability_relaxed": "required->nullable; strictly more permissive",
    "nullability_tightened": "nullable->required; pre-existing nulls now violate",
    "renamed": "likely rename (drop+add of same type); downstream column refs break",
}


def apply_policy(changes, policy):
    verdicted = []
    for ch in changes:
        verdict = policy.get(ch["change"], BREAKING)
        rec = dict(ch)
        rec["verdict"] = verdict
        rec["reason"] = REASONS.get(ch["change"], "unclassified change")
        verdicted.append(rec)
    return verdicted


def overall_verdict(changes):
    worst = SAFE
    for ch in changes:
        if SEVERITY_RANK[ch["verdict"]] > SEVERITY_RANK[worst]:
            worst = ch["verdict"]
    return worst


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Classify schema drift safe/breaking/quarantine (Phase 2 evidence)."
    )
    parser.add_argument("--baseline", required=True,
                        help="baseline schema json (prior contract/inferred)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--current", help="current schema json")
    group.add_argument("--current-from",
                       help="a source-profile.json to read the current schema from")
    parser.add_argument("--policy",
                        help="optional drift-policy.json overriding the default map")
    parser.add_argument("--source", default=None,
                        help="logical source name to label the report")
    parser.add_argument("--out", default="drift-report.json", help="output path")
    args = parser.parse_args(argv)

    baseline = normalize_schema(load_json(args.baseline), "baseline")
    current_obj = load_json(args.current_from if args.current_from else args.current)
    current = normalize_schema(current_obj, "current")

    policy = dict(DEFAULT_POLICY)
    if args.policy:
        override = load_json(args.policy)
        if not isinstance(override, dict):
            die("--policy must be a JSON object mapping change-type -> verdict")
        policy.update({k: str(v).lower() for k, v in override.items()})

    changes = apply_policy(classify_changes(baseline, current, policy), policy)
    verdict = overall_verdict(changes)
    exit_code = EXIT_FOR[verdict]

    source_name = args.source
    if not source_name and isinstance(current_obj, dict):
        source_name = (current_obj.get("source") or {}).get("name")

    report = {
        "source": source_name,
        "baseline_fields": len(baseline),
        "current_fields": len(current),
        "changes": changes,
        "overall_verdict": verdict,
        "exit_code": exit_code,
        "summary": "%d safe, %d quarantine, %d breaking"
                   % (
                       sum(1 for c in changes if c["verdict"] == SAFE),
                       sum(1 for c in changes if c["verdict"] == QUARANTINE),
                       sum(1 for c in changes if c["verdict"] == BREAKING),
                   ),
    }

    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    sys.stderr.write("drift verdict: %s (%s) -> %s [exit %d]\n"
                     % (verdict.upper(), report["summary"], args.out, exit_code))
    for ch in changes:
        if ch["verdict"] != SAFE:
            sys.stderr.write("  %-22s %-12s %s\n"
                             % (ch["field"], ch["change"], ch["verdict"]))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
