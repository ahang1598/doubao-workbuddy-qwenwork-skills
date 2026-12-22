# Plot.pie

```js
Plot.mount(host, {
  marks: [Plot.pie({ Used: 7, Free: 3 }, { innerRadius: 0 })],
});
```

`Plot.pie(rows, {category:"region", value:"sales", innerRadius:0})` sums repeated labels. Supply nonnegative amounts with a positive total. Both forms accept a `palette` of colors in slice order and `format: value => "$" + value` for amounts in tips and accessible labels. The default is a donut. `innerRadius` is a fraction from zero inclusive to one exclusive.

- For rows, `category` and `value` default to `"name"` and `"value"` and accept fields or accessors. An explicit plot color domain must include every slice.
- For named values, use `Plot.pie({Used:7,Free:3}, {center:"70%", innerRadius:0.7})`. This form also accepts `startAngle` (90 degrees), `sweep` (−360 degrees, nonzero and at most 360 in magnitude) and `center` (defaults to the total).
