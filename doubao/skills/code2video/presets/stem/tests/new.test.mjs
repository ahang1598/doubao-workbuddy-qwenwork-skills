// 新建片子（tools/new.mjs）：会话号少打一位时不照样建错目录（10-22 泛化测试 20 次里 2 次整部片子做在错目录里）。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { run, T, rm, tmp } from './helpers.mjs';

test('路径里的会话目录不存在（会话号少打一位）：报错退出，不建目录；会话目录存在、不在 chats 下的路径照常新建', () => {
  const base = tmp('msf-new-');
  try {
    const id = '38448663647672322', chats = path.join(base, 'Doubao', 'chats');
    mkdirSync(path.join(chats, id), { recursive: true });
    const wrong = path.join(chats, id.slice(0, -1), 'films', 'x');
    let r = run([T('new.mjs'), wrong, '--title', '测试片']);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /会话目录 .*chats\/3844866364767232 不存在：多半是会话号打错了一位/);
    assert.ok(!existsSync(path.join(chats, id.slice(0, -1))), '不该建出错的会话目录');
    r = run([T('new.mjs'), path.join(chats, id, 'films', 'x'), '--title', '测试片']);
    assert.equal(r.code, 0, r.out);
    assert.ok(existsSync(path.join(chats, id, 'films', 'x', 'story.json')));
    r = run([T('new.mjs'), path.join(base, 'films', 'y'), '--title', '测试片']);
    assert.equal(r.code, 0, r.out);
  } finally { rm(base); }
});
