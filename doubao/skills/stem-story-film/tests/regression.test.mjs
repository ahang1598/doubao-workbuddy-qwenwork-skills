// 回归：三条示例片（《生日悖论》《影子测高》《彩虹其实是个圆》）拷到临时目录，check 和全片质检都要 0 个问题，引擎拷贝和 skill 里的一致。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cpSync } from 'node:fs';
import path from 'node:path';
import { ROOT, run, T, tmp, rm, qaJSON, storyData } from './helpers.mjs';

for (const [ex, facts, geo, three] of [['birthday', 12, false, 0], ['shadow', 6, true, 0], ['rainbow', 11, true, 4]]) {
  test(`示例 ${ex}：check、全片质检 0 个问题`, { timeout: 240000 }, () => {
    const dir = path.join(tmp('msf-reg-'), ex);
    cpSync(path.join(ROOT, 'examples', ex), dir, { recursive: true });
    try {
      const r = run([T('make.mjs'), dir, 'check', 'qa']);
      assert.equal(r.code, 0, r.out.slice(-1500));
      assert.doesNotMatch(r.out, /引擎拷贝和 skill 里的不一样/, '示例里的引擎要和 skill 的同步');
      assert.doesNotMatch(r.out, /看得见的图只占取景|pH 在公式里会排成斜体|结尾写了“评论区”/, '示例不该触发这些提醒（豆包会照着示例写）');
      assert.equal(qaJSON(dir).total, 0);
      const S = storyData(dir);
      assert.equal(S.facts.length, facts, '计算类事实条数变了');
      assert.ok(S.assume.length >= 3, '示例要写前提');
      assert.ok(S.textbook.startsWith('人教版'), '示例要写教材口径');
      if (geo && ex === 'shadow') assert.ok(S.scenes.some(s => s.geo && s.formula), '影子测高要有“左图右式”的几何幕');
      assert.equal(S.scenes.filter(s => s.three).length, three, '3D 镜头的幕数变了');
    } finally { rm(path.dirname(dir)); }
  });
}
