# Source and Normalization Record

- Upstream Skill: https://github.com/davila7/claude-code-templates/tree/main/cli-tool/components/skills/scientific/simpy
- Repository: https://github.com/davila7/claude-code-templates
- Retrieved: 2026-09-24
- License evidence: repository GitHub API reports SPDX `MIT`; repository
  `LICENSE` contains the MIT License.
- Source-repository GitHub Stars at retrieval: 30,751

## Package Status

This is a normalized derivative, not an unmodified upstream copy. It preserves
the upstream process, event, queue, shared-resource, monitoring, validation,
and reproducibility guidance while focusing it on industrial engineering.

The upstream helper scripts and reference files were omitted. Commands that
depended on those files were removed. MIT metadata, explicit deliverables,
bounded experiment guidance, and a just-in-time gate for installation,
execution, and file output were added.

## Dependencies and Effects

- Required for execution: Python 3.9+ and SimPy.
- Conditional: pandas and plotting libraries for analysis and reporting.
- Simulation runs consume local CPU and may write result files.
- Loading this Skill performs no installation, execution, network access, or
  file mutation.
