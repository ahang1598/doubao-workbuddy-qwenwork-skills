# Filter chips

Use `<dash-filters id="scope"></dash-filters>` in the controls row. List each affected block and build options from the full dataset. An absent selection leaves the dimension unrestricted.

```js
const scope = document.getElementById("scope");
scope.items = [
  {
    id: "region",
    label: "Region",
    blockIds: ["sales"],
    options: ["East", "West"].map((value) => ({ value, label: value })),
  },
];
function draw() {
  const { region } = scope.value;
  render(rows.filter((row) => !region || row.region === region));
}
scope.addEventListener("change", draw);
draw();
```

Here `render` updates the chart and its totals. Reset with `scope.value = {}` and redraw.
