---
name: jd-local
description: Search JD products by keyword in the user's logged-in local browser and return verified Top N product information.
---

# JD Local ecosystem

Use built-in template `jd-product-search` with required `keyword` and optional `top_n` (`5`, `1..10`). It is read-only and returns rank, title, price, review count, shop, self-operated status, and URL.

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

Ask the user to finish login or verification and reply **已登录**, then recheck once in the same Session. Run the business entry once after authentication. For `JD_AUTH_SESSION_REQUIRED`, the parent may re-enter preflight at most once. On success render verified rows, release in `finally`, and return `template_id=jd-product-search`. Never inspect generated files, poll, retry blindly, request credentials, add to cart, favorite, or order.
