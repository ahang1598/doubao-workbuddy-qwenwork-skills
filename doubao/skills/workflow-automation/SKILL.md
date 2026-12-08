---
name: workflow-automation
description: Workflow creation, execution, and template management with agent coordination. Use when automating processes or orchestrating reusable multi-step tasks. Skip simple single-step tasks.
---

# Workflow Automation Skill

## Purpose
Create and execute automated workflows for complex multi-step processes.

## When to Trigger
- Multi-step automated processes
- Reusable workflow creation
- Complex task orchestration
- CI/CD pipeline setup

## Commands

Before using the examples, check the installed `claude-flow` version and
`workflow --help`, then the relevant subcommand's help and supported schema.
Use the project's pinned version where available. The commands and template
names below are the original integration entry points, not a guarantee that
every release supports identical flags. If unavailable, report the missing
capability and provide a clearly labelled draft; do not claim execution.
Use the requested scope: creating/exporting a definition does not authorize
running its production actions. Reuse authorization already provided.

### Create Workflow
```bash
npx claude-flow workflow create --name "deploy-flow" --template ci
```

### Execute Workflow
```bash
npx claude-flow workflow execute --name "deploy-flow" --env production
```

### List Workflows
```bash
npx claude-flow workflow list
```

### Export Template
```bash
npx claude-flow workflow export --name "deploy-flow" --format yaml
```

### View Status
```bash
npx claude-flow workflow status --name "deploy-flow"
```

## Built-in Templates

| Template | Description |
|----------|-------------|
| `ci` | Continuous integration pipeline |
| `deploy` | Deployment workflow |
| `test` | Testing workflow |
| `release` | Release automation |
| `review` | Code review workflow |

## Workflow Structure

Treat this as a conceptual example until validated against the target engine.
Do not invent supported configuration fields. Put operational rules that the
engine cannot express in an explicit runner/check step or documented manual gate.

```yaml
name: example-workflow
steps:
  - name: analyze
    agent: researcher
    task: "Analyze requirements"
  - name: implement
    agent: coder
    depends: [analyze]
    task: "Implement solution"
  - name: test
    agent: tester
    depends: [implement]
    task: "Write and run tests"
```

## Best Practices
1. Define clear step dependencies
2. Use appropriate agent types per step
3. Include validation gates
4. Export workflows for reuse
5. Validate unique step IDs, dependency references and absence of cycles. Give
   each step inputs, outputs, success conditions, timeout and failure handling;
   map these to the engine's actual schema.
6. Isolate parallel outputs and merge them once, preserving source/version and
   all exceptions. A failed computation must still reach a review/termination
   route rather than blocking the exception handler.
7. Bind tests and approval to the exact build/input fingerprint. A pending or
   old approval is not approval of the current build.
8. On an ambiguous external timeout, reconcile external state before retrying.
   Report success only from observed execution status/receipt.

For workflows with concurrency, data merging or production actions, apply
[references/delivery-checks.md](references/delivery-checks.md). Keep ordinary
create/list/export requests proportionate to the requested result.
