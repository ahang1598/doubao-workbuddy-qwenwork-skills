---
name: hr-material-analysis-writing
description: Use when the user asks to process HR-related materials by drafting, rewriting, fact-checking, summarizing constraints, counting lists, comparing payroll/attendance data, generating formal documents, or iterating official HR/organization texts. Trigger keywords include 公文起草, 材料改写, 事实核对, 约束汇总, 名单统计, 方案重写, 正式稿生成, 多轮迭代, 考评方案, 工会选举, 绩效指标, 工资比对, 考勤统计.
---

# HR Material Analysis and Writing

Use this skill for HR and organization-management deliverables grounded in supplied materials: official documents, performance plans, union election texts, payroll/attendance comparisons, staffing lists, candidate/resume materials, HR policies, and iterative formal rewrites.

## 1. Identify the task and delivery type

Classify the request: 公文/议案/工作方案, 汇报材料/方案重写, 履历或简历精简, 名单统计, 薪酬或考勤比对, 绩效指标/PBC, 组织风险分析, or 约束汇总. Use only the relevant steps below; a short rewrite does not need a visible analysis workflow.

Concrete conventions:
- For 工会增补选举材料, preserve the document role: `议案` asks representatives to审议/确认, `选举办法` defines voting rules, and `前置上工会委员会审议的工作方案` sets the internal committee process before the大会.
- For 绩效管理材料, use the user-provided policy frame and terminology. Do not import a different framework or a previous case's weights, headcounts, dates, or procedures.
- For table/calculation tasks, identify the matching and aggregation units: e.g. staff identifier or confirmed unique姓名 for payroll, 部门/学历/方向 for recruitment lists, 岗位/人数/职级 for organization charts, horizontal date headers and category labels for attendance.

## 2. Recover materials and previous constraints

Collect original text, attachments, prior drafts, user corrections, formatting preferences, prohibited phrases, and unresolved blanks. Latest explicit user decisions govern the rewrite; retain earlier constraints that have not been superseded.

Concrete conventions:
- Treat explicit deletions as locked constraints. Do not restore a deleted claim through a synonym, substitute statistic, or an earlier draft.
- Separate each date's event and status: material截止日, 拟送审日, 已批准日, 下发日, and 试行起止日. A planned submission is not approval, and distribution does not start a trial unless the user says so. Do not add `经研究决定` or a `自下发之日起` clause without support.
- Record which policy terms are fixed and which details may be made clearer. Making a draft executable permits clearer steps and calculation paths, not new entitlements, sanctions, authority, scope, or linkage to other personnel decisions. Put consequential proposals outside the operative text and label them as proposals only when they are useful.

## 3. Extract facts, constraints, and calculation口径

Internally distinguish 原文事实, 用户新增事实, 合理推断, and 待确认. Keep source locations for disputed or consequential claims; a short, self-contained task need not produce a separate ledger. Do not present inference as confirmed fact.

Concrete conventions:
- For 工会选举, extract attendance/election thresholds, differential candidate requirements, 监票/计票 eligibility, publicity period, term, quotas and representative composition from the applicable supplied materials. Preserve `以上`, `超过`, `不低于`, and `不超过` exactly; do not substitute a remembered example's numbers. Flag an uncertain procedural basis for verification.
- For performance arrangements, record each group's scoring items and weights, then the department/individual contribution formula. Keep independent records, scored dimensions, and referral to an existing accountability procedure distinct. If checks are explicitly outside scoring, do not feed them back as a scoring reference or deduction; preserve any separately retained scored dimension. Do not extend a stated restriction on one linkage to promotion or other unmentioned decisions.
- For payroll, preserve raw names and amounts, then apply the supplied cleaning, alias and precision rules. Merge name variants only with evidence of identity; check duplicate keys before matching. Follow the specified rounding method on each side before subtracting; do not silently substitute bankers' rounding or round only the total.
- Retain a missing-record marker separately from a real zero. Use zero for missing-side reconciliation only when the口径 permits, without asserting that the person was actually paid zero. State the difference direction and reconcile individual differences with both totals.

## 4. Cross-check and gate uncertain content

Reconcile conflicts before drafting or calculating. Ask a targeted question only if missing information blocks a reliable deliverable; otherwise complete supported parts and identify the specific unresolved field.

Concrete conventions:
- Check a date's weekday when using it. Keep the reporting cutoff distinct from the later meeting date; do not invent intervening progress.
- Preserve status, modality, scope, and negation: planned completion is not completion, an approved budget is not money received, and no commitment to expansion is not a decision prohibiting expansion. Do not strengthen tentative plans into definite arrangements. Use later confirmed records for the fields they actually update.
- For payroll, distinguish observed amount differences from causes and payment entitlement. Use neutral wording such as `清单A比清单B高/低` and `某方无记录`; do not infer `多计/少发/误付` or a truncation cause from a sign or a small amount alone. State what requires verification. Any correction/payment suggestion must be conditional on that verification and the applicable process.
- For attendance, confirm real date headers, category row, hour ranges and interval input cells. Match range shapes; include both interval endpoints when requested and keep categories separate. If a reader shows a workbook as empty or header-only, check the actual worksheet data range before concluding that data is absent.

## 5. Structure the deliverable

Choose the structure for the requested document, then fill it with supported content.

Concrete conventions:
- 公文/议案 can follow `依据—背景—事项/程序—恳请事项—落款日期`; a 工会方案 may need quotas, eligibility, candidate generation, voting, timetable and responsibilities when relevant. Do not fabricate legal bases, signatories or a drafting date to fill a template.
- For performance instructions, connect scope and timing, group weights, task/indicator confirmation, score calculation, separately handled matters, and feedback. Add only steps needed to explain the agreed mechanism. Use the supplied policy headings when requested, without forcing every task into them.
- For statistics, use the material's dimensions: recruitment by 部门/学历/方向, organization charts by 岗位/人数/职级, or a supplied prioritization standard for a recommendation column.
- For resume/expert summaries, retain experience relevant to the target: employer, role, products, applications and collaboration where useful. Remove unrelated activities and achievements without inventing expertise or outcomes.

## 6. Generate text, tables, or formulas

Draft in a formal but usable style. Deliver the requested finished text first. Keep extraction, validation and loading commentary internal unless asked; show only the口径 or uncertainty needed to use the result.

Concrete conventions:
- Honor length, paragraph count and requested format. A short summary normally needs only the summary; a requested one-paragraph revision explanation should be one paragraph and describe the actual final text. Do not append a generic workflow, deletion report or self-assessment.
- Avoid repetitive official clichés, incomplete predicates and faulty punctuation. Reorganizing prose must not change the agreed mechanism or factual meaning.
- For payroll exceptions, include `姓名/匹配标识`, both amounts, signed difference, and exception type, plus a concise口径. Separate nonzero differences from identity/format issues with zero difference; do not count them as additional money discrepancies. A static snapshot is acceptable unless an updateable workbook is requested; do not claim formulas or recomputation that were not implemented.
- For attendance formulas, give directly copyable formulas with the actual ranges, first output cell, and fill-down direction. Lock header/interval references and let the employee row change. Use a compatible function such as `SUMPRODUCT` or `SUMIFS` according to layout and target Excel version; explain ordinary entry and synchronized range extension briefly. Do not require macros, dynamic arrays or another Skill when ordinary formulas suffice.

## 7. Final QC and handoff

Check only the aspects relevant to this task, internally, before delivery:
- Reconcile counts, amounts, quotas and percentages. For elections, check headcount changes and supplied composition requirements; for performance, check group weights and contribution layers separately without changing their bases.
- Read body, tables, formula and revision explanation together for contradictions. Check dates by event and decision status, and any score/record/accountability boundary. Remove unsupported boilerplate rather than letting it override a fixed term.
- Check titles, roles, date format, grammar and still-active user deletions. Complete a broken sentence rather than merely removing an unsupported figure.
- For actual files, open/read the saved content and inspect affected ranges or layout with available tools. When a table spans pages, check table readability, page breaks and repeat headers where supported. Do not claim rendering or recalculation from file existence alone; state a material verification limit briefly outside the formal text.

## 8. Iterate without losing constraints

Identify what changed, update the artifact, and preserve all still-active constraints. `重新说`, `内容全换`, or `小标题换一下` changes wording or structure, not fixed facts. When accuracy is challenged, recheck the source and delete or mark unsupported claims rather than polishing them into apparent facts. Apply newer status wording only to the relevant fields; retain confirmed details and previous deletions elsewhere.

## Boundaries

- Do not invent facts, headcounts, quotas, dates, legal bases, performance achievements, names, salaries, attendance records, approvals or policy decisions.
- Keep personal information minimal. Include names when needed for matching or the requested deliverable; omit unrelated salary, identity, family or contact information.
- Official HR, union, personnel and制度 drafts are not legal opinions. Flag a specific uncertain法规 or程序 for verification with the responsible HR/union/主管部门, without adding a legal disclaimer to every ordinary rewrite.
- For data tasks, make the operative cleaning/matching/precision口径 and exceptions auditable. If inputs or tools are unavailable, say what remains unverified and still provide the supported result; do not invent completed checks or attachments.
