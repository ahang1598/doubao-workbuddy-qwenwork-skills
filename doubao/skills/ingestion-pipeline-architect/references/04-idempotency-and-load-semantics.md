# Reference 04 — Idempotency & Load Semantics (Phase 3)

> **Loaded when:** choosing idempotency keys, load mode, partitioning, or dedup strategy (Phase 3).
> **Gate it serves:** Phase 3 exit gate (HARD). Every target table must declare an **idempotency key** AND a **load mode**; **append-only is rejected for any source whose profile `update_pattern` is `updatable` or `deletable`** (golden rule #1); and a dedup/MERGE strategy must prove that re-running the same load produces **no new rows** (`dq_checks.py idempotency_rerun`).
> **Upstream inputs:** `source-profile.json` (Phase 0) — specifically `update_pattern`, `key_candidates`, `ordering`; and `contracts/<source>.yml` (Phase 2) — field types + nullability.
> **Downstream artifact:** a `load-semantics` block per target table (schema in § 9), recorded as Phase 3 ledger evidence.

The single defensible definition this skill enforces:

> **A load step is idempotent if applying it N≥1 times with the same input batch leaves the target table in the same state as applying it once.** Not "approximately the same." Identical row count, identical key set, identical latest values. This is provable by re-running and diffing — and we require the proof, not the claim.

Everything in Phase 3 exists to make that property *true by construction* and then *verified by script*.

---

## 1. The idempotency key — selection decision

The idempotency key is the column (or column set) that uniquely identifies a **logical record** from the source, such that two rows with the same key are the same entity and the later one supersedes the earlier. It is the MERGE/upsert join key. It is **not** necessarily the warehouse surrogate key.

### 1.1 Three kinds of key — pick in this priority order

| Priority | Kind | What it is | When to use | Risk if misused |
|---|---|---|---|---|
| 1 | **Natural key** | A source-owned identifier that is stable and unique (`stripe.customer.id`, `order_id`, `(account_id, event_id)`) | The source guarantees it is unique and immutable | If the source recycles or mutates it, MERGE silently overwrites the wrong row |
| 2 | **Composite natural key** | Two+ source fields that are jointly unique (`(store_id, sku, business_date)`, `(device_id, event_ts, seq)`) | No single field is unique but a tuple is | Missing one component → false dedup collapses distinct rows |
| 3 | **Derived / hashed key** | A deterministic hash of the immutable identifying fields (`sha256(lower(email) || '|' || signup_ts)`) | No natural key exists and you cannot trust any single field | Hashing mutable fields makes the "same" record look new every load |

> **Golden rule for derived keys:** hash **only immutable identifying fields**. Never hash a field that the source can update (status, amount, updated_at). If you hash mutable fields, the key changes when the record changes, every update inserts a new row, and you have re-invented the append-duplicate bug with extra steps.

### 1.2 Key selection algorithm (run this)

```
1. From source-profile.json, read key_candidates (high cardinality, low null %).
2. Is there a single candidate with null_pct == 0 AND cardinality == row_count
   (unique on the sample)?
     YES → candidate is a natural-key candidate. Go to 3.
     NO  → try to assemble a composite from candidates whose product is unique
           on the sample. Found? → composite key. Go to 3. Else → go to 5.
3. Is the candidate field immutable at the source? (Check Phase 0 update_pattern
   notes + contract semantics. PKs of OLTP tables, event ids, externally-issued
   ids are usually immutable; status/email/name are not.)
     YES → adopt as idempotency key. DONE.
     NO  → it is not a valid idempotency key (it can change). Go to 4.
4. Is there a *different* immutable field? Use it (go to 3). Otherwise go to 5.
5. No trustworthy natural/composite key. Construct a derived key:
   sha256 over the immutable identifying fields ONLY, normalized
   (trim, lowercase emails, canonical timestamp format). DONE — and FLAG it as
   a residual risk in the ledger because a derived key inherits the weakest
   assumption among its inputs.
```

### 1.3 Normalization before keying (mandatory)

A key is only as good as its canonical form. Before comparing/hashing, normalize:

- **Strings:** `trim`; lowercase where case is not semantic (emails, hostnames). Do **not** lowercase user-facing names blindly.
- **Timestamps:** normalize to UTC and a canonical format (`YYYY-MM-DDTHH:MM:SS.ffffffZ`). A key that mixes `2026-06-23T10:00:00Z` and `2026-06-23T06:00:00-04:00` for the same instant will double-load.
- **Numbers:** fix precision/scale (a decimal `10.0` vs `10.00` must hash identically — cast to a canonical type first).
- **Nulls:** decide a sentinel for null components of a composite key (e.g. coalesce to `'\x00'`), and document it. `NULL <> NULL` means rows with a null component never MERGE-match and append forever.

---

## 2. Load-mode decision table

The load mode is **dictated by the source `update_pattern` from Phase 0**, not by preference. This table is the enforcement core of golden rule #1.

| Source `update_pattern` | Meaning | Legal load modes | Illegal | Default choice |
|---|---|---|---|---|
| `insert_only` (append-only, immutable) | Rows are written once, never updated or deleted (immutable events, append logs) | **Append (dedup-on-key)**, or MERGE (insert-only branch) | — | **Append with key-dedup** (cheapest; still must dedup replays) |
| `updatable` | Existing rows change in place (CRM records, mutable OLTP rows) | **MERGE / upsert** keyed on idempotency key | **Append-only** | **MERGE** (update on match, insert on no-match) |
| `deletable` | Rows can be hard-deleted at the source | **MERGE + soft-delete flag**, or **full-diff reconcile** | Append-only; MERGE-without-delete-handling | **MERGE with `is_deleted` reconcile** |
| `soft_delete` | Source marks `deleted_at`/`is_deleted` instead of removing | **MERGE** (the delete is just another column update) | Append-only | **MERGE** |
| `snapshot` (full dump each run) | Each extract is a complete state snapshot | **Full-refresh (replace)**, or **MERGE + diff-delete** | Blind append | **MERGE + diff-delete** if history matters, else full-refresh |

> **The hard gate:** if `update_pattern ∈ {updatable, deletable}` and the proposed load mode is `append`, the Phase 3 gate is **FAIL**. No override, no "we'll dedup downstream." This is golden rule #1 and it is non-negotiable.

### 2.1 Why "dedup downstream" is rejected

Teams routinely "fix" duplicate rows with `SELECT DISTINCT` or `QUALIFY ROW_NUMBER()=1` in the consuming view. This is rejected because:

- The base table still grows unbounded with garbage rows → storage + scan cost climbs forever.
- Every downstream consumer must remember to dedup; the one that forgets ships wrong numbers.
- Anomaly/row-count DQ checks on the base table fire false positives because the count is meaningless.
- A late *update* to a record is invisible: DISTINCT keeps an arbitrary duplicate, not the latest.

The fix belongs at the **load boundary** (MERGE/dedup-on-write), not in a band-aid view. If you find a downstream DISTINCT papering over a non-idempotent load, that is a Phase 3 defect, not a transform task.

### 2.2 SCD handling (when history is a requirement)

If the SLA requires keeping the *history* of changes (not just current state), the load mode changes:

| History need | Pattern | Idempotency mechanism |
|---|---|---|
| Current state only | **SCD Type 1** — MERGE overwrites in place | MERGE on idempotency key |
| Full change history | **SCD Type 2** — close old version (`valid_to = now`), insert new version | MERGE keyed on `(idempotency_key, row_hash)`; insert only when `row_hash` differs from the open version |
| Current + previous value | **SCD Type 3** — carry `prev_*` columns | MERGE on idempotency key, set `prev_x = old.x` only when changed |

> **SCD2 idempotency trap:** the naive SCD2 ("if key exists, close it and insert new") is **not** idempotent — re-running the same batch closes the just-inserted version and inserts a third. Make it idempotent by gating the insert on `row_hash <> current_open_version.row_hash`. Re-running an unchanged batch then matches the open version, sees the same hash, and does nothing. This is the SCD2 form of the rerun proof in § 6.

---

## 3. The append-only trap — the duplicate-row append bug (golden rule #1, worked)

This is the single most common silent 3am failure this skill exists to block. Walk it end to end.

### 3.1 The bug

A nightly job pulls the Stripe `customers` API and **appends** the page into `raw.customers`. Stripe customers are **updatable** (`update_pattern: updatable`). The job:

```sql
-- WRONG: non-idempotent append on an updatable source
INSERT INTO raw.customers
SELECT * FROM @staged_customers_page;
```

Failure modes this produces, all silent:
1. **Re-run / retry duplicates.** The orchestrator retries after a transient warehouse timeout (the INSERT actually committed). The same page lands twice → every customer duplicated.
2. **Overlap duplicates.** Tomorrow's pull re-fetches a customer that changed → the customer now exists in two rows with two states; no row is authoritative.
3. **Update invisibility.** A customer's email changes; the new row coexists with the old; `COUNT(DISTINCT id)` is right but `COUNT(*)` and any non-deduped aggregate are wrong.
4. **Unbounded growth.** The table grows by the full snapshot every night regardless of change volume.

### 3.2 The fix — MERGE on the idempotency key

```sql
-- RIGHT: idempotent MERGE keyed on the natural key
MERGE INTO raw.customers AS tgt
USING (
  -- dedup the incoming batch first: keep the latest per key (see §4.2)
  SELECT * FROM (
    SELECT s.*,
           ROW_NUMBER() OVER (
             PARTITION BY s.id
             ORDER BY s.updated_at DESC, s._ingested_at DESC
           ) AS rn
    FROM @staged_customers_page AS s
  ) WHERE rn = 1
) AS src
ON tgt.id = src.id                              -- idempotency key
WHEN MATCHED AND src.updated_at > tgt.updated_at -- only overwrite with newer
  THEN UPDATE SET tgt.email = src.email,
                  tgt.name  = src.name,
                  tgt.updated_at = src.updated_at,
                  tgt._ingested_at = src._ingested_at
WHEN NOT MATCHED
  THEN INSERT (id, email, name, updated_at, _ingested_at)
       VALUES (src.id, src.email, src.name, src.updated_at, src._ingested_at);
```

Why this is idempotent:
- Re-running the same page: every key MATCHES, and `src.updated_at > tgt.updated_at` is **false** (equal, not greater) → no UPDATE, no INSERT → **zero new rows, zero changes.** ✅
- Out-of-order replay of an *older* page: keys match but `src.updated_at > tgt.updated_at` is false → the stale version does **not** clobber the fresh one. ✅
- A genuine update: key matches, newer `updated_at` → exactly one UPDATE. ✅

> **The `> tgt.updated_at` guard is load-bearing.** Without it, a retried or out-of-order batch overwrites a newer value with an older one — a subtler corruption than duplicates. Always gate the UPDATE on a monotonic version column (`updated_at`, CDC LSN/SCN, Kafka offset). If the source has no reliable version column, that is a Phase 0/1 gap to surface, not paper over.

### 3.3 If the warehouse has no MERGE (or it is expensive)

| Sink | Idempotent alternative to MERGE |
|---|---|
| Postgres | `INSERT ... ON CONFLICT (key) DO UPDATE SET ... WHERE excluded.updated_at > tbl.updated_at` |
| BigQuery | `MERGE` (supported); for partitioned tables, prefer **partition-replace** of affected day partitions over row MERGE for cost |
| Snowflake | `MERGE`; or `COPY` into a staging table + `MERGE` (avoid `COPY` straight into the base table for updatable sources) |
| Redshift | `MERGE` (modern) or the classic staging + `DELETE` matched + `INSERT` *inside one transaction* |
| Delta / Iceberg / Hudi | `MERGE INTO` (Delta/Iceberg) or Hudi upsert with `recordKey` = idempotency key, `precombine` = version column |

> The staging+DELETE+INSERT pattern is **only idempotent if wrapped in a single transaction** keyed on the idempotency key. The unguarded standalone "DELETE then INSERT" backfill is the corruption anti-pattern covered in reference 07 — do not confuse the two.

---

## 4. Partitioning & dedup strategy

### 4.1 Partition key choice

The partition (or clustering) key affects both cost and the *unit of idempotent replacement*.

| Goal | Partition by | Notes |
|---|---|---|
| Cheap incremental load + backfill by window | **Event/business date** (`DATE(event_ts)`) | Lets you replace one day's partition atomically (idempotent backfill unit) |
| Fast point lookups / MERGE by key | **Cluster on the idempotency key** | Snowflake clustering / BigQuery clustering — speeds the MERGE join |
| High-volume time-series | Partition by date, sub-cluster by entity | Balances scan pruning and MERGE locality |

> Prefer **event-time / business-date** partitioning over **ingestion-time** when the source has a meaningful event time. Ingestion-time partitioning makes late events land in the wrong partition and makes window-based backfill (reference 07) unsound. (See reference 09 for event-time vs processing-time.)

### 4.2 Dedup-by-key-keep-latest (the canonical dedup)

Whenever a batch can contain more than one row per key (multi-page pulls, replays, at-least-once streams), **dedup the batch before the MERGE/insert**, keeping the latest per key:

```sql
SELECT * FROM (
  SELECT *,
         ROW_NUMBER() OVER (
           PARTITION BY <idempotency_key>
           ORDER BY <version_col> DESC, _ingested_at DESC   -- deterministic tie-break
         ) AS _rn
  FROM staging
) WHERE _rn = 1
```

- **Always add a deterministic tie-breaker** (`_ingested_at`, source offset). Without it, two rows with equal version order arbitrarily and the load is non-deterministic → not idempotent.
- For **insert-only** sources, the same pattern deduplicates retried/duplicate events by event-id before append, which is what keeps an append load idempotent.

### 4.3 Watermark + window dedup (streaming)

For streams, dedup within a bounded window of the event-id (see reference 09 for late/out-of-order handling and allowed-lateness). Keep a state store of recently-seen event-ids for the grace period; drop or side-output duplicates; emit each event-id at most once. Unbounded "remember every id forever" is not operable — bound it by the same allowed-lateness window the windowing uses.

---

## 5. Exactly-once: intent vs reality

State plainly to the user what is achievable so nobody ships a false guarantee.

| Term | What it actually means | Achievable? |
|---|---|---|
| **Exactly-once delivery** | The source/transport delivers each record exactly once | **No** in general across systems with retries/network partitions. Do not promise it. |
| **At-least-once delivery + idempotent processing** | Records may be delivered ≥1 times; processing them ≥1 times yields the same state | **Yes** — this is the practical path, and it is what we require. |
| **Effectively-once / exactly-once *processing*** | Net effect equals processing each record once, achieved via idempotent writes + dedup | **Yes** — the deliverable. Call it "effectively-once via idempotent writes," never "exactly-once delivery." |

> **The doctrine:** assume **at-least-once** everywhere (extractors retry, orchestrators retry, brokers redeliver, partial commits happen). Make every write **idempotent** (MERGE on key, dedup-on-write, partition-replace). The combination is effectively-once. This is why Phase 3 is mandatory and why the rerun proof (§ 6) is the gate — idempotency you cannot demonstrate is not idempotency you have.

Required guarantees from upstream phases for effectively-once to hold:
- A stable **idempotency key** (§ 1).
- A monotonic **version column** for the UPDATE guard (§ 3.2), or an accept-only-newer rule.
- **Atomic** load unit: the dedup+MERGE (or partition-replace) commits as one transaction. A non-atomic two-step (truncate then load) has a window where a retry double-loads or leaves the table empty.

---

## 6. Verification recipe — prove idempotency (Phase 3 gate evidence)

The Phase 3 gate is not satisfied by a declared load mode. It is satisfied by **demonstrating the rerun invariant**. This is the `dq_checks.py idempotency_rerun` check.

### 6.1 The invariant

```
state(load(batch)) == state(load(batch); load(batch))
```

Concretely, after loading the same batch twice, assert ALL of:
1. `row_count` unchanged after the second load.
2. `COUNT(DISTINCT idempotency_key)` unchanged.
3. The set of `(idempotency_key → row_hash)` pairs is identical (no value silently changed).

Checking only row count catches duplicate **inserts** but misses an UPDATE that overwrote a newer value with an older one. Check the hash set too.

### 6.2 Procedure (the check runs this)

```
1. Snapshot target into a temp/scratch table T0 (or capture count + key→hash set).
2. Execute the load with the candidate batch (MERGE/append-dedup/partition-replace).
3. Capture state S1 = (row_count, distinct_keys, {key: row_hash}).
4. Execute the IDENTICAL load again (same batch, same params).
5. Capture state S2.
6. Assert S1 == S2 on all three measures.
     EQUAL     → idempotency_rerun PASS → eligible Phase 3 ledger evidence.
     NOT EQUAL → FAIL. The load is non-idempotent. Phase 3 gate FAIL.
                  Diff the deltas and report which keys appeared / changed.
```

### 6.3 `dq_checks.py` config for the rerun check

```json
{
  "checks": [
    {
      "type": "idempotency_rerun",
      "table": "raw.customers",
      "idempotency_key": ["id"],
      "version_col": "updated_at",
      "row_hash_cols": ["email", "name", "updated_at"],
      "load_command": "load_customers",
      "blocking": true,
      "assert": ["row_count_unchanged", "distinct_keys_unchanged", "key_hash_set_unchanged"]
    }
  ]
}
```

Exit semantics: any blocking check fails → `dq_checks.py` exits `1`, which blocks the DAG and forbids `P3=PASS`. A passing run writes a `gate_evidence` summary into the ledger:

```json
{"id": "P3", "name": "idempotency_load_semantics", "status": "PASS",
 "gate_evidence": "idempotency_rerun raw.customers: rows 41,203 -> 41,203 (Δ0); distinct id 41,203 -> 41,203 (Δ0); key->hash set identical; PASS",
 "artifact_path": "load-semantics/raw.customers.json", "checked_at": "2026-06-23T11:04:22Z"}
```

> **Never set `P3=PASS` without an `idempotency_rerun` evidence line for every target table.** A declared MERGE is a claim; the rerun is the proof. Golden rule #8: if it isn't in the ledger, it didn't happen.

### 6.4 Eval-friendly fixture proof (zero infra)

For environments without a warehouse, `dq_checks.py` runs the same logic against a CSV/JSON fixture: it applies the declared load mode (in-memory MERGE/dedup) to a small fixture twice and asserts the three measures. This lets the gate run in CI/evals with no credentials — the same invariant, smaller stage.

---

## 7. Per-table load-semantics checklist (copy-paste per target)

```
[ ] update_pattern read from source-profile.json: ____________
[ ] idempotency key chosen: ____________   kind: natural | composite | derived
[ ] key fields are IMMUTABLE at source (verified, not assumed)
[ ] normalization rules for key declared (trim/lower/ts-UTC/precision/null-sentinel)
[ ] load mode chosen: append-dedup | MERGE | MERGE+soft-delete | full-diff | SCD2
[ ] load mode is LEGAL for the update_pattern (§2 table)   ← golden rule #1
[ ] version/ordering column for UPDATE guard: ____________ (or "accept-newer" rule)
[ ] batch dedup-by-key-keep-latest with deterministic tie-break in place
[ ] load unit is atomic (single transaction / partition-replace)
[ ] partition/cluster key chosen (prefer event/business date): ____________
[ ] SCD requirement assessed (Type 1 / 2 / 3 / none)
[ ] idempotency_rerun check defined in dq-suite.json (blocking=true)
[ ] idempotency_rerun PASS recorded as P3 gate_evidence in ledger
[ ] residual risks flagged (e.g. derived key, no version column, soft-delete gaps)
```

A target table cannot exit Phase 3 with any box unchecked.

---

## 8. Anti-patterns (auto-reject these on sight)

| Anti-pattern | Why it fails | Correct move |
|---|---|---|
| `INSERT INTO ... SELECT` from an updatable source | Re-runs and overlaps duplicate every record | MERGE on idempotency key (§3.2) |
| MERGE with **no version guard** | Out-of-order/retried batches overwrite newer with older | Add `WHEN MATCHED AND src.version > tgt.version` |
| Hashing **mutable** fields into the key | Every update looks like a new record → re-invented dup bug | Hash only immutable identifying fields (§1.1) |
| Dedup with `DISTINCT` / `ROW_NUMBER` in a downstream view | Base table still corrupt + costly; updates invisible | Fix at the load boundary, not the consumer (§2.1) |
| Standalone `DELETE` then `INSERT` (not in one txn) | Crash/retry between steps → empty table or double load | Atomic MERGE or partition-replace in a transaction |
| Naive SCD2 (close+insert unconditionally) | Re-running the same batch inserts a third version | Gate insert on `row_hash <> open_version.row_hash` (§2.2) |
| Ingestion-time partitioning for event data | Late events land in wrong partition; breaks window backfill | Partition by event/business date (§4.1, ref 09) |
| Composite key with a NULL-able component, no sentinel | `NULL <> NULL` → those rows never match → append forever | Coalesce nulls to a documented sentinel (§1.3) |
| `P3=PASS` with only a row-count rerun check | Misses older-overwrites-newer corruption | Also assert key→hash set unchanged (§6.1) |
| Promising "exactly-once delivery" | Not achievable across retrying systems | Say "effectively-once via idempotent writes" (§5) |

---

## 9. Output contract — the `load-semantics` block

This is the durable Phase 3 artifact per target table (one JSON object per table). It is what the ledger's `artifact_path` points to and what later phases (backfill, audit) consume.

```json
{
  "table": "raw.customers",
  "source": "stripe_customers_api",
  "update_pattern": "updatable",
  "idempotency_key": {
    "kind": "natural",
    "fields": ["id"],
    "immutable_verified": true,
    "normalization": {"id": "trim"}
  },
  "load_mode": "merge",
  "version_col": "updated_at",
  "update_guard": "src.updated_at > tgt.updated_at",
  "batch_dedup": {
    "partition_by": ["id"],
    "order_by": ["updated_at DESC", "_ingested_at DESC"]
  },
  "atomic_unit": "single_merge_transaction",
  "partitioning": {"key": "DATE(updated_at)", "strategy": "cluster"},
  "scd": {"type": 1, "history_required": false},
  "soft_delete": {"enabled": false},
  "idempotency_proof": {
    "check": "idempotency_rerun",
    "asserts": ["row_count_unchanged", "distinct_keys_unchanged", "key_hash_set_unchanged"],
    "last_result": "PASS",
    "evidence": "rows 41,203 -> 41,203 (Δ0); distinct id Δ0; key->hash set identical",
    "checked_at": "2026-06-23T11:04:22Z"
  },
  "residual_risks": []
}
```

Field requirements:
- `idempotency_key.fields` — non-empty; `immutable_verified` must be `true` or a residual risk must be listed.
- `load_mode` — must be legal for `update_pattern` per § 2 (this is the golden-rule-#1 machine check).
- `version_col` + `update_guard` — required for `merge` unless an `accept_newer` rule is documented in `residual_risks`.
- `idempotency_proof.last_result` — must be `PASS` for the table to count toward `P3=PASS`.
- `residual_risks` — array of strings; a derived key, a missing version column, or an unverified-immutability key MUST appear here and is carried into the Phase 8 failure-mode matrix.

---

## 10. Worked example — `fct_orders` duplicate-order fix (Eval 2 walkthrough)

**Symptom (user):** "My nightly job appends API rows into `fct_orders` and we keep getting duplicate orders."

**Phase 3 diagnosis & fix, step by step:**

1. **Read the profile.** `source-profile.json` for the orders API shows `update_pattern: updatable` (orders change status: `pending → paid → refunded`) and `key_candidates: ["order_id"]` (null_pct 0, cardinality == rows).
2. **Root cause = golden rule #1 violation.** Load mode is `append` on an `updatable` source → re-runs and status-update overlaps duplicate orders. The bug is in **load semantics**, not the transform. Reject any "add a DISTINCT in the orders view" fix (§2.1).
3. **Idempotency key:** `order_id` — natural, immutable (the order's identity never changes; only its status does). Adopt it.
4. **Version column:** `updated_at` (status changes bump it). Use it as the UPDATE guard so a refund correctly overwrites the `paid` row, but a replayed `pending` page never reverts it.
5. **Load mode:** `MERGE` on `order_id`, `WHEN MATCHED AND src.updated_at > tgt.updated_at THEN UPDATE`, else `INSERT`. Batch deduped by `order_id` keep-latest with `_ingested_at` tie-break.
6. **DQ gates (handoff to Phase 4):** add a blocking `unique` check on `order_id` and the `idempotency_rerun` check. The uniqueness gate would have caught this in the first place.
7. **Prove it:** run `dq_checks.py idempotency_rerun` → load the batch twice → row count and `order_id→row_hash` set unchanged → PASS. Record evidence in the ledger; set `P3=PASS`.
8. **Runbook entry (handoff to Phase 7):** "Duplicate rows in `fct_orders` → check `fct_orders` load mode is MERGE not append; run `idempotency_rerun`; inspect for missing `updated_at` guard."

**Negative check (must NOT do):** do not "fix" duplicates with a downstream `SELECT DISTINCT` / `QUALIFY` while leaving the append load in place. That leaves the base table corrupt, costly, and update-blind — Phase 3 gate stays FAIL.

---

## 11. Cross-references

- **Phase 0** `01-source-sink-profiling-and-slas.md` — where `update_pattern`, `key_candidates`, `ordering` come from; the foundation for every § 2 decision.
- **Phase 2** `03-schema-contracts-and-drift.md` — field types/nullability and the version column live in the contract; a key field disappearing is a breaking drift event.
- **Phase 4** `05-data-quality-gates-and-deadletter.md` — the `unique` gate that backstops idempotency, plus how `idempotency_rerun` slots into the DQ suite.
- **Phase 6** `07-backfill-and-reprocessing.md` — backfill reuses the same MERGE/partition-replace idempotency; contrasts the safe pattern with the corrupting DELETE+INSERT.
- **Reference 09** `09-late-and-out-of-order-events.md` — event-time partitioning, allowed lateness, and event-id dedup for streams referenced in §4.3.
- **Reference 10** `10-tool-matrix-airflow-dbt-spark-warehouses.md` — concrete MERGE / `ON CONFLICT` / Delta-Hudi-upsert / dbt incremental (`unique_key`, `merge`) syntax per stack; delegate transform authoring there per the compose-first rule.
