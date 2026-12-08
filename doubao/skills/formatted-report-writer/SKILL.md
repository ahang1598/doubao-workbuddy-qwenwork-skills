---
name: formatted-report-writer
description: 撰写和整理商业报告、决策报告及简短业务留档，按受众和任务选择结构，核对数据与证据边界，支持Markdown交付。
---

# Formatted Report Writer

A business report has two audiences: the executive who reads only the summary, and the analyst who reads everything. The costly failure this skill prevents is the report that serves neither - findings buried in chronology, a summary that teases instead of concludes, and a busy reader who gives up before reaching the recommendation they were supposed to approve.

## Operating procedure

### Step 1: Use the supplied purpose, audience and evidence

Identify the decision or record the report supports, the primary reader and what they already know, the requested length and register, and the available source material. Default to plain language for internal operations. Let the evidence determine the conclusion rather than choosing what the reader must believe in advance.

Proceed when the material supports a useful report. Ask only about a missing input that would materially change the requested decision or prevent completion. Otherwise preserve unknowns and draft within the available scope. Do not guess substantive facts, category relationships, causes, sources, dates or authors to fill a template. A proposed action or assumption must remain visibly distinct from an established fact wherever it affects a conclusion. An already approved action does not establish the cause of the problem.

### Step 2: Build the skeleton

Follow the user's format and length first. Choose the smallest structure that carries the necessary evidence and conclusion:

- **Short record for familiar readers:** a title if useful, the supplied facts, and the already decided action. A few sentences or short paragraphs can be a complete report. Do not reopen the decision or add an executive summary, background, recommendations or appendix merely to fill slots.
- **Simple decision:** lead with the recommendation, show the decisive evidence or one comparison table, and give the relevant next action or condition. Merge findings and analysis when separating them would repeat the same information.
- **Full business or consulting report:** use the following skeleton when the scope warrants it; omit or combine sections that add no distinct information.

1. Title block - title and any supplied or necessary author, date and version information.
2. Executive summary - stands alone and includes the recommendation and its material conditions. Size it to the report and requested length, not a fixed word quota. A reader who stops here must still know what to do.
3. Background / context - shared facts and scope boundaries.
4. Findings - the substance, organized by theme, never chronology.
5. Analysis - what the findings mean and why it matters.
6. Recommendations - prioritized and actionable; name an owner role and timing when useful. Distinguish proposed responsibilities or thresholds from agreed ones. Include consequences only when supported and decision-relevant.
7. Appendix - supporting data, methodology, raw research.

Use informative headings and substantive opening sentences. Do not add repeated "this section explains" introductions.

### Step 3: Establish the analysis, then write the summary

For a full report, draft the evidence and reasoning before compressing them into the opening summary. State the situation, decisive findings and recommendation without suspense or "this report will explore."

Apply these checks where relevant to the decision, without turning them into extra report sections. Include only limitations or methods that change the current choice or how its evidence should be interpreted:

- **Metrics:** match each numerator and denominator to the same population, unit and period. Removing a category requires its denominator too. If that denominator is unknown, report the remaining count or its share of the original total with the correct label, not a subgroup rate. Do not sum counts of unknown overlap or calculate a rate from them. Comparisons need matching definitions.
- **Evidence strength:** separate observed differences, plausible explanations and demonstrated effects. Different people, periods or work mixes can confound a comparison. Stratified records can aid diagnosis but do not alone isolate an intervention's effect when everyone receives it. Keep proposed verification distinct from completed validation, and manual workarounds distinct from technical fixes. Do not scale risks or benefits linearly without an explicit assumption.
- **Financial choices:** compare the same horizon, recurring flows, one-off costs and relevant break-even conditions. Cost shares describe composition; they do not by themselves prove why a loss occurred. Distinguish estimated time savings from realized cash savings, and a deferrable commitment from ongoing fees, effort or opportunity cost. A forecast range is not a probability distribution.
- **Committed decisions:** when contracts or other obligations lock in costs, connect the recommendation to the stated downside scenarios over that commitment period. Separate the base budget, potential funding gap and authority to add funding. A later review or end-of-term exit does not cap losses already committed. If funding capacity or exit terms are unknown, make the recommendation conditional and name the material confirmation needed. Project future operating results only under stated assumptions, even when part of the cost is fixed.
- **Implementation:** keep actions and any proposed verification within the stated money, staffing and time constraints. Use a small usable record template only when it helps execution; prioritize the observation unit, denominator and outcome over optional descriptive fields. Reduce the fields or scope if checking and recording do not fit the time available; a proposed timebox is not proof of feasibility. Label suggested decision thresholds as proposals and use the actual observation count and period at review, rather than treating an assumed future sample as guaranteed. Do not prescribe elaborate experiments for every report.

### Step 4: Apply the heading hierarchy

Use at most three heading levels consistently. A Markdown report may use H1 for its title, H2 for major sections and H3 for meaningful subdivisions; a short report may use fewer levels. Number sections in formal reports when useful. Never use heading levels for visual emphasis - bold a sentence or use a callout instead.

### Step 5: Enforce skimmability

- Keep paragraphs short enough to scan; do not rely on display-dependent line counts.
- Put the finding or implication early in each section.
- Numbered lists for sequences and ranked items; bullets for parallel non-sequential items.
- Prefer a table for comparisons of several items across several attributes. Show each detailed comparison once; a summary may repeat the decisive result without copying the table.
- Bold only the few findings that help navigation, not a quota in every paragraph.

### Step 6: Set tone and preserve necessary qualifications

Default to plain register - clear sentences over impressive vocabulary. Prefer direct active constructions: "Revenue declined 18%" beats "An 18% decline in revenue was observed." Keep qualifications that express real uncertainty. Do not turn a scenario into a fact, a possible consequence into a certainty, or an unverified contract clause into an obligation for a stronger tone.

### Step 7: Run the two-minute test

Read only the opening conclusion or summary, informative headings and emphasized findings. Can the reader understand the situation, evidence, decision and material conditions? Check that the summary and recommendations preserve the same definitions, assumptions and limitations as the analysis. Fix contradictions before polishing. Keep this review internal unless the user requests it.

## Worked contrast: executive summary opening

**Bad:**
"This report examines various aspects of the company's customer retention performance over the review period. A number of trends were identified and are discussed in the sections that follow, along with several considerations for management."
Why it fails: no finding, no number, no recommendation; passive and self-referential; the executive learns nothing and must read on - which is exactly what they will not do.

**Good:**
"Customer churn rose from 3.1% to 5.4% monthly over the last two quarters. Accounts onboarded without a kickoff call churn at 2.4x the rate of accounts with one, though account mix may explain part of the difference. We recommend a limited kickoff-call pilot within existing CS capacity before committing to an additional hire."
Why it works: situation, quantified observation, a material limitation and an actionable recommendation. The observed association is not presented as a proven causal effect.

## Deliverable

Produce the finished report at the requested length, using the structure selected in Step 2. For decision reports, lead with the recommendation and material conditions; for records, faithfully state the facts and agreed action. Deliver Markdown unless another format is requested. If creating a file, verify the saved content and provide its actual location; if file creation is unavailable, provide usable report text without claiming an export. Do not append skill-use commentary, word counts or a self-review checklist to the product.

## Do NOT

- Do not organize findings chronologically ("first we looked at..."); readers need themes, not a diary of the work.
- Do not write a teaser summary ("this report explores..."); the summary is the report for most readers.
- Do not exceed three heading levels or use headings as emphasis; hierarchy collapses into noise.
- Do not let multiple recommendations float without priority or useful responsibility; a short record of an already decided action needs no extra action plan.
- Do not pad with passive constructions or repetitive cautions; retain uncertainty that affects the decision.

## Quality bar

- The length and structure fit the user's purpose and reader familiarity.
- The conclusion is visible, evidence-supported and consistent with the body; unknowns have not become invented facts.
- Relevant calculations preserve units, populations and periods; committed recommendations account for material constraints and stated downside scenarios.
- Findings are grouped by theme; comparisons and supporting material are easy to locate without needless repetition.
- Recommendations are actionable and prioritized where needed, and the report passes the two-minute skim test.
