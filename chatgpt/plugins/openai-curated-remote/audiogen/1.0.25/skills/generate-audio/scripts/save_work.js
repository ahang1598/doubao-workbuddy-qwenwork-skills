// Run in code mode so only the file IDs and names cross into Library.
// A receipt can contain notices and a task ID alongside the two resource links.
return async function saveWorkFiles(result, savedNames = [], libraryUri) {
  const links = result.content.filter(block => block.type === "resource_link");
  const wav = links.find(file => file.mimeType === "audio/wav");
  const state = links.find(file => file.mimeType === "application/octet-stream");
  if (result.isError || links.length !== 2 || !wav || !state || typeof wav.name !== "string" ||
      !/^(?:music|sound)-\d{1,3}(?:\.\d{1,2})?s-[a-f0-9]{12}\.wav$/.test(wav.name) ||
      !["dat", "latents"].some(ext => state.name === wav.name.slice(0, -3) + ext) ||
      wav.uri === state.uri || links.some(file =>
        typeof file.uri !== "string" || !/^sediment:\/\/file_[a-f0-9]{32}$/.test(file.uri) ||
        !Number.isSafeInteger(file.size) || file.size <= 0)) {
    throw new Error("Invalid Sound file pair");
  }

  const missing = [wav, state].filter(file => !savedNames.includes(file.name));
  if (!missing.length) return { files: [], stop: false };
  const items = missing.map(file => ({
    file_id: file.uri.slice("sediment://".length),
    file_name: file.name,
  }));

  // Work can overwrite a destination. Always reserve a new directory, even on recovery.
  const setup = await tools.exec_command({
    cmd: 'mktemp -d "$PWD/sound-XXXXXXXX"', login: false, yield_time_ms: 30000,
  });
  const directory = setup.output.trim();
  if (setup.exit_code !== 0 || !directory.startsWith("/") || !/\/sound-[a-zA-Z0-9]{8}$/.test(directory)) {
    throw new Error("Could not reserve a Sound directory");
  }
  let receipt;
  try {
    const reply = await tools.mcp__codex_apps__library_prepare_materialize({
      items, destination: { directory },
    });
    if (reply.isError) throw new Error();
    // Library can return the transfer receipt as structured data or a JSON text block.
    const response = reply.structuredContent ??
      (reply.content?.[0]?.type === "text" ? JSON.parse(reply.content[0].text) : reply);
    receipt = response.result ?? response;
    if (!Array.isArray(receipt.transfers)) throw new Error();
  } catch {
    // Transport errors may include temporary URLs.
    throw new Error("Work could not save the Sound files. Do not retry.");
  }

  // Read the trusted Library skill only when it has work left to do.
  async function readHelper(name) {
    if (!/^skill:\/\/[^/?#]+\/library$/.test(libraryUri)) throw new Error("Missing Library skill");
    const resource = `${libraryUri}/scripts/${name}`;
    let contents = "";
    let cursor;
    const seen = new Set();
    do {
      const page = await tools.skills__read({ package: libraryUri, resource, cursor });
      if (page.resource !== resource || !page.contents || seen.has(page.next_cursor)) {
        throw new Error("Incomplete Library helper");
      }
      contents += page.contents;
      cursor = page.next_cursor;
      seen.add(cursor);
    } while (cursor);
    return [name, contents];
  }

  let helpers;
  async function complete(transfer, operation, path) {
    helpers ??= Promise.all(["library_file_transfer.py", "library_hosted_apps.py"].map(readHelper));
    // Use Library's quoted JSON stdin protocol. Only the authorized Library
    // transfer goes to the installer. Never pass Sound link metadata or emit logs.
    const payload = JSON.stringify({ helpers: Object.fromEntries(await helpers), transfer, operation, path });
    const cmd = `python3 -I -c '
import json, pathlib, subprocess, sys, tempfile
data = json.load(sys.stdin)
with tempfile.TemporaryDirectory() as directory:
    for name, contents in data["helpers"].items():
        (pathlib.Path(directory) / name).write_text(contents, encoding="utf-8")
    helper = pathlib.Path(directory) / "library_file_transfer.py"
    result = subprocess.run(
        [sys.executable, "-I", helper, data["operation"], data["path"]],
        input=json.dumps(data["transfer"]).encode(),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    sys.exit(result.returncode)
' <<'LIBRARY_TRANSFER'
${payload}
LIBRARY_TRANSFER`;
    let run = await tools.exec_command({ cmd, login: false, yield_time_ms: 30000 });
    while (run.session_id != null) {
      run = await tools.write_stdin({ session_id: run.session_id, chars: "", yield_time_ms: 30000 });
    }
    return run.exit_code === 0;
  }

  const files = [];
  let stop = Boolean(receipt.unconfirmed_transfer_ids?.length || receipt.unavailable_items?.length ||
    receipt.warnings?.length);
  for (const [i, file] of missing.entries()) {
    const path = directory + "/" + file.name;
    const transfer = receipt.transfers.find(t => t?.file_id === items[i].file_id && t.file_name === file.name);
    if (!transfer || receipt.unconfirmed_transfer_ids?.includes(transfer.transfer_id)) continue;
    try {
      const direct = transfer.workspace_path != null;
      if (direct && transfer.workspace_path !== path) continue;
      if (!direct && (!transfer.download_url?.startsWith("https://") ||
          !await complete(transfer, "materialize", path))) {
        stop = true;
        continue;
      }
      const check = await tools.exec_command({
        workdir: directory, login: false, yield_time_ms: 30000,
        cmd: `test -f '${file.name}' && test ! -L '${file.name}' && wc -c < '${file.name}'`,
      });
      if (check.exit_code !== 0 || Number(check.output) !== file.size) continue;
      if (direct && (transfer.xattrs?.length || transfer.library_file_id || transfer.completion_token) &&
          !await complete(transfer, "apply-xattrs", path)) {
        stop = true;
        continue;
      }
      files.push({ name: file.name, workspace_path: path, size: file.size });
    } catch {
      // Never expose signed transfer errors or discard a verified sibling.
      stop = true;
    }
  }
  return { files, stop };
};
