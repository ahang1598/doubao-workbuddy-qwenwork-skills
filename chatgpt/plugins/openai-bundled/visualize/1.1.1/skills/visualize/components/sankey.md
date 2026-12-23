# Plot.sankey

```js
Plot.mount(host, {
  marks: [
    Plot.sankey([{ source: "Web", target: "Paid", value: 8 }], {
      linkStyle: "ribbon",
    }),
  ],
});
```

`Plot.sankey(rows, {stages:["source","via","target"], value:"users", linkStyle:"ribbon"})` traces flows across stages. The default stages are `["source","target"]` and the default weight field is `"value"`. Use at least two distinct fields or accessors. Each positive flow needs a label at every stage. Use finite nonnegative weights. Zero flows are skipped.

`linkStyle` accepts `"stroke"` (default for rows) or `"ribbon"` (default for a matrix). For two stages, `Plot.sankey({labels:["Web","Store"],series:{Email:[4,6],Ads:[2,8]}})` gives each source one weight per distinct destination.

```js
const paths = [
  { source: "Email", target: "Store", value: 4 },
  { source: "Email", target: "Web", value: 6 },
  { source: "Ads", target: "Store", value: 2 },
  { source: "Ads", target: "Web", value: 8 },
];
Plot.mount(host, {
  marks: [
    Plot.sankey(paths, { linkStyle: "ribbon" }),
    Plot.text(["Source"], { frameAnchor: "top-left", dy: 12 }),
  ],
});
```

Without the annotation, use `Plot.mount(host, {marks:[Plot.sankey(paths)]})`. For longer paths pass rows and `{stages:["from","via","to"],value:"count"}`.
