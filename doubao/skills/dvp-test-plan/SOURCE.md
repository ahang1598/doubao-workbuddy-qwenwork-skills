# Source and Audit Record

## Identity

- Skill: `dvp-test-plan`
- Chinese name: 设计验证计划与报告
- Repository: https://github.com/RBraga01/Quality-Engineering-Skills
- Source: https://github.com/RBraga01/Quality-Engineering-Skills/tree/70df27cbd6a5ad6808499e934d2c72be4f8bef1e/skills/planning/dvp-test-plan
- Resolved commit: `70df27cbd6a5ad6808499e934d2c72be4f8bef1e`
- Upstream version: `1.1`
- Audit date: 2026-10-16
- Source-repository GitHub Stars: 40 on 2026-10-16

## Classification and Deduplication

Primary category: `engineering`, specifically design verification and
validation planning. The Skill maps design failure modes and requirements to
tests, measurable acceptance criteria, samples, phases, owners, dates, and
reports.

Similarity is low against the supplied exclusion baseline. `qms-doe` optimizes
factor settings through designed experiments; this Skill creates and audits a
coverage-controlled verification plan. It does not generate CAD, engineering
drawings, FEA models, manufacturing schedules, or nonconformance records.

## Package Boundary

The independent package contains the unmodified upstream `SKILL.md`, the exact
repository MIT `LICENSE`, and this added audit record. The entry does not link
to a required local script, executable, manifest, asset, or companion file.
An unreferenced upstream `references/` directory is outside the documented
execution path and is not needed for the standalone workflow.

The parent repository contains other Skills and platform files outside this
independent boundary. They are not included or approved by this audit.

## License and Runtime Verdict

- Project license: MIT, verified from the retained repository `LICENSE`.
- Package license: MIT; no third-party code or assets are shipped.
- Execution dependency closure: pure instruction-only workflow. No Python,
  Node.js, shell, browser, API, MCP server, hosted service, account, or
  credential is required.
- ActionHub isolation: privileged-runtime isolation gate is not applicable to
  the documented text-in/report-out workflow.
- Final mounting verdict: eligible for a separately authorized mounting action.

## Side Effects and Confirmation

The Skill generates a DVP&R table or gap review. It cannot schedule a real lab,
approve a deviation, sign off a design, submit PPAP, or modify controlled
records by itself. Those activities require separate authorized engineering
and customer workflows.

## Standard and Scope Boundary

The stated methodology maps to IATF 16949:2016 section 8.3.4.3 and AIAG APQP
2nd Edition. Use its phase and approval rules only where those standards and
customer-specific requirements apply. Test methods, sample sizes, regulatory
requirements, lab accreditation, and acceptance limits must be supplied or
verified for the actual product and jurisdiction.

## Quality Review

The entry includes activation conditions, prerequisites, six workflow steps,
test-category decisions, phase mapping, failure and re-test handling, an audit
checklist, validation criteria, common mistakes, and three output formats. Its
definite deliverable is a structured DVP&R or completeness-review report.
