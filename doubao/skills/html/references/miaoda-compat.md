# Legacy `/app/app_xxx` Webpage Compatibility Guide

When the user provides a link in the form `https://{xxx}.doubao.link/app/app_{xxxxxxx}` or `https://{xxx}.feishu.link/app/app_{xxxxxxx}` (with or without a trailing `/`), follow this guide (`app_id` is the bare `app_` identifier from the URL; never pass the full URL).

## 1. Reading, Referencing, or Editing a `/app/app_xxx` Link

**Do not open the link in a browser first.** Check the app type first:

```bash
lark-cli apps +get --app-id app_xxx
```

- **`app_type` is any other value (not `html` / `modern_html`)**: This is a full-stack Miaoda app—**exit this skill immediately and hand off to the `doubao-app-builder` skill**.
- **`app_type` is `html` or `modern_html`** (single-page HTML): Download the source ZIP and extract it before reading (if `unzip` is unavailable, run `python -m zipfile -e src.zip src_dir`; **`--app-id` and `--token` are mutually exclusive—never pass both, and never use `lark-cli apps +export`**):
  ```bash
  cd <task_directory> && lark-cli html +fetch --app-id app_xxx --output ./src.zip
  ```
  - **Reading, summarizing, or Q&A only**: Answer directly from the extracted source.
  - **Editing**: After making changes, update or publish per `§2` below.
- **`+get` or `+fetch` fails with no permission or not found (403 / 404)**: **Stop trying—do not retry repeatedly, and do not switch to a browser or other tools to probe the link**; tell the user directly that the page source cannot be retrieved and report the specific reason (such as no access/download permission, page not found, or deleted).

## 2. Updating That `/app/app_xxx` Single-Page HTML

```bash
cd <task_directory> && ls ./<file_name>.html && lark-cli html +publish --file-path ./<file_name>.html --app-id app_xxx
```

- **Pass `--app-id app_xxx` explicitly** (do not pass `--token`, and **never use `lark-cli apps +deploy`**), otherwise a separate new webpage will be created.
- On this compatibility path, an empty `data.token` (`""`) in the JSON response is expected; deliver the non-empty `data.link_url` via `present_files`.
- **Overwrite confirmation**: When the user has explicitly asked to edit and publish that webpage (e.g., "update the title and publish"), update directly with `--app-id`; if the user only asked for edits without explicitly requesting to overwrite the live webpage, deliver the updated local `.html` file via `present_files` first and ask for confirmation before publishing with `--app-id`.
