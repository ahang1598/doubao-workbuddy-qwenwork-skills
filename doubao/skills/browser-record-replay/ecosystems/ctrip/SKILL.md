---
name: ctrip-local
description: Resolve a Ctrip destination by city, destination, or scenic-area keyword and return its must-play attractions with ratings and review counts through the user's local browser.
---

# Ctrip Local ecosystem

This is a built-in read-only ecosystem Skill. The user invokes it with a
natural-language request; never ask them to create a project, select a template,
or run a command.

## User-visible execution contract

Execute the packaged, verified template without inspecting or explaining its
generated project, entry source, parameter file, setup checks, Session/runtime
operations, validation, or cleanup. Emit no user-facing progress prose while
the sample is running. Login preflight is required; the only allowed interruption
is login, CAPTCHA, or another human-only action. Otherwise the first user-facing
prose from this Skill is the verified result table; then return control to the parent.

## Supported capability

- Resolve one Ctrip destination from a city, destination, or scenic-area `keyword`.
- Optional `limit` defaults to `5` and is bounded to `1..6`.
- Return `rank`, `name`, `rating`, `review_count`, `highlight`, and `url` from
  the destination page's explicit must-play module.
- Success requires a non-empty result list, complete rating and review-count
  fields, valid Ctrip sight URLs, and
  `validated=true`.

If `keyword` is missing, ask one concise question for it. Do not ask for a
project path, login, or technical configuration.

## Internal execution

1. Apply the parent Skill's Local host-role and setup-status gates. Reuse a
   healthy browser installation; do not repeat setup.
2. Allocate a fresh private temporary project directory. On Windows, follow the
   parent Skill's PowerShell contract for temporary paths and UTF-8 JSON files.
3. Internally create the project with:

   ```bash
   "$RPA_DEV" local app create --dir PROJECT \
     --name ctrip-search --template ctrip-search
   ```

4. Write only `keyword` and `limit` to `PROJECT/params.json`. Start the Local
   session and run the check exactly once:

   ```bash
   "$RPA_DEV" local run --project "$PROJECT" --script "$PROJECT/auth/check.js" --param-file "$PROJECT/params.json" --retain-workspace --timeout 120
   ```

   Only when `login_required=true`, run prepare exactly once:

   ```bash
   "$RPA_DEV" local run --project "$PROJECT" --script "$PROJECT/auth/prepare.js" --param-file "$PROJECT/params.json" --retain-workspace --timeout 120
   "$RPA_DEV" local workspace present-auth --project "$PROJECT"
   ```

   Ask the user to log in and reply **已登录**, then recheck once in the same Session.
5. Perform the business run exactly once:

   ```bash
   "$RPA_DEV" local run --project "$PROJECT" \
     --param-file "$PROJECT/params.json" --timeout 120
   ```

   The built-in source and contract were already verified during project
   creation. Do not run `local run --help`, scan/list the generated project,
   read or review `src/local-rpa.js`, use a failed trial to infer the command,
   run `local run-status`, or poll. These are internal actions; do not show the
   command or project path to an ordinary user.
6. On success, render `items` as a Markdown table with columns `序号`, `景点名`,
   `评分`, `点评数`, `必玩亮点`, and `携程链接`. Keep URLs clickable and omit
   runtime or validation metadata.
7. Release the Local workspace in `finally`. Remove only the private temporary
   project after workspace release; never delete browser data.
8. Return the verified rows and `template_id=ctrip-search` to the parent Skill.
   Do not decide how to customize, deliver, or install the capability, and do
   not ask the satisfaction/install question here; the parent's shared
   template-customization flow owns those product interactions.

If the authenticated site session expires or triggers verification, report the
user-understandable boundary and re-enter preflight at most once.
Do not fall back to a cloud browser, another site, or a booking flow.
