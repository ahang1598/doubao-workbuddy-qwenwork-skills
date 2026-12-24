# Source and Audit Record

- Skill: `home-contractor-quote-decoder`
- Chinese name: 家装报价解码器
- Upstream repository: https://github.com/mohitagw15856/pm-claude-skills
- Upstream entry: https://github.com/mohitagw15856/pm-claude-skills/blob/v82.0.0/skills/home-contractor-quote-decoder/SKILL.md
- Source ref: `v82.0.0`
- Source commit: `b0824fc28fcb647a2e12c3571d0fca7d130aefbd`
- License: MIT, preserved as `LICENSE`
- Repository GitHub Stars: 1469 (queried 2026-10-19)
- Runtime dependencies: none; this derivative contains Markdown only
- External services: none required
- Credentials and data egress: none required
- Side effects: none; analysis and draft output only
- Packaging: one root directory and one `SKILL.md` entrypoint
- Mounting status: not installed or mounted

## Normalization

- Condensed the upstream workflow into an independently reviewable instruction-only package.
- Replaced tool assumptions and cross-skill links with explicit inputs, outputs, quality gates,
  and safety boundaries.
- Kept the core task and decision logic; no executable code or external dependency is included.
