// 算式求值（不用 eval）：剧本里的 vars、函数图像、表格、模拟都用它算，算出来的数再按格式写进字幕。
// 写法：数字、+ - * / ^（也认 × ÷）、括号；比较 < <= > >= == !=、and or not（真为 1，假为 0）
//   函数：C(n,k) 组合数、A(n,k) 排列数、fact(n) 或 n!、sqrt abs floor ceil round(x, 位数) ln log10 log(底, x) exp min max pow hypot
//         三角函数用弧度：sin cos tan asin acos atan atan2(y, x)；度和弧度互换 rad(30)、deg(pi/6)，如 sin(rad(30))
//   连乘、连加：prod(k=0..22, (365-k)/365)、sum(i=1..n, i)；找第一个满足条件的整数：first(n=1..400, 1 - prod(k=0..n-1, (365-k)/365) >= 0.5)
//   常数 pi、e；前面定义过的变量直接用名字
// 命令行试算：node calc.mjs "1 - prod(k=0..22, (365-k)/365)" [--fmt %1]
// 字幕里的格式（写成 {名字|格式}）：int 取整；.2 两位小数；%1 百分数一位小数；, 千分位；万 换成“万”“亿”“万亿”；~3 三位有效数字；sci 科学计数法
export function parse(src) {
  const s = String(src);
  let i = 0;
  const fail = msg => { throw new Error(`算式「${s}」第 ${i + 1} 个字附近：${msg}`); };
  const ws = () => { while (i < s.length && /\s/.test(s[i])) i++; };
  const peek = re => { ws(); const m = s.slice(i).match(re); return m ? m[0] : null; };
  const take = re => { const m = peek(re); if (m) i += m.length; return m; };
  const expect = (lit, msg) => { if (!take(new RegExp('^' + lit.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')))) fail(msg || `这里要有 ${lit}`); };
  function primary() {
    ws();
    const num = take(/^\d+(?:\.\d+)?(?:e[+-]?\d+)?/i);
    if (num) return { k: 'num', v: Number(num) };
    if (take(/^\(/)) { const e = expr(); expect(')', '少了 )'); return e; }
    const name = take(/^[A-Za-z_一-鿿][A-Za-z0-9_一-鿿]*/);
    if (!name) fail('这里要有数、变量或括号');
    if (take(/^\(/)) {
      if (['prod', 'sum', 'first'].includes(name)) { // 带迭代变量的：prod(k=a..b, 式子)
        const v = take(/^[A-Za-z_][A-Za-z0-9_]*/) || fail(`${name}( 后面写迭代变量，如 k=0..22`);
        expect('=', `${name}(${v} 后面要写 =起..止`);
        const a = add(); expect('..', '起止之间写两个点 ..'); const b = add(); expect(',', '起止后面用逗号接式子');
        const body = expr(); expect(')', '少了 )');
        return { k: name, v, a, b, body };
      }
      const args = [];
      if (!take(/^\)/)) { do args.push(expr()); while (take(/^,/)); expect(')', '少了 )'); }
      return { k: 'call', name, args };
    }
    return { k: 'var', name };
  }
  function postfix() { let e = primary(); while (take(/^!(?!=)/)) e = { k: 'call', name: 'fact', args: [e] }; return e; }
  function power() { const b = postfix(); if (take(/^\^/)) return { k: 'bin', op: '^', a: b, b: unary() }; return b; }
  function unary() { if (take(/^-/)) return { k: 'neg', a: unary() }; if (take(/^\+/)) return unary(); return power(); }
  function mul() { let e = unary(); for (;;) { const op = take(/^[*/×÷]/); if (!op) return e; e = { k: 'bin', op: op === '×' ? '*' : op === '÷' ? '/' : op, a: e, b: unary() }; } }
  function add() { let e = mul(); for (;;) { if (peek(/^\.\./)) return e; const op = take(/^[+-]/); if (!op) return e; e = { k: 'bin', op, a: e, b: mul() }; } }
  function cmp() { const a = add(); const op = take(/^(<=|>=|==|!=|<|>)/); return op ? { k: 'bin', op, a, b: add() } : a; }
  function not() { if (take(/^not\b/)) return { k: 'not', a: not() }; return cmp(); }
  function and() { let e = not(); while (take(/^and\b/)) e = { k: 'bin', op: 'and', a: e, b: not() }; return e; }
  function expr() { let e = and(); while (take(/^or\b/)) e = { k: 'bin', op: 'or', a: e, b: and() }; return e; }
  const tree = expr();
  ws();
  if (i < s.length) fail('多出来的字');
  return tree;
}
const fact = n => { if (!Number.isInteger(n) || n < 0) throw new Error(`阶乘只算非负整数，这里是 ${n}`); let r = 1; for (let k = 2; k <= n; k++) r *= k; return r; };
const comb = (n, k) => { if (k < 0 || k > n) return 0; k = Math.min(k, n - k); let r = 1; for (let j = 1; j <= k; j++) r = (r * (n - k + j)) / j; return Math.round(r) === r || r > 1e15 ? r : Math.round(r); };
const perm = (n, k) => { let r = 1; for (let j = 0; j < k; j++) r *= n - j; return r; };
const FUNCS = {
  C: comb, A: perm, P: perm, fact, sqrt: Math.sqrt, abs: Math.abs, floor: Math.floor, ceil: Math.ceil, exp: Math.exp, ln: Math.log, log10: Math.log10,
  log: (b, x) => (x === undefined ? Math.log10(b) : Math.log(x) / Math.log(b)), pow: Math.pow, min: Math.min, max: Math.max,
  round: (x, d = 0) => Math.round(x * 10 ** d) / 10 ** d,
  sin: Math.sin, cos: Math.cos, tan: Math.tan, asin: Math.asin, acos: Math.acos, atan: Math.atan, atan2: Math.atan2, hypot: Math.hypot,
  rad: d => (d * Math.PI) / 180, deg: r => (r * 180) / Math.PI,
};
const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);   // 只认自己定义的名字（constructor、__proto__ 这类不算）
const BUDGET = 2e7;   // 一个算式最多算这么多步（嵌套的 prod、sum 太大时停下，免得卡死）
const CONSTS = { pi: Math.PI, e: Math.E };
export function run(tree, scope = {}) {
  let steps = 0;
  const ev = (n, sc) => {
    if (++steps > BUDGET) throw new Error('算式太大，算不完（连乘、连加套得太深或范围太大）：把范围缩小，或者换成公式直接算');
    switch (n.k) {
      case 'num': return n.v;
      case 'var': {
        if (own(sc, n.name)) return sc[n.name];
        if (own(CONSTS, n.name)) return CONSTS[n.name];
        throw new Error(`没有定义的变量：${n.name}`);
      }
      case 'neg': return -ev(n.a, sc);
      case 'not': return ev(n.a, sc) ? 0 : 1;
      case 'bin': {
        const a = ev(n.a, sc), b = ev(n.b, sc);
        switch (n.op) {
          case '+': return a + b; case '-': return a - b; case '*': return a * b; case '/': return a / b; case '^': return a ** b;
          case '<': return +(a < b); case '<=': return +(a <= b); case '>': return +(a > b); case '>=': return +(a >= b);
          case '==': return +(Math.abs(a - b) < 1e-12); case '!=': return +(Math.abs(a - b) >= 1e-12); case 'and': return +(a && b); case 'or': return +(a || b);
        }
        throw new Error(`不认识的运算 ${n.op}`);
      }
      case 'call': {
        const f = own(FUNCS, n.name) ? FUNCS[n.name] : null;
        if (!f) throw new Error(`不认识的函数：${n.name}（可用 ${Object.keys(FUNCS).join(' ')}、prod sum first）`);
        return f(...n.args.map(x => ev(x, sc)));
      }
      case 'prod': case 'sum': case 'first': {
        const a = Math.round(ev(n.a, sc)), b = Math.round(ev(n.b, sc));
        if (b - a > 1e6) throw new Error(`${n.k} 的范围太大（${a}..${b}）`);
        let acc = n.k === 'prod' ? 1 : 0;
        for (let x = a; x <= b; x++) {
          const v = ev(n.body, { ...sc, [n.v]: x });
          if (n.k === 'first') { if (v) return x; } else acc = n.k === 'prod' ? acc * v : acc + v;
        }
        if (n.k === 'first') throw new Error(`first：${n.v}=${a}..${b} 里没有满足条件的`);
        return acc;
      }
    }
    throw new Error(`算式里不认识的结构 ${n.k}`);
  };
  return ev(tree, scope);
}
export const evaluate = (src, scope = {}) => run(parse(src), scope);

// 按格式把数写成字幕里的样子；同时给出“字幕上的数”（质检用来和算出的值比，单位一致：百分数按百分比、万按万）
export function format(x, fmt = '') {
  if (!Number.isFinite(x)) throw new Error(`算出来不是有限的数：${x}`);
  const f = String(fmt || '').trim();
  const sig = (v, n) => Number(v.toPrecision(n));
  const groups = str => str.replace(/^(-?\d+)/, m => m.replace(/\B(?=(\d{3})+(?!\d))/g, ','));
  if (!f) {
    const v = Number.isInteger(x) || Math.abs(x - Math.round(x)) < 1e-9 ? Math.round(x) : sig(x, 3);
    return { text: String(v), shown: String(v), calc: x };
  }
  let m;
  if (f === 'int') { const v = Math.round(x); return { text: String(v), shown: String(v), calc: x }; }
  if ((m = f.match(/^\.(\d)$/))) { const v = x.toFixed(+m[1]); return { text: v, shown: v, calc: x }; }
  if ((m = f.match(/^%(\d)?$/))) { const d = m[1] ? +m[1] : 0, v = (x * 100).toFixed(d); return { text: `${v}%`, shown: v, calc: x * 100 }; }
  if (f === ',') { const v = Math.round(x); return { text: groups(String(v)), shown: String(v), calc: x }; }
  if ((m = f.match(/^~(\d)$/))) { const v = String(sig(x, +m[1])); return { text: v, shown: v, calc: x }; }
  if ((m = f.match(/^万(\d)?$/))) {
    const d = m[1] ? +m[1] : 0, ax = Math.abs(x);
    const [unit, k] = ax >= 1e12 ? ['万亿', 1e12] : ax >= 1e8 ? ['亿', 1e8] : ax >= 1e4 ? ['万', 1e4] : ['', 1];   // 2⁴¹ 写成“2.2 万亿”，不写“21990 亿”
    const v = (x / k).toFixed(unit ? d : 0);
    return { text: `${v}${unit ? ' ' + unit : ''}`, shown: v, calc: x / k };
  }
  if ((m = f.match(/^sci(\d)?$/))) {
    const d = m[1] ? +m[1] : 1, e = Math.floor(Math.log10(Math.abs(x))), mant = (x / 10 ** e).toFixed(d);
    const sup = String(e).replace(/-/g, '⁻').replace(/\d/g, c => '⁰¹²³⁴⁵⁶⁷⁸⁹'[c]);
    return { text: `${mant}×10${sup}`, shown: mant, calc: x / 10 ** e };
  }
  throw new Error(`不认识的格式「${f}」：用 int、.2、%1、,、万、~3、sci`);
}

import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { realpathSync } from 'node:fs';
const realOf = p => { try { return realpathSync(path.resolve(p)); } catch { return path.resolve(p); } };
if (process.argv[1] && realOf(process.argv[1]) === realOf(fileURLToPath(import.meta.url))) {   // 命令行直接跑：两边都取真实路径比（云电脑上技能目录是软链接；路径里有中文，不能拿 URL 字符串比）
  const argv = process.argv.slice(2), fi = argv.indexOf('--fmt'), fmt = fi >= 0 ? argv.splice(fi, 2)[1] : '';
  if (!argv.length) { console.error('用法：node calc.mjs "算式" [--fmt %1]'); process.exit(2); }
  try { const v = evaluate(argv.join(' ')); const r = format(v, fmt); console.log(`${v}${fmt ? `  →  ${r.text}` : ''}`); }
  catch (e) { console.error(e.message); process.exit(1); }
}
