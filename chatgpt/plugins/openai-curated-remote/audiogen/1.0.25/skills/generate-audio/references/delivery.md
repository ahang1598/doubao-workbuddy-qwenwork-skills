# Files and playback

## Save the originals

Save the original WAV and matching `.dat` under the same base name without a separate confirmation. Reuse a `workspace_path` after checking the file and its byte count. Keep the complete Sound result in code mode, including its resource links. Never print the result or its signed URLs.

### ChatGPT Work

For files without a verified local copy, discover Library `prepare_materialize`. Run [save_work.js](../scripts/save_work.js) with the completed Sound result from generation, extension or recovery. Use this skill’s package and full URI for `soundPackage` and `soundSkillUri`. Use the installed Library skill’s full `skill://…/library` URI for `libraryUri`. Include only names already verified for this take in `savedNames`, or pass `[]` if none.

```js
const source = await tools.skills__read({
  package: soundPackage, resource: soundSkillUri + "/scripts/save_work.js",
});
if (source.next_cursor) throw new Error("Incomplete Sound helper");
const save = new Function("tools", source.contents)(tools);
text(await save(result, savedNames, libraryUri));
```

The helper asks Library for the missing files in a fresh directory. It completes signed downloads with Library’s bundled transfer helper and checks local paths and byte counts. Keep earlier files alongside the newly verified `files`. If `stop` is true or the helper reports a transfer error, keep those files and stop recovery. Never retry an unconfirmed write or bypass access denial.

If the host lacks Library and offers `download_file`, use it as below.

### Codex

Discover `download_file` and pass the ID after `sediment://` in each missing `resource_link.uri`. Copy randomly named files to the matching names.

- In a private cloud task started by Dot with no downloader, return both original IDs, names, sizes and any extension notice to the requesting Dot. Ask it to find `download_file`, save the originals and review the WAV. List outstanding checks. Never forward signed URLs.
- If the local Codex downloader is unavailable, disconnects or rejects a large file, use [local download](local-download.md) for the remaining files. Keep signed links out of commands, terminal input and output. Tool arguments can be recorded.

### Check delivery on either host

Unless recovery was stopped above, recover a missing file or stale link once per completed task, even when only the private `.dat` is missing. Use the original task ID with `get_audio_result` in the same account and workspace. Save only missing files. Never bypass permissions, regenerate, switch generators or synthesize replacements for a failed save.

Check paths and file sizes against the result. If the WAV is missing, say it couldn’t be saved. If only the continuation is missing, deliver the audio. Never present a raw ID, `sediment://` URI or temporary URL as a playable link.

## Review the recording

Listen to each completed take and the final edit. In Code Mode, `audio(block)` returns sound to you for review. Don’t use `nodeRepl.emitAudio` or add a player to a reply to audition a clip.

- For inline audio, pass each `result.content` block with `type === "audio"` to `audio(block)` once.
- For a file link, save the WAV first. Review overlapping windows through the end. Write each window to a fresh WAV in a temporary directory so ffmpeg can finalize the header. For example, advance `-ss` by 9 seconds per call and change the output name each time.

  ```js
  const result = await tools.exec_command({
    cmd: "ffmpeg -v error -n -ss 0 -i input.wav -t 10 -ac 1 -ar 24000 window-0.wav && openssl base64 -A -in window-0.wav",
    max_output_tokens: 300000,
  })
  if (result.exit_code === 0) audio({type: "audio", mimeType: "audio/wav", data: result.output})
  ```

Keep the original intact. Never print the base64.

If you can’t listen, check decoding, duration, levels and unexpected silence where possible.

For local PCM16 WAVs with Python, run `python3 -I scripts/check_wav.py <wav-path>` from the directory containing `SKILL.md`. Check duration, peak, RMS (null means digital silence) and quiet tail. Compare near-silence or early endings with the brief, allowing for fades and intended quiet.

- Check speech word for word, including pronunciation, names, numbers, times, languages and turns. Clarify ambiguous wording before changing quoted text.
- Check instruments, progression and unwanted vocals. For effects, verify the source and measure important cue times. For an exact score, compare pitch and timing.
- Listen for clicks, distortion, unexpected silence and clipped tails, especially at loops and joins. Measurements alone can’t verify words, voices or musical quality.

For unedited audio, deliver the original WAV unchanged and include an MP3 copy unless the user specifies a format. Otherwise make needed edits on a copy, preserving duration and natural decay. Trim, fade, adjust gain or move a cue as needed.

Keep the take if you can’t verify a detail. A quiet tail alone can’t tell you when speech ended. Never generate another take just to resolve uncertainty.

Only if a **completed** take clearly misses the brief and editing won’t help, try one replacement at most. Address the defect within the user’s constraints. Preserve the words and voice, adjust pacing for misreads and reuse the original continuation for extensions. Omit `retry_task_id`. For errors or uncertain submissions follow [recovery](recovery.md).

Listen to the replacement and recheck edits and joins. Choose the best usable take. If a required detail is still wrong, explain it instead of calling the clip finished. Describe edits and credit each source without linking intermediate files.

## Export

Unless requested otherwise, encode the MP3 from the final WAV after edits, joins and checks. Use a fresh output path with `ffmpeg -n -i input.wav -codec:a libmp3lame -q:a 2 output.mp3`. Check that the MP3 decodes and matches the WAV’s duration within encoder padding. If export fails or is unavailable, share the WAV and briefly explain.

Pair each player with its own download links, WAV first. Embed only the final export once. Use an MP3 player when requested or when WAV is unavailable. For MP3-only delivery, repeat this pair for each recording in ChatGPT Work. In Codex, omit the `sandbox:` prefix from both paths.

```markdown
![Play First Light](sandbox:/workspace/First-Light.mp3)

[Download MP3](sandbox:/workspace/First-Light.mp3)
```

Keep source clips, separate parts and discarded takes out of the reply unless requested. If asked for a task ID, give it as text. If asked for a continuation, link only the matching saved `.dat`.
