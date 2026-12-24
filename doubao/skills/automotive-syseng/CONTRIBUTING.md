# Contributing to automotive-syseng

Thanks for your interest in improving this skill. Contributions, feature requests, and feedback are all welcome.

## Ways to Contribute

### 1. Report Issues

Open a [GitHub Issue](../../issues) for:

- **Bug reports** — incorrect analysis, false positives, false negatives
- **Standards updates** — when standards revise (e.g., ISO 26262:2024)
- **Documentation errors** — typos, broken links, unclear explanations

Use these labels:
- `bug` — something works incorrectly
- `documentation` — docs need fixing
- `standards-update` — standard has been revised

### 2. Request Features

Open an Issue with the `enhancement` label. Good feature requests include:

- **Use case** — what problem you're trying to solve
- **Proposed solution** — what you'd like the skill to do
- **Alternatives considered** — what you tried instead
- **Standards reference** — if applicable, the standard section

Examples of welcome features:
- New analysis modes (ASPICE, A-SPICE, IATF 16949)
- Additional reference files for specific subsystems (powertrain, chassis, body)
- Worked examples for specific use cases
- Templates for common deliverables (HARA, FMEA, safety case)
- Integration scripts (DOORS, Polarion, Jama exporters)

### 3. Submit Pull Requests

#### Process

1. **Fork** the repository
2. **Create a branch** — `feature/your-feature-name` or `fix/issue-123`
3. **Make changes** following the conventions below
4. **Test** — verify the skill still works in Claude Code or your AI tool of choice
5. **Commit** with a clear message: `feat: add ASPICE compliance mode`
6. **Open a PR** referencing any related Issues

#### Conventions

- **SKILL.md must stay ≤10KB** — heavy content goes into `references/`
- **YAML frontmatter** — `name` (kebab-case, matches dir), `description` (1-1024 chars with trigger phrases)
- **References are self-contained** — each `references/*.md` file should be readable independently
- **No external dependencies** — if adding scripts, use Python stdlib only
- **Practitioner voice** — write as an expert advising another expert
- **Active voice, present tense** — "The skill analyzes" not "Requirements will be analyzed"
- **Cite standards** — when referencing a rule, include the rule ID (e.g., R7, ASIL D, Rule 10.3)

#### Style for Reference Files

- Use tables for structured comparisons
- Use checklists for processes
- Include automotive examples (not generic software examples)
- Cross-reference related standards
- Mark deviations from official standards explicitly

### 4. Add Examples

Real-world examples are extremely valuable. Submit:

- **Sample requirements** (sanitized, no proprietary content) showing good/bad EARS patterns
- **MISRA-C violation examples** with fixes
- **HARA case studies** for specific hazards
- **AUTOSAR architecture diagrams** illustrating Classic vs Adaptive choices

Place examples in a new `examples/` directory.

### 5. Translate

The skill is currently English-only. Translations welcome for:

- German (DE) — large automotive market
- Japanese (JA) — large automotive market
- Chinese (ZH) — large automotive market

Place translations in `references/i18n/<lang>/`.

## What We Won't Accept

- **Copyrighted standard text** — do not paste the full text of ISO/SAE/IEEE standards. Reference rule IDs and paraphrase only.
- **Proprietary tool dumps** — do not copy content from QVscribe, Polyspace, DOORS, etc. Use only publicly documented rules.
- **Vendor-specific implementations** without an open alternative
- **Insecure scripts** — anything that executes arbitrary code, hits external services, or exposes credentials

## Code of Conduct

Be respectful and constructive. Disagreements about technical choices are welcome; personal attacks are not. Maintainers may close PRs or Issues that violate this.

## Questions?

- General questions: [GitHub Discussions](../../discussions) (if enabled)
- Bug reports: [GitHub Issues](../../issues)
- Security issues: see [SECURITY.md](SECURITY.md) (if added)

## Maintainers

This is a community-driven skill. Active maintainers will be listed here as the project grows.

## License

By contributing, you agree your contributions will be licensed under the [MIT License](LICENSE).
