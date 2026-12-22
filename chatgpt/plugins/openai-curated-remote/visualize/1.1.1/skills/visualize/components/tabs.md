# Tabs

Place `<dash-tabs id="views" aria-label="Measure"></dash-tabs>` above the content it controls. Keep values unique and stable.

```js
const views = document.getElementById("views");
views.items = [
  { value: "orders", label: "Orders" },
  { value: "sales", label: "Sales" },
];
views.value = "orders";
views.addEventListener("change", () => render(views.value));
render(views.value);
```

The tabs handle keyboard navigation. Your `render` function changes the visible content. Setting `value` in code is silent. Use `variant="underline"` for navigation.
