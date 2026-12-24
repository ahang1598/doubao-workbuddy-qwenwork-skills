// 读用户给的素材：把 $F/materials/ 里的 PPT、Word 教案、Excel 分镜表、图片整理成 $F/materials.md，图片拷到 $F/assets/materials/。
//   node ingest.mjs <片子目录>
// .pptx：每页的文字（按段）、备注、这一页用到的图片；.docx：标题、段落、表格、图片；.xlsx：每张表逐行；图片：尺寸。
// .pdf 不在这里拆：用 Read 直接读（教学设计、任务单常是 PDF）。只读 materials/ 里的文件，不联网，不改原文件。
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync, copyFileSync, statSync, rmSync, mkdtempSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import path from 'node:path';

const F = path.resolve(process.argv[2] || '.'), M = path.join(F, 'materials'), OUT = path.join(F, 'assets/materials');
if (!existsSync(M)) { console.error('没有 materials/：把用户给的 PPT、教案、图片放进 ' + M); process.exit(2); }
mkdirSync(OUT, { recursive: true });
const unzip = (file) => {
  const d = mkdtempSync(path.join(tmpdir(), 'c2v-ingest-'));
  let r = spawnSync('unzip', ['-o', '-q', file, '-d', d]);
  if (r.status !== 0) r = spawnSync('python3', ['-c', 'import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])', file, d]);
  if (r.status !== 0) throw new Error('解压失败：' + file);
  return d;
};
const dec = s => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, '&');
const texts = (xml, tag) => [...xml.matchAll(new RegExp(`<${tag}[^>]*>([^<]*)</${tag}>`, 'g'))].map(m => dec(m[1]));
const paras = (xml, p, t) => [...xml.matchAll(new RegExp(`<${p}[ >][\\s\\S]*?</${p}>`, 'g'))].map(m => texts(m[0], t).join('')).filter(s => s.trim());
const safe = s => s.replace(/[^\w一-龥.-]+/g, '_').slice(0, 40);
const md = [`# 素材整理（${new Date().toLocaleString('zh-CN')}）`, '', '工具从 materials/ 里读出的内容。图片已拷到 assets/materials/，在 film.json 里用 `{ "shot": "card", "type": "image", "src": "assets/materials/…" }` 上画面，或在 scene.js 里 `KIT.shots.img(…)` 用（全片 `images` 里登记）。PDF 用 Read 直接读。', ''];

for (const name of readdirSync(M).sort()) {
  const file = path.join(M, name), ext = path.extname(name).toLowerCase(), base = safe(path.basename(name, ext));
  if (statSync(file).isDirectory()) continue;
  try {
    if (ext === '.pptx') {
      const d = unzip(file), sd = path.join(d, 'ppt/slides');
      const slides = existsSync(sd) ? readdirSync(sd).filter(f => /^slide\d+\.xml$/.test(f)).sort((a, b) => parseInt(a.match(/\d+/)) - parseInt(b.match(/\d+/))) : [];
      md.push(`## ${name}（PPT，${slides.length} 页）`, '');
      slides.forEach((f, k) => {
        const n = parseInt(f.match(/\d+/)), xml = readFileSync(path.join(sd, f), 'utf8'), ps = paras(xml, 'a:p', 'a:t');
        const notesF = path.join(d, `ppt/notesSlides/notesSlide${n}.xml`), notes = existsSync(notesF) ? paras(readFileSync(notesF, 'utf8'), 'a:p', 'a:t').filter(s => !/^\d+$/.test(s.trim())) : [];
        const relF = path.join(sd, `_rels/${f}.rels`), imgs = [];
        if (existsSync(relF)) for (const m of readFileSync(relF, 'utf8').matchAll(/Target="\.\.\/media\/([^"]+)"/g)) {
          const src = path.join(d, 'ppt/media', m[1]); if (!existsSync(src) || !/\.(png|jpe?g|gif|webp)$/i.test(m[1])) continue;
          const to = `${base}_p${n}_${imgs.length + 1}${path.extname(m[1]).toLowerCase()}`; copyFileSync(src, path.join(OUT, to)); imgs.push(`assets/materials/${to}`);
        }
        md.push(`### 第 ${k + 1} 页`, ...ps.map((p, i) => (i === 0 ? `**${p.trim()}**` : `- ${p.trim()}`)));
        if (notes.length) md.push('', '备注：' + notes.join(' / '));
        if (imgs.length) md.push('', '图片：' + imgs.join('、'));
        md.push('');
      });
      rmSync(d, { recursive: true, force: true });
    } else if (ext === '.docx') {
      const d = unzip(file), xml = readFileSync(path.join(d, 'word/document.xml'), 'utf8');
      md.push(`## ${name}（Word）`, '');
      const body = xml.replace(/<w:tbl>[\s\S]*?<\/w:tbl>/g, t => '\u0000TABLE' + Buffer.from(t).toString('base64') + '\u0000');
      for (const chunk of body.split('\u0000')) {
        if (chunk.startsWith('TABLE')) {
          const t = Buffer.from(chunk.slice(5), 'base64').toString();
          for (const row of t.match(/<w:tr[ >][\s\S]*?<\/w:tr>/g) || []) md.push('| ' + (row.match(/<w:tc[ >][\s\S]*?<\/w:tc>/g) || []).map(c => paras(c, 'w:p', 'w:t').join(' ').replace(/\|/g, '/')).join(' | ') + ' |');
          md.push('');
          continue;
        }
        for (const p of chunk.match(/<w:p[ >][\s\S]*?<\/w:p>/g) || []) {
          const s = texts(p, 'w:t').join('').trim(); if (!s) continue;
          const h = (p.match(/<w:pStyle w:val="([^"]+)"/) || [])[1] || '';
          md.push(/^(Heading|标题|[1-3]$)/i.test(h) ? `### ${s}` : s);
        }
      }
      const media = path.join(d, 'word/media'); let k = 0;
      if (existsSync(media)) { const got = []; for (const m of readdirSync(media)) { if (!/\.(png|jpe?g|gif|webp)$/i.test(m)) continue; const to = `${base}_img${++k}${path.extname(m).toLowerCase()}`; copyFileSync(path.join(media, m), path.join(OUT, to)); got.push(`assets/materials/${to}`); } if (got.length) md.push('', '图片：' + got.join('、')); }
      md.push('');
      rmSync(d, { recursive: true, force: true });
    } else if (ext === '.xlsx') {
      const d = unzip(file), ssF = path.join(d, 'xl/sharedStrings.xml'), ss = existsSync(ssF) ? (readFileSync(ssF, 'utf8').match(/<si>[\s\S]*?<\/si>/g) || []).map(x => texts(x, 't').join('')) : [];
      const wd = path.join(d, 'xl/worksheets'); md.push(`## ${name}（Excel）`, '');
      for (const sh of existsSync(wd) ? readdirSync(wd).filter(f => f.endsWith('.xml')).sort() : []) {
        md.push(`### ${sh.replace('.xml', '')}`);
        for (const row of readFileSync(path.join(wd, sh), 'utf8').match(/<row[ >][\s\S]*?<\/row>/g) || []) {
          const cells = (row.match(/<c [^>]*?(?:\/>|>[\s\S]*?<\/c>)/g) || []).map(c => { const v = (c.match(/<v>([^<]*)<\/v>/) || [])[1] ?? (c.match(/<t[^>]*>([^<]*)<\/t>/) || [])[1] ?? ''; return / t="s"/.test(c) ? ss[+v] ?? '' : dec(v); });
          if (cells.some(x => x.trim())) md.push('| ' + cells.map(x => x.replace(/\|/g, '/').replace(/\n/g, ' ')).join(' | ') + ' |');
        }
        md.push('');
      }
      rmSync(d, { recursive: true, force: true });
    } else if (/\.(png|jpe?g|gif|webp)$/.test(ext)) {
      const to = `${base}${ext}`; copyFileSync(file, path.join(OUT, to));
      const s = spawnSync('sips', ['-g', 'pixelWidth', '-g', 'pixelHeight', file], { encoding: 'utf8' });
      const wh = s.status === 0 ? (s.stdout.match(/pixelWidth: (\d+)[\s\S]*pixelHeight: (\d+)/) || []).slice(1).join('×') : '';
      md.push(`## ${name}（图片${wh ? '，' + wh : ''}）`, '', `→ assets/materials/${to}（用 Read 看清图上画的是什么）`, '');
    } else if (ext === '.pdf') {
      md.push(`## ${name}（PDF）`, '', `用 Read 直接读：${path.relative(F, file)}`, '');
    } else if (/\.(wav|mp3|m4a)$/.test(ext)) {
      md.push(`## ${name}（音频）`, '', '老师自己录的旁白：按句切开登记进 voice/manifest.json（或整幕一段放 voice/scenes/<幕名>.wav 再 voices split）；是配乐就在交付说明里写明来源。', '');
    } else md.push(`## ${name}`, '', `不认识的格式（${ext}）：请用户换成 PPTX、DOCX、PDF 或图片。`, '');
  } catch (e) { md.push(`## ${name}`, '', '读不出来：' + e.message, ''); }
}
writeFileSync(path.join(F, 'materials.md'), md.join('\n'));
console.log(`素材整理好了 → ${path.join(F, 'materials.md')}；图片在 assets/materials/（${readdirSync(OUT).length} 张）`);
