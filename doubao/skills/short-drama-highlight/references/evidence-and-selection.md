# Evidence and highlight selection

## Collect source evidence

Start with the actual input list in the specified order. Save source IDs and metadata. Pass local absolute paths to the MediaKit CLI. Only upload a file for Agent media input if that input needs a URL. Use the available built-in upload when needed.

1. Reuse reliable timed original-language dialogue, or submit `mediakit-cli video asr-subtitles --video-url "$source" --enable-speaker-info`. Supply language only if supported by the installed schema. On acceptance, save and query the real ID with `mediakit-cli shared query-task --task-id "$task_id" --poll-complete --max-poll-timeout-seconds 60`. Revisit an unfinished task by the same ID. Read the terminal timed result and determine the actual timestamp unit. If a source’s selected audio track differs from the default, extract that track locally and pass `--audio-url`.
2. Use the Agent’s native media input per source. Where video input is unavailable, use timecoded frames with the local helper below or MediaKit CLI frame extraction. If needed, supplement with the actual sound. Analyze all in-scope ranges in successive windows, carrying each start offset back to the source clock. For each scene record source ID, range, visible changes, involved characters, timed line/action and open questions. The Agent reconciles ASR and picture evidence directly.
3. Confirm the spoken language from the retained audio, using ASR or the Agent when available. When speech is unclear, inspect surrounding source audio or subtitles. Burned-in text alone cannot confirm the spoken language. Preserve the distinction between no dialogue, an unavailable audio modality and an unclear line.

```bash
python3 "$skill_dir/scripts/contact_sheets.py" "$source" "$new_gallery_dir" --every 2
```

Use `--range START END` for shorter windows. Review returned files with source times, including detail frames around uncertain actions or cut points. Partial visual coverage leaves the affected source provisional. Keep completed source evidence on resumption.

## Cover the source set

Use the user's character, event, episode, and range limits to define the source set. Record each source ID, access path, duration, and reviewed or inaccessible ranges. Use `ffprobe` when duration or stream metadata is missing. Review long sources in contiguous sections. Use picture, original audio, and dialogue timing together, and record where existing subtitles appear on the retained picture.

Check disputed wording, speaker identity, and exact boundaries against the original. Treat filenames and notes as leads. Keep silence, unclear speech, and unavailable audio distinct. Establish chronology from the footage and preserve source cues for time shifts. Check recaps and repeated events for new dialogue, reactions, or outcomes before merging candidates. If omitting a flashback, keep the shortest source evidence needed for the present-day continuation.

For every in-scope source, finish the Agent’s visual review and save the source-linked scene evidence. When a source is analyzed in multiple ranges, check every in-scope range. A pending task receipt or an ASR-only result leaves that source incomplete. If evidence remains unavailable after follow-up, identify the source and the blocker and keep the plan provisional.

## Select the high point

Once all in-scope results have been reviewed, shortlist the strongest moments across the full source set in the same pass. Compare them before locking the selection or proceeding with the finished edit. Look for a confrontation that escalates, evidence that reverses a judgment, a choice with real cost, a sudden change in danger or power, or an emotionally charged revelation. A quiet beat qualifies when a retained line, action, or reaction lets the viewer feel the change.

For each contender, record its source range, what is at stake, what changes at the decisive moment, and the source cue that makes that change land. Compare the strongest eligible arcs by the force of the turn and its payoff, how quickly a new viewer can understand the stakes, and whether the supporting beats fit within the time budget. Choose the strongest moment that can anchor a coherent cut within the user's scope. Keep routine dialogue and connective scenes only for the setup, escalation, payoff, consequence, or suspense they supply.

Before locking the selection, align the scene ranges and ASR cues on the source clock.

- **Dialogue at cut boundaries.** If an observed scene boundary falls within a line needed for the payoff or ending, check the original audio and adjacent frames around the ASR end time. Keep the complete verified line and place the cut at a suitable frame after it ends.
- **Facts that drive the reversal.** Verify who did what and to whom against the original dialogue or matching source-language subtitles. If the source evidence is inconclusive, record the uncertainty and base the selection on verified facts.

## Choose a complete arc

- **Motivation and stakes.** Find what drives the character to act now. Retain the shortest line, action, or image that gives the viewer the reason.
- **Action and payoff.** Keep the decisive turn and the immediate result, with enough setup for the turn to make sense.
- **Consequence.** Show what the character does with the result or what situation it creates. Introduce a new problem after the payoff only when a retained cue connects it to the main conflict and raises its stakes.
- **Ending.** Find a choice, obstacle, or discovery that follows from the highlighted conflict and raises a specific next question. An arrival earns a cliffhanger when the retained footage establishes why the visitor's next move matters. Keep that cue and cut before the answer. Look ahead within scope or choose another eligible arc if the current arc lacks such a cue. If the supplied range cannot support one, use a source-supported endpoint and report the gap. If the user asks for a closed ending, keep the beat that settles the local conflict.

Search both directions from the strongest scene in one pass, across episodes when allowed. At each join, identify the retained line, action, or reaction that makes the next beat follow. Track what the character and viewer know at that point. Keep a character's claim attached to the speaker until the footage confirms it. Restore the shortest supported bridge or choose a smaller complete arc when an essential connection is missing.

Record the chosen peak's range, the source ranges for its supporting beats, and why it beats the closest eligible alternative. Note any uncertain picture or sound. Give each independent clip its own question and payoff. For a montage, retain the connections or escalation that make its adjacent events one sequence.
