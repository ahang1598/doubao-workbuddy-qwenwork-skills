# Source and audit record

## Identity

- Skill: `extract-version`
- Artifact type: normalized derivative, not an unmodified upstream copy
- Source repository: https://github.com/maslennikov-ig/claude-code-orchestrator-kit
- Stable upstream directory:
  https://github.com/maslennikov-ig/claude-code-orchestrator-kit/tree/a99dffcee081b810f993d8adb4fbf3ec12cfa2a5/.claude/skills/extract-version
- Stable upstream entrypoint:
  https://github.com/maslennikov-ig/claude-code-orchestrator-kit/blob/a99dffcee081b810f993d8adb4fbf3ec12cfa2a5/.claude/skills/extract-version/SKILL.md
- Upstream commit: `a99dffcee081b810f993d8adb4fbf3ec12cfa2a5`
- Corresponding release tag: `v1.4.20`
- Retrieval and verification date: 2026-10-16
- Source-repository GitHub Stars: 262, verified through the official GitHub API on
  2026-10-16. This is repository-level popularity, not an individual Skill count.

## License evidence

- Project license: MIT.
- Stable license URL:
  https://github.com/maslennikov-ig/claude-code-orchestrator-kit/blob/a99dffcee081b810f993d8adb4fbf3ec12cfa2a5/LICENSE
- The packaged `LICENSE` is the complete upstream license file, including its MIT
  notice, MIT-licensed SpecKit attribution, acknowledgments, and project URL.
- The MIT grant permits modification and redistribution. This derivative is distributed
  under that included license without changing or removing upstream notices.
- Package license verdict: exact MIT license text present.
- Execution dependency license verdict: pure MIT verified for this package's execution
  closure because the Skill is instruction-only and invokes no runtime, script, package,
  executable, API, MCP server, browser, hosted model, or external service.

The upstream repository license acknowledgments mention tools used by the wider
orchestration project. They are not packaged, imported, invoked, installed, or required
by this independent Skill.

## Material changes from upstream

The upstream entrypoint was not copied unchanged. The workflow was rewritten to:

1. Add explicit `parse`, `extract`, and `compare` operations and required input fields.
2. Replace the permissive partial-match regex with strict SemVer 2.0.0 grammar.
3. Enforce no leading zeros in core numbers and numeric prerelease identifiers.
4. Reject empty prerelease/build identifiers and partial matches embedded in longer
   version-like tokens.
5. Accept only a lowercase `v` wrapper and remove it from normalized output.
6. Preserve prerelease/build spelling and allow leading zeros in build metadata.
7. Return an ambiguity error with offsets whenever extraction finds multiple occurrences,
   rather than silently choosing the first.
8. Define the complete SemVer precedence algorithm and ignore build metadata in
   comparison.
9. Standardize success and failure JSON, bounded error codes, validation checks, and
   valid/invalid/comparison test cases.
10. Add a dependency and side-effect declaration.

No upstream companion file was omitted: the original Skill declared that no supporting
files were required. `SOURCE.md` and `LICENSE` were added for provenance and independent
distribution.

## Dependency and side-effect audit

| Field | Result |
|---|---|
| Dependencies | None |
| Requirement | No external or conditional dependency |
| Purpose | String parsing, validation, normalization, and comparison by instruction |
| Authentication | None |
| Data egress | None |
| Network and cost | None |
| Access mode | Reads only user-provided strings; returns JSON |
| Side effects | None; no install, file write, overwrite, publish, delete, upload, send, restart, or transaction |
| Controls | Invalid and ambiguous inputs stop with structured errors |
| Failure behavior | No partial mutation is possible |
| Evidence | `SKILL.md`, especially Workflow, Output, and Dependencies and Effects |

External dependency verdict: `通过`.
Confirmation-gate status: `不需要` for Skill operation. Installation or mounting is a
separate state-changing action and is not authorized by this package preparation.

## Structure, compatibility, and scope

- Entrypoint: `extract-version/SKILL.md`
- Required companions: `extract-version/LICENSE`, `extract-version/SOURCE.md`
- Language: English
- Governing standard: Semantic Versioning 2.0.0
- Jurisdiction: none
- Primary category: `utilities`
- Matching scope: generic information extraction and format validation
- Deliverable: one structured JSON result
- Existing-portfolio similarity: low; nearest broad overlap is changelog generation,
  but this Skill only parses and compares individual semantic versions and does not
  generate release notes or changelogs.

Static ActionHub compatibility evidence: one frontmatter-named entrypoint under a matching
top-level directory, no executable files, no local links, and no privileged capability or
runtime requirement. Final mounting recommendation: eligible only for a separately
authorized mounting action. This record does not claim installation.
