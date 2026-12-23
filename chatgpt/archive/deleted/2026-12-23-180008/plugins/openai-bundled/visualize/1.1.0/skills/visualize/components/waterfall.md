# Plot.waterfall

```js
Plot.mount(host, {
  y: { label: "Revenue", tickFormat: "$~s" },
  marks: [
    Plot.waterfall(
      { "New sales": 12000, Upgrades: 7000, Rebates: -2000, Refunds: -4000 },
      { beginning: 100000 },
    ),
  ],
});
```

The example ends at $113,000. Sort independent drivers by descending signed change even if the prompt lists them out of order. Put the largest gain first, then smaller gains, then losses from smallest magnitude to largest. Keep an explicit sequence, dates or causal steps. The mark keeps the supplied order.

Set units on the plot. For dollars, `"$~s"` gives compact ticks such as $80k. For counts use `y:{label:"Orders"}`. Leave precision automatic so even a small change on a large balance has distinct ticks.

`Plot.waterfall(rows, {x:"event", y:"delta", beginning:100})` accumulates ordered changes. Pass a named object of signed changes or rows with field names `x` (default `"name"`) and `y` (default `"value"`). Use finite numbers and unique labels. Reserve Beginning and Ending for the totals.

`beginning` defaults to zero. Omit `ending` to compute the balance. An explicit ending overrides the displayed total. When balances stay on one side of zero and span less than a quarter of the zero-based scale, the outer labeled grid lines bound a closer view and the accessible description explains the omitted zero. Use `focus:false` to keep zero or `focus:true` to request detail when safe. Set the y scale on the plot. An explicit domain or zero setting takes precedence over automatic framing. Additional native bar options apply to the bars.

Omit `tip` for a grouped readout. Use `tip:false` to disable it or set a custom `title` or tip configuration for native bar inspection.
