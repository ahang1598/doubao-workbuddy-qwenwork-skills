import { readFile, writeFile } from 'node:fs/promises';
import { build } from 'esbuild';

const [{ text: script }] = (
  await build({
    absWorkingDir: import.meta.dirname,
    entryPoints: ['app.js'],
    bundle: true,
    minify: true,
    write: false
  })
).outputFiles;
const template = await readFile(new URL('./index.html', import.meta.url), 'utf8');
const html = template.replace(
  '<!-- script -->',
  () => `<script>${script.replace(/<\/script/gi, '<\\/script')}</script>`
);
await writeFile(
  new URL('./supabase/functions/todo-mcp/ui-html.ts', import.meta.url),
  `export const todoUiHtml = ${JSON.stringify(html)};\n`
);
