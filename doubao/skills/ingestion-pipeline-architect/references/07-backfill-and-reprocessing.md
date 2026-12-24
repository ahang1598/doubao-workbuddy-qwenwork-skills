# 07 — Backfill & Reprocessing (Phase 6)

> Loaded when designing a backfill, a historical reprocessing job, or a replay. This is a **HARD** gate (golden rule #5: every backfill must be idempotent and bounded). SKILL.md holds the terse gate definition; this file holds the design contract, the safe patterns, the corruption anti-patterns, the downstream-recompute ordering rules, and the dry-run proof recipe that becomes the `P6` ledger evidence.

A backfill is the single most dangerous operation in a pipeline: it writes to *production history* at scale, usually under time pressure ("the dashboard's been wrong for 18 months, fix it tonight"), and the failure mode — double-counted totals, silently dropped rows, corrupted partitions — is invisible until a business user notices the numbers are off. The whole point of Phase 6 is to make a backfill **re-runnable to the row** before it touches anything, and to prove it.

**Entry gate:** `P5 = PASS` (the DAG exists with true-dependency edges and retries).
**Exit gate (HARD):** the backfill is parameterized by window, idempotent (re-runnable), bounded/chunked, has an explicit downstream-recompute order and a late-arriving-correction story, and a **dry-run proof** shows re-running one window yields identical row counts (`dq_checks.py idempotency_rerun` over the window → `delta_rows == 0`, exit 0).
**Artifact:** `backfill-plan.md`. → `P6 = PASS`.

---

## 1. Vocabulary — three operations people conflate

These are different jobs with different safety profiles. Name the one you are doing; do not let "backfill" become a catch-all.

| Operation | What it means | Trigger | Source of data |
|---|---|---|---|
| **Backfill** | Load a historical time range that was never loaded, or was loaded incompletely. | New pipeline, new column, gap from an outage. | The original source (or raw landing). |
| **Reprocessing** | Re-derive already-loaded data because the *transform logic changed* (a bug fix, a new business rule). | Code change, definition change. | Existing raw/staging layer (no re-extract). |
| **Replay** | Re-deliver events/records to re-drive the pipeline, usually to recover from a sink-side failure. | Lost writes, DLQ drain, consumer reset. | Event log, raw landing bucket, or DLQ. |

Why it matters: a **reprocessing** job must NOT re-extract from the source (the source may have moved on, e.g. mutable API records). A **backfill** of a gap MUST re-extract. A **replay** must respect idempotency or it double-counts. Choosing the wrong source layer is the most common backfill bug after non-idempotency.

---

## 2. The non-negotiable: idempotent backfill design

A backfill is **idempotent** iff running it twice over the same window produces the same final table state as running it once. Everything in this section serves that property.

### 2.1 The four design requirements (all mandatory for the HARD gate)

1. **Window-parameterized.** The job takes an explicit `[window_start, window_end)` and operates only on that range. No "since the beginning of time," no implicit "everything." Half-open intervals (`>= start AND < end`) so adjacent windows never overlap or gap.
2. **Idempotent within a window.** Re-running a single window must add 0 net rows and change no row twice. This is achieved by **MERGE on the idempotency key** or **atomic partition-replace** (§3) — never DELETE-then-INSERT (§7).
3. **Bounded / chunked.** The full range is split into bounded chunks (by day/week/partition) so a failure resumes from the last completed chunk, memory/cost stay capped, and the warehouse isn't melted by one 18-month scan.
4. **Downstream-recompute aware.** Backfilling a base table is half the job; every dependent table must be recomputed in dependency order over the same window (§5), or the totals stay wrong downstream.

### 2.2 The backfill plan contract (`backfill-plan.md`)

This is the durable Phase 6 artifact. Fill every field; an empty field is a `P6` blocker.

```yaml
backfill_plan:
  target_table: analytics.fct_orders
  operation: backfill            # backfill | reprocess | replay
  reason: "fct_orders missing rows for 2024-01-01..2025-06-30 (outage gap)"

  window:
    column: order_updated_at      # the bounding column (event-time, NOT processing-time)
    start: "2024-01-01T00:00:00Z" # inclusive
    end:   "2025-07-01T00:00:00Z" # EXCLUSIVE (half-open)
    timezone: UTC

  chunking:
    grain: day                    # day | week | month | partition
    chunks: 547
    max_parallel: 4               # concurrency cap (cost control)
    resume_from: null             # last completed chunk; set on resume

  source_layer: raw.stripe_orders # where data comes from: source | raw | staging | dlq
  load_mode: merge                # merge | partition_replace  (NEVER append for backfill)
  idempotency_key: [order_id]     # from load-spec.md (Phase 3)
  keep_latest_by: order_updated_at

  downstream_recompute:           # dependency-ordered; see §5
    - table: analytics.fct_orders_daily
      mode: partition_replace
      partition_col: order_date
    - table: analytics.mart_revenue
      mode: merge
      key: [order_date, region]

  late_arriving_policy: accept_and_correct   # see §6 and 09-late-and-out-of-order-events.md
  reconciliation:
    method: row_count_by_window     # compare backfilled counts vs source counts per chunk
    tolerance: "0 rows (exact)"

  isolation:
    write_to_shadow_first: true     # write to a shadow/staging table, validate, then swap
    block_concurrent_incremental: true  # pause the normal incremental load during backfill

  proof:
    recipe: "dq_checks.py idempotency_rerun over chunk 2024-03-01..2024-03-02"
    expected: "delta_rows == 0, exit 0"
```

---

## 3. Safe patterns (use exactly one per target)

### 3.1 MERGE-by-window (the default for keyed tables)

Use when the target has an idempotency key (it must, after Phase 3). Each chunk MERGEs source rows in `[start, end)` keyed on the idempotency key, keeping the latest by the watermark.

```sql
-- chunk = one day; :start/:end are the half-open window for this chunk
MERGE INTO analytics.fct_orders AS tgt
USING (
  SELECT * FROM raw.stripe_orders
  WHERE order_updated_at >= :start AND order_updated_at < :end
  QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_updated_at DESC) = 1
) AS src
ON tgt.order_id = src.order_id
WHEN MATCHED AND src.order_updated_at > tgt.order_updated_at
  THEN UPDATE SET ...
WHEN NOT MATCHED
  THEN INSERT (...) VALUES (...);
```

Properties: re-running the chunk re-MERGEs the same rows → 0 net change (the `QUALIFY`/dedup makes it deterministic, the `MATCHED AND >` makes the update a no-op on identical data). Resumable per chunk. This is the pattern that satisfies the dry-run proof.

### 3.2 Partition-replace (atomic, for partitioned tables)

Use when the target is partitioned by the window grain (e.g. daily partitions on `order_date`) and the source can produce the *complete* contents of a partition. Build the partition's new contents in a staging area, then **atomically swap** the partition. This is fully idempotent because the partition is replaced wholesale, not mutated.

```sql
-- BigQuery: write the day's full result to a temp table, then atomically replace the partition
CREATE OR REPLACE TABLE _stg.fct_orders_20240301 AS
  SELECT * FROM raw.stripe_orders
  WHERE order_date = DATE '2024-03-01';

-- atomic partition overwrite
MERGE INTO analytics.fct_orders$20240301 AS t    -- partition decorator
USING _stg.fct_orders_20240301 AS s ON FALSE
WHEN NOT MATCHED BY SOURCE THEN DELETE
WHEN NOT MATCHED BY TARGET THEN INSERT ROW;
```

```sql
-- Spark / Iceberg / Delta: dynamic partition overwrite, replaces only touched partitions atomically
df_day.writeTo("analytics.fct_orders")
      .overwritePartitions()   -- replaces matching partitions transactionally
```

Properties: idempotent by construction (the partition's prior contents are discarded), no key needed, naturally chunked by partition. **Caveat:** you must produce the *whole* partition — partial partition data turns this into silent data loss. Use this only when the source can reconstruct the full partition.

### 3.3 Choosing between them

| Situation | Pattern |
|---|---|
| Keyed table, source emits only changed rows | **MERGE-by-window** (§3.1) |
| Partitioned table, source can emit a full partition | **Partition-replace** (§3.2) |
| Append-only event facts (no updates, immutable) with a natural dedup key | MERGE on `event_id` (still not raw append — re-runs would dupe) |
| No idempotency key and not partitionable | **STOP** — this is a Phase 3 failure, not a backfill problem. You cannot safely backfill a table you cannot safely load. Return to P3. |

---

## 4. History-safety: never double-count

The corruption that prompts most backfill requests is **double-counting**: a re-run adds the rows again. The defenses, in order of preference:

1. **MERGE / partition-replace, never append** (§3). Appending into a backfill is golden-rule-#1 violation at scale.
2. **Half-open, non-overlapping windows.** Chunk `[d, d+1)` never includes the boundary of `[d+1, d+2)`. Off-by-one on window boundaries silently duplicates or drops the boundary rows.
3. **Dedup before MERGE.** The `QUALIFY ROW_NUMBER() ... = 1` (or `DISTINCT ON`) collapses multiple versions of a key within the window to one, so a chunk that contains two updates to the same record lands the latest, not both.
4. **Shadow-then-swap isolation.** Write the backfill to a shadow table, run DQ + reconciliation against it, then swap/MERGE into production. A failed backfill never leaves a half-written production table.
5. **Pause the incremental load during the backfill window** (or make them write the same way). The classic corruption: the nightly incremental MERGE and the manual backfill INSERT race on the same rows. If both are MERGE on the same key they're safe; if either appends, you double-count. Set `isolation.block_concurrent_incremental: true` unless you've proven both paths are idempotent on the same key.

---

## 5. Downstream recompute (the half everyone forgets)

Backfilling `fct_orders` and stopping there leaves `fct_orders_daily`, `mart_revenue`, and the dashboard reading stale aggregates. The base-table fix is invisible to consumers until every dependent table is recomputed **over the same window, in dependency order.**

### 5.1 The recompute algorithm

1. **Topologically sort** the lineage subgraph rooted at the backfilled table (from the lineage map in `08-observability-freshness-lineage-alerting.md`). Recompute strictly parents-before-children.
2. **Scope each recompute to the affected window**, not the whole table. A daily aggregate only needs the days the backfill touched.
3. **Use the same idempotent pattern** at each level (MERGE-by-window or partition-replace). A recompute is itself a backfill of the derived table — all four §2.1 requirements apply recursively.
4. **Invalidate caches / BI extracts** for the affected window last, after every table is recomputed. Refreshing the dashboard before the marts are recomputed shows wrong numbers and erodes trust mid-fix.

### 5.2 Worked dependency order

```
raw.stripe_orders            (backfilled: MERGE window)
        │
        ▼
analytics.fct_orders         (recompute: MERGE on order_id over window)
        │
        ├──► analytics.fct_orders_daily   (recompute: partition_replace per order_date in window)
        │            │
        │            ▼
        │     analytics.mart_revenue      (recompute: MERGE on [order_date,region] over window)
        │
        └──► analytics.fct_customer_ltv   (recompute: MERGE on customer_id;  NOTE: window is
                                            customers TOUCHED in the order window, not order dates)
```

Note the trap in the last edge: an aggregate keyed on a *different dimension* (customer) than the backfill window (order time) cannot be window-scoped on the backfill column. You must recompute every **customer who had an order in the window**, then re-aggregate those customers' full history. Record the recompute *scope expression* per downstream table in `backfill-plan.md`, not just the table name.

---

## 6. Late-arriving corrections

Late/out-of-order data (full treatment in `09-late-and-out-of-order-events.md`) intersects backfill in one specific way: a window you already "closed" gets new or corrected rows. The policy must be declared in the plan.

| Policy | Behavior | When to use | Backfill mechanics |
|---|---|---|---|
| `accept_and_correct` | Late rows re-MERGE into their true (historical) window; downstream re-aggregates that window. | Mutable sources (Stripe), financial data where correctness > latency. | Re-run the MERGE-by-window for the affected window + downstream recompute (§5). |
| `watermark_with_grace` | Accept lateness up to a grace period; beyond it, side-output. | Streaming with bounded lateness. | Window stays open for the grace period; one final recompute at grace expiry. |
| `drop` | Discard rows past the watermark. | Only when downstream tolerates it AND it's documented as accepted-risk. | None — but record the drop count for reconciliation. |
| `side_output_to_dlq` | Late rows go to a DLQ for manual/scheduled re-drive. | High-lateness, low-volume corrections. | Periodic DLQ-drain backfill (§8.3). |

The key discipline: **a late row corrects the historical window it belongs to (by event-time), never the window it arrived in (processing-time).** Loading a March correction into June's partition is the single most common late-data backfill bug.

---

## 7. The corruption anti-pattern: DELETE-then-INSERT

This is the canonical "backfill that corrupts history." Reject it in any plan.

```sql
-- ANTI-PATTERN — do not do this
DELETE FROM analytics.fct_orders WHERE order_date BETWEEN '2024-01-01' AND '2025-06-30';
INSERT INTO analytics.fct_orders SELECT * FROM raw.stripe_orders
  WHERE order_date BETWEEN '2024-01-01' AND '2025-06-30';
```

Why it is forbidden:

1. **Not atomic.** If the job dies between DELETE and INSERT (OOM, timeout, network), production now has a **hole** — 18 months of orders gone, and the partial INSERT may have committed nothing. There is no transaction wrapping both across most warehouses at this scale.
2. **Not re-runnable safely.** Re-running re-DELETEs (fine) then re-INSERTs — but if the INSERT is plain append and the source has duplicates or the previous run partially inserted, you double-count. DELETE+INSERT only *looks* idempotent.
3. **Inclusive `BETWEEN` boundary bug.** `BETWEEN a AND b` is inclusive on both ends; adjacent backfills on `b` overlap and duplicate the boundary day. Half-open `>= a AND < b` is the only safe form.
4. **Unbounded scan.** One 18-month DELETE+INSERT is a single giant statement: no chunking, no resume, maximal lock/cost, and a full re-run from scratch if it fails at 90%.
5. **Races the incremental load.** Between the DELETE and the INSERT, the nightly incremental can land rows into the hole, which the INSERT then duplicates or clobbers.

**The fix is §3:** windowed, chunked, idempotent MERGE (or atomic partition-replace), shadow-then-swap, with the incremental paused or proven co-idempotent.

---

## 8. Replay strategies (recovering delivery)

Replay re-drives records through the pipeline. The source layer dictates the risk.

### 8.1 Replay from source
Re-extract from the origin (API/DB) for a window. **Only valid when the source still holds the historical data unchanged.** Mutable APIs (Stripe customers) return *current* state, not historical — replaying from source overwrites history with today's values. Use only for immutable/append-only sources or true CDC logs with retention covering the window.

### 8.2 Replay from raw landing
Re-process records already captured in the raw/landing layer (S3/GCS bucket, raw table). **Preferred for reprocessing** (logic changes) because it's deterministic — the bytes don't change — and avoids re-hitting source rate limits. Requires that you land raw immutable copies before transform (a Phase 0/1 design choice). Idempotency still required: re-running the same raw files must MERGE, not append.

### 8.3 Replay from DLQ
Drain the dead-letter queue: records that failed parsing/contract/DQ. Fix the underlying cause (parser, contract, coercion), then re-drive the DLQ records through the *full* gate chain — they must pass DQ this time, or they return to the DLQ. Never bypass gates on a DLQ drain ("just force them in"); that re-poisons downstream. Track DLQ-drain success/return counts for reconciliation.

| Replay source | Re-extracts? | Safe for mutable source? | Best for |
|---|---|---|---|
| From source | yes | no (returns current state) | immutable sources, CDC logs |
| From raw landing | no | yes | reprocessing after logic change |
| From DLQ | no | yes | recovering failed/rejected records |

---

## 9. Dry-run proof recipe (the P6 gate evidence)

The HARD gate is satisfied only by a machine verdict. Do this before backfilling anything for real, on a single representative chunk.

1. Pick one chunk (e.g. one day) representative of the window.
2. Run the backfill for that chunk into the production table (or shadow) once. Record the resulting row count `N1`.
3. Run the **same chunk again** and capture the count `N2`. Use `dq_checks.py idempotency_rerun` which loads twice into a temp/shadow and computes `delta_rows`.
4. **PASS** iff `delta_rows == 0` (i.e. `N2 == N1`) and exit code `0`. Any positive delta means the backfill is non-idempotent → DELETE-then-INSERT or append snuck in → **FAIL the gate, do not run the full backfill.**

```bash
# Phase 6 proof — idempotency over a single window chunk
python scripts/dq_checks.py \
  --config dq-suite.backfill.json \
  --data raw_orders_2024-03-01.parquet \
  --out dq-backfill-report.json
# dq-suite.backfill.json contains one check:
#   { "type": "idempotency_rerun", "key": ["order_id"],
#     "load_mode": "merge", "window": ["2024-03-01","2024-03-02"], "blocking": true }
# PASS  -> exit 0, report.idempotency_rerun.delta_rows == 0
```

### 9.1 Reconciliation (beyond idempotency)

Idempotency proves "re-running doesn't corrupt." Reconciliation proves "the backfill is *complete and correct*." After the full backfill:

- **Row-count by window:** for each chunk, `count(target where window) == count(source where window)` (within declared tolerance). A persistent shortfall means dropped rows; a surplus means duplication slipped through.
- **Aggregate spot-check:** sum a known metric (e.g. total revenue) for a window where you know the true value (a closed accounting period) and assert it matches.
- **Boundary check:** verify the chunks at window edges (`start`, `end`) have neither gaps nor overlaps with adjacent already-loaded data.

Record the reconciliation result alongside the idempotency proof in `gate_evidence`.

---

## 10. Worked example — backfill 18 months into a partitioned table

Scenario (Eval 4): *"We need to backfill 18 months of events into our partitioned `fct_orders` table; last time we corrupted the totals."* Source is `raw.stripe_orders` (already landed), target partitioned by `order_date`, downstream `fct_orders_daily` and `mart_revenue`.

**Diagnose the prior corruption.** "Corrupted totals" + manual backfill = almost certainly DELETE-then-INSERT or an append that ran twice (§7). Confirm by checking for duplicate `order_id`s in the previously-backfilled range.

**Design (writes `backfill-plan.md`):**
- *Operation:* backfill from `raw` (no re-extract — Stripe is mutable; raw landing is the safe source, §8.2).
- *Window:* `order_updated_at >= 2024-01-01 AND < 2025-07-01`, UTC, half-open.
- *Chunking:* by day → 547 chunks, `max_parallel: 4` (cost cap), resumable from last completed chunk.
- *Pattern:* the table is partitioned by `order_date` and `raw` can reconstruct a full day → **partition-replace** (§3.2), atomic per partition, idempotent by construction. (If only changed rows were available, we'd use MERGE-by-window on `order_id` instead.)
- *Isolation:* `block_concurrent_incremental: true` for the run; write each day to `_stg` then atomically swap the partition.
- *Downstream recompute (dependency order, §5):* `fct_orders_daily` partition-replace per `order_date` in window → `mart_revenue` MERGE on `[order_date, region]` over window → refresh BI extract last.
- *Late policy:* `accept_and_correct` (Stripe updates old orders) → any later correction re-runs the affected day's partition + downstream recompute.

**Prove (P6 gate, §9):** run day `2024-03-01` partition-replace twice via `dq_checks.py idempotency_rerun` → `delta_rows = 0`, exit 0. Reconcile: `count(fct_orders where order_date='2024-03-01') == count(raw where order_date='2024-03-01')`, exact. → evidence captured.

**Ledger row:**

```json
{ "id": "P6", "name": "Backfill & Reprocessing", "status": "PASS",
  "gate_evidence": {
    "script": "dq_checks.py", "exit_code": 0,
    "summary": "partition-replace per order_date; idempotency_rerun on 2024-03-01 delta_rows=0; row-count reconcile exact; downstream recompute order [fct_orders_daily -> mart_revenue]",
    "report": "dq-backfill-report.json"
  },
  "artifact_path": "backfill-plan.md",
  "checked_by": "dq_checks.py", "checked_at": "2026-06-23T11:20:00Z" }
```

**Contrast with the rejected approach.** The original `DELETE FROM fct_orders WHERE order_date BETWEEN '2024-01-01' AND '2025-06-30'; INSERT SELECT ...` is rejected for every reason in §7: non-atomic (hole on crash), inclusive boundary (duplicate edge days), unbounded (no resume), append-prone (double-count on re-run), and it skips downstream recompute so the marts stay wrong. It also "corrupted the totals" because the incremental load raced the manual INSERT.

---

## 11. Backfill readiness checklist (copy-paste)

```
BACKFILL / REPROCESSING — PHASE 6  [HARD]
  ENTRY: [ ] P5 = PASS  [ ] idempotency_key + load_mode known from load-spec.md (P3)

  DESIGN:
    [ ] operation named: backfill | reprocess | replay
    [ ] source_layer chosen correctly (source / raw / staging / dlq) for that operation
    [ ] window is half-open [start, end) on an EVENT-TIME column, timezone explicit
    [ ] chunked by a bounded grain; max_parallel set (cost cap); resumable
    [ ] pattern is MERGE-by-window OR partition-replace — NEVER append, NEVER DELETE+INSERT
    [ ] shadow-then-swap isolation; concurrent incremental paused or proven co-idempotent
    [ ] dedup-within-window in place (QUALIFY/ROW_NUMBER or DISTINCT ON)

  DOWNSTREAM:
    [ ] dependent tables listed in topological (parent-before-child) order
    [ ] each downstream recompute window/scope expression specified (mind cross-dimension aggs)
    [ ] BI extracts / caches invalidated LAST

  LATE DATA:
    [ ] late_arriving_policy declared; late rows correct their EVENT-TIME window

  PROOF (gate evidence):
    [ ] dry-run: re-run one chunk -> dq_checks.py idempotency_rerun delta_rows == 0, exit 0
    [ ] reconciliation: row-count by window == source within tolerance
    [ ] aggregate spot-check on a known-true window matches

  ARTIFACT: backfill-plan.md  ->  P6 = PASS
```

---

## 12. Anti-patterns table (reject these)

| Anti-pattern | Why forbidden | Correct move |
|---|---|---|
| DELETE-then-INSERT backfill | Non-atomic (hole on crash), append-prone double-count, unbounded | Windowed MERGE / atomic partition-replace (§3) |
| Plain `INSERT ... SELECT` for the range | Re-run duplicates every row; not idempotent | MERGE on idempotency key |
| Unbounded "reload everything" | No resume, max cost/lock, full restart on failure | Chunk by day/week/partition with resume |
| `BETWEEN a AND b` window | Inclusive boundary → adjacent backfills duplicate edge rows | Half-open `>= a AND < b` |
| Re-extracting a mutable source for history | Returns current state, overwrites history | Replay from raw landing (§8.2) |
| Backfilling base table only | Downstream marts/dashboards stay wrong | Topo-ordered downstream recompute (§5) |
| Loading a late correction into the arrival window | Corrupts the wrong period | Correct the row's event-time window (§6) |
| Running backfill alongside the incremental load | The two writers race → double-count | Pause incremental or prove both MERGE on same key |
| Force-draining DLQ past the gates | Re-poisons downstream | Fix the cause; re-drive through the full DQ chain (§8.3) |
| Marking P6 PASS without a re-run proof | Breaks the determinism contract (§9) | `idempotency_rerun` delta_rows == 0 before any real run |

---

## 13. Cross-references

| For… | See |
|---|---|
| Why MERGE/keys exist (idempotency key + load_mode) | `04-idempotency-and-load-semantics.md` (Phase 3) |
| Late / out-of-order event policy in depth | `09-late-and-out-of-order-events.md` |
| The DAG that runs the backfill + recompute edges | `06-orchestration-dag-patterns.md` (Phase 5) |
| Lineage map used to order downstream recompute | `08-observability-freshness-lineage-alerting.md` (Phase 7) |
| `dq_checks.py idempotency_rerun` config | `05-data-quality-gates-and-deadletter.md` (Phase 4) |
| Tool-specific MERGE / partition-replace / dynamic-overwrite syntax | `10-tool-matrix-airflow-dbt-spark-warehouses.md` |
| The gate, ledger row, and FAIL/resume rules | `00-governance-and-phase-gates.md` |
| "unsafe backfill" failure-mode row in the final audit | `11-production-readiness-audit.md` (Phase 8) |

**Bottom line:** a backfill is only allowed to touch production after it is proven re-runnable to the row. Window it, chunk it, MERGE or partition-replace it, recompute downstream in order, and prove `delta_rows == 0` on a re-run. DELETE-then-INSERT is never the answer. Until the proof is in the ledger, `P6` is `PENDING`.
