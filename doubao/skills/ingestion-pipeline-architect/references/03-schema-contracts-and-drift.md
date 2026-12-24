# Reference 03 — Schema Contracts & Drift (Phase 2)

> Load when: defining a source contract, classifying schema drift, deciding
> quarantine-vs-fail, or wiring `schema_diff.py` as a blocking gate.
>
> **Phase 2 exit gate (deterministic):** a contract file exists per source; a
> drift policy classifies every change as `safe | breaking | quarantine`;
> `schema_diff.py` runs clean against the current source (a baseline is
> established and committed). Ledger row `P2=PASS` is only written when
> `schema_diff.py --baseline <contract> --current-from <profile.json>` exits `0`
> AND the contract file is committed to the repo.
>
> **Entry gate:** `P1=PASS` (extraction strategy chosen with justification).

A schema contract is the frozen agreement between **what the source promises to
send** and **what your pipeline is built to accept**. Without it, drift is
detected by your dashboards going blank at 3am. With it, drift is detected at the
gate, classified, and either auto-evolved, halted, or quarantined — *before* it
reaches a downstream table.

This phase does NOT validate row *values* (that is Phase 4 — Data-Quality
Gates). This phase validates **structure and types**: which fields exist, their
types, nullability, and the semantics you depend on.

---

## 1. The contract format

One contract file per source, committed to the repo at
`contracts/<source>.yml`. It is the durable Phase 2 artifact and the baseline
`schema_diff.py` compares against. The contract is human-authored (you confirm
each field's intent), then machine-checked on every run.

### 1.1 Contract template (copy-paste)

```yaml
# contracts/stripe_customers.yml
contract:
  source: stripe.customers           # logical source name (matches ledger)
  source_kind: api_rest              # api_rest | db_table | file | stream
  contract_version: 3                # bump on any breaking change you accept
  owner: data-platform@example.com   # who signs off on contract changes
  baseline_captured_at: "2026-06-20T00:00:00Z"
  update_pattern: updatable          # insert_only | updatable | deletable | soft_delete
                                     # (carried from Phase 0 profile — drives load-mode legality)
  natural_key: [id]                  # carried into Phase 3; used by drift "key change = breaking"

  # Optional global defaults applied to every field unless overridden
  defaults:
    nullable: false
    on_unknown_field: quarantine     # quarantine | ignore | fail  (policy for fields NOT in contract)

  fields:
    - name: id
      type: string
      nullable: false
      semantic: "Stripe customer id (immutable primary key)."
      pii: false
      source_of_truth: true          # this field is canonical; never overwrite from elsewhere
      constraints: { unique: true, regex: "^cus_[A-Za-z0-9]+$" }

    - name: email
      type: string
      nullable: true                 # Stripe allows customers with no email
      semantic: "Primary contact email; lowercased on load."
      pii: true                      # drives masking + access policy downstream
      coerce: lowercase

    - name: created
      type: timestamp
      nullable: false
      semantic: "Customer creation time (Unix epoch seconds at source)."
      coerce: epoch_seconds_to_timestamp
      timezone: UTC                  # all timestamps normalized to UTC on load

    - name: balance
      type: integer                  # cents; do NOT coerce to float
      nullable: false
      semantic: "Account balance in the smallest currency unit (cents)."
      constraints: { min: -100000000, max: 100000000 }

    - name: delinquent
      type: boolean
      nullable: false
      semantic: "True if last invoice could not be collected."

    - name: currency
      type: string
      nullable: true
      semantic: "ISO-4217 lowercase currency code."
      coerce: lowercase
      constraints: { accepted_values: [usd, eur, gbp, cad, aud, jpy] }

    - name: metadata
      type: json                     # opaque map; schema NOT enforced inside
      nullable: true
      semantic: "User-defined key/value map. Treated as opaque blob."
      drift_exempt: true             # changes inside this blob never trigger drift
```

### 1.2 Field attribute reference

| Attribute | Purpose | Used by |
|---|---|---|
| `name` | source field name | drift diff |
| `type` | canonical logical type (see §3.1) | drift diff + coercion |
| `nullable` | whether NULL is permitted | drift diff + Phase 4 not_null check |
| `semantic` | human meaning — the *why* you depend on it | review, runbook |
| `pii` | flags personal data | masking, access policy, lineage |
| `source_of_truth` | this source is canonical for this field | merge/dedup conflict rules (Phase 3) |
| `coerce` | typing/normalization rule (see §3.2) | load step |
| `timezone` | target tz for timestamps | load step |
| `constraints` | unique / min / max / regex / accepted_values | Phase 4 DQ suite generation |
| `drift_exempt` | exclude from drift detection (opaque blobs) | `schema_diff.py` |
| `on_unknown_field` | policy for fields not in contract | `schema_diff.py` |

> **Why semantics matter, not just types.** A field renamed from `amount` (cents)
> to `amount_dollars` (dollars) may keep the same `integer` type and pass a
> naive type check while silently dividing your revenue by 100. The `semantic`
> line is what a human reviews when the contract version is bumped. Type checks
> catch shape drift; semantics catch meaning drift.

---

## 2. Drift taxonomy & classification table

Every structural change between baseline contract and the current source is
classified into exactly one of three verdicts. This table IS the policy. It maps
1:1 onto `schema_diff.py` and onto the script's exit codes.

| # | Change | Default verdict | Why | `schema_diff.py` exit contribution |
|---|---|---|---|---|
| 1 | Add **nullable** column | `safe` | Existing rows/queries unaffected; new field optional | keeps exit `0` |
| 2 | Add column with default | `safe` | Backfillable; no NULL surprise | keeps exit `0` |
| 3 | Add **required (non-null)** column | `quarantine` | Existing rows have no value; can't satisfy not_null | raises exit to `2` |
| 4 | Type **widening** (int→bigint, int→float, varchar(50)→varchar(255), date→timestamp) | `safe` | All old values still representable | keeps exit `0` |
| 5 | Type **narrowing** (bigint→int, float→int, string→int, timestamp→date) | `breaking` | Values can overflow / lose precision / fail parse | raises exit to `3` |
| 6 | Type **change, incompatible** (int→string, string→json) | `breaking` | Downstream code/casts break | raises exit to `3` |
| 7 | Column **dropped** | `breaking` | Downstream selects/joins on it break | raises exit to `3` |
| 8 | Column **renamed** (heuristic: drop+add of compatible type) | `breaking` | Silent: looks like drop + new field; semantics lost | raises exit to `3` |
| 9 | Nullability **tightened** (nullable→required) | `safe`* | Stricter; existing non-null rows fine. *Flag if downstream relies on NULLs | keeps exit `0` (warn) |
| 10 | Nullability **loosened** (required→nullable) | `quarantine` | New NULLs may break not_null assumptions downstream | raises exit to `2` |
| 11 | **Key field** type/nullability change | `breaking` | Idempotency key integrity broken (Phase 3 depends on it) | raises exit to `3` |
| 12 | `accepted_values` set **expanded** | `quarantine` | New enum values may have no downstream mapping | raises exit to `2` |
| 13 | `accepted_values` set **reduced** | `safe` | Stricter subset; no new surprise | keeps exit `0` |
| 14 | Unknown field appears (not in contract) | per `on_unknown_field` | default `quarantine` | raises exit to `2` (if quarantine) |

\* Row 9 is `safe` by default but emit a warning — a downstream consumer may
encode "this is always present" logic that you cannot see from the source side.

### 2.1 Verdict → action

| Verdict | `schema_diff.py` exit | Pipeline action | Who is paged |
|---|---|---|---|
| `safe` | `0` | **Auto-evolve.** Apply the schema change (add column, widen type) and continue. Log the evolution. | nobody (logged) |
| `quarantine` | `2` | **Continue main flow, but route affected rows to quarantine.** New required columns / unknown fields / new enum values land in a quarantine table for human triage. Main table keeps loading conforming rows. | data-platform (async, next business day) |
| `breaking` | `3` | **HALT.** Block the load. Do not write to the target. The contract must be human-reviewed and version-bumped before the pipeline resumes. | on-call (immediate) |

> **The rename trap.** Renames are the most dangerous drift because a naive diff
> sees them as `drop(old) + add(new)` — two separate, individually-"safe"-looking
> events. `schema_diff.py` runs a rename heuristic: if a dropped column and an
> added column have the **same type and similar cardinality/sample values**, it
> reports a *suspected rename* and classifies it `breaking` (exit `3`), not as a
> safe add + a breaking drop. Always treat suspected renames as breaking until a
> human confirms the field mapping.

---

## 3. Coercion & typing rules

Coercion converts a source's raw representation into your canonical type at load
time. It is declared in the contract (`coerce:`) so it is auditable and applied
identically every run. Coercion is **not** silent type repair — a coercion that
*fails* is a Phase 4 DQ failure, not a quiet NULL.

### 3.1 Canonical logical types

Use logical types in the contract; let the tool matrix map them to physical
warehouse types (`10-tool-matrix-*.md`). This keeps contracts tool-agnostic.

| Logical type | Maps to (examples) | Notes |
|---|---|---|
| `string` | VARCHAR / STRING / TEXT | unbounded unless `constraints.max_length` |
| `integer` | INT / INT64 / NUMBER(38,0) | exact; never store money as float |
| `bigint` | BIGINT / INT64 | for ids / counters that may exceed 2^31 |
| `decimal` | NUMBER(p,s) / NUMERIC | declare precision+scale for money: `decimal(18,4)` |
| `float` | FLOAT / DOUBLE | scientific/approx only; never money |
| `boolean` | BOOLEAN | normalize `"true"/"1"/"yes"` → `true` |
| `timestamp` | TIMESTAMP_TZ / TIMESTAMP | always store UTC; carry tz separately if needed |
| `date` | DATE | no time component |
| `json` | VARIANT / JSON / SUPER | opaque blob; mark `drift_exempt` |

### 3.2 Coercion rules catalog

| `coerce` value | Input → Output | Failure behavior |
|---|---|---|
| `epoch_seconds_to_timestamp` | `1718841600` → `2024-06-20T00:00:00Z` | parse error → DQ fail → quarantine row |
| `epoch_millis_to_timestamp` | `1718841600000` → timestamp | same |
| `iso8601_to_timestamp` | `"2024-06-20T12:00:00+05:30"` → UTC timestamp | unparseable → quarantine row |
| `string_to_decimal` | `"12.50"` → `decimal(18,4)` | non-numeric → DQ fail |
| `lowercase` / `uppercase` / `trim` | normalize string | n/a (always succeeds) |
| `cents_keep_integer` | `1250` stays integer (do NOT /100) | n/a — prevents the dollars/cents bug |
| `enum_validate` | value must be in `accepted_values` | out-of-set → quarantine (row 12 policy) |

**Timezone normalization rule:** every `timestamp` is converted to UTC on load.
If event-time semantics matter (windowing, late events), preserve the original
offset in a sibling `*_source_tz` column. Never store naive local timestamps —
they collide across DST and across regions and silently corrupt window logic
(see `09-late-and-out-of-order-events.md`).

**Numeric precision rule:** money is `integer` (smallest unit) or
`decimal(p,s)` — **never** `float`. A `float` cents value of `19.99` can serialize
as `19.989999999999998` and break exact-match reconciliation. This is enforced
as a contract review checklist item (§6).

---

## 4. Contract-violation policy: quarantine vs fail decision tree

```
A row/structural change does not conform to the contract.
│
├─ Is it a STRUCTURAL change (column add/drop/type/nullability)?
│   ├─ YES → run schema_diff.py → use §2 verdict:
│   │        safe → auto-evolve & continue
│   │        quarantine → route nonconforming rows to quarantine, alert async
│   │        breaking → HALT load, page on-call, require contract bump
│   └─ NO (it is a VALUE-level issue) ↓
│
├─ Is the row UNPARSEABLE (coercion failed, malformed JSON, bad encoding)?
│   └─ YES → DEAD-LETTER it (see 05-data-quality-gates-and-deadletter.md).
│            The row's shape is unknown; it cannot enter quarantine cleanly.
│
├─ Is it a single bad VALUE in an otherwise-valid row
│   (failed regex / out-of-range / unknown enum)?
│   └─ YES → QUARANTINE the row (structured, re-drivable). Keep the good rows
│            flowing. This is a Phase 4 DQ concern; contract only flags it.
│
└─ Is the violation on the NATURAL KEY (null/dup/unparseable key)?
    └─ YES → HARD FAIL the batch. A broken key destroys idempotency (Phase 3).
             Never quarantine-and-continue past a key violation.
```

### 4.1 Where quarantined data goes

Quarantine is **structured and re-drivable** — not a log line, not `/dev/null`.

```
target_raw.<table>_quarantine
  ┌────────────────────┬───────────────────────────────────────────────┐
  │ _quarantined_at     │ load timestamp                                 │
  │ _quarantine_reason  │ e.g. "new_required_column:tax_id"             │
  │ _contract_version   │ contract version that rejected it             │
  │ _raw_payload        │ original record (json) — full fidelity        │
  │ _source_batch_id    │ for re-drive after contract is updated        │
  └────────────────────┴───────────────────────────────────────────────┘
```

**Re-drive process:** human updates the contract (bumps `contract_version`),
then re-runs the loader over `WHERE _contract_version < <new>`. Because the raw
payload is preserved, no source re-extraction is needed. This ties into the
replay-from-quarantine path in `07-backfill-and-reprocessing.md`.

> **Dead-letter vs quarantine — do not conflate them.**
> - **Quarantine** = the row's *structure is known* but it violates a value/enum
>   rule, or a structural change needs human triage. Re-drivable into the main
>   table after a contract/policy update.
> - **Dead-letter (DLQ)** = the row is *unparseable* — you cannot even determine
>   its shape (corrupt JSON, wrong encoding, truncated payload). It needs a
>   developer, not a contract bump.
> Full DLQ handling lives in `05-data-quality-gates-and-deadletter.md`.

---

## 5. Drift-detection wiring (`schema_diff.py`)

The contract is only enforcement if it is *checked every run*. `schema_diff.py`
is the gate.

### 5.1 How baselining works

1. **Capture baseline** (once, at Phase 2 entry): the committed contract file IS
   the baseline. Its field/type/nullability set is the reference.
2. **Capture current** (every run, before load): either re-run
   `profile_source.py` and pass `--current-from source-profile.json`, or feed a
   pre-extracted `current-schema.json`.
3. **Diff**: `schema_diff.py` compares current vs baseline, applies the §2
   policy (optionally overridden by `--policy drift-policy.json`), and writes
   `drift-report.json`.
4. **Gate on exit code** (deterministic):

| Exit code | Meaning | DAG / CI behavior |
|---|---|---|
| `0` | all changes `safe` (or none) | proceed; auto-evolve any safe adds/widenings |
| `2` | at least one `quarantine`-class change | proceed main flow; activate quarantine routing; async alert |
| `3` | at least one `breaking` change | **fail the task**; block downstream; page on-call |
| `1` | usage/IO error (bad args, missing file) | fail loud; do not treat as "no drift" |

### 5.2 Invocation

```bash
# Establish/refresh current schema from a fresh sample, then diff vs contract
python scripts/profile_source.py \
  --source-type api-sample --sample-file latest_page.json \
  --out source-profile.json

python scripts/schema_diff.py \
  --baseline contracts/stripe_customers.yml \
  --current-from source-profile.json \
  --policy contracts/drift-policy.json \
  --out drift-report.json
echo "drift exit code: $?"   # 0 / 2 / 3 gate the pipeline
```

### 5.3 Optional policy override (`drift-policy.json`)

The §2 defaults are sane, but a team may relax/tighten per source. Override only
deliberately, and record the override in the ledger `gate_evidence`.

```json
{
  "add_nullable_column":   "safe",
  "add_required_column":   "quarantine",
  "type_widening":         "safe",
  "type_narrowing":        "breaking",
  "type_incompatible":     "breaking",
  "column_drop":           "breaking",
  "suspected_rename":      "breaking",
  "nullable_loosened":     "quarantine",
  "enum_expanded":         "quarantine",
  "unknown_field":         "quarantine"
}
```

### 5.4 CI integration

Run `schema_diff.py` in CI on every PR that touches a contract, AND on a
schedule against the live source (drift can originate upstream with no code
change). A non-zero exit fails the check:

```yaml
# CI step (tool-agnostic)
- name: schema-drift-gate
  run: |
    python scripts/schema_diff.py \
      --baseline contracts/${SOURCE}.yml \
      --current-from artifacts/current-profile.json \
      --out drift-report.json
  # job fails on exit 3 (breaking) or 2 (quarantine, if you choose to block PRs)
```

> Map the gate to your orchestrator in `10-tool-matrix-airflow-dbt-spark-warehouses.md`
> (e.g. Airflow `BranchPythonOperator` on the exit code; dbt source freshness +
> a pre-hook; a Spark job that aborts the write).

---

## 6. Phase 2 review checklist (copy-paste)

Before writing `P2=PASS` to the ledger, confirm **every** box:

- [ ] A contract file `contracts/<source>.yml` exists for **every** in-scope source.
- [ ] Each field has `type`, `nullable`, and a non-empty `semantic`.
- [ ] `pii: true` is set on every personal-data field (email, phone, name, IP, address, gov-id).
- [ ] Money fields are `integer` (smallest unit) or `decimal(p,s)` — **no floats**.
- [ ] All timestamps declare a `coerce` rule and normalize to UTC.
- [ ] The natural key (carried from Phase 0 / into Phase 3) is `nullable: false` and `unique: true`.
- [ ] `update_pattern` matches the Phase 0 profile (drives Phase 3 load-mode legality).
- [ ] A drift policy is defined (defaults accepted, or `drift-policy.json` committed) — every change class maps to safe/quarantine/breaking.
- [ ] `on_unknown_field` is set (default `quarantine`).
- [ ] A quarantine table schema is defined (raw payload preserved, re-drivable).
- [ ] `schema_diff.py --baseline <contract> --current-from <profile>` exits `0` against the current source (baseline established, no open drift).
- [ ] Drift check is wired into the DAG/CI as a **blocking** gate on exit code (`3`→halt, `2`→quarantine).
- [ ] Ledger `gate_evidence` for P2 records: contract path, contract_version, drift-report verdict summary, any policy overrides.

---

## 7. Worked example — source adds a column AND changes a type

**Scenario.** The Stripe `customers` source changes between runs:
1. Adds a new field `tax_id` (string, **required** upstream).
2. Changes `balance` from `integer` (cents) to `string` (e.g. `"1250"`).

### 7.1 Baseline (committed contract, abridged)

```yaml
fields:
  - { name: id,      type: string,  nullable: false }
  - { name: email,   type: string,  nullable: true  }
  - { name: balance, type: integer, nullable: false }
```

### 7.2 Current schema (from `profile_source.py`)

```json
{
  "fields": [
    {"name": "id",      "type": "string",  "nullable": false},
    {"name": "email",   "type": "string",  "nullable": true},
    {"name": "balance", "type": "string",  "nullable": false},
    {"name": "tax_id",  "type": "string",  "nullable": false}
  ]
}
```

### 7.3 `schema_diff.py` verdict (`drift-report.json`)

```json
{
  "source": "stripe.customers",
  "baseline_version": 3,
  "changes": [
    {
      "field": "balance",
      "change": "type_changed",
      "from": "integer", "to": "string",
      "verdict": "breaking",
      "reason": "incompatible type change (integer→string); downstream numeric casts and aggregations break"
    },
    {
      "field": "tax_id",
      "change": "added_required",
      "verdict": "quarantine",
      "reason": "new required (non-null) column; existing rows have no value"
    }
  ],
  "overall_verdict": "breaking",
  "exit_code": 3
}
```

`exit_code: 3` → the highest-severity verdict wins (`breaking` > `quarantine` >
`safe`). The pipeline **HALTS**; on-call is paged.

### 7.4 Policy response (what the skill does next)

1. **Do not load.** The batch is held; the target table is untouched. No silent
   coercion of `"1250"` into a number, no NULL-filled `tax_id`.
2. **Page on-call** (breaking class).
3. **Human triage** — two decisions:
   - `balance` int→string: is this a real source change or a source bug?
     - If a **bug** at the source → reject; do not absorb it. Open an upstream
       ticket; keep the contract at v3; quarantine nothing.
     - If a **real, permanent** change → bump contract to v4, add
       `coerce: string_to_decimal` (or keep integer via `cents_keep_integer` if
       the string is whole cents), re-baseline, then resume.
   - `tax_id` new required: bump contract to v4 adding `tax_id` (likely
     `nullable: true` for historical rows since they predate it, OR required
     with a documented default). Set its `pii: true` (tax ids are PII).
4. **Re-run** `schema_diff.py` against contract v4 → expect exit `0` (the
   accepted changes are now part of the baseline).
5. **Backfill `tax_id`** for historical rows if required — delegate the
   reprocessing to the Phase 6 plan (`07-backfill-and-reprocessing.md`).
6. **Update the ledger:** P2 `gate_evidence` records "contract bumped v3→v4
   (balance coerce added, tax_id added pii); drift-report exit 0 post-bump."

> **Anti-pattern this prevents.** Without the gate, the loader would have
> attempted to insert `"1250"` into an integer column. Depending on the
> warehouse it would either error mid-batch (partial load, no idempotency) or
> silently coerce/NULL it — and `tax_id`'s missing values would either fail a
> not_null constraint or silently become NULL. Either way, the dashboard breaks
> overnight and nobody knows why. The contract + `schema_diff.py` turns a
> 3am incident into a daytime contract-review ticket.

---

## 8. Anti-patterns (reject these on sight)

| Anti-pattern | Why it's wrong | Do instead |
|---|---|---|
| "Just `SELECT *` and load whatever comes" | No contract = drift is invisible until downstream breaks | Define a contract; pin the field set |
| Auto-coercing a breaking type change to "keep things flowing" | Silent data corruption (dollars/cents, truncation, parse-to-NULL) | Halt on `breaking`; require human contract bump |
| Treating a rename as drop+add | Loses the field mapping silently; revenue/joins break | Rename heuristic → classify `breaking`, confirm mapping |
| Storing money as `float` | Rounding errors break reconciliation | `integer` (smallest unit) or `decimal(p,s)` |
| Naive local timestamps | DST/region collisions corrupt windowing | Normalize to UTC; keep source offset separately |
| Dropping nonconforming rows silently | Undetected data loss; no recovery path | Quarantine (structured) or dead-letter (unparseable) |
| Quarantining a bad **natural key** and continuing | Breaks idempotency; can't dedup/merge | Hard-fail the batch on key violations |
| Contract drifts in code but baseline never re-committed | Gate compares against a stale baseline; real drift hidden | Re-baseline + bump `contract_version` on every accepted change |
| Running `schema_diff.py` only in CI, never against live source | Upstream drift with no code change slips through | Schedule the drift gate against the live source too |

---

## 9. Hand-off to the next phases

- **Phase 3 (Idempotency & load semantics):** the contract's `natural_key` and
  `update_pattern` are the inputs to load-mode legality. A contract with
  `update_pattern: updatable` makes append-only load **illegal** (golden rule #1).
  → `04-idempotency-and-load-semantics.md`.
- **Phase 4 (Data-quality gates):** every `constraints` block (unique, min/max,
  regex, accepted_values) and every `nullable: false` becomes a generated DQ
  check in the `dq_checks.py` suite. The contract is the source of the DQ suite.
  → `05-data-quality-gates-and-deadletter.md`.
- **Phase 7 (Observability):** add a **drift alert** — fire whenever
  `schema_diff.py` exits non-zero in production, with the offending field(s) in
  the alert payload. → `08-observability-freshness-lineage-alerting.md`.
- **Late/out-of-order timestamps:** the timezone-normalization and event-time
  rules here are prerequisites for correct windowing.
  → `09-late-and-out-of-order-events.md`.
