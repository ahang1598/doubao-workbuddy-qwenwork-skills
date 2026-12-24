// 回归：自带示例《玄奘西行》检查、全片质检都是 0 个问题（在临时副本里跑，不改 examples/）。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cpSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, ROOT, rm, tmp } from './helpers.mjs';

test('《玄奘西行》check、qa 都通过', { timeout: 300000 }, () => {
  const dir = path.join(tmp('msf-xz-'), 'xuanzang');
  cpSync(path.join(ROOT, 'examples/xuanzang'), dir, { recursive: true });
  try {
    const r = run([T('make.mjs'), dir, 'check', 'qa']);
    assert.equal(r.code, 0, r.out.slice(-2000));
    assert.match(readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8'), /共 \*\*0\*\* 个问题/);
  } finally { rm(path.dirname(dir)); }
});
