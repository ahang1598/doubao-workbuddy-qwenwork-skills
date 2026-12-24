# Changelog

All notable changes to this skill are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] — 2026-04-21

### Added
- Initial public release
- 8 analysis modes: breakdown, ears/incose, misra, adas, vmodel, asil, autosar, sotif
- 8 reference files in `references/`:
  - `ears-patterns.md` — All 6 EARS templates with automotive examples
  - `incose-quality-rules.md` — INCOSE GfWR 42 rules and 14 quality characteristics
  - `requirements-quality-indicators.md` — 16 problem types with indicator word lists
  - `misra-c-rules.md` — MISRA-C:2012 mandatory/required/advisory rules
  - `v-w-model.md` — V-model and W-model lifecycle artifact checklists
  - `adas-levels.md` — SAE J3016 L0-L5 with sensor and requirement tables
  - `iso-26262-asil.md` — ASIL determination matrix, decomposition rules, safety case structure
  - `autosar-sotif.md` — AUTOSAR Classic/Adaptive comparison + SOTIF analysis
- README.md with installation guides for Claude Code, ChatGPT, Cursor, and other AI tools
- CONTRIBUTING.md with contribution process and conventions
- MIT License

### Standards Coverage
- ISO 26262, ISO 21448 (SOTIF), ISO 21434
- SAE J3016, MISRA-C:2012
- AUTOSAR Classic + Adaptive Platform
- INCOSE Guide for Writing Requirements
- EARS notation
- UNECE R157
