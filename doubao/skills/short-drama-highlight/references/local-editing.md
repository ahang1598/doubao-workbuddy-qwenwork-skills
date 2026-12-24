# Clip assembly and export

## Build the cut

Record each occurrence in output order with the source ID, source in/out, timeline in/out, intended audible source, and reason for keeping it. Keep the source cues for motivation, consequence, and the ending identifiable in the manifest. Use separate rows for repeated footage and a requested cold open. Use half-open ranges with the source in point before the out point, both within the media duration. Adjacent hard cuts share an output frame boundary. At each affected join, check the picture and listen to both sides: trim redundant speech only if the remaining lines still connect, and keep key lines intact from the first word through the last audible syllable.

Trim and assemble locally. Download remote sources once into the task workspace and reference the actual files. The bundled runner accepts this cut plan (times in seconds):

```json
{"width":720,"height":1280,"fps":30,"sources":[{"id":"ep1","file":"episode.mp4"}],"clips":[{"source":"ep1","in":2.0,"out":5.5}]}
```

Keep the cut in source chronology by default. For requested ordering exceptions, set `requested_order` with the user’s `instruction` and the affected 1-based `positions`. Retain the runner’s measured duration.

```bash
python3 "$skill_dir/scripts/assemble_highlight.py" cut-plan.json rough.mp4
```

For an existing edit, identify the intended timeline and the requested insert, append, or replacement position. Preserve picture and original audio together, and use hard cuts and original speed by default. Use music, transitions, or speed changes when the brief calls for them. Normalize mixed sources to the intended canvas and frame rate. Use a matching silent segment for a source without audio when needed for concatenation.

## Full-screen picture

Fill the output canvas with the drama picture. Use the main source's aspect ratio by default. When the output ratio differs, reframe to fill while keeping faces, important action, and burned-in subtitles visible. Use an alternate source range if a necessary detail cannot fit the reframe. Use padding, a split layout, or a separate caption or title band only when the user explicitly requests that layout.

Place new subtitles and applicable packaging over the picture within its safe margins. Resolve overlaps by moving, resizing, or wrapping the affected overlay while keeping the drama picture full-screen. A request to put the title at the bottom refers to the bottom of the picture.

## Review the rough cut

Check the actual source and timeline ranges, audible source, and duration. Play the rough cut locally from the opening through the ending without relying on the storyboard. Identify the exact retained moment that lands as the highlight and the cue that makes the next question matter. If the decisive moment feels buried under routine setup or follow-on dialogue, tighten the supporting beats or return to a stronger candidate. Reuse the source evidence for dialogue and picture checks. If playback is unavailable, report what could not be verified. If the reason to act, a causal join, or the closing question is unclear, restore the needed source beat or choose a smaller complete arc.

Review both picture and sound at each new join. Check neighboring frames for stray shots, black frames, or remnants of removed transitions. Listen for clipped words, unnatural pauses, repeated speech, ambience or music jumps, and lip sync. Compare uncertain joins with natural pauses in the original and listen for speech when music masks the pause. Keep useful original speech lead-ins and tails. If a boundary remains uncertain, keep a complete source beat or mark it unresolved. After a repair, review both neighboring joins and remap affected subtitles and graphics. Mark any playback check you could not perform as unverified.

## Dialogue subtitles

Preserve dialogue captions already burned into the source picture when reframing. By default, use the reviewed rough cut directly for final export. Treat [MediaKit CLI ASR](evidence-and-selection.md#collect-source-evidence) output as dialogue evidence for selection and timing.

If the user explicitly requests subtitles, check coverage across the retained intervals. Reuse existing selectable cues in the spoken language and fill uncovered dialogue with verified same-language cues from MediaKit CLI ASR. Keep one visible dialogue treatment per interval. Flag existing captions in a different language if they affect the requested delivery.

Keep cues on the source clock until the cut is set. Intersect each cue with its retained occurrence and map it to the output timeline. Check the wording and timing of each cue against the audible line, including the last line. Leave uncertain intervals uncued and report them when they affect delivery. Keep any [title](hyperframes-overlays.md#choose-a-template) clear of the subtitle area, including wrapped or moving text.

Extract selectable cues from the source before assembling the rough cut. For burned-in dialogue, write the remapped cues to a plain UTF-8 `dialogue.srt` and use the bundled renderer before reviewing the cut.

```bash
python3 "$skill_dir/scripts/render_dialogue.py" rough.mp4 dialogue.srt cut.mp4
```

The renderer uses FFmpeg with libass. Its bottom-center defaults depend on the output canvas.

| Canvas | Font size by height | Bottom margin by height | Side margin by width |
| --- | --- | --- | --- |
| Landscape or square | 3.8% | 7% | 7% |
| Portrait | 4.0% | 18% | 10% |

Use the portrait margin to leave room for controls on mobile players. Adapt the styling to the content and delivery surface. Pass `--font-name`, `--font-size-percent`, `--position top|bottom`, `--margin-x-percent`, or `--margin-y-percent` to override the corresponding default. Top placement uses a 7% margin when no vertical margin is supplied. Use a font with glyphs for the spoken language.

Set line breaks in the SRT at natural reading boundaries. The renderer accepts up to two lines per cue and checks their rendered bounds. If a cue is too wide, wrap it within two lines or split it at an audible phrase boundary using the dialogue timing. Review the longest cues and close-ups on the rendered cut. Adjust the subtitle position to clear faces, existing captions, and key action, then recheck the affected picture.

For a selectable subtitle track, attach the remapped `dialogue.srt` to the rough cut.

```bash
ffmpeg -i rough.mp4 -i dialogue.srt -map 0:v:0 -map '0:a?' -map 1:s:0 \
  -c:v copy -c:a copy -c:s mov_text -disposition:s:0 default cut.mp4
```

Check playback in the intended player.

## Export the finished highlight

Use the finishing script for a reviewed full-screen cut and optional full-canvas graphics overlay. Reserve the ending effect within the total duration before preparing the cut and any overlay. The finishing script preserves selectable subtitle tracks in the reviewed MP4.

- `cut.mp4` is the reviewed picture and original audio at the intended constant frame rate. When the user requests dialogue subtitles, apply them before review. End this file on the suspense cue, before the closing effect.
- `highlight.mp4` is the separate final output path.
- `--overlay overlay.webm` supplies a separate transparent VP9 WebM if the cut needs one. Match the cut canvas and plan any through-end graphics for the total duration, including the closing effect. Confirm the overlay project's `title-safety.json` reports `"status": "passed"` before export; if it is `unchecked` or `failed`, complete the [title protection check](hyperframes-overlays.md#export-and-use-the-asset) and prepare the overlay again. Run the script without the option when the cut has no separate overlay.
- `--no-ending` omits the closing effect when the user explicitly requests that change.

```bash
python3 "$skill_dir/scripts/finish_highlight.py" cut.mp4 highlight.mp4 --overlay overlay.webm
```

Use `file` from the returned JSON to access the completed MP4 and `ending_seconds` to record its closing effect duration. Wait for this response before opening or uploading the file. For an edit with independently placed graphics or a custom closing duration, apply the same requirements in the editor and export once.

Confirm that the original audio and [applicable packaging](../SKILL.md#original-language-and-packaging) are present. Check subtitle delivery against the user's request and verify the readability of any visible captions. Check that the drama fills the canvas, the joins are clean, and the final source cue sets up the planned question. Confirm the [flash and center zoom](storyboard-and-timing.md#flash-and-zoom-ending) follow the last spoken word or action and fit the duration, or record the user's explicit omission. Resolve any missing applicable packaging or closing effect before delivering the cut as finished. Deliver the MP4, cut manifest, actual duration and count, selection reasons, and reviewed scope. Report any pending asset, cue, or verification that affects delivery. If an export remains blocked, deliver the evidenced storyboard and identify the missing input or export error.
