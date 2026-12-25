# Advanced sampling

Use the defaults for ordinary requests. This example shows how to vary guidance and transcript conditioning for dry narration with `extend_audio`. Supply the selected `voice_id` alongside these fields.

Each phase ends at `end_step`, measured in sampling steps. The transcript times are measured in seconds. End steps must increase and the last phase of each schedule must end at `n_steps`. Omit `s_churn` and the schedules unless you intend to override the defaults.

```json
{
  "seconds": 8,
  "caption": {
    "description": "Intimate, close-miked narration with a gentle falling cadence.",
    "language": "English"
  },
  "transcript": [
    {"start": 2.35, "end": 6.72, "text": "[Speaker 1] [quietly] It all began here."}
  ],
  "sampling": {
    "n_steps": 48,
    "audio_guidance": [
      {"end_step": 3, "scale": 0.01},
      {"end_step": 46, "scale": 1.7},
      {"end_step": 48, "scale": 0.01}
    ],
    "cfg_keep_transcript_schedule": [
      {"end_step": 27, "keep": false},
      {"end_step": 42, "keep": true},
      {"end_step": 48, "keep": false}
    ],
    "s_churn": 40
  }
}
```
