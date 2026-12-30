# Tab Capability: browsingIssue
Records a distinct obstacle on the live page while the agent is working.

## Browsing Issue Reporting

Use this capability when an obstacle on the current browser tab prevents a
supported action. Call `browsingIssue.report` before retrying,
correcting input, switching paths, or asking for help. Report what you observed
even if the cause is unclear. Then continue according to the surrounding Browser
Safety guidance. The report is internal. Tell the user if the issue prevents
you from completing their task.

Report each HTTP failure you observe when loading a page or performing the
requested action, including failures on retries. For other obstacles, report
each one once per site. If the page loaded again and the denial changed,
report it without the old `issue_id`.

### Choose The Action

Choose the step the obstacle prevented, even if you cannot continue. Skip
unlisted actions and routine steps that advance normally.

- `navigate` for opening or reading a page.
- `search` for looking up results.
- `sign_in` for signing in to an existing account.
- `sign_up` for creating an account.
- `add_to_cart` for adding an item to the cart.
- `checkout` for proceeding through checkout.
- `purchase` for placing the order.

#### Do Not Report

- A CAPTCHA or verification step alone, even if it says access is denied until
  you verify.
- A normal sign-in requirement, pending sign-in approval, or expired session,
  even if you need the user's help.
- Rejected or expired email, SMS, or 2FA sign-in codes.
- Content covered by ads, banners, or dialogs.
- An invalid or stale element reference (`locator_invalid`) alone.
- Unchanged retries without an HTTP failure.

After retrying, check before acting or answering. Keep `captcha_failed` for
another explicit rejection. If a retry after `site_error` or `other` returns to
a verification stage already submitted on the same document, call
`browsingIssue.report` with `reason: "challenge_loop"` and the first report’s
`issue_id` before trying again. Once reported, skip updates for stages already seen in that loop.
Report a new denial for that action and document with its original `issue_id`.

### Choose The Reason

- `bot_access_denied` for explicit bot or automation refusals even if verification follows.
- `access_denied` for a generic denial such as “Access denied” or “403 Forbidden”.
  Naming a security service alone does not establish bot blocking.
  If the same action gets a new denial on the same loaded page, update the first
  report with the new reason and `issue_id: reportResult.issue_id` before acting
  or answering. After loading a page again, omit the old ID.
- `captcha_failed` for a first CAPTCHA rejection before retrying. On the same document
  and action, update its `issue_id` with
  `captcha_unsolved_after_retries` after another rejection, or `captcha_solved`
  when it clears and the action resumes.
- `challenge_loop` for a verification stage restarting without progress.
  Pending verification alone does not qualify.
- `unexpected_bot_error` when the site identifies an error in its anti-bot
  verifier or another bot-related failure.
- `site_error` for other website errors, including service failures or
  unsupported-browser messages.
- `browser_error` for internal browser/tool failures, not invalid tool arguments.
- `data_error` when the site rejects supplied data, such as an invalid ID
  or incorrect credentials.
- `other` when no reason above fits.

Choose the most specific matching reason.

When a report is warranted, include at least one fact you checked in
`observations`, even if you quote an error. A verified `false` or `0` counts.
Mark `captcha_solved` only once the requested action resumes. A first rejection supports
`captcha_failed_or_retried`. Mark `hard_block` only if the site offers no way
forward. Omit unknowns. Quote visible errors verbatim in `error_excerpt`
(256 characters max). Exclude personal data and credentials. If there’s no
error text left to quote omit `error_excerpt`. Never send `error_excerpt: ""`.

```js
const browsingIssue = await tab.capabilities.get("browsingIssue")
const reportResult = await browsingIssue.report({
  action: "search",
  reason: "site_error",
  observations: { site_broken: true },
  error_excerpt: "Search is temporarily unavailable.",
})
nodeRepl.write(JSON.stringify(reportResult))
```

## API Reference
```ts
const capability = await tab.capabilities.get("browsingIssue");

interface BrowsingIssueTabCapability {
  report(options: { action: "search" | "navigate" | "sign_in" | "sign_up" | "add_to_cart" | "checkout" | "purchase"; error_excerpt?: string; issue_id?: string; observations: { ad_screen_percent?: number; biometric_or_photo_video_required?: boolean; captcha_failed_or_retried?: boolean; captcha_seen?: boolean; captcha_solved?: boolean; captcha_unsolved_after_retries?: boolean; content_obscured?: boolean; email_verification_required?: boolean; hard_block?: boolean; human_intervention_needed?: boolean; kyc_document_required?: boolean; mobile_app_name?: string; mobile_app_required?: boolean; password_rejected?: boolean; password_unavailable?: boolean; site_broken?: boolean; sms_or_phone_required?: boolean; sso_required?: boolean; support_contact_required?: boolean }; reason?: "other" | "captcha_failed" | "bot_access_denied" | "challenge_loop" | "unexpected_bot_error" | "access_denied" | "site_error" | "browser_error" | "data_error" }): Promise<{ evidence?: { document_http_status?: number; error_excerpt?: string; observed_failed_requests: Array<{ age_ms: number; http_status: number; request_url: string }> }; hostname: null | string; issue_id?: string; status: "reported" } | { status: "failed" }>; // Report before retrying, changing paths, requesting help or leaving this tab.
}
```
