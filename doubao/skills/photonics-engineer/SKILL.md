---
name: photonics-engineer
description: Review supplied Gaussian-beam and fiber-link data, calculate optical margins, and produce a traceable design memo without invoking external tools.
---

# Photonics Design Review

## Scope

Use this skill for calculation review of Gaussian beam propagation, lens-to-fiber coupling,
diffraction limits, and optical link budgets from user-provided specifications or measurements.
It does not operate lasers, instruments, or optical-design software.

## Required Inputs

- Wavelength, optical power, beam waist, M-squared value, and propagation distances.
- Lens focal lengths, apertures, and measured or specified losses.
- Fiber length, attenuation, connectors, splices, receiver sensitivity, and design life.
- Temperature, aging, repair, and re-mating allowances when end-of-life margin is required.

If a value is absent, report the missing input instead of substituting a catalog assumption.

## Workflow

1. Check units and distinguish radius from diameter, half-angle from full-angle, and dB from
   linear power ratios.
2. For Gaussian beams, calculate `z_R = pi*w0^2/lambda` and
   `theta = M^2*lambda/(pi*w0)` using consistent units.
3. Check each propagation distance against the Rayleigh range and identify where a ray-only
   approximation is insufficient.
4. For focusing or imaging, compare the requested spot or resolution with the diffraction
   floor before attributing error to lens quality.
5. Build a day-one link budget in dB from launch power minus coupling, fiber, connector,
   splice, bend, and other evidenced losses.
6. Build a separate end-of-life budget by adding only documented aging and service
   allowances. Keep unsupported allowances as scenarios, not facts.
7. Reconcile calculated margin against receiver sensitivity or the stated design target and
   identify the largest sensitivity drivers.

## Output

Produce a Markdown design-review memo containing:

- normalized input table and unit checks;
- beam-propagation or coupling calculation;
- day-one and end-of-life loss budgets;
- margin and sensitivity table;
- assumptions, missing evidence, and recommended verification measurements.

## Validation

- Power additions and losses reconcile arithmetically in dB.
- Day-one and end-of-life figures are not mixed.
- Datasheet, measured, and assumed values are labeled separately.
- Laser hazard class, MPE, or NOHD is not asserted without the applicable standard edition
  and qualified laser-safety review.

## Dependencies And Safety

No runtime, script, API, network service, optical software, account, or credential is
required. The skill reviews supplied data only. Energizing a laser, opening a beam path, or
performing instrument-assisted viewing is outside scope and requires separate authorization.
