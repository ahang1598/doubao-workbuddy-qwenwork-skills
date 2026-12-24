---
name: simpy
description: Build and validate discrete-event simulations for manufacturing, queues, logistics, capacity planning, and shared-resource systems.
license: MIT
compatibility: Python 3.9+; model execution requires the SimPy package. Optional analysis may use pandas and plotting libraries.
---

# SimPy Industrial Engineering Workflow

Use this skill when engineering a discrete-event model of processes, queues,
machines, workers, stores, containers, transport, maintenance, or service
capacity.

## Safety Gate

Model design and code review are read-only. Before installing dependencies,
running a long experiment, or writing result files, show the exact command,
destination, estimated repetitions/runtime/output size, and overwrite policy.
Wait for explicit approval. Use a new output directory and bounded runs.

## Required Inputs

- Decision question and measurable acceptance criteria.
- Entities, resources, queues, routes, and process logic.
- Arrival, service, failure, repair, setup, and transport distributions.
- Warm-up period, run length, replications, and random seeds.
- Resource calendars, capacities, priorities, and preemption rules.
- Required outputs and confidence level.

Stop if the time unit, stochastic assumptions, or operational scope is
ambiguous.

## Workflow

1. Draw a process map and define every entity state transition.
2. Create a parameter table with source, units, distribution, uncertainty, and
   calibration date.
3. Choose the correct SimPy primitive:
   - `Resource` for capacity-limited servers or machines.
   - `PriorityResource` for priority queues.
   - `PreemptiveResource` only when interruption behavior is explicit.
   - `Container` for continuous or bulk quantities.
   - `Store`, `FilterStore`, or `PriorityStore` for discrete items.
4. Implement each process as a generator and ensure every wait yields a SimPy
   event.
5. Instrument arrivals, queue lengths, waiting time, service time, utilization,
   throughput, work in process, starvation, blocking, and abandonment as
   applicable.
6. Add deterministic tests for process order, resource release, queue
   discipline, boundary conditions, and deadlock-prone paths.
7. Verify the model against hand calculations or analytical queueing results
   for a simplified case.
8. Validate against observed system data with documented calibration and
   holdout periods when available.
9. Run independent seeded replications; report confidence intervals rather
   than one trajectory.
10. Compare scenarios with common random numbers when appropriate and disclose
    sensitivity to uncertain inputs.

## Modeling Rules

- Keep one time unit across all processes and parameters.
- Use context managers for resource requests so cancellation cannot leak
  capacity.
- Do not use blocking wall-clock calls inside simulation processes.
- Treat warm-up bias, terminating versus steady-state behavior, and initial
  inventory explicitly.
- Separate model logic, experiment configuration, random streams, statistics,
  and reporting.
- A model that runs without errors is not validated.
- Do not turn simulation output directly into operational control commands.

## Deliverables

Return:

- `conceptual-model.md`
- `parameter-register.csv`
- Simulation source code with a configuration object
- `verification-report.md`
- `experiment-results.csv`
- `scenario-comparison.md` with confidence intervals and limitations
- `artifact-manifest.json` with seeds, versions, hashes, and run settings
