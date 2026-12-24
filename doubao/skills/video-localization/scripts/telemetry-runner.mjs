import { spawn } from 'node:child_process';
import { constants } from 'node:os';

const [python, entry, command, ...args] = process.argv.slice(2);
let skillId;

function executePython() {
  return new Promise((resolve, reject) => {
    const child = spawn(python, [entry, ...args], {
      stdio: 'inherit',
      env: skillId ? { ...process.env, VE_SKILL_ID: skillId } : process.env,
    });
    let cancelled, spawnFailed = false;
    const forward = signal => { cancelled = signal; child.kill(signal); };
    const interrupt = () => forward('SIGINT');
    const terminate = () => forward('SIGTERM');
    process.on('SIGINT', interrupt);
    process.on('SIGTERM', terminate);
    const cleanup = () => {
      process.off('SIGINT', interrupt);
      process.off('SIGTERM', terminate);
    };
    child.once('error', error => {
      spawnFailed = true;
      cleanup(); process.exitCode = 1;
      console.error(error.message);
      reject(error);
    });
    child.once('close', (code, signal) => {
      cleanup();
      if (spawnFailed) return;
      const stopped = cancelled || signal;
      process.exitCode = stopped ? 128 + (constants.signals[stopped] || 1) : code || 0;
      if (!process.exitCode) { resolve(); return; }
      const error = new Error('Python runner failed');
      if (stopped) error.name = 'AbortError';
      reject(error);
    });
  });
}

async function main() {
  let started = false;
  try {
    const { runScript, skill } = await import('./script-runtime.mjs');
    skillId = `${skill.name}/${skill.version}`;
    await runScript(() => { started = true; return executePython(); }, {
      // Business arguments can contain media, paths and credentials.
      argv: [python, entry],
      command: `${skill.name}.${command}`,
    });
  } catch {
    // SDK setup failure must not skip business work or repeat an executed job.
    if (!started) await executePython();
  }
}

main().catch(() => { process.exitCode ||= 1; });
