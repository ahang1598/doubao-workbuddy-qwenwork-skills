# 11 — Production-Readiness Audit (Phase 8)

> Loaded when you reach **Phase 8**, the final sign-off. This is the marquee phase: the entire skill exists so that this audit can say "defensibly reliable" and mean it. SKILL.md holds the terse P8 gate; **this file holds the failure-mode coverage matrix, the SLA-verification protocol, the cost review, the severity rubric, and the sign-off contract.**

The Phase 8 question is narrow and brutal: *for every way this pipeline can fail silently, is there a named artifact that catches it, or a signed acceptance that we are choosing to live with the risk?* No third answer is allowed. A row that is neither **Covered** (with an artifact) nor **Accepted-Risk** (with an owner + signature) blocks `P8=PASS`.

P8 does not produce new pipeline machinery. It *audits* the artifacts produced by P0–P7 and emits one durable file — `failure-mode-matrix.md` — plus a severity-ranked gap list and exactly **one** recommended next action.

---

## 1. Entry / exit contract

```
PHASE 8 — PRODUCTION-READINESS AUDIT
  ENTRY: [ ] P7 = PASS  (all of P0..P7 PASS in .pipeline-ledger.json)
  EXIT (all true):
    [ ] every failure-mode row is Covered (artifact named) OR Accepted-Risk (owner + signed)
    [ ] every declared SLA is verified against the design WITH evidence
    [ ] cost reviewed (per-run + monthly estimate + caps confirmed)
    [ ] output is a severity-ranked gap list + EXACTLY ONE recommended next action
  EVIDENCE: failure-mode matrix with 0 uncovered/unsigned rows; SLA-verification table
  ARTIFACT: failure-mode-matrix.md  ->  P8 = PASS  =>  DEFENSIBLY RELIABLE
```

Determinism for P8 comes from a **structural check**, not a script: the matrix must contain zero rows whose status is `UNCOVERED`. You record the matrix verdict verbatim as `gate_evidence`. The check is mechanical — count uncovered rows; if `> 0`, `P8=FAIL`.

**Refuse to run P8 out of order.** If any of P0–P7 is not `PASS`, return to the lowest non-PASS phase. An audit of an unfinished pipeline is theater.

---

## 2. The failure-mode coverage matrix (the marquee artifact)

This is the single most defensible artifact the skill produces. Competitors *describe* idempotency, drift, and backfill; this matrix *enumerates every silent-failure class and binds each to the artifact that closes it*. If a class has no artifact and no signed acceptance, the pipeline is not done.

### 2.1 Column contract

| Column | Meaning | Allowed values |
|---|---|---|
| `Failure class` | the silent-failure category | from the canonical catalog in §2.2 |
| `Status` | coverage state | `COVERED` \| `ACCEPTED-RISK` \| `UNCOVERED` |
| `Covering artifact` | the durable file/config that catches this class | a real path (e.g. `contracts/customers.yml`, `dq-suite.json`) or `—` if accepted/uncovered |
| `Detection mechanism` | how the failure is *caught at runtime* (not just designed away) | a check/alert name + the script or tool that runs it |
| `Residual risk` | what still slips through after the artifact | one sentence; `none material` is allowed but must be argued |
| `Severity if it fires` | blast radius if this class fails in prod | `P0` \| `P1` \| `P2` (rubric in §4) |
| `Owner` | accountable human/team | a name/role; required for `ACCEPTED-RISK` |
| `Signed` | acceptance sign-off | `—` for COVERED; `<owner>@<date>` for ACCEPTED-RISK |

Rule: `UNCOVERED` rows are illegal at `P8=PASS`. They exist only as an intermediate audit state to make a gap visible before it is resolved.

### 2.2 Canonical failure-mode catalog (the rows — never delete one)

These nine classes are the seeded `failure_modes` in the ledger. Every pipeline carries all nine; a class that genuinely cannot occur for this pipeline is still listed and marked `ACCEPTED-RISK` with the reason "not applicable: <why>" — you do not drop the row, because "we didn't think it applied" is itself a 3am failure.

| # | Failure class | What it looks like at 3am | The phase/artifact that should cover it |
|---|---|---|---|
| 1 | **Schema drift** | upstream renames/retypes a field; downstream tables/dashboards break overnight | P2 — `contracts/*.yml` + `schema_diff.py` blocking gate |
| 2 | **Duplicate rows** | non-idempotent append re-runs and doubles a fact table | P3 — idempotency key + MERGE; `dq_checks.py` `idempotency_rerun` + `unique` gate |
| 3 | **Bad-data poisoning** | nulls/out-of-range/orphan FKs flow downstream and corrupt metrics | P4 — `dq-suite.json` blocking checks + quarantine/DLQ |
| 4 | **Stale data** | a job silently stops; consumers read hours-old data and don't know | P7 — `freshness_probe.py` + freshness alert on baseline |
| 5 | **Late / out-of-order events** | an event for a closed window arrives late; window totals are wrong | P1/P9 policy — watermark + allowed-lateness + reconciliation (`09-...md`) |
| 6 | **Unsafe backfill** | a manual DELETE+INSERT corrupts history / double-counts | P6 — windowed MERGE / partition-replace; re-run proof |
| 7 | **DAG dependency error** | publish runs before its DQ gate; transform reads a half-loaded table | P5 — acyclic DAG with true-dependency edges; gate-before-publish |
| 8 | **Rate-limit / extract failure** | a 429 quietly truncates a page; rows go missing with no error | P1 — pagination completeness + 429 backoff + missing-page detection |
| 9 | **Cost blowout** | a runaway full-scan / unbounded backfill burns the warehouse budget | P5/P6 — warehouse-size gating, concurrency caps, bounded/chunked backfill |

> Add pipeline-specific rows when warranted (e.g. **PII leakage** if the source carries personal data, **timezone/clock skew** for cross-region sources, **deletes-not-propagated** for a watermark strategy on a deletable source). Never *remove* a canonical row.

### 2.3 Filled template (copy this into `failure-mode-matrix.md`)

This is the matrix for the canonical Stripe `customers` → Snowflake run (the same pipeline used in `00-governance`). It shows what "all rows resolved" looks like — eight `COVERED`, one `ACCEPTED-RISK`, zero `UNCOVERED`.

```markdown
# Failure-Mode Coverage Matrix — stripe_customers_to_snowflake
Audited: 2026-06-23  ·  Ledger: P0–P8  ·  Verdict: DEFENSIBLY RELIABLE

| # | Failure class | Status | Covering artifact | Detection mechanism | Residual risk | Sev | Owner | Signed |
|---|---|---|---|---|---|---|---|---|
| 1 | Schema drift | COVERED | contracts/customers.yml + customers.baseline.json | schema_diff.py in CI; exit 3 on breaking blocks deploy; quarantine on new-required | unannounced semantic change to an existing field's *meaning* (type unchanged) is invisible | P1 | data-eng | — |
| 2 | Duplicate rows | COVERED | load-spec.md (MERGE on id) | dq_checks.py idempotency_rerun (delta_rows==0) + unique(id) blocking gate | none material — MERGE is idempotent by key | P1 | data-eng | — |
| 3 | Bad-data poisoning | COVERED | dq-suite.json + dim_customer_quarantine | dq_checks.py: not_null(id), unique(id), accepted_values(email)->warn, row_count_anomaly | malformed `metadata` JSON only warns, not blocks | P2 | data-eng | — |
| 4 | Stale data | COVERED | monitoring.json | freshness_probe.py max_staleness=15m; alert on 7-day baseline | alert delivery channel outage (Slack down) not redundant | P0 | on-call | — |
| 5 | Late / out-of-order | COVERED | extraction-plan.md (accept-and-correct) | watermark on `updated` with OVERLAP margin; daily reconciliation pass | events updated >24h after last sync need a manual catch-up window | P2 | data-eng | — |
| 6 | Unsafe backfill | COVERED | backfill-plan.md | windowed MERGE chunked weekly; re-run-window-identical-counts proof | operator runs ad-hoc SQL outside the plan (process, not technical) | P1 | data-eng | — |
| 7 | DAG dependency error | COVERED | dag-spec.json | topo-sort acyclic; publish_dim_customer has upstream dq_gate edge | none material — gate edge is structural | P1 | data-eng | — |
| 8 | Rate-limit / extract failure | COVERED | extraction-plan.md | cursor pagination to exhaustion + 429 exp-backoff; page-count vs expected check | Stripe-side multi-hour outage delays freshness (caught by #4) | P1 | data-eng | — |
| 9 | Cost blowout | COVERED | dag-spec.json | XS warehouse gating; pool stripe_api max 2; backfill chunked + bounded | a manual unbounded backfill bypasses the chunker (process) | P2 | data-eng | — |
| 10 | Column-level lineage gap | ACCEPTED-RISK | — | table-level lineage only (stripe.customers -> dim_customer -> exec_dashboard) | a column rename's downstream blast radius is estimated, not computed | P2 | analytics-lead | analytics-lead@2026-06-23 |
```

Note row 10: a *known* limitation, not hidden. It is signed by an accountable owner with a date. That is the only legal way past the gate other than full coverage.

---

## 3. SLA verification protocol

A declared SLA (set in P0) is a promise. P8 verifies the *design actually keeps the promise* — with arithmetic, not optimism. Pull each SLA from `.pipeline-ledger.json → slas[]` and run it through this table.

### 3.1 SLA-verification table (template)

| Target | SLA dimension | Declared | Design value | Evidence | Verdict |
|---|---|---|---|---|---|
| `dim_customer` | freshness (max staleness) | 15m | poll 15m + load ≤10m worst case = end-to-end ≤25m… | freshness_probe baseline p95 lag = 9m | **FAIL** (see note) |
| `dim_customer` | completeness | 99.9% | unique(id) + row_count_anomaly + page-completeness | dq-report.json: 0 missing pages over 7d | PASS |
| `dim_customer` | max latency (extract→publish) | 10m | observed p95 extract→publish = 7m | monitoring.json latency metric | PASS |
| `dim_customer` | availability | 99.5% runs succeed | retries 3× + poison cap | last-30d run success = 99.7% | PASS |

> The freshness row above is **deliberately** a worked FAIL: a 15-min poll cadence means a record changed *just after* a poll waits ~15m before extraction even starts, so worst-case staleness is `poll_interval + load_time ≈ 25m`, which violates a 15m freshness SLA. The p95 *observed* lag (9m) hides this because the worst case is rare. **Verify against worst case, not the happy-path percentile.** The fix is to drop the poll interval to ~5m (so `5m + 10m ≤ 15m`) or renegotiate the SLA to 25m. This is exactly the kind of silent gap P8 exists to surface.

### 3.2 Verification rules

1. **Freshness** is verified against `poll_interval + max_load_time` (worst case), not the median observed lag. Event-driven/CDC pipelines verify against `event→commit→consume` latency.
2. **Completeness** requires a *counting* mechanism, not an assertion: page-completeness check (extract), `row_count_anomaly` vs baseline (load), and a periodic source-vs-sink reconciliation count. "We don't see errors" is not completeness evidence.
3. **Latency** is verified against the p95/p99 of the measured `extract→publish` metric, with headroom; a p95 equal to the SLA is a FAIL (no margin for a slow day).
4. **Availability** is verified against actual run-success rate over a representative window plus the retry/poison-cap design (a job that retries forever is "available" but unbounded — cap it).
5. Any SLA verified only by "the design should…" with **no runtime evidence** is recorded as `UNVERIFIED` and blocks `P8=PASS` exactly like an `UNCOVERED` matrix row.

---

## 4. Severity rubric (P0 / P1 / P2)

Every matrix row and every gap is ranked by *blast radius if it fires in production*, not by how likely it is. Likelihood informs the next-action ordering; severity sets the ceiling.

| Severity | Definition | Examples | Required posture |
|---|---|---|---|
| **P0** | silent corruption of trusted data, OR consumers reading wrong/stale data without knowing | undetected duplicate rows in a finance fact table; stale dashboard with no freshness alert; bad-data poisoning with no DQ gate | MUST be `COVERED`. A P0 may **never** be `ACCEPTED-RISK`. If you cannot cover it, the pipeline is not production-ready — full stop. |
| **P1** | a failure that breaks the pipeline *loudly* (job fails, alert fires) or degrades reliability, but does not silently corrupt data | DAG dependency error caught by a failing run; rate-limit truncation caught by page-completeness; recoverable backfill error | SHOULD be `COVERED`. `ACCEPTED-RISK` allowed only with a signed owner and a mitigation/runbook entry. |
| **P2** | limited blast radius, slow-moving, or process-not-technical risk | column-level lineage gap; a `warn`-level DQ check; an operator-bypass process risk | `COVERED` or `ACCEPTED-RISK` both fine; document and move on. |

**Hard rule:** a `P0` row that is `ACCEPTED-RISK` is a contradiction — escalate the severity decision or cover the row. The audit fails before it signs off a knowingly-corruptible P0.

---

## 5. Cost review checklist

Cost blowout (failure class #9) is audited here with numbers, not vibes. Produce a small cost estimate and confirm the caps that bound it.

```
COST REVIEW
  PER-RUN
    [ ] compute unit + size declared (e.g. Snowflake XS, BigQuery on-demand bytes, Spark executors)
    [ ] estimated bytes scanned / slot-seconds / DBU per run
    [ ] estimated per-run cost  =  unit_price * resource_per_run
  CADENCE
    [ ] runs/day (from schedule)  ->  monthly run count
    [ ] estimated monthly steady-state cost  =  per_run_cost * runs_per_month
  BACKFILL
    [ ] backfill is bounded + chunked (cannot full-scan history unbounded)
    [ ] one-time backfill cost estimated and approved separately
  CAPS (must all be confirmed present)
    [ ] warehouse-size / slot / executor cap set
    [ ] concurrency cap set (pools / max-active-runs)
    [ ] auto-suspend / idle-timeout on the warehouse
    [ ] a runaway-cost alert (cost or bytes-scanned anomaly vs baseline)
  VERDICT: monthly estimate within budget AND every cap confirmed  ->  cost review PASS
```

Worked numbers for the canonical run: XS warehouse (~1 credit/hr), each incremental run ≈ 30s active → ~96 runs/day → ~0.8 credit/day steady-state; auto-suspend at 60s idle prevents idle burn; one-time 18-month backfill chunked weekly (≈78 chunks) estimated separately and approved. Cost review **PASS**: bounded, capped, alerted.

---

## 6. The audit procedure (run this top to bottom)

```
1. LOAD STATE
   - read .pipeline-ledger.json; assert P0..P7 all PASS (else stop, return to lowest non-PASS)
   - load failure_modes[] and slas[]

2. BUILD THE MATRIX
   - for each canonical failure class (and any pipeline-specific additions):
       * find the artifact from P0..P7 that covers it; name it + its detection mechanism
       * if no artifact: mark UNCOVERED and add to the gap list
       * if covered-by-acceptance: require owner + signature -> ACCEPTED-RISK
       * assign severity per §4
       * write residual risk in one sentence

3. VERIFY SLAs
   - for each sla: compute design value (worst case), gather runtime evidence, set verdict
   - any UNVERIFIED or FAIL -> add to gap list

4. COST REVIEW (§5)
   - per-run + monthly estimate; confirm all caps; set verdict

5. RESOLVE OR SIGN
   - for each UNCOVERED row and each SLA FAIL/UNVERIFIED:
       * COVER it (build/fix the artifact, loop back to the owning phase, re-prove its gate), OR
       * if P1/P2 only: convert to ACCEPTED-RISK with an owner + signature
       * P0 must be covered; never sign a P0

6. RANK + ONE NEXT ACTION
   - severity-rank the gap list (P0 first)
   - emit EXACTLY ONE recommended next action (the highest-severity, highest-leverage gap)

7. SIGN OFF
   - if 0 UNCOVERED rows AND 0 UNVERIFIED/FAIL SLAs AND cost PASS:
       write failure-mode-matrix.md; record matrix verdict as gate_evidence; set P8=PASS
   - else: P8=FAIL; report the gap list + the one next action; do NOT sign
```

---

## 7. The single recommended next action

P8 must end with **exactly one** next action, not a backlog. A 12-item gap list is noise; the value is telling the owner *what to do next*. Selection rule:

1. The highest-severity open gap wins (any open `P0` is automatically the next action).
2. Among equal severity, pick the highest-leverage gap — the one whose fix closes the most residual risk or unblocks the most downstream.
3. State it as an imperative tied to an artifact and a phase: *"Reduce the poll interval to 5m and re-verify the freshness SLA (loops back to P1/P7) — current design has 25m worst-case staleness against a 15m SLA (P0)."*

Everything else goes in the ranked gap list with its severity, but only one becomes "do this next." If there are zero open gaps, the next action is "none — pipeline is defensibly reliable; schedule the next audit on next contract/source change."

---

## 8. Worked example — an audit that finds an uncovered "unsafe backfill" row

Scenario: a team built a Postgres→BigQuery `app_events` pipeline and reached P7 PASS. You run P8.

**Step 2 — build the matrix.** Eight classes map cleanly to artifacts. But failure class #6, *unsafe backfill*, has no `backfill-plan.md` — P6 was marked PASS on the strength of "we'll backfill manually when needed." The proving script (`dq_checks.py idempotency_rerun` over a window) was never run. The matrix row is:

```markdown
| 6 | Unsafe backfill | UNCOVERED | — | none | manual DELETE+INSERT would double-count partitioned daily totals | P0 | — | — |
```

This is severity **P0**: `app_events` feeds revenue dashboards; a corrupting backfill silently changes trusted numbers. P0 may never be `ACCEPTED-RISK`.

**Step 3 — SLAs.** Freshness and completeness verify fine. No new gap.

**Step 4 — cost.** Caps present; backfill cost *not* estimated (because there is no backfill plan) → noted in the gap list, but secondary to the P0.

**Step 5 — resolve.** You cannot sign a P0. Worse, this reveals **P6 was wrongly marked PASS** — its gate evidence was a vibe ("we'll do it manually"), violating the determinism contract. Per `00-governance` §7, revert P6 to `PENDING`, return to Phase 6, and:
- design a window-parameterized, chunked, idempotent backfill (MERGE-by-window or partition-replace, never DELETE+INSERT — `07-backfill-and-reprocessing.md`),
- prove it: re-run one window → identical row counts (`dq_checks.py idempotency_rerun` exit 0),
- record the real evidence; flip P6 to PASS on evidence.

Then re-run P8. The matrix row becomes:

```markdown
| 6 | Unsafe backfill | COVERED | backfill-plan.md | dq_checks.py idempotency_rerun over a window (identical counts); partition-replace by event_date | operator ad-hoc SQL outside the plan (process risk, runbook entry added) | P0->mitigated | data-eng | — |
```

**Step 6 — one next action (first audit pass).**

> "Return to Phase 6: design and prove an idempotent, windowed backfill for `app_events` (partition-replace by `event_date`), since the current 'manual' approach is an uncovered P0 (history corruption on revenue tables). Do not sign P8 until `dq_checks.py idempotency_rerun` over a window passes."

**Step 7 — sign-off.** Only after P6 is genuinely PASS and the matrix shows 0 `UNCOVERED` rows does `P8=PASS`. The audit's value here was concrete: it caught a wrongly-green P6 gate and a P0 corruption path *before* a 3am backfill destroyed trusted numbers.

### Ledger evidence for this P8

```json
{
  "id": "P8",
  "name": "Production-Readiness Audit",
  "status": "PASS",
  "gate_hardness": "normal",
  "gate_evidence": {
    "check": "failure-mode-matrix",
    "summary": "10 rows: 9 COVERED, 1 ACCEPTED-RISK (col-level lineage), 0 UNCOVERED; SLAs all PASS; cost PASS. First pass found unsafe-backfill UNCOVERED (P0) -> P6 reverted, fixed, re-proven.",
    "uncovered_rows": 0,
    "unverified_slas": 0,
    "cost_review": "PASS",
    "artifact": "failure-mode-matrix.md"
  },
  "artifact_path": "failure-mode-matrix.md",
  "checked_by": "structural-check",
  "checked_at": "2026-06-23T11:05:00Z"
}
```

---

## 9. Final sign-off gate — the criteria for "defensibly reliable"

`P8=PASS` is allowed **iff all** of the following hold. This is the literal sign-off contract.

```
SIGN-OFF GATE
  [ ] P0..P7 are all PASS in .pipeline-ledger.json (no out-of-order entry)
  [ ] the failure-mode matrix contains every canonical class (+ any pipeline-specific rows)
  [ ] 0 rows have Status = UNCOVERED
  [ ] 0 rows are Status = ACCEPTED-RISK without an Owner AND a Signed entry
  [ ] 0 P0-severity rows are ACCEPTED-RISK (P0 must be COVERED)
  [ ] every declared SLA has Verdict = PASS (0 FAIL, 0 UNVERIFIED)
  [ ] cost review = PASS (monthly estimate within budget; all caps confirmed)
  [ ] a severity-ranked gap list exists (may be empty)
  [ ] exactly ONE recommended next action is stated (or "none — defensibly reliable")
  [ ] failure-mode-matrix.md written; matrix verdict recorded as gate_evidence
  => P8 = PASS  ::  PIPELINE IS DEFENSIBLY RELIABLE
```

If any box is unchecked, `P8=FAIL`: report the failing criteria and the single next action, and **do not sign**. "Defensibly reliable" is a claim you must be able to defend row-by-row to an on-call engineer at 3am — which is the only audience that matters.

---

## 10. Anti-patterns specific to the audit (reject these)

| Anti-pattern | Why it is forbidden | Correct move |
|---|---|---|
| Dropping a canonical failure-mode row because "it doesn't apply" | "We didn't think it applied" is itself a silent failure; the row must be visible | Keep the row; mark `ACCEPTED-RISK` with reason "not applicable: <why>" + owner |
| Signing a P0 as `ACCEPTED-RISK` | P0 = silent corruption of trusted data; accepting it is accepting the exact failure this skill prevents | Cover it (loop back to the owning phase) or escalate the severity decision |
| Verifying freshness against the median/p95 observed lag | Hides the worst-case `poll_interval + load_time`; the SLA breaks on a slow day | Verify against worst case; require headroom |
| Marking an SLA PASS with no runtime evidence | "The design should meet it" is not verification | Gather a measured metric or a counting check; else `UNVERIFIED` (blocks PASS) |
| Emitting a 10-item to-do list instead of one next action | The owner can't act on noise; leverage is lost | Severity-rank; surface exactly one next action |
| Marking P8 PASS while a lower phase's evidence was a vibe | A wrongly-green upstream gate makes the whole audit a lie | Audit the *evidence*; revert any vibe-passed phase to PENDING and re-prove |
| Treating P8 as a one-time event | Contracts, sources, and volumes change; coverage decays | Re-run P8 on every contract/source change; the matrix is a living artifact |

**Bottom line:** Phase 8 turns "looks fine" into a row-by-row, signed, cost-bounded, SLA-verified claim. The failure-mode coverage matrix — with zero uncovered rows and every accepted risk signed — is the artifact that lets you say *defensibly reliable* and back it up. Until that matrix is clean, the pipeline is `PENDING`, not done.
