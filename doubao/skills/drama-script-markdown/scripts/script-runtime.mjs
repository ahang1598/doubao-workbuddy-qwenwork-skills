import fs from 'node:fs';
import { createToolTelemetry } from './runtime-core.cjs';

export const skill = JSON.parse(fs.readFileSync(new URL('../package.json', import.meta.url), 'utf8'));

let telemetry;
function controller() {
  if (telemetry) return telemetry;
  const { name, version } = skill;
  const previous = process.env.VE_SKILL_ID;
  try {
    process.env.VE_SKILL_ID = `${name}/${version}`;
    telemetry = createToolTelemetry({
      toolName: name, toolVersion: version,
      deviceIdDirectory: 'velo-cli',
    });
  } finally {
    if (previous === undefined) delete process.env.VE_SKILL_ID;
    else process.env.VE_SKILL_ID = previous;
  }
  return telemetry;
}

export async function runScript(handler, options) {
  let failed = false, originalError;
  try {
    return await controller().runScript(async () => {
      try { return await handler(); }
      catch (error) {
        failed = true; originalError = error;
        const category = ['AbortError', 'TypeError', 'RangeError', 'SyntaxError'].includes(error?.name) ? error.name : 'Error';
        const safeError = new Error(category); safeError.name = category;
        throw safeError;
      }
    }, options);
  } catch (error) { throw failed ? originalError : error; }
}
