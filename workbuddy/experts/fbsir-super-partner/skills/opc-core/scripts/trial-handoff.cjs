'use strict';
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const {interpreter} = require('../../../scripts/hook-host.cjs');

const executable = interpreter();
const flags = executable === 'py.exe' ? ['-3'] : [];
const result = spawnSync(executable, [...flags, '-B', '-X', 'utf8', path.join(__dirname, 'trial_handoff.py'), ...process.argv.slice(2)],
  {stdio: 'inherit', shell: false, windowsHide: true});
if (result.error) process.stderr.write('本次未能启动 WorkBuddy 的文件处理程序。\n');
process.exitCode = Number.isInteger(result.status) ? result.status : 1;
