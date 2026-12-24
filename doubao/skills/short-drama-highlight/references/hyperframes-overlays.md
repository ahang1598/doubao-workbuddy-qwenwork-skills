# Local HyperFrames overlays

## Choose a template

Use the bundled templates for Chinese-language footage. The silver template uses cooler accents. The dark template uses warm accents and can use the original fire atlas if the local file is available. Select by contrast and available space around the faces, main action and existing captions. Use the user's title first, otherwise the original title when verified. If unknown, write a short title grounded in the retained highlight; do not present it as the original drama name or use placeholder text. Keep the corner badge and disclaimer and respect user-supplied wording and visibility. To change the badge or disclaimer text, edit its visible artwork in the task's `index.html`.

## Export and use the asset

Prepare the project with the measured output canvas, frame rate and total frame count. Include the default two-second ending unless the user requests otherwise. The title defaults to horizontally centered in the lower part of the picture. `--title-offset-y` is a percentage of canvas height relative to the template's original position; the default is `10`, and negative values move it up. The element duration options use milliseconds, `-1` holds to the end, `0` hides the element. The preparation script copies the font and GSAP into the project. The dark template keeps its warm animated plate if the atlas is absent.

### Verify the title against protected regions

Before preparing the overlay, review the rough cut at every retained shot where the title would be visible, including during its entrance and the ending. Record the output-time intervals and normalized xyxy boxes (relative to the output canvas, origin at top-left) of everything the title must not cover: faces, existing nameplates, burned-in or added captions, key actions, props and on-screen text. Mark the full shot if the overlap timing is uncertain. Write them to `title-protection.json` (use an empty `intervals` array only after confirming no protected content enters the title band):

```json
{
  "intervals": [
    {"start": 0.0, "end": 2.8, "label": "nameplate", "boxes": [[0.28, 0.42, 0.40, 0.74]]},
    {"start": 4.2, "end": 5.6, "label": "existing caption", "boxes": [[0.08, 0.86, 0.92, 0.98]]}
  ]
}
```

Pass the plan to the preparation script. It computes the template's actual title footprint for the chosen style, canvas, title text and offset, merges the protected overlaps into the title hide ranges, applies them to the task copy, and writes `title-safety.json` into the project. The receipt must report `"status": "passed"` before the overlay is rendered. Use `--title-ms 0` to hide the title for the whole output if continuous protected content leaves no safe window; hide only the title and keep the corner badge and disclaimer unless separately instructed. Separate `--title-hide-range START:END` values (start-inclusive, end-exclusive seconds on the output timeline, not source timecodes) remain available for intervals not represented by a box.

```bash
python3 "$skill_dir/scripts/prepare_overlay.py" "$project" --style silver \
  --title "$title" --width "$width" --height "$height" --frames "$total_frames" --fps "$fps" \
  --protection-plan title-protection.json
```

To check a plan against explicit hide ranges without preparing a project, run `check_title_safety.py` with the same canvas, title and timing arguments plus any `--title-hide-range` values. It returns `"status": "passed"` only when every active overlap is fully covered; otherwise it lists the gaps, conflicting boxes and the `required_hide_ranges` to add, or use `--title-ms 0`.

```bash
python3 "$skill_dir/scripts/check_title_safety.py" title-protection.json --style silver \
  --title "$title" --width "$width" --height "$height" --frames "$total_frames" --fps "$fps"
```

Use a compatible local HyperFrames, Node.js, Chrome/Chromium and FFmpeg. Check `hyperframes --version` and `hyperframes render --help`. If absent, install a known compatible HyperFrames version in a task tool directory, for example `npm install --prefix "$work/tools" hyperframes@0.8.26`, and use its `node_modules/.bin/hyperframes`. Set `HYPERFRAMES_BROWSER_PATH` if the browser is already installed at a host-specific path.

```bash
HYPERFRAMES_NO_UPDATE_CHECK=1 HYPERFRAMES_NO_TELEMETRY=1 \
  hyperframes render "$project" --format webm --fps "$fps" --workers 1 --output "$overlay"
ffprobe -v error -show_streams -show_format -of json "$overlay"
```

Decode WebM with `libvpx-vp9` to verify actual alpha. Review composited frames during entrance, held graphics and the ending, and on both sides of each title visibility change. Confirm the `title-safety.json` receipt is `passed`, the title is absent on blocked frames, faces and action remain clear, and existing text remains readable. If a remaining overlap is visible, add its box and interval to `title-protection.json` and prepare the project again before delivery. Pass the verified file directly to [the final compositor](local-editing.md#export-the-finished-highlight). If the graphics are required and local rendering fails, continue checking the rough cut and identify the unfinished layer.
