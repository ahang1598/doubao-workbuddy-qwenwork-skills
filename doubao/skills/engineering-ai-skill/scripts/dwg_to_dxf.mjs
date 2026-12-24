// Local-only bridge to a separately provisioned, pinned LibreDWG WASM backend.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';

const [input, output, runtime] = process.argv.slice(2);
const pin = {
  'dist/libredwg-web.js': 'e2fffebfad20af3b822fcf6887a4e47f3fcdaa726c8a1b5ca9dfe5a710755e2a',
  'wasm/libredwg-web.js': 'd8149b65fd46a9d453323efe4c8df31423f0cbfe0aa34c80518d369213396545',
  'wasm/libredwg-web.wasm': '64317592ad0e319524a59192a66e782b5194fa84ba079a85dd9dbf0238d7d3f2',
  'package.json': '6aafdad6cc9552d7b56e167045846cf3e08ac690bf7bfa6883fc90c040125893',
};
const hash = b => createHash('sha256').update(b).digest('hex');
try {
  if (process.argv.length !== 5 || path.extname(input).toLowerCase() !== '.dwg' || path.extname(output).toLowerCase() !== '.dxf') {
    throw Error('Usage: node dwg_to_dxf.mjs input.dwg new.dxf approved-backend-directory');
  }
  const root = path.resolve(runtime);
  for (const [key, expected] of Object.entries(pin)) {
    const f = path.join(root, key);
    if (hash(fs.readFileSync(f)) !== expected) throw Error(`Backend integrity mismatch: ${key}`);
  }
  const st = fs.statSync(input);
  if (!st.isFile() || st.size < 6 || st.size > 64 * 1024 ** 2) throw Error('Unsupported input size or type');
  if (fs.existsSync(output)) throw Error('Output already exists');
  const data = fs.readFileSync(input);
  const signature = data.subarray(0,6).toString('ascii');
  if (!/^AC10\d\d$/.test(signature)) throw Error('Missing supported DWG signature');
  const js = path.join(root, 'dist/libredwg-web.js');
  const {LibreDwg} = await import(pathToFileURL(js).href);
  const reader = await LibreDwg.create(path.join(root,'wasm') + path.sep);
  const dxf = reader.dwg_write_dxf(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength));
  if (!dxf?.byteLength || dxf.byteLength > 256 * 1024 ** 2) throw Error('DXF conversion did not produce a bounded result');
  fs.writeFileSync(output,dxf,{flag:'wx'});
  console.log(JSON.stringify({backend:'@mlightcad/libredwg-web@0.9.10',signature,input_sha256:hash(data),output_sha256:hash(dxf),status:'DERIVED_DXF_WRITTEN_NOT_GEOMETRY_VALIDATED'}));
} catch (e) { console.error(e.message); process.exitCode=2; }
