# 09 — Late & Out-of-Order Events

> **Cross-cutting reference.** Loaded when handling records that arrive *after* their logical time (late), in the *wrong sequence* (out-of-order), or *more than once* (duplicate replays). Declared as a policy in **Phase 1** (`02-extraction-batch-incremental-cdc-streaming.md`), implemented against the load semantics in **Phase 3** (`04-idempotency-and-load-semantics.md`), backstopped by DQ gates in **Phase 4** (`05-...`), and listed as a first-class failure class in the **Phase 8** matrix (`11-production-readiness-audit.md`).
>
> Phase 1 only *declares* which policy a source uses and its grace period. **This reference owns the runtime mechanics**: event-time semantics, watermarks, allowed lateness, window re-emit, event-id dedup, and reconciliation. The Phase 1 exit gate requires every source to carry a `late_out_of_order` block (§7); the Phase 8 matrix requires the "late/out-of-order" row to be Covered or signed-off as accepted risk.

The single defensible definition this reference enforces:

> **A pipeline handles late/out-of-order events correctly if the final state of every event-time-derived result is the same regardless of the order or timing in which the underlying events arrived, given a declared completeness bound.** No "mostly right." Either the result converges to the same value once all events for a window have arrived, or you have a declared, bounded, signed-off loss.

---

## 1. Problem framing — event-time vs processing-time

Two clocks exist for every event, and conflating them is the root cause of nearly every late/out-of-order bug.

| Clock | Definition | Set by | Use it for |
|---|---|---|---|
| **Event-time** | When the thing actually happened (`event_ts`, `occurred_at`, the CDC commit time, the sensor reading time) | The source / device / originating system | Any result whose *business* meaning depends on when the event happened: counts per minute, daily revenue, sessionization, SLAs, funnels |
| **Processing-time** | When your pipeline observed/processed the event (`_ingested_at`, `now()` at extract) | Your infrastructure | Operational metrics only: "how much are we ingesting right now," queue depth, lag |

**The contract:** *business correctness is computed on event-time; operational health is computed on processing-time.* A revenue-per-hour table keyed on `_ingested_at` will be wrong every time the pipeline stalls and catches up — a 9am outage that recovers at 11am dumps two hours of 9–10am events into the 11am bucket.

### 1.1 Why late & out-of-order corrupt windows

A **window** is an event-time bucket (a tumbling minute, a daily partition, a session). The instant you decide a window is "closed" and emit its result, any event for that window arriving afterward is **late** and has no home. Out-of-order is the same hazard one step earlier: events for window W arrive interleaved with events for W+1, so you cannot know W is complete just because you have started seeing W+1.

Concrete corruption modes:

- **Undercount / silent loss.** Window emitted at its boundary; the late event is dropped → the count is permanently low and nothing alerts.
- **Misattribution.** Late event bucketed by processing-time → lands in the wrong (current) window → *two* windows wrong: the one robbed and the one inflated.
- **Non-convergence.** Re-running a backfill produces a *different* number than the live run did, because the live run saw a different arrival order → the table is non-deterministic and audits fail.
- **Stale-overwrites-fresh.** An out-of-order *update* (an older version of a record arriving after a newer one) clobbers the newer value when the load has no version guard (see `04-...` §3.2).
- **Reverted deletes.** An out-of-order replay of an old `INSERT` after a `DELETE` resurrects a deleted row when the merge is not keyed on `(key, log_position)`.

### 1.2 The cause is structural, not flaky

Late/out-of-order is **not** an exotic edge case — it is the normal behavior of real systems:

- Mobile/offline clients buffer events and flush hours later (event happened at 14:02, arrives at 18:40).
- Distributed sources have no global clock; partitions/shards are independently ordered, never jointly ordered.
- At-least-once transports (Kafka/Kinesis/PubSub) redeliver on consumer crash/rebalance → duplicates and reordering.
- Retries, backfills, and replays re-inject historical events into a live stream.
- CDC across multiple tables/shards interleaves commits; a child row's insert can be seen before its parent.
- Clock skew and long transactions make `updated_at` non-monotonic w.r.t. commit order.

> **Therefore:** every source gets a *declared* late/out-of-order policy at Phase 1, even if that policy is "n/a — we MERGE by key with a version guard, so arrival order is irrelevant." Silence is a Phase 1 gate failure.

---

## 2. Policy options — the decision table

There are four base policies. Pick per source by its update pattern, the result type it feeds, and its freshness-vs-completeness SLA. Most production sources combine two (e.g. *watermark-with-grace* for the window plus *side-output to DLQ* for arrivals past the grace bound).

| Policy | What it does | When to choose it | Cost / tradeoff |
|---|---|---|---|
| **Drop late** | Discard any event past the close boundary | Only when the result tolerates bounded loss AND latency beats completeness (real-time ops dashboards, best-effort counters) | Permanent, silent undercount unless you *also* count drops (you must — see §2.1) |
| **Accept-and-correct (re-emit)** | Keep the window correctable; on a late arrival, recompute and re-emit the window's result | Aggregations/marts that must converge to a correct value; tables consumers can tolerate being updated retroactively | Downstream must handle *mutable* historical results (idempotent overwrite of the affected window) |
| **Watermark-with-grace (allowed lateness)** | Hold the window open for a grace period after the watermark passes its end; accept stragglers within grace, drop/side-output past it | The default for streaming aggregations: bounds how long you wait while still tolerating realistic lateness | Adds latency = grace period; needs watermark + window state retained for the grace duration |
| **Side-output to DLQ** | Route too-late / un-bucketable events to a dead-letter / quarantine table instead of dropping or corrupting | Whenever loss must be *visible and recoverable*; pairs with any of the above as the "past-grace" escape hatch | Requires a DLQ table + a replay/reconcile process (§5); never set-and-forget |

> **The non-negotiable:** **never silently drop.** "Drop late" is only acceptable if drops are *counted and alertable* (§2.1). The honest, recoverable default for anything past the grace bound is **side-output to DLQ**, not deletion.

### 2.1 If you drop, you must count drops

A drop you cannot see is data loss you cannot explain at 3am. Whenever a source uses "drop late" or drops past-grace events, emit a metric:

```
late_dropped_total{source, table, reason="past_grace"}     -- monotonic counter
late_accepted_total{source, table, within="grace"}
late_lag_seconds_histogram{source, table}                  -- how late were they?
```

Alert when `late_dropped_total` rate exceeds a baseline (a spike of drops means an upstream change — a slow shard, a misconfigured client). This turns silent loss into a visible, bounded, alertable quantity. (Wire via `freshness_probe.py` / Phase 7, `08-...`.)

### 2.2 The upsert escape hatch (why many sources need no window policy at all)

If a source feeds a **keyed upsert** (MERGE on the idempotency key with a version guard, per `04-...`), arrival order is *irrelevant for current-state tables*: an out-of-order older version is rejected by `src.version > tgt.version`, and a late version simply overwrites with the newer value whenever it lands. There is no "window to close," so there is nothing to be late *to*.

**Late/out-of-order is a hard problem specifically for event-time *windowed aggregations and append-only event facts*** — where the result is bucketed by time and "closing" the bucket is a real decision. For current-state dimension/entity tables loaded by MERGE, declare the policy as `n/a_upsert_by_key` and move on. Do not over-engineer watermarks onto a MERGE-by-key load.

| Result the source feeds | Does late/out-of-order need a window policy? |
|---|---|
| Current-state entity table (MERGE by key + version guard) | **No** — declare `n/a_upsert_by_key`; order-independent by construction |
| SCD2 history table | Partial — order matters for `valid_from/valid_to`; key on `(id, version)` and sort by version, not arrival (§4.3) |
| Append-only event fact partitioned by event-date | **Yes** — late events land in past partitions; needs partition-replace + recompute (§4 / `07-...`) |
| Event-time windowed aggregation (counts/sums per minute/day) | **Yes** — full watermark + grace + re-emit policy (§3) |
| Sessionization / gap-based windows | **Yes** — most sensitive; a late event can merge two sessions |

---

## 3. Watermarks & allowed lateness (the streaming mechanics)

> **Two different "watermarks."** In `02-...` §2 a *watermark* is the extraction high-water mark ("what I've already read"). Here a **watermark is a heuristic estimate of event-time completeness**: "I believe I have seen all events with `event_ts ≤ W`." Same word, different jobs. This section means the *completeness* watermark.

### 3.1 What a watermark is

A watermark `W(t)` is a monotonically non-decreasing assertion that no (or negligibly few) events with `event_ts ≤ W` will arrive after processing-time `t`. It is the engine's signal that an event-time window whose end ≤ `W` *may* be closed. Watermarks are **heuristic** — they trade completeness for latency. A watermark set too aggressively (close to `max(event_ts)` seen) closes windows fast but drops many stragglers; set too conservatively (far behind), it tolerates lateness but delays every result.

### 3.2 Common watermark strategies

| Strategy | `W(t)` formula | Good for | Risk |
|---|---|---|---|
| **Bounded out-of-orderness** | `max(event_ts seen) − maxLateness` | Most streams; one tunable | A single far-future garbage timestamp poisons `max` → guard against bad clocks (§3.5) |
| **Percentile / heuristic** | e.g. p99 of `event_ts` over a sliding processing window | Skewed lateness distributions | More state; harder to reason about |
| **Per-partition + global min** | watermark per Kafka partition; global `W = min` over partitions | Independent shards with different lag | One idle/stuck partition stalls the global watermark (§3.6) |
| **Punctuated** | advanced by special marker events the source emits | Sources that can emit end-of-window markers | Requires source cooperation |

### 3.3 Allowed lateness (the grace period) and window lifecycle

Allowed lateness `L` keeps a window's state alive for `L` after the watermark passes the window's end, so stragglers within `[end, end+L]` still update the result. The window's life:

```
            window end (E)        watermark passes E         E + L (grace expires)
 events ───────┼──────────────────────┼──────────────────────────┼─────────────►
        on-time events           FIRST emit of result        FINAL emit; state dropped
                                  (provisional)               late-within-grace updates
                                  ───────────────────────────►  trigger RE-EMIT (§3.4)
                                                              past here → side-output/DLQ
```

1. **Accumulate** on-time events into the window's state.
2. **First (provisional) emit** when the watermark crosses `E` — the result downstream consumers see first.
3. **Within `[E, E+L]`**, a late event updates the window state and **re-emits** an updated result (§3.4). The result is *mutable* during grace.
4. **At `E+L`**, drop the window state. Events arriving after `E+L` are **too late** → side-output to DLQ (or drop-and-count). They cannot update the window because its state is gone.

> **Sizing `L`:** set it from the *observed* lateness distribution, not a guess. Measure `event_ts` vs `_ingested_at` over a representative period; pick `L = p99` (or p999 for high-value results) of the lateness lag. Record it in the policy block (§7). `L` directly costs latency (results aren't final until `E+L`) and state (windows live longer) — it is the freshness-vs-completeness dial. Tie it to the SLA: a 15-min freshness SLA cannot carry a 1-hour grace; a daily mart can.

### 3.4 Window re-emit and downstream idempotency

Re-emit means the *same* window key produces a *new, corrected* result. For this to be safe, **the downstream sink must be idempotent on the window key**: re-emitting window `2026-06-23T14:05` must *overwrite* that bucket's row, not append a second one. This is the same idempotency discipline as `04-...`, applied with the **window bucket as the idempotency key**:

```sql
-- Re-emit is a MERGE on the window key, not an append.
MERGE INTO agg.events_per_minute AS tgt
USING (SELECT window_start, count, sum_amount, _emit_version FROM @reemit) AS src
ON tgt.window_start = src.window_start
WHEN MATCHED AND src._emit_version > tgt._emit_version          -- only newer emits win
  THEN UPDATE SET count = src.count, sum_amount = src.sum_amount,
                  _emit_version = src._emit_version
WHEN NOT MATCHED THEN INSERT (...);
```

Without this, re-emit *is* the duplicate-row bug applied to aggregates. The `_emit_version` (a monotonically increasing emit counter / processing timestamp) guards against an out-of-order *re-emit* overwriting a newer correction with an older one.

### 3.5 Guarding the watermark against bad clocks

Because `bounded out-of-orderness` uses `max(event_ts)`, a single corrupt future timestamp (client clock set to 2099) jumps the watermark forward and **closes every open window prematurely**, dropping all legitimately in-flight events. Defenses:

- **Reject implausible event-times at ingest** (`event_ts > now() + skew_cap` or `< now() − history_cap`) → side-output to DLQ, do not let them advance the watermark.
- Compute the watermark from a **robust statistic** (high percentile) instead of raw `max` for noisy sources.
- Clamp watermark advancement rate so one bad batch cannot leap it.

### 3.6 The idle/stuck-partition stall

With per-partition watermarks and a global `min`, a partition that stops receiving events keeps its watermark frozen, so the global watermark never advances and **no window ever closes** — results stall with no error. Defenses:

- **Idle-source timeout:** after a partition is idle for `T`, advance its watermark to wall-clock-derived time (`now() − maxLateness`) so it stops holding the global min back.
- Alert on **watermark lag** (`now() − global_watermark`) exceeding a baseline — a stalled watermark is a silent freshness failure (Phase 7).

---

## 4. Batch / warehouse mechanics (no streaming engine)

Most warehouse pipelines are micro-batch, not true streaming. The same principles apply with partitions standing in for windows.

### 4.1 Partition by event-date, never ingestion-date

This is the batch analogue of "compute on event-time." If `fct_events` is partitioned by `DATE(event_ts)`, a late event for June 21 arriving on June 23 lands in the **June 21 partition** — exactly where it belongs. Partition by `_ingested_at` and the same event lands in June 23, corrupting two days. (See `04-...` §4.1; this is the reason for the rule.)

### 4.2 Late arrivals = recompute the affected partition (idempotently)

When late events for a past partition arrive, you do not append them — you **recompute that partition's result and replace it atomically** (partition-replace) or MERGE the new events in by key. Either way the operation is idempotent (re-running yields the same partition state), which is the Phase 6 backfill discipline (`07-...`):

```sql
-- A day's late events arrived; recompute and replace ONLY that day's partition.
-- (BigQuery / partitioned-table pattern; see tool matrix for per-warehouse syntax.)
MERGE INTO fct_events AS tgt
USING (SELECT * FROM staging_late WHERE event_date = DATE '2026-06-21') AS src
ON tgt.event_id = src.event_id                      -- event-id dedup keeps this idempotent
WHEN NOT MATCHED THEN INSERT (...);
-- then trigger downstream recompute of any aggregate over event_date = 2026-06-21
```

### 4.3 Out-of-order updates and SCD2

For SCD2 history (`04-...` §2.2), **order versions by the source version column, not by arrival.** Sort the incoming changes for a key by `version_col` (CDC LSN / `updated_at` / sequence), then construct `valid_from/valid_to` from that sorted order. An out-of-order arrival is re-slotted into the correct historical position by version, so the history is the same regardless of arrival order. Keying SCD2 on `(id, version_col)` makes re-applying an old change idempotent (it matches an existing version and changes nothing).

### 4.4 Out-of-order delete-then-reinsert (the resurrection bug)

A common CDC hazard: a key is deleted, then (legitimately, or via replay) an older `INSERT`/`UPDATE` for the same key arrives afterward and resurrects the deleted row. Defense: merge keyed on `(key, log_position)` and **only apply an op whose `log_position` is newer than the last applied op for that key**:

```sql
WHEN MATCHED AND src.log_position > tgt._last_op_position THEN
  -- apply src.op (update or soft-delete); record tgt._last_op_position = src.log_position
WHEN MATCHED AND src.log_position <= tgt._last_op_position THEN
  -- stale op, ignore (this is the resurrection guard)
```

A soft-delete (`is_deleted=true`) is preferable to a hard delete here because the row (and its `_last_op_position`) survives to reject the stale reinsert.

---

## 5. Dedup of replayed / duplicate events

At-least-once delivery, retries, overlap windows, and backfills all re-inject the *same* event. Dedup is mandatory; the only question is the mechanism and its bound.

### 5.1 Event-id dedup (the canonical mechanism)

Every event needs a **stable, source-assigned event-id** (a UUID, `(partition, offset)`, `(shard, sequence_number)`, or a deterministic hash of immutable fields). Dedup is then idempotent-by-construction:

- **Keyed sink (warehouse):** MERGE/`INSERT ... ON CONFLICT (event_id) DO NOTHING`. A replayed event matches and inserts nothing. This is the same idempotent-write discipline as `04-...`, with `event_id` as the idempotency key. **Preferred** because it needs no time bound — the target table *is* the dedup state.
- **Stateful stream dedup:** keep a set of recently-seen event-ids in operator state; drop/side-output a repeat. Used when you cannot afford a target lookup per event.

> If a source does **not** emit a stable event-id, derive one from immutable fields only (`sha256` over the identifying, never-changing columns — same rule as derived keys in `04-...` §1.1). Hashing a mutable field makes a re-delivered-but-edited record look distinct and defeats dedup.

### 5.2 Bounding stateful dedup (you cannot remember every id forever)

Stateful (in-stream) dedup must be bounded or it grows without limit. **Bound the dedup state to the same allowed-lateness window the windowing uses** (`04-...` §4.3): remember event-ids for `L` (plus a margin), evict older ones. The guarantee becomes: "duplicates within `L` of each other are deduped; a duplicate arriving more than `L` apart may slip through." That residual is acceptable *only* because the keyed sink (§5.1) catches it as a final backstop — which is why **a keyed, idempotent sink is the real dedup guarantee and stateful dedup is an optimization in front of it.**

| Dedup mechanism | Bound | Guarantee | Use when |
|---|---|---|---|
| Keyed sink (`ON CONFLICT (event_id)` / MERGE) | none needed (table is state) | total, durable dedup | Default; warehouse sink |
| Stateful stream dedup | allowed-lateness `L` | dedup within `L`; sink backstops the rest | Reduce sink load on high-volume streams |
| Downstream `QUALIFY ROW_NUMBER()` view | none, but corrupt base | **rejected** — band-aid (`04-...` §2.1) | never as the primary fix |

### 5.3 Idempotent merges make replay safe

The reason replay (Phase 6, `07-...`) is *safe at all* is that the load is idempotent on the event-id / idempotency key. Re-streaming a window or replaying a DLQ batch re-applies the same events; the MERGE/`ON CONFLICT` makes re-application a no-op for already-seen events and a correct update for genuinely newer versions. **Late/out-of-order handling and idempotency are the same discipline viewed from two angles** — you cannot have one without the other.

---

## 6. Reconciliation (the completeness backstop)

Watermarks and grace periods are heuristics; DLQs hold the events that escaped them. Reconciliation is the periodic, authoritative truth-up that catches whatever the real-time path missed. **Any pipeline that drops or side-outputs late events MUST have a reconciliation pass** — otherwise "we dropped it" is permanent and unaccounted.

### 6.1 What a reconciliation pass does

Run on a cadence longer than the worst-case lateness (e.g. end-of-day, end-of-hour):

1. **Re-derive the truth** for the closed period from the *authoritative* source: re-read source-of-truth counts/sums for each event-time window in the period (a snapshot query, a source control-total, or a full re-aggregate from raw landing).
2. **Compare** to the live pipeline's emitted results for those windows.
3. **Correct** any window that diverges by recomputing and re-emitting it (idempotent partition-replace / window MERGE — §3.4 / §4.2).
4. **Drain the DLQ** for the period: replay side-outputted late events back through the load, then recompute affected windows.
5. **Record** the divergence found (a `reconciliation_report`) so drift between the real-time and reconciled values is *measured*, not assumed zero.

### 6.2 Reconciliation report (durable artifact)

```json
{
  "pipeline": "app_events",
  "period": {"grain": "day", "value": "2026-06-21"},
  "reconciled_at": "2026-06-23T02:10:00Z",
  "windows_checked": 1440,
  "windows_corrected": 7,
  "dlq_events_replayed": 4123,
  "max_lateness_observed": "PT41H",
  "control_total": {"source_rows": 9_812_004, "warehouse_rows": 9_812_004, "delta": 0},
  "residual_loss": {"events": 0, "reason": null},
  "verdict": "reconciled_clean"
}
```

`residual_loss.events > 0` with a stated `reason` is the *honest, signed-off* version of "we dropped late data" — it becomes a residual risk in the Phase 8 matrix, not a silent gap.

### 6.3 Control totals — the cheapest reconciliation

If the source can give a control total (Stripe's reported total, a row count from the OLTP source, a manifest count for files), assert it against the warehouse per period. A mismatch is the earliest, cheapest signal that late/dropped/duplicated events have skewed the result — far cheaper than a full re-aggregate, and a strong DQ gate (`05-...`).

---

## 7. Policy block — the Phase 1 exit-gate artifact

Every source carries this block (referenced from the §6 justification template in `02-...`). The Phase 1 gate checks it is present and internally consistent (grace ≤ SLA budget; a non-`n/a` policy has a `too_late` escape and a reconciliation cadence).

```yaml
# late-out-of-order.<source>.yaml  — one per source, kept in the repo
source: app.clickstream
feeds_result_type: event_time_windowed_aggregation   # entity_upsert | append_event_fact | scd2 | windowed_agg | session
time_semantics:
  event_time_col: event_ts            # the business clock; REQUIRED unless n/a_upsert_by_key
  processing_time_col: _ingested_at   # ops clock only
  partition_by: DATE(event_ts)        # event-time, NEVER ingestion-time
policy:
  base: watermark_with_grace          # drop_and_count | accept_and_correct | watermark_with_grace | upsert_by_key
  watermark_strategy: bounded_out_of_orderness
  max_out_of_orderness: 2m            # watermark = max(event_ts) - this
  allowed_lateness: 30m               # grace L; sized from observed p99 lateness
  on_within_grace: re_emit_window     # update + re-emit the affected window (idempotent MERGE on window key)
  on_too_late: side_output_dlq        # past grace -> DLQ, NEVER silent drop
  drop_counted_metric: late_dropped_total   # required if any drop path exists
bad_clock_guard:
  reject_event_ts_after: now+10m
  reject_event_ts_before: now-90d
  on_reject: side_output_dlq
dedup:
  event_id: event_id                  # stable source id; or sha256(immutable fields)
  mechanism: keyed_sink_on_conflict   # keyed_sink | stateful_window | both
  stateful_bound: 30m                 # if stateful: == allowed_lateness
reconciliation:
  cadence: end_of_day
  source_of_truth: raw_landing_reaggregate   # or source_control_total
  control_total: source.daily_event_count
  emits: reconciliation_report
sla_consistency:
  freshness_sla: 15m
  note: >
    allowed_lateness(30m) > freshness_sla(15m): the FIRST provisional emit meets
    the 15m SLA; results are marked provisional until grace closes, then final.
    Downstream consumers must tolerate retroactive correction of the last 30m.
```

> **The grace-vs-SLA reconciliation is mandatory.** If `allowed_lateness > freshness_sla`, you must state how the SLA is still met — typically: emit a *provisional* result within the SLA, mark it provisional, and finalize after grace. A pipeline that just sets grace longer than its SLA and stays silent has violated the SLA.

---

## 8. Worked example — a 5-minute-late event under each policy

**Setup.** `agg.events_per_minute` counts `app.clickstream` events bucketed by `DATE_TRUNC('minute', event_ts)`. Watermark = `max(event_ts) − 2m`. Window `[14:05:00, 14:06:00)` ("the 14:05 window"). At 14:08 the watermark passes 14:06 → the 14:05 window's *provisional* result emits as **count = 100**. At **14:11** an event with `event_ts = 14:05:30` finally arrives (≈5 min late). What happens under each policy:

| Policy (`on_too_late` / grace) | Outcome for the 14:05 window | Verdict |
|---|---|---|
| **drop_late, no grace** | 14:05 window already closed at 14:08; the event is dropped. `count` stays **99-should-be-100** → permanent silent undercount. | ❌ silent loss (unacceptable unless drops are counted) |
| **drop_and_count, no grace** | Same drop, but `late_dropped_total{14:05}` increments and a lateness-spike alert can fire. Result still 100-should-be-101, but the loss is *visible and bounded*. | ~ acceptable only if loss tolerance is signed off |
| **watermark_with_grace, L = 30m** | At 14:08 emit provisional `count = 100`. The 14:05 window state is alive until `14:06 + 30m = 14:36`. The 14:11 event (within grace) updates state → **re-emit `count = 101`** via MERGE on `window_start=14:05`. Downstream bucket overwritten, not duplicated. Converges correct. | ✅ correct; costs ≤30m to final |
| **watermark_with_grace, L = 3m** | Grace expired at `14:09`; the 14:11 event is **past grace** → routed to DLQ (not dropped). End-of-day reconciliation drains the DLQ, recomputes the 14:05 window → eventually `count = 101`. | ✅ correct after reconciliation; real-time stays 100 until EOD |
| **upsert_by_key (wrong fit here)** | N/A — this is a windowed aggregation, not a keyed current-state table; there is no per-event key to upsert into a count. Choosing `upsert_by_key` here is a misclassification (§2.2). | ❌ wrong policy for the result type |

**The lesson the example encodes:**
- The *only* policies that yield the correct `101` are **grace long enough to catch it** or **DLQ + reconciliation**. Everything else either silently loses it or (if drops are counted) makes the loss visible but real.
- The correction is delivered by an **idempotent re-emit / partition-recompute keyed on the window**, never an append — late handling reduces to the same idempotency discipline as Phase 3.
- The grace length is a freshness-vs-completeness dial set from the *observed* lateness distribution and reconciled against the SLA (§7), not picked arbitrarily.

---

## 9. Anti-patterns (auto-fail at the gate)

| Anti-pattern | Why it fails | Correct move |
|---|---|---|
| Bucketing event-time results by `_ingested_at` / `now()` | Stalls + catch-ups misattribute events to the wrong window; non-deterministic | Compute and partition on event-time (`event_ts`) (§1, §4.1) |
| Closing a window and **silently dropping** stragglers | Permanent unaccounted undercount; nothing alerts | Grace + re-emit, or DLQ + reconcile; if you drop, count and alert (§2.1) |
| No `late_out_of_order` policy declared for a source | Phase 1 gate requires one (even `n/a_upsert_by_key`) | Fill the §7 policy block |
| `allowed_lateness` set longer than the freshness SLA with no provisional-emit story | SLA silently violated | Emit provisional within SLA, finalize after grace; reconcile grace vs SLA (§7) |
| Re-emitting a corrected window with an **append** | Re-emit becomes the duplicate-row bug for aggregates | MERGE on the window key with an `_emit_version` guard (§3.4) |
| Watermark from raw `max(event_ts)` with no bad-clock guard | One future-dated event closes every window early → mass drop | Reject implausible event-times; robust-statistic watermark (§3.5) |
| Per-partition watermark, no idle-timeout | One idle partition freezes the global watermark → results stall silently | Idle-source timeout + alert on watermark lag (§3.6) |
| Unbounded "remember every event-id forever" dedup | State grows without limit; eventually OOMs | Bound stateful dedup to `L`; backstop with keyed-sink dedup (§5.2) |
| Deriving the event-id from a **mutable** field | A re-delivered-but-edited record looks new → dedup defeated | Hash only immutable identifying fields (§5.1) |
| Out-of-order delete-then-reinsert with no position guard | Stale insert resurrects a deleted row | Apply ops only if `log_position` is newer; prefer soft-delete (§4.4) |
| SCD2 ordered by **arrival** instead of version | History is non-deterministic / wrong under reordering | Sort versions by `version_col`; key on `(id, version)` (§4.3) |
| Drop/DLQ late events with **no reconciliation pass** | Loss is permanent and unmeasured | End-of-period reconciliation + control totals (§6) |

---

## 10. Phase coverage checklist (copy into the Phase 1 / Phase 8 ledger evidence)

For **every** source whose result is event-time-dependent (windowed agg, append event fact, SCD2, sessions):

- [ ] `event_time_col` identified and distinct from `processing_time_col`; results computed on event-time (§1).
- [ ] Partitioning is by **event/business date**, not ingestion time (§4.1).
- [ ] A `late_out_of_order` policy block exists (§7) with a `base` policy consistent with the result type (§2.2).
- [ ] If windowed: watermark strategy + `max_out_of_orderness` + `allowed_lateness` declared; `allowed_lateness` sized from observed p99 lateness, not guessed (§3.3).
- [ ] An `on_too_late` escape is **side_output_dlq** or **drop_and_count** — never a silent drop (§2.1).
- [ ] Window re-emit is an **idempotent MERGE on the window key** with a version/emit guard (§3.4).
- [ ] Bad-clock guard rejects implausible event-times before they advance the watermark (§3.5).
- [ ] Idle-partition timeout + watermark-lag alert in place where per-partition watermarks are used (§3.6).
- [ ] A stable `event_id` exists (source-given or hash of immutable fields); dedup is keyed-sink (+ optional bounded stateful) (§5).
- [ ] Out-of-order updates handled by version guard; delete-then-reinsert handled by `log_position` guard; SCD2 ordered by version (§4.3–§4.4).
- [ ] A reconciliation cadence + source-of-truth + control total are declared; DLQ has a replay/drain path (§6).
- [ ] `allowed_lateness` vs `freshness_sla` reconciled (provisional-then-final), so the SLA is provably met (§7).

When all applicable boxes are checked, the source's late/out-of-order policy is sound. This checklist is the `gate_evidence` for the late-event portion of `P1=PASS` and the basis for marking the **late/out-of-order row "Covered"** in the Phase 8 failure-mode matrix (`11-...`). Any unchecked box is a blocker or an explicitly signed-off residual risk — not a silent gap.

---

## 11. Cross-references

- **Phase 1 declaration** → `02-extraction-batch-incremental-cdc-streaming.md` (§5 streaming, §6 justification template). Phase 1 *declares* the policy + grace; this reference *implements* the mechanics.
- **Phase 3 idempotency** → `04-idempotency-and-load-semantics.md` (event-id dedup = idempotency key; version guard; event-date partitioning §4.1; window-dedup §4.3). Late handling and idempotency are the same discipline.
- **Phase 4 DQ gates** → `05-data-quality-gates-and-deadletter.md` (the DLQ/quarantine target late events side-output to; control-total and freshness checks that detect skew).
- **Phase 6 backfill/replay** → `07-backfill-and-reprocessing.md` (replaying a DLQ or re-streaming a window is safe *because* the load is idempotent; partition-recompute for late arrivals; late-arriving-correction story is a Phase 6 gate requirement).
- **Phase 7 observability** → `08-observability-freshness-lineage-alerting.md` (watermark-lag, `late_dropped_total`, lateness-histogram metrics; baseline alerting on drop spikes via `freshness_probe.py`; runbook entries for "stale/stalled watermark" and "late-event spike").
- **Phase 8 audit** → `11-production-readiness-audit.md` (the "late/out-of-order" failure-mode row must be Covered with this policy + reconciliation as the covering artifact, or signed off as an accepted, bounded `residual_loss`).
- **Tool-specific syntax** → `10-tool-matrix-airflow-dbt-spark-warehouses.md` (Spark/Flink `withWatermark` + allowed-lateness, partition-replace / `insert_overwrite` per warehouse, dbt incremental on event-date, Kafka exactly-once/dedup).
