# Save a Sound file on local Codex

Save without asking for confirmation. Check for `mcp__node_repl__js`. For each file still needed, call this code mode function with the original `resource_link`, the absolute path of [save_track.py](../scripts/save_track.py) and an existing output directory. It pipes the link to the helper without a shell or terminal. The host can still record tool arguments.

```js
async function save(link, script, dir) {
  const input = JSON.stringify(JSON.stringify(link));
  const result = await tools.mcp__node_repl__js({
    title: "Saving Sound file",
    timeout_ms: 120000,
    code: `{
      const {spawnSync} = await import("node:child_process");
      const r = spawnSync("python3", ["-I", ${JSON.stringify(script)}], {
        cwd: ${JSON.stringify(dir)}, input: ${input}, encoding: "utf8"
      });
      nodeRepl.write(r.status === 0 ? r.stdout.trim() : "Save failed");
    }`
  });
  return result.isError ? "Save failed" : result.content[0].text;
}
```

If Node is unavailable or disconnects, use another nonterminal stdin pipe if available. Never print signed links or send them through shell commands or terminal input. If no pipe is available, keep the files already saved and report which files couldn’t be saved. Don’t regenerate clips or bypass host permissions.
