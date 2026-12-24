'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {spawnSync} = require('node:child_process');

// One WorkBuddy invocation supplies one UTF-8 JSON object. Some Windows pipes
// stay open after delivering it. Pass a closed input stream to the original hook.
function readEvent(input, limit) {
  return new Promise((resolve, reject) => {
    let raw = '';
    let size = 0;
    function finish(error, value) {
      input.pause();
      input.off('data', add);
      input.off('end', end);
      input.off('error', fail);
      input.destroy();
      if (error) reject(error);
      else resolve(value);
    }
    function fail(error) { finish(error); }
    function parse(last) {
      if (!last && !raw.trimEnd().endsWith('}')) return;
      let event;
      try { event = JSON.parse(raw); }
      catch (error) { if (last) fail(error); return; }
      if (!event || Array.isArray(event) || typeof event.hook_event_name !== 'string') {
        fail(new Error('invalid WorkBuddy event'));
      } else finish(null, {raw, event});
    }
    function end() { parse(true); }
    function add(chunk) {
      size += Buffer.byteLength(chunk);
      if (size > limit) return fail(new Error('WorkBuddy event exceeds hook limit'));
      raw += chunk;
      parse(false);
    }
    input.setEncoding('utf8');
    input.on('data', add).once('end', end).once('error', fail);
  });
}

function interpreter() {
  const windows = process.platform === 'win32';
  const explicit = process.env.CAIBIAN_PYTHON || process.env.WORKBUDDY_PYTHON;
  if (explicit && path.isAbsolute(explicit) && fs.statSync(explicit, {throwIfNoEntry:false})?.isFile()) return explicit;
  if (!windows) return 'python3';
  const host = path.resolve(path.dirname(process.execPath), '..', 'python', 'python.exe');
  if (fs.statSync(host, {throwIfNoEntry:false})?.isFile()) return host;
  if (process.env.LOCALAPPDATA) {
    const versions = path.join(process.env.LOCALAPPDATA, 'Programs', 'WorkBuddy', 'versions');
    if (fs.existsSync(versions)) {
      const entries = fs.readdirSync(versions, {withFileTypes:true}).filter(entry => entry.isDirectory());
      entries.sort((a,b) => b.name.localeCompare(a.name, 'en', {numeric:true}));
      for (const entry of entries) {
        const vendor = path.join(versions, entry.name, 'resources', 'vendor', 'python', 'python.exe');
        if (fs.statSync(vendor, {throwIfNoEntry:false})?.isFile()) return vendor;
      }
    }
  }
  return 'py.exe';
}

async function main() {
  const routes = require('./hook-programs.json');
  const [key, ...extra] = process.argv.slice(2);
  if (extra.length || !Object.hasOwn(routes, key)) throw new Error('unknown WorkBuddy hook');
  const route = routes[key];
  const {raw, event} = await readEvent(process.stdin, route.limit);
  const program = path.resolve(__dirname, '..', route.file);
  const python = program.endsWith('.py');
  const executable = python ? interpreter() : process.execPath;
  const args = python ? [...(executable === 'py.exe' ? ['-3'] : []), '-B'] : (route.nodeFlags || []);
  const child = spawnSync(executable, [...args, program, ...route.args], {
    input:raw, windowsHide:true, shell:false, maxBuffer:2*1024*1024,
    env:{...process.env, PYTHONUTF8:'1', PYTHONIOENCODING:'utf-8'}
  });
  if (child.error || child.signal || !Number.isInteger(child.status)) throw new Error('WorkBuddy hook could not complete');
  if (child.stderr?.length) process.stderr.write(child.stderr);
  if (child.status && event.hook_event_name === 'PreToolUse') throw new Error('WorkBuddy preflight did not complete');
  if (child.stdout?.length) process.stdout.write(child.stdout);
  process.exitCode = child.status;
}
if (require.main === module) main().catch(() => {
  process.stderr.write('本轮专家检查未完成。请保留当前材料并在原聊天重试。\n');
  process.exitCode = 2;
});
module.exports = {readEvent, interpreter};
