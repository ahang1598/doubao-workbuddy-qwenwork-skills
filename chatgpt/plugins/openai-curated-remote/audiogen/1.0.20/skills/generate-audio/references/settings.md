# Clip settings

For a fresh clip without a reference, `generate_audio` needs only a duration and caption.

```json
{"seconds": 30, "caption": {"description": "A relaxed instrumental with warm piano and brushed drums."}}
```

- For music, the optional fields `caption.keywords`, `caption.genres` and `caption.instruments` each take an array of up to five strings.
- For speech, `caption.language` is a cue and does not translate the script or enforce the language.
- `transcript_mode` defaults to `"transcript"` for a script. Set it to `"description"` for prose describing the performance without prescribing words to recite. Omit it when there is no transcript.
- Use `sections` for an independent timeline of sounds or musical changes. It works with either transcript mode. For a clip without speech, prefer sections alone if you may want to add speech later.

Each section needs `description` and can include a short `label`. Each transcript row needs `text`. For a timed row, give `start` and `end` in seconds from zero in the new audio. Keep `0 <= start < end <= seconds`. Fractional times such as 2.35 and 6.72 are valid. Order the intervals in each list without overlaps. The two lists can overlap.

In either list, use `throughout: true` without `start` or `end` for an annotation spanning the audio the model hears, including retained context. A transcript made up entirely of such annotations counts as timed. For an untimed transcript on `generate_audio`, omit both times from every row without `throughout: true`. Don’t mix timed and untimed rows. An untimed transcript in either mode prevents extension.

For `generate_audio` and `extend_audio`, choose `seed` and `sampling.audio_guidance` yourself when iterating. Do not ask the user to supply them. Honor any settings they specify.

- To keep related versions similar, set a top-level integer `seed` from 0 through 9007199254740991 on the first take. Reuse it when revising the caption or adjusting guidance. For an independent take, change the seed or omit it for a fresh random one. A fixed seed does not guarantee identical audio.
- Omit `sampling.audio_guidance` to use the model’s default schedule. To override it, supply a constant scale from 0 through 5 or a list of phases with `scale` and `end_step`. The same range applies to each phase. For a schedule, set `sampling.n_steps` explicitly. End steps must increase and finish at that step. See [advanced sampling](sampling.md) for a worked example.
- Keep all settings unchanged when resuming an unconfirmed task. If a seed is rejected, report the error without dropping it. See [recovery](recovery.md) for unconfirmed tasks and [review](delivery.md) for completed takes.
