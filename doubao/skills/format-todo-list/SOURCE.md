# Source and audit record

## Identity

- Skill: `format-todo-list`
- Chinese name: 任务状态列表格式化
- Repository: https://github.com/maslennikov-ig/claude-code-orchestrator-kit
- Stable Skill URL: https://github.com/maslennikov-ig/claude-code-orchestrator-kit/tree/a99dffcee081b810f993d8adb4fbf3ec12cfa2a5/.claude/skills/format-todo-list
- Release tag: `v1.4.20`
- Resolved commit: `a99dffcee081b810f993d8adb4fbf3ec12cfa2a5`
- Retrieval and audit date: 2026-10-16
- Source-repository GitHub Stars: 262 on 2026-10-16. This is a repository-level metric, not individual Skill favorites.

## Package status

This package is an independently addressable, unmodified upstream Skill copy. The original
`SKILL.md`, `template.json`, and repository `LICENSE` are preserved byte for byte. This
`SOURCE.md` is added only as audit and packaging metadata.

| Packaged path | Upstream path | SHA-256 |
|---|---|---|
| `SKILL.md` | `.claude/skills/format-todo-list/SKILL.md` | `7ab0a02a39fd89a65feade1f8e7287adcff79ab843435d761d34006167c12848` |
| `template.json` | `.claude/skills/format-todo-list/template.json` | `e13063f72538241093adff8975f5ab4432568e88e89e953a9cf914bef6474384` |
| `LICENSE` | `LICENSE` | `68e54d6963b70675f6819ae5684728f69062803b005217a4bd1e994263988f40` |

## Function and deliverable

The Skill receives an already-defined array of task descriptions and statuses. It validates
the three allowed status values, generates a present-continuous `activeForm` for each item,
preserves the original task text, and returns a structured JSON todo list matching the
included schema.

The definite deliverable is a JSON object containing normalized `content`, `status`, and
`activeForm` fields. It does not decide what work should exist, decompose a goal, schedule
tasks, execute a workflow, or mutate task state in an external system.

## Acceptance gates

| Gate | Result |
|---|---|
| Structure and companions | Pass: one `SKILL.md`; required `template.json` included |
| Workflow quality | Pass: four ordered steps, validation rules, errors, examples, and checklist |
| Project license | MIT text retained with copyright and third-party MIT attribution |
| Package license | Pure MIT for all packaged upstream content |
| Execution dependency closure | Pure instruction-only transformation; no runtime package, CLI, API, MCP, browser, SDK, account, or model service named |
| ActionHub runtime and isolation | Pass for static mounting: no shell, arbitrary code, browser/CDP, credentials, host-profile access, install hook, or network requirement |
| Side effects | None required; output is returned JSON only |
| Confirmation gate | Not required because the Skill performs no install, external write, overwrite, send, publish, delete, restart, or transaction |
| Language and jurisdiction | English; no jurisdiction-specific rules |
| Primary category | Utilities (`utilities`), structured list formatting |
| Final mounting recommendation | Eligible for a separately authorized mounting action; this ZIP is not installed |

`TodoWrite` names the target JSON shape. The Skill does not invoke a TodoWrite API or tool;
formatting and validation remain usable when the host simply returns the JSON artifact.
The `$schema` URI in `template.json` identifies JSON Schema Draft 7 and does not require a
network fetch or validator at runtime.

## Deduplication

- Nearest existing Skill: `planning-and-task-breakdown`.
- Similarity: low.
- Distinction: the existing Skill derives and sequences work from a goal; this Skill accepts
  tasks that already exist and only validates/formats their status records into a fixed JSON
  schema.
- It is also distinct from `workflow-automation`: it executes no steps and connects to no
  external system.
- It is distinct from `template-engine`: it implements one constrained todo-status schema
  with status validation and active-form generation, not arbitrary template rendering.

## Scope limitations

- Only `pending`, `in_progress`, and `completed` are valid statuses.
- Empty arrays and empty task content are errors.
- The upstream workflow does not define localization rules for generating `activeForm`.
- This audit is static. Packaging does not authorize installation into an ActionHub or host
  Skill directory.
