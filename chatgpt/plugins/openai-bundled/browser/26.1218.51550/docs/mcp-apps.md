# MCP Apps

The `mcpapps` browser controls existing app tabs in this task. For inline-only apps, ask the user to expand the app first.
Use `browser.tabs.get(sessionId)` for a specific app or `browser.tabs.selected()` for the current app.
Closing the app invalidates its tab handle. This browser cannot create or navigate tabs.

Use the documented Playwright locators to inspect the app, click controls, and fill fields.
Clicks use synthetic events. Native pointer and keyboard operations are unavailable.
Locator actions use the shared browser action checks and wait for elements to become ready.
Locator timeouts are supported. Forced clicks, modifiers, and non-left clicks are unsupported.

Use `tab.playwright.frameLocator()` to locate controls inside an embedded website.
Chain `frameLocator()` calls for nested frames. Website access may require approval before entering each frame.
Navigation or replacement of an approved document invalidates access to it.
Screenshots of apps containing embedded frames and clicks inside transformed frames are unsupported.
