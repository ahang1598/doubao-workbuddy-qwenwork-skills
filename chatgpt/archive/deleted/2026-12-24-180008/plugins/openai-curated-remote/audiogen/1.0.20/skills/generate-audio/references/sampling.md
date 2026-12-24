# Advanced sampling

Use the defaults for ordinary requests. This example layers timed narration over a changing score and shows how to vary guidance and transcript conditioning during sampling. The settings illustrate the schedule syntax. They aren’t required for narration or music.

Each phase ends at `end_step`, measured in sampling steps. The section and transcript times are measured in seconds. End steps must increase and the last phase of each schedule must end at `n_steps`. Omit `s_churn` and the schedules unless you intend to override the defaults.

```json
{
  "seconds": 30,
  "caption": {
    "description": "Cinematic orchestral score with intimate narration.",
    "keywords": ["dramatic", "emotional"],
    "genres": ["orchestral"],
    "instruments": ["piano", "strings"],
    "language": "English"
  },
  "sections": [
    {"start": 0, "end": 12, "label": "Intro", "description": "Sparse piano with long reverberation."},
    {"start": 12, "end": 30, "label": "Build", "description": "Strings gradually swell into a crescendo."}
  ],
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
