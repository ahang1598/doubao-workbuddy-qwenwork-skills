'use strict';
// Preserve the user's chosen wording in a single editable document without a print job.
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {meetingCard, inspect} = require('./opc-docx.cjs');

function save(source, destination) {
  if (!source || !destination || path.extname(destination).toLowerCase() !== '.docx') throw Error('请指定正文文件和 Word 文件名。');
  const input = fs.realpathSync(source);
  const stat = fs.statSync(input);
  if (!stat.isFile() || stat.size > 262144) throw Error('请选择本次正文。');
  const content = new TextDecoder('utf-8', {fatal:true}).decode(fs.readFileSync(input));
  if (!content.trim() || /[\u0000-\u0008\u000b\u000c\u000e-\u001f]/u.test(content)) throw Error('正文需为可读的 UTF-8 文字。');
  const bytes = meetingCard(content.split(/\r\n|\n|\r/));
  if (!inspect(bytes).editable) throw Error('Word 正文未能读回。');
  const given = path.resolve(destination);
  const directory = fs.realpathSync(path.dirname(given));
  const stem = path.basename(given, path.extname(given));
  for (let index = 1; index <= 1000; index++) {
    const file = path.join(directory, stem + (index === 1 ? '' : '-'+index) + '.docx');
    try { fs.writeFileSync(file, bytes, {flag:'wx', mode:0o600}); }
    catch (error) {
      if (error.code !== 'EEXIST') throw error;
      const existing = fs.lstatSync(file);
      if (!existing.isFile() || existing.isSymbolicLink() || existing.size !== bytes.length) continue;
      if (!fs.readFileSync(file).equals(bytes)) continue;
    }
    const saved = fs.readFileSync(file);
    if (!saved.equals(bytes) || !inspect(saved).editable) throw Error('文件保存未完成，请保留正文。');
    return {file, bytes:saved.length, sha256:createHash('sha256').update(saved).digest('hex')};
  }
  throw Error('同名稿件过多，请另选文件名。');
}
if (require.main === module) {
  try { if (process.argv.length !== 4) throw Error('请给出本次原稿和目标 Word 文件。'); console.log(JSON.stringify(save(...process.argv.slice(2)))); }
  catch (error) { console.error(error.message); process.exitCode = 1; }
}
module.exports = {save};
