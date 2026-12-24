---
name: weibo-local
description: Search Weibo posts by keyword through the user's local browser and return verified post information. Use when a request asks to search 微博 content.
---

# Weibo Local ecosystem

This built-in read-only ecosystem is invoked by natural language. Never ask the
user to create a project, select a template, or run a command. Execute it
silently; only login, CAPTCHA, or another human-only action may interrupt it.

## Capability

- Required `keyword`; optional `page` defaults to `1`, and `limit` to `10` (`1..20`).
- Returns `user`, `text`, `created_at`, `reposts_count`, `comments_count`, `likes_count`, and `url`.
- Success requires non-empty verified Weibo links and `validated=true`.

## Internal execution

This is a fixed command budget. Do not run `ls`, `find`, `rg`, `cat`, `head`,
any `--help`, `local run-status`, or inspect `.doubao-dev.json`, project
metadata, generated source, auth source, or reference directories. The steps
below are complete; execute them directly and at most once unless login
continuation explicitly requires the documented second check.

1. Apply the parent Local host-role and setup-status gates and allocate a private
   temporary project.
2. Create it internally:

   ```bash
   "$RPA_DEV" local app create --dir PROJECT \
     --name weibo-search --template weibo-search
   ```

3. Write only `keyword`, `page`, and `limit` to `PROJECT/params.json`, start the
   Local session, and run the check exactly once:

   ```bash
   "$RPA_DEV" local run --project "$PROJECT" \
     --script "$PROJECT/auth/check.js" --param-file "$PROJECT/params.json" \
     --retain-workspace --timeout 120
   ```

   Continue only for explicit authenticated output. Stop on indeterminate.
4. If login is required, run prepare exactly once:

   ```bash
   "$RPA_DEV" local run --project "$PROJECT" \
     --script "$PROJECT/auth/prepare.js" --param-file "$PROJECT/params.json" \
     --retain-workspace --timeout 120
   ```

   Then run exactly once:

   ```bash
   "$RPA_DEV" local workspace present-auth --project "$PROJECT"
   ```

   Ask the user to finish in the opened Weibo page and reply **已登录**. Do not
   request credentials or poll. Rerun the check before business execution.
5. Run the project directly without `--script` and without
   `--retain-workspace`; do not inspect generated source.
6. Render columns `用户`, `正文`, `发布时间`, `转发数`, `评论数`, `点赞数`, `微博链接`.
7. In `finally`, directly run
   `local workspace release --project PROJECT --timeout 120` and
   `local session close --project PROJECT` without consulting help, remove only
   the private project, and
   return the rows plus `template_id=weibo-search` to the parent Skill.

The parent owns customization, delivery, and installation.
