# Plot.funnel

```js
Plot.mount(host, { marks: [Plot.funnel({ Visits: 90, Paid: 12 })] });
```

`Plot.funnel(rows, {category:"stage", value:"users"})` shows stages in input order. Hover a stage to see its count and share of the first stage. From the second stage onward, the tooltip also shows conversion from the preceding stage and the drop-off or increase in count. Use named counts or rows. The two channels default to `"name"` and `"value"` and accept fields or accessors. Use finite nonnegative counts. A missing count leaves a gap. Supply at least one measured stage.
