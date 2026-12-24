// 算式求值器（tools/calc.mjs）：不用 eval，只认列出来的写法；格式（万、%、sci、~3……）给出的“写在画面上的数”和质检核对用的数要一致。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { evaluate, format } from '../tools/calc.mjs';
import { symlinkSync } from 'node:fs';
import path from 'node:path';
import { run, T, tmp, rm, ROOT } from './helpers.mjs';

const near = (a, b, eps = 1e-9) => assert.ok(Math.abs(a - b) <= eps * Math.max(1, Math.abs(b)), `${a} ≠ ${b}`);

test('四则运算、乘方、阶乘、组合数、排列数', () => {
  assert.equal(evaluate('1 + 2 * 3'), 7);
  assert.equal(evaluate('(1 + 2) * 3'), 9);
  assert.equal(evaluate('2^3^2'), 512, '乘方从右往左算');
  assert.equal(evaluate('-2^2'), -4, '负号在乘方外面');
  assert.equal(evaluate('12 ÷ 4 × 3'), 9, '认 × ÷');
  assert.equal(evaluate('5!'), 120);
  assert.equal(evaluate('C(23, 2)'), 253);
  assert.equal(evaluate('A(5, 2)'), 20);
  assert.equal(evaluate('C(5, 7)'), 0);
  assert.equal(evaluate('0.1e-3 * 2^42') > 4.39e8, true);
});

test('连乘、连加、first：生日悖论的几个数', () => {
  near(evaluate('1 - prod(k=0..22, (365-k)/365)'), 0.5072972343239854);
  assert.equal(evaluate('first(n=1..400, 1 - prod(k=0..n-1, (365-k)/365) >= 0.5)'), 23);
  assert.equal(evaluate('first(n=1..2000, 1 - (364/365)^n >= 0.5)'), 253);
  assert.equal(evaluate('sum(i=1..100, i)'), 5050);
  assert.equal(evaluate('x * 2', { x: 21 }), 42, '前面定义过的变量');
});

test('函数：根号、对数、三角函数（弧度，rad/deg 换算）', () => {
  assert.equal(evaluate('sqrt(2 * 9.8 * 10)'), Math.sqrt(196));
  near(evaluate('log(2, 8)'), 3);
  near(evaluate('log10(1000)'), 3);
  near(evaluate('ln(e)'), 1);
  near(evaluate('sin(rad(30))'), 0.5);
  near(evaluate('deg(atan2(1, 1))'), 45);
  near(evaluate('cos(pi)'), -1);
  assert.equal(evaluate('hypot(3, 4)'), 5);
  assert.equal(evaluate('round(3.14159, 2)'), 3.14);
  assert.equal(evaluate('max(2, 7, 5)'), 7);
});

test('写错、越界、恶意的算式都报中文错误，不执行代码', () => {
  const bad = [
    ['y + 1', /没有定义的变量：y/], ['foo(1)', /不认识的函数：foo/], ['first(n=1..10, n > 100)', /没有满足条件的/], ['(1 + 2', /少了 \)/],
    ['1 +', /这里要有数/], ['constructor', /没有定义的变量/], ['__proto__', /没有定义的变量/], ['toString(1)', /不认识的函数/],
    ['process.exit(1)', /多出来的字|没有定义/], ['require("fs")', /不认识的函数|这里要有数/], ['prod(k=1..1000000, sum(j=1..1000000, 1))', /算式太大/],
    ['sum(k=0..2000000, k)', /范围太大/], ['3!.5', /多出来的字/], ['(-1)!', /阶乘只算非负整数/],
  ];
  for (const [src, why] of bad) assert.throws(() => evaluate(src), why, src);
});

test('格式：画面上的字和质检核对用的数一致', () => {
  const f = (v, fm) => { const r = format(v, fm); return [r.text, r.shown, r.calc]; };
  assert.deepEqual(f(0.5072972, ''), ['0.507', '0.507', 0.5072972]);
  assert.deepEqual(f(253, ''), ['253', '253', 253]);
  assert.deepEqual(f(0.5072972, '%1'), ['50.7%', '50.7', 50.72972]);
  assert.deepEqual(f(0.9703, '%0'), ['97%', '97', 97.03]);
  assert.deepEqual(f(2.678, '.2'), ['2.68', '2.68', 2.678]);
  assert.deepEqual(f(2.5, 'int'), ['3', '3', 2.5]);
  assert.deepEqual(f(439804651.1, ','), ['439,804,651', '439804651', 439804651.1]);
  assert.deepEqual(f(439804651.1, '万'), ['4 亿', '4', 4.398046511]);
  assert.deepEqual(f(439804651.1, '万1'), ['4.4 亿', '4.4', 4.398046511]);
  assert.deepEqual(f(38440, '万1'), ['3.8 万', '3.8', 3.844]);
  assert.deepEqual(f(950, '万'), ['950', '950', 950]);
  assert.deepEqual(f(2199023255552, '万1'), ['2.2 万亿', '2.2', 2.199023255552], '1 万亿以上写“万亿”（对折 2⁴¹ 倍）');
  assert.deepEqual(f(439804651.1, '~3'), ['440000000', '440000000', 439804651.1]);
  const sci = format(439804651.1, 'sci');
  assert.equal(sci.text, '4.4×10⁸');
  assert.equal(sci.shown, '4.4');
  near(sci.calc, 4.398046511);
  assert.equal(format(0.000123, 'sci2').text, '1.23×10⁻⁴');
  assert.throws(() => format(1, '%%'), /不认识的格式/);
  assert.throws(() => format(Infinity, ''), /不是有限的数/);
});

test('命令行试算', () => {
  const r = run([T('calc.mjs'), '1 - prod(k=0..22, (365-k)/365)', '--fmt', '%1']);
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /→\s+50\.7%/);
  const e = run([T('calc.mjs'), 'nope + 1']);
  assert.equal(e.code, 1);
  assert.match(e.out, /没有定义的变量/);
});

test('技能目录是软链接时（豆包工作的云电脑就是这样），命令行试算照样有输出', () => {
  const dir = tmp('msf-link-'), link = path.join(dir, 'skill');
  try {
    symlinkSync(ROOT, link);
    const r = run([path.join(link, 'tools', 'calc.mjs'), 'pi/4', '--fmt', '.3']);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /0\.785/, `软链接路径下 calc.mjs 没有输出：${JSON.stringify(r.out)}`);
    const h = run([path.join(link, 'tools', 'hans.mjs'), '割之彌細']);
    assert.match(h.out, /割之弥细/, `软链接路径下 hans.mjs 没有输出：${JSON.stringify(h.out)}`);
  } finally { rm(dir); }
});
