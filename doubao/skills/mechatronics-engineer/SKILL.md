---
name: mechatronics-engineer
description: Review supplied mechatronic requirements and evidence, trace cross-domain errors, and produce an integration risk and verification matrix.
---

# Mechatronics Integration Review

## Scope

Use this skill to review a mechatronic design from supplied requirements, diagrams,
measurements, calculations, and test results. It does not run CAD or control software,
program controllers, tune live hardware, or authorize commissioning.

## Required Inputs

- Position, velocity, force, cycle-time, payload, and environmental requirements.
- Mechanical transmission, gear ratio, backlash, compliance, and inertia data.
- Sensor location, resolution, sample rate, latency, and calibration evidence.
- Actuator continuous/peak ratings and duty cycle.
- Control-loop results or measured response if stability is in scope.

## Workflow

1. Build a requirement-to-domain table covering mechanical, electrical, sensing, controls,
   firmware, and environmental constraints.
2. Create an end-to-end error budget. Keep repeatability, accuracy, resolution, backlash,
   compliance, calibration, and thermal drift as separate contributors.
3. Trace every error source between the sensor and load. Flag upstream sensor placement that
   cannot observe downstream backlash or compliance.
4. Review actuator and transmission evidence together: load torque, acceleration torque,
   efficiency, duty cycle, peak duration, reflected inertia, and margin.
5. Review the supplied control evidence for bandwidth, resonance separation, saturation,
   settling, and payload sensitivity. Do not invent gains or claim stability from a plot alone.
6. Classify each open issue by owning domain and define the smallest discriminating test or
   analysis that can separate competing causes.
7. Build a verification matrix mapping each requirement to method, evidence, result, owner,
   and unresolved gap.

## Output

Produce a Markdown integration-review memo with:

- requirements and interfaces;
- error budget;
- actuator/transmission evidence table;
- cross-domain risk register;
- requirement-to-verification traceability matrix;
- proposed next checks and explicit stop conditions.

## Validation

- Each conclusion traces to supplied evidence.
- Accuracy is not substituted by repeatability or encoder resolution.
- Mechanical errors downstream of the sensor remain visible in the budget.
- Proposed hardware or control changes are not executed and require separate approval.

## Dependencies And Safety

No runtime, script, CAD tool, controller, API, network service, account, or credential is
required. Live tuning, motion, firmware flashing, wiring changes, and commissioning are
outside scope.
