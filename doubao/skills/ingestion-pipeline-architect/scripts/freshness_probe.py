#!/usr/bin/env python3
# freshness_probe.py — freshness + volume vs rolling baseline (Phase 7 gate evidence)
#
# PURPOSE
#   Check how stale the newest row is and whether this run's row volume is within
#   tolerance of a rolling BASELINE (not a static threshold — golden rule #6).
#   Emits a freshness-report.json + a tool-agnostic alert-config stub the tool
#   matrix maps to Airflow / monitoring. Optionally updates the rolling baseline.
#
# USAGE
#   File data (no infra — preferred for evals):
#     freshness_probe.py --data events.csv --timestamp-col loaded_at \
#                        --max-staleness 30m --baseline baselines.json \
#                        --baseline-key events.daily --out freshness-report.json
#
#   DB data (DSN from env; NEVER a literal on the CLI):
#     export WAREHOUSE_DSN='postgresql://user:pw@host/db'   # you set this
#     freshness_probe.py --dsn-env WAREHOUSE_DSN --table events \
#                        --timestamp-col loaded_at --max-staleness 30m \
#                        --baseline baselines.json --baseline-key events.daily
#
#   Update the rolling baseline with this run's count (after a clean load):
#     freshness_probe.py --data events.csv --timestamp-col loaded_at \
#                        --baseline baselines.json --baseline-key events.daily \
#                        --update-baseline --window 30
#
# VERDICTS
#   ok | stale | volume_anomaly   (worst wins: stale/volume_anomaly => exit 1)
#
# EXIT CODES
#   0  ok (fresh + volume within tolerance)
#   1  alert-worthy (stale and/or volume anomaly)
#   2  usage / input error
#
# SAFETY
#   - No network, no credentials embedded. DSN only via --dsn-env.
#   - Reads data + baseline; only writes the baseline when --update-baseline is
#     explicitly passed (otherwise read-only). Emits config; sends no alerts.
#   - Pure stdlib (json, datetime, statistics, csv).

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta


def now_utc():
    return datetime.now(timezone.utc)


def now_iso():
    return now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")


def die(msg, code=2):
    sys.stderr.write("error: %s\n" % msg)
    sys.exit(code)


def load_json(path, default=None):
    if not os.path.exists(path) and default is not None:
        return default
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        die("cannot read %s: %s" % (path, exc))


def parse_duration(text):
    s = str(text).strip().lower()
    m = re.match(r"^(\d+)\s*([smhd])$", s)
    if not m:
        die("bad duration %r (use forms like 30m, 2h, 1d)" % text)
    unit_seconds = {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)]
    return timedelta(seconds=int(m.group(1)) * unit_seconds)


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


def load_rows(args):
    if args.data:
        if args.data.lower().endswith(".csv"):
            import csv
            try:
                with open(args.data, newline="", encoding="utf-8") as fh:
                    return list(csv.DictReader(fh))
            except OSError as exc:
                die("cannot read CSV: %s" % exc)
        data = load_json(args.data)
        if isinstance(data, list):
            return [r for r in data if isinstance(r, dict)]
        if isinstance(data, dict):
            for key in ("data", "results", "records", "items", "rows"):
                if isinstance(data.get(key), list):
                    return data[key]
            return [data]
        die("JSON data must be a list or wrap one")
    if args.dsn_env:
        return _load_db(args.dsn_env, args.table)
    die("provide --data <file> or --dsn-env <ENV> --table <name>")


def _load_db(dsn_env, table):
    if not table or not re.match(r"^[A-Za-z0-9_.]+$", table):
        die("--table must be a bare identifier")
    dsn = os.environ.get(dsn_env)
    if not dsn:
        die("environment variable %s is not set (export your DSN there)" % dsn_env)
    lowered = dsn.lower()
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
        cur.execute("SELECT * FROM %s" % table)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, rec)) for rec in cur.fetchall()]
    finally:
        conn.close()


def compute_freshness(rows, ts_col):
    newest = None
    parsed = 0
    for r in rows:
        ts = parse_timestamp(r.get(ts_col))
        if ts:
            parsed += 1
            if newest is None or ts > newest:
                newest = ts
    if newest is None:
        return None, 0
    return newest, parsed


def volume_verdict(n, series, method, tolerance):
    """Return (anomaly: bool, detail: dict)."""
    if len(series) < 2:
        return False, {"rows": n, "note": "no baseline yet; volume check skipped"}
    import statistics
    mean = statistics.fmean(series)
    if method == "zscore":
        sd = statistics.pstdev(series) or 1e-9
        z = (n - mean) / sd
        return abs(z) > tolerance, {"rows": n, "baseline_mean": round(mean, 2),
                                    "zscore": round(z, 3), "max_zscore": tolerance}
    # percentage delta
    delta = abs(n - mean) / (mean or 1e-9) * 100.0
    return delta > tolerance, {"rows": n, "baseline_mean": round(mean, 2),
                               "pct_delta": round(delta, 2), "max_pct": tolerance}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Freshness + volume vs rolling baseline (Phase 7 evidence)."
    )
    parser.add_argument("--data", help="dataset file (csv/json)")
    parser.add_argument("--dsn-env", help="env var holding the DSN (db)")
    parser.add_argument("--table", help="table name (db)")
    parser.add_argument("--timestamp-col", required=True,
                        help="column holding the freshness timestamp")
    parser.add_argument("--max-staleness", default="1d",
                        help="max acceptable lag (e.g. 30m, 2h, 1d)")
    parser.add_argument("--baseline", help="baselines.json (rolling stats)")
    parser.add_argument("--baseline-key", help="key inside baselines.json for this dataset")
    parser.add_argument("--volume-method", choices=["zscore", "pct_delta"], default="zscore")
    parser.add_argument("--volume-tolerance", type=float, default=3.0,
                        help="zscore cap (default 3.0) or pct cap if --volume-method pct_delta")
    parser.add_argument("--update-baseline", action="store_true",
                        help="OPT-IN: append this run's count to the rolling baseline")
    parser.add_argument("--window", type=int, default=30,
                        help="rolling window size to keep when --update-baseline")
    parser.add_argument("--out", default="freshness-report.json", help="report output path")
    args = parser.parse_args(argv)

    rows = load_rows(args)
    newest, parsed = compute_freshness(rows, args.timestamp_col)
    max_stale = parse_duration(args.max_staleness)

    baselines = {}
    series = []
    if args.baseline:
        baselines = load_json(args.baseline, default={})
        if args.baseline_key:
            series = (baselines.get(args.baseline_key, {}) or {}).get("row_counts", []) or []

    n = len(rows)

    # Freshness verdict
    if newest is None:
        stale = True
        lag_seconds = None
        fresh_detail = {"error": "no parseable timestamps in %s" % args.timestamp_col}
    else:
        lag_seconds = int((now_utc() - newest).total_seconds())
        stale = lag_seconds > max_stale.total_seconds()
        fresh_detail = {"newest": newest.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "lag_seconds": lag_seconds,
                        "max_staleness_seconds": int(max_stale.total_seconds())}

    # Volume verdict
    vol_anomaly, vol_detail = volume_verdict(n, series, args.volume_method, args.volume_tolerance)

    if stale:
        verdict = "stale"
    elif vol_anomaly:
        verdict = "volume_anomaly"
    else:
        verdict = "ok"
    exit_code = 0 if verdict == "ok" else 1

    # Tool-agnostic alert-config stub (tool matrix maps it to Airflow/monitoring).
    alert_config = {
        "metric": "freshness_and_volume",
        "dataset": args.baseline_key or args.table or args.data,
        "freshness": {"timestamp_column": args.timestamp_col,
                      "max_staleness": args.max_staleness},
        "volume": {"method": args.volume_method, "tolerance": args.volume_tolerance,
                   "baseline_source": args.baseline, "baseline_key": args.baseline_key},
        "alert_on": ["stale", "volume_anomaly"],
        "note": "baseline-driven; do not replace with a static row-count threshold "
                "where volume legitimately varies (golden rule #6)",
    }

    report = {
        "ran_at": now_iso(),
        "rows_evaluated": n,
        "timestamps_parsed": parsed,
        "verdict": verdict,
        "exit_code": exit_code,
        "freshness": fresh_detail,
        "volume": vol_detail,
        "alert_config_stub": alert_config,
    }

    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    # Optionally update the rolling baseline (explicit opt-in; only mutation path).
    if args.update_baseline:
        if not (args.baseline and args.baseline_key):
            die("--update-baseline requires --baseline and --baseline-key")
        entry = baselines.setdefault(args.baseline_key, {})
        counts = entry.setdefault("row_counts", [])
        counts.append(n)
        del counts[: max(0, len(counts) - args.window)]
        entry["updated_at"] = now_iso()
        tmp = args.baseline + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(baselines, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, args.baseline)
        sys.stderr.write("baseline %s[%s] updated; window now %d sample(s)\n"
                         % (args.baseline, args.baseline_key, len(counts)))

    sys.stderr.write("freshness verdict: %s (lag=%ss, rows=%d) -> %s [exit %d]\n"
                     % (verdict.upper(),
                        lag_seconds if lag_seconds is not None else "?",
                        n, args.out, exit_code))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
