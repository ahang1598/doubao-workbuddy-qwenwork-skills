# Editable bullet lists

Keep the template's paragraph and numbering settings.

For a new unordered PowerPoint list without a supplied list style, use a solid circle (`•`) at 110% of the paragraph text size for a top-level item. Indent a sub-item by one native list level and use an open circle (`○`) at 90% of its paragraph text size. Scale only the markers.

Use `makeNativeBulletParagraphs` from `container_tools/artifact_tool_utils.mjs` for new plain-text lists. This two-level PowerPoint example sets the marker sizes in thousandths of a percent.

```js
const spacing = { hangingPoints: 13.5, spaceAfterPoints: 8 };
const [parent] = makeNativeBulletParagraphs([parentText], { ...spacing, marginLeftPoints: 22.5 });
const [child] = makeNativeBulletParagraphs([childText], { ...spacing, marginLeftPoints: 45 });
parent.paragraphStyle = { bulletCharacter: "•", bulletSizePercent: 110_000 };
child.paragraphStyle = { bulletCharacter: "○", bulletSizePercent: 90_000 };
shape.text = [parent, child];
shape.text.paragraphs.items[0].level = 0;
shape.text.paragraphs.items[1].level = 1;
shape.text.style = {
  typeface: selectedFamily,
  fontSize: 28, // CSS pixels, not points
  color: "#142735",
  autoFit: "none",
};
```

Choose spacing to suit the font and layout; these values are examples, not a required style. Set text styles separately. Use structured text runs for bold phrases or links so their formatting and link targets are preserved.

The paragraph-object API in the verified Artifact Tool 2.8.43 and 2.8.51 runtimes writes `marginLeft`/`indent` as EMU (12,700 per point), and `spaceBefore`/`spaceAfter` as hundredths of a point. For rich or numbered paragraphs, apply the same conversions. This differs from shape-level pixel geometry. For local PPTX output, recheck serialization if the runtime changes. Do not double-convert imported paragraphs.

For live presentations, inspect paragraph properties and rendered slides through the session or connector, and apply repairs to the saved artifact. For local PPTX output, check exported `a:pPr@marL`, negative hanging `indent`, `a:buChar` or `a:buAutoNum`, and paragraph spacing, and run the bullet-geometry check. In either workflow, inspect items that wrap onto another line. Wrapped lines should align with the text above them, not with the bullet. If the first word crowds the dot on the rendered slide, keep the dot’s size and position. Increase the text margin and hanging distance equally so first and wrapped lines move right together. Do not imitate lists with repeated spaces, typed bullet characters or extra text boxes. The number of bullets alone does not make a slide poorly designed.
