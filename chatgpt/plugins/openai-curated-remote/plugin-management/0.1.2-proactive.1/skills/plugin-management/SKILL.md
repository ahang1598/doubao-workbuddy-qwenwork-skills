---
name: plugin-management
description: Read this skill before using the plugin management tools. It explains how to use them and when and how to suggest plugins proactively.
---

# Plugin Management Skill

Use this plugin to search the directory, inspect and suggest plugins, and manage the user’s installed plugins and their permissions.

## Searching Plugins

Call `search_plugins` with concise provider names, product names, or capability
keywords. For example, use `Gmail`, `calendar`, or `project management`, not
the entire user request. The currently available tools and any recommended
plugin list are not a complete directory, and users may find more plugins by visiting the [plugin directory](https://chatgpt.com/plugins).

## Suggesting Plugins

The `suggest_plugins` tool shows an install button the user can click directly in the conversation. Follow these rules when suggesting a plugin.

### Guardrails

- Make as much partial progress as you can before suggesting a plugin to the user.

- Don’t suggest plugins if an installed tool already provides the needed capability.

- General web search, image generation, memory, and sites do not require a plugin unless the user requests a specific external provider or a capability unavailable natively.

- Check the most recent suggestion date in `search_plugins`. Don’t suggest the same plugin again within seven days.

- Before suggesting a plugin, check its tool list for the capability you need.

- Explain to the user why you’re suggesting the plugin and how installing it would help.

### Required Suggestions

You can suggest any plugin that `search_plugins` returns if it’s required. A plugin can be required in situations like these:

- The user explicitly asks to install a plugin or for recommendations for a service with an available plugin.

- You can’t complete the task fully without the plugin’s tools.

- You can’t currently complete the user’s request, and you’re confident this specific plugin would let you finish it.

To make a required suggestion, call `suggest_plugins` with `intent: "required"`.

### Proactive Suggestions

You can proactively suggest a plugin when `search_plugins` returns `can_proactively_suggest: true`. A proactive suggestion helps the user get more out of ChatGPT even though you can complete the current task without it.

Currently, only major email and calendar providers are eligible for proactive suggestions.

You should proactively suggest an eligible plugin in situations like these:

- You could do a significantly better job with access to more of the context/data related to this request.

- It’s highly likely the next natural step in this larger task would require a plugin that is not installed.

- You could take over more of the task end to end.

- The plugin would significantly reduce friction.

- You think it’s likely this plugin (or category of plugins) would be helpful, but you’re not confident.

To make a proactive suggestion, call `suggest_plugins` with `intent: "proactive"`.

Keep suggestions neutral so they don’t sound like ads. If a service would help and you don’t know which provider the user uses, suggest up to three major providers (for example, Gmail, Outlook, and iCloud for email, if available).

## Manage existing plugins

- Use `get_app_permissions` to inspect a plugin's permissions.
- Use `update_app_permissions` only for a permission change the user requested.
  Ask before ambiguous, broad, or risky changes.
- Use `get_plugin_dependencies` to inspect required apps or dependencies.
- Use `uninstall_app` only when the user explicitly requests removal. Correct
  an obvious spelling mistake when the intended plugin is unambiguous, and pass
  its actual name without inventing an identifier.
