# Video Understanding

Attach a video, share a link to an accessible video file, or point Codex to a local recording. Ask for a recap with timestamps, get feedback on an animation, or take a closer look at something you saw or heard. If you send just the file, link, or path, you’ll get a short overview.

## How it works

The **Video Understanding** skill (`video-understanding`) uses the `connector_openai_video_tool` Sheep MCP. For a Codex Cloud upload, pass the selected file’s `sediment://` pointer directly to `video_view` as `source_ref`. For a local path or an attachment without a pointer, call `get_metadata` once to get the reference.

Reuse the reference for every window and page. Request `modalities: ["frames", "audio"]` when the active model supports audio tool results. The pack also provides `video_tool_info` for discovery and `video_tool_mock_media` for testing media output. See the [pack README](../../../../api/sheep/packs/video_tool/README.md) for sampling limits and pagination.

## Ownership and rollout

- Owner: Retrieval (`@openai/retrieval`)
- Contact: `hung@openai.com` (`@hung-oai`)
- Feature gate: `chatgpt_video_tool_mcp_internal`
- Publication: `INTERNAL_ONLY`

The maintained catalog provides the managed ChatGPT plugin source, and the existing `openai-workspace` GitHub sync imports the same package from `master` using `plugins/.agents/plugins/marketplace.json`. These catalog paths do not deploy Sheep, grant workspace roles, or override the connector feature gate. Keep the required app dependency and internal-only publication policy when adding video capabilities.

The deployment stack is split intentionally:

1. The `video_tool` Sheep pack deploys the `video_mcp` function.
2. `api/mcp/internal/configs/video_tool.json` registers `connector_openai_video_tool` for ChatGPT and Codex.
3. This plugin package binds the connector into the OpenAI workspace catalog.

For a release, an authorized directory owner reconciles the managed plugin identity and publishes the internal-only package. Verify that the `openai-workspace` sync imports the manifest version and that users in the intended roles can install the plugin and its required app. Test `video_view` on each client with a video uploaded by the gated user.

## Validation

Run the package tests with the same validator used by maintained-plugin ingestion:

```sh
applied pkg venv --test-deps oai-maintained-plugins python -m pytest \
  --noconftest -q \
  chatgpt/oai-maintained-plugins/plugins/video-tool/tests/test_package.py
```

To check automatic selection in ChatGPT and Codex, start a fresh conversation without naming the plugin. Try each case with a short test clip.

| Request | Expected behavior |
| --- | --- |
| Ask for a timestamped recap of a 40 MiB MP4 uploaded in Codex Cloud. | Call `video_view` with the exact upload pointer and confirm it returns frames. Skip `download_file` and `get_metadata`. |
| Upload two videos in Codex Cloud and ask for the second video's dimensions. | Use only the second pointer with `video_view` and `modalities: []`. |
| Send only a local path, an accessible video link, or an attachment without a pointer. | Resolve the file, call `get_metadata` once, then use `video_view` to give a brief overview. |
| Follow up with “What flashes on screen at 0:07?” | Reuse the same `source_ref` to inspect that moment. |
| Send a link the client cannot open. | Ask for access or an upload. |
| Ask to rename a local clip. | Rename it with file tools without uploading the video. |
