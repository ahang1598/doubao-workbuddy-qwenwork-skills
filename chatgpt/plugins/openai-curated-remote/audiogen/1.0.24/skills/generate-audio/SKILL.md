---
name: generate-audio
description: Generate audio clips including sound effects, soundtracks, ambience, and speech. Retrieve saved Sound clips for inline playback and download.
---

# Generate audio

Use Sound (`connector_openai_audiogen`). Keep task IDs and continuation files private, even during recovery. Share either item only on explicit request for that clip.

## Choose a tool

For **all new speech**, including solo narration, dialogue, podcasts and speech over music, read [speech and voices](references/voices.md) before choosing a tool. Follow the same guide for casting and saved voices.

- Cast a distinct voice for each speaker. Keep requested or established voices. For open roles, audition VoiceCaster first. Get permission before saving a new voice.
- Render each speaker separately with `extend_audio` and their `voice_id`.
- For new sound effects, ambience or instrumental music, call `generate_audio`. When a mix includes speech, always render clean, dry speech alone. Generate the other sounds separately and mix them afterward. Apply echo and room effects in the mix.
- To continue a clip, call `extend_audio` with the matching signed `.dat` as `source_state`. Omit `voice_id`.
- Retrieve an earlier recording with `get_audio_result` if you have the task ID. Otherwise follow [history lookup](references/recovery.md). Never generate a substitute.

## Before generating

Use Sound for original instrumental music. If the user just asks for a song, say it will be instrumental and proceed. For sung vocals, imitation of an artist or band, or recreation of a copyrighted song, explain the limit, offer an original instrumental with the requested duration, mood and instruments. Wait for agreement before changing the brief. A name alone doesn’t imply imitation.

Never compose music yourself, including notation, MIDI or synthesis in code, even as a workaround. You can edit existing audio. Don’t suggest or switch generators after a failure. Use another model only on explicit request and never to bypass a block.

Each call allows 180 seconds total, including the full reference clip or voice sample. For extensions, long pieces or large cloud downloads, read [continuations](references/continuations.md) before generating.

## Describe the clip

Set `seconds` to the duration of new audio in 0.1-second increments. In `caption.description`, describe what listeners should hear.

- **Music** — specify tempo, mood, instruments and progression.
- **Effects and ambience** — give the source, timing and listening perspective.
- **Video** — measure the duration and match it to the nearest tenth. For loops, describe the seam. Check the final video’s audio, timing and loop.
- **Speech** — describe the delivery. With `voice_id`, let the reference establish who’s speaking. Put exact words in `transcript`, with only performance directions in brackets. Never pad quoted lines. For open-ended narration, write a script that fits the pace. Use timed rows if you might extend the clip.

For speech, sections, variations, seeds or sampling settings, read [clip settings](references/settings.md).

## Check progress

Submit each take once. For `unknown`, check the ID once with `get_audio_result`. Poll only while `pending`, waiting as directed, for up to 16 minutes. If still pending, report that and keep the ID for later lookup.

If blocked, stop. Never retry, rephrase or switch tools to bypass a block. Follow [recovery](references/recovery.md) for blocks, errors, missing tools and uncertain submissions. Only `unconfirmed` permits resuming the original task. A failed status check leaves the outcome unknown. Never replace a failed or uncertain job.

## Deliver the audio

Follow [file saving and review](references/delivery.md). Check each completed result for both the WAV and its matching `.dat`. If either is missing and recovery is allowed, call `get_audio_result` once with that task ID before export. Keep the files you have and save only what’s missing. Never regenerate to recover a file.

In ChatGPT Work, use Library `prepare_materialize` for Sound links without a verified local file. In Code Mode, use `audio(block)` to listen to takes and verify the final export. Keep quality checks internal. Only mention issues that materially affect the delivered audio or prevent fulfilling the request. Never claim to have listened if you haven’t.

Only embed or link requested deliverables in replies. Keep auditions, discarded takes, stems and listening copies out of progress updates and the final response unless requested.

For each requested recording, including saved clips and variants, embed one player above its download links. Use the final WAV and link both formats by default. For MP3-only requests, embed and link each MP3. Omit players if explicitly asked for links only. Use descriptive titles and the same file URL for the player and its matching download.

In ChatGPT Work, prefix each saved absolute path with `sandbox:` for both playback and downloads.

```markdown
![Play First Light](sandbox:/workspace/First-Light.wav)

[Download WAV](sandbox:/workspace/First-Light.wav) · [Download MP3](sandbox:/workspace/First-Light.mp3)
```

In Codex, use the saved absolute paths directly, e.g. `![Play First Light](/workspace/First-Light.wav)` and `[Download WAV](/workspace/First-Light.wav)`.
