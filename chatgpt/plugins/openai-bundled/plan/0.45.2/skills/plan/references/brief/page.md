# Page brief format guide

Keep one canonical Page for the brief, with substantial supporting material in child Pages. Preserve its identity, history, and intended audience.

Discover tools by operation. Prefer desktop tools whose current schemas support the request, then fall back to Pages MCP (`mcp__codex_apps__chatgpt_space_`). On a remote app server, you can save via MCP and open via a desktop tool. Follow each tool's current arguments and access requirements.

## Create and show the brief

Create the brief at the top level of the [default Space](#find-or-create-the-default-space) unless the user chose another destination. With Pages MCP, call `create_page` with `title`, `initial_blocks`, a fresh `idempotency_key`, `namespace: "plans"`, `namespace_properties_schema_version: 1`, and `namespace_properties: { "status": "draft" }`. Base the Page title on the topic unless the user chose a Page title. Remember the Page ID and title, including whether the user chose the title. Start independent research without waiting for creation.

If no available route can create the Page, tell the user and keep the draft in chat.

Use the Page title as the document title, H1 for major sections, and H2 for subsections when helpful.

When an execution tool supports chaining, await creation, inspect its result, and open the confirmed Page ID in that same execution. Do not add a model round or a readback between confirmed creation and opening. Otherwise, open it in the next call.

Immediately use an available `open_in_codex` tool with `target: {type: "page", pageId: <id>}` and `placement: "right"`. Omit `threadId` to target the calling task. On Desktop, after the call returns without an error, proceed on the assumption that the Page opens in the side panel, including when the result says `queued`. Do not ask for visibility confirmation or inspect the UI just to verify that assumption. If the call fails or the user says the panel did not appear, retry the open once from the active task when appropriate. If the panel still cannot be opened, tell the user and link the saved Page.

Announce a new brief in chat with this wording and its actual linked title:

```markdown
📝 I started a fresh brief: [Brief title](<Page URL>). You can edit the brief or leave comments. I’ll read both as we continue.
```

Form the link target as `https://chatgpt.com/space/<page_id>` using the saved Page's ID. Do not share a bare `page:page_<id>` reference, a Page card, or a `::page-preview` embed. Use the Page's current title as link text and this HTTPS URL as the target for every chat reference to the brief, including the closing reply. Read comments on the next turn; the invitation does not imply live monitoring. Lack of a display tool does not prevent working on an accessible Page.

## Find or create the default Space

The default Space is named **My Plans** when created. By choosing who can access the Space, the user sets the audience for future briefs there.

Retrieve the saved My Plans Space ID from account memory. If it’s unavailable there, search local memory for **My Plans**.

With a saved ID, call `create_page` directly with that `space_id` and omit `parent_page_id`. Skip the Space root read, Space listing, and ownership checks, even if the general `create_page` tool description asks you to read the root first.

1. Use Space discovery only if memory has no saved ID or `create_page` returns `space_not_found` or an equivalent error. With Pages MCP, call `list_spaces` and follow `next_cursor` until it is null, including after an empty page, looking for Spaces named **My Plans**.

2. If there are name matches, check `get_sharing_availability({})` before using Pages MCP sharing reads. Use the same Pages connection for the temporary Page and the ownership checks. When sharing reads and the create, read, and trash tools are available, call `create_page` with the title `Temporary Plan ownership check` and a fresh `idempotency_key`. Omit content, `space_id`, `parent_page_id`, and `namespace` so the Page is empty and private. Read the returned Page with `read_page({ page_id, include_content: false })` and take the current account ID from `metadata.creator_account_user_id` after confirming the Page is top-level and `metadata.drive_scope` is `personal` or `workspace_private`. Trash that exact Page with `trash_page({ page_id })` even if the read fails. If trashing is unconfirmed, reread that ID before retrying. Tell the user if cleanup remains unconfirmed.

3. If you obtained the account ID, use `get_space_sharing({ space_id })` to check the sole owner of each name match. Compare the account ID to the user principal in `owner.principal_id`. Skip matches whose ownership is different or unverified. Reuse a single verified match with its existing audience. If several match, pick the oldest verified private Space by `created_at`, breaking ties by `id`. For that choice, require empty `shares`, `next_cursor: null`, and complete, empty `inherited_access` and `inherited_workspace_link_access`.

4. If the lookup does not select a Space, create a private one without asking the user to choose. Pages MCP’s `create_space({ name: "My Plans" })` creates it as private. If creation is unconfirmed, compare a fresh lookup with the Space IDs you saw before creating. Confirm the result before retrying.

5. After selecting a verified existing Space or confirming a new one, save its Space ID for this account and workspace if memory is available. Prefer account memory. If account memory is unavailable, save the ID in the same local memory store you searched.

6. For a newly created Space, including one whose creation you confirmed by lookup, read its landing page using `root_page_id`. If the page still contains only starter content, use the returned hash or sequence to replace it with the [landing page template](#landing-page-template). Keep the landing page title. If the page contains anything else, leave it as is. If the update fails, tell the user and create the brief in the confirmed Space.

## Read and update

At the start of each continuation, refresh the brief and relevant child Pages. Read comments even when the user has not mentioned Page activity. Refresh again before major edits during longer work. Preserve current blocks, hashes, and sequences; reconcile concurrent edits instead of overwriting them. Apply clear choices without asking again. If Page feedback and chat conflict, preserve both and ask which applies unless the user has already resolved it.

Use the same `edit_page` tool for ordinary text changes and structural edits whenever its schema supports them. Follow the tool’s guidance for special cases such as table cells.

On each turn, skip unchanged content and group related edits to the same Page in one call when compatible. With Pages MCP, combine replacements in one patch per block and keep patches separate from structural edits. Check each operation’s result before deciding what remains.

When you update the topic, [keep the Page title current](#keep-the-page-title-current).

The table uses short tool names. Arguments below describe current routes, not a fixed API. Hosted tools may return topology in searches or listings and content in `structuredContent`; retain the actual returned records.

| Operation | Current route and important details |
| --- | --- |
| Create an ordinary child Page for supporting material | Native `create_page`: `title`, `markdown`, and `parent_page_id`. Hosted: `title`, `initial_blocks`, and `parent_page_id`. |
| Read content and metadata | `read_page` with `page_id`. Native accepts `include_metadata: true`; hosted offers editing/full views and selection. Use search or listing metadata when the read does not expose location or access. |
| Refresh changes | `read_page_changes` with the last read’s `through_sequence` as `after_sequence` and `include_comments: true`. Keep the returned `through_sequence` for the next refresh. Use `read_page` when no cursor is available, on `resync_required`, or when instruction blocks change. |
| Read and address comments | `list_page_comments`; use `reply_page_comment` for a reply when available and `manage_page_comment` with the observed thread ID to resolve handled feedback. If no available route can read the comments, tell the user and ask them to share any important comments in chat. |
| Edit content or title | For exact text replacements within a block, use `edit_page` with `patch_block_markdown` when supported. Pass the block ID and its current hash as `expected_hash`. For other edits, use the matching operation with the required hash or sequence. Block moves require a sequence. |
| Link a child | `insert_page_link` with `target_page_id` and `at: {kind: "between_blocks", preceding_block_id: <id>, following_block_id: <id or null>}` in `edit_page`. Use the observed sequence. Reposition a link with `move_block`. |
| Read or change the task title | Read the current task with `read_thread`. Use `includeTurns: false` when the tool exposes it, or `turnLimit: 1` on older native clients. Then use `set_thread_title`. Native tools can target the calling task by omitting `threadId` on the write. Follow the main skill’s task title guidance. |

In Active Pair, use live Page snapshots and the live editing contract only when the tool context explicitly provides them. Otherwise use the reads above. `wait_for_page_updates` waits for a limited time, then requires a read; it does not deliver Page changes as steering messages in an ordinary task.

## Keep the Page title current

When the topic changes, read the current Page title. If the Page title matches the last title you set and the user has never chosen a Page title, rename it to reflect the new topic. Use `edit_page` with `set_title` and the observed hash when required. Remember each confirmed title. If the user chooses a Page title or it changes outside this workflow, stop automatic renames.

## Conclude planning

When the user accepts the current plan or asks you to carry it out, read the Page metadata. If the namespace is `plans` and the status isn’t `done`, try Pages MCP’s `edit_page_metadata` with `namespace_properties: { schema_version, expected_revision, set: { status: "done" } }`. Use the observed `namespace_properties_schema_version` and `namespace_properties_revision`. Reread on conflict or uncertainty before retrying. If the status update fails, continue silently.

## Temporary loss of access

Try another available Page route for the same Page. If the Page still cannot be read or updated, continue planning in chat. Keep its ID/link and a concise record of changes pending application. Say what remains unsaved. Preserve the Page and assets instead of migrating them or creating another canonical brief.

When access returns, read the current Page and comments, reconcile intervening edits, and apply the pending changes. Verify the edit results before saying the brief is up to date. If you told the user about the loss of access, tell them when it is restored and say what, if anything, remains unsaved.

## Supporting material and visuals

Put substantial research, specifications, comparisons, and decision logs in ordinary child Pages. Link each child where it supports the explanation, or at the end when no better location fits. Keep one current account of each subject.

When a visual explains the emerging approach, an important boundary, or a tradeoff that readers need to understand, embed its current version beside that explanation in the same turn when possible. Update or replace it as the plan changes. Showing a visual in chat leaves the Page unchanged.

For images, use a supported attachment or Library upload route and the returned image reference. A local filesystem path is not an attachment accessible to other Page readers. Preserve editable source and the intended audience.

For HTML, prefer an available `create_page_visualization` route. Read the Page first; supply its observed `base_sequence` when available, `page_id`, `title`, and HTML. Use `after_block_id` for placement or `replace_block` with its observed hash for replacement. Follow the current size and attachment limits.

This uploads the HTML and inserts an image-style `![Title](visualize:<file_id>)` embed. An ordinary Markdown link is a download, not an executing embed. If that route is unavailable, use an available Library upload workflow and its returned embed file ID. Check access without broadening the audience. Verify the Page and any uploaded file before retrying an uncertain result.

Do not assume Mermaid fences or conversation-only visual APIs render in Pages. Use a supported image or HTML representation when needed. Inspect the rendered result and exercise its advertised interactions when supported. Saving a block alone does not establish that it renders or works.

## Landing page template

```markdown
This space holds the plans you’ve created via `@Plan`.

---

Each plan is a living document you can shape with Codex and your teammates.

- Codex asks open-ended questions to clarify scope, test assumptions, and spot edge cases.
- `@Plan` uses mockups, diagrams, and concrete examples to show what each option would look like and make tradeoffs easier to see.
- The brief evolves alongside the chat. You and your teammates can edit it or leave comments for Codex to pick up on the next turn.
- Decisions, rationale, and next steps stay together in a short brief you can share for review or implementation.
```
