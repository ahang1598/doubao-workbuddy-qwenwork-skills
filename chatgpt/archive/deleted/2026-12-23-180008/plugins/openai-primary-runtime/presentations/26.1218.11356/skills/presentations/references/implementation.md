# Local PowerPoint workflow

Read before creating or editing a local PPTX. Do not modify this skill's files while making a deck.


## Runtime and paths

Call `load_workspace_dependencies`. Use its Node.js executable, Node.js packages, override binaries and Python executable as `RUNTIME_NODE`, `RUNTIME_NODE_MODULES`, `RUNTIME_BIN_DIR` and `RUNTIME_PYTHON`. Do not install substitutes or modify the bundled dependencies.

Set `SKILL_DIR` to this skill's absolute directory, `workspaceDir` to the task directory, `TMP_DIR` to a private build subdirectory, and `FINAL_PPTX` to a new file in a separate output subdirectory. Create both directories before export. For bare imports in authored `.mjs` files, link `node_modules` inside the build directory to `RUNTIME_NODE_MODULES`. Run plain JavaScript `.mjs` files with `RUNTIME_NODE`.

The finalizer checks the draft and writes the final PPTX. Both files must be inside `workspaceDir`. It will not overwrite an existing output, and its validation report must stay outside the output directory. Use a new output filename for each revision. If the user requests another destination you have permission to write to, validate locally first, then copy the file there unchanged. For edits to an existing local PPTX, copy the validated final file back to its original path unless the user requests a copy or another destination. Preserve the source when using it as a template.

## Typography and geometry

Keep template fonts and slide dimensions. For a new deck, use 16:9 unless the brief specifies another size. To use the [default font](../style_guidelines.md#design-for-the-content), call `resolvePresentationFont()`; it selects from the installed runtime fonts. Choose one available family and pass it by name using `fontFamily`. Preserve a pair when the task requires it. Use `availableFonts` when supplying an independently verified inventory for default selection. Declare the matching [font policy](finalization.md#declare-file-validation-requirements) before creating the deck.

Define the deck family once and reuse it for every role, including map labels, tables, charts and chart backup cells. `applyPresentationChartFont(chart, {fontFamily})` sets the chart title, axis, legend and label defaults without adding a title. If the chart title has its own role, apply that role’s font after setting the chart defaults. Use a script fallback where the chosen family lacks a required character.

Geometry and numeric `fontSize` use CSS pixels at 96 DPI. For PowerPoint point sizes, use an explicit unit string, such as `shape.text.style = { fontSize: "20pt" }`; structured run sizes also accept `"20pt"`. Native paragraph indentation is a documented exception: follow `references/native_bullets.md` in the installed skill. Do not copy small raw indentation numbers from older examples. For numeric setters, convert points with `pt * 96 / 72` and keep fractional pixels. In a plain subtitle, align wrapped lines with the first line and clear inherited list indents unless the template calls for them.

Use `$ARTIFACT_TOOL_DOCS/API_QUICK_START.md` for runnable JavaScript and `$ARTIFACT_TOOL_DOCS/api/API_DOCS.md` for the objects you need. Put source citations in the relevant slide's speaker notes. Export a draft in the private build directory, then follow `references/finalization.md` for validation and delivery.

## Shared PowerPoint layouts

Start from the matching supplied layout when possible. For a new local PowerPoint, define each repeating text role once with `container_tools/native_layout_slots.mjs`. Give each layout slot a distinct index. Place recurring artwork on the body master or layout only when the slide design calls for it. Preserve any header line the supplied template requires. Use separate masters when a cover needs different fixed artwork. Inspect the master, layout and slide together for numbering. Keep the cover unnumbered. On numbered body slides use one native page field in the prescribed position. When the kicker carries the page number, leave the footer unnumbered. When the footer carries the number, leave it out of any section kicker.

```js
const master = presentation.masters.add("Body master");
const layout = presentation.layouts.add("Performance review");
layout.setParentLayoutId(master.id);
const title = defineLayoutSlot(layout, {
  name: "Title", type: "title", index: 0, position: titleBounds, style: titleStyle,
});
addSlideNumber(master, { position: folioBounds, style: folioStyle });
// When the brief supplies this classification, add it once on each applicable master.
addClassification(master, { text: classification, position: stampBounds, style: stampStyle });
const page = presentation.slides.add({ layoutId: layout.id });
fillLayoutSlot(page, title, finding);
```

Import the functions above from the helper. For a dark cover, pass `darkBackground: true` to the classification helper. Keep the audience and italic date in separate editable roles. Define additional slots only for the text roles the layout uses. Fill the relevant slots with each page’s copy. Leave their style and positioning on the layout so a single change in Slide Master propagates. Check the exported file in PowerPoint with two slides sharing a layout, including a change to a shared element on a disposable test copy. For charts, tables and slide-specific notes, use the individual slide as their owner.
