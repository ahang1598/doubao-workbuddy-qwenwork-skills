# 06 — Orchestration & DAG Patterns (Phase 5)

> Loaded when you are building the orchestration DAG: turning the artifacts of P0–P4 (profile, extraction plan, contracts, load spec, DQ suite) into a dependency-ordered, acyclic, retry-safe, cost-capped execution graph. SKILL.md holds the terse P5 gate; **this file holds the dependency-ordering rules, the acyclicity + true-dependency checklist, the retry/backoff/poison-pill patterns, the sensor rules, the concurrency/cost controls, the tool-agnostic DAG spec template, and the worked DAG with gates as explicit nodes.**

The whole point of Phase 5 is that **the DQ gates and contract checks designed in P2–P4 become real edges in the execution graph** — not optional steps a tired engineer can comment out. A gate that exists in `dq-suite.json` but is not wired as a *blocking upstream node* of the publish step is not a gate; it is documentation. P5 makes the gates load-bearing.

**P5 gate hardness: normal.** The gate fails until the DAG is acyclic, every edge is a true data dependency, every task has retries+backoff+poison-pill cap, and concurrency/cost caps are set. It is not a HARD prohibition like P3/P4/P6 — but golden rule #2 (no transform/publish without an upstream blocking DQ gate) is *re-checked here structurally*: a DAG that lets `publish` run when `dq_gate` skipped or soft-failed fails P5.

---

## 1. Dependency-ordering rules — the canonical spine

Every ingestion DAG, regardless of tool, is a refinement of this canonical spine. Each arrow is a hard data dependency, not a convenience ordering:

```
extract ─► contract_check ─► load ─► dq_gate(post-load) ─► transform ─► dq_gate(pre-publish) ─► publish ─► freshness_emit
   │             │             │            │                  │              │                    │            │
 P1 plan      P2 contract   P3 load      P4 suite        delegated         P4 suite           sink table   P7 metric
                                         (blocking)      generator         (blocking)
```

### 1.1 The seven canonical node roles

| Node role | Purpose | Upstream depends on | Fails the run if… |
|---|---|---|---|
| `extract` | pull a batch/page/CDC slice from the source | schedule or arrival sensor | source unreachable after retries → poison cap |
| `contract_check` | run `schema_diff.py` against the frozen contract | `extract` produced raw landing data | `schema_diff` exit `3` (breaking) → halt; exit `2` (quarantine) → route, continue |
| `load` | MERGE/upsert/partition-replace per `load-spec.md` | `contract_check` passed | non-idempotent write detected (P3 rule) |
| `dq_gate (post-load)` | run `dq_checks.py` blocking suite on the loaded table | `load` completed | any blocking check exit `1` → stop, do not transform |
| `transform` | the delegated dbt/SQL model (compose, don't author) | post-load `dq_gate` PASS | generator output fails verification |
| `dq_gate (pre-publish)` | re-run `dq_checks.py` on the transformed/published candidate | `transform` completed | any blocking check exit `1` → stop, do not publish |
| `publish` | swap/expose the table to consumers (view swap, partition publish, grant) | pre-publish `dq_gate` PASS | — |

### 1.2 The five ordering invariants (never violate)

1. **No `load` before its `contract_check`.** Loading data that violates the frozen contract is how drift poisons the warehouse. The contract check edge is mandatory; remove it and P5 fails.
2. **No `transform` before a post-load `dq_gate`.** Golden rule #2. Transforming un-validated raw data propagates bad rows downstream and makes the root cause un-findable at 3am.
3. **No `publish` before a pre-publish `dq_gate`.** Golden rule #2 again, at the exposure boundary. The pre-publish gate is what stands between bad data and the dashboard.
4. **Every edge is a *true data dependency*, not a schedule artifact.** "B runs after A because the cron lined up" is forbidden. If B does not *consume the output of A*, there must be no edge — and if it does, the edge is mandatory. (See §3 the true-dependency test.)
5. **Gates are nodes, not flags.** A DQ check encoded as `WHERE` inside the transform, or as a post-hoc dashboard alert, is not a gate — it cannot stop the downstream node. Gates must be their own task whose *failure status* blocks successors.

### 1.3 Edge-justification table (P5 gate evidence)

For every edge in the DAG you must be able to fill this row. The completed table is part of the `gate_evidence` recorded in the ledger:

| From | To | Data dependency (what To consumes from From) | True dep? | Gate edge? |
|---|---|---|---|---|
| `extract_orders` | `contract_check_orders` | raw landing JSON | yes | no |
| `contract_check_orders` | `merge_load_orders` | validated rows + drift verdict | yes | **yes** |
| `merge_load_orders` | `dq_post_load_orders` | the loaded `raw.orders` table | yes | no |
| `dq_post_load_orders` | `dbt_fct_orders` | a DQ-PASS signal on `raw.orders` | yes | **yes** |
| `dbt_fct_orders` | `dq_pre_publish_fct` | the built (unswapped) `fct_orders` candidate | yes | no |
| `dq_pre_publish_fct` | `publish_fct_orders` | a DQ-PASS signal on the candidate | yes | **yes** |

If any row's "True dep?" is "no" but an edge exists → remove the edge. If any "Gate edge?" that should be "yes" is missing → P5 FAIL.

---

## 2. Acyclicity check (deterministic gate evidence)

P5 has no single proving script; the determinism comes from a **topological sort** you run explicitly and record verbatim. The DAG must be a DAG — acyclic by definition. A cycle means a task waits on its own output, transitively; the orchestrator will deadlock or never schedule it.

### 2.1 Run Kahn's algorithm on the `dag-spec.json` edges

```python
# Deterministic acyclicity check. Run on the dag-spec.json nodes/edges.
# Records the topo order (PASS) or the residual cycle (FAIL) as gate_evidence.
import json, sys
from collections import deque, defaultdict

spec = json.load(open(sys.argv[1]))            # dag-spec.json
nodes = {n["id"] for n in spec["nodes"]}
indeg = {n: 0 for n in nodes}
adj = defaultdict(list)
for e in spec["edges"]:
    adj[e["from"]].append(e["to"])
    indeg[e["to"]] += 1

q = deque(sorted(n for n in nodes if indeg[n] == 0))   # sorted -> deterministic
order = []
while q:
    n = q.popleft()
    order.append(n)
    for m in sorted(adj[n]):
        indeg[m] -= 1
        if indeg[m] == 0:
            q.append(m)

if len(order) == len(nodes):
    print(json.dumps({"check": "topo-sort", "result": "acyclic",
                      "order": order, "node_count": len(nodes)}))
    sys.exit(0)
else:
    residual = sorted(n for n in nodes if n not in order)   # nodes in the cycle
    print(json.dumps({"check": "topo-sort", "result": "CYCLE_DETECTED",
                      "nodes_in_cycle": residual}), file=sys.stderr)
    sys.exit(1)
```

Exit `0` + a topo order → acyclicity proven; paste the JSON into the ledger. Exit `1` + `nodes_in_cycle` → P5 FAIL; the listed nodes form (or feed) the cycle.

### 2.2 The acyclicity + true-dependency checklist (copy-paste)

```
DAG STRUCTURAL CHECK (P5)
  ACYCLIC:
    [ ] Kahn topo-sort exits 0 (order length == node count)
    [ ] no node lists itself transitively as an ancestor
  TRUE DEPENDENCY (per edge):
    [ ] every edge names what the downstream node consumes from the upstream
    [ ] no "schedule coincidence" edges (B after A but B ignores A's output)
    [ ] no missing edges (B consumes A's output but has no edge -> race condition)
  GATE EDGES (golden rule #2):
    [ ] a post-load dq_gate node sits between every load and its first transform
    [ ] a pre-publish dq_gate node sits between every transform and its publish
    [ ] a contract_check node sits between every extract and its load
    [ ] no transform/publish node is reachable while bypassing its gate
        (i.e. the gate is the SOLE predecessor path, not an optional sibling)
  RESILIENCE (per task):
    [ ] retries + backoff configured
    [ ] poison-pill cap (max_retries) set
    [ ] task is idempotent (safe to re-run after a mid-flight kill)
  CONCURRENCY / COST:
    [ ] source-side concurrency pool set (rate-limit protection)
    [ ] max-active-runs set (no overlapping DAG instances corrupting watermarks)
    [ ] warehouse-size / partition-parallelism cap set
  EVIDENCE: topo-sort JSON + edge-justification table + retry/caps table
  ARTIFACT: dag-spec.json  ->  P5 = PASS
```

### 2.3 The "gate is the sole path" subtlety

A common silent failure: the gate node exists, but the publish node has *two* predecessors — the gate AND a direct edge from the transform — and the orchestrator's trigger rule fires publish when *any* predecessor succeeds. The gate is then bypassable.

```
  WRONG (gate bypassable)                 RIGHT (gate is the sole gateway)
  transform ──────────────┐              transform ──► dq_gate ──► publish
      │                    ▼                 (trigger_rule = all_success on publish;
      └──► dq_gate ──► publish               publish has exactly ONE predecessor: dq_gate)
        (publish trigger_rule = one_success
         -> fires even if dq_gate failed)
```

Rule: **a gated node must have its gate as the only path into it, and a `trigger_rule` of `all_success` (no `one_success` / `none_failed_min_one_success` shortcuts) for that edge.** Record the trigger rule per gated node in the edge-justification table.

---

## 3. The true-dependency test

For each candidate edge `A → B`, apply this test. If you cannot answer "yes" to the first question, the edge is illegitimate.

```
Does B READ an artifact that A WRITES (a table, file, partition, signal)?
   ├─ YES ─► legitimate edge. Name the artifact in the edge-justification table.
   └─ NO  ─► is B merely "supposed to run later"?
              ├─ scheduling coincidence ─► REMOVE the edge; schedule B independently.
              └─ B depends on A's SIDE EFFECT (e.g. A grants a lock,
                 A warms a cache) ─► make the side effect an explicit artifact
                 (a marker table / sentinel) and re-justify, or redesign.
```

And the inverse — the **missing-edge** test (the more dangerous one, because it manifests as a flaky race condition):

```
Does B's correctness depend on A having COMPLETED first?
   ├─ YES and there is an edge ─► good.
   ├─ YES and there is NO edge ─► RACE CONDITION. Add the edge. (This is the
   │     "transform ran before the late partition landed" bug.)
   └─ NO ─► no edge needed.
```

The classic missing-edge bug in ingestion DAGs: a downstream aggregate scheduled on a fixed cron that *usually* runs after the load finishes, but on a slow day reads a half-loaded table. The fix is always an explicit edge or a data-arrival sensor (§5), never a `sleep`.

---

## 4. Retry, backoff, and poison-pill patterns

Every task gets a retry policy. The policy depends on whether the failure is *transient* (network blip, 429, warehouse queue) or *deterministic* (bad SQL, contract breach) — you retry the former and fail-fast the latter.

### 4.1 Backoff policy decision table

| Failure class | Example | Retry? | Backoff | Max retries (poison cap) | On exhaustion |
|---|---|---|---|---|---|
| Transient network / 5xx | source 503, DNS blip | yes | exponential + jitter | 3–5 | alert + leave for next run |
| Rate limit / 429 | API throttle | yes | respect `Retry-After` header, else exponential | 5–8 | alert; back off source pool |
| Warehouse contention | query queued/timeout | yes | exponential, longer base (30s+) | 3 | alert; consider warehouse upsize |
| Deterministic data error | contract breach, NOT NULL violation | **no** | n/a | 0 | fail immediately → DQ/quarantine path |
| Poison pill (always fails) | malformed page that crashes parser | no (after cap) | n/a | cap then route to DLQ | move record to dead-letter, continue |
| Idempotency-unsafe task | a non-re-runnable step | **never auto-retry** | n/a | 0 | fix the task to be idempotent first |

### 4.2 Exponential backoff with jitter (the only correct retry curve for shared sources)

Without jitter, all parallel tasks retry in lockstep and hammer the source at the same instants (the "thundering herd"). Always add jitter.

```
delay(attempt) = min(cap, base * 2**attempt) * random_in(0.5, 1.0)
  base = 2s,  cap = 300s,  attempts = 0..max_retries-1

attempt 0 -> ~1–2s
attempt 1 -> ~2–4s
attempt 2 -> ~4–8s
attempt 3 -> ~8–16s
attempt 4 -> ~16–32s     (cap kicks in for large attempt numbers)
```

Tool-agnostic spec field (maps to the tool matrix in `10-...md`):

```json
{
  "retry": {
    "max_retries": 4,
    "strategy": "exponential",
    "base_seconds": 2,
    "cap_seconds": 300,
    "jitter": "full",
    "retry_on": ["transient", "rate_limit", "warehouse_contention"],
    "no_retry_on": ["contract_breach", "dq_blocking_failure"]
  }
}
```

### 4.3 The poison-pill cap (mandatory on every task)

A poison pill is an input that deterministically fails the task forever; without a cap, the task retries infinitely or blocks the DAG. The cap converts "retry forever" into "retry N times, then route the offending record to the DLQ and let the rest proceed."

```
attempt < max_retries  ─► retry with backoff
attempt == max_retries ─► STOP retrying:
    ├─ batch-level poison (whole task fails)  ─► mark task FAILED, alert, halt branch
    └─ record-level poison (one bad row)      ─► route record to DLQ, continue with rest
```

Record-level poison handling requires the extract/load task to be **partial-failure tolerant**: it processes the good records, side-outputs the bad ones to the dead-letter target (`05-...md`), and succeeds. A task that aborts the entire batch on one bad row turns a single poison record into a full-pipeline outage.

### 4.4 Idempotent-task requirement (precondition for ANY retry)

Retrying a non-idempotent task is how a transient failure becomes duplicate rows. **A task may only be retried if re-running it produces the same end state.** This ties directly to P3:

- `load` retries only if it is a MERGE/upsert/partition-replace (idempotent), never a raw append (P3 golden rule #1).
- `extract` retries must re-fetch the *same watermark window*, not advance the cursor on partial success.
- `publish` (view swap / partition publish) must be a single atomic operation, safe to repeat.

If a task is not idempotent, set `max_retries: 0` and fix the task before P5 can pass.

---

## 5. Sensors & triggers — schedules vs data arrival

A task starts either on a **schedule** (time-based) or on a **sensor** (data-arrival / dependency signal). Choosing wrong causes either stale data (schedule fires before data lands) or deadlock (sensor waits forever).

### 5.1 Schedule vs sensor decision table

| Situation | Use | Why |
|---|---|---|
| Source publishes on a known cadence (hourly export) | schedule slightly *after* expected arrival | predictable; no sensor cost |
| Source arrival is irregular (files land when upstream finishes) | data-arrival sensor on the landing path | avoids the missing-edge race |
| Cross-DAG dependency (DAG B needs DAG A's output) | external-task/dataset sensor on A's completion | true dependency across DAG boundary |
| Streaming source (continuous) | long-running consumer, not a per-run task | windowing handled in-stream, see `09-...md` |
| Catch-up after downtime | scheduled with bounded backfill (catchup capped) | uncapped catchup floods the source — see §6 |

### 5.2 Sensor anti-deadlock rules

Sensors that wait forever are a top operational hazard. Apply all four:

1. **Always set a sensor timeout.** An unbounded sensor holds a worker slot until the heat death of the universe. On timeout → alert + fail (or skip with downstream `none_failed`), never hang.
2. **Use a reschedule/deferrable mode, not a busy-poke.** A sensor that holds a worker slot while polling causes pool exhaustion (the "sensor deadlock": all slots held by sensors, no slots left to satisfy what they wait on). Prefer the orchestrator's reschedule/deferrable mode so the slot is released between pokes.
3. **Never sensor on your own DAG's output within the same run.** That is a cycle in disguise.
4. **Pair every cross-DAG sensor with an SLA/timeout that matches the upstream DAG's worst-case finish**, plus margin. A sensor with a shorter timeout than the upstream's runtime fails on every slow day.

### 5.3 Catch-up / backfill scheduling guardrail

When a scheduled DAG is unpaused after downtime, the orchestrator may try to run *every missed interval at once*. For an ingestion DAG hitting a rate-limited source, this is a self-inflicted outage. Always:

- **Cap catchup** (disable unbounded catchup; run missed intervals serially or in small bounded batches).
- Route deliberate historical reloads through the **Phase 6 backfill plan** (`07-...md`), not through uncapped scheduler catchup.

---

## 6. Concurrency & cost controls

Resilience includes not destroying the source or the warehouse bill. Four controls, all mandatory in `dag-spec.json`:

| Control | What it caps | Failure it prevents | Spec field |
|---|---|---|---|
| Source concurrency pool | simultaneous tasks hitting one source | 429s / source overload / connection exhaustion | `pools[].slots` |
| Max active runs (per DAG) | overlapping instances of the same DAG | two runs racing on the same watermark → dup/gap | `max_active_runs: 1` |
| Warehouse-size gating | compute size per heavy task | cost blowout from a transform on XXL when XS suffices | `tasks[].warehouse` |
| Partition-level parallelism | fan-out width over partitions | unbounded fan-out melting the cluster/warehouse | `tasks[].max_parallel_partitions` |

### 6.1 `max_active_runs: 1` is the default for watermark pipelines

Any pipeline that advances a watermark or cursor **must** run one instance at a time. Two concurrent runs both read "last watermark = T," both advance to T+1, and one of them silently skips or double-loads a window. For incremental/CDC pipelines, `max_active_runs: 1` is not a tuning knob — it is a correctness requirement. Streaming consumers are exempt (they don't use per-run watermarks).

### 6.2 Pool sizing from the source profile

The source concurrency pool size comes from the P0 profile's rate limit, not a guess:

```
pool_slots = floor( source_rate_limit_per_sec * safety_margin / requests_per_task_per_sec )
  safety_margin = 0.7   (leave headroom; other consumers share the limit)
```

Record the derivation in the edge-justification table so the cap is justified, not arbitrary.

### 6.3 Cost gating

- Gate heavy transforms behind a *right-sized* warehouse, and auto-suspend it after the run. The default for cost mistakes is "ran an XL warehouse 24/7 because nobody suspended it."
- Cap fan-out: a per-partition task over 5,000 partitions launched at once is a cost/cluster incident. Bound parallelism and chunk (ties to `07-...md` chunking).
- Surface the per-run cost estimate as a Phase 8 audit input (`11-...md` cost review).

---

## 7. The tool-agnostic DAG spec template

Phase 5 emits `dag-spec.json` — a tool-neutral node/edge graph. The tool matrix (`10-...md`) maps it to Airflow/Dagster/Prefect/dbt/Spark. **Do not write tool-specific DAG code in P5; write the spec, then map it.**

```json
{
  "$schema_version": "1.0",
  "dag_name": "orders_api_to_bigquery",
  "schedule": "*/15 * * * *",
  "catchup": false,
  "max_active_runs": 1,
  "pools": [
    { "name": "orders_api", "slots": 2, "rationale": "source 5 req/s; 0.7 margin; ~2 req/s per task" }
  ],
  "default_retry": {
    "max_retries": 4, "strategy": "exponential", "base_seconds": 2,
    "cap_seconds": 300, "jitter": "full",
    "retry_on": ["transient", "rate_limit", "warehouse_contention"],
    "no_retry_on": ["contract_breach", "dq_blocking_failure"]
  },
  "nodes": [
    { "id": "extract_orders",        "role": "extract",        "pool": "orders_api",
      "idempotent": true,  "trigger_rule": "all_success",
      "params": { "watermark_col": "updated_at", "window": "incremental" } },

    { "id": "contract_check_orders", "role": "contract_check",
      "runs": "schema_diff.py --baseline contracts/orders.baseline.json --current-from landing/orders.json",
      "fail_codes": { "3": "halt", "2": "quarantine_then_continue" },
      "trigger_rule": "all_success" },

    { "id": "merge_load_orders",     "role": "load",
      "idempotent": true, "params": { "load_mode": "merge", "idempotency_key": "order_id" },
      "trigger_rule": "all_success" },

    { "id": "dq_post_load_orders",   "role": "dq_gate", "blocking": true,
      "runs": "dq_checks.py --config dq-suite.json --table raw.orders",
      "trigger_rule": "all_success" },

    { "id": "dbt_fct_orders",        "role": "transform", "delegated_to": "dbt-model-generator",
      "warehouse": "XS", "trigger_rule": "all_success" },

    { "id": "dq_pre_publish_fct",    "role": "dq_gate", "blocking": true,
      "runs": "dq_checks.py --config dq-suite.json --table staging.fct_orders_candidate",
      "trigger_rule": "all_success" },

    { "id": "publish_fct_orders",    "role": "publish",
      "idempotent": true, "params": { "publish_mode": "atomic_swap" },
      "trigger_rule": "all_success" },

    { "id": "freshness_emit",        "role": "metric",
      "runs": "freshness_probe.py --table prod.fct_orders --timestamp-col loaded_at --update-baseline",
      "trigger_rule": "all_done" }
  ],
  "edges": [
    { "from": "extract_orders",        "to": "contract_check_orders", "consumes": "landing/orders.json" },
    { "from": "contract_check_orders", "to": "merge_load_orders",     "consumes": "validated rows + drift verdict", "gate": true },
    { "from": "merge_load_orders",     "to": "dq_post_load_orders",   "consumes": "raw.orders table" },
    { "from": "dq_post_load_orders",   "to": "dbt_fct_orders",        "consumes": "DQ-PASS signal on raw.orders", "gate": true },
    { "from": "dbt_fct_orders",        "to": "dq_pre_publish_fct",    "consumes": "staging.fct_orders_candidate" },
    { "from": "dq_pre_publish_fct",    "to": "publish_fct_orders",    "consumes": "DQ-PASS signal on candidate", "gate": true },
    { "from": "publish_fct_orders",    "to": "freshness_emit",        "consumes": "prod.fct_orders" }
  ]
}
```

### 7.1 Spec field contract

| Field | Required | Rule |
|---|---|---|
| `max_active_runs` | yes | `1` for any watermark/cursor pipeline (§6.1) |
| `catchup` | yes | `false` unless deliberate; uncapped catchup floods the source (§5.3) |
| `pools[].slots` | yes if a source has rate limits | derived from profile (§6.2), with `rationale` |
| `default_retry` | yes | applies to every node lacking an explicit override; must include `no_retry_on` |
| `nodes[].idempotent` | yes for `load`/`publish`/`extract` | `false` here means the task may not be retried (§4.4) |
| `nodes[].blocking` | yes on every `dq_gate` | a non-blocking "gate" is documentation, not a gate |
| `nodes[].trigger_rule` | yes on gated nodes | must be `all_success` (no `one_success`) — §2.3 |
| `edges[].consumes` | yes on every edge | the true-dependency justification (§3); empty → illegitimate edge |
| `edges[].gate` | yes on contract/DQ edges | marks the golden-rule-#2 edges checked in §1.3 |

---

## 8. Worked example — 6-node DAG with gates as explicit nodes

Scenario from the build plan: ingest an `orders` API into BigQuery, with `fct_orders` published to a dashboard. Source is **updatable** (orders change status), SLA ≤ 15-min freshness. Transform is **delegated** to dbt-model-generator; this skill governs and wires the gates.

### 8.1 The graph

```
        ┌──────────────┐
        │ extract_orders│  pool=orders_api(2), retries=4 exp+jitter, idempotent (re-fetch same window)
        └──────┬───────┘
               ▼  consumes landing/orders.json
        ┌──────────────────┐
        │ contract_check    │  schema_diff.py ; exit 3 -> HALT, exit 2 -> quarantine+continue   [GATE EDGE]
        └──────┬───────────┘
               ▼  consumes validated rows + drift verdict
        ┌──────────────┐
        │ merge_load    │  MERGE on order_id (P3); idempotent; no append (golden rule #1)
        └──────┬───────┘
               ▼  consumes raw.orders
        ┌──────────────────┐
        │ dq_post_load      │  dq_checks.py BLOCKING: not_null(order_id), unique(order_id),
        │  (BLOCKING GATE)  │  row_count_anomaly vs 7d baseline ; exit 1 -> STOP, do not transform  [GATE EDGE]
        └──────┬───────────┘
               ▼  consumes DQ-PASS signal
        ┌──────────────┐
        │ dbt_fct_orders│  DELEGATED to dbt-model-generator ; this skill only verifies output
        └──────┬───────┘
               ▼  consumes staging.fct_orders_candidate
        ┌──────────────────┐
        │ dq_pre_publish    │  dq_checks.py BLOCKING on candidate ; exit 1 -> STOP, do not publish  [GATE EDGE]
        └──────┬───────────┘
               ▼  consumes DQ-PASS signal
        ┌──────────────┐
        │ publish_fct   │  atomic view swap ; idempotent ; consumers see fct_orders only after PASS
        └──────────────┘
```

(Plus `freshness_emit` on `all_done` for P7 — six pipeline-critical nodes + the metric tap.)

### 8.2 Why each gate is a *node*, not a flag

- `contract_check` is a node so a breaking drift (`schema_diff` exit 3) **halts the run before any load** — the drift never reaches the warehouse.
- `dq_post_load` is a node so a `unique(order_id)` failure (the duplicate-row symptom) **stops the transform** — bad raw data never becomes a fact table.
- `dq_pre_publish` is a node so a row-count anomaly on the candidate **stops the publish** — the dashboard keeps yesterday's good data instead of showing today's broken data.

Had any of these been a `WHERE` clause in the dbt model or a Slack alert after publish, the bad data would already be live. Nodes block; flags and alerts only narrate.

### 8.3 Resilience wiring (the retry/caps table — P5 evidence)

| Node | Retries | Backoff | Poison cap behavior | Idempotent? |
|---|---|---|---|---|
| `extract_orders` | 4 | exp+jitter, base 2s, cap 300s | record-level → DLQ, continue | yes (re-fetch same watermark window) |
| `contract_check` | 0 | n/a (deterministic) | exit 3 → halt branch + alert | yes |
| `merge_load` | 3 | exp, base 5s | exit ≠0 → fail, alert | yes (MERGE on order_id) |
| `dq_post_load` | 0 | n/a | exit 1 → stop, route offenders to quarantine | yes |
| `dbt_fct_orders` | 2 | exp, base 10s | exhausted → fail, alert | yes (model is `create or replace`) |
| `dq_pre_publish` | 0 | n/a | exit 1 → stop, do not publish | yes |
| `publish_fct` | 3 | exp, base 5s | exhausted → fail, alert (no partial publish) | yes (atomic swap) |

### 8.4 Concurrency / cost (P5 evidence)

- `max_active_runs: 1` — pipeline advances `updated_at` watermark; concurrent runs would race it.
- pool `orders_api` = 2 slots — source rate limit 5 req/s × 0.7 margin ÷ ~2 req/s per task.
- `dbt_fct_orders` warehouse = XS, auto-suspend after run.
- `catchup: false` — deliberate reloads go through the Phase 6 backfill plan, not scheduler catchup.

### 8.5 P5 gate evidence recorded in the ledger

```jsonc
{ "id": "P5", "name": "Orchestration & Dependencies", "status": "PASS",
  "gate_evidence": {
    "check": "topo-sort",
    "result": "acyclic",
    "order": ["extract_orders","contract_check_orders","merge_load_orders",
              "dq_post_load_orders","dbt_fct_orders","dq_pre_publish_fct",
              "publish_fct_orders","freshness_emit"],
    "node_count": 8,
    "gate_edges_present": ["contract_check->load","dq_post_load->transform","dq_pre_publish->publish"],
    "all_tasks_have_retries_and_poison_cap": true,
    "max_active_runs": 1,
    "concurrency_pools": {"orders_api": 2},
    "summary": "8 nodes acyclic; 3 mandatory gate edges present and trigger_rule=all_success; every task has retries+poison cap; watermark pipeline pinned to 1 active run"
  },
  "artifact_path": "dag-spec.json",
  "checked_by": "structural-check", "checked_at": "2026-06-23T11:05:00Z" }
```

---

## 9. Common DAG patterns (reusable shapes)

| Pattern | Shape | Use when |
|---|---|---|
| **Linear spine** | extract→check→load→gate→transform→gate→publish | single source → single fact table (the canonical example above) |
| **Fan-in (join)** | several `(extract→check→load→gate)` branches → one `transform` | a model joins multiple sources; the transform waits on ALL upstream gates (`trigger_rule: all_success`) |
| **Fan-out (multi-sink)** | one `load→gate` → several `(transform→gate→publish)` | one cleaned table feeds several marts; each mart has its own pre-publish gate |
| **Per-partition parallel** | one `extract` → N parallel `load` tasks (one per partition) → one `gate` over the union | large partitioned backfill / high-volume daily load; cap N via `max_parallel_partitions` |
| **Sensor-gated** | `arrival_sensor → extract → …spine…` | irregular file arrivals; sensor in reschedule mode with timeout |
| **CDC stream tap** | long-running consumer → micro-batch `load→gate` → published table | log-based CDC; see `02-...md` and `09-...md` |

In every multi-branch pattern, the join/publish node uses `trigger_rule: all_success` so a single failed upstream branch blocks the merge — never `one_success`, which would publish on partial data.

---

## 10. Anti-patterns table (reject these)

| Anti-pattern | Why it is forbidden | Correct move |
|---|---|---|
| DQ check as a `WHERE` clause inside the transform | cannot stop downstream; bad rows silently dropped, no signal | make it a blocking `dq_gate` node upstream of the transform |
| DQ check as a post-publish Slack alert | data is already live before anyone sees the alert | move the gate *before* publish (pre-publish `dq_gate` node) |
| Schedule-coincidence edge ("runs after, so it's fine") | a slow upstream day → downstream reads half-loaded table | true-dependency edge or data-arrival sensor (§3, §5) |
| Missing edge on a true dependency | flaky race condition; "worked yesterday" | add the explicit edge; never paper over with `sleep` |
| `one_success` / `none_failed` trigger on a gated node | gate is bypassable; golden rule #2 broken at runtime | `all_success`; gate must be the sole predecessor path (§2.3) |
| Retrying a non-idempotent task | transient failure becomes duplicate rows | make the task idempotent (MERGE/atomic swap) or `max_retries:0` |
| No poison-pill cap | one bad record blocks the DAG forever | cap retries; route record-level poison to DLQ, batch poison halts branch |
| No jitter on backoff | thundering herd hammers the source in lockstep | exponential **+ full jitter** (§4.2) |
| `max_active_runs > 1` on a watermark pipeline | two runs race the watermark → skipped/double-loaded windows | `max_active_runs: 1` (§6.1) |
| Uncapped scheduler catchup after downtime | floods a rate-limited source → self-inflicted outage | `catchup: false`; deliberate reloads via Phase 6 backfill |
| Sensor in poke mode holding a worker slot | sensor deadlock — all slots held by waiters | reschedule/deferrable mode + timeout (§5.2) |
| Unbounded per-partition fan-out | cost/cluster incident | cap `max_parallel_partitions`; chunk (ties to `07-...md`) |
| Writing tool-specific Airflow code in P5 | couples the design to one tool; not tool-agnostic | emit `dag-spec.json`; map via `10-...md` |
| Hand-authoring the transform SQL in `transform` node | reskin of a generator; loses compose value | delegate to dbt-model-generator; this skill verifies (§ compose rule) |

---

## 11. Cross-links

| For… | Load |
|---|---|
| The overall gate/ledger contract | `00-governance-and-phase-gates.md` |
| What `contract_check` runs and how drift verdicts route | `03-schema-contracts-and-drift.md` |
| What the `load` node's idempotency/merge mode must be | `04-idempotency-and-load-semantics.md` |
| What the `dq_gate` nodes run; quarantine + DLQ targets | `05-data-quality-gates-and-deadletter.md` |
| Sensor choices for late/out-of-order streams | `09-late-and-out-of-order-events.md` |
| Backfill / per-partition reprocessing scheduling | `07-backfill-and-reprocessing.md` |
| `freshness_emit` baselines and alerting | `08-observability-freshness-lineage-alerting.md` |
| Mapping `dag-spec.json` to Airflow/Dagster/Prefect/dbt/Spark | `10-tool-matrix-airflow-dbt-spark-warehouses.md` |
| Whether the DAG's failure modes are covered | `11-production-readiness-audit.md` |

**Bottom line:** Phase 5 is where the gates designed earlier stop being documents and become *load-bearing nodes*. The DAG is acyclic, every edge is a real data dependency, every gate is the sole path into the node it guards with an `all_success` trigger, every task is idempotent with retries + a poison cap, and concurrency/cost are capped from the source profile — proven by a topo-sort and an edge-justification table recorded as `P5` gate evidence. If a gate can be bypassed at runtime, P5 has not passed, no matter how the diagram looks.
