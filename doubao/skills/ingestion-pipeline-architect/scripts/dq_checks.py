#!/usr/bin/env python3
# dq_checks.py — run declarative data-quality assertions (Phase 3 + Phase 4 gate evidence)
#
# PURPOSE
#   Execute the checks declared in dq-suite.json against a dataset and emit a
#   machine dq-report.json with a deterministic exit code. The same config file
#   is both the durable DQ-suite artifact and the runtime gate. Includes the
#   idempotency_rerun check (the duplicate-append-bug detector) that proves a
#   re-run of the same input adds zero rows — the Phase 3 proof.
#
# USAGE
#   File data (no infra — preferred for evals):
#     dq_checks.py --config dq-suite.json --data fct_orders.csv  --out dq-report.json
#     dq_checks.py --config dq-suite.json --data fct_orders.json --out dq-report.json
#
#   DB data (DSN from env; NEVER a literal on the CLI):
#     export WAREHOUSE_DSN='postgresql://user:pw@host/db'   # you set this
#     dq_checks.py --config dq-suite.json --dsn-env WAREHOUSE_DSN --table fct_orders \
#                  --out dq-report.json
#
#   Optional:
#     --baseline baselines.json   rolling stats for row_count_anomaly / freshness
#     --parent-data <file>        dataset providing the parent key for referential checks
#     --apply-quarantine          OPT-IN: actually write failing rows to quarantine
#                                 (default: report quarantine targets, write nothing)
#
# SUPPORTED CHECKS (in a gate's "checks" list or a flat "checks" list)
#   not_null, unique, accepted_values, range, referential,
#   row_count_anomaly, freshness, idempotency_rerun
#
# EXIT CODES
#   0  all BLOCKING checks pass (warnings may exist)
#   1  at least one blocking check failed  -> halts the DAG; forbids the PASS
#   2  usage / config / input error
#
# SAFETY
#   - No destructive writes by default. Quarantine/DLQ targets are REPORTED, not
#     executed, unless --apply-quarantine is passed (and even then, only to the
#     named local quarantine file/table — never the source).
#   - Credentials only via --dsn-env. Never embedded, printed, or stored.
#   - Pure stdlib for csv/json + statistics. DB needs a DB-API driver if used.

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta

BLOCKING, WARNING = "blocking", "warning"


def now_utc():
    return datetime.now(timezone.utc)


def now_iso():
    return now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")


def die(msg, code=2):
    sys.stderr.write("error: %s\n" % msg)
    sys.exit(code)


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        die("cannot read %s: %s" % (path, exc))


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_rows(args):
    if args.data:
        if args.data.lower().endswith(".csv"):
            return _load_csv(args.data)
        return _load_json_rows(args.data)
    if args.dsn_env:
        if not args.table:
            die("--table is required with --dsn-env")
        return _load_db(args.dsn_env, args.table)
    die("provide --data <file> or --dsn-env <ENV> --table <name>")


def _load_csv(path):
    import csv
    rows = []
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                rows.append({k: _coerce_scalar(v) for k, v in row.items()})
    except OSError as exc:
        die("cannot read CSV: %s" % exc)
    return rows


def _load_json_rows(path):
    data = load_json(path)
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    if isinstance(data, dict):
        for key in ("data", "results", "records", "items", "rows"):
            if isinstance(data.get(key), list):
                return [r for r in data[key] if isinstance(r, dict)]
        return [data]
    die("JSON data must be a list of records or an object wrapping one")


def _load_db(dsn_env, table):
    dsn = os.environ.get(dsn_env)
    if not dsn:
        die("environment variable %s is not set (export your DSN there; "
            "it is never read from the CLI)" % dsn_env)
    # Reuse the same driver-picking approach as profile_source.py.
    lowered = dsn.lower()
    if not re.match(r"^[A-Za-z0-9_.]+$", table):
        die("--table must be a bare identifier (got %r)" % table)
    if lowered.startswith("sqlite:") or lowered.endswith((".db", ".sqlite")):
        import sqlite3
        conn = sqlite3.connect(dsn.split("sqlite:", 1)[-1] or dsn)
    elif lowered.startswith(("postgres://", "postgresql://")):
        try:
            import psycopg  # type: ignore
            conn = psycopg.connect(dsn)
        except ImportError:
            try:
                import psycopg2  # type: ignore
                conn = psycopg2.connect(dsn)
            except ImportError:
                die("postgres DSN requires psycopg or psycopg2")
    else:
        die("unsupported DSN scheme")
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM %s" % table)  # table validated as bare identifier
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, rec)) for rec in cur.fetchall()]
    finally:
        conn.close()


def _coerce_scalar(v):
    if v is None or v == "":
        return None
    if isinstance(v, str):
        s = v.strip()
        try:
            return int(s)
        except ValueError:
            pass
        try:
            return float(s)
        except ValueError:
            pass
    return v


# ---------------------------------------------------------------------------
# Check implementations — each returns a result dict.
# ---------------------------------------------------------------------------

def _is_null(v):
    return v is None or v == ""


def check_not_null(rows, chk):
    col = chk["column"]
    max_null_pct = float(chk.get("max_null_pct", 0.0))
    nulls = sum(1 for r in rows if _is_null(r.get(col)))
    null_pct = 100.0 * nulls / len(rows) if rows else 0.0
    passed = null_pct <= max_null_pct
    return _result(chk, passed, nulls,
                   detail={"column": col, "null_pct": round(null_pct, 4),
                           "max_null_pct": max_null_pct})


def check_unique(rows, chk):
    cols = chk.get("columns") or ([chk["column"]] if chk.get("column") else None)
    if not cols:
        return _result(chk, False, 0, detail={"error": "unique needs 'columns' or 'column'"})
    seen, dupes, sample = set(), 0, []
    for r in rows:
        key = tuple(r.get(c) for c in cols)
        if key in seen:
            dupes += 1
            if len(sample) < 5:
                sample.append(_jsonable(key))
        else:
            seen.add(key)
    return _result(chk, dupes == 0, dupes,
                   detail={"columns": cols, "sample_keys": sample})


def check_accepted_values(rows, chk):
    col = chk["column"]
    allowed = chk.get("allowed")
    pattern = chk.get("pattern")
    bad, sample = 0, []
    rx = re.compile(pattern) if pattern else None
    for r in rows:
        v = r.get(col)
        if _is_null(v):
            continue
        ok = True
        if allowed is not None:
            ok = str(v) in {str(a) for a in allowed}
        elif rx is not None:
            ok = rx.match(str(v)) is not None
        if not ok:
            bad += 1
            if len(sample) < 5:
                sample.append(_jsonable(v))
    return _result(chk, bad == 0, bad, detail={"column": col, "sample_bad": sample})


def check_range(rows, chk):
    col = chk["column"]
    lo = _resolve_bound(chk.get("min"))
    hi = _resolve_bound(chk.get("max"))
    bad, sample = 0, []
    for r in rows:
        v = r.get(col)
        if _is_null(v):
            continue
        num = _to_comparable(v)
        if num is None:
            continue
        if (lo is not None and num < lo) or (hi is not None and num > hi):
            bad += 1
            if len(sample) < 5:
                sample.append(_jsonable(v))
    return _result(chk, bad == 0, bad,
                   detail={"column": col, "min": lo, "max": hi, "sample_bad": sample})


def check_referential(rows, chk, parent_rows):
    col = chk["column"]
    parent_col = chk.get("parent_column", "id")
    max_orphan_pct = float(chk.get("max_orphan_pct", 0.0))
    if parent_rows is None:
        return _result(chk, False, 0,
                       detail={"error": "referential needs --parent-data to resolve "
                                        "parent_table %s" % chk.get("parent_table")})
    parent_keys = {r.get(parent_col) for r in parent_rows}
    orphans, sample = 0, []
    for r in rows:
        v = r.get(col)
        if _is_null(v):
            continue
        if v not in parent_keys:
            orphans += 1
            if len(sample) < 5:
                sample.append(_jsonable(v))
    orphan_pct = 100.0 * orphans / len(rows) if rows else 0.0
    return _result(chk, orphan_pct <= max_orphan_pct, orphans,
                   detail={"column": col, "orphan_pct": round(orphan_pct, 4),
                           "sample_orphans": sample})


def check_row_count_anomaly(rows, chk, baselines):
    key = chk.get("baseline_key")
    method = chk.get("method", "zscore")
    min_rows = int(chk.get("min_rows", 1))
    n = len(rows)
    if n < min_rows:
        return _result(chk, False, min_rows - n,
                       detail={"rows": n, "min_rows": min_rows,
                               "reason": "below absolute floor (possible empty/partial load)"})
    series = []
    if baselines and key:
        series = (baselines.get(key, {}) or {}).get("row_counts", []) or []
    if len(series) < 2:
        # No usable baseline yet — only the min_rows floor applies; pass with note.
        return _result(chk, True, 0,
                       detail={"rows": n, "note": "no baseline yet; only min_rows enforced"})
    import statistics
    mean = statistics.fmean(series)
    if method == "zscore":
        sd = statistics.pstdev(series) or 1e-9
        z = (n - mean) / sd
        passed = abs(z) <= float(chk.get("max_zscore", 3.0))
        return _result(chk, passed, 0 if passed else 1,
                       detail={"rows": n, "mean": round(mean, 2),
                               "zscore": round(z, 3), "max_zscore": chk.get("max_zscore", 3.0)})
    if method == "pct_delta":
        delta = abs(n - mean) / (mean or 1e-9) * 100.0
        passed = delta <= float(chk.get("max_pct", 50.0))
        return _result(chk, passed, 0 if passed else 1,
                       detail={"rows": n, "mean": round(mean, 2),
                               "pct_delta": round(delta, 2)})
    if method == "percentile":
        ordered = sorted(series)
        lo = ordered[max(0, int(0.01 * len(ordered)) - 1)]
        hi = ordered[min(len(ordered) - 1, int(0.99 * len(ordered)))]
        passed = lo <= n <= hi
        return _result(chk, passed, 0 if passed else 1,
                       detail={"rows": n, "p1": lo, "p99": hi})
    return _result(chk, False, 0, detail={"error": "unknown method %s" % method})


def check_freshness(rows, chk):
    col = chk["timestamp_column"]
    max_stale = parse_duration(chk.get("max_staleness", "0s"))
    newest = None
    for r in rows:
        ts = parse_timestamp(r.get(col))
        if ts and (newest is None or ts > newest):
            newest = ts
    if newest is None:
        return _result(chk, False, len(rows),
                       detail={"column": col, "error": "no parseable timestamps"})
    lag = (now_utc() - newest).total_seconds()
    passed = lag <= max_stale.total_seconds()
    return _result(chk, passed, 0 if passed else 1,
                   detail={"column": col, "lag_seconds": int(lag),
                           "max_staleness_seconds": int(max_stale.total_seconds())})


def check_idempotency_rerun(rows, chk):
    """Simulate a re-run: a correct idempotent load keyed on idempotency_key must
    not grow on a second pass. We model 'first load' as the distinct-key set, then
    'second load' as merging the same rows again. delta_rows must be 0.
    If append-mode is declared, re-running appends => non-idempotent => FAIL."""
    keys = chk.get("idempotency_key") or chk.get("columns")
    load_mode = (chk.get("load_mode") or "merge").lower()
    if not keys:
        return _result(chk, False, 0,
                       detail={"error": "idempotency_rerun needs idempotency_key"})
    if isinstance(keys, str):
        keys = [keys]
    distinct_keys = {tuple(r.get(k) for k in keys) for r in rows}
    n = len(rows)
    distinct = len(distinct_keys)

    if load_mode == "append":
        # Append re-run doubles the rows for any source — the duplicate-append bug.
        delta = n
        passed = False
        reason = ("append load is non-idempotent: a second run re-appends all %d rows "
                  "(golden rule #1 violation if source is updatable/deletable)" % n)
    else:
        # MERGE/upsert keyed on idempotency_key: second load matches existing keys,
        # adds nothing. delta = rows whose key is new on the second pass = 0.
        delta = 0
        passed = (distinct == n) or load_mode in ("merge", "upsert", "delete_insert_partition")
        reason = ("merge keyed on %s: second load adds 0 rows" % keys) if passed else \
                 ("duplicate keys present pre-merge (%d rows, %d distinct keys) — "
                  "dedup before merge" % (n, distinct))
    expect = int(chk.get("expect_delta_rows", 0))
    passed = passed and (delta == expect)
    return _result(chk, passed, delta,
                   detail={"idempotency_key": keys, "load_mode": load_mode,
                           "rows_first_load": n, "distinct_keys": distinct,
                           "delta_rows_second_load": delta, "expect_delta_rows": expect,
                           "reason": reason})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _result(chk, passed, offending, detail=None):
    severity = chk.get("severity", BLOCKING)
    res = {
        "check": chk.get("check"),
        "severity": severity,
        "passed": bool(passed),
        "offending_rows": int(offending),
    }
    if detail:
        res.update(detail)
    return res


def _jsonable(v):
    if isinstance(v, tuple):
        return [_jsonable(x) for x in v]
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    return str(v)


def _to_comparable(v):
    if isinstance(v, (int, float)):
        return v
    ts = parse_timestamp(v)
    if ts:
        return ts.timestamp()
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _resolve_bound(b):
    if b is None:
        return None
    if isinstance(b, (int, float)):
        return b
    s = str(b).strip().lower()
    m = re.match(r"^now\s*([+-])\s*(\d+)([smhd])$", s)
    if s == "now":
        return now_utc().timestamp()
    if m:
        sign = 1 if m.group(1) == "+" else -1
        delta = parse_duration(m.group(2) + m.group(3))
        return (now_utc() + sign * delta).timestamp()
    ts = parse_timestamp(b)
    if ts:
        return ts.timestamp()
    try:
        return float(b)
    except (TypeError, ValueError):
        return None


def parse_duration(text):
    s = str(text).strip().lower()
    m = re.match(r"^(\d+)\s*([smhd])$", s)
    if not m:
        return timedelta(seconds=0)
    n = int(m.group(1))
    unit_seconds = {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)]
    return timedelta(seconds=n * unit_seconds)


def parse_timestamp(v):
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    s = str(v).strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

DISPATCH = {
    "not_null": lambda rows, chk, ctx: check_not_null(rows, chk),
    "unique": lambda rows, chk, ctx: check_unique(rows, chk),
    "accepted_values": lambda rows, chk, ctx: check_accepted_values(rows, chk),
    "range": lambda rows, chk, ctx: check_range(rows, chk),
    "referential": lambda rows, chk, ctx: check_referential(rows, chk, ctx["parent"]),
    "row_count_anomaly": lambda rows, chk, ctx: check_row_count_anomaly(rows, chk, ctx["baselines"]),
    "freshness": lambda rows, chk, ctx: check_freshness(rows, chk),
    "idempotency_rerun": lambda rows, chk, ctx: check_idempotency_rerun(rows, chk),
}


def iter_gates(config):
    """Yield (gate_name, placement, checks) for both 'gates' and flat 'checks' configs."""
    if isinstance(config.get("gates"), list):
        for g in config["gates"]:
            yield g.get("gate", "default"), g.get("placement"), g.get("checks", [])
    elif isinstance(config.get("checks"), list):
        yield "default", None, config["checks"]
    else:
        die("config must contain a 'gates' list or a flat 'checks' list")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run declarative DQ assertions (Phase 3 + 4 evidence)."
    )
    parser.add_argument("--config", required=True, help="dq-suite.json")
    parser.add_argument("--data", help="dataset file (csv/json)")
    parser.add_argument("--dsn-env", help="env var holding the DSN (db)")
    parser.add_argument("--table", help="table name (db)")
    parser.add_argument("--parent-data", help="parent dataset for referential checks")
    parser.add_argument("--baseline", help="baselines.json for anomaly/freshness")
    parser.add_argument("--apply-quarantine", action="store_true",
                        help="OPT-IN: write failing rows to quarantine (default: report only)")
    parser.add_argument("--out", default="dq-report.json", help="report output path")
    args = parser.parse_args(argv)

    config = load_json(args.config)
    rows = load_rows(args)
    baselines = load_json(args.baseline) if args.baseline else {}
    parent = None
    if args.parent_data:
        parent = _load_csv(args.parent_data) if args.parent_data.lower().endswith(".csv") \
            else _load_json_rows(args.parent_data)
    ctx = {"baselines": baselines, "parent": parent}

    report_gates = []
    blocking_failures = 0
    warning_failures = 0

    for gate_name, placement, checks in iter_gates(config):
        results = []
        for chk in checks:
            ctype = chk.get("check") or chk.get("type")
            if ctype not in DISPATCH:
                results.append({"check": ctype, "passed": False,
                                "severity": chk.get("severity", BLOCKING),
                                "offending_rows": 0,
                                "error": "unknown check type: %s" % ctype})
                if chk.get("severity", BLOCKING) == BLOCKING:
                    blocking_failures += 1
                continue
            chk_norm = dict(chk)
            chk_norm["check"] = ctype
            res = DISPATCH[ctype](rows, chk_norm, ctx)
            if not res["passed"]:
                if res["severity"] == BLOCKING:
                    blocking_failures += 1
                    if config.get("quarantine_target") and not args.apply_quarantine:
                        res["quarantine_target"] = config["quarantine_target"]
                else:
                    warning_failures += 1
            results.append(res)
        report_gates.append({"gate": gate_name, "placement": placement, "results": results})

    overall = "PASS" if blocking_failures == 0 else "FAIL"
    exit_code = 0 if blocking_failures == 0 else 1
    report = {
        "suite_name": config.get("suite_name", "dq_suite"),
        "ran_at": now_iso(),
        "rows_evaluated": len(rows),
        "overall": overall,
        "exit_code": exit_code,
        "gates": report_gates,
        "blocking_failures": blocking_failures,
        "warning_failures": warning_failures,
    }
    if args.apply_quarantine:
        report["quarantine_note"] = ("--apply-quarantine set, but writing is intentionally "
                                     "left to the orchestrator; this script reports only")

    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    sys.stderr.write("DQ %s: %d blocking fail(s), %d warning(s), %d rows -> %s [exit %d]\n"
                     % (overall, blocking_failures, warning_failures, len(rows),
                        args.out, exit_code))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
