# Source and Normalization Record

This package is a normalized derivative, not an unmodified upstream copy.

## Upstream

- Repository: https://github.com/agentmcmillan/Brain-and-Co
- Skill: https://github.com/agentmcmillan/Brain-and-Co/tree/43a3e4a5a349001fa3ced867181b512263b56d20/skills/hardware/field-quality
- Entrypoint: `skills/hardware/field-quality/SKILL.md`
- Commit: `43a3e4a5a349001fa3ced867181b512263b56d20`
- Retrieved: 2026-10-19
- License evidence: https://github.com/agentmcmillan/Brain-and-Co/blob/43a3e4a5a349001fa3ced867181b512263b56d20/LICENSE
- License: MIT

## Normalization

- Shortened the frontmatter description to a single plain scalar.
- Removed persona-style narrative that did not affect the workflow.
- Added cohort, denominator, deduplication, traceability, and evidence-coverage checks.
- Clarified right-censoring and separated MTBF for repairable populations from
  time-to-failure analysis for non-repairable units.
- Replaced categorical cause claims with association-versus-causation controls.
- Added complete output, CAPA effectiveness, and advisory-only safety requirements.
- Kept the Skill independent from detailed physical failure-mechanism investigation.

## Delivered Runtime Boundary

- Required files: `SKILL.md`, `LICENSE`, and this `SOURCE.md`.
- Scripts, packages, CLIs, APIs, MCP servers, browsers, and external services: none.
- Authentication and credentials: none.
- Network and data egress: none.
- Automatic writes, notifications, recall actions, shipment stops, or remote mutations:
  none.
- Cost-bearing operations: none.

The package may analyze user-provided data and produce text or structured field-quality
reports. Installation or mounting is not included in this delivery.
