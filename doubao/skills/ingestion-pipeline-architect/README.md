<a name="top"></a>

<div align="center">

<img src="assets/banner.svg" alt="Ingestion Pipeline Architect — a Claude Code skill: design resilient source-to-warehouse data pipelines, enforced as deterministic phase gates" width="100%" />

<br/><br/>

<!-- Project badges -->
[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-0EA5A4?style=for-the-badge&logo=anthropic&logoColor=white)](https://docs.claude.com/en/docs/claude-code/skills)
[![License MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-DB2777?style=for-the-badge&logo=git&logoColor=white)](#-contributing)
[![Domain](https://img.shields.io/badge/Data%20Engineering-ETL%20%2F%20ELT%20%2F%20CDC-0E7490?style=for-the-badge&logo=apacheairflow&logoColor=white)](#-purpose)

<!-- GitHub social badges (populate once published) -->
[![GitHub Repo stars](https://img.shields.io/github/stars/satishTheLegend/ingestion-pipeline-architect?style=flat-square&logo=github&color=FFC83D)](https://github.com/satishTheLegend/ingestion-pipeline-architect/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/satishTheLegend/ingestion-pipeline-architect?style=flat-square&logo=github&color=238636)](https://github.com/satishTheLegend/ingestion-pipeline-architect/network/members)
[![GitHub issues](https://img.shields.io/github/issues/satishTheLegend/ingestion-pipeline-architect?style=flat-square&logo=github)](https://github.com/satishTheLegend/ingestion-pipeline-architect/issues)
[![GitHub last commit](https://img.shields.io/github/last-commit/satishTheLegend/ingestion-pipeline-architect?style=flat-square&logo=github)](https://github.com/satishTheLegend/ingestion-pipeline-architect/commits)

<br/>

<!-- Action buttons -->
[![Star this repo](https://img.shields.io/badge/⭐%20Star%20this%20repo-FFC83D?style=for-the-badge&logo=github&logoColor=181717)](https://github.com/satishTheLegend/ingestion-pipeline-architect/stargazers)
[![Fork](https://img.shields.io/badge/🍴%20Fork-30A14E?style=for-the-badge&logo=github&logoColor=white)](https://github.com/satishTheLegend/ingestion-pipeline-architect/fork)
[![Report a bug](https://img.shields.io/badge/🐛%20Report%20a%20bug-D73A49?style=for-the-badge&logo=github&logoColor=white)](https://github.com/satishTheLegend/ingestion-pipeline-architect/issues/new)

<br/>

**📦 [Installation](#-installation) · 💡 [Usage](#-usage-examples) · 🚀 [How it works](#-how-it-works) · 🗂️ [Structure](#️-skill-structure) · 🤝 [Contributing](#-contributing)**

</div>

---

> ❝ Stop debugging pipelines at 3am. A phase-gated orchestrator that hard-blocks the classic silent failures — schema drift, duplicate loads, bad-data poisoning, unsafe backfills — and ships a real DAG + DQ suite + monitoring + runbook. ❞

> 💜 **If this skill saves you a 3am page, please [give it a ⭐](https://github.com/satishTheLegend/ingestion-pipeline-architect/stargazers) — it helps other data engineers find it!**

## 🎯 Purpose

Data pipelines fail silently and expensively. Schema drift breaks downstream tables overnight. Non-idempotent loads quietly create duplicate rows. With no data-quality gates, bad data poisons every dashboard. Backfills get run by hand and corrupt history. Late and out-of-order events are mishandled. And when something breaks at 3am, there's no lineage or freshness monitoring to find the cause.

Building this right isn't one decision — it's a sequence of **interdependent** ones: extraction strategy, CDC vs batch, schema contracts, idempotency keys, partitioning, DQ checks, the orchestration DAG, lineage, alerting. Existing skills and agents (etl-specialist, dbt-model-generator, data-engineer personas) *describe* these concerns and *generate* transform code — but nobody owns the end-to-end resilience and refuses to let a pipeline ship with a known silent-failure class still open.

**Ingestion Pipeline Architect** is that owner. It runs as a **principal data-reliability engineer** that:

1. 🚦 **Enforces reliability as deterministic, script-checked phase gates** — not advice. You cannot enter Phase N+1 until Phase N's exit gate is `PASS` in an append-only ledger.
2. 🧾 **Emits durable artifacts the team keeps** — source profiles, schema contracts, a DQ suite, a tool-agnostic DAG spec, a backfill plan, monitoring config, a runbook, and a failure-mode coverage matrix.
3. 🧩 **Composes, doesn't duplicate** — delegates transform authoring to generators (dbt, etl) and verifies their output against the gates instead of re-emitting SQL.

It is **tool-agnostic** across Airflow / Dagster / Prefect / dbt / Spark / Flink and Snowflake / BigQuery / Postgres, dropping into a specific stack only via its tool matrix.

## ✨ What it does

A phase-gated lifecycle, each phase with a deterministic exit gate recorded in the ledger:

| Phase | What it locks down |
|---|---|
| **0 — Source & sink profiling** | Catalog every source (API / DB / file / stream), volume, update pattern, key candidates, target warehouse, and declared SLAs (freshness + completeness + latency). Gate: **no source missing an SLA.** |
| **1 — Extraction strategy** | Full vs incremental vs CDC vs streaming, with a **written justification tied to profile + SLA**, plus pagination/rate-limit, watermark, and late-event policy. |
| **2 — Schema contracts & drift** | Freeze a contract per source; classify drift as safe / breaking / quarantine; establish a baseline `schema_diff` runs clean against. |
| **3 — Idempotency & load semantics** | Idempotency key + load mode per table. **Golden rule: append-only is rejected for any updatable/deletable source** — the duplicate-row bug, caught at the gate. |
| **4 — Data-quality gates** | Null / uniqueness / referential / range / row-count-anomaly checks as **blocking** gates with quarantine + dead-letter. **No transform/publish without an upstream DQ gate.** |
| **5 — Orchestration & dependencies** | An acyclic DAG where every edge is a true data dependency, with retries/backoff, sensors, and concurrency/cost caps. |
| **6 — Backfill & reprocessing** | A parameterized, idempotent, bounded backfill with a downstream-recompute and late-correction story — proven re-runnable. |
| **7 — Observability & lineage** | Freshness/volume/latency/DQ metrics, lineage map (source→table→consumer), **alerts against rolling baselines (not static thresholds)**, and a runbook per failure class. |
| **8 — Production-readiness audit** | Complete the **failure-mode coverage matrix**, verify SLAs, review cost, and produce a severity-ranked gap list with a single recommended next action. |

Backing the gates are **scripts that produce the machine evidence** for every `PASS`: `profile_source.py`, `schema_diff.py`, `dq_checks.py` (incl. an `idempotency_rerun` proof), `freshness_probe.py`, and `ledger.py` (which refuses to mark a phase `PASS` without evidence).

## 📋 Metadata

| Field | Value |
|---|---|
| **Skill name** | `ingestion-pipeline-architect` |
| **Suggested command** | `/ingestion-pipeline-architect` |
| **Type** | Ingestion lifecycle governance + enforcement orchestrator |
| **Domain** | Data engineering — ETL / ELT / CDC, ingestion to warehouse/lakehouse |
| **Operating mode** | Self-initializing, phase-gated, ledger-backed |
| **Tooling** | Tool-agnostic (Airflow / Dagster / Prefect / dbt / Spark / Flink · Snowflake / BigQuery / Postgres) |
| **Format** | `SKILL.md` + 12 reference files + 5 scripts + evals |
| **License** | MIT |

## 📦 Installation

Claude Code loads skills from `~/.claude/skills/` (personal) or `<project>/.claude/skills/` (project-scoped). Clone the whole folder so `references/` and `scripts/` travel with `SKILL.md`.

### Option A — Personal skill (recommended)

```bash
git clone https://github.com/satishTheLegend/ingestion-pipeline-architect.git \
  ~/.claude/skills/ingestion-pipeline-architect
```

### Option B — Project skill

```bash
# from your project root
git clone https://github.com/satishTheLegend/ingestion-pipeline-architect.git \
  .claude/skills/ingestion-pipeline-architect
```

### Option C — Git submodule

```bash
git submodule add https://github.com/satishTheLegend/ingestion-pipeline-architect.git \
  .claude/skills/ingestion-pipeline-architect
```

Restart Claude Code (or start a new session) to discover the skill. ✅ The bundled scripts read connection details from env/args you supply, **never embed credentials**, and degrade to file/CSV/JSON inputs so they run with zero infra:

```bash
python3 ~/.claude/skills/ingestion-pipeline-architect/scripts/profile_source.py --help
python3 ~/.claude/skills/ingestion-pipeline-architect/scripts/dq_checks.py --help
```

## 🚀 How it works

Claude Code reads the `description` in `SKILL.md` and **auto-activates** Ingestion Pipeline Architect — proactively, without you asking for "governance" — whenever you:

- 🏗️ "design / architect a data pipeline / ETL / ELT / ingestion from X into a warehouse"
- 🔥 "my pipeline broke from schema drift / duplicate rows / bad data / stale data"
- 📊 "set up data-quality checks / lineage / freshness monitoring / alerting"
- 🔁 "how do I handle CDC / incremental loads / backfills safely?"
- 🛠️ "make my Airflow / dbt / Spark pipeline reliable"
- ➡️ even just "ingest X into Y" — the bare ask is treated as a mandate to govern

It then drives the **dependency-ordered, phase-gated lifecycle** above. Each phase runs *Purpose → Inputs → Activity → deterministic Exit Gate → Artifact → Ledger row*, and `SKILL.md` (the "constitution") routes to the matching `references/*.md` for the deep how-to and runs the `scripts/` for gate evidence. The `.pipeline-ledger.json` is the source of truth: **if it isn't in the ledger, it didn't happen**, and no phase goes `PASS` without machine evidence.

When the task is a pure in-warehouse transform on an already-reliable load, it composes instead — delegating transform code to a generator skill and offering a fast-path Phase 8 audit rather than reinventing the wheel.

## 💡 Usage examples

### Architect a new pipeline end-to-end

> "Ingest our Stripe customers and invoices into Snowflake reliably."

→ Phase 0 profiles both sources (updatable, with declared freshness/completeness SLAs); Phase 1 justifies **CDC over batch** because the sources are updatable with a tight freshness SLA; Phase 3 sets idempotency keys and a `MERGE` load (rejecting append-only); Phase 4 installs blocking DQ gates with quarantine + dead-letter; Phases 5–7 emit the DAG, backfill plan, and baseline-driven monitoring; Phase 8 hands you a signed-off failure-mode matrix. You keep `source-profile.json`, `contracts/*.yml`, `dq-suite.json`, `dag-spec.json`, `backfill-plan.md`, `monitoring.json`, and `runbook.md`.

### Diagnose a pipeline that broke overnight

> "My nightly load is creating duplicate rows and a dashboard column went null — what happened?"

→ Enters the lifecycle at the offending phase: runs `schema_diff.py` to classify the drift (safe / breaking / quarantine) and `dq_checks.py` `idempotency_rerun` to prove the duplicate-row bug came from an append-only load on an updatable source. Fixes the load semantics, installs the missing blocking DQ gate, and adds a runbook entry so it can't silently recur.

### Make an existing Airflow/dbt pipeline reliable

> "We have an Airflow + dbt pipeline that 'mostly works' — make it production-grade."

→ Runs the full audit and lifecycle, mapping concepts to your stack via the tool matrix: verifies the DAG is acyclic with retries/backoff and cost caps, ensures **no publish runs before its DQ gate**, wires freshness/lineage alerting against rolling baselines, and produces a severity-ranked gap list with one recommended next action.

## 🗂️ Skill structure

```text
ingestion-pipeline-architect/
├── SKILL.md                                              # the constitution: governance, phases, golden rules, ledger
├── references/
│   ├── 00-governance-and-phase-gates.md                 # ledger schema, gate lifecycle, compose-vs-build
│   ├── 01-source-sink-profiling-and-slas.md             # Phase 0
│   ├── 02-extraction-batch-incremental-cdc-streaming.md # Phase 1 decision table
│   ├── 03-schema-contracts-and-drift.md                 # Phase 2
│   ├── 04-idempotency-and-load-semantics.md             # Phase 3
│   ├── 05-data-quality-gates-and-deadletter.md          # Phase 4
│   ├── 06-orchestration-dag-patterns.md                 # Phase 5
│   ├── 07-backfill-and-reprocessing.md                  # Phase 6
│   ├── 08-observability-freshness-lineage-alerting.md   # Phase 7
│   ├── 09-late-and-out-of-order-events.md               # watermarks, allowed lateness
│   ├── 10-tool-matrix-airflow-dbt-spark-warehouses.md   # map concepts → tools; what to delegate
│   └── 11-production-readiness-audit.md                 # Phase 8 audit + sign-off
├── scripts/
│   ├── profile_source.py                                # samples a source → source-profile.json (P0 evidence)
│   ├── schema_diff.py                                   # classifies drift safe/breaking/quarantine (P2 evidence)
│   ├── dq_checks.py                                     # DQ assertions incl. idempotency_rerun (P3 + P4 evidence)
│   ├── freshness_probe.py                               # freshness/volume vs rolling baseline (P7 evidence)
│   └── ledger.py                                        # init/append/show ledger; no PASS without evidence
├── evals/                                               # behavior checks for the gates
├── README.md                                            # this file
├── LICENSE                                              # MIT
└── .gitignore
```

## 🤝 Contributing

Contributions are welcome! 🎉

1. 🍴 Fork the repository.
2. ✏️ Edit `SKILL.md` (governance/phases/golden rules) or the relevant `references/*.md` file. Keep the frontmatter `name`/`description` accurate — `description` drives auto-activation.
3. 🚦 If you change a phase gate, keep it **deterministic and script-checkable** — gates are evidence, not vibes. Update the matching `scripts/*.py` so a `PASS` still has machine evidence.
4. 🧰 New tool support belongs in `references/10-tool-matrix-airflow-dbt-spark-warehouses.md` — stay tool-agnostic in the core and only drop into a stack at the leaves.
5. 🧪 Add or update `evals/` so the golden rules (no append-only on updatable sources, no transform without a DQ gate) stay enforced.
6. 🚀 Open a pull request describing the change and its rationale.

## ⭐ Show your support

If **Ingestion Pipeline Architect** kept your data trustworthy and your sleep uninterrupted, please give it a star — it genuinely helps other data engineers discover the project and motivates continued work. 🙏

[![Star this repo](https://img.shields.io/badge/⭐%20Star%20this%20repo-FFC83D?style=for-the-badge&logo=github&logoColor=181717)](https://github.com/satishTheLegend/ingestion-pipeline-architect/stargazers)

> 💬 Have an idea or found a bug? [Open an issue](https://github.com/satishTheLegend/ingestion-pipeline-architect/issues/new) or [submit a PR](#-contributing).

## 📄 License

Released under the [MIT License](LICENSE) — free to use, modify, and distribute.

---

<div align="center">

**Made with 💜 for the Claude Code community**

⭐ [Star](https://github.com/satishTheLegend/ingestion-pipeline-architect/stargazers) · 🍴 [Fork](https://github.com/satishTheLegend/ingestion-pipeline-architect/fork) · 🐛 [Issues](https://github.com/satishTheLegend/ingestion-pipeline-architect/issues)

[⬆ Back to top](#top)

</div>
