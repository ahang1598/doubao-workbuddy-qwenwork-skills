---
name: taobao-local
description: Search Taobao products by keyword in the user's local browser and return verified Top N product information.
---

# Taobao Local ecosystem

Use built-in template `taobao-product-search` with required `keyword` and optional `top_n` (`5`, range `1..10`). It is read-only and returns rank, title, price, sales, shop, and URL.

Create a private project, write only the declared inputs, start one Session, and run the check exactly once:

```bash
"$RPA_DEV" local run --project "$PROJECT" --script "$PROJECT/auth/check.js" --param-file "$PROJECT/params.json" --retain-workspace --timeout 120
```

Only when `login_required=true`, run prepare exactly once:

```bash
"$RPA_DEV" local run --project "$PROJECT" --script "$PROJECT/auth/prepare.js" --param-file "$PROJECT/params.json" --retain-workspace --timeout 120
```

Then run exactly once:

```bash
"$RPA_DEV" local workspace present-auth --project "$PROJECT"
```

Ask the user to finish login and reply **已登录**, then recheck once in the same Session. Run the business project directly, render verified rows, release in `finally`, and return `template_id=taobao-product-search` to the parent. Do not inspect generated files, poll, reveal commands, add to cart, favorite, or order.
