---
name: kuaishou-local
description: Search Kuaishou content by keyword in the user's local browser and return verified Top N video information, including product-related content.
---

# Kuaishou Local ecosystem

Use built-in template `kuaishou-search` with required `keyword` and optional `top_n` (`5`, range `1..10`). It is read-only, requires login preflight, and returns rank, title, author, likes, views, duration, video URL, and cover URL.

Create a private project, write only declared inputs, and start one Session; run the check exactly once:

```bash
"$RPA_DEV" local run --project "$PROJECT" --script "$PROJECT/auth/check.js" --param-file "$PROJECT/params.json" --retain-workspace --timeout 120
```

Only for `login_required=true`, run prepare exactly once:

```bash
"$RPA_DEV" local run --project "$PROJECT" --script "$PROJECT/auth/prepare.js" --param-file "$PROJECT/params.json" --retain-workspace --timeout 120
"$RPA_DEV" local workspace present-auth --project "$PROJECT"
```

Ask the user to log in and reply **已登录**, then recheck once in the same Session. Continue only when authenticated and perform the business run exactly once: run the project directly, render verified rows, and release in `finally`. Return `template_id=kuaishou-search` to the parent. Do not inspect generated files, poll, reveal commands, like, follow, comment, or purchase.

The Web capability searches video results, including product-related content; it does not represent the rows as Kuaishou Shop product records and does not invent price or sales fields.
