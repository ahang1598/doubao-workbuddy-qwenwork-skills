# Plot.box

```js
Plot.mount(host, { marks: [Plot.box({ East: [3, 5, 8], West: [2, 4, 9] })] });
```

`Plot.box(rows, {x:"region", y:"ms", whiskers:"minMax", label:"Latency (ms)"})` groups observations by x. Use native `Plot.boxY` for a standard box. Choose this widget for a grouped readout or supplied summaries.

- Pass observations as named arrays or use fields or accessors for `x` and `y`. The default `whiskers:"tukey"` uses 1.5 IQR. Alternatives are `"minMax"` and `{percentiles:[5,95]}` with endpoints in 0–25 and 75–100.
- For supplied summaries, specify `x`, omit `y` and `whiskers`, and include `minimum`, `lowerQuartile`, `median`, `upperQuartile` and `maximum` on each row.
- `label` names the value axis. `color` styles the box and whiskers. Additional native bar options style the box body.

Omit `tip` for a grouped readout. Use `tip:false` to disable it or set a custom `title` or tip configuration for native bar inspection.
