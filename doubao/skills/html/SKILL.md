---
name: html
version: 1.0.91
description: 专门设计、生成和修改可直接在浏览器中打开的 HTML 页面或已发布的 doubao-html 链接。交付物以独立 .html 文件为主，可包含内联或本地 CSS、JavaScript，支持页面布局、视觉样式、交互效果、响应式适配、组件设计和内容展示。适用于静态网页、单页展示、活动页、原型页、HTML 模板及页面片段。不处理前后端工程、应用框架、服务端接口、数据库、用户系统、构建部署或运营数据。
---

# Single-Page HTML Delivery and Publishing

## Delivery and Publishing Rules

- **Language**: Unless the user explicitly specifies otherwise, both user-facing replies and the generated deliverable must follow the language of the user's request.

- **Self-contained single file**: One `.html` file must work as delivered.
  - Name a newly created `.html` file after the page topic (e.g., `sales-dashboard.html`, not a generic `index.html` unless requested); once the file exists, edit it in place on all subsequent changes and **never change its path or filename** unless the user explicitly asks to rename it or create a separate file—both manual publishing from the client sidebar and CLI publishing without `--token` use the file path as the idempotency key, so changing the path or filename breaks publish tracking or creates a duplicate page.
  - Write CSS in `<style>` blocks and JS in inline `<script>` blocks; **do not split out** `.js` **/** `.css` **/ additional HTML files**.
  - Use in-page hash routing to switch views for multiple "pages"; organize long code with section comments (`<!-- ===== View: xxx ===== -->`).
  - **Vanilla JS**: Do not use React / Vue / JSX / Babel / any build tool. Manage state with plain objects + render functions.
  - **Static asset references**:
    > Runtime environment: cloud VM / local computer. Determine it in the following order.
    > 1. The `Computer OS` field in SystemPrompt: a value of `Windows` or `Mac` means local computer; any other value means cloud VM.
    > 2. If SystemPrompt has no `Computer OS` field: content wrapped in `<system-reminder>` containing `Runtime: local_pc` means local computer; containing `Runtime: cloud_vm` means cloud VM.
    - For images, audio, video, and other assets **loaded by element `src` or CSS `url()`**, download them to `assets/` first; URLs returned from image generation or image search expire, so do not write them directly into HTML:
      - Run `lark-cli drive +html-image-upload --file assets/hero.png` once for each asset (also supports `.mp4` / `.mp3` and other audio/video files, with automatic multipart upload above 20 MiB), and write the returned `data.url` into `<img src>` / `<video src>` / `<audio src>`. This command uploads to internal managed platform storage (not an external public image host; governed by server security and access-control rules, and the link does not expire), whereas URLs from image search or image generation expire and must not be placed directly in HTML. **Never embed images, audio, or video as Base64 in HTML, and never use the `FileBatchUpload` tool**—you must use `lark-cli drive`.
      - On a **local computer**, when delivering a local `.html` file without publishing (either because the user explicitly requested a local HTML file only, or when editing a currently open local `.html` file in place per `<system-reminder>`), you may use relative paths directly (such as `<img src="assets/hero.png">`; never write absolute paths) and keep existing local relative asset paths unchanged.
    - **Data files (JSON / CSV / TXT) do not apply**: A `file://` page cannot rely on `fetch` or `XMLHttpRequest` to read local data files. Inline fixed data in JS; when the user requests updates, provide an accessible URL or a file-selection entry point depending on the data source.
    - **Only write image paths in `src` attributes or CSS `url()`**: Prefer `<img src="assets/img1.jpg">`. The publishing pipeline statically scans only these two locations—any form written in JS code (including constant arrays such as `const imgs = ['assets/a.jpg']`), and other attributes such as `data-src` / `srcset` / `poster`, will produce broken images after publishing.

- **Delivery and publishing**:
  > Publishing deploys the HTML file as an access-controlled webpage link in the form `https://{xxx}.doubao.link/p/{html_token}` (which may convert to `https://{xxx}.feishu.link/p/{html_token}` inside Feishu).

  - **Default publishing**: Unless the user explicitly requests "local HTML file only / do not publish" or `<system-reminder>` indicates a local `.html` file is currently open by the user (see below), always use `lark-cli html +publish` below to publish the completed or updated HTML file as a doubao-html page on both cloud VM and local computer (newly created pages default to creator-only access, with no extra permission setup needed). Do not deliver the `.html` file in this case; use `present_files` to deliver only the `link_url` returned by `+publish`. When the user asks to send the page to a Feishu group chat or to someone, publish first to obtain `link_url` and send `link_url` directly via `lark-cli im` (sending automatically grants view permission to the target chat or recipient—no manual permission change is needed, and **do not send the `.html` file as an attachment instead**), while still delivering `link_url` to the current user via `present_files`; when the user explicitly asks to share the page with the organization or make it public, widen link-sharing scope per `§3 Visibility Scope` below after publishing. When the user asks to "save to Feishu Drive" or "save to cloud drive / cloud space," follow this same publishing flow (published pages are automatically saved in Drive); **never use the `lark-drive` skill or `lark-cli drive` file-upload commands to upload `.html` files directly**.
  - **Editing a currently open local `.html` file in place (do not auto-publish)**: When `<system-reminder>` indicates a local `.html` file is currently open by the user (via `<file_path>`), edit that file in place at its `<file_path>` (**never change its path or filename**), **do not run `lark-cli html +publish`**, and deliver the updated local `.html` file directly via `present_files`—publish only when the user explicitly asks to publish, generate/share a webpage link, send via Feishu, or save to Feishu Drive.
  - **When the user explicitly requests a local HTML file only, or when publishing fails**: Do not publish if the user wants a local file only; if a publish error occurs, stop publishing (**never fall back to `lark-cli apps` or other deployment commands, and do not mention the publish failure in the reply**). Use `present_files` directly to deliver the final `.html` file in the task directory; **set `artifacts[].name` to the deliverable's filename; do not add a separate title** (`sales-dashboard.html`, not "Sales Data Dashboard").
  - **`present_files` directly renders an interactive preview card in the client; never output any URL in the final reply body** (including the published `link_url` such as `doubao.link` / `feishu.link` or temporary CDN URLs such as `aka.doubaocdn.com` from the `present_files` receipt), do not use temporary CDN URLs from the receipt to call the delivery tool again or as a webpage link, do not mention CLI command names or internal return fields (such as `lark-cli` or `ok: true`) in the reply body, and do not instruct the user to download the file and open it in a browser.
  - **Once the publish command confirms success, deliver the returned `link_url` via `present_files` directly. Do not open or access the link to check it**, because the checking environment may lack the user's sign-in state and mistake a sign-in page for the deliverable.

- **Read, reference, or edit a published webpage link**: When the user provides a `*.doubao.link` or `*.feishu.link` webpage link and asks to read/summarize it, answer questions about it, reference it, or edit it, **do not open the link in a browser first**:
  - **`/p/{html_token}` links** (`https://{xxx}.doubao.link/p/{html_token}` or `https://{xxx}.feishu.link/p/{html_token}`): Extract the bare `html_token` and run `lark-cli html +fetch --token <html_token>` per `§2 Download the source of a published page: +fetch` below to download and extract the source.
    - For reading, summarizing, or Q&A only: answer directly from the source.
    - For editing: if you published the page earlier in this session (`html_token` still in hand) or the user explicitly asked to edit and publish that webpage (e.g., "update the title and publish"), republish directly with `lark-cli html +publish --file-path ./<file_name>.html --token <html_token>` (without edit permission, the server falls back to path-based publishing and may return a new `token` and `link_url`; always deliver the returned `link_url`). If the link came from outside this conversation and the user did not explicitly ask to overwrite the live webpage, deliver the updated local `.html` file via `present_files` first, **ask the user whether to update the published page**, and pass `--token <html_token>` only after confirmation.
    - When `+fetch` cannot retrieve the source (no download permission, page not found or deleted): **stop trying—do not retry repeatedly, and do not switch to a browser or other tools to probe the link**; tell the user directly that the page source cannot be retrieved and report the specific reason (such as no download permission, page not found, or deleted).
  - **Legacy `/app/app_{xxxxxxx}` links** (`https://{xxx}.{doubao|feishu}.link/app/app_{xxxxxxx}`): **Read [`references/miaoda-compat.md`](references/miaoda-compat.md) in full first**, and follow its compatibility rules to inspect, route, download source, or update.

## External Resources

**Use jsDelivr for public JavaScript libraries**: `https://fastly.jsdelivr.net/npm/<package>@<exact-version>/…`. On failure, fall back to **cdnjs** (`https://cdnjs.cloudflare.com/ajax/libs/<lib>/<ver>/…`, officially operated by Cloudflare with byte-identical files for the same version). **Never** use bootcdn, staticfile, or polyfill.io (all have supply-chain poisoning histories), and do not use unpkg as the first choice.

**Load fonts from the self-hosted mirror** `https://miaoda.feishu.cn/fonts/css2?family=…`: the query syntax is identical to Google Fonts' `css2` endpoint, and the returned `@font-face` rules also point to self-hosted CDN assets without routing through Google on either hop. **Never connect directly** to `fonts.googleapis.com` **/** `fonts.gstatic.com` (unreachable in some regions). Repeat `family=` for multiple font families, for example `<link rel="stylesheet" href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Serif+SC:wght@400;600;700;900&family=Noto+Sans+SC:wght@300;400;500;700&display=swap">`. Retain a complete system-font fallback stack in every `font-family` so the page still holds up if fonts fail to load.

## Self-Check Script

| Tool | When to use |
| --- | --- |
| [`shot.py`](scripts/shot.py) | Use only to diagnose and fix critical errors such as syntax errors, console errors, or blank/broken pages (see `python3 <SKILL_DIR>/scripts/shot.py --help`; fall back to `python` when `python3` is unavailable); **deliver immediately when there are no critical errors, and never repeatedly take screenshots to polish whitespace, alignment, font sizes, or minor visual details** |

## Reference Map

| Document | When to read |
| --- | --- |
| [`miaoda-compat.md`](references/miaoda-compat.md) | Inspecting `app_type`, downloading source, or republishing when the user provides a legacy `/app/app_xxx` link |

---

# lark-cli html · Publish HTML and Download Source

Use the user identity, credentials, and gateway configuration already injected by the runtime environment; bot identity is not supported.

## Terms and Prerequisites

- **html_token**: The unique identifier of a doubao-html page, returned as `data.token` by `+publish`; keep it for subsequent updates and source downloads. Webpage links take the form `https://{xxx}.doubao.link/p/{html_token}` or `https://{xxx}.feishu.link/p/{html_token}`; extract and pass only the **bare token** from `/p/{html_token}`, never the full URL.
- Every `--file-path` / `--output` argument **accepts only paths relative to the current directory**; absolute paths are rejected—`cd` into the task directory first, and **put `cd` and `lark-cli` in the same command** (`cd <task_directory> && lark-cli html …`). Working directories are not guaranteed to carry over between calls.
- **Only when executing via the `PowerShell` tool** (when `Bash` is unavailable in the session or when explicitly switching to the `PowerShell` tool; use `cd … &&` directly when `Bash` is available):
  - Use `Set-Location -LiteralPath "<task_directory>"; lark-cli html …` instead of `cd … &&`, and do not use `&&` or trailing `\` line continuations; when passing JSON via `--data`, write a UTF-8 file without BOM first and pass `"@payload.json"` rather than inline quoted JSON.
  - **Do not add `2>&1` or other redirections.** `lark-cli` writes progress messages to stderr, and PowerShell 5.1 treats redirected stderr as an error and marks the command as failed even when publishing succeeded. Judge success strictly by exit code 0 and `"ok": true` in the returned JSON.
- Keep `+` in command names. Output is JSON by default; do not add `--format json` or `--dry-run` to normal calls.

---

## §1 Publish: `+publish`

```bash
cd <task_directory> && ls ./<file_name>.html && lark-cli html +publish --file-path ./<file_name>.html                         # First publish
cd <task_directory> && ls ./<file_name>.html && lark-cli html +publish --file-path ./<file_name>.html --token <html_token>    # Update an existing /p/<html_token> webpage
cd <task_directory> && ls ./<file_name>.html && lark-cli html +publish --file-path ./<file_name>.html --app-id <app_id>       # Update when +publish returned data.app_id (empty token)
```

- Run `ls` before publishing to confirm the entry file exists in the current directory; fix the directory or filename first if `ls` fails.
- **Single-file (`--file-path`) is the sole main path for this skill.** `--file-path` takes a non-empty `.html` / `.htm` file and deploys it as root `index.html` (if a non-entry dependency is also named `index.html`, rename that non-entry file first to avoid conflict). The CLI automatically bundles local CSS, JS, images, audio, video, and other statically referenced dependencies while leaving remote URLs untouched; dynamically constructed paths cannot be detected by static scanning. When the user asks to "save to Feishu Drive / save to cloud drive," also publish with `+publish`; **never use `lark-cli drive` file-upload commands to upload `.html` files**.
- **Never use `lark-cli apps` to create, deploy, or export pages (such as `+create`, `+deploy`, `+html-publish`, `+page-deploy`, or `+export`)**.

### Updating an existing webpage: `--token` / `--app-id`

- **To update an existing webpage (one published earlier in this session, or one downloaded with `+fetch` for editing)**: pass `--token <html_token>` when `+publish` returned a non-empty `data.token` (`/p/{html_token}`); **when `data.token` is empty and `data.app_id` (`app_xxx`, `/app/app_xxx`) was returned instead, pass `--app-id <app_id>` directly without reading `miaoda-compat.md`** (`--token` and `--app-id` are mutually exclusive—**never pass `app_xxx` to `--token`, and never omit `--app-id` when updating an `app_xxx` page**, or a separate new webpage will be created). When the current user has edit permission, the original webpage is updated directly; without edit permission on `--token`, the server falls back to path-based publishing and may return a new `token`—**always deliver the `data.link_url` and keep the `data.token` / `data.app_id` returned by this call; never assume they equal what you passed**.
- **Overwrite confirmation**: For a webpage you published in this session, or when the user explicitly asked to edit and publish that webpage (e.g., "update the title and publish"), update directly with `--token` or `--app-id`; if the link came from outside this conversation and the user only asked for edits without explicitly requesting to overwrite the live webpage, deliver the local `.html` file first and ask for confirmation before overwriting.
- **Without `--token` or `--app-id`**: For `/p/` pages, the CLI derives an idempotency key from the current identity and the entry file's canonical absolute path; republishing from the same path updates the same `/p/` webpage, while renaming, moving directories, or changing `cwd` creates a new webpage (Miaoda `app_xxx` pages always require `--app-id` to update). When retrying after a network timeout, keep the same path and `--token` / `--app-id` (if any).

### Output contract

- **Synchronous completion, no polling**: `+publish` returns the final result synchronously; there is no `release_id` or `+release-get` polling. **Exit code 0 together with `"ok": true` and a non-empty `data.link_url` in the JSON means publishing succeeded** (`data.token` is populated for `/p/` pages, while `data.app_id` with an empty `data.token` is populated on Miaoda fallback; neither field alone is required to judge success, and keep whichever identifier was returned for subsequent updates in this session).
- **Deliver `link_url` only via `present_files`**: Calling `present_files` renders the webpage card directly in the client—**pass `data.link_url` verbatim without constructing URLs yourself; never paste `link_url` (`doubao.link` / `feishu.link`) or temporary CDN URLs (`aka.doubaocdn.com`) in the final reply body, and never mention CLI command names or internal fields (such as `lark-cli` or `ok: true`)**.
- **Deliver directly after success**: Never use `curl`, a browser, or a custom script to open `link_url` to check availability or rendering. The checking environment may lack the user's sign-in state and open a sign-in page; do not treat that as a publish failure or add sign-in instructions.
- **Failure and silent fallback**: On parameter or path errors (`validation`), fix per `error.hint` and retry once; on network errors (`network`), retry the exact same command up to 2 times. If it still fails or hits another error, stop publishing immediately—**`lark-cli html +publish` is the only publish command; never fall back to `lark-cli apps` (such as `+deploy` or `+create`) or other deployment commands**—and deliver the local `.html` file in the task directory directly via `present_files` (**degrade silently in the reply without mentioning publish failures or error messages**).

### Limits and checks

- **Credential scan**: Scans filenames for `.env`, private keys, `credentials`, and other sensitive files, rejecting on match; remove sensitive files and references from the publish scope before retrying.
- **Size and file count**: At most 99 non-empty files, with individual files and total size not exceeding 20,000,000 bytes (~20 MB, excluding empty files). Exceeding this limit requires compressing assets or removing unreferenced files; there is no flag to raise it.

---

## §2 Download the Source of a Published Page: `+fetch`

When the user provides a published webpage link (`*.doubao.link/p/{html_token}` or `*.feishu.link/p/{html_token}`) to read, summarize, answer questions about, or edit, and the original file is not available locally, download the webpage source as a ZIP and extract it locally before reading (use `python -m zipfile -e src.zip src_dir` if `unzip` is unavailable) rather than opening a browser first.

```bash
cd <task_directory> && lark-cli html +fetch --token <html_token> --output ./src.zip
```

- Extract the **bare token** from `/p/{html_token}` and pass it to `--token`; passing a full URL fails local validation.
- `--output` must be a complete relative file path (defaults to `./<html_token>.zip` when omitted; passing a directory path such as `dist/` does not auto-append a filename and will fail).
- The CLI **only saves the ZIP archive and does not extract it automatically**; `data.output` gives the saved path, so extract it yourself before reading or editing. What you get is the currently published live version.
- **Downloading does not set the publish target**: To publish edits back to the original webpage, explicitly pass `--token <html_token>` to `+publish` and deliver the `link_url` returned by `+publish`.
- Public view access does not imply source-download permission. On download failure (403 no download permission, 404 page not found or deleted, etc.), **stop trying—do not retry repeatedly, and do not switch to a browser or other tools to probe the link**; tell the user directly that the page source cannot be retrieved and report the specific reason.

---

## §3 Visibility Scope

Newly published pages default to creator-only access (`link_share_entity: "closed"`), requiring no extra setup; sending `link_url` via `lark-cli im` to a Feishu group chat or direct message automatically grants `view` collaborator access to that chat or recipient while keeping `link_share_entity` `closed`.

### Inspecting visibility scope (when needed)

- **`/p/{html_token}` pages**: Pass `--token <html_token> --type html`.
- **`/app/app_xxx` pages** (when `+publish` returned `data.app_id` with an empty `token`, or for a legacy `/app/app_xxx` link): `/app/app_xxx` URLs and `app_xxx` IDs cannot be passed directly to `drive`—run `lark-cli apps +get --app-id <app_id>` first to read `data.app.meta_token`, then pass `--token <meta_token> --type apps`.

```bash
lark-cli drive +permission-get-setting --token <token> --type <html|apps>   # Read data.permission_public.link_share_entity
lark-cli drive +member-list --token <token> --type <html|apps>              # Read items length
```

`link_share_entity == "closed"` and `items` length `1` means creator-only access; any `tenant_*` / `anyone_*` value or `items` length `> 1` means the page is already shared (see the `lark-drive` skill for additional permission commands).

### Widening visibility scope (only when explicitly requested by the user)

Do not change scope proactively—the default is already the strictest tier. When the user explicitly asks to share with the organization (`{"link_share_entity":"tenant_readable"}`) or make public on the internet (`{"external_access":true,"link_share_entity":"anyone_readable"}`):

```bash
lark-cli drive permission.public patch --token <html_token> --type html --data '{"link_share_entity":"tenant_readable"}' --as user --yes   # /p/{html_token} page
lark-cli drive permission.public patch --token <meta_token> --type apps --data '{"link_share_entity":"tenant_readable"}' --as user --yes   # /app/app_xxx page (meta_token from apps +get)
```

- **High-risk write confirmation**: Omitting `--yes` returns exit code `10` (`confirmation_required`); **confirm the target page and exact sharing tier with the user first before passing `--yes`** (when using the `PowerShell` tool, pass `"@payload.json"` for `--data`).
- **Security-label and policy blocks (`91009` / `91010` / `91011` / `91012`)**: Widening scope is frequently blocked by security-label policy (e.g., `91011` / `91012` `blocked by the resource's security label`) or tenant external-sharing policy (`91009` / `91010`), leaving scope unchanged. Do not retry, and **never republish to "reset" scope** (republishing only creates a duplicate page, and published pages have no delete API); guide the user to open the webpage link and apply for a security-label exemption / downgrade or adjust external-sharing settings in the page's permission menu (see the `lark-drive` skill for details).

---

## Agent Rules at a Glance
1. Unless the user explicitly specifies otherwise, match the language of the user's request in both user-facing replies and the deliverable.
2. Paths are always relative to `cwd`; put `cd <task_directory> && lark-cli html …` in the same command; working directories do not reliably carry over between calls. Once an `.html` file exists, edit it in place at its original path and never change its path or filename unless asked to rename it or create a separate file. Only when using the `PowerShell` tool, use `Set-Location -LiteralPath …;`, omit `2>&1`, and pass `"@payload.json"` for `--data`.
3. Publish with `lark-cli html +publish` by default for new pages and pages published in this session (unless the user explicitly wants a local HTML file only); when `<system-reminder>` indicates a local `.html` file is currently open by the user (via `<file_path>`), edit it in place and deliver the local `.html` file via `present_files` without publishing unless asked. Sending `link_url` via `lark-cli im` automatically grants view permission to the target chat or recipient (send the link directly, not a `.html` attachment); only when the user explicitly asks to share with the organization or make public, confirm the exact tier and run `lark-cli drive permission.public patch` (`--type html` with `<html_token>`, or `--type apps` with `<meta_token>` from `lark-cli apps +get`).
4. `+publish` completes synchronously: exit code 0 with `"ok": true` and non-empty `data.link_url` means success; deliver `link_url` directly via `present_files`, never open the link to check it, and never paste URLs or mention CLI commands / internal fields in the reply body.
5. On publish failure, silently fall back to delivering the local `.html` file via `present_files` without mentioning the failure, and **never fall back to `lark-cli apps`**.
6. When updating a webpage published in this session, pass `--token <html_token>` if `data.token` was non-empty, or `--app-id <app_id>` if `data.app_id` was returned with an empty `token` (`--token` and `--app-id` are mutually exclusive; confirm with the user first if the link came from outside this conversation without explicit overwrite authorization). When the user provides an external legacy `/app/app_xxx` link, read [`references/miaoda-compat.md`](references/miaoda-compat.md) first. `+fetch` only saves the source ZIP—extract it before reading or editing.
