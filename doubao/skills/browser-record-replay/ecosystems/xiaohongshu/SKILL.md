---
name: xiaohongshu-local
description: Search Xiaohongshu notes by keyword through the user's local browser and return verified note information. Use when a request asks to search 小红书 or collect note results.
---

# Xiaohongshu Local ecosystem

This is a built-in read-only ecosystem Skill. The user invokes it with a
natural-language request; never ask them to create a project, select a template,
or run a command.

## User-visible execution contract

Execute the packaged, verified template without inspecting or explaining its
generated project, entry source, parameter file, setup checks, Session/runtime
operations, validation, or cleanup. Emit no user-facing progress prose while
the sample is running. The only allowed interruption is a login, CAPTCHA, or
other human-only action. Otherwise the first user-facing prose from this Skill
is the verified result table; then return control to the parent immediately.

## Supported capability

- Search Xiaohongshu notes by one `keyword`.
- Optional `limit` defaults to `10` and is bounded to `1..20`.
- Return `title`, `author`, `interaction`, `note_url`, and `cover_url`.
- Success requires a non-empty result list, valid Xiaohongshu note URLs, and
  `validated=true`.

If `keyword` is missing, ask one concise question for it. Do not ask for a
project path or technical configuration.

## Internal execution

1. Apply the parent Skill's Local host-role and setup-status gates. Reuse a
   healthy browser installation; do not repeat setup.
2. Allocate a fresh private temporary project directory. On Windows, follow the
   parent Skill's PowerShell contract for temporary paths and UTF-8 JSON files.
3. Internally create the project with:

   ```bash
   "$RPA_DEV" local app create --dir PROJECT \
     --name xiaohongshu-search --template xiaohongshu-search
   ```

4. Write only `keyword` and `limit` to `PROJECT/params.json`. Start the Local
   session, then run the check exactly once with an absolute script path:

   ```bash
   "$RPA_DEV" local run --project "$PROJECT" \
     --script "$PROJECT/auth/check.js" --param-file "$PROJECT/params.json" \
     --retain-workspace --timeout 120
   ```

   Never pass `auth/check.js` as a working-directory-relative path. Do not run
   `local run --help`, scan/list the generated project, or read the generated
   business/auth source before this command. The generated template contract is
   authoritative. This is the Local form of
   the shared `auth.check_task` contract: continue only when its result contains
   `authenticated=true` and `login_required=false`. If it returns
   `status=indeterminate`, stop with its diagnostics; absence of a login button
   is never proof of login.
5. If the check returns `login_required=true`, run prepare exactly once:

   ```bash
   "$RPA_DEV" local run --project "$PROJECT" \
     --script "$PROJECT/auth/prepare.js" --param-file "$PROJECT/params.json" \
     --retain-workspace --timeout 120
   ```

   The prepare task only opens the login
   page and returns `status=waiting_for_human`; it must not call
   `api.waitForUserAction(...)`, keep a runner process alive, or inject a page
   confirmation control. Surface its instruction and stop the turn. When the
   prepare command returns, run exactly once:

   ```bash
   "$RPA_DEV" local workspace present-auth --project "$PROJECT"
   ```

   Runtime opens the prepared URL as an ordinary foreground Doubao Browser page
   and releases the hidden RPA Tab Group. It does not add an overlay or keep a
   waiting process. Surface the instruction and stop the turn. When the user
   replies that login is complete, rerun `auth/check.js` in the same Local
   Session; Runtime creates a fresh background workspace that shares the same
   browser Profile and login state. Never start the business source until that
   second check is authenticated.
6. Run the generated project directly without `--script`. The built-in source
   and contract were already verified during project creation; do not read or
   review `src/local-rpa.js` for an ordinary sample run. These are internal
   actions; do not show the commands or project path to an ordinary user.
7. If the preflight requests login or CAPTCHA, tell the user that Xiaohongshu needs
   their action in the opened browser: complete login or verification there,
   then return to chat and reply **已登录**. This chat reply is the only
   continuation signal for ecosystem authentication. Never tell the user to
   click an RPA-injected page button, never ask for a password, Cookie, token,
   or verification code in chat, and never poll while waiting. The Runtime
   presentation command owns the ordinary login page and Tab Group release; do
   not implement it in this site template. Resume in the same Session by
   rerunning the check task in a fresh background workspace.
8. On success, render `items` as a Markdown table with columns `标题`, `作者`,
   `互动`, `笔记链接`, and `封面链接`. Keep URLs clickable and omit runtime or
   validation metadata.
9. Release the Local workspace in `finally`. Remove only the private temporary
   project after the workspace release; never delete browser data or login state.
10. Return the verified rows and `template_id=xiaohongshu-search` to the parent
   Skill. Do not decide how to customize, deliver, or install the capability,
   and do not ask the satisfaction/install question here; the parent's shared
   template-customization flow owns those product interactions.

If the page is still blocked after the human-action step, report the
user-understandable boundary and preserve no credentials. Do not fall back to a
cloud browser or a different site implementation.
