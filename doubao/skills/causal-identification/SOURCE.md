# Source and audit

- Upstream skill: `aer-identification`
- Repository: https://github.com/brycewang-stanford/AER-Skills
- Source: https://github.com/brycewang-stanford/AER-Skills/tree/main/skills/aer-identification
- Repository license: MIT
- Repository Stars: 52
- Verified: 2026-09-24

## Packaging note

This is a normalized derivative of the MIT-licensed upstream skill. It extracts the
causal-design decision tree, modern estimator defaults, diagnostics, falsification
checks, and identification gate into a standalone data-analysis skill. AER-specific
writing and unbundled repository references were removed. The name was changed to
`causal-identification`.

## Dependency audit

- No dependency is required for method selection and review.
- Conditional execution dependencies: R, Stata, Python econometrics packages, or an
  approved econometrics MCP/tool.
- Data egress: possible only if a remote MCP or hosted environment is selected.
- Cost: possible for paid Stata licenses or hosted execution.
- Controls added: explicit confirmation before installation, paid execution, remote
  tool use, or upload of data.
