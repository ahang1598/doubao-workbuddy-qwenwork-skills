---
name: rubric-builder
description: 根据作业或项目类型设计评分量规，包含评价维度、等级描述与分值，便于教师或评审使用。
---

# Rubric Builder

A rubric does two jobs: it tells students exactly what mastery looks like before they begin, and it gives teachers a consistent, defensible standard when scoring. The costly failure this skill prevents is the adjective ladder - "excellent / good / fair / poor" - which students cannot act on before submitting and teachers cannot defend when a grade is challenged.

## Operating procedure

### Step 1: Gather inputs

1. Read the supplied assignment and attachments. If the task is sufficiently described, proceed; ask only for missing information that would materially change what is assessed.
2. Use stated learning objectives, or infer a short draft from the task and label it as provisional. Distinguish supplied requirements from proposed defaults. Do not turn guessed page counts, source quotas, methods, extra features, or course policies into unannounced grading requirements; leave consequential defaults for confirmation before use.
3. Grade or level, and the stakes (minor credit vs major grade - this drives format).
4. Point total, if the gradebook requires one (default: 100).
5. Whether a student-facing version is needed (provide it when requested; otherwise offer only if useful).

### Step 2: Derive criteria from objectives

Derive one criterion per objective or cluster of tightly related objectives; for a substantial rubric, identify the alignment briefly. Cut criteria unrelated to the stated or explicitly provisional objectives. Usually use 3-6 criteria, combining overlaps without dropping user requirements. Mechanics/conventions may earn one criterion at most, and only if the objectives include communication quality. Assessors with different backgrounds must use the same accessible evidence; include shared process records if process is assessed, rather than private impressions. Preserve the user's individual or group scoring arrangement.

### Step 3: Choose the format

- Analytic (each criterion scored separately): default for substantial graded assignments needing diagnostic feedback per criterion.
- Holistic (single overall score): quick checks and short, low-stakes tasks only.
- Single-point (describes proficient only, with narrative space either side): efficient for iterative draft work where the goal is revision, not a grade.

### Step 4: Set the performance levels

For multi-level rubrics, use 3-5 levels; four is the usual analytic default: Exceeds Expectations, Meets Expectations, Approaching Expectations, Does Not Yet Meet Expectations. Three levels work for simple tasks. Five is the ceiling unless the user requires a different scale. Label levels with descriptive language, not just numbers. Handle non-submission separately when needed; it is not an additional quality level. For single-point feedback, skip the levels and describe proficiency only.

### Step 5: Write descriptors - proficient first, observable only

Write the Meets Expectations cell first; for multi-level rubrics, then adjust up and down. Describe observable features - what the work contains, how evidence supports a claim, what is missing - rather than impressions such as excellent, good, poor, adequate, or appropriate. Adjacent levels must differ by a nameable feature, not an adverb. Observable does not mean numerical: use counts only when they represent the objective, and define the counting unit. Do not require every paragraph to follow one pattern unless the assignment calls for it.

For multi-level rubrics, make the decision rule usable for mixed performances. State which conditions are required together and which are alternatives. A compact default is: check explicitly named severe deficiencies first; otherwise award the highest level whose required features are all met, with the lowest level covering the remaining cases. Write intermediate cells to include partial shortfalls, so a minor omission does not fall straight to the bottom. Avoid a competing "majority of clauses" rule. Counts, lengths, times, and score ranges must include endpoints and leave no unexplained gap. If using a score interval within a level, give a brief way to choose within it, or use fixed scores for speed. Two graders should be able to locate evidence and follow the same rule, rather than assume consistency from precise-looking numbers.

### Step 6: Weight the criteria

Assign points or percentages reflecting importance to the objectives; give the central skill the most weight (often 30-40%) and mechanics usually no more than 10-15%, unless supplied priorities differ. Give a one-sentence rationale for substantial rubrics. Use weighting itself to express importance; do not add an invented protective minimum or cap afterward.

Use one scoring calculation. Check both the weight sum and the attainable score: for fixed scores, top cells must sum to the advertised maximum; specify how absent work or evidence is scored. Derive optional total-score labels from non-overlapping sum ranges; do not invent a second set of criterion-level gates. Preserve user-supplied pass/fail gates even when two equal raw scores have different outcomes, showing raw score and policy outcome separately. Apply supplied deductions or caps in a stated order without double penalties; keep proposed policies separate until confirmed.

Keep raw maximum and gradebook weight separate. A task worth a percentage of a component does not automatically have that many raw points. When conversion is needed, contribution = raw score / raw maximum x task weight x component maximum. Name the parent component; do not silently treat a component weight as a final-course weight. If its scale is unknown, retain the percentage or state the formula instead of claiming direct point equivalence.

### Step 7: Calibrate before use

For substantial or multi-assessor rubrics, internally check representative performances plus relevant boundary and mixed-feature cases, using short fictional cases when real samples are unavailable. Trace evidence to a level, then calculate the score; rewrite gaps or conflicts instead of assigning a desired score first. Fictional checks do not establish real grader agreement; do not assume unstated sample features. Without real samples, also offer a brief trial-scoring procedure rather than claiming completed real calibration.

For a quick low-stakes task, do a small internal ambiguity and arithmetic check; do not expand it into a published three-sample exercise. Internal checks and skill workflow narration are not default deliverables.

## Skeleton: analytic rubric

Copy and replace the [FILL] fields.

```
RUBRIC - [FILL: assignment] - [FILL: total points]
Assesses objectives: [FILL: list]
Weighting rationale: [FILL: one sentence]

| Criterion (weight)        | Exceeds (pts)          | Meets (pts)            | Approaching (pts)      | Not Yet (pts)          |
| [FILL: criterion 1] ([FILL]%) | [FILL: observable features beyond proficient] | [FILL: observable features of proficiency - write this cell FIRST] | [FILL: named gap vs Meets] | [FILL: what is absent] |
| [FILL: criterion 2] ([FILL]%) | [FILL]             | [FILL]                 | [FILL]                 | [FILL]                 |
| [FILL: criterion 3] ([FILL]%) | [FILL]             | [FILL]                 | [FILL]                 | [FILL]                 |
| TOTAL                     |                        |                        |                        | [FILL] pts             |
```

Example of a feature distinction (essay, criterion "Use of evidence"):
- Meets: "Each main claim is supported by cited evidence, with an explanation connecting evidence to claim."
- Approaching: "At least one main claim lacks evidence or its explanation; the remaining claims have both."
Define severe absence separately and apply the chosen decision rule; this pair is not a complete rubric.

## Deliverable

Match the output to the chosen format and the user's requested language:

- Analytic: table of criteria and levels with cell scores, totals, task/objective header, and a brief weighting rationale. Include usable score-entry space. For multiple assessors, add an evidence field and a short shared trial-scoring, aggregation, and disagreement rule covering all differences. Follow supplied policy; otherwise propose one evidence-based rescoring, then the mean with stated rounding. If escalation is needed, name who decides instead of leaving repeated discussion or indefinite non-final scores.
- Holistic: a compact level/score/description table plus one scoring instruction. For a quick check, this is usually the complete answer; omit objectives lists, sample packs, separate student sheets, and repeated explanations unless requested.
- Single-point: proficient descriptions with space for evidence of strengths and revisions. Do not force numeric cells or totals when the user needs draft feedback rather than a grade.

When supplying teacher and student versions, translate the same rules into plain language without changing scores, thresholds, submission requirements, or exceptions. Do not strengthen a recommendation into a requirement. If delivering an automated score sheet, check incomplete versus zero entries, score limits, and the resulting totals before claiming it works; an ordinary rubric does not require automation.

## Do NOT

- Do not write adjective ladders; "excellent vs good" ranks work without describing it, so students cannot self-assess and grades cannot be defended.
- Do not include a criterion untraceable to an objective; it grades something never taught.
- Do not add fine gradations without a task need; more levels increase calibration effort.
- Do not let mechanics outweigh the target skill; a brilliant argument with comma errors should not score below a vacuous clean one.
- Do not use holistic format for major grades; a single number gives the student nothing to fix.

## Quality bar

- Every criterion traces to a stated or explicitly provisional objective; criteria do not duplicate one another.
- Every cell passes the two-grader test and names observable features.
- Adjacent levels differ by a nameable feature, not an adverb.
- Weights, attainable maximum, total labels, and any supplied policies agree; gradebook weight is separate from raw points.
- Decision rules cover boundaries and mixed performances; companion versions preserve the same rules.
- Checks are proportional to the task, with any real calibration distinguished from fictional logic checks.
