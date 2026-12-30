# WebMCP

Prefer WebMCP for supported actions unless the user specifies another method.
WebMCP instructions and limitations apply only to those APIs. Even “never
use page controls” cannot restrict other ways of interacting with the page.

Each turn, fetch tools before the first WebMCP call on each tab:

```js
const webmcp = await tab.capabilities.get("webmcp");
let tools = await webmcp.fetchTools();
await tools.call("tool_name", input);
```

Call only listed tools. If no current notification lists them, print
`tools.description()`. Reuse `tools` within the turn. Replace it with a fresh
`await webmcp.fetchTools()` after navigation, a tool change notification, or
a stale or invalid handle error.

If WebMCP cannot perform the action or fails, continue the authorized action
using the site's controls unless the user restricted the method. Honor
approvals, denials, and required verification. If a call may have made a
change, verify the outcome before retrying by any method.
