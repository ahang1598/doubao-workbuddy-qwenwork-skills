# Labeled select

Keep the label visible. The module styles the selection and sizes it to its text.

```html
<label class="dashboard-dropdown"
  >Group by
  <select class="form-select" id="group">
    <option value="region">Region</option>
    <option value="team">Team</option>
  </select>
</label>
```

Listen for `change` on the select. Recompute groups from the original rows and call `view.update(options)`.
