---
name: field-quality
description: Analyzes warranty, RMA, and installed-base evidence to find failure clusters, exposure-adjusted trends, cost impact, and verifiable corrective actions.
---

# Field Quality Analysis

## Purpose

Turn warranty, RMA, support, repair, and shipment records into a defensible field-quality
assessment. The output prioritizes failure clusters, distinguishes data signals from
confirmed causes, and defines containment and corrective-action evidence.

This Skill analyzes population-level field evidence. Route detailed fracture, wear,
corrosion, or material mechanism investigation to a dedicated failure-analysis workflow.

## Required Inputs

Request:

1. Product, model, revision, serial-number range, geography, and review period.
2. Units shipped and dates needed to build eligible installed-base cohorts.
3. Claim, RMA, repair, and support records with stable identifiers.
4. Failure date or age at failure, symptom, confirmed failure mode, disposition, and
   no-trouble-found status.
5. Production lot, supplier, component date code, line, shift, firmware, and change
   history where available.
6. Labor, freight, replacement, scrap, credit, and goodwill cost per event.
7. Existing containment, CAPA, and effectiveness-check records.

Identify absent or unreliable fields before calculating rates. Do not invent missing
exposure, failure ages, causes, or costs.

## Workflow

### 1. Define the Population and Evidence

- Choose a cohort basis: shipment month, production lot, product revision, or another
  stable population.
- Define eligible units for the observation window. Do not divide claims by all units
  ever shipped when many units have not reached the same age.
- Deduplicate repeated contacts, replacements, and reopened cases.
- Separate customer symptom, technician diagnosis, and confirmed physical cause.
- Record exclusions and unresolved links between claims, units, and production records.

Report evidence coverage for unit identity, shipment date, failure date, lot traceability,
failure mode, and cost.

### 2. Build the Failure-Mode Pareto

Use specific modes such as connector intermittency, battery swelling, seal leakage, or
display delamination. Do not use vague buckets such as "defective" unless no better
evidence exists.

| Rank | Failure mode | Events | % of classified events | Cumulative % | Avg cost |
|---|---|---:|---:|---:|---:|
| 1 | | | | | |

Show unclassified and no-trouble-found events separately so classification gaps remain
visible.

### 3. Analyze Time to Failure

- Compute age at failure from a consistent start date such as shipment, installation, or
  commissioning.
- Use cohort exposure when comparing periods with different installed-base ages.
- Summarize median, quartiles, and observed range when failure ages are available.
- Classify decreasing, approximately constant, or increasing hazard only as an indicator
  of early-life, random, or wear-out behavior. It is not proof of manufacturing or design
  cause.
- Treat units still operating at the cutoff as right-censored observations; do not count
  them as failures at the cutoff date.

If censoring-aware estimation cannot be performed from the available data, report
descriptive results and the limitation instead of presenting a fitted lifetime model.

### 4. Test Production and Change Correlations

Compare failure rates by lot, build period, revision, supplier, component date code,
line, shift, firmware, geography, and use environment where the sample supports it.

| Cohort | Eligible units | Failures | Rate | Exposure window | Signal |
|---|---:|---:|---:|---|---|
| | | | | | |

For each apparent cluster:

- Compare against a suitable baseline and state the sample size.
- Check whether traceability or reporting coverage differs by cohort.
- Align the onset with engineering, process, supplier, firmware, and test changes.
- Label the result as association until mechanism evidence confirms causation.

### 5. Quantify Reliability Carefully

For a repairable population with credible operating hours:

`MTBF = total observed operating hours / number of relevant failures`

For non-repairable units, report time-to-failure statistics or a censoring-aware life
estimate instead of calling the result MTBF.

Also report:

- Claim rate = eligible units with claims / eligible units.
- Event rate = failure events / exposure unit, such as device-months.
- Repeat-return rate = units with more than one return / returned units.
- No-trouble-found rate = NTF events / evaluated return events.

Always state denominator, exposure window, confidence limitations, and whether results
come from field data or controlled testing.

### 6. Quantify Warranty Cost

Calculate:

- Total event cost = labor + freight + replacement or repair + scrap + credits +
  documented goodwill.
- Average and median cost per claim.
- Warranty cost per eligible unit.
- Warranty cost as a percentage of applicable revenue when revenue is supplied.
- Reserve requirement as a scenario range when future claim volume is uncertain.

Do not use an industry percentage as a company-specific target without an applicable,
dated source and user confirmation.

### 7. Develop Root-Cause and Action Records

For each priority failure mode, produce:

| Field | Required content |
|---|---|
| Symptom | Customer-observed behavior |
| Failure mode | What failed |
| Mechanism | How it failed, if verified |
| Cause status | Confirmed, suspected, or unknown |
| Evidence | Teardown, test, lot, or change correlation |
| Containment | Immediate bounded action |
| Corrective action | Permanent design, process, supplier, or test change |
| Effectivity | Serial number, lot, revision, or date |
| Verification | Metric, sample, acceptance limit, and observation period |
| Owner and due date | Accountable role and target date |

Do not close a CAPA from implementation evidence alone. Require an effectiveness check
against post-effectivity field or verification data.

## Output

Produce:

1. Scope, population definition, data sources, exclusions, and evidence coverage.
2. Failure-mode Pareto and unclassified/NTF summary.
3. Time-to-failure and exposure-adjusted trend tables.
4. Cohort and change-point findings with sample sizes and confidence limits.
5. Reliability metrics with formulas and denominators.
6. Warranty-cost table.
7. Prioritized containment and CAPA tracker.
8. Assumptions, data gaps, causal-status labels, and next evidence required.

## Validation Checklist

- [ ] Eligible installed-base denominator is explicit.
- [ ] Duplicate and reopened cases are handled consistently.
- [ ] Symptoms, failure modes, mechanisms, and causes are not conflated.
- [ ] Right-censored units are not counted as failures.
- [ ] Every cluster includes its cohort size and comparison baseline.
- [ ] Correlation is not presented as confirmed causation.
- [ ] MTBF is used only for a suitable repairable-population exposure model.
- [ ] Costs include documented labor, logistics, replacement, and credits.
- [ ] CAPA closure requires an effectiveness check after the effectivity point.
- [ ] Recall, customer-contact, shipment-stop, and system-update decisions remain
  advisory until separately authorized.

## Runtime and Safety

This Skill is instruction-only. It requires no scripts, packages, APIs, credentials,
network access, or external services. Analyze only user-provided or separately authorized
read-only data. Do not send notifications, alter warranty records, stop shipments, initiate
a recall, or update remote systems without separate explicit confirmation.
