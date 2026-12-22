---
name: video-understanding
description: Use Video Understanding when the user links to a video file, attaches a video, shares its path, or refers back to a clip. Give a brief overview if they share only the video. Follow the action, break down how people and objects move, and match sounds to events on screen. Review screen recordings, find timestamps, give feedback, or choose where to cut.
---

# Video Understanding

Use Video Understanding (`connector_openai_video_tool`) to inspect the video the user selected.

## Route by intent

- For a video link, use the host or connected service to resolve the selected file to an attachment or local path. Never pass a web URL as a path or `source_ref`. If the file is inaccessible, ask for an upload or a link with access.
- If the user sends just a video, link, or path, inspect the clip and briefly describe what happens. For an open-ended request like “Thoughts?”, give feedback grounded in specific moments.
- Use the footage for summaries, timelines, event counts, comparisons, and questions about movement, timing, speech, music, or other sounds.
- For a question about a known time or interval, inspect that window directly.
- When an edit depends on the footage, inspect it first to choose the moments. Use media tools to make the edit. Go straight to file tools for tasks like renaming, converting, or trimming to supplied timestamps.
- If the user requires offline processing, use local tools. Passing a local path to `get_metadata` can upload the file.

For longer reviews, give a brief progress update when you move from an overview
to a closer look or switch from frames to audio. Say what you found and what
you’ll check next, with a timestamp when helpful. Skip routine updates for each
page or tool call.

## Inspect efficiently

1. Choose the source for the selected video.
   - If the host supplied an `Uploaded file` with a `sediment://file_…` pointer, pass the exact `pointer` as `source_ref` directly to `video_view`. Skip `get_metadata`, workspace setup, and `download_file`. For metadata alone, use `modalities: []`.
   - For a local path or an attachment without that pointer, call `get_metadata` once. Stop there for metadata alone. Otherwise pass the returned `source_ref` to `video_view`. If that reference becomes unavailable, call `get_metadata` again with the original file if accessible.
   - Reuse the same reference for every window, page, and follow-up. Never construct a reference from a filename or a link.
2. For a whole-video summary, distribute sparse frame samples across the
   duration, then inspect denser or narrower windows around relevant moments.
   Aim for about 8–12 frames in one overview page (for example, 0.04 fps
   for a 208-second recording). Keep overview sampling at or below `0.2` fps
   for windows longer than five minutes. For small text, request a single
   higher-resolution frame at the relevant timestamp. For fast action,
   increase the frame rate over a short interval.
3. Request `modalities: ["frames", "audio"]` only when the active model can
   perceive audio tool results and audio is useful to the request. Otherwise,
   request frames and do not claim to have heard the soundtrack.
4. Continue a paginated result only by copying `next_cursor` and preserving the
   same source reference, window, modalities, frame rate, and resolution.
5. Ground conclusions in the returned media. Include relevant timestamps when
   they help the user verify the answer.

For an inspection question, ground follow-up calls in the returned metadata
and media. When a joint result has a cursor and the relevant audio is missing,
continue the page or request audio alone for the relevant interval. Distinguish
a source with no audio track from an audio track the model could not hear.

If Video Understanding reports an error, explain the failed step and what evidence you could inspect.
