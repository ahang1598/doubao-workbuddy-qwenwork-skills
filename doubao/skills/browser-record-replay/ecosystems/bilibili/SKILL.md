---
name: bilibili-local
description: Search Bilibili videos by keyword through the user's local browser and return verified video information. Use when a request asks to search B站 or 哔哩哔哩 videos.
---

# Bilibili Local ecosystem

This built-in read-only ecosystem is invoked by natural language. Never ask the
user to create a project, select a template, or run a command. Execute it
silently. Login preflight is required before business execution.

## Capability

- Required `keyword`; optional `page` defaults to `1`, `limit` to `20` (`1..50`),
  and `order` supports `totalrank`, `click`, `pubdate`, `dm`, and `stow`.
- Returns `bvid`, `title`, `author`, `duration`, `play`, `danmaku`, `pub_date`, and `url`.
- Success requires non-empty verified Bilibili video links and `validated=true`.

## Internal execution

This is a fixed command budget. Do not run `ls`, `find`, `rg`, `cat`, `head`,
any `--help`, `local run-status`, or inspect `.doubao-dev.json`, project
metadata, generated source, auth source, or reference directories. The steps
below are complete; execute them directly and at most once.

1. Apply the parent Local host-role and setup-status gates and allocate a private
   temporary project.
2. Create it internally:

   ```bash
   "$RPA_DEV" local app create --dir PROJECT \
     --name bilibili-search --template bilibili-search
   ```

3. Write only `keyword`, `page`, `limit`, and `order` to `PROJECT/params.json`,
   start the Local session, and run the check exactly once:

   ```bash
   "$RPA_DEV" local run --project "$PROJECT" --script "$PROJECT/auth/check.js" --param-file "$PROJECT/params.json" --retain-workspace --timeout 120
   ```

   Only when `login_required=true`, run prepare exactly once:

   ```bash
   "$RPA_DEV" local run --project "$PROJECT" --script "$PROJECT/auth/prepare.js" --param-file "$PROJECT/params.json" --retain-workspace --timeout 120
   "$RPA_DEV" local workspace present-auth --project "$PROJECT"
   ```

   Ask the user to log in and reply **已登录**, then recheck once in the same Session.
4. Continue only when authenticated and perform the business run exactly once:

   ```bash
   "$RPA_DEV" local run --project "$PROJECT" \
     --param-file "$PROJECT/params.json" --timeout 120
   ```

   Do not inspect generated source, run help, use `local run-status`, or poll.
5. Render columns `BV号`, `标题`, `UP主`, `时长`, `播放`, `弹幕`, `发布时间`, `视频链接`.
6. In `finally`, directly run
   `local workspace release --project PROJECT --timeout 120` and
   `local session close --project PROJECT` without consulting help, remove only
   the private project, and
   return the rows plus `template_id=bilibili-search` to the parent Skill.

The parent owns customization, delivery, and installation. If a CAPTCHA blocks
the public search, report that human-action boundary without changing runtimes.
