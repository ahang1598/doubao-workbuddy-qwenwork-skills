---
name: alibaba1688-local
description: Search 1688 wholesale products by keyword in the user's local browser and return verified Top N supplier listings.
---

# 1688 Local ecosystem

Use `alibaba1688-product-search` with required `keyword` and optional `top_n` (`5`, `1..10`). Create a private project and one Session; run the check exactly once:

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

Ask for the **已登录** chat reply and recheck once. Run the business project directly. For
`ALIBABA1688_ACCESS_VERIFICATION_REQUIRED`, report the site safety-verification block and stop without rerunning.
Otherwise render rank/title/price/minimum order/sales/supplier/URL, release in `finally`, and return
`template_id=alibaba1688-product-search`. Never inspect generated files, poll, inquire, contact suppliers, or order.
