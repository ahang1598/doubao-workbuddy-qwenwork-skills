#!/usr/bin/env node
/*
 * render.js — customer-account-diagnosis 技能的统一 HTML 生成器
 *
 * 用法：
 *   node render.js <模板.html> <data.js> <输出.html>
 *
 * 约定：
 *   1. data.js 必须以 `module.exports = { ... };` 结尾（对象字面量，允许 new Date() 等 JS 表达式，
 *      例如大盘模板的 today: new Date(2026, 7, 20)）。
 *   2. 本脚本把 data.js 的 exports 主体整体替换模板中的 const DATA = {...} 块，
 *      模板的样式、布局、交互脚本原样保留 —— 从机制上保证所有报告共用同一套"壳"。
 *   3. 模板内置 TEMPLATE_VERSION 与完整性自检：渲染后若关键区块缺失，页面顶部会显示警告横幅。
 *
 * 退出码：0=成功；1=参数/格式错误。
 */
const fs = require('fs');
const path = require('path');

function fail(msg) { console.error('[render.js] 错误：' + msg); process.exit(1); }

const [tplPath, dataJsPath, outPath] = process.argv.slice(2);
if (!tplPath || !dataJsPath || !outPath) {
  fail('用法：node render.js <模板.html> <data.js> <输出.html>');
}

if (!fs.existsSync(tplPath)) fail('模板文件不存在：' + tplPath);
if (!fs.existsSync(dataJsPath)) fail('数据文件不存在：' + dataJsPath);

const tplSrc = fs.readFileSync(tplPath, 'utf8');
const dataSrc = fs.readFileSync(dataJsPath, 'utf8');

const m = dataSrc.match(/module\.exports\s*=\s*(\{[\s\S]*\})\s*;?\s*$/);
if (!m) fail('data.js 必须以 module.exports = { ... }; 结尾');
const payload = m[1];

// 语法预检（new Date 等表达式可执行，仅校验不落盘）
try { new Function('const DATA = ' + payload + ';'); }
catch (e) { fail('data.js 语法错误：' + e.message); }

const outSrc = tplSrc.replace(/const DATA = \{[\s\S]*?\n\};/, 'const DATA = ' + payload + ';');
if (!outSrc.includes('const DATA = {')) fail('模板中未找到 const DATA 块，替换失败');
if (!outSrc.includes(payload.slice(0, 40))) fail('DATA 替换结果校验失败');

fs.writeFileSync(outPath, outSrc);
console.log('[render.js] OK -> ' + path.resolve(outPath) + '（' + outSrc.length + ' 字节）');
