# 05 — Data-Quality Gates & Dead-Letter

> Loaded for **Phase 4 (Data-Quality Gates)**. SKILL.md holds the terse gate definition; this file holds the check catalog, the blocking-vs-warning rules, the quarantine + dead-letter patterns, the `dq_checks.py` config contract, the golden-rule-#2 enforcement procedure, and worked examples. Phase 4 is a **HARD** gate (golden rule #2): *no transform or publish step may exist without an upstream blocking DQ gate.*

The single defensible claim of this phase: bad data is stopped at a gate *before* it poisons anything downstream, the gate is a **script verdict** (`dq_checks.py` exit `0`/`1`), and the failing rows are not dropped — they go to a **quarantine** (recoverable, schema-valid) or a **dead-letter queue** (unparseable, malformed) where they can be triaged and re-driven.

**Entry:** `P3 = PASS` (idempotency key + load mode declared and proven). **Exit:** every downstream-feeding table has ≥1 blocking DQ gate; no transform/publish step lacks an upstream gate; quarantine + DLQ targets named; `dq_checks.py` full-suite dry-run exits `0`. **Artifact:** `dq-suite.json` + quarantine/DLQ spec. → `P4 = PASS`.

---

## 1. Quarantine vs Dead-Letter — get this distinction right first

These are different mechanisms for different failure classes. Conflating them is the most common Phase 4 mistake.

| | **Dead-Letter (DLQ)** | **Quarantine** |
|---|---|---|
| Catches | Records that **cannot be parsed or typed** — malformed JSON, wrong delimiter count, undecodable bytes, a non-numeric value in an `int` column, a row that violates the **schema contract** | Records that are **structurally valid but fail a data-quality rule** — null in a not-null column, duplicate key, out-of-range value, failed referential check, unknown enum |
| When it triggers | At parse / decode / contract-cast time — *before* the row is a typed record | At DQ-check time — *after* parsing, the row is a well-typed record that breaks a business/quality rule |
| Storage shape | Raw bytes/payload + error + offset/source-locator. Schema is "blob + metadata," not the table schema. | The full typed row + the failing rule(s) + a `quarantined_at` timestamp. Schema mirrors the target table plus quarantine metadata. |
| Recovery | Fix the parser/contract or the upstream producer, then **replay from DLQ**. | Fix the data (or the rule), then **re-drive from quarantine** back through the gate. |
| Owner | Usually the source/producer team (they emitted garbage). | Usually the pipeline/analytics team (the data is real but dirty). |
| Lives in | `07-backfill-and-reprocessing.md` covers replay; `09-late-and-out-of-order-events.md` covers side-output to DLQ. | This file, §5. |

Rule of thumb: **DLQ = "I couldn't even read this." Quarantine = "I read it, and it's wrong."** A pipeline with checks but no quarantine/DLQ just *drops* failing rows — that is silent data loss and is forbidden by this phase.

---

## 2. The check catalog

Every check below is expressible in the `dq-suite.json` config (§7) and runnable by `dq_checks.py`. Each has: what it asserts, the config shape, default severity, and where in the DAG it belongs.

### 2.1 `not_null` — required-field presence

Asserts a column has zero nulls (or null-rate ≤ a tolerance). Use on keys, foreign keys, and any field a downstream join/filter assumes is present.

```json
{ "check": "not_null", "column": "id", "severity": "blocking", "max_null_pct": 0.0 }
```

- **Default severity:** blocking on keys/FKs; warning on optional analytic fields.
- **Placement:** post-load (assert the loaded table), and pre-publish.
- **Offending output:** count + `max_null_pct` exceeded by how much; sample of offending row keys.

### 2.2 `unique` — uniqueness / primary-key integrity

Asserts no duplicate values for a column or column-set. This is the **direct enforcement of the idempotency key** from Phase 3 — if `unique(id)` ever fails post-load, the load is not idempotent.

```json
{ "check": "unique", "columns": ["id"], "severity": "blocking" }
{ "check": "unique", "columns": ["order_id", "line_no"], "severity": "blocking" }
```

- **Default severity:** blocking on the idempotency key. Always.
- **Placement:** post-load (catches the duplicate-row append bug at the gate).
- **Pairs with:** the Phase 3 `idempotency_rerun` check. `unique` is the *standing* guard; `idempotency_rerun` is the *design-time proof*.

### 2.3 `referential` — referential integrity

Asserts every value in a child column exists in a parent table's key column (no orphans). Optionally enforce the reverse (no childless parents) only when the model requires it.

```json
{ "check": "referential", "column": "customer_id",
  "parent_table": "dim_customer", "parent_column": "id",
  "severity": "blocking", "max_orphan_pct": 0.0 }
```

- **Default severity:** blocking when the FK drives a join used in published metrics; warning when late-arriving parents are expected (then prefer a small grace window or accept-and-correct from `09-...md`).
- **Placement:** post-load of the child, **after** the parent is loaded (a true DAG dependency — see `06-...md`).
- **Common pitfall:** late-arriving dimensions. If the parent legitimately arrives after the child, do not block — quarantine the orphan and re-drive once the parent lands.

### 2.4 `range` — numeric / temporal domain bounds

Asserts a numeric or timestamp column falls within `[min, max]`. Catches sign errors, unit errors (cents vs dollars), epoch-zero timestamps, and future-dated rows.

```json
{ "check": "range", "column": "amount", "min": 0, "max": 1000000, "severity": "blocking" }
{ "check": "range", "column": "event_ts", "min": "2020-01-01T00:00:00Z",
  "max": "now+1h", "severity": "blocking" }
```

- **Default severity:** blocking for impossible values (negative amount where impossible, timestamps after `now`); warning for suspicious-but-possible outliers.
- **Placement:** post-load.
- **Note:** support relative bounds (`now`, `now+1h`, `now-30d`) so the rule survives time passing.

### 2.5 `accepted_values` — categorical / enum domain

Asserts a column only contains values from an allowed set (or matches a pattern). Catches new enum members the contract didn't anticipate (which is also a `quarantine`-class drift in `03-...md`).

```json
{ "check": "accepted_values", "column": "status",
  "allowed": ["pending","active","cancelled","refunded"], "severity": "blocking" }
{ "check": "accepted_values", "column": "email",
  "pattern": "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", "severity": "warning" }
```

- **Default severity:** blocking for status/state machines whose downstream logic enumerates the values; warning for soft-validated text (email/phone patterns).
- **Placement:** post-load.
- **Cross-link:** an unexpected new enum value is the runtime symptom of an undeclared enum change; coordinate with the `03-...md` drift policy so the *first* unknown value quarantines rather than silently passing.

### 2.6 `freshness` — data recency

Asserts the newest row is no older than `max_staleness`. This is the **same metric** `freshness_probe.py` watches in Phase 7, but here it is a *gate* (block the publish if the data you're about to publish is stale), not just an alert.

```json
{ "check": "freshness", "timestamp_column": "loaded_at",
  "max_staleness": "30m", "severity": "blocking" }
```

- **Default severity:** blocking pre-publish when the SLA depends on freshness; warning otherwise.
- **Placement:** pre-publish.
- **Cross-link:** `08-observability-freshness-lineage-alerting.md` owns the *alerting* form; this is the *gating* form.

### 2.7 `row_count_anomaly` — volume drift vs baseline

Asserts the row count of this run is within tolerance of a rolling **baseline** (not a static threshold). Catches partial extracts (source returned half the data), runaway duplication, and a silently empty load.

```json
{ "check": "row_count_anomaly", "baseline_key": "fct_orders.daily",
  "method": "zscore", "max_zscore": 3.0,
  "min_rows": 1, "severity": "blocking" }
```

- **Method options:** `zscore` (default; flag if |z| > `max_zscore` vs a rolling window), `percentile` (flag outside p1–p99), or `pct_delta` (flag if change vs trailing mean > `pct`). `min_rows` is an absolute floor that catches the empty-load case even before a baseline exists.
- **Default severity:** blocking when an empty/halved load would corrupt a published metric; warning during seasonal spikes you expect.
- **Placement:** post-load.
- **Baseline source:** the same `baselines.json` that `freshness_probe.py` maintains; never hard-code a threshold where volume legitimately varies (golden rule #6).

### 2.8 `idempotency_rerun` — the duplicate-append-bug detector

Loads the same input batch twice into a temp target and asserts the second load adds zero rows. This is the **Phase 3 gate evidence** and the standing regression guard against golden-rule-#1 violations. It belongs to the catalog because it is part of `dq_checks.py`, but its primary home is `04-idempotency-and-load-semantics.md`.

```json
{ "check": "idempotency_rerun", "idempotency_key": ["id"],
  "load_mode": "merge", "severity": "blocking", "expect_delta_rows": 0 }
```

- **Default severity:** blocking, always.
- **Placement:** design-time proof (Phase 3) and CI regression (Phase 5 DAG smoke test).

### 2.9 Catalog summary table

| Check | Catches | Default severity | DAG placement |
|---|---|---|---|
| `not_null` | missing keys/required fields | blocking (keys) | post-load, pre-publish |
| `unique` | duplicate keys / non-idempotent load | **blocking** | post-load |
| `referential` | orphan FKs | blocking (publish FKs) | post-load (after parent) |
| `range` | impossible numeric/temporal values | blocking (impossible) | post-load |
| `accepted_values` | unknown enums, bad patterns | blocking (state enums) | post-load |
| `freshness` | stale data about to publish | blocking (SLA-bound) | pre-publish |
| `row_count_anomaly` | partial/empty/duplicated load | blocking (metric-bound) | post-load |
| `idempotency_rerun` | duplicate-append bug | **blocking** | design + CI |

---

## 3. Blocking vs warning gates

A **blocking** gate that fails returns a non-zero exit from `dq_checks.py`, which the orchestrator treats as a task failure → the DAG halts and the downstream step never runs. A **warning** gate that fails records the failure (metric + log) but lets the DAG proceed.

### 3.1 The classification rule

Ask one question: **"If this check fails and the data flows anyway, does a wrong number reach a human or a system that acts on it?"**

- **Yes → blocking.** Duplicate keys inflate revenue; orphan FKs drop rows from a join; nulls in a join key silently delete data; an impossible amount skews a sum; an empty load makes a dashboard read zero.
- **No → warning.** A soft email-format mismatch on a field nobody aggregates; a known seasonal volume spike; an optional descriptive field that's occasionally null.

When unsure, **default to blocking.** A false halt costs a re-run; a false pass costs a corrupted metric and a 3am page. Asymmetric cost → bias to block.

### 3.2 Placement: pre-load, post-load, pre-publish

```
extract ─► [contract_check] ─► load ─► [POST-LOAD DQ GATE] ─► transform ─► [PRE-PUBLISH DQ GATE] ─► publish
              (DLQ on fail)              (quarantine on fail)                   (block on fail)
```

| Placement | Runs against | Typical checks | On fail |
|---|---|---|---|
| **Pre-load** (contract check) | the raw extracted payload | parseability, contract conformance, decode | route to **DLQ**; do not load |
| **Post-load** | the freshly loaded raw/staging table | `not_null`, `unique`, `range`, `accepted_values`, `referential`, `row_count_anomaly` | route failing rows to **quarantine**; block if blocking-class |
| **Pre-publish** | the transformed/published table | `freshness`, final `unique`/`not_null`, business invariants | **block the publish** (no quarantine — the published table must be clean or absent) |

Key principle: **never quarantine at the publish gate.** The published table is what consumers read; it must be either correct or not refreshed. Quarantine happens upstream, at the staging boundary, where partial-validity is acceptable.

---

## 4. Golden rule #2 enforcement — no transform/publish without an upstream DQ gate

This is the HARD half of Phase 4. The gate is not "we wrote some checks"; it is "**every** transform and publish node has a DQ gate as a direct upstream dependency, and that gate is blocking."

### 4.1 The enforcement procedure (run this verbatim)

1. Enumerate every node in the DAG spec (`dag-spec.json` from Phase 5, or the planned node list) classified as `transform` or `publish`.
2. For each such node, walk its **immediate** upstream edges.
3. Assert at least one immediate upstream is a `dq_gate` node containing ≥1 `blocking` check covering the table this node reads.
4. A `dq_gate` two hops away does **not** count if a transform sits between it and the publish — the transform could reintroduce bad data. The gate must be adjacent to the step it protects.
5. Record the result as the **gate→step coverage table** (below) and paste it into `gate_evidence`. Zero uncovered transform/publish nodes ⇒ this half of P4 passes.

### 4.2 Gate→step coverage table (the evidence artifact)

| Downstream step | Type | Reads table | Immediate upstream DQ gate | Blocking checks on it | Covered? |
|---|---|---|---|---|---|
| `stg_orders → fct_orders` | transform | `stg_orders` | `dq_gate_stg_orders` | `not_null(order_id)`, `unique(order_id)`, `range(amount)` | ✅ |
| `publish fct_orders` | publish | `fct_orders` | `dq_gate_fct_orders` | `freshness(loaded_at)`, `unique(order_id)`, `row_count_anomaly` | ✅ |
| `publish dim_customer` | publish | `dim_customer` | — | — | ❌ **VIOLATION** |

Any ❌ row fails Phase 4. The remediation is always the same: insert a blocking `dq_gate` node as a direct upstream of the offending step, then re-run the coverage check.

### 4.3 Worked failure — "ship transforms without DQ" and its fix

**Symptom.** A team built `extract → load → transform → publish dim_customer` with no gate. A source bug emitted 12k rows with `email = null` and 400 duplicate `id`s. The transform passed them through; the published `dim_customer` had duplicate customers and broke a downstream `COUNT(DISTINCT id)` metric. Nobody noticed for two days.

**Root cause.** Golden rule #2 violated: the publish step had no upstream blocking DQ gate. The coverage table would have shown `publish dim_customer → —` (the ❌ row above).

**Fix.**
1. Insert `dq_gate_dim_customer` as a direct upstream of `publish dim_customer` with blocking checks: `not_null(id)`, `not_null(email)` (or `warning` if email is genuinely optional — but `id`/`email` here are key/required per the contract), `unique(id)`, `row_count_anomaly`.
2. Route failing rows to `dim_customer_quarantine` so the 12k null-email and 400 dup rows are *held*, not dropped or published.
3. Re-run `dq_checks.py` → it now exits `1` on the dirty batch, halting the publish — exactly the desired behaviour. The clean rows still load to staging; only the publish is blocked until the quarantine is triaged.
4. Add a runbook entry (`07`/`08`) for "duplicate/null in dim_customer" pointing at the quarantine re-drive procedure.
5. Update the coverage table: the ❌ row becomes ✅. Phase 4 passes.

**What NOT to do.** Do not "fix" this by adding `SELECT DISTINCT` or `WHERE email IS NOT NULL` in the publish transform. That silently *drops* real records (data loss), hides the source bug, and leaves the gate absent — the next bad batch sails through. Always gate-and-quarantine, never silently filter.

---

## 5. The quarantine pattern

Quarantine holds **schema-valid rows that failed a quality rule** so they can be triaged and re-driven, instead of being dropped or polluting the target.

### 5.1 Quarantine table schema

One quarantine table per target table (or a shared one keyed by `target_table`). It mirrors the target columns plus metadata:

```sql
CREATE TABLE dim_customer_quarantine (
  -- full target row, columns nullable so even partially-bad rows fit
  id                STRING,
  email             STRING,
  updated           TIMESTAMP,
  balance           BIGINT,
  metadata          VARIANT,
  -- quarantine metadata (always populated)
  _quarantined_at   TIMESTAMP   NOT NULL,
  _failed_checks    ARRAY,      -- e.g. ["unique(id)","not_null(email)"]
  _batch_id         STRING      NOT NULL,   -- which load produced this row
  _source_locator   STRING,     -- file+offset / api page / cdc lsn, for tracing
  _redrive_status   STRING      DEFAULT 'pending'   -- pending|redriven|rejected
);
```

### 5.2 Quarantine routing

`dq_checks.py` reports which rows failed which checks; the load step (or a thin quarantine helper) writes failing rows here. `dq_checks.py` itself does **not** perform destructive writes by default — quarantine application is opt-in via `--apply-quarantine` so a dry-run is always safe (matches the script contract in the build plan).

### 5.3 Re-drive process (recoverable failures)

```
1. Triage: query dim_customer_quarantine where _redrive_status='pending'
           group by _failed_checks  → understand the failure distribution.
2. Decide per cohort:
     a. DATA fixable upstream  → fix at source, replay the batch (see 07-...md).
     b. DATA fixable in place  → correct the rows (e.g. backfill a parent for orphans),
                                 set _redrive_status='ready'.
     c. RULE was wrong         → amend the dq-suite.json check, re-run; rows pass.
     d. Genuinely bad          → set _redrive_status='rejected' (kept for audit, never published).
3. Re-drive: feed _redrive_status='ready' rows back through the SAME DQ gate
            (not around it). They MERGE into the target on the idempotency key.
4. Confirm: re-driven rows now pass; set _redrive_status='redriven'.
```

Re-driving **through** the gate (not around it) is non-negotiable — bypassing the gate to "just get them in" reintroduces the bug the gate exists to stop.

---

## 6. The dead-letter pattern

The DLQ holds **records that could not be parsed or did not conform to the schema contract** — i.e. they never became typed rows.

### 6.1 DLQ record schema

```json
{
  "_dlq_id": "uuid",
  "_received_at": "2026-06-23T09:41:00Z",
  "_source": "stripe.customers",
  "_source_locator": "page=42,cursor=cus_abc",
  "_raw_payload": "<<the original bytes / string / json blob>>",
  "_error_class": "parse_error|contract_violation|decode_error|type_cast_error",
  "_error_detail": "expected int for `balance`, got 'N/A'",
  "_contract_version": "customers.v3",
  "_replay_status": "pending"
}
```

The `_raw_payload` is the **original, unmodified** input — that is the whole point: you cannot reconstruct a record you couldn't parse, so you keep the bytes.

### 6.2 What goes to the DLQ (vs quarantine)

| Failure | Destination |
|---|---|
| JSON syntax error / truncated payload | DLQ (`parse_error`) |
| CSV row with wrong column count | DLQ (`parse_error`) |
| `"N/A"` in an `int` column | DLQ (`type_cast_error`) — couldn't become a typed row |
| Field present that breaks the contract (breaking drift) | DLQ (`contract_violation`) — see `03-...md` |
| A *typed* row with a null key | **Quarantine** — it parsed fine, it's just invalid |
| A *typed* row with a duplicate id | **Quarantine** |

### 6.3 Replay from the DLQ

```
1. Diagnose by _error_class:
     parse_error / decode_error   → producer emitted garbage; fix producer or parser.
     type_cast_error              → contract too strict OR source changed a type (03-...md drift).
     contract_violation           → run schema_diff.py; classify safe/breaking/quarantine.
2. Remediate:
     - Fix the parser/contract, OR
     - Coordinate the source fix.
3. Replay: re-ingest _raw_payload from the DLQ through the FULL pipeline
          (contract check → load → DQ gate). Replay is idempotent because the load
          MERGEs on the idempotency key (golden rule #1 still holds on replay).
4. Mark _replay_status='replayed' (or 'discarded' with a reason, kept for audit).
```

DLQ replay and quarantine re-drive both rely on the **idempotency key**: replaying the same record twice must not create a duplicate. This is why Phase 4 cannot precede Phase 3 — without a proven idempotency key, replay/re-drive themselves become a duplicate-row source.

---

## 7. The `dq-suite.json` output contract

`dq-suite.json` is the **durable artifact** of Phase 4. It is what `dq_checks.py` consumes, what gets committed to the repo, and what the orchestrator runs at each gate. The same file is both the spec and the runtime config — there is no second source of truth.

### 7.1 Schema

```json
{
  "$schema_version": "1.0",
  "suite_name": "fct_orders_dq",
  "target": { "data": "fct_orders", "dsn_env": "WAREHOUSE_DSN" },
  "quarantine_target": "fct_orders_quarantine",
  "dead_letter_target": "orders_dlq",
  "baselines": "baselines.json",
  "gates": [
    {
      "gate": "dq_gate_fct_orders_post_load",
      "placement": "post_load",
      "checks": [
        { "check": "not_null",   "column": "order_id",  "severity": "blocking", "max_null_pct": 0.0 },
        { "check": "unique",     "columns": ["order_id"], "severity": "blocking" },
        { "check": "range",      "column": "amount", "min": 0, "max": 1000000, "severity": "blocking" },
        { "check": "accepted_values", "column": "status",
          "allowed": ["pending","active","cancelled","refunded"], "severity": "blocking" },
        { "check": "referential", "column": "customer_id",
          "parent_table": "dim_customer", "parent_column": "id",
          "severity": "blocking", "max_orphan_pct": 0.0 },
        { "check": "row_count_anomaly", "baseline_key": "fct_orders.daily",
          "method": "zscore", "max_zscore": 3.0, "min_rows": 1, "severity": "blocking" }
      ]
    },
    {
      "gate": "dq_gate_fct_orders_pre_publish",
      "placement": "pre_publish",
      "checks": [
        { "check": "freshness", "timestamp_column": "loaded_at",
          "max_staleness": "30m", "severity": "blocking" },
        { "check": "unique", "columns": ["order_id"], "severity": "blocking" }
      ]
    }
  ]
}
```

### 7.2 Report contract (what `dq_checks.py` emits)

`dq_checks.py --config dq-suite.json --out dq-report.json` produces:

```json
{
  "suite_name": "fct_orders_dq",
  "ran_at": "2026-06-23T09:45:02Z",
  "overall": "FAIL",
  "exit_code": 1,
  "gates": [
    {
      "gate": "dq_gate_fct_orders_post_load",
      "results": [
        { "check": "not_null", "column": "order_id", "severity": "blocking",
          "passed": true,  "offending_rows": 0 },
        { "check": "unique", "columns": ["order_id"], "severity": "blocking",
          "passed": false, "offending_rows": 412,
          "sample_keys": ["ord_1001","ord_1001","ord_2087"],
          "quarantine_target": "fct_orders_quarantine" }
      ]
    }
  ],
  "blocking_failures": 1,
  "warning_failures": 0
}
```

**Exit-code contract (deterministic gate):** `0` = all blocking checks pass (warnings may exist); `1` = at least one **blocking** check failed → the DAG halts. This is the verdict that becomes the P4 `gate_evidence` in the ledger.

### 7.3 Ledger evidence for P4

```jsonc
{ "id": "P4", "name": "Data-Quality Gates", "status": "PASS",
  "gate_evidence": {
    "script": "dq_checks.py", "exit_code": 0,
    "summary": "6 post-load + 2 pre-publish checks; 0 blocking failures (dry-run); coverage table 0 uncovered transform/publish nodes",
    "report": "dq-report.json",
    "coverage_table": "all transform/publish nodes have an adjacent blocking dq_gate"
  },
  "artifact_path": "dq-suite.json", "checked_by": "dq_checks.py",
  "checked_at": "2026-06-23T09:45:02Z" }
```

Reminder (ledger invariant #4): the **script** writes `gate_evidence`; **you** set `status`. Never set `PASS` while a blocking failure exists or while the coverage table has an uncovered node.

---

## 8. Compose note — map onto Great Expectations / dbt tests (don't reinvent)

Golden rule #7: if the user already runs Great Expectations or dbt tests, **express these checks in their tool** and have `dq_checks.py` (or the orchestrator) consume the tool's result as the gate verdict. You own the *coverage requirement* (every step gated, blocking severity, quarantine/DLQ routing); the tool owns the *execution*.

### 8.1 Concept → tool mapping

| Catalog check | dbt test | Great Expectations expectation |
|---|---|---|
| `not_null` | `not_null` | `expect_column_values_to_not_be_null` |
| `unique` | `unique` / `dbt_utils.unique_combination_of_columns` | `expect_column_values_to_be_unique` / `expect_compound_columns_to_be_unique` |
| `referential` | `relationships` | `expect_column_values_to_be_in_set` (against parent) |
| `range` | `dbt_utils.accepted_range` | `expect_column_values_to_be_between` |
| `accepted_values` | `accepted_values` | `expect_column_values_to_be_in_set` / `..._to_match_regex` |
| `freshness` | dbt source `freshness` block | `expect_column_max_to_be_between` (now − staleness) |
| `row_count_anomaly` | `dbt_utils` / `elementary` anomaly test | custom expectation vs baseline (no native primitive) |

### 8.2 Composition rules

- **Severity mapping.** dbt: blocking = `severity: error` (CI/run fails); warning = `severity: warn`. GE: blocking = `result_format` failure that the checkpoint action surfaces as non-zero. Ensure your blocking checks actually halt the orchestrator — a dbt test with `severity: warn` does **not** satisfy a blocking gate.
- **Quarantine/DLQ still required.** dbt tests and GE *detect* but don't *route*. You must still define the quarantine/DLQ targets and a re-drive/replay path; the tool's failed-rows output feeds the quarantine.
- **Coverage check is yours.** Neither tool enforces "every publish has an adjacent gate." Run the §4 coverage procedure regardless of execution tool.
- **`row_count_anomaly` against a baseline** has no clean native primitive in vanilla dbt/GE; use `elementary`/`re_data`, a `dbt_utils` package test, or fall back to `dq_checks.py`'s baseline-aware check.

See `10-tool-matrix-airflow-dbt-spark-warehouses.md` for the concrete dbt/GE/Airflow wiring snippets.

---

## 9. Phase 4 exit checklist (copy-paste)

```
PHASE 4 — DATA-QUALITY GATES  [HARD]
  ENTRY: [ ] P3 = PASS (idempotency key + load mode proven)
  EXIT (all true):
    [ ] every downstream-feeding table has >=1 BLOCKING DQ gate
    [ ] coverage table built: every transform/publish node has an ADJACENT blocking dq_gate
    [ ] HARD: 0 transform/publish nodes without an upstream blocking gate (golden rule #2)
    [ ] keys: not_null + unique(idempotency_key) are blocking on every target
    [ ] quarantine target defined (schema = target + metadata) with a re-drive path
    [ ] dead-letter target defined (raw payload + error) with a replay path
    [ ] row_count_anomaly uses a BASELINE, not a static threshold, where volume varies
    [ ] pre-publish gate blocks (never quarantines) on the published table
    [ ] dq-suite.json written; dq_checks.py full-suite dry-run exits 0
  EVIDENCE: dq_checks.py exit 0 + gate->step coverage table (0 uncovered)
  ARTIFACT: dq-suite.json + quarantine/DLQ spec  ->  P4 = PASS
```

---

## 10. Anti-patterns table (reject these)

| Anti-pattern | Why it is forbidden | Correct move |
|---|---|---|
| Checks exist but failing rows are dropped | Silent data loss; the source bug is hidden | Route failures to quarantine (valid) / DLQ (unparseable) |
| `severity: warn` on a key/idempotency check | Bad data flows; the gate is decorative | Blocking on keys, uniqueness, impossible ranges, empty loads |
| Quarantining at the publish gate | Published table is what consumers read; partial-validity is unacceptable there | Block the publish; quarantine upstream at staging |
| `SELECT DISTINCT` / `WHERE x IS NOT NULL` in the transform "to fix" dups/nulls | Drops real rows, hides the bug, leaves no gate | Gate + quarantine; fix root cause; re-drive |
| Re-driving quarantine rows *around* the gate | Reintroduces exactly the data the gate stopped | Re-drive **through** the same gate |
| Static row-count threshold on variable volume | Alert fatigue or missed partial loads | `row_count_anomaly` vs rolling baseline (z-score/percentile) |
| Treating a 2-hops-upstream gate as covering a publish | A transform between them can reintroduce bad data | Gate must be adjacent to the protected step |
| One catch-all "bad rows" table conflating parse failures and rule failures | Different owners, different recovery; you can't triage | Separate DLQ (raw) from quarantine (typed) |
| Re-implementing checks the user's dbt/GE already runs | Reskin; drift between two sources of truth | Map onto their tool; own coverage + routing only |
| Marking P4 PASS while a blocking check fails on the dry-run | Breaks the determinism contract | Fix the data/rule; only PASS on exit 0 + 0 uncovered nodes |

---

## 11. Worked example — `fct_orders` from a paginated API

Scenario: orders arrive from a paginated REST API into `fct_orders`; `customer_id` references `dim_customer`; published to an exec revenue dashboard. Phase 3 set idempotency key `order_id`, load mode MERGE.

**Pre-load (contract check).** Page 42 returns a record with `amount: "N/A"`. The contract types `amount` as numeric → `type_cast_error`. The record goes to `orders_dlq` with `_raw_payload` and `_error_detail: "expected number for amount, got 'N/A'"`. The rest of the page loads. *DLQ, not quarantine — it never became a typed row.*

**Post-load DQ gate.** `dq_checks.py` runs the post-load gate:
- `not_null(order_id)` → pass.
- `unique(order_id)` → **412 duplicates** (the source double-sent a page on a retry). Because the load MERGEs on `order_id`, the *target* stays unique — but the staging diff surfaces the duplication; the row_count check confirms inflation.
- `range(amount, 0..1e6)` → 3 rows with `amount = -50` (refund encoded as negative where the model expects a separate `refunded` status) → these 3 rows go to `fct_orders_quarantine` with `_failed_checks: ["range(amount)"]`. *Quarantine — typed but invalid.*
- `referential(customer_id → dim_customer.id)` → 18 orphans (late-arriving customers). Because late customers are expected, these are quarantined (not blocked) and re-driven after the next `dim_customer` load.
- `row_count_anomaly` → within z-score; pass.

Blocking failures present (`range`) → `dq_checks.py` exits `1` → the DAG halts before publish. The dashboard does **not** refresh with negative-amount rows.

**Triage + re-drive.** The 3 negative-amount rows are genuinely mis-modelled refunds → the fix is to amend the upstream mapping (refund → `status='refunded'`, `amount` absolute); after the fix, replay the affected batch from the DLQ/source; the re-driven rows pass `range` and MERGE in. The 18 orphans re-drive automatically once their customers land. `_redrive_status` flows `pending → ready → redriven`.

**Pre-publish gate.** After the clean re-drive: `freshness(loaded_at ≤ 30m)` pass, `unique(order_id)` pass → publish proceeds. The dashboard refreshes with correct, complete, unique data.

**Coverage table.** Both the `stg_orders → fct_orders` transform and the `publish fct_orders` step have adjacent blocking `dq_gate` nodes → 0 uncovered → golden rule #2 satisfied.

**Ledger.** `dq_checks.py` dry-run on the clean suite exits `0`; coverage table shows 0 uncovered nodes → `P4 = PASS` with the evidence object from §7.3.

---

**Bottom line:** Phase 4 turns "we should validate data" into a deterministic gate. Every downstream step is fronted by a blocking, script-checked DQ gate; valid-but-wrong rows go to quarantine and re-drive through the gate; unparseable rows go to the DLQ and replay through the full pipeline; nothing is silently dropped or filtered. The gate is `dq_checks.py` exit `0` plus a coverage table with zero uncovered transform/publish nodes — that, and only that, sets `P4 = PASS`.
