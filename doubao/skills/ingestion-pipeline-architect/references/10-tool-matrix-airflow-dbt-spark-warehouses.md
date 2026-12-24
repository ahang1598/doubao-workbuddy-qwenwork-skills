# 10 — Tool Matrix: Airflow / Dagster / Prefect / dbt / Spark / Flink / Warehouses

> **Loaded when:** mapping any tool-agnostic concept (watermark, MERGE, DQ gate, retry, sensor, backfill, freshness alert, lineage) to a concrete tool, deciding what to **delegate** vs build, or the user has named a specific stack.
> **This is a LEAF reference, not core.** The lifecycle and gates in `00`–`09` and `11` are tool-agnostic and authoritative. Nothing here changes a gate; this file only tells you how to *implement* a gate's evidence in a named tool. If the user's stack is unknown, do **not** load this — design tool-agnostically and ask.
> **Golden rule #9:** drop into tool syntax only when the user's stack is known. **Golden rule #7:** compose — delegate transform code to a generator skill; this skill governs/verifies.

---

## 0. How to use this file

1. Confirm the stack. You need to know: **orchestrator** (Airflow / Dagster / Prefect / cron), **transform layer** (dbt / Spark / raw SQL), **compute for large data** (Spark / Flink / warehouse-native), **managed extract** (Airbyte / Fivetran / hand-rolled), and **sink** (Snowflake / BigQuery / Redshift / Postgres / Databricks).
2. For each tool-agnostic concept your phase produced, jump to the **concept → tool mapping table** (§2) and copy the row.
3. Use §3 (capability matrix) to *reject* a tool that structurally cannot meet a gate (e.g. "Redshift has no native MERGE statement until you express it as a staged upsert").
4. Pull copy-paste leaves from §4 only after the gate is designed. The snippets are illustrations of the *verified* config, not the design.
5. Apply §5 compose/delegate rules so you do not re-emit transform SQL a generator produces.

> The deliverable of this file is never "here is some Airflow code." It is "the Phase N gate, expressed in your stack, with the evidence the ledger needs."

---

## 1. The five layers of an ingestion stack

Keep these layers distinct. Most "my pipeline is a mess" situations are a layer confusion (transform logic inside the orchestrator, or DQ checks living in a BI tool).

| Layer | Job | Tools | Owns which phases |
|---|---|---|---|
| **Extract / load (E/L)** | Pull bytes from source → land raw | Airbyte, Fivetran, custom Python, Spark/Flink readers, Kafka Connect | Phase 1 (extraction), feeds Phase 0/2/3 |
| **Orchestration** | Order tasks, retry, schedule, sense, gate | Airflow, Dagster, Prefect, cron+make | Phase 5 (DAG), runs every other phase's gates |
| **Transform (T)** | Reshape raw → modeled | dbt, SQL, Spark, Flink | Phase 4 tests, delegated per golden rule #7 |
| **Compute / processing** | Run the work at scale | Warehouse SQL engine, Spark, Flink | underpins Phase 3 loads, Phase 6 backfills |
| **Sink (warehouse / lakehouse)** | Store + serve modeled data | Snowflake, BigQuery, Redshift, Postgres, Databricks/Delta, Iceberg | Phase 0 sink profile, Phase 3 load semantics |

> **Anti-pattern:** putting MERGE SQL, DQ assertions, and retry logic all inside one giant Airflow `PythonOperator`. That collapses four layers into an untestable blob with no gate evidence. Keep the load (warehouse SQL / Spark), the DQ check (`dq_checks.py` or dbt test / GE), and the orchestration (Airflow task) as separable, separately-verifiable units.

---

## 2. Concept → tool mapping (the core table)

Each row is a tool-agnostic concept the lifecycle produces. Read across to your stack. "—" means the tool has no native primitive and you must implement it in another layer (the cell says how).

### 2.1 Extraction & watermarking (Phase 1)

| Concept | Airflow | Dagster | Prefect | dbt | Spark / Flink | Airbyte / Fivetran |
|---|---|---|---|---|---|---|
| **Watermark store** | XCom is wrong for this (ephemeral) → store in a Variable, a metadata table, or the deferrable trigger state | Asset materialization metadata / a `DynamicPartitionsDefinition` cursor | Block storage / a state table | `is_incremental()` reads `max(updated_at)` from the existing target | Spark: read max from sink; Flink: keyed state + checkpoint | Managed internally (incremental sync cursor field) |
| **Incremental window `> vs >=`** | task param `data_interval_start/_end` + overlap buffer in SQL | partition key → run window | flow param | `where updated_at > (select max(updated_at) from {{ this }})` — **add overlap** (see `02 §2`) | structured streaming watermark; Flink `WATERMARK FOR` | cursor field config (uses `>=` semantics; dedup needed) |
| **Pagination / rate limit** | custom operator with backoff (§4.1); `Deferrable` operators to free the worker while polling | resource with a rate-limited client | task with `retries` + `retry_delay_seconds` | n/a (dbt does not extract) | foreachPartition with throttle; Kafka consumer max.poll | connector handles it (prefer this — see §5) |
| **Snapshot+stream bootstrap (CDC)** | Debezium → Kafka → consumer task; initial snapshot job then switch to log | Debezium asset + streaming sensor | Debezium + Prefect deployment | n/a | Flink CDC connector (`flink-connector-postgres-cdc`) does snapshot then streams | Airbyte CDC source (log-based) handles bootstrap |

### 2.2 Load semantics & idempotency (Phase 3)

| Concept | Snowflake | BigQuery | Redshift | Postgres | Databricks / Delta |
|---|---|---|---|---|---|
| **MERGE / upsert** | `MERGE INTO ... USING ... ON key WHEN MATCHED THEN UPDATE WHEN NOT MATCHED THEN INSERT` (native) | `MERGE` (native, GoogleSQL) | **No native MERGE as one statement historically** → stage + `DELETE` matching keys then `INSERT`, in a transaction (newer Redshift supports `MERGE`; verify version) | `INSERT ... ON CONFLICT (key) DO UPDATE SET ...` | `MERGE INTO` (Delta native) or `df.write.format("delta").mode("merge")` via `DeltaTable.merge` |
| **Dedup-on-load (keep latest)** | `QUALIFY row_number() over (partition by key order by ts desc)=1` in the staging select | `QUALIFY` (GoogleSQL) | `row_number()` subquery (no QUALIFY) | `DISTINCT ON (key) ... ORDER BY key, ts DESC` | `dropDuplicates` then merge, or window + filter |
| **Idempotent insert (insert-only)** | MERGE insert-branch only, keyed on idempotency key | MERGE insert-only | staged anti-join insert (`WHERE NOT EXISTS`) | `INSERT ... ON CONFLICT DO NOTHING` | `MERGE ... WHEN NOT MATCHED THEN INSERT` |
| **Partitioning** | clustering keys (`CLUSTER BY`); micro-partitions auto | partitioned tables (`PARTITION BY DATE(col)`) + clustering | `DISTKEY`/`SORTKEY`; no true partitions | declarative partitioning (`PARTITION BY RANGE`) | partition columns + Z-ORDER / liquid clustering |
| **Soft-delete reconcile** | MERGE sets `is_deleted=true` on missing keys via full-diff, or CDC tombstone branch | same | staged diff + flag update | `ON CONFLICT` update flag | MERGE `WHEN NOT MATCHED BY SOURCE THEN UPDATE SET is_deleted=true` (Delta supports `BY SOURCE`) |
| **Transaction / atomic swap** | `BEGIN; ... COMMIT;` or `CREATE OR REPLACE TABLE ... CLONE` (zero-copy) | DML in a multi-statement transaction; or table snapshot | explicit `BEGIN`/`COMMIT` | full ACID transactions | Delta is ACID per-commit; use a single MERGE |

> **Reject-on-capability:** if the sink is **Redshift** and the design says "native MERGE," correct it to the staged delete+insert-in-transaction pattern (or confirm the Redshift version supports `MERGE`). If the sink is **BigQuery** and the design relies on a unique constraint to dedup — BigQuery does **not enforce** primary/unique keys; dedup must be explicit in the MERGE. These are Phase 3 correctness issues the tool layer surfaces.

### 2.3 Data-quality gates (Phase 4)

| Concept | dbt test | Great Expectations | `dq_checks.py` (this skill) | Soda | Warehouse-native |
|---|---|---|---|---|---|
| **not_null** | `tests: [not_null]` on column | `expect_column_values_to_not_be_null` | `{"type":"not_null","column":"..."}` | `missing_count = 0` | `COUNT(*) WHERE col IS NULL` assertion |
| **unique / uniqueness** | `tests: [unique]` | `expect_column_values_to_be_unique` | `{"type":"unique","column":"..."}` | `duplicate_count = 0` | `COUNT(*) - COUNT(DISTINCT key)` |
| **referential integrity** | `relationships` test | `expect_column_values_to_be_in_set` (vs ref) | `{"type":"referential","column":"...","ref_table":"...","ref_column":"..."}` | `values in ref` | anti-join `WHERE NOT EXISTS` |
| **range / domain** | `accepted_range` (dbt_utils) | `expect_column_values_to_be_between` | `{"type":"range","column":"...","min":...,"max":...}` | `min/max between` | `CHECK`-style assertion query |
| **accepted_values** | `accepted_values` | `expect_column_values_to_be_in_set` | `{"type":"accepted_values","column":"...","values":[...]}` | `invalid_count = 0` | `WHERE col NOT IN (...)` |
| **row-count anomaly vs baseline** | not native (use `dbt_expectations` or store-and-compare model) | `expect_table_row_count_to_be_between` (static) | `{"type":"row_count_anomaly","baseline":"baselines.json","zscore":3}` (rolling) | `row_count anomaly score` (Soda has anomaly detection) | custom: compare to rolling avg table |
| **freshness** | `dbt source freshness` (warn_after/error_after) | n/a (use freshness_probe) | (use `freshness_probe.py`) | `freshness < 1d` | `MAX(loaded_at)` vs now |
| **idempotency rerun proof** | not expressible as a dbt test | not native | `{"type":"idempotency_rerun","load_sql":"...","key":"..."}` (the duplicate-append detector) | not native | run load twice into temp, diff counts |
| **Blocking semantics** | `--store-failures` + non-zero exit on `error` severity fails the run | checkpoint `action_list` → fail → task fails | exit `1` fails the orchestrator task | scan exit code | assertion query → raise in task |

> **The two gates only `dq_checks.py` covers natively:** `row_count_anomaly` against a *rolling* baseline and `idempotency_rerun`. dbt/GE do row-count *static* bounds and cannot express the rerun proof. When the stack is dbt-only, you still run `dq_checks.py` (or `dbt_expectations`) for these two, or you do not have Phase 3/4 evidence. Document the gap if the team refuses the extra script.

### 2.4 Orchestration: retries, sensors, concurrency (Phase 5)

| Concept | Airflow | Dagster | Prefect |
|---|---|---|---|
| **Retry with backoff** | `retries`, `retry_delay`, `retry_exponential_backoff=True`, `max_retry_delay` | `RetryPolicy(max_retries, delay, backoff=Backoff.EXPONENTIAL, jitter=Jitter.PLUS_MINUS)` | `@task(retries=, retry_delay_seconds=, retry_jitter_factor=)` |
| **Jitter** | `retry_exponential_backoff` adds jitter implicitly; or custom | `Jitter.PLUS_MINUS` / `Jitter.FULL` | `retry_jitter_factor` |
| **Poison-pill cap** | `retries` bounds it; route final failure to a `trigger_rule=ALL_FAILED` alert/DLQ task | retry policy max + a failure sensor | `retries` bound + `on_failure` hook → DLQ |
| **Data-arrival sensor** | `@task.sensor` / `*Sensor` in **deferrable/reschedule** mode (not `poke` — it pins a worker) | `@sensor` on asset / `RunRequest` | `@flow` triggered by `DeploymentTrigger` / event |
| **Avoid sensor deadlock** | `mode="reschedule"`, `timeout`, `soft_fail`; never infinite `poke` | sensor `minimum_interval_seconds` + timeout | trigger expiry |
| **Concurrency / cost cap** | `pools`, `max_active_tasks`, `max_active_runs`, `priority_weight` | `ConcurrencyLimits` / per-asset / tag-based limits | concurrency limits / work-pool limits |
| **Warehouse-size gating** | task uses a small-WH connection for staging, scales WH only for MERGE step | resource config per asset | block config per task |
| **True-dependency edges** | `extract >> contract_check >> load >> dq_gate >> transform >> dq_gate >> publish` | asset dependency graph (auto from `deps`) | task return-value dependencies |
| **Backfill / catchup** | `catchup=True` + `data_interval`; `airflow dags backfill -s -e` | `dagster asset backfill` over partitions (cleanest model) | run flow per parameterized window |

> **The sensor trap (all orchestrators):** a naive arrival sensor in `poke` mode holds a worker slot for the whole wait. Under concurrency limits this **deadlocks** the DAG (sensors consume all slots, nothing runs). Always use deferrable/reschedule sensors with a timeout. This is a Phase 5 gate concern (`06 §4`).

### 2.5 Backfill & reprocessing (Phase 6)

| Concept | Airflow | Dagster | dbt | Spark / Delta | Warehouse |
|---|---|---|---|---|---|
| **Window-parameterized run** | `data_interval_start/_end`, `catchup`, `airflow dags backfill` | **partitioned asset backfill** (best fit — each partition is one window) | `dbt run --vars '{start: ..., end: ...}'` reading the var in `is_incremental` | job param per window | `WHERE event_date BETWEEN :start AND :end` |
| **Idempotent re-run of a window** | task must MERGE/partition-replace, never append | partition rematerialize replaces that partition's rows | incremental model with `unique_key` MERGEs | `replaceWhere` partition overwrite (Delta) or MERGE | `DELETE WHERE window` + insert *in one transaction*, or partition swap |
| **Partition-replace pattern** | n/a (logic in SQL/Spark) | rematerialize partition | `incremental_strategy: insert_overwrite` (BigQuery/Spark) | `df.write.option("replaceWhere", "date='...'" ).mode("overwrite")` | BigQuery `WRITE_TRUNCATE` per partition; Snowflake delete+insert in txn |
| **Chunking / bounding** | one DAG run per day-partition (catchup chunks naturally) | one partition per chunk | loop windows in a wrapper, or run per partition | per-window job submit | per-window query |
| **Downstream recompute order** | trigger downstream DAG / `TriggerDagRunOperator` after backfill window | asset graph recomputes dependents in order | `dbt run --select model+` (graph operators) | re-run dependent jobs in DAG order | re-run dependent models in dependency order |

> **dbt `insert_overwrite` vs `merge`:** for partitioned backfills, `incremental_strategy: insert_overwrite` (BigQuery, Spark) atomically replaces the touched partitions — naturally idempotent for a window. `merge` (Snowflake, default) is idempotent per-key. Choose `insert_overwrite` when the unit of correctness is a *partition/window* and `merge` when it is a *key*. Mismatching these is a common backfill-corruption cause (`07`).

### 2.6 Observability: freshness, volume, lineage (Phase 7)

| Concept | Airflow | dbt | Warehouse-native | Dedicated (Soda/Monte Carlo/OpenLineage) | `freshness_probe.py` |
|---|---|---|---|---|---|
| **Freshness metric** | SLA misses (`sla_miss_callback`); deprecated SLA → use `dataset`/`Deferrable` timeout | `dbt source freshness` (warn/error after duration) | `MAX(loaded_at)` view | Soda freshness / MC freshness monitor | current lag vs `--max-staleness`, exit `1` if stale |
| **Volume vs baseline** | custom metric task | `dbt_expectations` row-count bounds (static) | rolling-avg compare query | MC/Soda volume anomaly (ML baseline) | z-score / percentile vs rolling `baselines.json`; `--update-baseline` |
| **Latency (extract→publish)** | task duration / DAG run duration metrics → StatsD/OTel | n/a | timestamp deltas in audit table | tracked by platform | computed from timestamps in report |
| **Lineage capture** | OpenLineage Airflow integration (`openlineage-airflow`) | dbt exposures + `manifest.json` (table-level + column-level via `dbt docs`) | INFORMATION_SCHEMA / ACCESS_HISTORY (Snowflake) | OpenLineage / Marquez / MC column-level | n/a (emits report, not lineage) |
| **Baseline alerting** | alert task reads probe report; route to PagerDuty/Slack | n/a (dbt is not a monitor) | scheduled query + alert | platform-native anomaly alerts | emits alert-config stub (tool-agnostic JSON) |

> **Baseline vs static (golden rule #6):** dbt source freshness and `dbt_expectations` row-count bounds are **static thresholds**. They are fine for stable, low-variance tables. For tables with daily/weekly seasonality, a static bound either false-alarms or misses real drops. Use `freshness_probe.py` rolling baselines (or Soda/Monte Carlo anomaly detection) where volume varies. Picking static where the data is seasonal is a Phase 7 defect.

---

## 3. Capability matrix (what each tool structurally can / cannot do)

Use this to *disqualify* a tool before designing a gate around it.

### 3.1 Orchestrators

| Capability | Airflow | Dagster | Prefect |
|---|---|---|---|
| Native scheduling | ✓ cron + data intervals | ✓ schedules + sensors | ✓ deployments + triggers |
| First-class **partition/asset backfill** | ~ (DAG-run backfill, dataset-aware in newer) | ✓ **best-in-class** (partitioned assets) | ~ (param per window) |
| Data-asset–centric model | ~ (datasets, retro-fitted) | ✓ native (software-defined assets) | ~ (results, not assets) |
| Deferrable / non-blocking sensors | ✓ (deferrable operators) | ✓ | ✓ (event-driven) |
| Built-in retries + exp backoff + jitter | ✓ | ✓ | ✓ |
| Concurrency pools / cost gating | ✓ pools, slots | ✓ concurrency limits | ✓ work-pool limits |
| Lineage | ✓ via OpenLineage plugin | ✓ native asset lineage | ~ via OpenLineage |
| Local dev ergonomics | ~ (heavier) | ✓ (`dagster dev`) | ✓ (pure Python) |
| Maturity / ecosystem | ✓ largest | ✓ growing | ✓ growing |

> **Selection heuristic:** if backfill correctness and asset lineage are central (they are for this skill), **Dagster's partitioned-asset model** maps most directly onto Phase 6 + Phase 7 gates. **Airflow** is the safe default when the team already runs it and has the most connectors/operators. **Prefect** suits Python-native teams wanting minimal DSL. Never pick the orchestrator for the skill; govern whichever the team has.

### 3.2 Sinks (load-semantics capability)

| Capability | Snowflake | BigQuery | Redshift | Postgres | Databricks/Delta |
|---|---|---|---|---|---|
| Native single-statement `MERGE` | ✓ | ✓ | ~ (version-dependent; else staged) | ✗ (use `ON CONFLICT`) | ✓ |
| Enforced PK/unique constraints | ✗ (declared, **not enforced**) | ✗ (not enforced) | ~ (declared, not enforced) | ✓ enforced | ✗ (Delta not enforced) |
| `QUALIFY` for dedup | ✓ | ✓ | ✗ | ✗ | ✓ (Spark SQL) |
| Partition pruning | micro-partitions + clustering | ✓ partitioned tables | ~ via SORTKEY | ✓ declarative partitions | ✓ partitions + Z-ORDER |
| `MERGE ... WHEN NOT MATCHED BY SOURCE` (full reconcile/soft-delete) | ~ (express as full diff) | ~ | ~ | ✗ | ✓ (Delta native) |
| Zero-copy clone (cheap backfill swap) | ✓ (`CLONE`) | ~ (table snapshots) | ✗ | ✗ | ✓ (shallow clone) |
| Time-travel / restore | ✓ | ✓ (snapshot decorator) | ✗ | ✗ (need PITR/WAL) | ✓ (Delta time travel) |
| Streaming ingest | Snowpipe / Snowpipe Streaming | Storage Write API / streaming inserts | ~ (Kinesis Firehose) | ✗ (use logical replication) | Structured Streaming → Delta |
| Cost model | per-second WH compute + storage | bytes scanned (on-demand) or slots | provisioned/serverless cluster-hours | instance/disk | DBU compute + storage |

> **Two recurring sink gotchas, both Phase 3:**
> 1. **No sink in this table enforces uniqueness except Postgres.** A declared PK on Snowflake/BigQuery/Redshift/Delta is documentation, not a constraint. Dedup must be *active* (MERGE/QUALIFY), never assumed from a constraint.
> 2. **BigQuery streaming-insert buffer** rows are not immediately MERGE-able (streaming buffer). For low-latency + dedup, prefer the Storage Write API or micro-batch loads, or MERGE on a delay. Designing a "stream + immediate MERGE" against legacy streaming inserts will silently duplicate.

### 3.3 Processing engines

| Capability | Warehouse SQL | Spark (batch) | Spark Structured Streaming | Flink |
|---|---|---|---|---|
| Large-scale batch transform | ✓ (within sink) | ✓ | ~ | ~ |
| Unbounded streaming | ✗ | ✗ | ✓ (micro-batch) | ✓ (true streaming, lowest latency) |
| Event-time + watermarks + allowed lateness | ~ (manual) | ✓ (`withWatermark`) | ✓ | ✓ (best-in-class, `WATERMARK FOR`) |
| Exactly-once sink | depends on sink | ~ | ✓ with idempotent/transactional sink + checkpoint | ✓ (two-phase commit sinks) |
| Stateful processing / complex windows | ✗ | ~ | ~ | ✓ |
| Checkpointing / recovery | n/a | n/a | ✓ (checkpoint dir) | ✓ (state backend) |

> **Heuristic:** warehouse SQL for set-based loads/transforms (cheapest if data already in the sink); **Spark** for large pre-load processing and batch over lake files; **Flink** when latency is sub-second and stateful event-time logic dominates. Spark Structured Streaming is the pragmatic middle (micro-batch, exactly-once with checkpoint + idempotent sink). Match the engine to the latency SLA from Phase 0, not to fashion.

---

## 4. Snippet appendix (LEAVES — copy-paste, verified-config illustrations)

> These are **leaves**, not the design. Each illustrates the *output* of a gate that was already designed tool-agnostically. None embeds credentials; all read connections from the orchestrator's connection store / env. Adapt identifiers to the user's schema.

### 4.1 Airflow task — retries + exponential backoff + jitter + poison-pill route (Phase 5)

```python
from datetime import timedelta
from airflow.decorators import dag, task
from airflow.utils.trigger_rule import TriggerRule
import pendulum

default_args = {
    "retries": 4,
    "retry_delay": timedelta(seconds=30),
    "retry_exponential_backoff": True,     # 30s, 60s, 120s, 240s (+jitter)
    "max_retry_delay": timedelta(minutes=10),
    "depends_on_past": False,
}

@dag(
    schedule="@hourly",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=True,                          # enables window backfill (Phase 6)
    max_active_runs=1,                     # serialize to protect the sink
    default_args=default_args,
    tags=["ingestion-pipeline-architect"],
)
def orders_ingest():
    @task
    def extract(data_interval_start=None, data_interval_end=None):
        # incremental window WITH overlap buffer (see 02 §2); idempotent load makes overlap safe
        return {"start": data_interval_start.isoformat(), "end": data_interval_end.isoformat()}

    @task
    def contract_check(window):  # schema_diff.py gate — non-zero exit fails the task
        ...
        return window

    @task
    def load(window):  # MERGE into sink, keyed on idempotency key (Phase 3)
        ...
        return window

    @task
    def dq_gate(window):  # dq_checks.py — exit 1 here STOPS the DAG before publish (golden rule #2)
        ...
        return window

    @task(trigger_rule=TriggerRule.ONE_FAILED)
    def alert_and_deadletter():
        # poison-pill cap: after retries exhausted, route here; do NOT silently pass
        ...

    w = extract()
    w = contract_check(w)
    w = load(w)
    g = dq_gate(w)            # publish/transform depends on g — never skips the gate edge
    alert_and_deadletter()    # ONE_FAILED catches the exhausted-retry path

orders_ingest()
```

### 4.2 Airflow deferrable arrival sensor (avoids the worker-pinning deadlock)

```python
from airflow.sensors.base import PokeReturnValue
from airflow.decorators import task

@task.sensor(poke_interval=60, timeout=60 * 60, mode="reschedule", soft_fail=False)
def wait_for_partition() -> PokeReturnValue:
    # reschedule mode releases the worker slot between pokes -> no concurrency deadlock (06 §4)
    arrived = check_landing_marker()      # cheap existence check
    return PokeReturnValue(is_done=arrived)
```

### 4.3 dbt incremental model — MERGE on idempotency key (Phase 3, DELEGATE to dbt-model-generator then verify)

```sql
-- models/marts/fct_orders.sql
-- DELEGATE the business SQL to a transform generator; this skill specifies the contract:
--   unique_key = idempotency key from Phase 3; incremental_strategy = merge.
{{ config(
    materialized='incremental',
    unique_key='order_id',
    incremental_strategy='merge',        -- Snowflake/BigQuery/Databricks
    on_schema_change='fail',             -- drift is a Phase 2 gate, not an auto-coerce
    cluster_by=['order_date']
) }}

select
    order_id,                            -- idempotency key (immutable)
    customer_id,
    order_status,
    amount,
    updated_at
from {{ ref('stg_orders') }}
{% if is_incremental() %}
  -- overlap buffer so a slightly-late row in the prior window is re-MERGED, not lost
  where updated_at > (select dateadd('minute', -15, max(updated_at)) from {{ this }})
{% endif %}
```

### 4.4 dbt tests + source freshness (Phase 4 + Phase 7, static gates)

```yaml
# models/marts/_marts.yml
models:
  - name: fct_orders
    columns:
      - name: order_id
        tests:
          - not_null
          - unique                       # uniqueness gate (sink does NOT enforce it)
      - name: customer_id
        tests:
          - not_null
          - relationships:               # referential integrity
              to: ref('dim_customers')
              field: customer_id
      - name: order_status
        tests:
          - accepted_values:
              values: ['pending', 'paid', 'refunded', 'cancelled']

# models/staging/_sources.yml
sources:
  - name: app
    freshness:                           # STATIC freshness (fine for steady tables; else use freshness_probe.py)
      warn_after: {count: 1, period: hour}
      error_after: {count: 3, period: hour}
    loaded_at_field: _loaded_at
    tables:
      - name: orders
```

> Run blocking: `dbt build --select fct_orders --fail-fast` (a failed `error`-severity test stops the run). For row-count anomaly and the idempotency rerun proof, dbt cannot express them — run `dq_checks.py` (§2.3 note).

### 4.5 Snowflake MERGE — idempotent upsert + dedup-on-load (Phase 3)

```sql
-- Idempotent: re-running the same staged batch leaves row count + values unchanged.
MERGE INTO analytics.raw.customers AS tgt
USING (
    -- dedup the incoming batch first: keep latest per key (handles replays/overlap)
    SELECT * FROM (
        SELECT s.*,
               ROW_NUMBER() OVER (PARTITION BY id ORDER BY updated_at DESC) AS rn
        FROM @stage.customers_page s
    ) WHERE rn = 1
) AS src
ON tgt.id = src.id                       -- idempotency key (Phase 3)
WHEN MATCHED AND src.updated_at > tgt.updated_at THEN
    UPDATE SET tgt.email = src.email, tgt.name = src.name, tgt.updated_at = src.updated_at
WHEN NOT MATCHED THEN
    INSERT (id, email, name, updated_at)
    VALUES (src.id, src.email, src.name, src.updated_at);
```

### 4.6 Redshift upsert (no single-statement MERGE on older versions) — staged delete+insert in a transaction

```sql
BEGIN;
-- delete keys present in the incoming staged batch...
DELETE FROM analytics.raw.customers
USING stage.customers_page s
WHERE customers.id = s.id;
-- ...then insert the deduped batch (keep latest per key)
INSERT INTO analytics.raw.customers (id, email, name, updated_at)
SELECT id, email, name, updated_at FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY id ORDER BY updated_at DESC) rn
    FROM stage.customers_page
) WHERE rn = 1;
COMMIT;
-- Atomic: a retry that re-runs the whole transaction is idempotent (delete-then-insert same keys).
```

### 4.7 BigQuery partition-replace backfill (Phase 6 — idempotent per window)

```sql
-- insert_overwrite semantics for one partition window; re-running yields identical rows.
-- (dbt equivalent: incremental_strategy='insert_overwrite' with a partition_by config.)
MERGE INTO `proj.analytics.events` AS t
USING (
  SELECT * FROM `proj.staging.events`
  WHERE event_date BETWEEN @start AND @end
) AS s
ON FALSE                                  -- force the not-matched path on a fresh partition
WHEN NOT MATCHED BY SOURCE AND t.event_date BETWEEN @start AND @end THEN DELETE
WHEN NOT MATCHED BY TARGET THEN INSERT ROW;
```

### 4.8 Postgres upsert (`ON CONFLICT`) — enforced unique key

```sql
INSERT INTO raw.customers (id, email, name, updated_at)
SELECT DISTINCT ON (id) id, email, name, updated_at
FROM stage.customers_page
ORDER BY id, updated_at DESC
ON CONFLICT (id) DO UPDATE
SET email = EXCLUDED.email,
    name  = EXCLUDED.name,
    updated_at = EXCLUDED.updated_at
WHERE customers.updated_at < EXCLUDED.updated_at;   -- only apply newer; idempotent on replay
```

### 4.9 Spark Structured Streaming → Delta MERGE with checkpoint (exactly-once intent, Phase 1/3)

```python
from delta.tables import DeltaTable

def upsert_to_delta(microbatch_df, batch_id):
    # dedup within the micro-batch, then MERGE (idempotent sink + checkpoint = effectively-once)
    deduped = (microbatch_df
               .withWatermark("event_ts", "15 minutes")
               .dropDuplicates(["event_id"]))            # event-id dedup (see 09)
    tgt = DeltaTable.forName(spark, "analytics.events")
    (tgt.alias("t")
        .merge(deduped.alias("s"), "t.event_id = s.event_id")
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .execute())

(spark.readStream.format("kafka")
    .option("subscribe", "events")
    .load()
    .writeStream
    .foreachBatch(upsert_to_delta)
    .option("checkpointLocation", "s3://bucket/_checkpoints/events")   # recovery + offset tracking
    .trigger(processingTime="1 minute")
    .start())
```

### 4.10 Flink event-time watermark + allowed lateness (Phase 1 + Phase 9 cross-link)

```sql
CREATE TABLE events (
    event_id   STRING,
    user_id    STRING,
    event_ts   TIMESTAMP(3),
    WATERMARK FOR event_ts AS event_ts - INTERVAL '5' MINUTE   -- allowed lateness / grace
) WITH ( 'connector' = 'kafka', 'topic' = 'events', 'scan.startup.mode' = 'group-offsets' );
-- Late events beyond the watermark route to a side output (DLQ) per 09's policy table.
```

### 4.11 Tool-agnostic DAG spec (what Phase 5 emits; the matrix maps it to a tool)

```json
{
  "dag": "orders_ingest",
  "schedule": "@hourly",
  "nodes": [
    {"id": "extract",        "type": "extract",  "idempotent": true,  "retries": 4, "backoff": "exponential"},
    {"id": "contract_check", "type": "gate",     "script": "schema_diff.py",  "blocking": true},
    {"id": "load",           "type": "load",     "mode": "merge", "key": "order_id", "idempotent": true},
    {"id": "dq_gate",        "type": "gate",     "script": "dq_checks.py",     "blocking": true},
    {"id": "transform",      "type": "transform","delegated_to": "dbt-model-generator"},
    {"id": "publish_gate",   "type": "gate",     "script": "dq_checks.py",     "blocking": true},
    {"id": "publish",        "type": "publish"}
  ],
  "edges": [
    ["extract","contract_check"], ["contract_check","load"], ["load","dq_gate"],
    ["dq_gate","transform"], ["transform","publish_gate"], ["publish_gate","publish"]
  ]
}
```

> This JSON is the durable, tool-agnostic Phase 5 artifact. Render it into Airflow/Dagster/Prefect via §2.4. The gate nodes are non-optional edges — golden rule #2 forbids `transform`/`publish` without an upstream blocking gate.

### 4.12 `freshness_probe.py` → tool-agnostic alert-config stub (Phase 7)

```json
{
  "table": "analytics.fct_orders",
  "timestamp_col": "updated_at",
  "max_staleness": "PT2H",
  "volume_baseline": "baselines.json",
  "volume_check": {"method": "zscore", "threshold": 3.0},
  "verdict": "ok",
  "route": {"P1": "pagerduty:data-oncall", "P2": "slack:#data-alerts"}
}
```

> Map `route` to your tool: Airflow `on_failure_callback` → PagerDuty/Slack; Monte Carlo/Soda native channels; a scheduled warehouse query → notification integration. The probe **emits** this config; it never sends alerts itself (no network).

---

## 5. Compose / delegate guidance (golden rule #7, operationalized)

The defining behavior of this skill at the tool layer: **govern and verify; do not re-emit code another tool/skill produces.** Decide per concern:

| Concern | Default action | Delegate to | This skill's job |
|---|---|---|---|
| **Transform SQL / models** | **Delegate** | `dbt-model-generator` / `etl-specialist` | Specify the contract: `unique_key` (= Phase 3 key), `incremental_strategy`, `on_schema_change='fail'`, test list. Then verify the generated model has those. |
| **Connector for a common source** (Salesforce, Stripe, Postgres CDC, GA, etc.) | **Prefer managed** | Airbyte / Fivetran connector | Do not hand-roll extraction when a maintained connector exists. Govern the connector's *sync mode* (incremental vs full), *cursor field* (= watermark), *primary key* (= idempotency key), and *dedup* settings against Phases 1/3. |
| **Orchestration glue** | **Use the team's orchestrator** | Airflow / Dagster / Prefect | Emit the DAG spec (§4.11) and verify edges/retries/gates; do not invent a bespoke scheduler. |
| **DQ assertions** | **Use existing framework if present** | dbt tests / Great Expectations / Soda | Map the check catalog (`05`) onto theirs; only add `dq_checks.py` for the two they cannot express: `row_count_anomaly` (rolling) and `idempotency_rerun`. |
| **Lineage** | **Use platform capability** | OpenLineage / dbt exposures / warehouse access history | Verify a source→table→consumer map exists and stays current; do not build a lineage system from scratch. |
| **Novel / no-connector source** | **Build minimal** | — | Hand-roll the extractor (pagination/rate-limit/watermark per `02`), but keep it thin and idempotent; flag it as bespoke in the audit. |

> **The verify step is mandatory after every delegation.** Delegation without verification is how a generated dbt model ships with `incremental_strategy='append'` on an updatable source — the exact golden-rule-#1 failure. After any generator runs, re-check its output against the gate it was supposed to satisfy, and record the ledger evidence.

### 5.1 Airbyte/Fivetran connector → gate-mapping checklist

When a managed connector is in play, govern these settings (they *are* your Phase 1/3 design, just expressed in the connector UI):

- **Sync mode** = `incremental | dedup-history` (not `full-refresh-append` for an updatable source — that is golden rule #1 in connector clothing).
- **Cursor field** = the watermark column from `02`. Confirm the source bumps it on update (else incremental misses updates).
- **Primary key** = the idempotency key from `04`. Required for `incremental dedup`/`append+dedup` modes.
- **Normalization / typed output** = governs Phase 2 typing; confirm it does not silently coerce a breaking type change.
- **Deletes** = confirm CDC deletes propagate (most query-based connectors do **not** capture hard deletes — same limitation as watermark incremental in `02`).

---

## 6. Decision quick-reference

| Question | Answer |
|---|---|
| "Which orchestrator?" | The one the team runs. New build + backfill/lineage central → Dagster. Most connectors/ecosystem → Airflow. Python-native minimal → Prefect. |
| "Sink has no MERGE?" | Redshift (older) / Postgres → staged delete+insert in a transaction / `ON CONFLICT`. Never blind append. |
| "Can I rely on the PK to dedup?" | Only on Postgres. Snowflake/BigQuery/Redshift/Delta do **not** enforce uniqueness — dedup actively. |
| "Static or baseline alerting?" | Static (dbt freshness, row-count bounds) for stable tables; rolling baseline (`freshness_probe.py` / Soda / Monte Carlo) for seasonal/variable ones. |
| "dbt for the transform?" | Yes — delegate to `dbt-model-generator`, then verify `unique_key` + `incremental_strategy` + `on_schema_change='fail'`. |
| "Streaming engine?" | Sub-second + stateful event-time → Flink. Exactly-once micro-batch → Spark Structured Streaming + checkpoint + idempotent sink. Otherwise warehouse SQL micro-batch. |
| "Backfill strategy per window?" | Partition unit of correctness → `insert_overwrite`/partition-replace. Key unit → `merge`. Never DELETE+INSERT without a transaction. |
| "Common source connector exists?" | Use Airbyte/Fivetran; govern its sync mode/cursor/PK/dedup. Hand-roll only novel sources. |

---

## 7. Anti-patterns this matrix exists to catch

| Anti-pattern | Why it fails | Correct mapping |
|---|---|---|
| MERGE + DQ + retry all in one `PythonOperator` | Untestable blob; no gate evidence; layers collapsed | Separate load (SQL/Spark), DQ (`dq_checks.py`/dbt test), orchestration (task) |
| Relying on a declared PK to dedup on Snowflake/BQ/Redshift/Delta | Constraint not enforced → silent duplicates | Active dedup: MERGE / QUALIFY / `dropDuplicates` |
| `poke`-mode sensor under concurrency limits | Pins worker slots → DAG deadlock | Deferrable/`reschedule` sensor + timeout |
| dbt `incremental_strategy='append'` on updatable source | Golden rule #1 violation; duplicate rows | `merge` (key) or `insert_overwrite` (partition) |
| Static row-count bound on a seasonal table | False alarms / missed real drops | Rolling baseline (`freshness_probe.py` / anomaly detector) |
| Stream + immediate MERGE on BigQuery legacy streaming inserts | Streaming buffer not MERGE-able → dupes | Storage Write API / micro-batch / delayed MERGE |
| DELETE+INSERT backfill without a transaction | Crash mid-way corrupts the window (`07`) | Single transaction or partition-replace |
| Hand-rolling a connector that Airbyte/Fivetran already maintains | Reinvents extraction, drifts, more to govern | Use the managed connector; govern its settings |
| Generating a dbt model and not re-checking it against the gate | Ships a gate violation under a "delegated" banner | Verify after every delegation; record ledger evidence |

---

## 8. Cross-references

- Extraction strategy + watermark design (the tool-agnostic decision): `02-extraction-batch-incremental-cdc-streaming.md`
- Idempotency key + load-mode rules (what the MERGE snippets implement): `04-idempotency-and-load-semantics.md`
- DQ check catalog + quarantine/DLQ (what the dbt-test/GE rows implement): `05-data-quality-gates-and-deadletter.md`
- DAG dependency-ordering rules (what §4.11's edges enforce): `06-orchestration-dag-patterns.md`
- Backfill safety (what the partition-replace snippets implement): `07-backfill-and-reprocessing.md`
- Freshness/lineage/baseline alerting (what §4.12 feeds): `08-observability-freshness-lineage-alerting.md`
- Late/out-of-order (what Flink/Spark watermarks handle): `09-late-and-out-of-order-events.md`
- Failure-mode coverage matrix (where tool choices become audit rows): `11-production-readiness-audit.md`

> **Remember:** this file is a leaf. If you are reaching for it before the gate is designed tool-agnostically, stop — design the gate in `00`–`09`, then come here to express its evidence in the team's stack.
