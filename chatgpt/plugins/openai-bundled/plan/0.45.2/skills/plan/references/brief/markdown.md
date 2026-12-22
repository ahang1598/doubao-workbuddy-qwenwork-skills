# Markdown brief format guide

Keep one canonical Markdown file for the brief. Choose a location that fits the task, the user's preferences, and relevant repository or workspace guidance. If no appropriate location is clear, ask the user and keep the initial draft in chat while resolving the destination. There is no fixed repository-root or private-directory default.

## Create and show the brief

Read the local instructions and context needed to choose the destination before writing. For a new brief, choose a descriptive filename. If that path already exists, choose another filename.

Use the topic as the title unless the user chose one. Put the title in a single H1. Below it, write a short opening and the applicable sections and bullets as described in the main skill. Use H2 for major sections and H3 for subsections when useful.

Announce a new brief in chat with this wording, its actual title, and its absolute file path:

```markdown
📝 I started a fresh brief: [Brief title](<absolute file path>)

We can work through it here, and I’ll keep the brief up to date as we go.
```

Use paths and file tools for the environment that owns the chosen location. For a remote workspace, identify the remote host when needed and keep links valid there; do not invent a matching laptop path. A client switch does not move the brief or its assets.

Saving a planning brief does not itself authorize staging, committing, pushing, or changing ignore rules. Leave those decisions to existing user authorization and repository guidance. Keep the brief suitable for checking into Git if the user chooses.

## Read and update

At the start of every turn after the brief exists, reread the file from disk, even if the user did not mention editing it. Treat the user’s edits as input alongside their chat message. If the file may have changed again before you write, reread it and preserve the user’s changes.

Show a changed passage when it helps the user make the current decision.

Use Markdown checkboxes for `Choose one` or `Choose any` prompts when useful. Treat checked items as user input, including partial answers. If a file edit and the chat conflict, preserve both and ask which applies unless the user has already resolved it.

After writing, read back enough to confirm the intended change and check any new file links. Keep a concise record of the canonical path and supporting locations in task context so a later continuation can find them.

Use the available tools to read or change the task title according to the main skill’s task title guidance. TUI tools may be exposed through a bridge or a dynamic namespace. Use their actual schemas.

If file access cannot be restored, continue in chat, retain the canonical path, and tell the user what remains unsaved. Track those changes and reconcile them with the file when access returns. If a first write is impossible, explain the limitation and resolve an accessible destination with the user. Do not claim a chat draft has been saved.

## Supporting files and visuals

Keep substantial research, specifications, comparisons, decision logs, and editable visual sources in related files at an appropriate nearby location. Create a supporting directory only when useful; follow existing conventions. Use relative links within the documents so related files can travel together. Link supporting material where it helps the reader, with one current account of each subject.

Use standard Markdown image links for saved images. Preserve diagram source; use Mermaid fences where the intended viewer supports them, or provide a rendered image and a short text explanation. Check relative paths and avoid assuming that a terminal can display images or execute HTML.

Save interactive HTML as a related file and reference it with a regular Markdown link.

```markdown
[Open the mockup](./mockup.html)
```

Include the essential conclusion in text and, when helpful, a static preview. Open or test it in a browser only when one is available. Keep its dependencies usable in the destination environment. Do not use Page embeds or upload to a shared service merely to make a Markdown brief display a visual.

Follow the shared visual reference for authoring and testing the visual itself. Report unverified rendering or interaction accurately.

## Conclude

Update the brief and supporting files to reflect the accepted decisions and remaining uncertainty. Keep the same paths on acceptance unless the user or the established workflow explicitly calls for a move. Acceptance alone does not require an archive folder, a renamed file, or a Git commit.
