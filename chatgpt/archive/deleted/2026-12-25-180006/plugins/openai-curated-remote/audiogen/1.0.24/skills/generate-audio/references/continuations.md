# Long recordings and continuations

Count the entire supplied clip or voice sample against the 180-second limit. A 60-second input leaves 120 seconds for new audio. Earlier clips joined only for playback don’t count.

For a longer piece, keep each pair of consecutive clips within the 180-second limit. For example, plan a 3:17 instrumental as 60 + 90 + 47 seconds.

Before generating a long WAV in the cloud, check how the files will reach the user. If the only download route has a 32 MiB per-file limit, a three-minute stereo WAV can exceed it. Plan smaller clips in that case. For three minutes, generate 90 seconds, extend by 90 seconds, download each pair and join the WAVs locally. Use timed rows for speech you plan to extend. No split is needed for file size when a larger file can be delivered directly.

## Continue a clip

Pass the saved file’s absolute path in the selected environment as `source_state` to `extend_audio`. The host uploads the file. Never encode the file yourself or paste its path or contents into the caption or transcript.

Set `seconds` to the length of the new audio. Describe the existing sound and next section together in `caption.description`. The model hears up to the last 30 seconds of the supplied clip and does not receive previous captions. Repeat any directions that still apply.

If the saved clip has a timed transcript, supply a timed transcript in the same mode for the new audio. Continue a script with new words and a description with new prose. If the clip has no transcript, you can omit it or start either timed mode. Start the clock at zero at the join. Sections can change independently on each call.

This example uses a fixed seed to compare piano endings. Substitute the saved clip’s actual path.

```json
{
  "caption": {"description": "Continue the solo piano and resolve on a soft chord."},
  "seconds": 8,
  "source_state": "/workspace/piano.dat",
  "sampling": {"audio_guidance": 3.5},
  "seed": 0
}
```

Append the new samples to the previous recording only for a file continuation whose result identifies the WAV as an extension clip. Check this before joining, even when retrieving a saved task. Keep each original WAV and its matching continuation file. Use the latest clip’s continuation to extend again. For several takes from the same point, reuse that clip’s continuation file and keep the takes separate.

The service signs and encrypts the continuation file for the original account. Unsigned files cannot be extended. Never read or paste the file contents, and never submit a WAV or another recording. If the matching continuation file is missing, try to retrieve the pair from Sound history. If recovery fails, explain that you can’t extend this clip. A recording alone cannot be extended.
