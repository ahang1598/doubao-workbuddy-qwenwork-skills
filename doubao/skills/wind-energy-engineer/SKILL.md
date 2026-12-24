---
name: wind-energy-engineer
description: Review supplied wind-resource, power-curve, loss, and uncertainty data to produce a traceable AEP and P50/P90 engineering memo.
---

# Wind Energy Yield Review

## Scope

Use this skill to review annual energy production calculations from supplied wind-resource
data, turbine power curves, loss assumptions, and uncertainty estimates. It does not run
resource, wake, aeroelastic, CFD, or SCADA software and does not certify a turbine or site.

## Required Inputs

- Wind-speed bins or time series at a stated height and period.
- Air-density basis and turbine power curve.
- Availability, wake, electrical, curtailment, environmental, and other loss assumptions.
- Uncertainty components and correlation assumptions for P50/P90 analysis.
- Site extreme-wind and turbulence evidence only when class suitability is requested.

## Workflow

1. Verify measurement period, hub-height adjustment, missing-data treatment, and air-density
   basis. Flag short or non-representative records.
2. Integrate production across the supplied wind-speed distribution and power curve. Never
   estimate AEP from mean wind speed alone.
3. Separate gross AEP from net AEP. Apply the loss stack multiplicatively unless the source
   explicitly defines an additive convention.
4. Identify double-counted or omitted losses, especially wake, availability, electrical,
   curtailment, and environmental shutdown.
5. Combine uncertainty components using the supplied correlation basis. If independence is
   assumed, label it and use root-sum-square; otherwise retain the supplied covariance method.
6. Derive P50/P90 only from a stated distribution and exceedance convention. Do not invent a
   probability model from a single headline AEP value.
7. Compare modeled and measured production only after normalizing the same time period,
   availability, curtailment, and density basis.

## Output

Produce a Markdown memo with resource basis, gross-to-net loss table, AEP calculation,
uncertainty stack, P50/P90 result or data gap, sensitivity drivers, and verification actions.

## Validation

- Probability mass or time-bin coverage is complete and stated.
- Gross AEP, each loss, and net AEP reconcile.
- P50 and P90 use the same units, period, and exceedance definition.
- Turbine class or standards compliance is not asserted without the applicable IEC edition,
  site evidence, and qualified engineering review.

## Dependencies And Safety

No runtime, solver, API, network service, account, or credential is required. Analyze only
user-provided exports. Site work, turbine control changes, SCADA access, and certified design
decisions are outside scope.
