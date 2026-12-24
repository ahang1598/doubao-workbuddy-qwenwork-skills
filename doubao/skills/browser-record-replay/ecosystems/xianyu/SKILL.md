---
name: xianyu-local
description: Search Xianyu products by keyword in the user's local browser and return verified Top N listings.
---

# Xianyu Local ecosystem

Use `xianyu-product-search` with required `keyword` and optional `top_n` (`5`, `1..10`). Create a private project and one Session; run the check exactly once:

```bash
"$RPA_DEV" local run --project "$PROJECT" --script "$PROJECT/auth/check.js" --param-file "$PROJECT/params.json" --retain-workspace --timeout 120
```

For `login_required=true`, run prepare exactly once:

```bash
"$RPA_DEV" local run --project "$PROJECT" --script "$PROJECT/auth/prepare.js" --param-file "$PROJECT/params.json" --retain-workspace --timeout 120
```

Then run exactly once:

```bash
"$RPA_DEV" local workspace present-auth --project "$PROJECT"
```

Ask for the **已登录** chat reply and recheck once. Run the business project directly, render rank/title/price/want count/condition/seller credit/location/URL, release in `finally`, and return `template_id=xianyu-product-search`. Never inspect generated files, poll, chat with sellers, favorite, or purchase.
