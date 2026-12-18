# im +messages-resources-download

Download an image or file attached to a message.

> **Note:** message-reading commands render resource keys but do not download binaries unless `--download-resources` is explicitly enabled. Use this command for one selected attachment or a specific output path.

## Match the resource before calling

- Pass all three required arguments together: `--message-id`, `--file-key`, `--type`. An image type does not infer its resource key.
- Take the ID and key from the same returned message. Extract the image key from a rendered marker such as `![Image](img_xxx)` or `[Image: img_xxx]`, or from raw `image_key` if raw content is available. Rendered `content` is not necessarily JSON. File markers carry their key in `<file key="file_xxx" .../>`; audio/video use file keys and `--type file`.
- Reuse the saved complete response when display truncation hides the key; otherwise read only the selected message with `+messages-mget`. Do not probe with a keyless download command or re-fetch the entire chat to recover one key.
- For a resource inside a forwarded message, use the top-level `merge_forward` container's `message_id`, not a nested child ID. Take it from the top-level message returned by the read command; when `--download-resources` is enabled, the same ID is also reported as `resources[].message_id`. Without that flag, no `resources` array is returned. Online document/slide links are not message resource keys; use their owning skill.

Shortcut: `lark-cli im +messages-resources-download`.

## Commands

```bash
# Download an image (save to the current directory)
lark-cli im +messages-resources-download --message-id om_xxx --file-key img_v3_xxx --type image

# Download a file
lark-cli im +messages-resources-download --message-id om_xxx --file-key file_v3_xxx --type file

# Specify the output path
lark-cli im +messages-resources-download --message-id om_xxx --file-key img_v3_xxx --type image --output ./photo.png

# Preview the request without executing it
lark-cli im +messages-resources-download --message-id om_xxx --file-key img_v3_xxx --type image --dry-run
```

## Parameters

| Parameter | Required | Description |
|------|------|------|
| `--message-id <id>` | Yes | Message ID (`om_xxx` format) |
| `--file-key <key>` | Yes | Resource key (`img_xxx` or `file_xxx`) |
| `--type <type>` | Yes | Resource type: `image` or `file` |
| `--output <path>` | No | Output path, relative or absolute, that must resolve inside the built-in allowed roots (the working directory, `/tmp`, `~/files`); system and credential directories stay refused. When omitted, the command uses the attachment name when available and otherwise falls back to the resource key |
| `--dry-run` | No | Print the request only, do not execute it |

## Choose `--type`

Different resource markers in message content correspond to different `file_key` and `type` values:

| Message Type | Marker in Content | `file_key` Format | `--type` |
|---------|-------------|---------------|--------|
| Image | `[Image: img_xxx]` / `![Image](img_xxx)` | `img_xxx` | `image` |
| File | `file_xxx` | `file_xxx` | `file` |
| Audio | `file_xxx` | `file_xxx` | `file` |
| Video | `file_xxx` | `file_xxx` | `file` |

Stickers cannot be downloaded with this command.

A folder itself cannot be downloaded: expand it with `lark-cli im files folder --recursive` first (see [lark-im](../SKILL.md)), then download the files it contains.

## Output

Check the download command's exit status or `ok == true` before reading `data`, keep stderr separate from JSON stdout, and do not truncate JSON before parsing. On failure, preserve the original error instead of accessing missing `data` and raising a secondary `KeyError`.

On success, read:

| Field | Meaning |
|------|---------|
| `data.saved_path` | Saved local path |
| `data.size_bytes` | Saved byte count |

## Usage Scenario

### Scenario: Extract and download an image from a message

```bash
# Read one selected message, or reuse its saved complete response.
lark-cli im +messages-mget --message-ids om_xxx --format json
# From that SAME message: standalone images render as [Image: img_v3_xxx].
# Images embedded in a rich-text post render as ![Image](img_v3_xxx).

# Supply message ID, image key and type together.
lark-cli im +messages-resources-download --message-id om_xxx --file-key img_v3_xxx --type image --output ./photo.png --format json
```

After success, use `data.saved_path` to inspect the image; downloading does not mean its content was read. For the auto-download output and per-resource failure contract, see [message enrichment](lark-im-message-enrichment.md#resource-auto-download---download-resources-opt-in).

## Common Errors and Troubleshooting

| Symptom | Root Cause | Solution |
|---------|---------|---------|
| Missing required flag / invalid argument | The command is incomplete or malformed | Read the full validation error and correct the named parameter; do not retry unchanged or invent other commands |
| Resource does not match the message | `file_key` and `message_id` came from different messages | Recheck the matched tuple in the saved response; for forwarded resources, check the top-level container before fetching the selected message again |
| Attachment unavailable | The message or resource is deleted, hidden, restricted, or inaccessible to the caller | Do not retry unchanged; report the exact CLI error |
| Retryable network error | The transfer did not complete | Only within the remaining task budget, make a bounded retry using the same matched IDs, type and output path; stop on validation or permission errors |

## References

- [lark-im](../SKILL.md) - all message-related commands
