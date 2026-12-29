#!/usr/bin/env python3
"""Query the 3D-printing design-rules dataset with precise, composable filters.

The dataset is machine-readable and lives next to this script in ../data/.
This CLI keeps the agent's context small: return only matching rules, with
provenance and quality flags attached, instead of loading the whole file.

Examples:
    python query_rules.py --stats
    python query_rules.py --topic tolerances --source-only --limit 10
    python query_rules.py --keyword "wall thickness" --unit mm
    python query_rules.py --value-min 0.2 --value-max 0.4 --unit mm --source-only
    python query_rules.py --id "wFejArLliwg:b4371acc7dc0"
    python query_rules.py --topic orientation --conflicts --json

Quality flags are surfaced on every rule:
    aging=true             source video is more than 3 years old
    timestamp_unverified   citation could not be confirmed against captions
    value_source=source    number was stated in the video
    value_source=default   number came from defaults.json, safe to override
    value_source=none      no numeric value applies; do not invent one
    conflicts_with         incompatible rules, kept visible rather than averaged
"""

import argparse
import json
import re
import sys
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "design-rules.json"

FIELDS_KEEP = (
    "id", "rule", "topic", "value", "value_source", "default_name",
    "stated_as", "source", "extraction", "conflicts_with",
)


def load_data(path=DATA_PATH):
    if not path.exists():
        raise SystemExit(f"Dataset not found: {path}")
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def conflicts_list(rule):
    """Normalise conflicts_with into a compact list of ids + reasons."""
    out = []
    for item in rule.get("conflicts_with") or []:
        if isinstance(item, dict):
            out.append({"id": item.get("id"), "reason": item.get("reason")})
        else:
            out.append({"id": str(item), "reason": None})
    return out


def compact(rule, include_conflicts=True):
    """Reduce a raw rule to the fields an agent actually needs."""
    src = rule.get("source") or {}
    value = rule.get("value") or {}
    rec = {
        "id": rule.get("id"),
        "rule": rule.get("rule"),
        "topic": rule.get("topic"),
        "value": {
            "low": value.get("low"),
            "high": value.get("high"),
            "unit": value.get("unit"),
            "is_range": value.get("is_range", False),
        } if value else None,
        "value_source": rule.get("value_source"),
        "default_name": rule.get("default_name"),
        "stated_as": rule.get("stated_as"),
        "source": {
            "title": src.get("title"),
            "url": src.get("url"),
            "published": src.get("published"),
            "timestamp": src.get("timestamp"),
            "aging": bool(src.get("aging")),
            "timestamp_unverified": bool(src.get("timestamp_unverified")),
        },
    }
    if include_conflicts:
        rec["conflicts_with"] = conflicts_list(rule)
    return rec


def matches(rule, args):
    # Quality gates: exclude risky rules unless explicitly requested.
    src = rule.get("source") or {}
    if src.get("aging") and not args.include_aging:
        return False
    if src.get("timestamp_unverified") and not args.include_unverified:
        return False

    if args.id and rule.get("id") != args.id:
        return False
    if args.topic and rule.get("topic") != args.topic:
        return False
    if args.source_only and rule.get("value_source") != "source":
        return False
    if args.value_source and rule.get("value_source") != args.value_source:
        return False
    if args.conflicts and not (rule.get("conflicts_with") or []):
        return False

    if args.keyword:
        needles = [k.strip().lower() for k in args.keyword.split(",") if k.strip()]
        haystack = (str(rule.get("rule", "")) + " " + str(rule.get("stated_as", ""))).lower()
        if not any(n in haystack for n in needles):
            return False

    value = rule.get("value") or {}
    if args.unit:
        if (value.get("unit") or "").lower() != args.unit.lower():
            return False
    low, high = value.get("low"), value.get("high")
    if args.value_min is not None:
        if not isinstance(low, (int, float)) or low < args.value_min:
            return False
    if args.value_max is not None:
        if not isinstance(high, (int, float)) or high > args.value_max:
            return False

    return True


def print_stats(data):
    print("dataset metadata:")
    for key in ("schema_version", "id_version", "generated"):
        print(f"  {key}: {data.get(key)}")
    print("counts:")
    for key, val in (data.get("counts") or {}).items():
        if isinstance(val, dict):
            print(f"  {key}:")
            for sub, count in val.items():
                print(f"    {sub}: {count}")
        else:
            print(f"  {key}: {val}")
    print("notes:")
    for key, val in (data.get("notes") or {}).items():
        print(f"  {key}: {val}")


def print_human(records, total_matched):
    print(f"matched {total_matched} rule(s); showing {len(records)}")
    print("-" * 72)
    for i, r in enumerate(records, 1):
        v = r["value"] or {}
        value_str = "no numeric value"
        if v.get("low") is not None:
            value_str = f"{v['low']}"
            if v.get("high") is not None and v["high"] != v["low"]:
                value_str += f"-{v['high']}"
            value_str += f" {v.get('unit') or ''}".strip()
        flags = []
        if r["source"]["aging"]:
            flags.append("AGING")
        if r["source"]["timestamp_unverified"]:
            flags.append("TIMESTAMP_UNVERIFIED")
        if r["value_source"] == "default":
            flags.append("DEFAULT_OVERRIDABLE")
        if r["conflicts_with"]:
            flags.append("CONFLICT")
        print(f"{i}. [{r['topic']}] {r['rule']}")
        print(f"   value: {value_str} (source={r['value_source']}, stated={r['stated_as']})")
        print(f"   id: {r['id']}")
        print(f"   source: {r['source']['published']} | {r['source']['url']}")
        if flags:
            print(f"   flags: {', '.join(flags)}")
        for c in r["conflicts_with"]:
            print(f"   conflicts_with: {c['id']} | {c['reason']}")
        print()


def main():
    parser = argparse.ArgumentParser(
        description="Query 3D-printing design rules (machine-readable, provenance-attached).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--stats", action="store_true", help="show dataset metadata and counts, then exit")
    parser.add_argument("--id", help="exact rule id (stable across re-ingestion)")
    parser.add_argument("--topic", help="exact topic, e.g. modeling, tolerances, orientation, supports")
    parser.add_argument("--keyword", help="comma-separated keywords matched in rule text / stated_as")
    parser.add_argument("--value-min", type=float, help="minimum numeric low value (inclusive)")
    parser.add_argument("--value-max", type=float, help="maximum numeric high value (inclusive)")
    parser.add_argument("--unit", help="unit filter: mm, deg, xnozzle, pct")
    parser.add_argument("--value-source", choices=("source", "default", "none"), help="numeric provenance")
    parser.add_argument("--source-only", action="store_true", help="shortcut for --value-source source")
    parser.add_argument("--conflicts", action="store_true", help="only rules that have conflicts_with entries")
    parser.add_argument("--include-aging", action="store_true", help="include rules whose source is >3 years old")
    parser.add_argument("--include-unverified", action="store_true", help="include unverified timestamp citations")
    parser.add_argument("--limit", type=int, default=20, help="max records to display (default 20)")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of human-readable text")
    args = parser.parse_args()

    data = load_data()
    if args.stats:
        if args.json:
            print(json.dumps({"metadata": {k: data.get(k) for k in ("schema_version", "id_version", "generated")},
                              "counts": data.get("counts"), "notes": data.get("notes")},
                             ensure_ascii=False, indent=2))
        else:
            print_stats(data)
        return 0

    rules = data.get("rules") or []
    matched = [r for r in rules if matches(r, args)]
    total = len(matched)
    limited = matched[:max(0, args.limit)]

    if args.json:
        print(json.dumps({
            "matched": total,
            "shown": len(limited),
            "filters": {k: v for k, v in vars(args).items() if k not in ("stats", "json", "limit") and v not in (None, False)},
            "rules": [compact(r, include_conflicts=True) for r in limited],
        }, ensure_ascii=False, indent=2))
    else:
        print_human([compact(r, include_conflicts=True) for r in limited], total)

    if total == 0:
        print("No rule matched. Consider --include-aging / --include-unverified, or relax numeric filters.",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
