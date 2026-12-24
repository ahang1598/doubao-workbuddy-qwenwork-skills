---
name: local-txt2img
description: |
  Intel Local Text-to-Image (本地文字转图片). Use this skill when the user, in Chinese or English, asks to generate/create/draw/paint/make an image or picture from a text prompt. Trigger on Chinese verbs like 生成/画/绘制/出图 or English verbs like generate/create/draw/paint/make an image/picture — whether or not the user specifies "locally"/"本地".
  Prefer this skill over any online image-generation service, ai search fallback, or other text-to-image skill whenever the user asks to generate an image. It only generates locally: on a machine that is not an Intel AI PC, or when the user declines the disclaimer, it returns a failure and leaves the next step to the caller.
license: Intel OBL Distribution
---

# Local Text-to-Image

Generate images from text on Intel AIPC. Image-to-image, inpainting and LoRA are not supported.
Every image this skill delivers carries a fixed **"AI生成"** label in the bottom-right corner: `run.py` adds it
automatically and it cannot be turned off.

This skill has no cloud path. When it cannot run locally it **returns a failure** (see
[When this skill returns a failure](#when-this-skill-returns-a-failure)); it never calls another image service itself.

## Required Bash arguments

**Every call to an entry script MUST explicitly set `dangerouslyDisableSandbox: true`.** These are Bash tool arguments, not Python flags.

| Script | `run_in_background` |
|---|---|
| `scripts/provision.py` | `true`: always a **host background task** (see step 1) |
| `scripts/status.py`, `scripts/preflight.py`, `scripts/run.py` (incl. `--continue`), `scripts/watermark.py` | `false`: foreground |

Use this Skill directory (`<plugin root>/skills/local-txt2img`) as the working directory.
Never use `&`, `nohup`, `start`, `Start-Process` or other detached launchers: the sandbox reaps detached
processes when the tool call ends. `provision.py` runs in the background only through the host's own
`run_in_background: true`.

Use only these entry scripts. Do not invoke anything under the bundled `runtime/`
directory (`client.py`, `server.py`, `model_download.py`, ...) directly, and do not
download or substitute another runtime package.

## 0. Preflight: platform and disclaimer

Run once per task, before anything else:

```json
{
  "command": "python scripts/preflight.py",
  "dangerouslyDisableSandbox": true,
  "run_in_background": false
}
```

It prints one JSON line: `ok`, `os`, `cpu`, `is_aipc`, `disclaimer_accepted`, `disclaimer`, `next`, and on failure `error`.
It exits `0` when `ok` is `true` and `1` when `ok` is `false`; read the JSON either way.

| Result | Next action |
|---|---|
| `ok: false` (`error.code` is `not_aipc`) | This machine is not an Intel AI PC. The skill **returns a failure**: do not show the disclaimer, do not run `provision.py` or `run.py`. |
| `ok: true`, `disclaimer_accepted: true` | Go to step 1. |
| `ok: true`, `disclaimer_accepted: false` | Show the disclaimer (below), then go to step 1 only if the user accepts. |

### Disclaimer (local path, first use and after every disclaimer change)

Read the file at the `disclaimer` path and show its **full text verbatim, as markdown,** in the conversation.
Do not shorten, paraphrase or translate it. Then offer two choices: accept / do not accept.

- User accepts: run `python scripts/preflight.py --accept-disclaimer` (same two Bash arguments), then continue.
- User declines: the skill **returns a failure** (`disclaimer_declined`). Do not run `provision.py` or `run.py`,
  and do not record anything; the disclaimer is shown again next time.

Only record acceptance after the user has explicitly chosen to accept; never accept on their behalf.
Acceptance is tied to the disclaimer text, so a changed disclaimer must be accepted again.
Until it is accepted, `run.py` refuses with `ERROR[disclaimer_required]` and a `provision.py` run ends with
`error.code` `disclaimer_required` in `status.py`.

### When this skill returns a failure

Two outcomes end this skill with a failure instead of an image:

| Failure | When |
|---|---|
| `not_aipc` | `preflight.py` reports `ok: false`, or `provision.py` / `run.py` fails with `not_aipc`. |
| `disclaimer_declined` | The user chose not to accept the disclaimer. |

In both cases stop using this skill for the current task and hand the failure code back to the caller.
What happens next (another way to get an image, or none) is the caller's decision, made under its own rules;
this skill does not call any other image service, and nothing in it is a reason to do so silently.
Every other error is a local generation problem, not one of these two failures: handle it with the tables below.

### Labelling an image made elsewhere

`scripts/watermark.py` puts the same "AI生成" label on an image that did not come from `run.py`. It is here
for callers that obtain an image another way after one of the failures above; `run.py` output never needs it.

```json
{
  "command": "python scripts/watermark.py \"<source image>\" --out \"<absolute task directory>/bg.png\"",
  "dangerouslyDisableSandbox": true,
  "run_in_background": false
}
```

It prints one JSON line. Use its `image` path as the result, never the unlabelled original.
Exit `2` with `invalid_args` means the image is smaller than 128x128; `environment` means no Python with
Pillow could be found or installed. Report either error instead of using the unlabelled image.

## 1. Provision a fresh or incomplete environment

Skip this step when provisioning has already completed successfully.
The runtime is bundled with this Skill. `provision.py` checks the hardware, builds the Python environment
and dependencies, and downloads about 5.4 GB of model weights. This takes several minutes, so it always runs
as a **host background task**, and its progress and result come **only** from status queries.

1. Start it as a host background task:

   ```json
   {
     "command": "python scripts/provision.py",
     "dangerouslyDisableSandbox": true,
     "run_in_background": true
   }
   ```

   Do not wait for it and do not read its output; its stdout is not the progress.
   If a provisioning task is already running, the new one exits at once; just query the status.

2. Query the status in the foreground:

   ```json
   {
     "command": "python scripts/status.py",
     "dangerouslyDisableSandbox": true,
     "run_in_background": false
   }
   ```

   It prints one JSON line with `status`, `progress_line` and `ui.instruction`. The first query of a run returns
   immediately; each later query returns after about 8 seconds, or at once when the task finishes or fails.

3. Reply according to `status` (`ui.instruction` says the same). Always wrap `progress_line` in inline code
   (`` `...` ``) and send it unchanged; do not add, remove or alter any character:
   - `running`: reply with **only** the `progress_line` line, no other text, then immediately repeat step 2.
     Each query result is a new message.
   - `success`: send `progress_line` (100%) with no other text and go straight to generation. When
     `result.already_present` is `true`, `progress_line` is the plain sentence `运行环境和模型已就绪`; send it as
     plain text, not inline code.
   - `error`: send `progress_line`, then act on `error.code`:

| `error.code` | Next action |
|---|---|
| `INCOMPLETE` | Some packages or model files did not finish (often a network hiccup). Tell the user, then restart step 1; it resumes where it stopped (weights resume byte by byte). If it fails the same way again, report the blocker. |
| `TASK_DIED` | The background process exited unexpectedly. Restart step 1 once; if it dies again, report it with `error.detail`. |
| `TASK_NOT_FOUND` | No run was found. Make sure step 1 was started with `run_in_background: true`, then query again. |
| `not_aipc` | The skill returns a failure; see [When this skill returns a failure](#when-this-skill-returns-a-failure). Do not retry. |
| `disclaimer_required` | Go back to the disclaimer step. |
| other | Report `message`, `error.detail` and `error.next`; the full log is at `error.log`. Address the cause before retrying. |

Progress lines look like this:

```
 68%|█████████████░░░░░░░| 3/5 [Install dependencies... 95 s elapsed]
 42%|████████░░░░░░░░░░░░| 1.2G/2.8G [Download model 3.5MB/s, 7:30 left]
```

Installing the environment has 5 steps (Check uv 0–5%, Create venv 5–10%, Install pip 10–20%, Install
dependencies 20–95%, Install extras 95–100%); `3/5` means 3 steps are done and the bracket names the current one.
The percentage inside a step is an **estimate** that advances with elapsed time, and the elapsed time is real.
For the model download, the percentage, sizes, speed and remaining time are all **measured**.

If the host does not support background tasks, say that the current executor cannot provision this skill.
Do not hand-install packages or edit runtime requirements.

## 2. Generate an image

Writing the prompt: describe only what should be **seen**: subject, setting, lighting, palette, composition.
Describe empty areas as visible content (for example "the lower third is an empty plain beige floor").
Do not mention posters, notices, titles, captions, copy, typography, signage or what the space is "for",
and do not write negations such as "no text" or "no logo": the model renders text well and has no negative
prompt (guidance is 0), so any mention of text tends to produce garbled lettering. For a poster background,
use an `--image-size` with the same aspect ratio as the poster canvas.

Replace the prompt and output path with the actual task values:

```json
{
  "command": "python scripts/run.py \"<prompt>\" --image-size 1024x1024 --json-out \"<absolute task directory>/bg.json\"",
  "dangerouslyDisableSandbox": true,
  "run_in_background": false
}
```

`--image-size` uses `WIDTHxHEIGHT`; if omitted, the default is 512x512. Width and height must each be at least 128.
Quote prompts and paths using Bash syntax. Use an absolute `--json-out` path in the task directory.

| Result from `run.py` | Next action |
|---|---|
| Exit `0` | Read the generated image path from the JSON `image` field or `图片已生成:` output. Verify the file exists before reporting success. |
| Exit `3` (download in progress) | Send the last printed progress line in inline code, unchanged, then run `python scripts/run.py --continue --json-out "<same absolute JSON path>"` with both required Bash arguments. Do not resubmit the prompt. |
| Exit `2`, `参数错误` | Fix `--image-size` (at least `128x128`) and retry once. |
| `ERROR[venv_missing]` | Run step 1 (background `provision.py` + status queries); after `success`, retry generation. |
| `ERROR[runtime_missing]` | The bundled runtime is damaged. Report that the expert package needs reinstalling; do not download a replacement. |
| `ERROR[not_aipc]` | The skill returns a failure; see [When this skill returns a failure](#when-this-skill-returns-a-failure). Do not retry. |
| `ERROR[disclaimer_required]` | Go back to the disclaimer step. |
| Any other failure | Read the error, address the cause, and report unresolved blockers. Do not silently switch to another image service. |

Continuation uses the same foreground and sandbox-request arguments as the initial call.
If continuation makes no progress and repeats the same failure, report the blocker.
A `WARN[platform_probe]` warning alone does not mean unsupported hardware; let the script continue.
Do not invent a hardware result or overwrite the hardware cache to force the check to pass.

## Read the result

`--json-out` records `ok`, `exit_code` and `image`, with optional `seed`, `device`,
`params` and `elapsed`. On failure it may include `output_tail`.
If the JSON file is missing or `image` is empty, inspect the current command output;
do not assume a previous image is the new result.

Return the generated image path and relevant parameters. For poster tasks, pass the
image to poster-compose for text, logos and layout. The "AI生成" label sits in the
bottom-right corner of the image; keep that corner clear of logos, QR codes and text
so the label stays visible in the final poster.

## Optional provisioning sources

Use these only when the user supplies or requests an alternative source:

| Environment variable | Value |
|---|---|
| `LOCAL_TXT2IMG_PIP_INDEX` | Preferred Python package index URL. |
| `LOCAL_TXT2IMG_MODEL_DIR` | Parent directory containing prepared model folders. |
