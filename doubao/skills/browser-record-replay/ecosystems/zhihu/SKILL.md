---
name: zhihu-local
description: Search Zhihu content by keyword through the user's local browser and return verified result information. Use when a request asks to search 知乎 questions, answers, or articles.
---

# Zhihu Local ecosystem

This built-in read-only ecosystem is invoked by natural language. Never ask the
user to create a project, select a template, or run a command. Execute it
silently; only login, CAPTCHA, or another human-only action may interrupt it.

## Capability

- Required `keyword`; optional `limit` defaults to `10` and is bounded to `1..20`.
- Returns `type`, `title`, `author`, `excerpt`, `voteup_count`, `comment_count`, and `url`.
- Success requires non-empty verified Zhihu links and `validated=true`.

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
     --name zhihu-search --template zhihu-search
   ```

3. Write only `keyword` and `limit` to `PROJECT/params.json`, start the Local
   session, and run the check exactly once:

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

   Ask the user to finish in the opened Zhihu page and reply **已登录**. Do not
   request credentials or poll. Rerun the check before business execution.
5. Run the project directly without `--script` and without
   `--retain-workspace`; do not inspect generated source.
6. Render columns `类型`, `标题`, `作者`, `摘要`, `赞同数`, `评论数`, `知乎链接`.
7. In `finally`, directly run
   `local workspace release --project PROJECT --timeout 120` and
   `local session close --project PROJECT` without consulting help, remove only
   the private project, and
   return the rows plus `template_id=zhihu-search` to the parent Skill.

The parent owns customization, delivery, and installation.
