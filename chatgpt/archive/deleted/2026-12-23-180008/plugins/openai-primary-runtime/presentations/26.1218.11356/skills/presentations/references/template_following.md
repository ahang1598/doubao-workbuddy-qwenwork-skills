# Follow the user's template or design

Read this when editing an existing deck or matching a supplied design.

## Determine how to use the supplied deck

Determine whether the user wants to edit the deck, match its design, use it for inspiration or take content from it. Follow its design when asked to match it or use it as a template. If the user supplies a deck only as a source of text, data or images, do not assume they want you to copy its design.

## Inspect before changing

View the supplied slides or reference images together and identify what each one does. Match the cover to the reference that introduces the deck, even when its filename or upload position comes later. Use cues such as a page number, a contents heading and a list of sections to recognize an agenda. Use each reference for its own role. When adapting a whole deck, inspect each source slide before choosing layouts. Check dimensions, text positions, fonts, colors, logos, image crops and footers. Measure distinctive features against nearby elements, such as a circle’s diameter relative to the heading height. When the user requests an exact layout, measure the reference picture frame against the page edges and preserve its proportions. When the brief supplies visual style only, use the palette and type hierarchy. Choose the new image bounds using [Cover design](../style_guidelines.md#cover-design) before selecting or generating the picture. Apply explicit changes to the roles the user named.

For PPTX, under `$ARTIFACT_TOOL_DOCS/api/references/`, read `cookbook/imported-deck.md`, `master.spec.md`, `layout.spec.md`, and `inspect.md`. Use masters, layouts, placeholders, and placeholder summaries to see which elements and styles come from shared masters and layouts.

## Reuse the structure

Preserve the source when using it as a template. For live presentations, reuse or duplicate source slides through the connected session; open a local source through the session workflow when needed. For local authoring, import and reuse or duplicate source slides. Fill existing placeholders and edit existing elements in place. Keep dimensions, masters, layouts, theme, fonts, spacing, image styles and repeated elements unless the task calls for changes. Edit individual slides when possible. Change a shared master or layout only when the change should apply to all slides that use it.

On recurring body layouts, keep the brand label, section label and page number anchored as the content changes. Check adjacent slides for a label that disappears or a page number whose right edge shifts. Correct incidental drift when adapting a design. When the brief requires exact per-slide matching, preserve the supplied positions and omissions.

For an exact template, fit the new content into the existing layout. Remove unused placeholders, but keep required template elements. If the slide count is fixed, fit the content without adding slides. A PDF or image reference may need to be rebuilt as editable objects. Match its appearance and explain any differences that affect the result; do not claim its underlying structure is identical.

## Verify the match

When the brief requests exact styling, compare cover, body and closing titles to their own source layouts wherever supplied. Check the full cover title, the first post-cover heading and any role with a requested override. Preserve which words share a title style and which belong in a subtitle. For local PowerPoints, pass the reference title shape ID and complete intended title to the [finalizer](finalization.md). Resolve inherited styles, then compare the named font face, independent Bold setting, point size and color for each line. Use the full face name on each heading with the same role. Medium and Regular can both have Bold turned off. Check one saved heading against the source before reusing its style. Keep the reference size when reflowing new wording. Check wrapping, alignment, spacing and contrast in the rendered slides.

Compare changed slides with the originals side by side. For a live presentation, render and compare the saved slides through the session or connector. Do not export solely for this comparison. For a requested local PPTX, compare the exported slides. Include every slide that uses a master or layout you changed. Check appearance and editability. A successful import or render does not prove the template was preserved. If the tool loses required elements or styles, investigate and try to restore them in the saved artifact. Ask about an alternative only if the loss prevents the requested result.
