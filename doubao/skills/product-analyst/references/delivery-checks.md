# Unit economics, market and validation checks

Use one currency and period for all terms. Label observed inputs, estimates and
unknowns; show formulas rather than unsupported point forecasts.

- Let `r` be recognized revenue per paying user per period, `v` variable cost per
  user in that period and `F` period fixed cost. Revenue target `R` requires
  `N=ceil(R/r)` for positive `r`. Contribution target `C` requires
  `N=ceil(C/(r-v))`; profit target `P` requires
  `N=ceil((P+F)/(r-v))`. Break-even uses `P=0`.
  These last formulas need positive contribution; if `r-v<=0`, more users do not
  reach a positive profit target under this model. Do not call contribution
  "revenue", or answer a profit question using revenue-only user count.
- Distinguish GMV/transactions, platform recognized revenue, MRR/ARR, gross profit
  and operating profit. Account for refunds, take rate, cloud/support, fulfillment
  and acquisition costs without double counting. ARR is an annualized recurring
  run rate, not automatically collected annual revenue.
- Transaction revenue includes the actual time/frequency dimensions. For a
  boarding example: eligible paying households × trips/year × boarding days/trip
  × price/day × platform take rate. Do not mistake daily price for order value;
  bound demand by supply and label all assumptions.
- Model each funnel rate with its actual denominator:
  exposures × reach rate × activation rate × paying conversion rate.
  If starting from already-reached users, do not apply reach again.
  Required conversion is target payers / eligible reached users (or the relevant
  preceding stage). A value above1 is infeasible, not a recommended threshold.
  Zero reach makes the ratio undefined. Check attainable volume and measurement
  window; a proposed minimum must actually meet the target.
- Set evidence-based continue/adjust/stop boundaries, sample and time window.
  Make outcomes mutually exclusive and retain an insufficient-evidence route.
  Do not impose arbitrary universal conversion or retention thresholds.
- Separate theoretical need, addressable paying demand and reachable share.
  Account for free/subsidized substitutes, willingness to pay, installation/
  eligibility, channel access and team capacity. Use ranges and verification
  actions rather than multiplying unverified market statistics into certainty.
- Validate competitor events and business mechanisms separately. One company
  exiting or being privatized is not disproof of the whole model. Evaluate free
  versus paid options using one-time local value and ongoing service costs.
