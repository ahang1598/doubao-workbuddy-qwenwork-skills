# Validate and deliver

For live presentations, render, inspect and repair the saved deck through the session or connector. Do not export a PPTX solely to run local validators.

## Local PPTX validation

Set runtime paths and fonts as described in `references/implementation.md`. The finalizer reads a draft PPTX, checks it and writes a separate final file. Keep the source and draft unchanged; use a new filename for the output.

### Declare file-validation requirements

For the local file finalizer, build `requirements` from the actual request and source deck. Live-session checks do not require this options object or a `fontPolicy` configuration. Omit options that do not apply:

- For an ordinary count, pass `requestedSlideCount: N`. For a numbered outline or slide ranges spanning three or more non-cover slides, pass `requestedContentSlideCount: N` and check the exhibits at their positions after the cover. Use this field for a shorter brief that explicitly asks for an additional cover, too. If the outline already includes a cover, count it once in the total. Reserve `explicitTotalSlideCount` for an expressly fixed total or an outline that already counts the cover, `maxTotalSlideCount` for a cap and `approvedFixedTemplateSlideCount` for a required template count.
- Check that slide 1 introduces the deck and the first requested topic follows it. A fixed total, cap or required template count includes the cover within the limit. Base the one- or two-slide exception on the request. For a short deck that explicitly includes a cover, set `requirements.layoutArgs` to `["--cover-role", "cover"]`. For any other new deck, use `["--cover-role", "none"]` only when the brief expressly asks to omit the cover or start directly with content. Put that exact instruction in `coverOmissionRequestQuote`. An ordinary numbered outline uses the default cover. For an unrelated edit, use `["--cover-role", "preserve"]` and pass the original PPTX as `sourcePresentationPath`. If the brief specifically places an exhibit on the cover, use `["--cover-role", "explicit_hybrid", "--allow-cover-chart"]` (or `--allow-cover-table`) and set `coverExhibitRequestQuote` to its exact instruction. For a required template, supply `sourceTemplatePath` instead so the check can find that exhibit on the template cover. Inspect the rendered cover for exhibits drawn as shapes or embedded in an image.
- Use `requiredNativeTableOwnerSlides` and `requiredNativeChartOwnerSlides` for slides that must contain editable tables or charts. For edits and merges, map visible tables to preserve from the untouched sources to their final slide numbers, starting at 1. Keep intentionally hidden extras hidden. Use empty arrays when none are required. The finalizer still checks every chart in the deck.
- For a sample distribution, requested column-and-line chart or labeled waterfall, include the slide in `requiredNativeChartOwnerSlides` and identify the specific chart in `nativeChartContracts`. Use `["3:1:percent-distribution"]` for the first chart on slide 3, or `["6:1:column-line"]` for a combination chart. Use `SLIDE:CHART:waterfall-labels` for a waterfall built from editable stacked bars. The check looks for native point labels or individually named numeric text boxes over the chart. Inspect their signs, contrast and proximity to the intended bars in the render. The finalizer also checks recognizable star-rating frequency charts when no contract was supplied. Declare `count-distribution` only when the brief calls for absolute counts. Count slides and charts from 1 in presentation order. Inspect the exported labels and axes against the embedded data.
- When creating chart workbooks from literal values, supply `chartSources` for every converted chart part. Use the source file and sheet or range when known. If the origin is unknown, say so in the note.
- `requiredEmbeddedWorkbookChartOwnerSlides`: use only when the original workbook or its formulas must be kept. See [editable tables and charts](native_evidence.md) for use across applications and cases where the user requires an image instead.
- The layout check follows slide, layout and master shapes for a full-width rule immediately under a subtitle. Pass `sourceTemplatePath` to preserve a matching rule from the supplied PPTX. When the user explicitly asks for a header rule, pass `requestedSubtitleRuleSlides` and their exact instruction in `subtitleRuleRequestQuote`.
- For a template-matched cover with known title wording, pass `sourceTemplatePath` and `templateCoverTitle: {sourceShapeId, text}`. Use the title shape ID from the source cover and the entire intended output title. This check works independently of deck-wide coverage. If the validator cannot resolve the styling, inspect the source and output in PowerPoint.
- Template coverage options (`sourceTemplatePath`, `requiredTemplateReferenceSlides`, `minimumTemplateCoverageRatio` and associated flags) apply only when the task requires them. Do not invent a percentage of slides to reuse as proof that you followed the template. Always check the source slide dimensions and compare the source and output visually.
- `tableArithmeticContracts`: sums explicitly required by the task. Row and column numbers start at 0; slide and table numbers start at 1. These are required checks. Automatically inferred totals are diagnostics because labels, units and rounding can be ambiguous.
- `materializeLiteralChartWorkbooks`: defaults to `false`. Set it to `true` only when intentionally creating a new workbook snapshot from complete literal chart data. This can be part of authoring a new chart from the supplied data. For an existing chart, make this an explicit repair decision consistent with the user's request, not an automatic response to a failed check. Never substitute a snapshot when source workbook formulas or lineage must be preserved.

Set `fontPolicy` before building. Use `{basis:"default"}` or `{basis:"design", families:[family]}` for a new design. Use `{basis:"user_request", families:[...]}` for a user-specified choice. For a requested pair, copy the exact instruction into `requestQuote`. The receipt records its hash for comparison with the brief. Use `{basis:"reference", families:[...], referencePath, referenceSha256}` for a supplied PPTX/PDF you must match. List the body family first for newly generated chart workbooks. Declare needed script fallbacks in `scriptFonts`. The finalizer checks effective fonts in editable text and used chart workbook cells even when the policy is omitted. The PPTX check flags authored font sizes outside whole or half points, including sizes inherited from an authored layout. Correct the builder and render again. Keep headline fit, subtitle wrapping and clearance to the next object in the visual review. For a permitted pair, compare role assignments against the brief or template in the exported deck. A source workbook used as chart backup must retain its formulas and source values.

### Check the draft and write the final PPTX

This pattern assumes the builder has defined `presentation`, `PresentationFile`, the absolute runtime/task paths, `requirements`, `fontPolicy`, and `expectedSlideSizeEmu` (`"CX,CY"` from the source for template work, or from the intended new canvas). Create the output directory separately from the private build directory.

```js
import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";

const { finalizePresentation } = await import(pathToFileURL(
  path.join(SKILL_DIR, "container_tools/artifact_tool_utils.mjs"),
).href);
const stagingDir = path.join(workspaceDir, ".codex-finalizer");
await fs.mkdir(stagingDir, { recursive: true });
await fs.mkdir(path.dirname(FINAL_PPTX), { recursive: true });
const candidatePath = path.join(stagingDir, "candidate.pptx");
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);

const tableOwners = requirements.requiredNativeTableOwnerSlides ?? [];
const result = await finalizePresentation({
  ...requirements,
  workspaceDir,
  candidatePath,
  finalPath: FINAL_PPTX,
  pythonExecutable: RUNTIME_PYTHON,
  integrityValidatorPath: path.join(SKILL_DIR, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(SKILL_DIR, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: [
    "--expected-slide-size-emu", expectedSlideSizeEmu,
    "--validate-bullet-geometry",
    ...(requirements.layoutArgs ?? []),
    ...tableOwners.flatMap(number => ["--require-native-table-slide", String(number)]),
  ],
  requiredNativeTableOwnerSlides: tableOwners,
  fontPolicy,
  verifyArtifactToolImport: true,
  receiptPath: path.join(stagingDir, `${path.basename(FINAL_PPTX)}.validation.json`),
});
```

Use native title and subtitle placeholders. When a custom text box serves as a heading, name it for its role, such as `Subtitle` or `Panel heading`. The finalizer checks recognized headings for a trailing period and common file labels, including a file label appended directly to a measure. For each source-wording review item, read the heading in context. If the file or process is itself the reader’s subject, keep it. If the words only explain where you got a number, rewrite the heading with the measure and period. Use `requiredVerbatimHeadings` only for exact wording the user or template requires, for example `[{slide: 2, text: requiredTitle}]`. Read every slide, panel, chart and table heading in the rendered deck even when the check passes. Preserve required citations and a separate red bracket above the source footnote on each slide with an unresolved discrepancy.

The finalizer flags obvious leftover template prompts as errors and empty title/body placeholders as review warnings. It checks the PPTX file structure, declared layout and font requirements, editable chart titles and data, and explicit table arithmetic contracts. It also checks that Artifact Tool can import the file before writing the final output. Workbook snapshot creation requires the explicit option above. A private validation report identifies the final file and records checks and warnings. These checks do not prove the slides look good, the facts are correct or the deck works in PowerPoint or Google Slides.

## Review and repair

Before delivery:

1. Reopen the saved presentation and render every final slide. Inspect each slide at full size. Use a contact sheet only for deck-level flow and consistency. Compare edited slides with the originals and template work with the reference.
2. For an edited or merged PPTX, compare each table body against the untouched source render. Check that the first and last populated cells are visible with the expected values. A complete slide count or extracted text can hide a missing table. In a test copy, edit those native cells, save and reopen to confirm both changes. If a table disappeared, restore it as an editable table and repeat the checks. Report which application you tested and any verification gaps.
3. Fix unintended overlap, clipping, wrapping, broken connectors, unresolved placeholders, inconsistent footers or page markers, and chart/data mismatches. Repair and render again in the authoring workflow. For standalone file authoring, export a new draft and finalize to a new filename.
   Give copied connectors unique IDs and bind their ends to the intended shapes and sites. In preserve mode the finalizer can repair a new straight connector that copied a retained original’s creation ID and kept both old bindings far from the drawn line. Both original sites must match the indexed points on unrotated rectangles. It keeps existing copies in place and gives new copies fresh IDs. It rebinds only when both ends match unique, exact rectangle sites with the same indices and number of shapes as the original. Otherwise it frees both stale ends, preserving the drawn line. The finalizer skips ambiguous repairs. Review any `connectorRepair` entries and `connector_endpoint_outside_target` warnings. The receipt gives the total `arrow_count` and up to 100 repaired arrows. Above 100 new endpoint gaps, the warning gives the total and the first 100 examples. Reopen the final PPTX and inspect the arrows even when there are no warnings. The gap check skips grouped connectors and endpoints bound to rotated targets. A standalone inspection can report `connector_source_comparison_needed` when both ends miss their targets on connectors sharing an identity. Compare with the original before changing anything.
4. Confirm the deck satisfies the user request and the narrative remains coherent.
   For each unresolved data issue identified during source review, pass each affected slide number using `--require-data-issue-slide N` in the layout arguments. Place the bracket in its own unbulleted text box immediately above the source footnote. Use the same family and point size as that footnote, in regular weight and explicit solid red (for example `#C00000`). Without a source line, use the deck’s standard footnote size. The checker uses the slide’s source size or a single consistent size from the deck’s other source lines. If neither can be resolved, it screens for tiny text. In the final render with notes closed, compare the bracket with the footnote, check its legibility and confirm it names the affected figure. Read the subtitle separately to confirm it still explains the business result. For a branded deck, compare the rendered cover with a body slide: verify that the body footer shows the whole symbol on its own when the source permits, without clipped strokes or stray letters. Inspect the first and last words in every supplied exhibit, including headings already damaged in the source.
5. Verify researched claims and sourced assets are traceable and cite sources when research informed the deck.
