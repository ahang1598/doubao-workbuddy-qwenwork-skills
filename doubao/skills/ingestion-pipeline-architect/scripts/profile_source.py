#!/usr/bin/env python3
# profile_source.py — sample a source and emit source-profile.json (Phase 0 gate evidence)
#
# PURPOSE
#   Produce the deterministic Phase 0 artifact: inferred schema + types, row/byte
#   volume estimate, per-column null% and cardinality, candidate keys, a heuristic
#   update-pattern detection, and a PLACEHOLDER sla block (nulls) the human fills.
#   P0 cannot pass until the sla block is complete and update_pattern is not
#   "unknown" — this script supplies the facts; the gate is checked by the skill.
#
# USAGE
#   File source (no infra needed — preferred for evals):
#     profile_source.py --source-type csv     --path data.csv        --out source-profile.json
#     profile_source.py --source-type json    --path data.json       --out source-profile.json
#     profile_source.py --source-type parquet --path data.parquet    --out source-profile.json
#     profile_source.py --source-type api-sample --sample-file page.json --out source-profile.json
#
#   DB source (DSN read from env — NEVER a literal on the command line):
#     export ORDERS_REPLICA_DSN='postgresql://user:pw@host/db'   # you set this; not stored here
#     profile_source.py --source-type db --dsn-env ORDERS_REPLICA_DSN \
#                       --query 'SELECT * FROM public.orders LIMIT 10000' \
#                       --out source-profile.json
#
#   Common options:
#     --name <logical source name>   --sample-rows N (default 10000)
#     --schema-only   emit only {"fields":[...]} (the shape schema_diff.py reads)
#
# EXIT CODES
#   0  profile written
#   2  usage / input / missing-driver error
#   3  no candidate key column found (high-cardinality, low-null) — keying is unresolved
#
# SAFETY
#   - Credentials are read ONLY from the named environment variable (--dsn-env).
#     This script never embeds, prints, or persists the DSN/credentials.
#   - Read-only: it samples rows; it never writes to the source.
#   - Pure stdlib for csv/json. Parquet needs pyarrow; db needs a DB-API driver
#     (sqlite3 builtin; psycopg/psycopg2 if a postgres DSN). Missing drivers fail
#     with a clear message rather than a crash. No network beyond the DSN you give.

import argparse
import json
import os
import sys
from datetime import datetime, timezone


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def die(msg, code=2):
    sys.stderr.write("error: %s\n" % msg)
    sys.exit(code)


# ---------------------------------------------------------------------------
# Readers — each returns (rows: list[dict], note: str). Rows are dicts of
# {column: value}. Values keep native types where the format provides them.
# ---------------------------------------------------------------------------

def read_csv(path, limit):
    import csv
    rows = []
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for i, row in enumerate(reader):
                if i >= limit:
                    break
                rows.append(dict(row))
    except OSError as exc:
        die("cannot read CSV: %s" % exc)
    return rows, "csv DictReader, first %d rows" % len(rows)


def read_json(path, limit):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        die("cannot read JSON: %s" % exc)
    rows = _extract_records(data)
    return rows[:limit], "json records, first %d rows" % min(len(rows), limit)


def _extract_records(data):
    """Accept a top-level list, or an object wrapping a list (e.g. API 'data')."""
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    if isinstance(data, dict):
        for key in ("data", "results", "records", "items", "rows"):
            if isinstance(data.get(key), list):
                return [r for r in data[key] if isinstance(r, dict)]
        # Single object => single-row sample.
        return [data]
    return []


def read_parquet(path, limit):
    try:
        import pyarrow.parquet as pq  # type: ignore
    except ImportError:
        die("parquet requires the 'pyarrow' package (pip install pyarrow), "
            "or convert to CSV/JSON and use --source-type csv/json")
    try:
        table = pq.read_table(path)
    except Exception as exc:  # noqa: BLE001 - surface any pyarrow error clearly
        die("cannot read parquet: %s" % exc)
    rows = table.slice(0, limit).to_pylist()
    return rows, "parquet, first %d rows" % len(rows)


def read_db(dsn_env, query, limit):
    if not query:
        die("--query is required for --source-type db")
    dsn = os.environ.get(dsn_env)
    if not dsn:
        die("environment variable %s is not set; export your DSN there "
            "(it is never read from the command line or stored)" % dsn_env)
    driver = _pick_driver(dsn)
    conn = driver["connect"](dsn)
    try:
        cur = conn.cursor()
        cur.execute(query)
        col_names = [d[0] for d in cur.description]
        fetched = cur.fetchmany(limit)
        rows = [dict(zip(col_names, rec)) for rec in fetched]
    finally:
        conn.close()
    return rows, "db query via %s, %d rows" % (driver["name"], len(rows))


def _pick_driver(dsn):
    lowered = dsn.lower()
    if lowered.startswith("sqlite:") or lowered.endswith(".db") or lowered.endswith(".sqlite"):
        import sqlite3
        path = dsn.split("sqlite:", 1)[-1] or dsn
        return {"name": "sqlite3", "connect": lambda _d: sqlite3.connect(path)}
    if lowered.startswith(("postgres://", "postgresql://")):
        try:
            import psycopg  # type: ignore
            return {"name": "psycopg", "connect": lambda d: psycopg.connect(d)}
        except ImportError:
            pass
        try:
            import psycopg2  # type: ignore
            return {"name": "psycopg2", "connect": lambda d: psycopg2.connect(d)}
        except ImportError:
            die("postgres DSN requires 'psycopg' or 'psycopg2' "
                "(pip install psycopg[binary]); none is installed")
    die("unsupported DSN scheme; supported: sqlite:..., postgresql://...")


# ---------------------------------------------------------------------------
# Inference
# ---------------------------------------------------------------------------

def infer_physical_type(values):
    """Infer a coarse physical type from non-null sample values."""
    non_null = [v for v in values if v is not None and v != ""]
    if not non_null:
        return "string"
    kinds = set()
    for v in non_null:
        kinds.add(_value_kind(v))
    if kinds == {"int"}:
        return "int64"
    if kinds <= {"int", "float"}:
        return "float64"
    if kinds == {"bool"}:
        return "bool"
    if kinds == {"timestamp"}:
        return "timestamp"
    return "string"


def _value_kind(v):
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    if isinstance(v, str):
        s = v.strip()
        low = s.lower()
        if low in ("true", "false"):
            return "bool"
        if _looks_int(s):
            return "int"
        if _looks_float(s):
            return "float"
        if _looks_timestamp(s):
            return "timestamp"
        return "string"
    return "string"


def _looks_int(s):
    try:
        int(s)
        return True
    except ValueError:
        return False


def _looks_float(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def _looks_timestamp(s):
    # Cheap ISO-ish detector: digits + 'T'/'-'/':' and a plausible length.
    if len(s) < 8 or len(s) > 40:
        return False
    has_date = s[:4].isdigit() and "-" in s[:8]
    return has_date and (("T" in s) or (":" in s) or (len(s) == 10))


def infer_semantic_type(name, physical_type):
    lname = name.lower()
    if lname in ("id",) or lname.endswith("_id") or lname.endswith("id"):
        return "identifier"
    if physical_type == "timestamp" or lname.endswith(("_at", "_ts", "_time", "_date")):
        return "timestamp"
    if any(tok in lname for tok in ("amount", "price", "total", "cost", "cents", "balance")):
        return "amount"
    if lname in ("status", "state", "type", "kind", "category"):
        return "enum"
    return "value"


PII_HINTS = ("email", "phone", "ssn", "tax_id", "name", "address", "dob", "birth", "ip")


def looks_pii(name):
    lname = name.lower()
    return any(hint in lname for hint in PII_HINTS)


def profile_columns(rows):
    """Build the per-column schema block and collect key/timestamp signals."""
    if not rows:
        die("sample is empty; nothing to profile")
    columns = []
    seen = set()
    for row in rows:
        for k in row.keys():
            if k not in seen:
                seen.add(k)
                columns.append(k)

    n = len(rows)
    schema = []
    candidate_keys = []
    pii = []
    timestamp_cols = []

    for col in columns:
        values = [row.get(col) for row in rows]
        non_null = [v for v in values if v is not None and v != ""]
        null_count = n - len(non_null)
        null_pct = round(100.0 * null_count / n, 4)
        distinct = len({_hashable(v) for v in non_null})
        distinct_pct = round(100.0 * distinct / n, 4) if n else 0.0
        phys = infer_physical_type(values)
        sem = infer_semantic_type(col, phys)
        field = {
            "name": col,
            "physical_type": phys,
            "semantic_type": sem,
            "nullable": null_count > 0,
            "null_pct": null_pct,
            "distinct": distinct,
            "distinct_pct": distinct_pct,
            "example": non_null[0] if non_null else None,
        }
        if sem == "enum" and distinct <= 50:
            field["accepted_values"] = sorted({str(v) for v in non_null})
        schema.append(field)

        # Candidate key: high cardinality + low null.
        if distinct_pct >= 95.0 and null_pct <= 1.0:
            candidate_keys.append(col)
        if looks_pii(col):
            pii.append(col)
        if sem == "timestamp" or phys == "timestamp":
            timestamp_cols.append(col)

    return schema, columns, candidate_keys, pii, timestamp_cols


def _hashable(v):
    if isinstance(v, (list, dict)):
        return json.dumps(v, sort_keys=True, default=str)
    return v


def detect_update_pattern(columns, timestamp_cols):
    """Heuristic only — never authoritative. Records evidence + confidence."""
    lower = {c.lower() for c in columns}
    has_updated = any("updated" in c for c in lower)
    has_created = any(("created" in c) or ("inserted" in c) for c in lower)
    has_deleted = any(("deleted" in c) or ("is_deleted" in c) for c in lower)
    has_status = "status" in lower or "state" in lower

    if has_deleted:
        detected = "deletable"
        evidence = "deleted/is_deleted column present (soft-delete signal)"
        confidence = "medium"
    elif has_updated:
        detected = "updatable"
        evidence = "updated_at-style column present; rows likely mutate in place"
        confidence = "medium"
    elif has_created and not has_updated:
        detected = "insert-only"
        evidence = "created/inserted timestamp but no updated_at; append-shaped"
        confidence = "low"
    else:
        detected = "unknown"
        evidence = ("no created/updated/deleted signal in sample; resolve with source "
                    "owner or a two-snapshot diff before P0 can pass")
        confidence = "low"

    soft_delete_signal = "status (verify cancelled/deleted state)" if has_status else None
    return {
        "detected": detected,
        "evidence": evidence,
        "confidence": confidence,
        "soft_delete_signal": soft_delete_signal,
    }


def estimate_bytes_per_row(rows):
    sample = rows[: min(len(rows), 200)]
    if not sample:
        return 0
    total = sum(len(json.dumps(r, default=str)) for r in sample)
    return int(round(total / len(sample)))


def build_profile(args, rows, sample_note):
    schema, columns, candidate_keys, pii, timestamp_cols = profile_columns(rows)
    update_pattern = detect_update_pattern(columns, timestamp_cols)
    bytes_per_row = estimate_bytes_per_row(rows)
    n = len(rows)

    # Pick a watermark candidate: prefer an updated_* timestamp, else any timestamp.
    watermark = None
    for col in timestamp_cols:
        if "updated" in col.lower():
            watermark = col
            break
    if watermark is None and timestamp_cols:
        watermark = timestamp_cols[0]

    blockers = []
    if update_pattern["detected"] == "unknown" or update_pattern["confidence"] == "low":
        if update_pattern["detected"] == "unknown":
            blockers.append("update_pattern is unknown — resolve before P0 can pass")
    if not candidate_keys:
        blockers.append("no candidate key column found (high-cardinality, low-null)")

    idempotency_key = candidate_keys[0] if candidate_keys else None

    profile = {
        "schema_version": "1.0",
        "source": {
            "name": args.name or _default_name(args),
            "type": args.source_type,
            "connection": _connection_block(args),
            "profiled_at": now_iso(),
            "sample_rows": n,
            "sample_method": sample_note,
        },
        "schema": schema,
        "volume": {
            "rows_total_estimate": None,
            "rows_per_day_steady": None,
            "rows_per_day_peak": None,
            "updates_per_day_estimate": None,
            "bytes_per_row_estimate": bytes_per_row,
            "bytes_per_day_estimate": None,
            "backfill_rows_total": None,
            "_note": "row/day + total estimates require the human to supply true counts; "
                     "only bytes_per_row is measurable from the sample.",
        },
        "keys": {
            "candidate_keys": candidate_keys,
            "idempotency_key_recommended": idempotency_key,
            "composite_fallback": None,
        },
        "update_pattern": update_pattern,
        "watermark": {
            "candidate": watermark,
            "monotonic": None,
            "covers": "inserts_and_updates" if watermark and "updated" in (watermark or "").lower()
                      else "inserts_only" if watermark else None,
            "notes": "verify monotonicity and clock/replica lag before relying on this watermark",
        },
        "arrival": {
            "cadence": None,
            "ordering_guarantee": None,
            "delivery_semantics": None,
            "late_out_of_order": None,
        },
        "limits": {
            "rate_limit": None,
            "replica_lag_seconds": None,
            "replayable": None,
            "retention": None,
        },
        "pii": pii,
        "owner": {"team": None, "contact": None, "change_comms": None},
        # PLACEHOLDER sla — every dimension null. P0 stays FAIL until a human fills these.
        "sla": {
            "consumer": None,
            "freshness": {"max_staleness": None, "measured_as": None},
            "completeness": {"min_pct": None, "expected_basis": None, "tolerance_rows": None},
            "latency": {"max_extract_to_publish": None, "measured_as": None},
            "availability": {"target_pct": None, "window": None, "error_budget_min": None},
            "priority": None,
            "owner": None,
            "_note": "REQUIRED: fill every dimension with a real number. Any null fails P0.",
        },
        "blockers": blockers,
    }
    return profile, bool(candidate_keys)


def _default_name(args):
    if args.path:
        return os.path.splitext(os.path.basename(args.path))[0]
    if args.sample_file:
        return os.path.splitext(os.path.basename(args.sample_file))[0]
    return "unnamed_source"


def _connection_block(args):
    if args.source_type == "db":
        return {"method": "dsn-env", "dsn_var": args.dsn_env, "object": args.query}
    if args.source_type == "api-sample":
        return {"method": "sample-file", "path": args.sample_file}
    return {"method": "file", "path": args.path}


def get_rows(args):
    limit = args.sample_rows
    if args.source_type == "csv":
        _require(args.path, "--path")
        return read_csv(args.path, limit)
    if args.source_type == "json":
        _require(args.path, "--path")
        return read_json(args.path, limit)
    if args.source_type == "parquet":
        _require(args.path, "--path")
        return read_parquet(args.path, limit)
    if args.source_type == "api-sample":
        _require(args.sample_file, "--sample-file")
        return read_json(args.sample_file, limit)
    if args.source_type == "db":
        _require(args.dsn_env, "--dsn-env")
        return read_db(args.dsn_env, args.query, limit)
    die("unknown --source-type: %s" % args.source_type)


def _require(value, flag):
    if not value:
        die("%s is required for this --source-type" % flag)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Sample a source and emit source-profile.json (Phase 0 evidence)."
    )
    parser.add_argument("--source-type", required=True,
                        choices=["csv", "json", "parquet", "db", "api-sample"])
    parser.add_argument("--path", help="file path (csv/json/parquet)")
    parser.add_argument("--sample-file", help="pre-pulled API page (api-sample)")
    parser.add_argument("--dsn-env",
                        help="env var name holding the DSN (db) — value never on CLI")
    parser.add_argument("--query", help="SELECT to sample (db)")
    parser.add_argument("--name", help="logical source name")
    parser.add_argument("--sample-rows", type=int, default=10000,
                        help="max rows to sample (default 10000)")
    parser.add_argument("--schema-only", action="store_true",
                        help="emit only {\"fields\":[...]} for schema_diff baselining")
    parser.add_argument("--out", default="source-profile.json", help="output path")
    args = parser.parse_args(argv)

    rows, sample_note = get_rows(args)
    profile, has_key = build_profile(args, rows, sample_note)

    if args.schema_only:
        out_obj = {
            "fields": [
                {"name": f["name"], "type": f["physical_type"], "nullable": f["nullable"]}
                for f in profile["schema"]
            ]
        }
    else:
        out_obj = profile

    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out_obj, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    # Human summary to stderr; machine artifact to --out.
    sys.stderr.write(
        "profiled '%s': %d cols, %d sample rows, update_pattern=%s (%s), "
        "candidate_keys=%s -> %s\n"
        % (
            profile["source"]["name"],
            len(profile["schema"]),
            profile["source"]["sample_rows"],
            profile["update_pattern"]["detected"],
            profile["update_pattern"]["confidence"],
            profile["keys"]["candidate_keys"] or "NONE",
            args.out,
        )
    )
    if profile.get("blockers"):
        sys.stderr.write("blockers: %s\n" % "; ".join(profile["blockers"]))
    sys.stderr.write("reminder: sla block is a placeholder (all null) — fill it or P0 stays FAIL.\n")

    return 0 if has_key else 3


if __name__ == "__main__":
    sys.exit(main())
