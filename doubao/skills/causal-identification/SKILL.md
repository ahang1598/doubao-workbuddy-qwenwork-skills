---
name: causal-identification
description: Select and stress-test causal designs using modern DiD, IV, RDD, synthetic control, shift-share, or randomized-experiment diagnostics.
license: MIT
---

# Causal Identification

Use this skill when observational or experimental data must support a causal claim rather
than a descriptive association. The output is an identification memo and validation gate,
not a generic regression summary.

## Dependencies and safety

- Method selection and review require no external service.
- Execution may use R, Stata, Python, or an approved econometrics MCP/tool.
- Package installation, paid software use, data upload, or remote MCP execution requires
  explicit confirmation after disclosing the command, destination, data egress, credentials,
  cost, side effects, and rollback/abort path.
- Never upload restricted microdata or personally identifiable records.

## Required workflow

### 1. Define the estimand

State the treatment, outcome, unit, population, time window, and estimand such as ATE,
ATT, cohort-time ATT, LATE, or effect at the cutoff. Draw or describe the causal graph,
including confounders, mediators, colliders, and the source of identifying variation.
Label unverified common causes as hypotheses; correlation alone cannot establish that a proposed intervention has zero effect. For a plain-language question, answer its causal distinction directly without requiring a formal memo.

### 2. Choose the design

| Data-generating feature | Candidate design |
|---|---|
| randomized assignment | RCT analysis |
| threshold rule | sharp or fuzzy RDD |
| policy timing differs across groups | DiD |
| endogenous exposure with exogenous shifter | IV |
| shifter multiplied by exposure shares | shift-share/Bartik |
| one/few treated aggregate units | synthetic control |

If none fits, stop and report that the available data do not identify the requested
causal effect.

### 3. Apply design-specific defaults

#### Difference-in-differences

- Use two-way fixed effects only for simultaneous treatment with never-treated controls
  and defensibly homogeneous effects.
- For staggered adoption, prefer group-time ATT or imputation estimators.
- Report cohort heterogeneity, event-study estimates, a joint pre-trend test, and
  sensitivity to pre-trend violations.
- Build the cohort-by-calendar-time eligibility table before describing event-time support; distinguish the treatment of interest from simultaneously changing policy clauses and identify a policy bundle when their effects cannot be separated.

#### Instrumental variables

- State relevance, independence, and exclusion restriction separately.
- Do not rely on the old `F > 10` heuristic alone.
- Report effective first-stage strength and Anderson-Rubin confidence sets when weak
  instruments are plausible.
- Add placebo outcomes and exclusion-restriction sensitivity analysis.
- Match the estimand to instrument and treatment support. A continuous distance instrument and continuous exposure do not automatically identify binary-complier LATE; state the needed response and weighting assumptions. Anderson-Rubin inference addresses weak identification, not exclusion or independence failures, so it cannot license causal wording before instrument validity is defended.

#### Regression discontinuity

- Prefer local linear regression with triangular kernel.
- Use data-driven bandwidth and robust bias-corrected intervals.
- Test density/manipulation, predetermined-covariate balance, placebo cutoffs, and
  bandwidth sensitivity.
- Avoid high-order global polynomials.

#### Synthetic control

- Require a credible donor pool and adequate pre-treatment history.
- Report donor weights, pre-treatment fit, in-time and in-space placebos, leave-one-out
  sensitivity, and permutation inference.
- Poor pre-treatment fit blocks the causal claim even when a placebo rank looks extreme. Do not match on post-treatment affected covariates; explain exchangeability and finite donor-rank resolution before reporting an exact permutation p-value. Ordinary DiD remains a candidate when its assumptions fit.

#### Shift-share

- Explicitly choose whether identification comes from exogenous shares or exogenous
  shocks.
- Report influential exposure components/Rotemberg weights or shock-level inference,
  as appropriate.

#### Randomized experiments

- Check allocation, baseline balance, attrition, treatment compliance, multiple outcomes,
  and pre-specified versus exploratory analyses.
- Report intention-to-treat by default and document any treatment-on-treated assumptions.

### 4. Match inference to assignment

Choose standard errors and resampling at the level where treatment or shocks vary.
Consider cluster-robust, randomization, wild-bootstrap, Anderson-Rubin, or permutation
inference. Do not default to conventional OLS standard errors without justification.

### 5. Falsification and robustness

Run only checks that probe the identifying assumption:

- placebo timing or outcomes;
- negative controls;
- alternative donor/control sets;
- bandwidth or window sensitivity;
- leave-one-out analysis;
- sensitivity to unobserved confounding;
- treatment-effect heterogeneity predicted by theory.

Do not present many unrelated specifications as proof of causality.

## Identification gate

Do not advance the causal claim until all are recorded:

- estimand and identifying variation;
- one-sentence identifying assumption;
- estimator and why it matches the design;
- required diagnostics and their results;
- inference method;
- falsification results;
- unresolved threats and claim-strength limit.

## Deliverable

Produce an `identification-memo.md`-ready response with:
For a requested formal review, retain every field below. When the user asks for a short explanation, use the same identification gate internally and provide only the answer, assumption and claim limit; do not impose a full file or terminology table.

```text
QUESTION:
ESTIMAND:
DESIGN:
IDENTIFYING VARIATION:
IDENTIFYING ASSUMPTION:
ESTIMATOR:
INFERENCE:
DIAGNOSTICS:
FALSIFICATION:
UNRESOLVED THREATS:
DECISION: advance | revise | not identified
```

Treat causal language as conditional on the gate. If assumptions fail, downgrade the
claim to association or recommend a different design.
