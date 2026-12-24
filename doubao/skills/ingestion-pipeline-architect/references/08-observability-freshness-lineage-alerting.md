# Reference 08 — Observability, Freshness, Lineage & Alerting (Phase 7)

> Load when: wiring freshness / volume / latency / quality metrics, capturing
> lineage, designing baseline alerts (not static thresholds), writing the
> runbook, or configuring `freshness_probe.py`.
>
> **Phase 7 exit gate (deterministic):** the monitoring config emits
> freshness + volume + latency + DQ metrics; alerts fire against **rolling
> baselines** (not static thresholds) wherever volume/freshness varies;
> `freshness_probe.py` exits `0` against the current state of every SLA-bearing
> table; a lineage map (source → table → consumer) exists and is committed; and
> the runbook has ≥1 entry per failure class. Ledger row `P7=PASS` is only
> written when `freshness_probe.py --table <t> --baseline baselines.json` exits
> `0` for every table AND `runbook.md` + the lineage map are committed.
>
> **Entry gate:** `P6=PASS` (backfill/reprocessing designed, idempotent,
> dry-run proven).

A pipeline is not "done" when data lands once. It is done when you would *know*,
within your SLA, that data **stopped landing**, **landed wrong**, or **landed
late** — and a paged human could trace the cause and fix it from a written
runbook instead of reverse-engineering the DAG at 3am. This phase converts the
SLAs declared in Phase 0 into live signals, and converts every failure class the
earlier phases defend against into a *detectable, diagnosable, documented* event.

The defining rule of this phase: **alert on baselines, not static thresholds**
wherever the metric naturally varies (volume, freshness on irregular sources).
A static `rows > 0` check passes while a source that normally delivers 4M rows
silently delivers 12. Static thresholds either page constantly (too tight) or
never (too loose). Baselines learn the normal shape and alert on deviation.

---

## 1. The metric catalog

Every SLA-bearing table emits these five metric families. Each maps to a Phase 0
SLA dimension and to a failure class this skill defends against.

| # | Metric | Definition | Detects | Phase 0 SLA dim | Static OK? |
|---|---|---|---|---|---|
| 1 | **Freshness lag** | `now − max(load_timestamp)` (or `now − max(event_time)` for event SLAs) | Source stopped; DAG stuck; sensor deadlock | freshness (max staleness) | only if cadence is fixed |
| 2 | **Volume / row delta** | rows written this run, vs rolling baseline for same slot | Partial extract; upstream drop; dup explosion | completeness | **no** — use baseline |
| 3 | **Latency** | `publish_timestamp − extract_start` (end-to-end pipeline duration) | DAG slowdown; warehouse contention; backfill contention | latency SLA | static cap + baseline trend |
| 4 | **DQ pass-rate** | `passing_checks / total_checks` per run (from `dq_checks.py`) | Creeping data corruption; new bad-data class | completeness/quality | static (must be 100% blocking) |
| 5 | **Error / retry rate** | task failures + retries per run, by task | Flaky source; rate-limit; poison pill | availability | static (any breaking is alert) |

### 1.1 Metric definitions in detail

**Freshness lag.** Two clocks, never confuse them:
- *Processing-time freshness* = `now − max(_loaded_at)`. "When did we last write
  to this table?" Detects a dead pipeline.
- *Event-time freshness* = `now − max(event_timestamp)`. "How recent is the most
  recent real-world event we hold?" Detects an upstream that went quiet even if
  the pipeline keeps running. For event SLAs (Phase 1 chose CDC/streaming),
  alert on **both** — a pipeline can be writing rows on schedule while the events
  inside them are hours stale (see `09-late-and-out-of-order-events.md`).

**Volume / row delta.** Compare this run's row count against the baseline for the
*same time slot* (hour-of-day, day-of-week), not a flat number. A daily ingest
that lands 4M rows Mon–Fri and 0.8M on weekends is healthy; a flat threshold
flags every weekend. Track both `rows_written` and `rows_rejected` (quarantine +
DLQ) — a spike in rejects with steady writes is silent quality decay.

**Latency.** Measure end-to-end (`extract_start → publish_complete`), not
per-task. Per-task latency hides the real risk: total pipeline duration creeping
toward the freshness SLA budget. If your freshness SLA is 60 min and latency
trends from 12 → 38 min over a month, you are heading for a breach with weeks of
warning if you watch the trend, or zero warning if you only watch the SLA line.

**DQ pass-rate.** Blocking DQ gates (Phase 4) either pass (continue) or fail
(halt) per run — that is binary and already alerts. The *metric* here is the
trend: warning-class checks and per-check fail counts over time. A `not_null`
check that fails 0.01% then 0.5% then 3% of rows is a contract eroding upstream;
catch it as a trend before it crosses a blocking threshold.

**Error / retry rate.** Distinguish *transient* (retried-then-succeeded:
informational, but a rising rate predicts an outage) from *terminal* (exhausted
retries: immediate page). A task whose retry count climbs run-over-run is a
rate-limit or flaky-source signal — surface it before it becomes a hard failure.

---

## 2. Baseline alerting — the core of this phase

### 2.1 When to use a baseline vs a static threshold

| Metric shape | Use | Why |
|---|---|---|
| Volume that varies by hour/day/season | **rolling baseline** (z-score / percentile) | static flat number is wrong on every off-peak slot |
| Freshness on a fixed schedule (cron @ 02:00 daily) | **static cap** (`> 26h` ⇒ stale) | cadence is deterministic; no learning needed |
| Freshness on irregular/event-driven source | **baseline** (typical inter-arrival gap) | "stale" depends on normal arrival rhythm |
| Latency hard SLA | **static cap** (SLA budget) **+** baseline trend alert | breach is binary; trend is the early warning |
| DQ blocking pass-rate | **static** (must be 100% to proceed) | a blocking gate has no "mostly passing" |
| Error rate (terminal) | **static** (`> 0` terminal ⇒ page) | any terminal failure is actionable |
| Cardinality / distinct-key drift | **baseline** | new/dropped key ranges signal partial loads |

**Rule of thumb:** if a "normal" value depends on *when* you measure, baseline
it. If "normal" is a fixed contractual line, use a static cap. Most real
pipelines use **both** on the same metric: a static SLA cap (the floor you must
never cross) plus a baseline deviation alert (the early warning that you are
drifting toward the cap).

### 2.2 Rolling-window baseline construction

A baseline is a small JSON of summary statistics over a trailing window,
bucketed so it respects seasonality. `freshness_probe.py` reads it, scores the
current observation, and can update it (`--update-baseline`) on healthy runs.

```json
{
  "table": "analytics.fct_orders",
  "window_days": 28,
  "updated_at": "2026-06-22T02:14:00Z",
  "volume": {
    "bucketing": "day_of_week",
    "buckets": {
      "mon": {"mean": 4120000, "std": 180000, "p05": 3810000, "p95": 4450000, "n": 4},
      "sat": {"mean": 812000,  "std": 64000,  "p05": 705000,  "p95": 915000,  "n": 4},
      "sun": {"mean": 780000,  "std": 59000,  "p05": 690000,  "p95": 880000,  "n": 4}
    }
  },
  "freshness": {
    "typical_load_gap_minutes": {"mean": 60, "std": 6, "p95": 74}
  },
  "latency": {
    "end_to_end_minutes": {"mean": 14, "std": 4, "p95": 23}
  }
}
```

### 2.3 Choosing the deviation rule

| Rule | When to use | Threshold guidance |
|---|---|---|
| **z-score** `\|x − μ\| / σ` | metric is roughly normal, stable σ | warn at z ≥ 3, page at z ≥ 4 (drop side often more urgent) |
| **percentile band** (p05–p95) | skewed / non-normal volume | alert when x < p05 (under-delivery) or x > p99 (dup explosion) |
| **MAD** (median abs. deviation) | outliers in history would poison μ/σ | robust alternative to z-score; warn at 3·MAD |
| **relative change** `\|x − μ\| / μ` | simplest, communicable to stakeholders | e.g. ±25% warn, ±50% page (only if variance is low) |

Two practical refinements that prevent alert fatigue:
- **Asymmetric thresholds.** Under-delivery (missing rows, stale data) is almost
  always more urgent than over-delivery. Set the low-side threshold tighter
  (z ≥ 2.5 on the drop) than the high-side (z ≥ 4 on the spike), except for
  dup-explosion detection where the high side is the danger.
- **Minimum-sample guard.** Do not alert from a baseline with `n < 3` per bucket;
  emit `insufficient_baseline` instead so a new pipeline does not page on its
  third day. Let the baseline warm up, then enable scoring.

### 2.4 Seasonality & holidays

- **Bucket by the cycle that matters.** Hourly source → `hour_of_day`; daily
  business data → `day_of_week`; financial close → `day_of_month`.
- **Holidays / events break baselines.** A retail volume baseline will scream on
  Black Friday and on the post-holiday slump. Maintain a `suppression_calendar`
  (list of date ranges) that switches those days to a static sanity check
  (`rows > 0` and `< 10× normal`) instead of baseline scoring, and excludes them
  from `--update-baseline` so they do not poison the trailing stats.
- **Step changes are not anomalies.** A genuine, sustained 3× volume jump (new
  customer onboarded) will alert for ~`window_days` then normalize as the
  baseline relearns. When you *know* a step change is coming, reset the baseline
  (`--reset-baseline` / delete the bucket) at cutover rather than fighting alerts.

---

## 3. Lineage capture

Lineage answers the 3am question: *"this dashboard is wrong / stale — what feeds
it, and which upstream broke?"* Without it, every incident starts with a
reverse-engineering archaeology dig through the DAG.

### 3.1 Table-level vs column-level

| Granularity | Captures | Cost | Use when |
|---|---|---|---|
| **Table-level** | source → raw → staged → mart → consumer (BI/ML/API) | low; derivable from DAG edges | default — every pipeline must have this |
| **Column-level** | which source columns feed which target columns | high; needs SQL parse / framework support | PII propagation, impact analysis, regulated data |

Always have table-level (it falls out of the Phase 5 DAG for free). Add
column-level only where it pays for itself: PII tracking (which downstream tables
inherit `pii: true` fields from the Phase 2 contract), or precise impact analysis
on a breaking change ("does the renamed field reach the finance mart?").

### 3.2 Lineage map format (committed artifact)

A tool-agnostic JSON the team keeps and the runbook references. It is derivable
from the DAG spec (Phase 5) plus the consumer registry (who reads the marts).

```json
{
  "pipeline": "stripe_to_snowflake",
  "generated_at": "2026-06-22T02:15:00Z",
  "nodes": [
    {"id": "src.stripe.customers", "kind": "source",   "contract": "contracts/stripe_customers.yml", "pii": true},
    {"id": "raw.stripe_customers", "kind": "raw_table", "load_mode": "merge", "key": ["id"]},
    {"id": "stg.customers",        "kind": "staged",    "produced_by": "dbt:stg_customers"},
    {"id": "mart.dim_customer",    "kind": "mart",      "produced_by": "dbt:dim_customer", "pii": true,
     "dq_gate": "dq-suite.json#dim_customer", "freshness_sla_minutes": 60},
    {"id": "bi.exec_revenue",      "kind": "consumer",  "owner": "finance@example.com", "tool": "looker"}
  ],
  "edges": [
    {"from": "src.stripe.customers", "to": "raw.stripe_customers", "via": "extract+merge"},
    {"from": "raw.stripe_customers", "to": "stg.customers",        "via": "dbt"},
    {"from": "stg.customers",        "to": "mart.dim_customer",    "via": "dbt"},
    {"from": "mart.dim_customer",    "to": "bi.exec_revenue",      "via": "looker_explore"}
  ],
  "column_lineage": [
    {"target": "mart.dim_customer.email", "sources": ["src.stripe.customers.email"], "pii": true,
     "transform": "lowercase"}
  ]
}
```

### 3.3 Keeping lineage current

Stale lineage is worse than none — it sends responders down dead ends. Three
ways to stop drift, best first:

1. **Derive, don't hand-maintain.** Generate the table-level map from the DAG
   spec + dbt manifest (`manifest.json` exposes model dependencies and column
   refs) so it regenerates every deploy. The consumer edges (BI/ML/API) are the
   only hand-curated part — keep them in a small `consumers.yml`.
2. **Gate it in CI.** Fail the build if a model exists in the DAG but not in the
   lineage map, or if a `pii: true` source column flows to a target lacking a
   `pii` tag (PII leak detector). This is the deterministic part of the Phase 7
   gate for lineage.
3. **Stamp provenance on the data.** Carry `_source_batch_id`, `_loaded_at`, and
   `_pipeline_run_id` columns through every layer (already present from Phase 3 /
   quarantine). Then lineage is recoverable from the data itself even if the map
   rots — you can trace any bad row back to its extract run.

---

## 4. The runbook

The runbook turns "page → panic → archaeology" into "page → look up symptom →
follow steps". **Phase 7 gate requires ≥1 entry per failure class.** Each entry
has the same five fields so a half-asleep responder can scan it fast.

### 4.1 Runbook entry template

```markdown
### <FAILURE CLASS>: <short symptom>
- **Symptom (what the alert says):** the exact alert text / metric that fired.
- **Severity:** P0 (SLA breach, exec-facing) | P1 (degraded) | P2 (latent).
- **Diagnosis (in order):** numbered steps; first cheap checks, then deeper.
- **Fix (immediate):** stop-the-bleeding action; restore service.
- **Prevention (durable):** the gate/artifact that stops a recurrence; link it.
```

### 4.2 Required runbook entries (one per failure class)

Each maps to an earlier phase's defense and to a metric from §1. Below are
production-ready entries — copy and specialize to the stack.

```markdown
### SCHEMA DRIFT: drift gate halted the load (exit 3)
- Symptom: `schema_diff.py` exit 3 on <source>; alert "breaking drift: <field>".
- Severity: P1 (load halted; no bad data written — good).
- Diagnosis:
  1. Open the drift-report.json in the run logs; read the offending field + verdict.
  2. Confirm at the source: is this a permanent change or an upstream bug?
  3. Check the contract version and `semantic` of the affected field.
- Fix: if upstream bug → reject, open upstream ticket, contract stays. If real →
  bump contract_version, add coerce/nullable as needed, re-baseline, resume run.
- Prevention: this IS the prevention working as designed (ref 03). Add the new
  drift shape to drift-policy.json if the default verdict was wrong.

### DUPLICATE ROWS: row count / unique check exploded
- Symptom: volume metric z-score high on the spike side; or uniqueness DQ check
  fails with duplicate key counts > 0.
- Severity: P1 (downstream aggregates inflated).
- Diagnosis:
  1. Run `dq_checks.py` uniqueness check on the natural key — confirm dup keys.
  2. Check the load mode: is it append on an updatable source? (golden-rule-1 breach)
  3. Did a backfill window overlap a normal run without MERGE? (ref 07)
- Fix: switch the load to MERGE on the idempotency key; dedup the table
  keep-latest by watermark; re-run the affected window idempotently.
- Prevention: idempotency MERGE (ref 04) + `idempotency_rerun` DQ check
  (load twice → row count unchanged) + uniqueness blocking gate.

### BAD-DATA POISONING: DQ pass-rate dropped / values out of range
- Symptom: DQ pass-rate metric < 100% blocking, or warning-check fail-rate trend up.
- Severity: P0 if it reached a consumer mart; P1 if caught at the gate.
- Diagnosis:
  1. Read the dq-report.json: which check, which column, offending count.
  2. Inspect the quarantine table for the rejected rows + reason.
  3. Trace lineage: did any bad rows pass a non-blocking layer into a mart?
- Fix: blocking gate already stopped the publish — confirm no mart was written.
  Quarantine the bad rows; re-drive after the source/contract is corrected.
- Prevention: keep DQ gates blocking and upstream of every publish (golden-rule-2,
  ref 05); add the new bad-data shape as a blocking check.

### STALE DATA: freshness lag exceeded SLA
- Symptom: `freshness_probe.py` exit 1, verdict "stale"; freshness lag > SLA.
- Severity: P0 (SLA breach).
- Diagnosis:
  1. Is the DAG running? Check last successful run + current task state.
  2. Sensor deadlock? (sensor waiting on data that will never arrive — ref 06)
  3. Source side: is the source itself producing? (event-time vs processing-time)
  4. Warehouse contention / latency trend creeping into the SLA budget?
- Fix: unstick the DAG (clear deadlocked sensor, kick the run); if source is
  down, escalate upstream and notify consumers of the staleness window.
- Prevention: freshness alert with SLA cap + baseline; sensor timeout caps;
  latency trend alert as early warning before the breach.

### LATE / OUT-OF-ORDER EVENTS: window totals shifting after close
- Symptom: event-time freshness lag high while processing-time is fine; or a
  previously-closed window's totals changed.
- Severity: P1.
- Diagnosis:
  1. Compare event-time vs processing-time freshness — large gap = late events.
  2. Check the allowed-lateness / grace config (ref 09) vs observed lateness.
  3. Inspect the late-event side-output / DLQ counts.
- Fix: apply the chosen late policy (accept-and-correct / re-emit window /
  side-output); run the reconciliation pass for the affected window.
- Prevention: watermark + allowed-lateness policy (ref 09); end-of-day
  reconciliation; alert on event-time freshness specifically.

### BACKFILL CORRUPTION: totals wrong after a backfill
- Symptom: volume metric anomaly during/after a backfill; reconciliation mismatch.
- Severity: P0 (history corrupted).
- Diagnosis:
  1. Was the backfill MERGE/partition-replace or DELETE+INSERT? (the latter is the bug)
  2. Did it overlap a live run on the same window without idempotency?
  3. Did downstream marts recompute in dependency order?
- Fix: re-run the backfill window idempotently (MERGE/partition-replace);
  recompute downstream in order; verify with the dry-run proof (re-run → identical counts).
- Prevention: idempotent, bounded, parameterized backfill (ref 07); dry-run
  proof as Phase 6 gate evidence; never DELETE+INSERT.

### EXTRACT FAILURE: rate-limit / pagination / source error
- Symptom: error/retry rate up; partial volume; 429s in task logs.
- Severity: P1.
- Diagnosis:
  1. Check task retry counts + last error (429? 5xx? auth?).
  2. Is the watermark advanced past uningested data (data loss risk)?
  3. Pagination: did a partial page fail mid-extract?
- Fix: backoff + resume from last committed watermark (do NOT advance watermark
  past failed pages); re-extract the missed window idempotently.
- Prevention: exponential backoff + jitter + 429 handling (ref 02);
  commit watermark only after a page is durably loaded.

### COST BLOWOUT: warehouse spend / job runtime spike
- Symptom: latency metric up + warehouse cost alert; unexpected full scans.
- Severity: P2 (unless it also breaches latency SLA → P1).
- Diagnosis:
  1. Did a backfill run on the production warehouse without size gating?
  2. A non-incremental run (full refresh) where incremental was expected?
  3. Concurrency: too many parallel runs contending? (pools/max-active-runs)
- Fix: gate backfills to a separate/sized warehouse; restore incremental;
  cap concurrency via pools.
- Prevention: concurrency + cost controls (ref 06); backfill chunking (ref 07);
  alert on latency trend.
```

> The runbook is a **durable artifact** (`runbook.md`) the team keeps and edits.
> Every new incident that was not in the runbook gets a new entry as part of its
> postmortem — that is how the runbook stays ahead of the next 3am page.

---

## 5. Monitoring config — output contract (`freshness_probe.py`)

`freshness_probe.py` is the deterministic Phase 7 gate. It reads a table/dataset
and a baseline, scores freshness + volume (+ optional latency), and exits with a
gateable code. It **emits an alert-config stub** (tool-agnostic) but never sends
alerts itself — the tool matrix maps the stub to Airflow callbacks / monitoring.

### 5.1 Inputs

| Flag | Meaning |
|---|---|
| `--table <name>` / `--data <csv\|json\|parquet>` | the dataset to probe (DB via `--dsn-env VAR`, never a literal DSN) |
| `--timestamp-col <col>` | the load/event timestamp column for freshness |
| `--baseline baselines.json` | rolling stats (§2.2); read for scoring |
| `--max-staleness <duration>` | static freshness cap, e.g. `26h`, `90m` (SLA floor) |
| `--volume-tolerance <pct\|zN>` | `25%` relative or `z3` for z-score band |
| `--bucket <day_of_week\|hour_of_day\|none>` | seasonality bucket for volume |
| `--out freshness-report.json` | machine-readable verdict (gate evidence) |
| `--update-baseline` | on a healthy run, fold this observation into the rolling window |
| `--reset-baseline` | discard history for this table/bucket (known step change) |

### 5.2 Output — `freshness-report.json`

```json
{
  "table": "analytics.fct_orders",
  "checked_at": "2026-06-22T02:15:30Z",
  "freshness": {
    "last_loaded_at": "2026-06-22T02:05:00Z",
    "lag_minutes": 10,
    "max_staleness_minutes": 60,
    "baseline_typical_gap_minutes": 60,
    "verdict": "ok"
  },
  "volume": {
    "bucket": "sun",
    "observed_rows": 781400,
    "baseline_mean": 780000,
    "baseline_std": 59000,
    "z_score": 0.02,
    "band_p05_p95": [690000, 880000],
    "verdict": "ok"
  },
  "latency": {
    "end_to_end_minutes": 16,
    "baseline_p95_minutes": 23,
    "verdict": "ok"
  },
  "overall_verdict": "ok",
  "alert_config_stub": {
    "metric": "freshness_lag_minutes",
    "table": "analytics.fct_orders",
    "rule": "static_cap",
    "threshold": 60,
    "severity": "P0",
    "channel": "pagerduty:data-oncall",
    "runbook": "runbook.md#stale-data-freshness-lag-exceeded-sla"
  }
}
```

### 5.3 Exit codes (gate behavior)

| Exit | `overall_verdict` | Meaning | Gate / alert behavior |
|---|---|---|---|
| `0` | `ok` | within SLA cap and inside baseline band | proceed; safe to `--update-baseline` |
| `1` | `stale` / `volume_anomaly` / `latency_anomaly` | alert-worthy deviation | fire alert at the stub severity; do NOT update baseline |
| `2` | `insufficient_baseline` | `n < 3` in bucket | warm-up; warn only, never page |
| `3` | usage / IO error | bad args, missing file/col | fail loud; never treat as "ok" |

> **Never `--update-baseline` on a non-`ok` run.** Folding an anomalous
> observation into the baseline teaches it that the anomaly is normal — the next,
> worse anomaly then passes. Update only on exit `0`.

### 5.4 Monitoring config — durable artifact (`monitoring.json`)

The committed Phase 7 artifact. One entry per SLA-bearing table; each carries the
alert rule, the baseline reference, the severity, the channel, and the runbook
anchor. This is what the tool matrix renders into Airflow sensors/callbacks,
dbt source freshness, or a monitoring platform.

```json
{
  "pipeline": "stripe_to_snowflake",
  "tables": [
    {
      "table": "analytics.fct_orders",
      "freshness": {"rule": "static_cap", "max_staleness": "60m", "severity": "P0",
                    "runbook": "runbook.md#stale-data"},
      "volume":    {"rule": "baseline_zscore", "bucket": "day_of_week",
                    "warn_z": 2.5, "page_z": 4, "asymmetric_low": true, "severity": "P1",
                    "runbook": "runbook.md#duplicate-rows"},
      "latency":   {"rule": "baseline_trend", "static_cap_minutes": 55,
                    "warn_at_p95_multiple": 1.5, "severity": "P1"},
      "dq":        {"rule": "blocking_passrate", "must_equal": 1.0, "severity": "P0",
                    "source": "dq-suite.json#fct_orders"},
      "baseline":  "baselines.json",
      "channel":   "pagerduty:data-oncall"
    }
  ]
}
```

---

## 6. Phase 7 review checklist (copy-paste)

Before writing `P7=PASS` to the ledger, confirm **every** box:

- [ ] Every SLA-bearing table emits all five metric families (§1): freshness,
      volume, latency, DQ pass-rate, error/retry rate.
- [ ] Freshness is checked on **processing-time** AND, for event SLAs, **event-time**.
- [ ] Volume alerts use a **rolling baseline** bucketed by the right seasonality
      cycle — not a flat threshold — wherever volume varies.
- [ ] Each alert has: a rule (static cap / z-score / percentile), a severity
      (P0/P1/P2), a channel, and a **runbook anchor**.
- [ ] Asymmetric thresholds set where under-delivery is more urgent than over.
- [ ] A `min-sample / insufficient_baseline` guard prevents new-pipeline false pages.
- [ ] A `suppression_calendar` exists for known seasonality breaks (holidays, events).
- [ ] `freshness_probe.py --table <t> --baseline baselines.json` exits `0` for
      **every** SLA-bearing table (gate evidence).
- [ ] A **lineage map** (source → raw → staged → mart → consumer) is committed and
      derived from the DAG/dbt manifest, with consumer edges curated.
- [ ] PII columns from the Phase 2 contract are tagged through to every downstream
      table they reach (PII propagation in lineage).
- [ ] `runbook.md` has **≥1 entry per failure class**: drift, dup rows,
      bad-data, stale data, late/out-of-order, backfill corruption, extract
      failure, cost blowout.
- [ ] `monitoring.json` is committed and maps cleanly onto the user's stack via
      the tool matrix (ref 10).
- [ ] Ledger `gate_evidence` for P7 records: freshness_probe exit codes per table,
      lineage-map path, runbook path, monitoring.json path.

---

## 7. Worked example — wiring a freshness alert with a 7-day baseline

**Scenario.** `analytics.fct_orders` loads hourly from a Stripe-events stream.
Its Phase 0 SLA: freshness ≤ 60 min, completeness within normal volume band.
Volume varies strongly by hour-of-day (peak 14:00, trough 04:00) and dips on
weekends. A flat `rows > 0` check passed last month while a partial extract
delivered 4% of normal volume — nobody noticed until a finance report was wrong.
We replace it with a baseline alert.

### 7.1 Build the baseline (warm-up over 7+ days, bucketed by hour-of-day)

```bash
# Fold each healthy hourly run into the rolling baseline (only on exit 0)
python scripts/freshness_probe.py \
  --table analytics.fct_orders --dsn-env WAREHOUSE_DSN \
  --timestamp-col _loaded_at \
  --bucket hour_of_day \
  --baseline baselines.json \
  --out freshness-report.json \
  --update-baseline
# repeat over the warm-up window; until n>=3 per bucket it exits 2 (insufficient)
```

After warm-up, `baselines.json` holds per-hour `{mean,std,p05,p95}` for volume
and a `typical_load_gap_minutes` for freshness.

### 7.2 Configure the alert (`monitoring.json` entry)

```json
{
  "table": "analytics.fct_orders",
  "freshness": {"rule": "static_cap", "max_staleness": "60m", "severity": "P0",
                "runbook": "runbook.md#stale-data"},
  "volume":    {"rule": "baseline_zscore", "bucket": "hour_of_day",
                "warn_z": 2.5, "page_z": 4, "asymmetric_low": true, "severity": "P1",
                "runbook": "runbook.md#duplicate-rows"},
  "baseline": "baselines.json",
  "channel": "pagerduty:data-oncall"
}
```

Freshness uses a **static cap** (60-min SLA is a fixed contractual line). Volume
uses a **baseline z-score** because "normal" depends on the hour. The low side is
tightened (`asymmetric_low`) because under-delivery is the dangerous direction.

### 7.3 The partial-extract incident, this time caught

A 14:00 run delivers 178,000 rows. The baseline for the `h14` bucket is
`mean=4,050,000, std=160,000`.

```bash
python scripts/freshness_probe.py \
  --table analytics.fct_orders --dsn-env WAREHOUSE_DSN \
  --timestamp-col _loaded_at --bucket hour_of_day \
  --volume-tolerance z3 \
  --baseline baselines.json --out freshness-report.json
echo "exit: $?"   # exit: 1
```

```json
{
  "table": "analytics.fct_orders",
  "checked_at": "2026-06-22T14:08:00Z",
  "freshness": {"lag_minutes": 8, "max_staleness_minutes": 60, "verdict": "ok"},
  "volume": {
    "bucket": "h14",
    "observed_rows": 178000,
    "baseline_mean": 4050000, "baseline_std": 160000,
    "z_score": -24.2,
    "verdict": "volume_anomaly"
  },
  "overall_verdict": "volume_anomaly",
  "alert_config_stub": {
    "metric": "volume_zscore", "table": "analytics.fct_orders",
    "rule": "baseline_zscore", "severity": "P1",
    "channel": "pagerduty:data-oncall",
    "runbook": "runbook.md#extract-failure-rate-limit-pagination-source-error"
  }
}
```

Freshness is `ok` (rows *did* land, on time) — a freshness-only or flat
`rows > 0` check would have stayed green. The **volume baseline** catches it:
`z = -24.2` is a massive under-delivery. Exit `1` fires the P1 page.

### 7.4 Response (driven by the runbook)

The responder opens `runbook.md#extract-failure` (the stub's anchor):
1. Diagnosis step 1 — check task logs: a paginated extract hit a 429 on page 3
   of 71 and the run committed a partial result.
2. Diagnosis step 2 — confirm the watermark did **not** advance past the
   uningested pages (it did not — ref 02 commits watermark only after durable load).
3. Fix — re-extract the 14:00 window from the last committed watermark with
   backoff; because the load is MERGE-on-key (Phase 3), re-running is idempotent
   and produces no duplicates.
4. Prevention — already designed (backoff + jitter + 429 handling, ref 02); add
   nothing new, but note the incident in the runbook's extract-failure entry.

Crucially, **do not** `--update-baseline` on this run (exit `1`) — folding
178,000 into the `h14` baseline would teach it to tolerate the next partial.

### 7.5 Ledger evidence

```json
{
  "id": "P7", "name": "Observability & Lineage", "status": "PASS",
  "gate_evidence": "freshness_probe exit 0 across 6 SLA tables (warm baselines, n>=7/bucket); volume baseline_zscore h14 caught a -24σ partial-extract in test; lineage map committed (table-level derived from dbt manifest + 4 curated consumer edges, PII propagated to dim_customer); runbook.md has 8 entries (one per failure class); monitoring.json committed and mapped to Airflow callbacks + dbt source freshness via ref 10.",
  "artifact_path": "monitoring.json, lineage-map.json, runbook.md, baselines.json",
  "checked_at": "2026-06-22T14:30:00Z"
}
```

---

## 8. Anti-patterns (reject these on sight)

| Anti-pattern | Why it's wrong | Do instead |
|---|---|---|
| `rows > 0` as the only volume check | passes on a 96%-missing partial extract | baseline z-score / percentile band, bucketed by seasonality |
| Static flat volume threshold on a seasonal source | pages every off-peak slot, or is too loose to catch real drops | rolling baseline keyed to the cycle |
| Freshness measured only on processing-time | pipeline writes on schedule while events inside are hours stale | also alert on event-time freshness for event SLAs |
| `--update-baseline` on every run | folds anomalies into "normal"; the next worse anomaly passes | update only on exit `0` (healthy) runs |
| Alerts with no runbook link | responder gets paged with nowhere to start | every alert carries a `runbook.md#anchor` |
| Hand-maintained lineage doc | rots immediately; sends responders down dead ends | derive from DAG/dbt manifest; gate in CI |
| One global threshold for under- and over-delivery | misses the urgent drop or floods on benign spikes | asymmetric thresholds (tighter on the dangerous side) |
| Paging a 3-day-old pipeline off a cold baseline | false pages erode trust in the whole alerting system | `insufficient_baseline` guard until `n ≥ 3`/bucket |
| Same alert channel + severity for everything | P0 SLA breach buried with P2 cost nudges | severity-tiered routing (P0 page, P2 async) |
| Lineage without PII propagation | a PII source column reaches an unmasked mart silently | tag `pii` through lineage; CI fails on a PII leak edge |

---

## 9. Hand-off to the next phase

- **Phase 8 (Production-readiness audit):** the monitoring config, lineage map,
  and runbook are evidence rows in the **failure-mode coverage matrix**. Each
  failure class must be `Covered` by a named artifact — most of those artifacts
  are produced here (alert + runbook entry) or in earlier phases (drift gate, DQ
  gate, idempotent MERGE, idempotent backfill). A failure class with a runbook
  entry but **no detecting alert** is *not* covered — the audit will flag it.
  → `11-production-readiness-audit.md`.
- **Cross-links:** event-time freshness and late-event detection are defined in
  `09-late-and-out-of-order-events.md`; mapping `monitoring.json` and
  `freshness_probe.py` stubs to Airflow callbacks / dbt source freshness /
  monitoring platforms is in `10-tool-matrix-airflow-dbt-spark-warehouses.md`.
