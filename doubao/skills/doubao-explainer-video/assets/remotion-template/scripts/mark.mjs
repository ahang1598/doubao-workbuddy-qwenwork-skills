import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

// Labels and timestamps only: no prompts, signed URLs, credentials or CLI values.
export function markEvent(root, event, runId = undefined) {
  if (typeof event !== 'string' || !/^[a-z][a-z0-9-]{0,63}$/.test(event)) throw new Error('INVALID_TIMING_EVENT: Use a short lowercase event label.');
  const directory = path.join(root, 'diagnostics');
  fs.mkdirSync(directory, {recursive: true});
  const record = {event, at: new Date().toISOString(), ...(runId ? {runId} : {})};
  fs.appendFileSync(path.join(directory, 'workflow.jsonl'), JSON.stringify(record) + '\n');
  return record;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    if (process.argv.length !== 3) throw new Error('Usage: npm run mark -- start|voice-start|voice-ready|visual-ready|delivery-ready');
    console.log(JSON.stringify(markEvent(fileURLToPath(new URL('../', import.meta.url)), process.argv[2])));
  } catch (error) {console.error(error.message); process.exitCode = 1;}
}
