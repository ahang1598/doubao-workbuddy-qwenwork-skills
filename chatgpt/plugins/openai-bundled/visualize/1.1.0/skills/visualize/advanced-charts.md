# Advanced charts

Use the section that fits the question. Start with the quantity the reader cares about and the comparison that could change their conclusion. Respect an explicit chart or layout request.

## Composition and annotations

Keep the main comparison visible together. Use available width before adding height. Put distinct supporting views side by side when they fit. Share headings and keys. Leave more space between groups than within them.

When several measures describe the same items, start with one compact row per item. Include a comparable overall result in the same format. Give the primary measure the widest visual column, with one scale across rows. Order rows to reveal the pattern. If a second measure explains the first, give it a smaller visual column alongside, with its own scale. Keep the rows aligned as the view narrows. Move secondary calculations and repeated detail into inspection before stacking or shrinking labels.

When both levels and changes matter, prefer connected dots on a common scale for the primary measure. Position shows level, distance shows magnitude, and open → filled endpoints distinguish before from after. Label the signed change so small differences stay readable. When only the change matters, use bars from a common zero.

Label data directly. Keep the main plot near the top. A supporting layer or panel can explain the same result. For instance, align volume below a rate to reveal small samples. If readers must combine two views mentally, try plotting the relationship directly.

Annotate a turning point or exception with its difference from a named reference. Use a fine leader line if needed. Where a boundary separates meaningful regions, label both sides in open space. Use the axis quantities and > or < when clearer. Label only regimes supported by the data.

## Color and visual grouping

At a glance, what stands out and what looks related? Keep labels near their marks. Align comparable values and use space to separate groups. Give the strongest contrast to the answer, less to its closest alternative and little to context.

Start dense plots in neutral tones. Decide which observations matter and why. Use accent colors to reinforce the direction or magnitude of the comparison. Keep secondary classifications available on inspection. Use one [color mapping](SKILL.md#color) for marks, labels, keys and controls. Verify it again after changing the selection.

Color a change by its meaning. Keep changes with no clear benefit or harm neutral.

Keep annotations and highlights in sync with controls. When highlighting a reported count, highlight exactly the observations counted.

For ordered families or repeated measurements, connect successive observations with fine paths behind the points. Sort within each group, use `Plot.line(rows, {x, y, z: "group"})` to group independently of color, and emphasize the selected path. Leave unrelated points unconnected. Encode evidence quality separately from identity.

## Agreement between signals

When two signals estimate one target, express both estimates in target units if possible. Calibrate each on verified observations. Use one scatterplot with identical domains and transforms, a labeled equality diagonal and directional region labels. For positive multiplicative differences, try matching log scales and muted ratio bands (`Plot.areaY` with explicit lower and upper bounds). Label those bands as agreement tolerances. Quantify consequential disagreements and let the reader inspect original inputs and evidence.

Check plausible confounders. Report association on its actual sample and use held-out groups to assess prediction. Mark extrapolations. If the data cannot support calibration, compare ranks or residuals and explain the limit.

## Uncertainty in an estimate

Check the target, independent sampling unit, sample size and local coverage. When supported, calculate and show a confidence interval for the focal estimate on first view. Use a light ribbon for a fitted mean or horizontal and vertical whiskers for a selected pair (`Plot.ruleY` with `x1, x2` and `Plot.ruleX` with `y1, y2`). Transform both endpoints back to display units. Keep the point visible. State level, target and method. Distinguish marginal intervals from joint coverage and fitted means from individual predictions.

For clustered observations, one option is to resample independent groups with replacement, preserve multiplicities and pairing, refit on each common draw and take quantiles at fixed inputs. Check fit failures and stability. When inference is weak, give a reason and show supported sensitivity instead. Supplied ranges, exact histories, accounting identities and enumerated choices do not by themselves justify confidence intervals.

## Decisions under constraints

Compute the attainable frontier and best eligible choice. Label its cost and outcome against the target. Start with that choice selected. Keep the nearest credible alternative inspectable. With many rejected options, use tiny faint dots behind the frontier or reveal them on demand. Even gray crosses can dominate by sheer number. Distinguish a constraint violation from dominance. Preserve discrete steps. Show where the decision reverses as assumptions change. If infeasible, show the best attainable result and the smallest useful relaxation.

## Changes and linked plots

When explaining a change, emphasize what contributed most to the outcome. A large percentage swing in a small group may matter little. For paired comparisons, align before → after values and signed changes. Use percentage points for differences between percentages.

Use a waterfall when the main question is how contributions add up. If they only explain another comparison, summarize them once.

Keep a cumulative outcome and its local drivers in aligned tracks when units or meanings differ. Share a bottom axis and selection across tracks. Explain each color once in a shared key. Give every plot the same x domain, scale type, inset, rounding, width and horizontal margins. Suppress upper x axes with `x: {axis: null}`. Use the same explicit color domain and range for every track and key. Compute the active x once and update all readings together. Recheck alignment on resize. Filtering a contribution view must preserve the original cumulative history.

For flows and stored quantities, distinguish interval totals, rates and state. Reconcile totals with losses and starting and ending balances. Locate a binding limit at the computed time if supported. For sizing, relate the response curve to the limiting interval and show what an increment buys.

Identify any fixed baseline. Check the default, a meaningful alternative and an edge case. After changing controls, trace a point from each class to the source data. At phone width, move secondary labels into inspection before shrinking text or losing the main comparison.

Before designing an advanced chart, read the [worked examples](chart-examples.md#worked-examples-of-analytical-composition). Use only the comparisons that fit the question.
