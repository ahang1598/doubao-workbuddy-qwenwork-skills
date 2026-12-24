# 02 — Extraction Strategy: Batch / Incremental / CDC / Streaming

> **Phase 1 reference.** Loaded when choosing *how* to pull data out of each source.
> **Entry gate:** `P0=PASS` (every source has a `source-profile.json` with update pattern + SLA).
> **Exit gate (deterministic):** every source has a chosen strategy **with a written justification tied to its profile + SLA**, a declared watermark (or "none — full snapshot"), a pagination/rate-limit plan, and a late/out-of-order policy. The choice is checked against the decision matrix below. Then `P1=PASS`.
>
> This reference owns the *strategy decision*. The *runtime handling of records that arrive after their window* lives in `09-late-and-out-of-order-events.md` — cross-linked throughout.

---

## 0. The four strategies in one paragraph each

- **Full snapshot (full refresh).** Re-read the *entire* source every run; replace the target. Simple, self-healing (no drift in state), but cost grows with table size. Correct for small/slowly-changing dimensions, sources with no reliable change signal, or when correctness must not depend on a watermark.
- **Incremental — watermark.** Read only rows where `watermark_col > last_seen_watermark`. Cheap and scalable, but **only sees changes the watermark column reflects**: it misses hard deletes, and misses updates if the source does not bump the watermark on update. Requires a monotonic, source-populated column (e.g. `updated_at`, autoincrement `id`, LSN).
- **CDC (change data capture).** Consume the source's *change log* (WAL/binlog/redo) or query-diff to receive every insert/update/**delete** as an event. The only strategy that captures deletes natively and gives low-latency, complete change history. Highest operational complexity; needs a snapshot+stream bootstrap.
- **Streaming.** The source *is* an unbounded event stream (Kafka/Kinesis/PubSub). You don't "pull"; you consume with offsets/checkpoints. Delivery is at-least-once by default; exactly-once is an end-to-end property you must engineer (idempotent sink + dedup). Event-time vs processing-time and windowing dominate the design.

> CDC and streaming overlap: log-based CDC usually *lands into* a stream (Debezium → Kafka). Treat "CDC" as "where the change events come from" and "streaming" as "the transport + consumption model." A log-based-CDC-over-Kafka pipeline is both.

---

## 1. Strategy decision matrix

Rows are **source-profile traits** (from Phase 0). Columns are the four strategies. Cells: `✓ prefer` / `~ ok` / `✗ avoid`, plus the reason. Read across the row for your dominant trait, then reconcile conflicts with §1.1.

| Profile trait (from `source-profile.json`) | Full snapshot | Incremental (watermark) | CDC (log) | Streaming |
|---|---|---|---|---|
| **Volume small** (< ~1M rows / fits one query) | ✓ cheap, simplest, self-healing | ~ unnecessary complexity | ✗ over-engineered | ✗ N/A unless source is a stream |
| **Volume large** (10M+ rows, GB+/day) | ✗ full re-read too costly | ✓ only deltas | ✓ only changes | ✓ if source is a stream |
| **Update pattern = insert-only** (append log, immutable events) | ~ wasteful but correct | ✓ watermark on `created_at`/`id` is exact | ~ works, heavier than needed | ✓ if events arrive as a stream |
| **Update pattern = updatable** (rows mutate in place) | ~ correct but costly | ~ *only if* source bumps watermark on every update | ✓ captures updates exactly | ✓ if change events streamed |
| **Update pattern = deletable** (hard deletes happen) | ✓ snapshot reflects deletes naturally | ✗ **watermark never sees deletes** | ✓ deletes arrive as tombstones | ✓ if deletes streamed |
| **Update pattern = soft-delete** (`deleted_at` set, row stays) | ~ correct | ✓ watermark catches the `deleted_at` bump | ✓ | ✓ |
| **Freshness SLA loose** (hours / daily) | ✓ batch nightly | ✓ batch hourly | ~ allowed but heavier | ~ allowed |
| **Freshness SLA tight** (≤ minutes) | ✗ can't snapshot fast enough | ~ micro-batch every few min if delta small | ✓ near-real-time | ✓ real-time |
| **Ordering guarantee = none** | ✓ snapshot doesn't care | ~ tolerate via overlap window | ~ log gives commit order; reorder in sink | needs event-time + watermarks (see `09`) |
| **Change log available** (WAL/binlog/redo accessible) | — | — | ✓ enables CDC | ✓ if log → stream |
| **Change log NOT available** (3rd-party API, no log) | ✓ | ✓ query-based watermark | ~ only *query-based* CDC (diff polling) | ✗ |
| **Source is an API with pagination + rate limits** | ~ if total set is paginate-able | ✓ incremental param (`updated_after`) | ✗ no log access | ✗ |
| **No reliable change column at all** | ✓ snapshot is the only safe option | ✗ nothing to watermark on | ~ query-diff CDC if PK stable | ✗ |

### 1.1 Conflict-resolution order (when traits disagree)

Apply in this order; the first rule that fires wins:

1. **Deletes must be captured AND there is no soft-delete and no full snapshot is affordable → CDC.** Watermark incremental is *disqualified* — it structurally cannot see hard deletes.
2. **Tight freshness SLA (≤ few min) on a large, updatable source → CDC or streaming.** Batch/full cannot meet it.
3. **No reliable change signal (no watermark column, no log) → full snapshot.** Do not invent a watermark.
4. **Large + insert-only + clean watermark → incremental.** CDC is over-engineering here.
5. **Small + simple → full snapshot.** Resist incremental complexity for tables that fit in one query under the freshness budget.
6. **Source already emits a stream → streaming consumer** (you don't get to "choose batch" against Kafka; you can micro-batch from it, but you still own offsets/checkpoints).

> **Golden rule #1 interaction (Phase 3 preview):** if the source profile says *updatable* or *deletable*, the *load* downstream cannot be append-only regardless of extraction strategy. CDC/incremental still feed a MERGE/upsert. Choosing incremental does **not** let you append blindly.

---

## 2. Watermarking (the core of incremental)

A watermark is the high-water mark of "what I've already read." Get this wrong and you silently lose or duplicate rows.

### 2.1 Choosing a watermark column

A valid watermark column must be:

- **Monotonic** within the source's clock/sequence (never decreases for new/changed rows).
- **Populated on every change you care about.** If you need updates, the column must be bumped on update. `created_at` does **not** capture updates; `updated_at` does *only if the source actually writes it on every UPDATE* (verify this — many apps forget on bulk updates / direct SQL).
- **Indexed** at the source (so `WHERE col > :x` is not a full scan).
- **Server-assigned**, not client-assigned where possible (client clocks lie).

| Candidate | Captures inserts | Captures updates | Captures deletes | Notes |
|---|---|---|---|---|
| Autoincrement `id` | ✓ | ✗ | ✗ | Best for insert-only. Gaps from rollbacks are fine. |
| `created_at` (server) | ✓ | ✗ | ✗ | Same use as autoincrement; beware non-unique timestamps. |
| `updated_at` (server, bumped on every write) | ✓ | ✓ | ✗ | The workhorse for updatable sources — **only if reliably bumped.** |
| DB sequence / transaction id | ✓ | ✓ | ✗ | Strong ordering; not portable. |
| LSN / SCN / binlog position | ✓ | ✓ | ✓ | This is CDC, not watermark-incremental. |
| `deleted_at` (soft delete) | — | — | ✓ (as an update) | Lets watermark-incremental "see" soft deletes. |

**If no column qualifies → you do not have an incremental source. Fall back to full snapshot or CDC.** Do not fabricate a watermark from `now()` at extract time — that drops every row whose change you didn't see this run.

### 2.2 Overlap windows: `>=` vs `>` and why you almost always overlap

The unsafe query is `WHERE updated_at > :last_watermark`. It loses any row written *during* the previous extract that shares the boundary timestamp, and it loses rows committed out of timestamp order (clock skew, long transactions whose commit time < their `updated_at`).

**Safe pattern — bounded overlap (a.k.a. lookback):**

```
new_high   = source_max(updated_at)            -- or now() - safety_lag
window_low = last_watermark - OVERLAP          -- re-read a margin
SELECT * FROM src
WHERE updated_at >= :window_low
  AND updated_at <  :new_high                   -- exclusive high; next run picks up the boundary
persist last_watermark = new_high               -- only after the load succeeds
```

- Use `>=` on the low bound + an **OVERLAP** margin to tolerate clock skew and late commits.
- Use exclusive `<` on the high bound so the boundary instant is read exactly once (by the *next* run).
- **Overlap forces re-reading rows you've seen.** This is safe *only because the load is idempotent* (MERGE on the idempotency key — Phase 3). Overlap + append = duplicates. Overlap is therefore a *requirement to pair with an upsert*, not an alternative to it.

**Sizing OVERLAP:** set it to `max(observed clock skew, longest transaction duration, extract job duration)` plus a margin. Typical defaults: a few minutes for DB sources, up to the source's commit-visibility lag for replicas. Record the chosen value in the source profile; it is a tunable, not a guess.

### 2.3 Watermark persistence

- **Persist the watermark only after the load + DQ gate succeed.** If you advance it before a failed load, you skip data permanently. Order: extract → load → DQ pass → *then* commit watermark.
- Store it durably and atomically (a state table / orchestrator XCom-equivalent / a `_watermarks` table keyed by `source.table`). Never keep it only in memory.
- Make watermark advance **transactional with the load** where the sink allows, or use the "load to staging, MERGE, then write watermark" sequence so a crash leaves the watermark behind, not ahead.
- On reset/backfill, the watermark store is the lever (see `07-backfill-and-reprocessing.md`): rewinding it re-extracts a window. Because the load is idempotent, rewinding is safe.

### 2.4 The "high-water from source vs from clock" choice

- **Watermark from `max(updated_at)` actually read** is exact but can stall if a row is in-flight; mitigate with the high-bound `< now() - safety_lag` to avoid reading partially-committed windows.
- **Watermark from a `safety_lag` behind `now()`** (e.g. `now() - 5min`) deliberately ignores the most-recent window so in-flight transactions settle, trading a little freshness for completeness. Choose based on the freshness SLA: if SLA is 15 min you can afford a 5-min safety lag.

---

## 3. Pagination & rate limits (API extraction)

APIs are where extraction silently truncates. The failure mode is "we got page 1–40, hit a 429, and quietly stopped — 12k rows missing, no error." Defend against it.

### 3.1 Cursor vs offset pagination

| | Cursor / keyset (`?after=<opaque>` or `WHERE id > :last`) | Offset / page-number (`?page=3&size=100` / `LIMIT/OFFSET`) |
|---|---|---|
| Stable under concurrent inserts | ✓ (anchored to a key) | ✗ rows shift between pages → dupes/skips |
| Performance on deep pages | ✓ O(1) seek | ✗ O(offset) scan; degrades |
| Resumable after failure | ✓ persist the cursor | ~ persist page number, but data may have shifted |
| Availability | depends on API | universal |

**Prefer cursor/keyset.** Use offset only for small, static result sets. If forced onto offset over changing data, snapshot-consistency is gone — switch to full snapshot or sort by a stable key and page by that key (keyset emulation).

### 3.2 Rate limits, 429, and backoff

- **Respect `Retry-After`** when present; otherwise exponential backoff **with jitter**: `sleep = min(cap, base * 2^attempt) * random(0.5, 1.5)`. Jitter prevents thundering-herd retries from parallel workers.
- **Token-bucket / leaky-bucket client throttle** *below* the published limit (e.g. target 80% of quota) so retries have headroom.
- **Distinguish retryable vs fatal:** retry `429`, `500`, `502`, `503`, `504`, connection resets. Do **not** retry `400`, `401`, `403`, `404`, `422` — those are bugs/auth/contract problems; fail fast and surface them.
- **Cap total retries and total wall-clock** (a poison-pill page must not retry forever — Phase 5 poison-pill cap). After the cap: fail the *run* loudly, do not advance the watermark, do not partial-commit silently.

### 3.3 Partial-page failure recovery (the truncation bug)

The rule: **an incremental API extract must be atomic-or-resumable.** Two valid designs:

1. **Resumable cursor:** persist the cursor after each *successfully landed* page. On restart, resume from the last persisted cursor. Combined with idempotent load, re-fetching the in-flight page is harmless.
2. **All-or-nothing staging:** land all pages to a staging area; only on full success do you MERGE into the target and advance the watermark. A mid-run failure leaves staging garbage (cleaned next run) but the target + watermark untouched.

**Never** advance the watermark on a partially-paginated extract. **Never** treat an empty/short final page as "done" without confirming the API's end-of-stream signal (next-cursor null / `has_more=false` / fewer-than-page-size *only if* the API documents that as terminal).

### 3.4 Incremental over APIs

Most well-behaved APIs expose an `updated_after` / `modified_since` filter — that is your watermark. Same overlap rules as §2.2 apply (`updated_after = last_watermark - OVERLAP`). If the API has **no** change filter, you are forced to full snapshot (small lists) or a query-diff approach (pull all ids + hashes, diff against last — expensive). Document which case you are in; it is the justification (§6).

---

## 4. CDC specifics

### 4.1 Log-based vs query-based CDC

| | Log-based (Debezium, native replication slots, binlog) | Query-based (poll `WHERE updated_at > :x` + diff) |
|---|---|---|
| Captures hard deletes | ✓ (tombstones) | ✗ (it's just incremental with a fancy name) |
| Source load | low (reads the log, not the table) | adds query load each poll |
| Latency | sub-second to seconds | poll-interval bound |
| Completeness | every commit, in order | misses intra-poll churn (multiple updates collapse to last) |
| Requires log access / privileges | ✓ (replication slot, `REPLICA IDENTITY`, binlog row format) | ✗ works with read access only |
| Operational complexity | high (slot/offset management, schema-change handling) | low |

**"Query-based CDC" is incremental-watermark in a CDC costume — it does not capture deletes.** Only call it CDC if you genuinely consume the change log. If deletes matter and you cannot read the log → CDC is off the table; use full snapshot to reflect deletes, or negotiate soft-deletes upstream.

### 4.2 Snapshot + stream bootstrap (the only correct cold start)

A CDC consumer that starts "from now" misses all history. The correct bootstrap:

1. **Open the log position first** (acquire the slot / note the current LSN/binlog offset) — *before* snapshotting, so no commit between snapshot and stream is lost.
2. **Snapshot the table** (consistent read at, or before, the recorded log position).
3. **Stream forward** from the recorded position. Overlap (events also present in the snapshot) is deduped by the idempotency key + MERGE — same principle as §2.2 overlap.

Debezium's `initial` snapshot mode and incremental snapshotting implement exactly this. If you hand-roll it, the position-before-snapshot ordering is the part people get wrong.

### 4.3 Deletes and tombstones

- A CDC delete arrives as a change event with `op=d` and the key (and usually a following **tombstone** — a null-value record for log compaction). Your sink must turn this into either a hard `DELETE WHERE key=...` or a soft-delete (`is_deleted=true, deleted_at=...`) per the contract.
- **Decide hard vs soft delete in the contract (Phase 2) and load (Phase 3), not ad hoc.** Soft-delete preserves history and is reversible; hard-delete matches GDPR-style erasure.
- Handle the **out-of-order delete-then-reinsert** of the same key: dedup/merge must be keyed by `(key, log_position)` so an old delete doesn't clobber a newer insert. This is where `09-late-and-out-of-order-events.md` applies.
- **Truncates and bulk operations** may not emit per-row events on every engine — verify your source/connector emits them, or you'll silently miss mass deletes.

### 4.4 Schema changes mid-stream

Log-based CDC must carry DDL changes (a column added/dropped upstream). The connector emits a schema-change event; route it through the **drift policy** in `03-schema-contracts-and-drift.md` (safe → auto-evolve, breaking → halt/quarantine). A CDC pipeline that ignores schema events will corrupt or drop columns silently.

---

## 5. Streaming specifics

### 5.1 Delivery semantics: at-least-once vs exactly-once intent

- **At-least-once** is the default for Kafka/Kinesis/PubSub consumers: you commit offsets *after* processing, so a crash between process and commit replays records. **Plan for duplicates** — the sink must be idempotent (MERGE on a stable event id / dedup window). This is the practical, robust default.
- **Exactly-once** is an *end-to-end* property, not a checkbox. It requires: idempotent or transactional sink writes, offset commit *in the same transaction* as the write (Kafka transactions / Flink two-phase commit), and a dedup key for anything outside that transaction. **State "exactly-once intent," then achieve it via idempotent writes + dedup** — do not claim exactly-once you haven't engineered end-to-end (Phase 3, `04-idempotency-and-load-semantics.md`).
- **At-most-once** (commit offset before processing) loses data on crash. Never use it for ingestion.

### 5.2 Checkpointing & offset management

- **Commit offsets/checkpoints only after the sink durably persisted the batch** (and passed its DQ gate where applicable). Committing early = data loss on crash.
- Use the engine's checkpoint (Spark Structured Streaming `checkpointLocation`, Flink checkpoints/savepoints) for both offsets *and* operator state, so recovery is consistent. A checkpoint that stores offsets but not aggregation state will double-count on restart.
- **Idempotent sink + checkpoint = effectively-once.** This is the standard, achievable target.

### 5.3 Windowing & event-time

- Compute on **event-time**, not processing-time, whenever business correctness depends on *when the event happened* (counts per minute, sessionization). Processing-time windows are fine only for "how much are we ingesting right now" ops metrics.
- **Tumbling** (fixed, non-overlapping), **hopping/sliding** (overlapping), **session** (gap-based) — choose per the metric. Each needs a **watermark + allowed-lateness** policy: how long to keep a window open for stragglers before emitting and how to handle arrivals after close.
- Full late/out-of-order policy (drop / re-emit / side-output to DLQ / reconcile) is owned by **`09-late-and-out-of-order-events.md`**. Phase 1's job is only to *declare* which policy this source uses and its grace period.

---

## 6. Justification template (Phase 1 exit-gate artifact)

Every source must carry this filled-in block. The exit gate checks that the chosen strategy is *consistent with the profile* per §1 and that the justification names the profile trait and the SLA. An unjustified "we'll just batch it" **fails the gate.**

```yaml
# extraction-strategy.<source>.yaml  — one per source, kept in the repo
source: stripe.customers
chosen_strategy: incremental_watermark   # full_snapshot | incremental_watermark | cdc_log | streaming
justification: >
  Profile says update_pattern=updatable and volume≈4M rows/2GB (full snapshot
  too costly under the 15-min freshness SLA). No replication-log access to the
  Stripe API, so log-based CDC is unavailable. The API exposes `created`/`updated`
  and a `created[gte]` filter usable as a watermark → incremental on `updated`.
watermark:
  column: updated                 # or "none" for full_snapshot
  type: timestamp_unix_seconds
  overlap: 5m                     # tolerates clock skew + in-flight; load is idempotent
  high_bound: now-2m              # safety lag for in-flight settlement
  persist_after: load_and_dq_pass
pagination:
  style: cursor                   # cursor | offset | none
  param: starting_after
  page_size: 100
  end_signal: has_more==false
rate_limits:
  budget: 80%_of_published        # client throttle below quota
  retry_on: [429, 500, 502, 503, 504]
  no_retry_on: [400, 401, 403, 404, 422]
  backoff: exponential_jitter
  max_attempts: 6
  poison_pill: fail_run_no_watermark_advance
deletes:
  source_emits_deletes: false     # API never hard-deletes customers; soft via `deleted` flag
  handling: soft_delete_on_flag   # hard_delete | soft_delete | tombstone | n/a
late_out_of_order:
  policy: accept_and_merge        # see 09-late-and-out-of-order-events.md
  grace: n/a_for_upsert
feeds_load_mode: merge_upsert     # MUST NOT be append (Phase 3, golden rule #1)
```

### Three worked justifications

1. **Updatable DB, tight SLA, log available → CDC.**
   *"Profile: `orders` table, 120M rows, update_pattern=updatable+deletable, freshness SLA ≤ 60s. Postgres logical replication slot is available (`REPLICA IDENTITY FULL`). Watermark-incremental is disqualified (cannot see hard deletes) and full snapshot cannot meet 60s. → **CDC (log-based, Debezium → Kafka)**; bootstrap = open slot → snapshot → stream; deletes → soft-delete via `op=d` → `is_deleted`; schema-change events routed through drift policy."*

2. **Insert-only event firehose, already a stream → streaming.**
   *"Profile: `app.clickstream`, ~50k events/s, insert-only, source is a Kinesis stream, freshness SLA ≤ 2 min. There is no 'batch' option against a live stream. → **Streaming consumer**, at-least-once + idempotent MERGE on `event_id`, checkpointed offsets committed post-sink-write, event-time tumbling 1-min windows with 3-min allowed lateness (policy: side-output late to DLQ — see `09`)."*

3. **Small static reference table, no change column → full snapshot.**
   *"Profile: `country_codes`, 249 rows, changes a few times a year, no reliable `updated_at`, freshness SLA = daily. Incremental has nothing to watermark on; CDC is absurd here. → **Full snapshot** nightly, replace target. Self-healing, zero state, trivially correct."*

---

## 7. Anti-patterns (auto-fail at the gate)

| Anti-pattern | Why it fails | Correct move |
|---|---|---|
| Incremental on an updatable source, watermarking on `created_at` | Updates never bump `created_at` → updated rows never re-extracted | Watermark on a reliably-bumped `updated_at`, or CDC |
| Incremental on a **deletable** source | Watermark structurally cannot see hard deletes → ghost rows linger forever | Full snapshot (reflects deletes) or CDC (tombstones) |
| `WHERE updated_at > :wm` with **no overlap** | Boundary rows + late commits silently dropped | `>= :wm - OVERLAP` paired with idempotent MERGE |
| Overlap window feeding an **append** load | Re-read rows become duplicate rows | Overlap requires MERGE/upsert (Phase 3) |
| Advancing the watermark **before** the load/DQ succeed | A failed load permanently skips data | Persist watermark only after load + DQ pass |
| Offset pagination over changing data | Rows shift between pages → skips/dupes | Cursor/keyset pagination |
| Treating a short page as end-of-stream without the documented terminal signal | Silent truncation | Honor `has_more`/null-cursor/`next` |
| Retrying `4xx` (400/401/403/422) | Burns quota on a bug/auth/contract error | Fail fast; retry only transient `429/5xx` |
| "Query-based CDC" sold as capturing deletes | It's incremental; it can't see deletes | Real log-based CDC, or snapshot |
| CDC consumer starting "from now" | Loses all pre-start history | Snapshot + stream bootstrap (open log position first) |
| Streaming with offset committed **before** processing | At-most-once → data loss on crash | Commit offsets after durable sink write |
| Claiming "exactly-once" without transactional/idempotent end-to-end path | False guarantee; duplicates still occur | State at-least-once + idempotent MERGE = effectively-once |
| No written justification ("we'll just batch it") | Phase 1 gate requires profile-and-SLA-tied reasoning | Fill the §6 template |

---

## 8. Phase 1 exit checklist (copy into the ledger as `gate_evidence`)

For **every** source:

- [ ] `chosen_strategy` is one of {full_snapshot, incremental_watermark, cdc_log, streaming} and is **consistent with the decision matrix** (§1) given the source's update pattern, volume, and freshness SLA.
- [ ] `justification` names the specific profile trait(s) **and** the SLA that drove the choice (§6). No unjustified default.
- [ ] If incremental: a **valid watermark column** is declared (monotonic, populated-on-change, indexed) **with an OVERLAP** and a post-success persistence rule (§2).
- [ ] If the source is updatable/deletable: the strategy can actually capture those changes (incremental is rejected for hard-deletable sources), and `feeds_load_mode` is **not append** (golden rule #1 handoff to Phase 3).
- [ ] If API: pagination style (cursor preferred), end-of-stream signal, rate-limit budget, retryable-vs-fatal split, backoff, and poison-pill cap are declared (§3).
- [ ] If CDC: log-based vs query-based stated; if deletes matter, log-based (or snapshot) chosen; bootstrap = snapshot+stream with log-position-first; delete handling (hard/soft/tombstone) declared; schema-change events routed to the drift policy (§4).
- [ ] If streaming: delivery semantics stated (at-least-once + idempotent sink is the default), checkpoint/offset-commit-after-write rule declared, event-time + windowing + grace period declared (§5).
- [ ] A **late/out-of-order policy** is declared for the source (even "n/a — upsert by key makes order irrelevant"), with a pointer to `09-late-and-out-of-order-events.md` for the runtime mechanics.

When all boxes are checked for all sources, write `P1=PASS` with this checklist summary as `gate_evidence`. Otherwise the missing source is a **blocker**, not a warning — do not enter Phase 2.

---

## 9. Cross-references

- **Phase 0 input** → `01-source-sink-profiling-and-slas.md` (the `source-profile.json` whose `update_pattern`, volume, ordering, and SLA drive every choice here).
- **Runtime late/out-of-order mechanics** → `09-late-and-out-of-order-events.md` (event-time, watermarks, allowed lateness, drop/re-emit/side-output/reconcile). Phase 1 only *declares* the policy; `09` implements it.
- **Load semantics + idempotency** → `04-idempotency-and-load-semantics.md` (every strategy here feeds a MERGE/upsert for updatable/deletable sources; overlap + CDC bootstrap rely on idempotent writes).
- **Schema drift mid-stream** → `03-schema-contracts-and-drift.md` (CDC schema-change events and API contract changes route through the drift policy).
- **Tool-specific syntax** → `10-tool-matrix-airflow-dbt-spark-warehouses.md` (Debezium/Airbyte connectors, Spark Structured Streaming checkpoints, Airflow incremental params, warehouse MERGE).
