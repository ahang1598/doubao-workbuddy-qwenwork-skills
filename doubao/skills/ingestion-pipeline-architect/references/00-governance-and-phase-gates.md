# 00 — Governance & Phase Gates

> The constitution of a run. This file is loaded whenever you are governing the overall flow, are unsure which phase you are in, or need to initialize / append the ledger. SKILL.md holds the terse gate definitions; **this file holds the contracts, schemas, checklists, decision rules, and worked examples that make those gates deterministic.**

The single defensible claim of this skill is: *gates are checkable by a script and recorded in an append-only ledger, so a phase cannot be declared done on vibes.* Everything below exists to make that claim true.

---

## 1. The lifecycle map (Phase 0 → 8, dependency-ordered)

Phases are a strict chain. You may not enter phase `N+1` until phase `N`'s ledger row is `PASS`. There is no parallelism and no skipping — a skipped phase is the silent-failure surface this skill exists to close.

```
                ┌─────────────────────────────────────────────────────────────┐
                │  Each phase: Purpose → Inputs → Activity → EXIT GATE → Artifact → Ledger row │
                └─────────────────────────────────────────────────────────────┘

 P0 Source & Sink Profiling ──► P1 Extraction Strategy ──► P2 Schema Contracts & Drift
        │ source-profile.json          │ extraction-plan.md         │ contracts/*.yml + baseline
        ▼                              ▼                            ▼
 P3 Idempotency & Load ──► P4 Data-Quality Gates ──► P5 Orchestration & Dependencies
        │ load-spec.md (key+mode)      │ dq-suite.json + DLQ spec    │ dag-spec.json
        ▼                              ▼                            ▼
 P6 Backfill & Reprocessing ──► P7 Observability & Lineage ──► P8 Production-Readiness Audit
        │ backfill-plan.md             │ monitoring.json + runbook.md │ failure-mode-matrix.md
        ▼                              ▼                            ▼
                                                            [PIPELINE DEFENSIBLY RELIABLE]
```

**Gate hardness legend** (used throughout):

| Phase | Gate hardness | Why |
|---|---|---|
| P0 | normal | No source may lack an SLA. |
| P1 | normal | Every strategy needs a written justification. |
| P2 | normal | Contract + drift baseline must exist. |
| **P3** | **HARD** | Golden rule #1 — append-only on an updatable source is rejected outright. |
| **P4** | **HARD** | Golden rule #2 — no transform/publish without an upstream blocking DQ gate. |
| P5 | normal | DAG must be acyclic with true-dependency edges. |
| **P6** | **HARD** | Backfill must be idempotent + bounded, proven by re-run. |
| P7 | normal | Freshness/volume/latency/DQ metrics + runbook + lineage. |
| P8 | normal (sign-off) | Every failure-mode row Covered or accepted-risk. |

"HARD" means the gate is a *prohibition* that fails the run, not a checklist item you can negotiate. The other gates fail until evidence exists, but the failure is "incomplete," not "forbidden."

---

## 2. What "deterministic gate" means

A gate is **deterministic** iff a script produces a machine verdict (exit code + JSON) that maps unambiguously to `PASS` / `FAIL`, with no human judgement in the loop. Compare:

| Vibes gate (forbidden) | Deterministic gate (required) |
|---|---|
| "Loads look idempotent." | `dq_checks.py --config dq-suite.json` exits `0` and the `idempotency_rerun` check reports `delta_rows == 0`. |
| "Schema seems stable." | `schema_diff.py` exits `0` (all changes `safe`); any `breaking` change exits `3`. |
| "Data is fresh enough." | `freshness_probe.py` exits `0`; `lag_seconds <= max_staleness` and volume z-score within tolerance. |
| "We profiled the sources." | `profile_source.py` emitted a `source-profile.json` per source, each with a non-null `sla` block. |

Rule: **if no script can produce the verdict, the gate is not yet deterministic and the phase cannot pass.** When a phase has no natural script (P5 acyclicity, P8 coverage), the determinism comes from a structural check you run explicitly and record verbatim as `gate_evidence` (e.g. a topological-sort result, or the matrix with zero uncovered rows).

### Script → gate mapping (authoritative)

| Gate | Proving script | PASS condition | Exit codes |
|---|---|---|---|
| P0 | `profile_source.py` | one `source-profile.json` per source, each with `sla.{freshness,completeness,max_latency}` set | `0` ok; `!=0` if a key/required column is absent |
| P1 | (manual, table-checked) | each source: `strategy` + `justification` + `watermark`/`pagination`/`late_policy` present; choice consistent with `02-extraction-...md` decision matrix | n/a |
| P2 | `schema_diff.py` | baseline established; current diff has no `breaking` | `0` all safe; `2` quarantine present; `3` breaking present |
| P3 | `dq_checks.py` (`idempotency_rerun`) | every table has `idempotency_key`+`load_mode`; no append-only on updatable source; `delta_rows == 0` on second load | `0` pass; `1` blocking failure |
| P4 | `dq_checks.py` (full suite dry-run) | every downstream-feeding table has ≥1 blocking check; quarantine + DLQ targets named | `0` pass; `1` blocking failure |
| P5 | (manual topo-sort) | DAG acyclic; every edge a true data dependency; retries+backoff+poison cap on every task; concurrency/cost caps set | n/a |
| P6 | `dq_checks.py` (`idempotency_rerun` over a window) | backfill parameterized + chunked + idempotent; re-run window → identical counts; downstream recompute story written | `0` pass; `1` blocking failure |
| P7 | `freshness_probe.py` | emits freshness+volume+latency+DQ metrics; alerts on baselines; lineage map + runbook (≥1 entry per failure class) | `0` ok; `1` alert-worthy |
| P8 | (manual, matrix-checked) | failure-mode matrix: every row `Covered` (with artifact) or `Accepted-Risk` (signed); SLAs verified; cost reviewed | n/a |

---

## 3. The ledger: contract & lifecycle

The ledger is the **source of truth**. Two files live in the user's repo root:

- `.pipeline-ledger.json` — machine state, the thing scripts and you read/write.
- `PIPELINE_LEDGER.md` — optional human-readable mirror, regenerated from the JSON, never hand-edited as primary.

### 3.1 Ledger JSON schema

```json
{
  "$schema_version": "1.0",
  "pipeline_name": "stripe_customers_to_snowflake",
  "created_at": "2026-06-23T09:00:00Z",
  "updated_at": "2026-06-23T09:00:00Z",
  "sources": ["stripe.customers"],
  "sinks": ["snowflake.analytics.dim_customer"],
  "phases": [
    {
      "id": "P0",
      "name": "Source & Sink Profiling",
      "status": "PENDING",
      "gate_hardness": "normal",
      "gate_evidence": null,
      "artifact_path": null,
      "checked_by": null,
      "checked_at": null
    }
  ],
  "failure_modes": [
    {
      "class": "schema_drift",
      "covered": false,
      "covering_artifact": null,
      "residual_risk": null,
      "owner": null
    }
  ],
  "slas": [
    {
      "target": "snowflake.analytics.dim_customer",
      "freshness": "15m",
      "completeness": "99.9%",
      "max_latency": "10m",
      "verified": false
    }
  ]
}
```

### 3.2 Phase row field contract

| Field | Type | Who writes it | Rule |
|---|---|---|---|
| `id` | `"P0".."P8"` | init | immutable |
| `name` | string | init | immutable |
| `status` | `PENDING\|PASS\|FAIL` | **Claude** | only `PASS` when `gate_evidence` is non-null and demonstrates the PASS condition |
| `gate_hardness` | `normal\|hard` | init | informational |
| `gate_evidence` | object/string | **script** (or verbatim structural-check output) | the machine verdict — exit code + summary, or topo-sort/matrix result |
| `artifact_path` | string | Claude | path to the durable artifact this phase emits |
| `checked_by` | string | Claude | script name or `"structural-check"` |
| `checked_at` | ISO-8601 | Claude | when the verdict was produced |

### 3.3 The five ledger invariants (never violate)

1. **Append-then-update, never rewrite history.** You may flip `PENDING→PASS` / `PENDING→FAIL` and append new failure-mode rows, but you never delete a recorded `gate_evidence` or backdate a verdict. A re-run that changes a verdict appends a new `gate_evidence` entry with a fresh `checked_at`; the prior one is retained in an `evidence_history` array.
2. **No PASS without evidence.** Setting `status:"PASS"` while `gate_evidence` is `null` is a bug; treat it as `FAIL`.
3. **No phase out of order.** Before working a phase, assert all lower-id phases are `PASS`. If not, return to the lowest non-PASS phase.
4. **Evidence comes from the script, status comes from you.** Scripts write `gate_evidence`; you interpret it and set `status`. If a script and your reading disagree, the script wins — investigate why you misread it.
5. **The ledger outlives the conversation.** It is a repo artifact, committed alongside code. A new session reconstructs full state by reading it; nothing important lives only in chat.

### 3.4 Ledger lifecycle — start to finish

**Initialize** (Phase 0 entry): create `.pipeline-ledger.json` with all nine phases `PENDING`, the failure-mode catalog seeded `covered:false`, and the declared SLAs `verified:false`. If `scripts/ledger.py` is present, `ledger.py init --name <pipeline> --sources ... --sinks ...`.

**Append a verdict** (each gate): run the proving script → capture its JSON/exit code into `gate_evidence` → set `status`, `artifact_path`, `checked_by`, `checked_at` → bump top-level `updated_at`.

**Never** edit a prior phase's evidence to "make it pass." If a contract changed, re-run the script and append to `evidence_history`.

**Worked transition (P2 → PASS):**

```jsonc
// before
{ "id": "P2", "name": "Schema Contracts & Drift", "status": "PENDING",
  "gate_evidence": null, "artifact_path": null, "checked_by": null, "checked_at": null }

// after running: schema_diff.py --baseline contracts/customers.baseline.json \
//                              --current-from source-profile.json --out drift-report.json   (exit 0)
{ "id": "P2", "name": "Schema Contracts & Drift", "status": "PASS",
  "gate_evidence": {
    "script": "schema_diff.py", "exit_code": 0,
    "summary": "0 breaking, 0 quarantine, 2 safe (added nullable `metadata.tier`, widened `balance` int→bigint)",
    "report": "drift-report.json"
  },
  "artifact_path": "contracts/customers.yml",
  "checked_by": "schema_diff.py", "checked_at": "2026-06-23T09:42:11Z" }
```

---

## 4. Per-phase entry/exit checklist (copy-paste)

Each block is a literal checklist. Tick every line before flipping the ledger row.

```
PHASE 0 — SOURCE & SINK PROFILING
  ENTRY: [ ] a source list exists  [ ] a target sink exists
  EXIT (all true):
    [ ] every source has a source-profile.json
    [ ] each profile has: inferred schema+types, row/byte volume, null% + cardinality,
        candidate keys, detected update_pattern (insert-only|updatable|deletable|soft-delete)
    [ ] each source has an SLA: freshness + completeness + max_latency
    [ ] sink profiled: load semantics (MERGE support), partitioning/clustering, cost model
  EVIDENCE: profile_source.py exit 0 per source; no source missing sla
  ARTIFACT: source-profile.json (one per source)  ->  P0 = PASS

PHASE 1 — EXTRACTION STRATEGY
  ENTRY: [ ] P0 = PASS
  EXIT (all true):
    [ ] each source has strategy in {full|incremental|cdc|streaming}
    [ ] each choice has a WRITTEN justification tied to its profile + SLA
    [ ] watermark column declared (incremental); pagination + rate-limit plan (api)
    [ ] late/out-of-order policy declared (see 09-...md)
    [ ] choice consistent with the decision matrix in 02-...md
  EVIDENCE: justification table; manual check vs decision matrix
  ARTIFACT: extraction-plan.md  ->  P1 = PASS

PHASE 2 — SCHEMA CONTRACTS & DRIFT
  ENTRY: [ ] P1 = PASS
  EXIT (all true):
    [ ] a contract file exists per source (fields, types, nullable, semantics, pii)
    [ ] a drift policy classifies changes safe|breaking|quarantine with an action each
    [ ] schema_diff.py baseline established and runs clean vs current source
  EVIDENCE: schema_diff.py exit 0 (no breaking)
  ARTIFACT: contracts/*.yml + *.baseline.json  ->  P2 = PASS

PHASE 3 — IDEMPOTENCY & LOAD SEMANTICS  [HARD]
  ENTRY: [ ] P2 = PASS
  EXIT (all true):
    [ ] every target table has a declared idempotency key
    [ ] every target table has a declared load_mode (append|merge|partition_replace|scd2)
    [ ] HARD: NO append-only load for any source whose update_pattern is updatable|deletable
    [ ] dedup/merge proven: re-running the same load adds 0 rows
  EVIDENCE: dq_checks.py idempotency_rerun -> delta_rows == 0, exit 0
  ARTIFACT: load-spec.md  ->  P3 = PASS

PHASE 4 — DATA-QUALITY GATES  [HARD]
  ENTRY: [ ] P3 = PASS
  EXIT (all true):
    [ ] every downstream-feeding table has >=1 BLOCKING DQ gate
    [ ] HARD: NO transform/publish step exists without an upstream DQ gate
    [ ] quarantine target + dead-letter target defined
    [ ] dq_checks.py config dry-run passes
  EVIDENCE: dq_checks.py full-suite dry-run exit 0; gate->step coverage table
  ARTIFACT: dq-suite.json + quarantine/DLQ spec  ->  P4 = PASS

PHASE 5 — ORCHESTRATION & DEPENDENCIES
  ENTRY: [ ] P4 = PASS
  EXIT (all true):
    [ ] DAG is acyclic (topo-sort succeeds)
    [ ] every edge reflects a true data dependency (no publish before its DQ gate;
        no transform before its load)
    [ ] retries + backoff + poison-pill cap on EVERY task
    [ ] concurrency + cost caps set (pools, max-active-runs, warehouse-size gating)
  EVIDENCE: topo-sort result; edge-justification table
  ARTIFACT: dag-spec.json  ->  P5 = PASS

PHASE 6 — BACKFILL & REPROCESSING  [HARD]
  ENTRY: [ ] P5 = PASS
  EXIT (all true):
    [ ] backfill parameterized by window
    [ ] backfill idempotent (re-runnable) and bounded/chunked
    [ ] explicit downstream-recompute order
    [ ] late-arriving correction story
    [ ] HARD: dry-run proof — re-run a window yields identical row counts
  EVIDENCE: dq_checks.py idempotency_rerun over a window -> identical counts
  ARTIFACT: backfill-plan.md  ->  P6 = PASS

PHASE 7 — OBSERVABILITY & LINEAGE
  ENTRY: [ ] P6 = PASS
  EXIT (all true):
    [ ] monitoring emits freshness + volume + latency + DQ metrics
    [ ] alerts fire against BASELINES (not static thresholds) where volume varies
    [ ] lineage map exists (source -> table -> consumer)
    [ ] runbook has >=1 entry per failure class
  EVIDENCE: freshness_probe.py exit 0; runbook coverage check
  ARTIFACT: monitoring.json + runbook.md + lineage map  ->  P7 = PASS

PHASE 8 — PRODUCTION-READINESS AUDIT
  ENTRY: [ ] P7 = PASS
  EXIT (all true):
    [ ] every failure-mode row is Covered (with artifact) OR Accepted-Risk (signed off)
    [ ] every SLA verified against the design with evidence
    [ ] cost reviewed
    [ ] output is a severity-ranked gap list + ONE recommended next action
  EVIDENCE: failure-mode matrix with 0 uncovered/unsigned rows; SLA verification table
  ARTIFACT: failure-mode-matrix.md  ->  P8 = PASS  =>  DEFENSIBLY RELIABLE
```

---

## 5. Compose-vs-build decision rule

This skill **governs and verifies**; it does not re-emit transform SQL when a generator can produce it. Apply this flow whenever a phase needs transform/model code (typically between P3 load and P5 publish):

```
Need transform code (SQL/model/dbt/Spark)?
        │
        ├─ NO ──► continue; this skill writes only contracts/configs/specs.
        │
        └─ YES
            │
            ▼
   Is a generator skill available?
   (dbt-model-generator, etl-specialist, sql generator, warehouse-native tool)
        │
        ├─ YES ──► DELEGATE: hand the generator the contract (fields, types,
        │           idempotency key, load_mode, DQ expectations). Then VERIFY its
        │           output against the gates:
        │             • schema_diff.py vs the contract
        │             • dq_checks.py (incl. idempotency_rerun) on the result
        │             • confirm a DQ gate sits upstream of the generated publish step
        │           Record the verification as gate_evidence. Do NOT re-author the SQL.
        │
        └─ NO ──► Write the MINIMAL transform needed, FLAG it as "should be owned by
                   a generator," and still run it through the same gates.
```

**Why this matters:** the closest competitors are single-shot generators. Re-emitting their SQL makes this a reskin. The durable value is the *verification wrapper* + ledger, not the transform text. State this explicitly to the user when you delegate: "I'm specifying the contract and verifying the result; <generator> writes the SQL."

---

## 6. Worked example — Stripe `customers` API → Snowflake, all nine gates

Scenario: ingest the Stripe `customers` API (records get updated) into `snowflake.analytics.dim_customer`, SLA ≤ 15-min freshness. This is the canonical run; follow it as a template.

**P0 — Profile.** `profile_source.py --source-type api-sample --sample-file stripe_customers_page.json --out source-profile.json`. Profile shows: `id` (string, 100% non-null, cardinality = row count → candidate key), `email`, `updated` (unix ts → watermark candidate), `metadata` (nested), volume ≈ 40k rows, ~5k changed/day. Heuristic detects `updated` field → **update_pattern = updatable**. SLA set: `freshness=15m, completeness=99.9%, max_latency=10m`. Sink Snowflake supports `MERGE`, clustered on `id`. → `P0=PASS`.

**P1 — Extraction.** Updatable source + 15-min freshness SLA. Decision matrix: batch full-snapshot of 40k every 15m is wasteful but legal; incremental on `updated` watermark is the fit; true log-based CDC isn't available from the Stripe API (no WAL) so we use **incremental-with-watermark + MERGE**, with cursor pagination + 429 backoff and a `accept-and-correct` late policy (Stripe can update old records). Justification recorded: *"chose incremental-watermark on `updated` because profile says updatable + no CDC log, and SLA needs ≤15m which a 15-min incremental poll meets; full snapshot rejected on cost."* → `P1=PASS`.

**P2 — Contract & drift.** `contracts/customers.yml` freezes `id:string!`, `email:string`, `updated:timestamp!`, `balance:int`, `metadata:json`, `email` flagged PII. Drift policy: add-nullable=safe→auto; widen `int→bigint`=safe; rename/drop/narrow=breaking→halt; new-required=quarantine. `schema_diff.py` baselines, runs clean → exit 0. → `P2=PASS`.

**P3 — Idempotency (HARD).** Idempotency key = `id`. Load mode = **MERGE** on `id`, keep latest by `updated`. Append-only would be rejected here because update_pattern is updatable (golden rule #1). Proof: `dq_checks.py` `idempotency_rerun` loads the same batch twice into a temp table → `delta_rows = 0`, exit 0. → `P3=PASS`.

**P4 — DQ gates (HARD).** Blocking checks on `dim_customer`: `not_null(id)`, `unique(id)`, `accepted_values(email matches basic pattern)→warn`, `row_count_anomaly` vs 7-day baseline. The downstream `dim_customer` publish step sits *after* this gate (golden rule #2). Quarantine table `dim_customer_quarantine` for contract-violating rows; DLQ `customers_dlq` for unparseable pages. `dq_checks.py` dry-run exit 0. → `P4=PASS`.

**P5 — DAG.** Nodes: `extract_customers → contract_check → merge_load → dq_gate → publish_dim_customer`. Topo-sort acyclic; each edge a true dependency (publish has an upstream `dq_gate`; merge has an upstream `contract_check`). Retries 3× exponential backoff + jitter, poison cap; pool `stripe_api` max 2 concurrent; warehouse `XS` gating. → `P5=PASS`.

**P6 — Backfill (HARD).** Initial historical load and any correction is a windowed MERGE over `updated` ranges, chunked weekly, re-runnable. Downstream recompute: none beyond `dim_customer` (leaf). Dry-run: re-run one week's window → identical counts. → `P6=PASS`.

**P7 — Observability.** `freshness_probe.py` on `dim_customer.updated_loaded_at`, `max_staleness=15m`, volume z-score vs 7-day baseline. Lineage `stripe.customers → dim_customer → [exec_dashboard]`. Runbook entries: drift, dup rows, DQ fail, stale, late event, backfill. → `P7=PASS`.

**P8 — Audit.** Failure-mode matrix filled; all rows Covered with their artifact (drift→contracts+schema_diff; dup→idempotency_rerun; stale→freshness_probe; unsafe backfill→windowed MERGE proof; rate-limit→429 backoff). SLA verified: 15-min incremental poll + ≤10m load < 15m freshness. Cost reviewed (XS warehouse, ~96 runs/day). One gap surfaced and accepted: column-level lineage not captured (table-level only) → Accepted-Risk, owner = analytics lead. → `P8=PASS` ⇒ **defensibly reliable.**

### Final ledger (abridged)

```json
{
  "pipeline_name": "stripe_customers_to_snowflake",
  "phases": [
    {"id":"P0","status":"PASS","gate_evidence":{"script":"profile_source.py","exit_code":0,"summary":"1 source profiled; update_pattern=updatable; sla set"},"artifact_path":"source-profile.json"},
    {"id":"P1","status":"PASS","gate_evidence":{"check":"manual-vs-matrix","summary":"incremental-watermark on `updated`; justified by updatable+15m SLA+no CDC log"},"artifact_path":"extraction-plan.md"},
    {"id":"P2","status":"PASS","gate_evidence":{"script":"schema_diff.py","exit_code":0,"summary":"0 breaking; baseline set"},"artifact_path":"contracts/customers.yml"},
    {"id":"P3","status":"PASS","gate_evidence":{"script":"dq_checks.py","exit_code":0,"summary":"idempotency_rerun delta_rows=0; MERGE on id"},"artifact_path":"load-spec.md"},
    {"id":"P4","status":"PASS","gate_evidence":{"script":"dq_checks.py","exit_code":0,"summary":"4 checks; publish gated; quarantine+DLQ defined"},"artifact_path":"dq-suite.json"},
    {"id":"P5","status":"PASS","gate_evidence":{"check":"topo-sort","summary":"acyclic; 5 nodes; all edges true deps; retries+caps set"},"artifact_path":"dag-spec.json"},
    {"id":"P6","status":"PASS","gate_evidence":{"script":"dq_checks.py","exit_code":0,"summary":"windowed MERGE; re-run week identical counts"},"artifact_path":"backfill-plan.md"},
    {"id":"P7","status":"PASS","gate_evidence":{"script":"freshness_probe.py","exit_code":0,"summary":"freshness 15m baseline; lineage+runbook present"},"artifact_path":"monitoring.json"},
    {"id":"P8","status":"PASS","gate_evidence":{"check":"matrix","summary":"0 uncovered rows; 1 accepted risk (col-level lineage); SLAs verified"},"artifact_path":"failure-mode-matrix.md"}
  ]
}
```

---

## 7. Handling FAIL, re-runs, and resumption

- **A gate FAILs.** Set `status:"FAIL"`, record the failing `gate_evidence`, and stop. Do not advance. Report the specific failing condition and the remediation (e.g. "P3 FAIL: append-only proposed on an updatable source; switch to MERGE on `id`").
- **Resuming a run.** Read `.pipeline-ledger.json`. Find the lowest-id phase not `PASS`. Resume there. Never trust chat memory over the ledger.
- **A contract changes mid-run.** Re-run the affected phase's script, append to `evidence_history`, and re-validate every *downstream* phase whose evidence depended on the changed contract (a P2 change forces re-checking P3+). Downstream phases that were `PASS` revert to `PENDING` until re-proven.
- **Scope change (new source added).** Append the source to `sources`, append its failure-mode rows, and re-open P0 for that source. The pipeline is only as reliable as its least-governed source.

---

## 8. Anti-patterns table (reject these)

| Anti-pattern | Why it is forbidden | Correct move |
|---|---|---|
| Skipping Phase 0 ("we know the source") | Unknown update_pattern → wrong load mode → dup rows; unknown SLA → un-auditable | Always profile; unknown semantics is a P0 *blocker*, not an assumption |
| Declaring a gate PASS without evidence | Breaks the determinism contract; the ledger becomes fiction | Run the proving script; paste the verdict into `gate_evidence` |
| Entering P_{N+1} with P_N not PASS | The dependency chain is the whole point; out-of-order = silent failure surface | Return to the lowest non-PASS phase |
| Hand-writing transform SQL when a generator exists | Turns this into a reskin of etl-specialist; loses the verification value | Delegate per §5; this skill specifies + verifies |
| Append-only load on an updatable source | Golden rule #1 — guarantees duplicate rows on re-run | MERGE/upsert on the idempotency key |
| Transform/publish with no upstream DQ gate | Golden rule #2 — bad data poisons downstream silently | Insert a blocking DQ gate edge before the step |
| Static thresholds on variable volume | False alarms or missed anomalies; alert fatigue then ignored alerts | Alert on rolling baselines (z-score/percentile) |
| Rewriting ledger history to "make it green" | Destroys auditability; the marquee differentiator dies | Append to `evidence_history`; never delete prior verdicts |
| Marking P8 PASS with uncovered failure-mode rows | "Defensibly reliable" becomes a lie | Cover the row with an artifact or record a signed Accepted-Risk |
| Backfill via DELETE-then-INSERT | Non-idempotent; corrupts totals if interrupted or re-run | Windowed MERGE / partition-replace, proven by re-run |

---

## 9. Quick reference — the routing table this file anchors

When the situation moves past governance, load the matching deep reference:

| When you are… | Load |
|---|---|
| Governing the flow / unsure which phase | **this file** |
| Profiling sources/sinks, setting SLAs (P0) | `01-source-sink-profiling-and-slas.md` |
| Choosing extraction strategy (P1) | `02-extraction-batch-incremental-cdc-streaming.md` |
| Handling late / out-of-order / duplicate events | `09-late-and-out-of-order-events.md` |
| Defining contracts / drift policy (P2) | `03-schema-contracts-and-drift.md` |
| Choosing keys / load mode / dedup (P3) | `04-idempotency-and-load-semantics.md` |
| Installing DQ gates / quarantine / DLQ (P4) | `05-data-quality-gates-and-deadletter.md` |
| Building the DAG (P5) | `06-orchestration-dag-patterns.md` |
| Designing backfill / replay (P6) | `07-backfill-and-reprocessing.md` |
| Wiring freshness / lineage / alerting (P7) | `08-observability-freshness-lineage-alerting.md` |
| Mapping to Airflow/dbt/Spark/warehouse syntax | `10-tool-matrix-airflow-dbt-spark-warehouses.md` |
| Final SLA + failure-mode audit (P8) | `11-production-readiness-audit.md` |

**Bottom line:** a phase is done when a script (or an explicit structural check) says so and the ledger records the verdict. Until then, it is `PENDING`. Gates are deterministic, not vibes — that is the entire point of this skill.
