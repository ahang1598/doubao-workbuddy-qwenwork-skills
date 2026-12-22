# Terminal visualizations

Reproduce the terminal's character grid and interaction model. The browser is the renderer, not the design vocabulary. Apply these rules inside the terminal screen; keep explanatory controls and ordinary visualization styling outside it.

## Start with the screen, not a web layout

Use the user's screenshot, output, recording, or existing TUI as the reference. Establish its columns × rows, important states, and relevant keys. Match the font, palette, cursor, and spacing when known; otherwise choose a reasonable terminal baseline and identify the preview as proposed. Do not imply it is captured output or that a command actually ran. Don't hold up a small sketch for exhaustive setup.

Identify whether this is scrollback, inline output, or a bounded/full-screen TUI. Keep the surrounding prompt, transcript, or footer when needed to judge how the view opens, acts, and returns; do not turn an inline view into a separate window.

Preserve column starts, blank rows, indentation, line breaks, borders, padding, truncation, and footer positions. Build panels, tables, and menus from the same cell grid. A collection of monospace HTML cards is not a terminal layout.

## Choose the smallest faithful renderer

For a static TUI sketch in Codex chat, use a fenced block labeled `Terminal` so it renders as monospaced code. When trying the keys would help the user decide, use an interactive preview and wire up the keys under discussion.

For a rendered preview, choose the pattern that fits:

| What needs showing | Quick pattern |
| --- | --- |
| Static output or a few proposed screens | One `<pre>` with explicit lines; add inline spans only for terminal text styles. |
| A table or menu with independently styled fields | An HTML table with explicit cell-based column widths and one row per terminal row. |
| A proposed animation or interaction | Redraw the character grid as time advances or input arrives. For a keyboard action, bind the actual key in the focused terminal preview. |
| Recorded output with cursor movement, erasing, redraws, or alternate screens | Use a terminal emulator such as xterm.js, or replay an existing terminal recording. A color-only ANSI converter is insufficient. |
| Exact appearance without interaction | Capture the actual terminal at the intended size. Keep the output or recording alongside the image. |

Prefer `<pre>` for an already composed frame; use a table when named columns make the code simpler. Neither needs one DOM element per character. The requirement is faithful cell geometry, not a particular HTML representation. Do not build a shell, backend connection, or full emulator just to compare a few states.

## Keep the character grid intact

- Choose explicit dimensions, such as `80 × 24`; measure space in cells and rows. Use one monospace font and consistent font size and line height. Disable optional ligatures unless they are part of the target. Keep color spans inline with the same metrics and no added padding, margins, or letter spacing.
- For a bounded TUI, rows are a budget too. Handle overflow using the target's scrolling, paging, or clipping behavior; don't grow the screen to fit its contents. Keep footer and feedback positions stable where the design calls for it.
- Use `white-space: pre`, not `pre-wrap`. Calculate wrapping or truncation for the terminal width and emit explicit newlines. Do not let CSS wrap long words, spread columns with flexbox, or stack terminal panels at a browser breakpoint.
- `1ch` is useful for narrow monospace characters, but not every glyph occupies one cell. JavaScript `.length`, `.slice()`, and `.padEnd()` are not display-width operations for arbitrary Unicode. Match the target's cell-width behavior; preserve grapheme clusters, combining marks, and double-width characters. For mixed scripts or emoji, use compatible terminal width handling or a real capture and check the actual font. A width helper cannot force browser fallback glyphs onto the grid; use an emulator or capture if they don't align. Don't silently substitute different glyphs.
- Match tab stops or expand tabs using the target's rules. Apply terminal styles such as foreground/background, inverse selection, and underline without changing geometry. Use text or terminal glyphs, not browser icons, for terminal symbols.

## Structure a text frame or table

Keep frame data separate from rendering: an array of lines for `<pre>`, or rows of fields plus their widths for a table. Generate terminal wrapping, blank rows, selection markers, and separators from that data. Keep the outer preview viewport separate from the screen, so surrounding layout cannot change its geometry.

A minimal pattern for an already laid-out plain-text frame:

```html
<div class="terminal-viewport">
  <pre class="terminal-screen" aria-label="Proposed terminal output"></pre>
</div>
<style>
  .terminal-viewport {
    max-width: 100%;
    overflow-x: auto;
  }
  .terminal-screen {
    --cell-h: 18px;
    margin: 0;
    padding: 0;
    border: 0;
    width: 80ch;
    white-space: pre;
    overflow-wrap: normal;
    word-break: normal;
    tab-size: 8;
    font:
      14px/var(--cell-h) ui-monospace,
      monospace;
    font-variant-ligatures: none;
    font-kerning: none;
    letter-spacing: 0;
  }
</style>
```

Scope these styles to the preview, match the target's colors and metrics, and populate the screen with `textContent = lines.join("\n")`. For styled runs, create text nodes inside spans; do not inject captured output as HTML. Validate that the lines fit the chosen cell width. A helper using `padEnd` is appropriate only for explicitly restricted one-cell text, such as printable ASCII fixtures.

For a table, use one `<tr>` per terminal row and one cell per field, not per character. Include gutters, selection markers, and box-drawing separators in the column budget. Set the table width to exactly the sum of its `<col>` widths; `width: 100%`, percentages, and automatic layout can distribute extra space. For example, this 44-column row uses the shared screen metrics above:

```html
<table class="terminal-screen terminal-table" aria-label="Proposed server list">
  <colgroup>
    <col style="width: 2ch" />
    <col style="width: 18ch" />
    <col style="width: 24ch" />
  </colgroup>
  <tbody>
    <tr>
      <td><span class="terminal-run">› </span></td>
      <td><span class="terminal-run">calendar</span></td>
      <td><span class="terminal-run"> Needs sign-in</span></td>
    </tr>
  </tbody>
</table>
<style>
  .terminal-table {
    width: 44ch;
    table-layout: fixed;
    border-collapse: collapse;
    border-spacing: 0;
  }
  .terminal-table th,
  .terminal-table td {
    padding: 0;
    border: 0;
    font: inherit;
    text-align: left;
    vertical-align: top;
  }
  .terminal-table .terminal-run {
    display: block;
    height: var(--cell-h);
    line-height: var(--cell-h);
    white-space: pre;
    overflow: hidden;
  }
</style>
```

Use literal spaces or reserved columns for terminal padding, not extra CSS cell padding. Keep child text styles at the same metrics. Table row/cell `height` is a minimum, not a hard limit; the single-line wrapper avoids content stretching the row. Lay out or truncate text before rendering; clipping is a guard, not a way to hide content the design needs. Inspect actual row heights and column positions.

## Make box-drawing characters connect

Zero padding and spacing are necessary but do not guarantee joined glyphs. Font ink may not reach the cell edges, fallback glyphs may differ, and extra line height can leave vertical gaps. The sample font and row height above are starting values, not universal terminal metrics; `line-height: 1` is not a universal fix.

Use a font covering the actual glyphs and match the target's cell width and row height. Give text and border runs the same metrics, with no margins between rows or letter spacing between glyphs. Border characters occupy cells too; don't add CSS table borders on top of them. Test corners and intersections as well as straight lines, including across HTML cell boundaries:

```Terminal
┌────┬────┐
│    │    │
├────┼────┤
│    │    │
└────┴────┘
```

After fonts load, inspect the rendered joins at the intended display scale. Check the selected row too: highlighting must not move or thicken its borders. If the font still leaves seams at the target's metrics, use an emulator renderer with custom box-drawing glyphs, or capture the actual terminal. For a small authored mockup, drawing just those strokes on the same cell grid is also an option; retain the underlying characters and don't redraw the rest of the interface. Do not claim a generic monospace font guarantees continuous borders across hosts.

## Narrow previews are not terminal resizes

Preserve the chosen frame's columns when the surrounding viewer gets narrower. Use a clearly indicated outer viewport for panning, a readable whole-frame scale, or a full-size image. Do not hide important columns or shrink text beyond useful reading size just to fit. The outer viewport is a preview affordance, not a new scrolling panel inside the depicted TUI.

If resizing is part of the design, change the declared column/row count and generate a new terminal layout. Make that size visible. Do not use CSS reflow as a substitute. xterm.js's FitAddon changes the terminal dimensions; it is not a zoom control for a fixed recording.

## Model terminal behavior, not browser behavior

Keep navigation, selection, prompts, scrolling, and key hints consistent with the target. Only add mouse interaction if that terminal interface supports it. Do not invent hover cards, rounded form fields, clickable rows, browser dialogs, smooth transitions, or extra toolbars inside the terminal.

For a simple exploration, store a few frames and replace the screen when its state changes. Put scenario, playback, or size controls outside the screen, clearly separate from product controls. If testing keyboard behavior, handle the relevant keys only while the preview has focus; preserve ordinary document/browser navigation outside it. Provide an accessible text description or equivalent controls without turning the terminal into a browser form. Do not execute commands from a mockup.

If the terminal has focus, preserve it across redraws, including resize and simulated asynchronous updates: keep a stable focus target or restore it after replacement. Don't steal focus from surrounding controls. Keep focus and the selected item in sync. Dispatch shortcuts for the active screen only. A state change must not silently strand keyboard input on the document body.

## When the source is a terminal stream

Use an emulator for carriage returns, cursor addressing, erase commands, scroll regions, and alternate-screen output. Stripping ANSI sequences does not reconstruct the resulting screen. For example, `Working 10%\rDone\x1b[K` replaces and clears the line; it is not a transcript containing both messages.

With xterm.js, initialize the captured `cols` and `rows`, open it in a measured container, and await the `write(data, callback)` callback before reading its buffer. That callback confirms parsing; for screenshots, also wait for fonts and the rendered frame. Keep original PTY line endings (`convertEol: false`). For authored lines, join with `\r\n` or intentionally enable conversion: bare `\n` moves down without necessarily returning to column zero. Replay recorded resize events when relevant. Disable stdin for output-only previews, and don't add link, clipboard, or remote-shell integrations the demonstration doesn't need.

Use a pinned emulator version in a supported environment. Check font/Unicode compatibility rather than assuming one emulator matches every target. If the viewer cannot load the runtime, render an image instead of leaving a broken embed.

## Check before showing or saving

Compare against the reference at the same column/row count. Check border joins, column starts, a long label at the right edge, the selected row and cursor, and any wide or combining characters actually used. Inspect a narrow preview too: does the frame keep its geometry, with its content still accessible? For an interactive prototype, use the advertised keys through a short sequence such as navigate → activate → return → navigate again, including a resize or state update. Button-click tests alone do not verify keyboard behavior. Check that browser conveniences haven't become unintended product behavior.

Save the agreed rendered result with the brief and its editable frame data, source, or recording. Keep exploration controls and discarded states out of the final design unless they are necessary to explain it. Follow the brief format guide for storage, display, and audience.

## Technical references

- [CSS whitespace behavior](https://www.w3.org/TR/css-text-3/#white-space-property) and [the `ch` unit](https://www.w3.org/TR/css-values-4/#ch).
- [CSS table sizing](https://www.w3.org/TR/CSS22/tables.html#fixed-table-layout) and [line-box metrics](https://www.w3.org/TR/CSS22/visudet.html#line-height).
- [Unicode's terminal-width caveat](https://unicode.org/reports/tr11/): East Asian Width alone is not a complete terminal-width algorithm.
- [xterm.js supported sequences](https://xtermjs.org/docs/api/vtfeatures/), [terminal API](https://xtermjs.org/docs/api/terminal/classes/terminal/), and [options](https://xtermjs.org/docs/api/terminal/interfaces/iterminaloptions/).
- [xterm.js custom glyphs](https://xtermjs.org/docs/api/terminal/interfaces/iterminaloptions/#customglyphs) can join box-drawing strokes independently of font ink; this does not apply to its DOM renderer.
- [asciicast recording format](https://docs.asciinema.org/manual/asciicast/v3/) for dimensions, output, and resize events.
