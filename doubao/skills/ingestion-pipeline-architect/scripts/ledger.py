#!/usr/bin/env python3
# ledger.py — init / append / show the append-only pipeline ledger (.pipeline-ledger.json)
#
# PURPOSE
#   Operationalizes golden rule #8 ("the ledger is the source of truth") and the
#   invariant "no PASS without gate_evidence". This is the deterministic backbone
#   the skill uses to record phase-gate verdicts. Scripts write gate_evidence;
#   this tool enforces that a phase cannot flip to PASS without it, never rewrites
#   history (prior evidence is pushed to evidence_history), and refuses to mark a
#   phase PASS while a lower-id phase is not PASS (no phase out of order).
#
# USAGE
#   Initialize a new ledger (PENDING for all phases):
#     ledger.py init --name <pipeline> [--sources a,b] [--sinks x,y] \
#                    [--ledger .pipeline-ledger.json] [--force]
#
#   Record a verdict for a phase (status comes from you, evidence from a script):
#     ledger.py set --phase P3 --status PASS \
#                   --evidence-file dq-report.json \
#                   [--evidence '<inline json or text>'] \
#                   [--artifact load-semantics/raw.customers.json] \
#                   [--checked-by dq_checks.py] [--ledger .pipeline-ledger.json]
#
#   Show current state (human summary to stdout):
#     ledger.py show [--ledger .pipeline-ledger.json] [--json]
#
#   Verify invariants (exit non-zero if violated — usable as a CI gate):
#     ledger.py verify [--ledger .pipeline-ledger.json]
#
# EXIT CODES
#   0  success / all invariants hold
#   1  refused: would violate an invariant (e.g. PASS without evidence, out-of-order)
#   2  usage / file error
#
# SAFETY
#   - No network, no credentials. Pure stdlib (json, argparse, datetime).
#   - Never rewrites history: re-setting a phase moves the old evidence into
#     evidence_history. `init` refuses to clobber an existing ledger unless --force.
#   - Reads/writes only the single --ledger file you name.

import argparse
import json
import os
import sys
from datetime import datetime, timezone

PHASES = [
    ("P0", "Source & Sink Profiling", "normal"),
    ("P1", "Extraction Strategy", "normal"),
    ("P2", "Schema Contracts & Evolution", "normal"),
    ("P3", "Idempotency & Load Semantics", "hard"),
    ("P4", "Data-Quality Gates", "hard"),
    ("P5", "Orchestration & Dependencies", "normal"),
    ("P6", "Backfill & Reprocessing", "hard"),
    ("P7", "Observability & Lineage", "normal"),
    ("P8", "Production-Readiness Audit", "normal"),
]

# Seed failure-mode catalog (Phase 8 marquee artifact starts here).
FAILURE_MODES = [
    "schema_drift",
    "duplicate_rows",
    "bad_data_poisoning",
    "stale_data",
    "late_out_of_order",
    "unsafe_backfill",
    "dag_dependency_error",
    "rate_limit_extract_failure",
    "cost_blowout",
]

VALID_STATUS = {"PENDING", "PASS", "FAIL"}


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def split_csv(value):
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def load_ledger(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        sys.stderr.write("error: ledger not found: %s (run `ledger.py init` first)\n" % path)
        sys.exit(2)
    except json.JSONDecodeError as exc:
        sys.stderr.write("error: ledger is not valid JSON: %s\n" % exc)
        sys.exit(2)


def write_ledger(path, ledger):
    ledger["updated_at"] = now_iso()
    # Write to a temp file then rename — avoids a half-written ledger on crash.
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def cmd_init(args):
    if os.path.exists(args.ledger) and not args.force:
        sys.stderr.write(
            "refused: %s already exists (use --force to reinitialize; "
            "history is the source of truth)\n" % args.ledger
        )
        sys.exit(1)
    ts = now_iso()
    ledger = {
        "$schema_version": "1.0",
        "pipeline_name": args.name,
        "created_at": ts,
        "updated_at": ts,
        "sources": split_csv(args.sources),
        "sinks": split_csv(args.sinks),
        "phases": [
            {
                "id": pid,
                "name": pname,
                "status": "PENDING",
                "gate_hardness": hardness,
                "gate_evidence": None,
                "artifact_path": None,
                "checked_by": None,
                "checked_at": None,
                "evidence_history": [],
            }
            for pid, pname, hardness in PHASES
        ],
        "failure_modes": [
            {
                "class": fm,
                "covered": False,
                "covering_artifact": None,
                "residual_risk": None,
                "owner": None,
            }
            for fm in FAILURE_MODES
        ],
        "slas": [],
    }
    write_ledger(args.ledger, ledger)
    sys.stdout.write("initialized ledger %s for pipeline '%s' (9 phases PENDING)\n"
                     % (args.ledger, args.name))
    return 0


def find_phase(ledger, phase_id):
    for phase in ledger["phases"]:
        if phase["id"] == phase_id:
            return phase
    sys.stderr.write("error: unknown phase id '%s' (expected P0..P8)\n" % phase_id)
    sys.exit(2)


def resolve_evidence(args):
    """Return an evidence object/string from --evidence-file or --evidence."""
    if args.evidence_file:
        try:
            with open(args.evidence_file, "r", encoding="utf-8") as fh:
                raw = fh.read()
        except OSError as exc:
            sys.stderr.write("error: cannot read --evidence-file: %s\n" % exc)
            sys.exit(2)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw.strip()
    if args.evidence:
        try:
            return json.loads(args.evidence)
        except json.JSONDecodeError:
            return args.evidence
    return None


def cmd_set(args):
    ledger = load_ledger(args.ledger)
    status = args.status.upper()
    if status not in VALID_STATUS:
        sys.stderr.write("error: --status must be one of %s\n" % ", ".join(sorted(VALID_STATUS)))
        sys.exit(2)

    phase = find_phase(ledger, args.phase.upper())
    evidence = resolve_evidence(args)

    # Invariant: no PASS without evidence.
    if status == "PASS" and not evidence:
        sys.stderr.write(
            "refused: cannot set %s=PASS without gate_evidence "
            "(supply --evidence-file or --evidence). Golden rule #8.\n" % phase["id"]
        )
        sys.exit(1)

    # Invariant: no phase out of order — every lower-id phase must already be PASS.
    if status == "PASS":
        order = [p["id"] for p in ledger["phases"]]
        idx = order.index(phase["id"])
        not_pass = [
            ledger["phases"][i]["id"]
            for i in range(idx)
            if ledger["phases"][i]["status"] != "PASS"
        ]
        if not_pass:
            sys.stderr.write(
                "refused: cannot set %s=PASS while prior phase(s) not PASS: %s. "
                "Return to the lowest non-PASS phase.\n" % (phase["id"], ", ".join(not_pass))
            )
            sys.exit(1)

    # Append-then-update: archive any existing evidence before overwriting.
    if phase.get("gate_evidence") is not None:
        phase.setdefault("evidence_history", []).append(
            {
                "status": phase.get("status"),
                "gate_evidence": phase.get("gate_evidence"),
                "checked_by": phase.get("checked_by"),
                "checked_at": phase.get("checked_at"),
            }
        )

    phase["status"] = status
    phase["gate_evidence"] = evidence
    if args.artifact:
        phase["artifact_path"] = args.artifact
    phase["checked_by"] = args.checked_by or "structural-check"
    phase["checked_at"] = now_iso()

    write_ledger(args.ledger, ledger)
    sys.stdout.write("%s -> %s (checked_by=%s)\n"
                     % (phase["id"], status, phase["checked_by"]))
    return 0


def check_invariants(ledger):
    """Return a list of invariant-violation strings (empty == healthy)."""
    problems = []
    phases = ledger.get("phases", [])
    for phase in phases:
        if phase.get("status") == "PASS" and not phase.get("gate_evidence"):
            problems.append("%s is PASS but has no gate_evidence" % phase["id"])
    # No phase out of order: a PASS may not sit above a non-PASS.
    seen_non_pass = None
    for phase in phases:
        if phase.get("status") != "PASS":
            if seen_non_pass is None:
                seen_non_pass = phase["id"]
        elif seen_non_pass is not None:
            problems.append(
                "%s is PASS but earlier phase %s is not PASS (out of order)"
                % (phase["id"], seen_non_pass)
            )
    return problems


def cmd_verify(args):
    ledger = load_ledger(args.ledger)
    problems = check_invariants(ledger)
    if problems:
        sys.stderr.write("LEDGER INVARIANTS VIOLATED:\n")
        for problem in problems:
            sys.stderr.write("  - %s\n" % problem)
        return 1
    sys.stdout.write("ledger invariants hold (%s)\n" % args.ledger)
    return 0


def cmd_show(args):
    ledger = load_ledger(args.ledger)
    if args.json:
        json.dump(ledger, sys.stdout, indent=2, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0
    sys.stdout.write("pipeline: %s\n" % ledger.get("pipeline_name", "?"))
    sys.stdout.write("sources : %s\n" % ", ".join(ledger.get("sources", []) or ["-"]))
    sys.stdout.write("sinks   : %s\n" % ", ".join(ledger.get("sinks", []) or ["-"]))
    sys.stdout.write("updated : %s\n" % ledger.get("updated_at", "?"))
    sys.stdout.write("\nphase  status   hard  checked_by            artifact\n")
    sys.stdout.write("-----  -------  ----  --------------------  --------\n")
    for phase in ledger.get("phases", []):
        sys.stdout.write(
            "%-5s  %-7s  %-4s  %-20s  %s\n"
            % (
                phase["id"],
                phase.get("status", "?"),
                "Y" if phase.get("gate_hardness") == "hard" else "-",
                (phase.get("checked_by") or "-")[:20],
                phase.get("artifact_path") or "-",
            )
        )
    covered = sum(1 for fm in ledger.get("failure_modes", []) if fm.get("covered"))
    total = len(ledger.get("failure_modes", []))
    sys.stdout.write("\nfailure-mode coverage: %d/%d covered\n" % (covered, total))
    problems = check_invariants(ledger)
    if problems:
        sys.stdout.write("WARNING: %d invariant violation(s); run `ledger.py verify`\n"
                         % len(problems))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        description="Append-only pipeline ledger: init / set / show / verify."
    )
    parser.add_argument("--ledger", default=".pipeline-ledger.json",
                        help="path to the ledger file (default: .pipeline-ledger.json)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="create a new PENDING ledger")
    p_init.add_argument("--name", required=True, help="pipeline name")
    p_init.add_argument("--sources", help="comma-separated source list")
    p_init.add_argument("--sinks", help="comma-separated sink list")
    p_init.add_argument("--force", action="store_true",
                        help="overwrite an existing ledger (destructive; off by default)")
    p_init.set_defaults(func=cmd_init)

    p_set = sub.add_parser("set", help="record a phase verdict")
    p_set.add_argument("--phase", required=True, help="phase id P0..P8")
    p_set.add_argument("--status", required=True, help="PENDING|PASS|FAIL")
    p_set.add_argument("--evidence-file", help="file whose contents become gate_evidence")
    p_set.add_argument("--evidence", help="inline gate_evidence (json or text)")
    p_set.add_argument("--artifact", help="path to the durable artifact for this phase")
    p_set.add_argument("--checked-by", help="script name or 'structural-check'")
    p_set.set_defaults(func=cmd_set)

    p_show = sub.add_parser("show", help="print the ledger state")
    p_show.add_argument("--json", action="store_true", help="dump raw JSON")
    p_show.set_defaults(func=cmd_show)

    p_verify = sub.add_parser("verify", help="check ledger invariants (CI gate)")
    p_verify.set_defaults(func=cmd_verify)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
