import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';

export const sha256 = (bytes) => createHash('sha256').update(bytes).digest('hex');
const slash = (value) => value.split(path.sep).join('/');
const kinds = {'.js': 'application/javascript; charset=utf-8', '.mjs': 'application/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.wasm': 'application/wasm', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.avif': 'image/avif', '.otf': 'font/otf', '.ttf': 'font/ttf', '.woff': 'font/woff', '.woff2': 'font/woff2', '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json', '.bin': 'application/octet-stream', '.mp4': 'video/mp4', '.webm': 'video/webm', '.wav': 'audio/wav', '.mp3': 'audio/mpeg'};
export const mimeType = (file) => kinds[path.extname(file).toLowerCase()] || 'application/octet-stream';
const encodedPath = (relative) => relative.split('/').map(encodeURIComponent).join('/');

function packageLocation(input, root) {
  const parts = slash(path.resolve(root, input)).split('/');
  const index = parts.lastIndexOf('node_modules');
  if (index < 0 || !parts[index + 1]) return null;
  const count = parts[index + 1].startsWith('@') ? 2 : 1;
  return {name: parts.slice(index + 1, index + 1 + count).join('/'), directory: parts.slice(0, index + 1 + count).join('/')};
}

export async function inspectBundle(metafile, root, requestedBackend) {
  const packages = new Map();
  for (const output of Object.values(metafile.outputs)) {
    for (const [input, details] of Object.entries(output.inputs)) {
      if (!(details.bytesInOutput > 0)) continue;
      const location = packageLocation(input, root);
      if (!location) continue;
      const record = packages.get(location.directory) || {...location, bytesInOutput: 0};
      record.bytesInOutput += details.bytesInOutput;
      packages.set(location.directory, record);
    }
  }
  const bundledPackages = [];
  for (const record of packages.values()) {
    const metadata = JSON.parse(await fs.readFile(path.join(record.directory, 'package.json'), 'utf8'));
    bundledPackages.push({name: record.name, version: metadata.version ?? null, bytesInOutput: record.bytesInOutput});
  }
  bundledPackages.sort((a, b) => a.name.localeCompare(b.name) || String(a.version).localeCompare(String(b.version)));
  const requiredPackage = {p5: 'p5', three: 'three'}[requestedBackend] ?? null;
  const requiredPackageIncluded = requiredPackage === null ? null : bundledPackages.some((entry) => entry.name === requiredPackage);
  if (requiredPackage && !requiredPackageIncluded) throw new Error(`[BACKEND_ENGINE_MISSING] Requested ${requestedBackend}, but ${requiredPackage} contributes no code to the bundle. Use the selected engine; a package.json label is not evidence of loading it.`);
  return {method: 'esbuild-metafile', requiredPackage, requiredPackageIncluded, bundledPackages};
}

export async function buildProject(root, build, requestedBackend) {
  // A virtual output path: write:false keeps JS, CSS and assets in memory.
  const outputRoot = path.join(root, '.code-video-build');
  const entryFile = path.join(outputRoot, 'scene.js');
  const result = await build({
    absWorkingDir: root, entryPoints: [path.join(root, 'scripts/browser-entry.js')],
    outfile: entryFile, bundle: true, write: false, metafile: true,
    format: 'iife', platform: 'browser', target: 'chrome110', publicPath: '/build/',
    assetNames: 'assets/[name]-[hash]', logLevel: 'silent',
    loader: {'.png': 'file', '.jpg': 'file', '.jpeg': 'file', '.gif': 'file', '.webp': 'file', '.avif': 'file', '.svg': 'file', '.woff': 'file', '.woff2': 'file', '.ttf': 'file', '.otf': 'file', '.wasm': 'file', '.glb': 'file', '.gltf': 'file', '.bin': 'file', '.glsl': 'text', '.frag': 'text', '.vert': 'text'},
  });
  const files = new Map();
  for (const file of result.outputFiles) {
    const relative = slash(path.relative(outputRoot, file.path));
    if (!relative || relative.startsWith('../') || path.isAbsolute(relative)) throw new Error('[BUILD_OUTPUT_INVALID] An in-memory build output escaped its virtual directory.');
    files.set(`/build/${relative}`, {contents: file.contents, mime: mimeType(relative), sha256: sha256(file.contents)});
  }
  if (!files.has('/build/scene.js')) throw new Error('[BUILD_OUTPUT_INVALID] Missing JavaScript entry.');
  const entryMetadata = Object.entries(result.metafile.outputs).find(([file]) => path.resolve(root, file) === entryFile)?.[1];
  const stylesheets = entryMetadata?.cssBundle ? [`/build/${encodedPath(slash(path.relative(outputRoot, path.resolve(root, entryMetadata.cssBundle))))}`] : [];
  for (const stylesheet of stylesheets) if (!files.has(decodeURIComponent(stylesheet))) throw new Error('[BUILD_OUTPUT_INVALID] Missing generated stylesheet.');
  return {files, script: '/build/scene.js', stylesheets, metafile: result.metafile, backendEvidence: await inspectBundle(result.metafile, root, requestedBackend)};
}

export function renderHtml(built, config) {
  const links = built.stylesheets.map((url) => `<link rel="stylesheet" href="${url}">`).join('');
  return `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>html,body{margin:0;padding:0;width:100%;height:100%;overflow:hidden;background:transparent}#stage{position:relative;isolation:isolate;box-sizing:content-box;width:${config.width}px;height:${config.height}px;font-family:CodeVideo,sans-serif}#canvas{display:block;width:${config.width}px;height:${config.height}px}</style>${links}</head><body><div id="stage"><canvas id="canvas"></canvas></div><script>window.__codeVideoConfig=${JSON.stringify(config)};</script><script src="${built.script}"></script></body></html>`;
}

export async function fingerprintProject(root, metafile, configFile) {
  const sourceFiles = [];
  for (const input of Object.keys(metafile.inputs).sort()) {
    if (packageLocation(input, root)) continue;
    const absolute = path.resolve(root, input);
    const relative = slash(path.relative(root, absolute));
    if (relative === '..' || relative.startsWith('../') || path.isAbsolute(relative)) throw new Error('[SOURCE_OUTSIDE_PROJECT] Scene code and imported assets must remain inside the project.');
    sourceFiles.push({path: relative, sha256: sha256(await fs.readFile(absolute))});
  }
  const hashFile = async (file, optional = false) => {
    try {return sha256(await fs.readFile(file));} catch (error) {if (optional && error.code === 'ENOENT') return null; throw error;}
  };
  return {sourceSha256: sha256(JSON.stringify(sourceFiles)), sourceFiles,
    configSha256: await hashFile(configFile), renderProfileSha256: await hashFile(path.join(root, 'render-profile.json'), true), packageJsonSha256: await hashFile(path.join(root, 'package.json')),
    packageLockSha256: await hashFile(path.join(root, 'package-lock.json'), true)};
}
