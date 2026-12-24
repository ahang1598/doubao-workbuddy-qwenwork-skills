---
name: patent-draft-review
description: Use when the user asks to review, draft, revise, or finalize Chinese patent application materials from a disclosure, patent draft, drawings, docx attachment, or engineering constraints; triggers include 交底书核查, 权利要求撰写, 说明书修改, 专利稿件复查, 附图编号, 技术方案提炼, 术语一致性, 专利定稿.
---

# Patent Draft Review

Turn source technical materials into a traceable patent draft or revision: technical truth → protectable points → claims/specification text → consistency and filing readiness. Current user instructions and source materials control the task; examples or general practice do not establish facts about a particular invention.

## 1. Ingest source materials and freeze the review target

1. Match the work to the request: a local wording edit needs the supplied passage, an internal comparison needs the passages being compared, and a full review needs the available disclosure, latest draft, and relevant drawings. Do not require a full review for a local edit.
2. Identify source material, review target, version, and actual coverage. If the latest version cannot be identified, state the ambiguity rather than silently selecting one.
3. For source-to-draft reviews, map each relevant fact to its source paragraph/drawing and draft location. Keep this working map internal unless the user needs it; preserve the user's claim and paragraph labels in findings.
4. Distinguish actual drawings from drawing descriptions or filenames. A list of figures establishes only that the figures are described. Unreadable or absent pages, claims, or images remain unverified; do not call them complete or correct.

## 2. Extract technical truth, problem, and effects

Apply only the checks relevant to the requested scope; a local grammar edit does not require a full invention analysis.

1. Identify the invention object, operating scenario, technical problem, core mechanism, necessary features, variables, and engineering constraints. Tie the problem and effects to technical causes rather than marketing or administrative outcomes alone.
2. Read control relationships as subject/role, trigger, prior state, action, resulting state, and timing. Check each direction of a transition separately. Preserving an existing process and starting another are separate actions when the source says so; do not infer either action or a shutdown from silence.
3. Separate source-stated facts, deductions with stated premises, and proposals requiring confirmation. Mark unsupported facts as `待确认`; do not present them as disclosed embodiments.
4. Review formulas before endorsing a boundary: check variable definitions, units, valid domains, denominator zero/sign, and the equality case. Use a few boundary substitutions when helpful. A quotient's sign cannot be inferred from its numerator without the denominator's sign. A numerical risk indicator alone does not establish a physical fault or evidence-strength mapping. If the source permits inputs for which a formula is undefined, flag the gap; restricting the input domain or adding a special branch is a proposal requiring support, not a silent deletion of valid input cases.
5. Match aggregation to the variable: measurements, cumulative readings, state occupancy, event counts, and operating levels need distinct statistics. Keep supplied calculation relationships unless the task asks to audit them and a defect is supported. Different factors may validly coexist; inspect their definitions before alleging double counting.
6. If a minimum-data threshold appears inconsistent with normal training/output, identify the inconsistency and confirm what the threshold governs. Do not invent a mandatory fallback, model, confidence value, or claim feature from general practice. Offer a conditional local revision when the required behavior is not supplied.

## 3. Map protectable points into claims

1. For drafting or full source-to-draft review, map source-stated necessary features individually into the independent claim, including trigger, duration, and effect constraints that the source identifies as necessary. Do not stop after matching prominent action verbs. Distinguish a missing necessary feature from an optional embodiment that would narrow protection.
2. Check dependent-claim dependencies and conditions, then layer supported refinements, fallback paths, and device/system/media counterparts. Preserve the invention's scope; do not add limitations merely to make wording uniform.
3. Use a working claim map with `claim_no`, `feature`, `support_location`, `dependency`, and `risk` when useful. A specified-location review may require checking a referenced independent claim to assess support, but does not justify declaring all unprovided claims correct.
4. In module claims, make the module's action and object clear. Remove repeated subjects when redundant or required by the user's convention, without deleting a meaningful actor. Keep device/media terminology consistent with the material; do not treat alternative names as inherently wrong if they are intentionally distinguished.

## 4. Align specification, abstract, embodiments, and drawings

1. For full reviews, check claims → specification → abstract → embodiments/drawings. Confirm that necessary features are explained and supported, not merely repeated in a summary.
2. Compare definitions, operations, and effects separately. Compatible meanings can still violate an explicit source requirement to use a single terminology set; identify both the semantic result and the naming requirement.
3. Check object relationships as well as labels: distinguish equipment, memory, stored programs, storage media, and what the processor executes. A wrong stored/executed object may change meaning even if the sentence looks like standard boilerplate.
4. Keep variables, matrices, reachability constraints, method-step/module correspondence, references, and numbering consistent with their supplied definitions. Do not import a relationship from another invention.
5. For drawing-numbering work, track `图号`, `编号`, `名称`, and `作用`, with a total numbering table when parts recur across views. Verify marks against available images; do not infer image contents from captions.

## 5. Run consistency and filing-readiness checks

1. Classify findings as consistent, omitted/not stated, explicitly contradictory, or unverified. Missing text in one passage is not proof of an opposite action or of no support anywhere in the specification. Record an explicitly opposite statement as a contradiction rather than counting that same feature again as an omission; list independent missing actions or ordering constraints separately.
2. Assign priority by the actual consequence and the user's constraints, not by a familiar paragraph number or stock phrase. Missing necessary features, ambiguous triggers, wrong dependencies, and object/logic errors need attention when supported. Optional style improvements should remain optional; explicit required terminology should not be dismissed as optional style.
3. For an internal comparison without a disclosure, report the supported agreements/differences. If alternative alignment paths are requested, give them without deciding technical truth; identify any deleted limitation or added action, and avoid certifying either path for filing.
4. For filing-readiness requests, give a practical conclusion limited to the reviewed material, followed by `递交前必改`, `建议改`, and `已核对无问题` as applicable. Keep unverified material separate. Do not equate text consistency with formal acceptance, patentability, or authorization, and do not say that fixing a partial issue list proves the whole application ready.

## 6. Revise under user constraints without changing the invention

1. In wording-only edits, preserve technical subjects, conditions, actions, relationships, formulas, and effects. Repair sentence structure and referents, then read the complete revised sentence for dangling clauses; a one-character template substitution is not sufficient by itself.
2. Before delivering constrained prose, compare its factual propositions with the source. Do not add part locations, mechanisms, parameters, embodiments, or benefits to meet a length target, even when they seem plausible. Expand only the expression of supplied facts.
3. Check requested length and banned terms after revision. Use the specified counting convention; if absent, use a conventional count and leave reasonable margin where feasible. If constraints cannot all be met faithfully, explain the conflict briefly rather than fabricate content.
4. A formula audit may propose a correction with assumptions and source support; a style edit must not silently change formulas or thresholds. Identify any substantive change or unresolved point when relevant.

## 7. Iterate and deliver a traceable final answer

1. Deliver the requested artifact: replacement text, a located issue list with concrete edits, or a bounded readiness conclusion. If the user asks only for the revised paragraph, output only that paragraph unless a blocking ambiguity must be explained. Do not cite this skill or expose internal checklists.
2. For local checks, give only the affected positions and essential reasons; do not rewrite the entire draft. For a simple grammar fix, prefer the corrected sentence and at most a brief note when requested.
3. In multi-round reviews, compare the actual new version with the previous one. Track solved, remaining, and new issues only when a version comparison is relevant; do not announce a recurring issue as new or say it is fixed without checking.

## Boundaries

- Source support governs technical assertions. Never invent hardware, formulas, embodiments, process behavior, or missing attachment contents.
- Preserve technical truth and necessary features while improving expression; separate a proposed technical change from a faithful rewrite.
- Mark uncertainty at the affected finding. Continue the supported work without making every task wait for complete filing materials.
