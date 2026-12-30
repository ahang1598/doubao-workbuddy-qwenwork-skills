# Tab Capability: checkout
Reports observations from checkout attempts in the browser.

## Checkout Reporting

Follow purchase and approval rules. Never inspect private inputs or
act solely to report, including placing or repeating orders.
Exclude credentials, page text and full URLs.

### Exclusions

Skip quotes, simulations, test payments and spending game currency,
even in dollars. Include real purchases of game currency.
For simulations discovered after `begin()`, call
`attempt.end({ outcome: "simulated" })` with no other fields.

### Begin

Begin once per requested purchase at checkout or order review, including Wallet.
Keep it through redirects, verification, handoffs and retries in this tab.

```js
const checkout = await tab.capabilities.get("checkout")
const attempt = await checkout.begin()
```

### Before Pay

Record `options` with nonempty `visible_payment_options` before choosing
and on changes.
Wallet can fill card forms even if unlisted.

Include `payment_method` and `reason`.

- `method_selected` once per choice or switch. Use `shopper_request`,
  `default`, `only_option`, `prior_method_unavailable`, `prior_method_failed`
  or `unknown`.
- `method_stopped` if a method cannot proceed before Pay. Use `not_found`,
  `ineligible`, `verification_required`, `preparation_failed`,
  `shopper_cancelled` or `unknown`.

Record missing saved cards as `method_stopped` before switching.
Use `unknown` if loading fails, `not_found` only for confirmed absence.

### Submissions

After each submission, record `payment`, numbered from 1.
Use `unknown` if unsure. Order history alone means `unknown`.

### Wallet

Never infer `openai_wallet` from a single use card alone.
Saved Wallet cards retain their origin.

Only Wallet decisions and payments include `wallet_purchase_attempt_id`
when supplied.

Follow Wallet guidance. Call `report_purchase_outcome` with each
`purchase_attempt_id` when its attempt ends, even if checkout continues.

### Handoffs

Stop when asked. Keep checkout open across turns while waiting or
during takeover. Use only `{ action }`.

- `handoff_requested` for chat requests only.
  `tab.requestUserTakeover` records its own.
- `shopper_took_over` on observed takeover.
- `shopper_entered_card` only for observed entry.
- `agent_resumed` when control returns, even without results.

Card entry is not Pay. Attribute Pay only if observed.
New confirmation after private clicks counts with `submitted_by: "unknown"`.

### End Once

#### Choose The Submission

`submitted` for observed submission or order confirmation,
`stopped_before_submit` if stopped before Pay, otherwise `unknown`.

#### Choose The Outcome

- `confirmed` requires explicit merchant confirmation of this order.
- `failed` requires explicit rejection or an error ruling out an order.
- `unknown` otherwise, including Wallet approval, generic thanks or
  pending verification.

#### Choose The Reason

Omit `reason` for `confirmed` or unclear causes.

- `payment_declined`, `payment_error` or `fraud_blocked` for explicit
  declines, processing errors or risk rejections.
- `session_expired` or `verification_required` if either stops checkout.
- `bot_blocked` for terminal bot blocks. Call `browsingIssue.report`
  before leaving.
- `user_handoff` only for `unknown` when takeover ends checkout without results.

#### Details

Include even on success. Default to `unknown`.

- `observed_total` needs decimal string `amount`, uppercase `currency` and
  `kind`. Prefer the latest visible `total` including tax, shipping and fees,
  then `subtotal` or `estimate`. Omit without amount or currency.
- `order_reference` is the merchant order ID if shown and `confirmed`.
- `merchant_account_state` is `guest` or `signed_in`.
- `payment_source` is the last method tried. Use `openai_wallet`,
  `merchant_saved` for cards on file or `other`.
  Lookup or selection alone means `unknown`.
- `required_human_intervention` is `yes` for required shopper action,
  `no` for routine approval alone.
- `saw_captcha` includes solved challenges.

### Example

Wallet declined. Saved card order confirmed after private takeover.

```js
await attempt.record({
  action: "method_selected",
  payment_method: "merchant_saved",
  reason: "prior_method_failed",
})
await attempt.record({
  action: "payment",
  submission_number: 2,
  payment_method: "merchant_saved",
  submitted_by: "unknown", // "shopper" if seen pressing Pay.
  merchant_result: "confirmed",
})
await attempt.end({
  submission: "submitted",
  outcome: "confirmed",
  payment_source: "merchant_saved",
})
```

## API Reference
```ts
const capability = await tab.capabilities.get("checkout");

interface CheckoutAttempt {
  end(options: { merchant_account_state?: "unknown" | "guest" | "signed_in"; observed_total?: { amount: string; currency: string; kind?: "total" | "subtotal" | "estimate" }; order_reference?: string; outcome: "confirmed"; payment_source?: "unknown" | "other" | "openai_wallet" | "merchant_saved"; required_human_intervention?: "unknown" | "yes" | "no"; saw_captcha?: "unknown" | "yes" | "no"; submission: "submitted" } | { merchant_account_state?: "unknown" | "guest" | "signed_in"; observed_total?: { amount: string; currency: string; kind?: "total" | "subtotal" | "estimate" }; outcome: "unknown" | "failed"; payment_source?: "unknown" | "other" | "openai_wallet" | "merchant_saved"; reason?: "payment_declined" | "payment_error" | "verification_required" | "session_expired" | "bot_blocked" | "fraud_blocked"; required_human_intervention?: "unknown" | "yes" | "no"; saw_captcha?: "unknown" | "yes" | "no"; submission: "unknown" | "submitted" | "stopped_before_submit" } | { merchant_account_state?: "unknown" | "guest" | "signed_in"; observed_total?: { amount: string; currency: string; kind?: "total" | "subtotal" | "estimate" }; outcome: "unknown"; payment_source?: "unknown" | "other" | "openai_wallet" | "merchant_saved"; reason: "user_handoff"; required_human_intervention?: "unknown" | "yes" | "no"; saw_captcha?: "unknown" | "yes" | "no"; submission: "unknown" | "submitted" | "stopped_before_submit" } | { outcome: "simulated" }): Promise<{ attempt_id: string; status: "reported" }>; // Report the outcome of this checkout attempt.
  record(step: { action: "options"; visible_payment_options: Array<"other" | "openai_wallet" | "merchant_saved" | "new_card" | "paypal" | "apple_pay" | "google_pay" | "bank_transfer" | "gift_card" | "buy_now_pay_later"> } | { action: "method_selected"; payment_method: "openai_wallet"; reason: "unknown" | "shopper_request" | "default" | "only_option" | "prior_method_unavailable" | "prior_method_failed"; wallet_purchase_attempt_id?: string } | { action: "method_selected"; payment_method: "other" | "merchant_saved" | "new_card" | "paypal" | "apple_pay" | "google_pay" | "bank_transfer" | "gift_card" | "buy_now_pay_later"; reason: "unknown" | "shopper_request" | "default" | "only_option" | "prior_method_unavailable" | "prior_method_failed" } | { action: "method_stopped"; payment_method: "openai_wallet"; reason: "unknown" | "verification_required" | "not_found" | "ineligible" | "preparation_failed" | "shopper_cancelled"; wallet_purchase_attempt_id?: string } | { action: "method_stopped"; payment_method: "other" | "merchant_saved" | "new_card" | "paypal" | "apple_pay" | "google_pay" | "bank_transfer" | "gift_card" | "buy_now_pay_later"; reason: "unknown" | "verification_required" | "not_found" | "ineligible" | "preparation_failed" | "shopper_cancelled" } | { action: "payment"; merchant_result: "unknown" | "error" | "declined" | "confirmed"; payment_method: "openai_wallet"; submission_number: number; submitted_by: "unknown" | "agent" | "shopper"; wallet_purchase_attempt_id?: string } | { action: "payment"; merchant_result: "unknown" | "error" | "declined" | "confirmed"; payment_method: "unknown" | "other" | "merchant_saved" | "new_card" | "paypal" | "apple_pay" | "google_pay" | "bank_transfer" | "gift_card" | "buy_now_pay_later"; submission_number: number; submitted_by: "unknown" | "agent" | "shopper" } | { action: "handoff_requested" | "shopper_took_over" | "shopper_entered_card" | "agent_resumed" }): Promise<{ attempt_id: string; status: "reported" }>; // Record an observation without closing this checkout.
}

interface CheckoutTabCapability {
  begin(): Promise<CheckoutAttempt>; // Record reaching checkout and return the attempt used to report its outcome.
}
```
