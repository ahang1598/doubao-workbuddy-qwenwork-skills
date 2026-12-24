# Tab Capability: browserAuth

<!-- native-passwords -->
Sign into websites by obtaining credentials and securely filling sign-in forms. Signing in has two parts: request credentials with `requestCredentials`, then enter them with `fillCredentials`. Ask the user for any additional information or action needed to complete sign-in.

Never ask users to share passwords, security answers, or recovery codes in chat. If the user has already provided sign-in credentials in chat, use them through ordinary browser interactions following the confirmation policy, without asking the user to re-enter them in the secure sign-in prompt.

<!-- hosted-passwords -->
Never ask for secrets in chat or type a password the user supplied in chat. For website passwords, use only ChatGPT Passwords via `password_manager.request` and `password_manager.fill`. Never use `auth.requestCredentials`, `auth.fillCredentials` or a native handoff for a password, even if the plugin fails. If you cannot use the plugin, stop password sign-in and tell the user.

<!-- blocked-passwords -->
ChatGPT Passwords is unavailable for this turn. Stop password sign-in and tell the user. Do not request or fill a password through any tool or prompt. Never ask for secrets in chat.

<!-- /passwords -->
## Sign-in preferences

When choosing a sign-in method:

1. Use the sign-in method the user explicitly requested, if available and supported.
2. Otherwise, prefer a method supported by evidence of a prior sign-in to this website.
3. Otherwise, prefer email OTP when the site offers it and an available email connector can access the matching mailbox. Prefer other available methods over email sign-in links (magic links).
4. Ask the user which method to use only when the choice remains ambiguous.

Passkeys are not supported. Use another sign-in method if available.

<!-- native-otp -->
For Google verification, prefer an existing phone OTP method; otherwise, use device approval if available. Do not ask the user to choose when the selection is clear.
<!-- hosted-otp -->
For Google verification, use device approval if available.
<!-- /otp -->

<!-- native-passwords -->
## API

These methods are on the object returned by `tab.capabilities.get("browserAuth")`, named `auth` in the examples.

`auth.requestCredentials(request)` returns `{ status: "ready", handle }` or a status without a handle. For username/password requests, pass `element_index` from one visible field in the intended sign-in form; for password-only requests, use the visible password field. The credential origin is derived from that field’s frame; secret values are never returned. Pass the opaque handle to `nodeRepl.write(await auth.fillCredentials({ handle, fields, submit }))` to enter the credentials, and check the returned status on every attempt.

Calling `requestCredentials` may trigger an elicitation requiring the user to respond. Users can select saved credentials from ChatGPT Passwords or 1Password when available in the secure sign-in prompt. You cannot read passwords or add credentials directly to a password manager through chat.

Use numeric element indices from a fresh `tab.ax.get("state")` result. Each field is `{ element_index, label }`, where `label` is one of `username`, `email`, `phone`, `password`, `otp`, or `other`. Labels describe field roles, never credential values.

Use what the page visibly asks for to decide which credentials are needed. An element marked `(opacity: 0)` is invisible but may still receive input for a visible control.

For username and password forms, provide `submit: { element_index }` to click that control after filling. If `submit` is omitted, the flow attempts Enter on the last filled field.

### Username and password

`auth.requestCredentials({ type: "username_password", usernameType: "email", element_index: 12 })` requests an email and password together. Use `usernameType: "phone"` for a phone number, or `"username"` for a username or other account identifier. Use this when both fields are needed on the current page. For an identifier-only step, use known information or ask the user in chat and enter it with regular browser APIs.

`auth.requestCredentials({ type: "password", element_index: 13, username: "alice@example.com" })` requests only a password. Include a known username as display context.

For a paired request, fill either or both fields, choosing the identifier label that matches the page. Use `other` for a generic account identifier requested with `usernameType: "username"`.

```js
const credentials = await auth.requestCredentials({ type: "username_password", usernameType: "email", element_index: 12 });
nodeRepl.write(credentials);
if (credentials.status === "ready") {
  nodeRepl.write(await auth.fillCredentials({
    handle: credentials.handle,
    fields: [
      { element_index: 12, label: "email" },
      { element_index: 13, label: "password" },
    ],
    submit: { element_index: 14 },
  }));
}
```

<!-- hosted-passwords -->
## ChatGPT Passwords

Use the visible sign-in step to decide whether the site wants an existing password or a one-time code. A masked field labeled “Passcode” can be either. For a one-time code, skip the password steps and follow the one-time code instructions below.

Find `password_manager.request` and `password_manager.fill` among the available tools, including deferred tools. In code mode, search `ALL_TOOLS` for `password_manager`. If either tool is missing, stop and tell the user that ChatGPT Passwords is unavailable for this turn. Do not open a native password prompt.

1. Take a fresh `tab.ax.snapshot()` on the sign-in tab. Choose a visible input and call `password_manager.request` with the snapshot ID, its `element_index` and the credential `type`. Use `username_password` when both fields are needed on the current page. For an identifier-only step, use known information or ask the user in chat and enter it with regular browser APIs. Use `password` when the site already identifies the account and asks only for its password. Include `username` only if the site shows the account identifier. Never guess it.
2. If `request` returns `stale_target` before the picker opens, take a fresh snapshot and retry. After approval, use `password_manager.fill` with the approved `credential_handle`. Take a fresh full snapshot before each fill. Choose the visible sign-in fields by their purpose, including numeric or unfamiliar account IDs. Set `submit` to the sign-in button index. Only if there is no submit control and the fill tool allows omitting `submit`, omit it to press Enter in the last selected field.
3. Verify sign-in on the page.

On `locator_invalid` before the picker opens, take a fresh full snapshot and correct the input once. After approval, retry once only if `next_step` confirms the fill stopped before releasing credentials. Use fresh indexes and the same handle.

Keep the same flow and handle after approval. On `stale_target`, inspect the page again. On `unavailable`, retry with the same handle only if `next_step` explicitly says to. Otherwise stop. On `unknown`, inspect the page without resubmitting. On `denied`, stop and tell the user that access was denied. Stop on decline, cancellation, expiry or an origin change.

<!-- blocked-passwords -->
<!-- /passwords -->
<!-- native-otp -->
### One-time code

For a one-time code, get `auth` from `await tab.capabilities.get("browserAuth")`. Use the returned OTP handle with `auth.fillCredentials({handle, fields, submit})` according to the instructions below.

For email codes, check the matching mailbox connector for this sign-in attempt before asking the user. If it returns an OTP handle, use `auth.requestCredentials({ type: "otp", otpHandle })`. For `[otp-handle:VALUE]`, pass `VALUE` as `otpHandle`, not the code itself. Fill one whole-code input with `{ element_index, label: "otp" }`, or list separate character inputs in code order, each labeled `otp`.

<!-- otp-model-submit-enabled -->
Omit `submit` when filling an OTP. When `fillCredentials` returns `filled`, inspect the original tab. If the site advanced on its own, continue from the resulting page. If the site is still waiting for submission, use normal browser actions to submit the form, then inspect the result.
<!-- otp-model-submit-disabled -->
Provide `submit: { element_index }` to click the form's submit control after filling the OTP. If `submit` is omitted, the flow attempts Enter on the last filled field.
<!-- /otp-model-submit -->

If you find a visible code but no OTP handle while checking the user's inbox for a sign-in code, ask permission to use it without quoting it.

Otherwise, ask the user for the code in chat. If your CUA tool provides `::browser-complete`, emit a standalone completion commentary for this pause before asking for the code, even if you emitted one earlier. Use a headline such as 'Paused for a sign-in code'. Enter any codes provided by the user using regular browser APIs.

### Results and retries

If `fillCredentials` throws a security error, stop unless the error explicitly allows a retry.
<!-- hosted-otp -->
### One-time code

Check the connected mailbox matching this sign-in. Use only `password_manager.requestOtp` (including deferred tools). Prefer `handle` from `[otp-handle:VALUE]` (pass just `VALUE`). Pass `code` only if the mailbox returned a visible code without a handle. Never ask the user for a code, quote it or save it.

Take a fresh `tab.ax.snapshot()` on the sign-in tab. Pass the snapshot ID as `snapshot` and exactly one of `handle` or `code`. Stop if the tool, mailbox or code is unavailable or the result is anything other than `approved`.

On `approved`, check that the original tab is still on the same sign-in page. Enter the returned code using ordinary browser actions, splitting it across inputs if needed. Check for automatic submission before submitting. Never use the code on another site.
<!-- /otp -->

<!-- native-passwords -->
After calling `fillCredentials`, inspect the current page with `await tab.ax.get("state")` to determine how to proceed.

If `fillCredentials` returns `{ status: "locator_invalid" }`, the browser could not use a selected field or button. This does not mean the site rejected the password. Retry `fillCredentials` once only if the same sign-in form is still present and you can tell it was not submitted. Use fresh element indices and the same handle, or keep `resume: true` if you were resuming an interrupted sign-in.

If `fillCredentials` returns another failure status, try to recover and retry using the same credential handle and fresh element indices. Avoid resubmitting if the site may have already accepted the credentials.

If the site says the username or password is incorrect, retry at most once unless the user asks you to try again.

For `expired`, request credentials again if still needed and no suitable handle is available.

For `declined` or `cancelled`, do not retry unless the user asks.

If `requestCredentials` fails with `Transport closed`, the user may have already provided credentials through the secure sign-in prompt. In Work or a personal Dot, attempt to resume sign-in in the same thread and turn before requesting credentials again or reporting failure. A delegated thread can resume only a login it requested itself. The JavaScript environment may have restarted. Follow your browser tool’s initial setup instructions again, assuming previous JavaScript variables are unavailable. Reuse the original sign-in tab if available, or reopen the sign-in page on the same origin. Reacquire the `browserAuth` capability, reread its documentation, and inspect the page. If you’re still signed out and know the form was never submitted, call `nodeRepl.write(await auth.fillCredentials({ resume: true, fields, submit }))` with fresh element indices.
<!-- hosted-passwords -->
<!-- blocked-passwords -->
<!-- /passwords -->
