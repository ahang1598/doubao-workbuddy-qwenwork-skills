# Reference 01 — Source & Sink Profiling and SLAs (Phase 0)

> Loaded when: profiling any source or sink, declaring SLAs, or filling the `P0` ledger row.
> Phase 0 exit gate (from SKILL.md): **every** source has a `source-profile.json` with inferred schema + types, row/byte volume estimate, null/cardinality stats, a detected **update pattern**, and a declared **SLA** (freshness + completeness + max latency). `P0=PASS` only when **no source is missing an SLA.**

Phase 0 is ground truth. Every later decision — extraction strategy, idempotency key, load mode, DQ thresholds, alert baselines — is derived from facts captured here. **The single most expensive mistake in the whole lifecycle is mis-classifying a source's update pattern**, because it silently legalizes an append-only load (golden rule #1) that produces duplicate rows months later. Profile first; decide nothing until you can state the update pattern with evidence.

This phase produces NO transform code and makes NO design choice. It only records what *is*.

---

## 1. Source taxonomy and the update pattern each implies

The update pattern is the load-bearing fact. Classify every source into exactly one:

| Update pattern | Definition | Legal downstream loads | Tell-tale signs |
|---|---|---|---|
| **insert-only (append-only / immutable)** | Rows are written once and never modified or deleted. Event logs, clickstream, immutable ledgers. | append OR MERGE-on-event-id (both safe) | monotonic id/sequence, `event_time` but no `updated_at`, no UPDATE/DELETE in source DDL |
| **updatable (mutable)** | Existing rows change in place. CRM records, order status, user profiles. | **MERGE/upsert only** — append is FORBIDDEN | `updated_at`/`modified` column, source is an OLTP table, API returns same id with changed fields |
| **deletable (hard-delete)** | Rows can physically disappear; absence is meaningful. | MERGE + full-diff reconciliation, or snapshot-replace | row count drops between snapshots, no soft-delete column, DELETE statements in source |
| **soft-deletable** | Rows marked deleted via a flag/timestamp, not removed. | MERGE honoring the delete flag | `is_deleted`/`deleted_at`/`status='deleted'` column present |

> Rule: when in doubt between insert-only and updatable, classify as **updatable**. It is the conservative choice — it forces a MERGE, which is also correct for an insert-only source. The reverse (assuming insert-only when truly updatable) is the duplicate-row bug.

### 1.1 Source types and their typical traits

| Source type | Sub-kinds | Typical update pattern | Ordering guarantee | Key gotchas to profile |
|---|---|---|---|---|
| **API — REST** | offset-paginated, cursor-paginated, page-token | updatable (most CRM/SaaS) | none across pages | rate limits (req/s, daily quota), 429 behavior, max page size, whether `updated_at` filter is supported, soft caps on lookback window |
| **API — GraphQL** | single endpoint, connection/`edges`+`pageInfo` | updatable | none | query cost/complexity limits, `hasNextPage`/`endCursor`, partial responses with `errors[]` alongside `data` |
| **API — webhook/push** | event delivery | insert-only (events) | none; at-least-once delivery | duplicate deliveries, no replay window, signature verification, out-of-order arrival |
| **DB — OLTP primary** | Postgres/MySQL/SQL Server | updatable/deletable | per-table commit order | NEVER read load off the primary; demand a replica |
| **DB — read replica** | logical/physical replica | updatable/deletable | replica lag (seconds–minutes) | replica lag eats into freshness SLA; profile the lag |
| **DB — CDC log** | WAL/binlog/redo via Debezium/native | reflects source (often updatable) | per-key, in commit order | snapshot+stream bootstrap, tombstones for deletes, schema-change events inline |
| **File — CSV/TSV** | landing bucket, SFTP drop | insert-only (new files) or full-snapshot (replaced file) | none within file unless sorted | encoding, delimiter, header presence, quoting, partial/half-written files, late-arriving files |
| **File — JSON/JSONL** | line-delimited, nested arrays | insert-only or snapshot | none | nested/ragged schema, type inconsistency per field, very large single documents |
| **File — Parquet/ORC/Avro** | columnar, self-describing | insert-only or snapshot | row-group order | schema embedded (good), but evolution across files; compression codec |
| **Stream — Kafka** | topic/partitions | insert-only (events) | per-partition only | retention window (replayability), partition key, at-least-once delivery, compacted vs non-compacted topics |
| **Stream — Kinesis** | shards | insert-only | per-shard | shard count, 24h–365d retention, resharding |
| **Stream — Pub/Sub** | topic/subscription | insert-only | none guaranteed | at-least-once, ack deadline, no native replay without snapshots |

---

## 2. Profiling checklist (run per source)

Every box must be checked before `P0=PASS`. Where a value is genuinely unknowable up front, record it as an explicit `unknown` blocker (golden rule #10) — never a silent assumption.

```
[ ] Source identity        : name, type (api-rest/db-replica/file-csv/stream-kafka/...), connection method
[ ] Schema                 : field list with inferred type per field (sampled, not assumed)
[ ] Types                  : physical type + semantic type (e.g. string-that-is-iso8601-timestamp)
[ ] Nullability            : null % per column (over the sample)
[ ] Cardinality            : distinct count / approx distinct per column
[ ] Volume — rows          : rows/day (steady-state) AND peak rows/day
[ ] Volume — bytes         : bytes/day estimate (drives cost + extraction strategy)
[ ] Volume — backfill      : total historical rows/bytes (drives backfill chunking in Phase 6)
[ ] Key candidates         : columns that are high-cardinality + low-null (PK / idempotency-key candidates)
[ ] Update pattern         : insert-only | updatable | deletable | soft-deletable  (+ EVIDENCE)
[ ] Watermark candidate    : a monotonic column for incremental (updated_at / id / loaded_at)  or NONE
[ ] Arrival cadence        : continuous | hourly | daily batch | irregular (+ typical clock time)
[ ] Ordering guarantee     : total | per-key | per-partition | none
[ ] Delivery semantics     : exactly-once | at-least-once | at-most-once | unknown
[ ] Late/out-of-order      : observed? expected lateness window? (feeds reference 09)
[ ] Rate/quota limits      : req/s, daily quota, page size, query-cost cap (API); replica lag (DB)
[ ] Replayability          : can the source be re-read for backfill? retention window?
[ ] PII / sensitivity      : which columns are PII/PHI/secret (feeds contract pii flag in reference 03)
[ ] Owner / contact        : who owns the source; how breaking changes are communicated
[ ] SLA                    : freshness + completeness + latency + availability  (see §4)
```

### 2.1 How to detect the update pattern from a sample (heuristics)

`profile_source.py` emits a heuristic; you confirm it. The heuristic logic:

| Observation in the sample | Inferred update pattern |
|---|---|
| `updated_at`/`modified_at`/`last_modified` column present AND a primary-key-like column present | **updatable** |
| `is_deleted`/`deleted_at`/`status` enum with a deleted value | **soft-deletable** |
| Only `created_at`/`event_time`/`inserted_at`, no update column, monotonic id | **insert-only** |
| Two snapshots taken N minutes apart show the same id with different non-timestamp values | **updatable** (definitive, beats column heuristics) |
| Two snapshots show ids present in the first but absent in the second | **deletable** (definitive) |
| No timestamp columns at all | **unknown → BLOCKER.** Ask the source owner; do not guess. |

> The two-snapshot test is the gold standard. When the source owner cannot tell you the update pattern, pull two samples a few minutes apart and diff by candidate key. This converts a guess into evidence for the ledger.

---

## 3. Sink profiling

The sink determines which load semantics are physically available. Profile it once per pipeline.

### 3.1 Warehouse vs lakehouse tradeoff

| | Warehouse (Snowflake/BigQuery/Redshift/Postgres) | Lakehouse (Databricks/Iceberg/Delta/Hudi on object store) |
|---|---|---|
| MERGE/upsert | Native, mature | Native (Delta/Iceberg/Hudi `MERGE`); raw Parquet has none |
| Best for | Structured, SQL-first, BI | Large/semi-structured, ML, schema-on-read |
| Cost model | per-compute-second or per-byte-scanned | storage + compute separated; small-file problem |
| Partitioning | clustering keys / partition columns | partition columns + file compaction needed |
| Schema evolution | column add easy; type change hard | table-format dependent; Iceberg/Delta handle adds |
| Time travel / replay | Snowflake Time Travel, BQ snapshots | Delta/Iceberg snapshots (great for backfill proof) |

### 3.2 Sink capability checklist

```
[ ] MERGE/upsert supported?           (if NO → updatable sources cannot be loaded correctly — STOP)
[ ] Partitioning / clustering scheme  (column, granularity — drives backfill partition-replace)
[ ] Max load/file size, batch limits
[ ] Transaction / atomicity unit      (single-statement MERGE atomic? multi-statement?)
[ ] Constraint enforcement            (does it enforce PK/unique, or are they advisory? — most warehouses: advisory!)
[ ] Cost model                        (per-byte-scanned vs per-warehouse-second; storage tier)
[ ] Time travel / snapshot retention  (enables idempotency + backfill dry-run proofs)
[ ] Concurrency limits                (max concurrent writers; lock behavior on MERGE)
```

> Critical, frequently missed: **most warehouses do NOT enforce PRIMARY KEY / UNIQUE constraints** (Snowflake, BigQuery, Redshift treat them as advisory/metadata only). Therefore uniqueness must be enforced by your **load semantics (MERGE on idempotency key)** and **verified by a DQ uniqueness gate** (reference 05) — never assumed from a declared constraint. This is precisely how the duplicate-row bug survives unnoticed.

---

## 4. The SLA template

An SLA is a *contract with downstream consumers*, not an aspiration. It must be measurable, have a number, and name the consumer who needs it. No source passes `P0` without all four dimensions filled.

### 4.1 The four dimensions

| Dimension | Question it answers | Unit | Drives later phase |
|---|---|---|---|
| **Freshness** | How stale may the newest data be? | duration (max staleness, e.g. ≤15m) | extraction strategy (P1), freshness alert (P7) |
| **Completeness** | What fraction of expected rows must be present? | percentage (e.g. ≥99.9%) | DQ row-count gate (P4), reconciliation (P6/P9) |
| **Latency** | How long from source-event to query-ready? | duration (extract→publish, e.g. ≤30m) | DAG schedule + retries (P5) |
| **Availability** | How often must the pipeline meet the above? | percentage over window (e.g. 99.5%/30d) | on-call policy, error budget (P7/P8) |

### 4.2 SLA YAML template

```yaml
sla:
  source: stripe_customers_api
  consumer: finance_dashboard            # WHO needs this — required, not optional
  freshness:
    max_staleness: 15m                   # newest record no older than 15 min during business hours
    measured_as: now() - max(loaded_at)
    business_hours_only: false
  completeness:
    min_pct: 99.9                        # of expected rows present per load
    expected_basis: source_count_endpoint  # how "expected" is determined (count API, row_count, control total)
    tolerance_rows: 0                    # absolute slack allowed
  latency:
    max_extract_to_publish: 30m
    measured_as: publish_ts - source_event_ts
  availability:
    target_pct: 99.5
    window: 30d
    error_budget_min: 216                # minutes/30d that may breach before it's a P1
  priority: P1                           # business criticality if breached (P0/P1/P2)
  owner: data-platform@company
```

### 4.3 Worked, filled example — analytics events SLA

```yaml
sla:
  source: app_events_kafka
  consumer: product_analytics_dbt_models
  freshness:
    max_staleness: 1h
    measured_as: now() - max(event_time)
    business_hours_only: false
  completeness:
    min_pct: 99.99                       # billing-adjacent; near-zero loss tolerated
    expected_basis: kafka_topic_offset_delta
    tolerance_rows: 0
  latency:
    max_extract_to_publish: 90m
    measured_as: publish_ts - event_time
  availability:
    target_pct: 99.9
    window: 30d
    error_budget_min: 43
  priority: P0
  owner: data-eng@company
```

> SLA sanity rule: `freshness.max_staleness` must be **≥** `latency.max_extract_to_publish` minus the schedule interval — otherwise the SLA is self-contradictory (you can't be 15-min-fresh on a daily batch). Catch this in Phase 0; it pre-decides Phase 1.

---

## 5. Decision table — update pattern → legal load modes

This is the table that golden rule #1 enforces. Phase 3 reuses it; Phase 0 records the constraint.

| Source update pattern | append | MERGE/upsert | snapshot-replace | full-diff reconcile | Notes |
|---|---|---|---|---|---|
| insert-only | ✅ legal (with event-id dedup) | ✅ legal (overkill but safe) | ⚠️ wasteful | ❌ unnecessary | append is fine ONLY if dedup on event id is also present |
| updatable | ❌ **ILLEGAL** (dup-row bug) | ✅ **required** | ✅ legal (small tables) | ✅ legal | MERGE on idempotency key, keep latest by watermark |
| deletable | ❌ illegal | ✅ + tombstone handling | ✅ (atomic swap) | ✅ to detect vanished rows | absence is signal; plain MERGE misses deletes |
| soft-deletable | ❌ illegal | ✅ honoring delete flag | ✅ | ⚠️ if flag is reliable, diff not needed | propagate the soft-delete to the sink |

> If a source's update pattern is `unknown`, **no load mode is legal** until it's resolved. `unknown` is a hard Phase 0 blocker, not a default-to-append.

---

## 6. Worked example — profiling a paginated REST API and a Postgres replica side by side

### 6.1 Source A — Stripe `customers` REST API

Pulled a 10k-row sample via `profile_source.py --source-type api-sample --sample-file stripe_customers_page.json`.

| Profiling field | Finding |
|---|---|
| type | api-rest, cursor-paginated (`has_more` + `starting_after`) |
| schema | `id` (string), `email` (string), `created` (int unix-ts), `metadata` (nested object), `delinquent` (bool), `livemode` (bool) |
| types | `created` is epoch seconds → semantic timestamp; `id` is `cus_`-prefixed string |
| nullability | `email` null 4.1%; `metadata` null 38%; `id` null 0% |
| cardinality | `id` 10000/10000 distinct (key candidate); `delinquent` 2 distinct (low-card) |
| volume | ~120k customers total; ~800 new/day; ~1.5k updated/day; ~2 KB/row → ~4.6 MB/day churn |
| key candidate | `id` (100% distinct, 0% null) → idempotency key |
| update pattern | **updatable** — Stripe customers' `email`, `delinquent`, `metadata` mutate; `id` stable. Evidence: object has no immutable-only semantics; Stripe docs + two-snapshot diff showed same `id` with changed `delinquent`. |
| watermark candidate | none native; must use `created[gte]` for inserts but updates need event-based (webhooks) or full re-scan → flag for Phase 1 |
| ordering | none across pages |
| rate limits | 100 req/s live mode; 429 with `Retry-After` |
| replayability | full re-list available; no hard lookback cap |
| PII | `email`, `metadata` (free-form) → PII flags |
| SLA | freshness ≤15m, completeness ≥99.9%, latency ≤30m, availability 99.5%/30d, priority P1 |

**Phase 0 verdict:** updatable + 15-min freshness + no native update-watermark → pre-points Phase 1 at **CDC via webhooks or incremental-with-MERGE** and forbids append. Recorded.

### 6.2 Source B — Postgres `orders` read replica

Profiled via `profile_source.py --source-type db --query "SELECT * FROM orders LIMIT 10000" --dsn-env ORDERS_REPLICA_DSN`.

| Profiling field | Finding |
|---|---|
| type | db read-replica (Postgres 15), logical replica, ~8s lag observed |
| schema | `order_id` bigint, `customer_id` bigint, `status` text, `total_cents` int, `created_at` timestamptz, `updated_at` timestamptz |
| nullability | all NOT NULL except `updated_at` (0% null in sample) |
| cardinality | `order_id` unique; `status` 6 distinct |
| volume | ~12M total rows; ~45k new/day; ~90k updates/day (status transitions); ~250 bytes/row |
| key candidate | `order_id` → idempotency key |
| update pattern | **updatable** — `status` transitions (`pending→paid→shipped`), `updated_at` advances. Evidence: presence of `updated_at` + OLTP table + observed status churn. |
| watermark candidate | `updated_at` (covers both inserts and updates) → strong incremental watermark |
| ordering | per-row commit order; replica lag must be subtracted from freshness budget |
| delivery | exactly-once (transactional source) |
| replayability | full table re-scan available; consider CDC (logical decoding) to capture deletes |
| deletes? | confirmed source does soft-delete via `status='cancelled'`, no hard delete → soft-deletable, treat MERGE honoring status |
| SLA | freshness ≤5m, completeness ≥99.95%, latency ≤10m, availability 99.9%/30d, priority P0 |

**Phase 0 verdict:** updatable/soft-deletable + 5-min freshness + clean `updated_at` watermark → pre-points Phase 1 at **incremental-with-watermark MERGE** (or log-based CDC for sub-5-min). Replica lag (~8s) consumes part of the freshness budget — note it.

### 6.3 Side-by-side takeaway

Both are updatable, so both forbid append. The difference Phase 0 surfaces: Source B has a clean `updated_at` watermark (cheap incremental), Source A does not (must use webhooks/CDC or pay for full re-scans). That single profiled fact changes the Phase 1 strategy and its cost — which is why profiling precedes design.

---

## 7. Output contract — `source-profile.json`

This is the Phase 0 artifact and the `P0` gate evidence. `profile_source.py` emits exactly this shape; when you profile by hand, conform to it so `schema_diff.py` (Phase 2) can baseline against the `schema` block.

```json
{
  "schema_version": "1.0",
  "source": {
    "name": "orders_postgres_replica",
    "type": "db-replica",
    "connection": {"method": "dsn-env", "dsn_var": "ORDERS_REPLICA_DSN", "object": "public.orders"},
    "profiled_at": "2026-06-23T09:15:00Z",
    "sample_rows": 10000,
    "sample_method": "SELECT ... LIMIT 10000"
  },
  "schema": [
    {"name": "order_id",    "physical_type": "int64",      "semantic_type": "identifier", "nullable": false, "null_pct": 0.0,  "distinct": 10000, "distinct_pct": 100.0, "example": 84213771},
    {"name": "customer_id", "physical_type": "int64",      "semantic_type": "identifier", "nullable": false, "null_pct": 0.0,  "distinct": 7421,  "distinct_pct": 74.2, "example": 5523},
    {"name": "status",      "physical_type": "string",     "semantic_type": "enum",       "nullable": false, "null_pct": 0.0,  "distinct": 6,     "distinct_pct": 0.06, "example": "paid", "accepted_values": ["pending","paid","shipped","delivered","cancelled","refunded"]},
    {"name": "total_cents", "physical_type": "int64",      "semantic_type": "amount",     "nullable": false, "null_pct": 0.0,  "distinct": 4188,  "distinct_pct": 41.9, "example": 12999},
    {"name": "created_at",  "physical_type": "timestamptz","semantic_type": "timestamp",  "nullable": false, "null_pct": 0.0,  "distinct": 9981,  "distinct_pct": 99.8, "example": "2026-06-22T18:04:11Z"},
    {"name": "updated_at",  "physical_type": "timestamptz","semantic_type": "timestamp",  "nullable": true,  "null_pct": 0.0,  "distinct": 9990,  "distinct_pct": 99.9, "example": "2026-06-23T08:59:02Z"}
  ],
  "volume": {
    "rows_total_estimate": 12000000,
    "rows_per_day_steady": 45000,
    "rows_per_day_peak": 130000,
    "updates_per_day_estimate": 90000,
    "bytes_per_row_estimate": 250,
    "bytes_per_day_estimate": 11250000,
    "backfill_rows_total": 12000000
  },
  "keys": {
    "candidate_keys": ["order_id"],
    "idempotency_key_recommended": "order_id",
    "composite_fallback": null
  },
  "update_pattern": {
    "detected": "updatable",
    "evidence": "updated_at present + OLTP table + observed status churn; two-snapshot diff confirmed mutation of status for same order_id",
    "confidence": "high",
    "soft_delete_signal": "status='cancelled'"
  },
  "watermark": {
    "candidate": "updated_at",
    "monotonic": true,
    "covers": "inserts_and_updates",
    "notes": "subtract ~8s replica lag from freshness budget"
  },
  "arrival": {
    "cadence": "continuous",
    "ordering_guarantee": "per-row-commit",
    "delivery_semantics": "exactly-once",
    "late_out_of_order": "not expected from transactional source; replica lag only"
  },
  "limits": {
    "rate_limit": null,
    "replica_lag_seconds": 8,
    "replayable": true,
    "retention": "full table"
  },
  "pii": ["customer_id"],
  "owner": {"team": "orders-service", "contact": "orders@company", "change_comms": "#orders-eng + schema registry"},
  "sla": {
    "consumer": "revenue_dashboard",
    "freshness": {"max_staleness": "5m", "measured_as": "now() - max(updated_at)"},
    "completeness": {"min_pct": 99.95, "expected_basis": "source row_count", "tolerance_rows": 0},
    "latency": {"max_extract_to_publish": "10m", "measured_as": "publish_ts - updated_at"},
    "availability": {"target_pct": 99.9, "window": "30d", "error_budget_min": 43},
    "priority": "P0",
    "owner": "data-eng@company"
  },
  "blockers": []
}
```

### 7.1 Field rules

- `sla` block is **required and non-empty** for every dimension. `profile_source.py` emits a placeholder `sla` block with nulls; until a human fills every dimension with a number, the file does **not** satisfy the gate. An SLA with any `null` dimension fails `P0`.
- `update_pattern.detected` of `"unknown"` (or `confidence: "low"`) means the source must be added to `blockers` and `P0` cannot pass for that source.
- `keys.idempotency_key_recommended` of `null` (no natural key found) is allowed but flags Phase 3 to build a hash-of-immutable-fields surrogate; it is not a Phase 0 blocker by itself.
- `blockers` must be `[]` for `P0=PASS`. Any non-empty entry blocks the gate.

---

## 8. Phase 0 exit gate — concrete PASS criteria

Mark `P0=PASS` in the ledger only when ALL hold (this is the deterministic check):

```
[ ] One source-profile.json exists per source in scope          (no source skipped)
[ ] Each profile validates against the schema_version 1.0 shape (profile_source.py exit 0)
[ ] update_pattern.detected ∈ {insert-only, updatable, deletable, soft-deletable}  for every source
    (no "unknown"; confidence != "low")
[ ] watermark.candidate is named OR explicitly "none" with rationale
[ ] keys.idempotency_key_recommended named OR "none" with Phase-3 surrogate flag
[ ] sla block complete for every source: freshness, completeness, latency, availability all have numbers
[ ] sla internal consistency check passes (freshness >= latency - schedule_interval)
[ ] Sink capability profiled: MERGE support confirmed (or pipeline halted), partitioning + cost model recorded
[ ] blockers == [] for every profile
```

Ledger row written by you, evidence supplied by the script:

```json
{"id": "P0", "name": "profiling", "status": "PASS",
 "gate_evidence": "profile_source.py exit 0 for 2/2 sources; update patterns [updatable, updatable]; all SLAs complete; sink MERGE=true",
 "artifact_path": "source-profile.orders.json, source-profile.stripe.json",
 "checked_at": "2026-06-23T09:20:00Z"}
```

---

## 9. Anti-patterns (reject these in Phase 0)

| Anti-pattern | Why it's wrong | Correct move |
|---|---|---|
| "It's probably append-only, let's move on." | Mis-classification legalizes the dup-row bug (golden rule #1). | Run the two-snapshot test; classify with evidence. |
| Declaring an SLA as "as fast as possible" / "real-time". | Not measurable; can't be alerted on or verified in Phase 8. | Put a number on every dimension. |
| Profiling against the OLTP **primary**. | Adds production load; risks locks. | Demand a read replica or CDC log; record its lag. |
| Inferring schema from docs instead of a real sample. | Docs lie; null %/cardinality/edge types differ from reality. | Sample ≥10k real rows; let the data set the schema baseline. |
| Skipping volume estimates "because it's small". | Volume drives extraction strategy and backfill chunking; "small" today is the cost blowout later. | Always record rows/day, bytes/day, and backfill total. |
| Assuming the warehouse enforces the PK. | Most don't — uniqueness is advisory. | Plan to enforce via MERGE + DQ uniqueness gate. |
| Treating `unknown` update pattern as a default-to-append. | Hides risk as a "decision". | `unknown` is a hard blocker; resolve with the owner. |

---

## 10. Hand-off to Phase 1

When `P0=PASS`, you carry forward, per source: the **update pattern** (legalizes/forbids load modes), the **watermark candidate** (or its absence), the **volume profile** (sizing + cost), and the **freshness SLA** (the clock Phase 1 must beat). These four facts deterministically constrain the extraction-strategy decision matrix in `02-extraction-batch-incremental-cdc-streaming.md`. Do not enter Phase 1 with any of the four missing.
