---
name: fluidsim
description: Plan, validate, run, and assess bounded FluidSim CFD studies with numerical-convergence, provenance, and HPC safety controls.
license: MIT
compatibility: Python 3.11+; execution requires FluidSim and an FFT backend. MPI/HPC runs require site-specific libraries and scheduler access.
---

# FluidSim CFD Workflow

Use this skill for periodic Cartesian pseudospectral CFD studies, solver
selection, parameter review, convergence assessment, restart planning, and
simulation reporting.

## Safety Gate

Default to planning and static validation. Before installing dependencies,
launching a simulation, submitting an HPC job, restarting a run, or writing
outputs, show:

1. Exact command, working directory, and output destination.
2. CPU, RAM, disk, wall-time, node/GPU request, and expected cost.
3. Input files, environment modules, credentials, and data movement.
4. Overwrite, cleanup, cancellation, and rollback behavior.

Wait for explicit approval for the exact action. Never auto-submit MPI or
scheduler jobs and never delete prior results.

## Required Inputs

- Governing equations and dimensional or nondimensional variables.
- Domain, boundary conditions, initial state, forcing, and observables.
- Solver and numerical method.
- Resolution, dealiasing, timestep/CFL policy, and stopping criteria.
- CPU, memory, disk, wall-time, and output-count limits.
- Scientific acceptance criteria and validation reference.

Stop if any physical assumption, unit, resource bound, or acceptance criterion
is missing.

## Workflow

1. Write a simulation plan containing all inputs and hard resource limits.
2. Select a verified FluidSim solver and inspect its generated default
   parameters before changing values.
3. Check domain periodicity, variable definitions, forcing semantics, FFT
   backend, grid shape, and dealiasing.
4. Estimate memory, output growth, wall time, and checkpoint frequency.
5. Generate a dry-run configuration for review.
6. After approval, run one tiny serial pilot before any production or MPI run.
7. Inspect CFL and timestep history, divergence/constraints, conservation
   budgets, spectral tails, residuals, and output growth.
8. Refine grid and timestep independently; quantify sensitivity of reported
   observables.
9. Validate against an analytical, manufactured, benchmark, or independently
   reproduced result when available.
10. Record parameters, package/platform/backend versions, logs, output
    inventory, hashes, and restart lineage.

## Solver Guidance

Common solver families include two- and three-dimensional Navier-Stokes,
Boussinesq, stratified, shallow-water, wave, plate, spherical, and reduced
models. Availability does not establish suitability. Verify equations,
geometry, boundaries, variables, and diagnostics against the selected solver.

For forcing, record the forced variable, normalization, wave-number band,
random seed/state, injection target, and measured injection. For time
advancement, check CFL, fast-wave and diffusive limits, maximum timestep, and a
smaller-step comparison.

## Restart Rules

Treat restarts as new controlled actions. Verify solver, grid/domain, state
variables, versions, forcing state, source checksum, target time, destination,
and resources. Do not evaluate untrusted parameter expressions. Resolution
changes require a dedicated reviewed workflow.

## Scientific Acceptance Gate

Do not label a run "DNS", "converged", "validated", "steady", or "physically
correct" from stable execution or smooth plots alone. Require:

- Resolution and dealiasing evidence.
- Timestep sensitivity.
- Conservation and budget checks.
- Grid/time refinement.
- Benchmark or independent comparison.
- Complete provenance and uncertainty.

## Deliverables

Return:

- `simulation-plan.json`
- `resource-estimate.md`
- `pilot-review.md`
- `convergence-report.md`
- `artifact-manifest.json`
- Approved configuration or job script at a new path
