# Source and Normalization Record

- Upstream Skill: https://github.com/K-Dense-AI/scientific-agent-skills/tree/main/skills/fluidsim
- Repository: https://github.com/K-Dense-AI/scientific-agent-skills
- Retrieved: 2026-09-24
- License evidence: repository GitHub API reports SPDX `MIT`; upstream
  `SKILL.md` declares `license: MIT`.
- Source-repository GitHub Stars at retrieval: 46,215

## Package Status

This is a normalized derivative, not an unmodified upstream copy. It preserves
the upstream bounded CFD planning, pilot, convergence, validation, restart,
provenance, and HPC safety workflow in a self-contained entrypoint.

The upstream helper scripts and reference files were omitted. Commands that
depended on those files were removed. The description was shortened, and an
explicit confirmation gate was added for installation, local writes,
simulation launch, MPI execution, and scheduler submission.

## Dependencies and Effects

- Required for execution: Python 3.11+, FluidSim, FluidFFT, and an FFT backend.
- Conditional: MPI runtime, mpi4py, FFTW/PFFT/P3DFFT, compiler toolchain, and
  site scheduler.
- Simulations can consume substantial CPU, RAM, disk, and billed HPC time.
- Loading this Skill performs no installation, job submission, network call,
  deletion, or simulation.
