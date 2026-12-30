# Tab Capability: captchaGuidance
Authorize one CAPTCHA attempt on the current site.

# CAPTCHA attempts

Follow the CAPTCHA instructions in this browser’s documentation. After
inspecting the current tree and emitting a fresh screenshot, call once per
attempt. Respect prohibitions and refusals without calling. For an always-ask
rule, replace `check()` below with `check({ requireApproval: true })` to request
one-time approval without spending an automatic attempt.

```js
const captchaGuidance = await tab.capabilities.get("captchaGuidance");
const decision = await captchaGuidance.check();
nodeRepl.write(decision);
```

Even after a yes in chat, run the check and wait for the result before
acting in a later tool call. Only `status: "allowed"`
permits one attempt. Its source is `"automatic"` or `"user"` (already approved
once). An always-ask rule requires `"user"`. Do not ask separately in chat,
offer ongoing permission or change settings while handling a challenge.

Stop on `declined`, `unavailable`, an error or a missing result. Never replay a
check or use it to inspect the balance. An automatic grant counts immediately,
even if abandoned. The 24-hour allowance spans conversations and subdomains of
the same site. A one-time approval applies only to this attempt.

## API Reference
```ts
const capability = await tab.capabilities.get("captchaGuidance");

interface CaptchaGuidanceTabCapability {
  check(options?: { requireApproval?: boolean }): Promise<{ source: "automatic" | "user"; status: "allowed" } | { status: "declined" } | { status: "unavailable" }>; // Require one-time user approval for an always-ask rule, otherwise use the site allowance when available.
}
```
