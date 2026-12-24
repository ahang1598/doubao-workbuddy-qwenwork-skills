import * as THREE from 'three';

export const ICON_KINDS = Object.freeze(['chat', 'terminal', 'browser', 'file', 'music', 'launch']);
export const DEFAULT_THEME = Object.freeze({
  surface: '#fffaf3', edge: '#e7d2c4', dock: '#dfc3b3', ink: '#29374a', muted: '#7e8b9a',
  accent: '#377bea', actor: '#df8057', eye: '#302a29', shadow: '#354252',
  iconColors: Object.freeze({chat: '#57bc86', terminal: '#26364a', browser: '#438ddd', file: '#83b8d2', music: '#c679a9', launch: '#df8e59'}),
});
const themeOf = (options) => ({...DEFAULT_THEME, ...options.theme, iconColors: {...DEFAULT_THEME.iconColors, ...options.theme?.iconColors}});
const positive = (value, name) => {if (!Number.isFinite(value) || value <= 0) throw new Error(`${name} must be finite and positive.`); return value;};
const finite = (value, name) => {if (!Number.isFinite(value)) throw new Error(`${name} must be finite.`); return value;};
const nonnegative = (value, name) => {if (!Number.isFinite(value) || value < 0) throw new Error(`${name} must be finite and nonnegative.`); return value;};
const clamp = (value, low, high) => Math.max(low, Math.min(high, value));
const iconKind = (kind) => {if (!ICON_KINDS.includes(kind)) throw new Error(`Unknown icon kind: ${kind}`); return kind;};

function resourceOwner(group) {
  const owned = new Set();
  let disposed = false;
  return {
    keep(resource) {owned.add(resource); return resource;},
    assertAlive() {if (disposed) throw new Error('This asset has been disposed.');},
    dispose() {
      if (disposed) return;
      disposed = true;
      group.removeFromParent();
      for (const resource of owned) resource.dispose();
      owned.clear();
    },
  };
}

function roundedShape(width, depth, radius) {
  const x = width / 2, y = depth / 2, r = clamp(radius, 0, Math.min(x, y));
  const shape = new THREE.Shape();
  shape.moveTo(-x + r, -y); shape.lineTo(x - r, -y);
  shape.quadraticCurveTo(x, -y, x, -y + r); shape.lineTo(x, y - r);
  shape.quadraticCurveTo(x, y, x - r, y); shape.lineTo(-x + r, y);
  shape.quadraticCurveTo(-x, y, -x, y - r); shape.lineTo(-x, -y + r);
  shape.quadraticCurveTo(-x, -y, -x + r, -y); shape.closePath();
  return shape;
}

function slabGeometry(width, depth, thickness, radius) {
  positive(width, 'width'); positive(depth, 'depth'); positive(thickness, 'thickness'); nonnegative(radius, 'radius');
  const r = clamp(radius, 0, Math.min(width, depth) / 2);
  const bevel = Math.min(thickness * 0.22, r * 0.28, width * 0.04, depth * 0.04);
  const geometry = new THREE.ExtrudeGeometry(roundedShape(width - 2 * bevel, depth - 2 * bevel, Math.max(0, r - bevel)), {
    depth: thickness - 2 * bevel, steps: 1, curveSegments: 6,
    bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 3,
  });
  // Extrusion Z becomes world Y. Bevel extent is included in [0, thickness].
  geometry.translate(0, 0, bevel); geometry.rotateX(-Math.PI / 2);
  geometry.computeBoundingBox();
  return geometry;
}

function topGeometry(width, depth, radius) {
  const geometry = new THREE.ShapeGeometry(roundedShape(width, depth, radius), 10);
  const positions = geometry.getAttribute('position'), uv = geometry.getAttribute('uv');
  for (let i = 0; i < positions.count; i++) uv.setXY(i, (positions.getX(i) + width / 2) / width, (positions.getY(i) + depth / 2) / depth);
  geometry.rotateX(-Math.PI / 2); geometry.computeBoundingBox();
  return geometry;
}

function addSlab(group, owner, {width, depth, thickness, radius, color, roughness = 0.5}) {
  const mesh = new THREE.Mesh(owner.keep(slabGeometry(width, depth, thickness, radius)), owner.keep(new THREE.MeshStandardMaterial({color, roughness, metalness: 0})));
  mesh.castShadow = true; mesh.receiveShadow = true; group.add(mesh);
  return mesh;
}

function createCanvas(width, height, factory) {
  const canvas = factory ? factory(width, height) : globalThis.document?.createElement('canvas');
  if (!canvas?.getContext) throw new Error('Provide canvasFactory(width, height) outside a browser.');
  canvas.width = width; canvas.height = height;
  const context = canvas.getContext('2d');
  if (!context) throw new Error('A Canvas 2D context is required for generated artwork.');
  return {canvas, context};
}

/** Await before synchronous factories paint text into a CanvasTexture. */
export async function prepareProductFonts({fontFamily = 'sans-serif', text = 'Aa 0123456789 中文', fontSet = globalThis.document?.fonts} = {}) {
  if (!fontSet?.load) return;
  await Promise.all([400, 600].map(weight => fontSet.load(`${weight} 32px ${fontFamily}`, text)));
  await fontSet.ready;
  assertProductFonts(fontFamily, fontSet);
}
function assertProductFonts(family, fontSet = globalThis.document?.fonts) {
  if (fontSet?.check && [400, 600].some(weight => !fontSet.check(`${weight} 32px ${family}`))) {
    throw new Error('[PRODUCT_FONT_NOT_READY] Await prepareProductFonts() before painting product text.');
  }
}

/** Project UV-axis edges into output pixels, including world scale and camera zoom. */
export function projectedSurfacePixels(mesh, camera, width, depth, viewport) {
  positive(viewport.width, 'viewport.width'); positive(viewport.height, 'viewport.height');
  mesh.updateWorldMatrix(true, false);
  camera.updateProjectionMatrix(); camera.updateWorldMatrix(true, false);
  const corners = [[-width / 2, -depth / 2], [width / 2, -depth / 2], [width / 2, depth / 2], [-width / 2, depth / 2]];
  const points = corners.map(([x, z]) => new THREE.Vector3(x, 0, z).applyMatrix4(mesh.matrixWorld));
  // A surface crossing the near plane needs the maximum budget, not tiny/negative UV edges.
  if (camera.isPerspectiveCamera && points.some(point => point.clone().applyMatrix4(camera.matrixWorldInverse).z >= -camera.near)) {
    return {width: viewport.width, depth: viewport.height};
  }
  points.forEach(point => {point.project(camera); point.set(point.x * viewport.width / 2, point.y * viewport.height / 2, 0);});
  return {width: Math.max(points[0].distanceTo(points[1]), points[3].distanceTo(points[2])),
    depth: Math.max(points[0].distanceTo(points[3]), points[1].distanceTo(points[2]))};
}

function textureSurface(group, owner, options) {
  const {width, depth, thickness, radius, canvasFactory} = options;
  const resolution = options.resolution ?? 1024;
  if (!Number.isInteger(resolution) || resolution < 64 || resolution > 4096) throw new Error('resolution must be an integer from 64 to 4096.');
  const {canvas, context} = createCanvas(resolution, clamp(Math.round(resolution * depth / width), 32, 4096), canvasFactory);
  const texture = owner.keep(new THREE.CanvasTexture(canvas));
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.minFilter = THREE.LinearMipmapLinearFilter; texture.magFilter = THREE.LinearFilter;
  texture.generateMipmaps = true;
  const material = owner.keep(new THREE.MeshStandardMaterial({map: texture, roughness: 0.38, metalness: 0, transparent: true, alphaTest: 0.01, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1}));
  const mesh = new THREE.Mesh(owner.keep(topGeometry(width, depth, radius)), material);
  mesh.position.y = thickness; mesh.receiveShadow = true; group.add(mesh);
  let projection = null, targetOversample = null;
  return {canvas, context, texture, mesh,
    ensureResolution({camera, width: viewportWidth, height: viewportHeight, oversample = 1.5, maxTextureSize = 4096, anisotropy = 1}) {
      positive(oversample, 'oversample'); positive(maxTextureSize, 'maxTextureSize'); positive(anisotropy, 'anisotropy');
      targetOversample = oversample;
      projection = projectedSurfacePixels(mesh, camera, width, depth, {width: viewportWidth, height: viewportHeight});
      // Grow in buckets and retain the same canvas/texture; random seeks never downsample text.
      const limit = Math.min(4096, Math.floor(maxTextureSize));
      const neededWidth = Math.max(projection.width, projection.depth * width / depth) * oversample;
      const requested = Math.max(canvas.width, 2 ** Math.ceil(Math.log2(Math.max(64, neededWidth))));
      const nextWidth = Math.max(1, Math.min(requested, limit, Math.floor(limit * width / depth)));
      const nextHeight = Math.max(1, Math.min(limit, Math.round(nextWidth * depth / width)));
      if (texture.anisotropy !== anisotropy) {texture.anisotropy = anisotropy; texture.needsUpdate = true;}
      if (nextWidth === canvas.width && nextHeight === canvas.height) return false;
      // Three uses immutable texStorage2D. needsUpdate alone cannot grow storage
      // after the first upload; invalidate the GPU allocation, retain the JS handle.
      texture.dispose();
      canvas.width = nextWidth; canvas.height = nextHeight;
      return true;
    },
    diagnostics() {
      const samplesPerProjectedPixel = projection ? Math.min(canvas.width / Math.max(projection.width, 1e-8), canvas.height / Math.max(projection.depth, 1e-8)) : null;
      return {width: canvas.width, height: canvas.height, projectedWidth: projection?.width ?? null,
        projectedDepth: projection?.depth ?? null, anisotropy: texture.anisotropy,
        adequate: projection ? samplesPerProjectedPixel >= 1 - 1e-6 : null,
        samplesPerProjectedPixel, targetOversample,
        oversampleMet: projection ? samplesPerProjectedPixel >= targetOversample - 1e-6 : null};
    },
  };
}

function roundRect(ctx, x, y, width, height, radius) {
  const r = clamp(radius, 0, Math.min(width, height) / 2);
  ctx.beginPath(); ctx.moveTo(x + r, y); ctx.lineTo(x + width - r, y);
  ctx.quadraticCurveTo(x + width, y, x + width, y + r); ctx.lineTo(x + width, y + height - r);
  ctx.quadraticCurveTo(x + width, y + height, x + width - r, y + height); ctx.lineTo(x + r, y + height);
  ctx.quadraticCurveTo(x, y + height, x, y + height - r); ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath();
}

function paintIcon(ctx, kind, color, x = 0, y = 0, size = 256) {
  ctx.save(); ctx.translate(x, y); ctx.scale(size / 256, size / 256);
  ctx.fillStyle = color; roundRect(ctx, 0, 0, 256, 256, 40); ctx.fill();
  const shine = ctx.createLinearGradient(0, 0, 256, 256); shine.addColorStop(0, '#ffffff35'); shine.addColorStop(1, '#ffffff00');
  ctx.fillStyle = shine; ctx.fill(); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.lineWidth = 12; ctx.strokeStyle = '#ffffff'; ctx.fillStyle = '#ffffff';
  if (kind === 'chat') {
    roundRect(ctx, 45, 59, 166, 113, 28); ctx.fill();
    ctx.beginPath(); ctx.moveTo(77, 162); ctx.lineTo(67, 198); ctx.lineTo(119, 168); ctx.closePath(); ctx.fill();
    ctx.fillStyle = color; for (const px of [88, 128, 168]) {ctx.beginPath(); ctx.arc(px, 116, 8, 0, Math.PI * 2); ctx.fill();}
  } else if (kind === 'terminal') {
    ctx.beginPath(); ctx.moveTo(62, 88); ctx.lineTo(98, 124); ctx.lineTo(62, 160); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(123, 162); ctx.lineTo(190, 162); ctx.stroke();
  } else if (kind === 'browser') {
    ctx.beginPath(); ctx.arc(128, 128, 76, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(128, 128, 34, 76, 0, 0, Math.PI * 2); ctx.stroke();
    for (const py of [104, 151]) {ctx.beginPath(); ctx.moveTo(58, py); ctx.lineTo(198, py); ctx.stroke();}
  } else if (kind === 'file') {
    ctx.beginPath(); ctx.moveTo(69, 43); ctx.lineTo(149, 43); ctx.lineTo(191, 85); ctx.lineTo(191, 211); ctx.lineTo(69, 211); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = color; ctx.lineWidth = 9; ctx.beginPath(); ctx.moveTo(148, 45); ctx.lineTo(148, 88); ctx.lineTo(189, 88); ctx.stroke();
    for (const py of [119, 148, 177]) {ctx.beginPath(); ctx.moveTo(94, py); ctx.lineTo(162, py); ctx.stroke();}
  } else if (kind === 'music') {
    ctx.beginPath(); ctx.moveTo(94, 174); ctx.lineTo(94, 72); ctx.lineTo(180, 53); ctx.lineTo(180, 154); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(96, 96); ctx.lineTo(180, 78); ctx.stroke();
    for (const [px, py] of [[77, 181], [163, 162]]) {ctx.beginPath(); ctx.ellipse(px, py, 26, 18, -0.35, 0, Math.PI * 2); ctx.fill();}
  } else {
    ctx.beginPath(); ctx.moveTo(128, 37); ctx.bezierCurveTo(163, 75, 169, 113, 151, 160); ctx.lineTo(105, 160); ctx.bezierCurveTo(87, 113, 93, 75, 128, 37); ctx.fill();
    ctx.beginPath(); ctx.moveTo(105, 116); ctx.lineTo(68, 170); ctx.lineTo(103, 158); ctx.moveTo(151, 116); ctx.lineTo(188, 170); ctx.lineTo(153, 158); ctx.fill();
    ctx.fillStyle = color; ctx.beginPath(); ctx.arc(128, 98, 16, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#fff2ba'; ctx.lineWidth = 10; for (const [px, end] of [[111, 197], [128, 217], [145, 197]]) {ctx.beginPath(); ctx.moveTo(px, 179); ctx.lineTo(px, end); ctx.stroke();}
  }
  ctx.restore();
}

function dimensions(options, defaults) {
  const result = {};
  for (const key of ['width', 'depth', 'thickness']) result[key] = positive(options[key] ?? defaults[key], key);
  result.radius = nonnegative(options.radius ?? defaults.radius, 'radius');
  return result;
}

export function createTile(options = {}) {
  const theme = themeOf(options), size = dimensions(options, {width: 1, depth: 1, thickness: 0.14, radius: 0.16});
  const group = new THREE.Group(); group.name = 'product-tile';
  const owner = resourceOwner(group);
  addSlab(group, owner, {...size, color: options.surfaceColor ?? theme.surface});
  const surface = textureSurface(group, owner, {...size, radius: size.radius * 0.9, width: size.width * 0.94, depth: size.depth * 0.94, resolution: options.resolution ?? 512, canvasFactory: options.canvasFactory});
  let kind = iconKind(options.kind ?? 'chat'), color = options.color ?? theme.iconColors[kind], key = '';
  function updateContent(patch = {}) {
    owner.assertAlive(); const nextKind = iconKind(patch.kind ?? kind);
    const nextColor = patch.color ?? (nextKind === kind ? color : theme.iconColors[nextKind]);
    const nextKey = JSON.stringify([nextKind, nextColor]);
    if (key === nextKey) return false;
    kind = nextKind; color = nextColor; key = nextKey;
    const ctx = surface.context; ctx.setTransform(surface.canvas.width / 256, 0, 0, surface.canvas.height / 256, 0, 0); ctx.clearRect(0, 0, 256, 256);
    paintIcon(ctx, kind, color); surface.texture.needsUpdate = true; return true;
  }
  updateContent();
  return {group, ...size, topY: size.thickness, texture: surface.texture, get kind() {return kind;}, updateContent,
    ensureTextureResolution(view) {owner.assertAlive(); if (!surface.ensureResolution(view)) return false; key = ''; updateContent(); return true;},
    textureDiagnostics: () => surface.diagnostics(), dispose: () => owner.dispose()};
}

export function createDock(options = {}) {
  const theme = themeOf(options), kinds = options.kinds ?? ICON_KINDS;
  if (!Array.isArray(kinds) || kinds.length < 1 || kinds.length > 32) throw new Error('kinds must contain 1 to 32 icon kinds.');
  kinds.forEach(iconKind);
  const gap = nonnegative(options.gap ?? 0.14, 'gap'), padding = nonnegative(options.padding ?? 0.18, 'padding');
  const tileWidth = positive(options.tileWidth ?? (options.width === undefined ? 1 : (options.width - 2 * padding - gap * (kinds.length - 1)) / kinds.length), 'tileWidth');
  const tileDepth = positive(options.tileDepth ?? (options.depth === undefined ? 1 : options.depth - 2 * padding), 'tileDepth');
  const width = tileWidth * kinds.length + gap * (kinds.length - 1) + 2 * padding, depth = tileDepth + 2 * padding;
  if (options.width !== undefined && Math.abs(options.width - width) > 1e-8) throw new Error('width disagrees with tileWidth/gap/padding.');
  if (options.depth !== undefined && Math.abs(options.depth - depth) > 1e-8) throw new Error('depth disagrees with tileDepth/padding.');
  const thickness = positive(options.thickness ?? 0.2, 'thickness'), tileThickness = positive(options.tileThickness ?? 0.14, 'tileThickness');
  const group = new THREE.Group(); group.name = 'product-dock'; const owner = resourceOwner(group);
  addSlab(group, owner, {width, depth, thickness, radius: options.radius ?? 0.24, color: theme.dock, roughness: 0.48});
  const tiles = kinds.map((kind, index) => {
    const tile = createTile({...options, width: tileWidth, depth: tileDepth, thickness: tileThickness, radius: options.tileRadius ?? 0.16, kind, color: theme.iconColors[kind]});
    tile.group.position.set((index - (kinds.length - 1) / 2) * (tileWidth + gap), thickness, 0);
    tile.restPosition = tile.group.position.clone(); group.add(tile.group); return tile;
  });
  return {group, tiles, width, depth, topY: thickness + tileThickness, baseTopY: thickness, dispose() {for (const tile of tiles) tile.dispose(); owner.dispose();}};
}

function fitLine(ctx, text, width) {
  let result = String(text);
  if (ctx.measureText(result).width <= width) return result;
  const chars = Array.from(result);
  while (chars.length && ctx.measureText(chars.join('') + '…').width > width) chars.pop();
  return chars.join('') + '…';
}
function writeLine(ctx, text, x, y, width, size, family, color, weight = 400) {
  ctx.font = `${weight} ${size}px ${family}`; ctx.fillStyle = color; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  ctx.fillText(fitLine(ctx, text, width), x, y);
}
const CONTENT_KEYS = ['title', 'lines', 'command', 'status', 'url', 'message', 'buttonLabel', 'label', 'iconKind'];
function mergeContent(previous, patch) {
  for (const key of Object.keys(patch)) if (!CONTENT_KEYS.includes(key)) throw new Error(`Unknown panel content field: ${key}`);
  const merged = {...previous, ...patch};
  for (const key of CONTENT_KEYS) {
    if (key === 'lines') {
      if (!Array.isArray(merged.lines) || merged.lines.some((line) => typeof line !== 'string')) throw new Error('lines must be an array of strings.');
      merged.lines = [...merged.lines];
    } else if (typeof merged[key] !== 'string') throw new Error(`${key} must be a string.`);
  }
  iconKind(merged.iconKind); return merged;
}

function paintPanel(ctx, canvas, size, kind, content, theme, family) {
  const w = 1000, h = w * size.depth / size.width;
  ctx.setTransform(canvas.width / w, 0, 0, canvas.height / h, 0, 0); ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = kind === 'button' ? theme.accent : theme.surface; roundRect(ctx, 0, 0, w, h, Math.min(55, h * 0.2)); ctx.fill();
  if (kind === 'button') {
    const shine = ctx.createLinearGradient(0, 0, 0, h); shine.addColorStop(0, '#ffffff40'); shine.addColorStop(1, '#ffffff00'); ctx.fillStyle = shine; ctx.fill();
    const fontSize = Math.min(h * 0.29, 110); ctx.font = `600 ${fontSize}px ${family}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = '#ffffff';
    ctx.fillText(fitLine(ctx, content.label || content.title, w - 100), w / 2, h / 2); return;
  }
  if (kind === 'toast') {
    const iconSize = Math.min(h * 0.65, 180); paintIcon(ctx, content.iconKind, theme.iconColors[content.iconKind], 38, (h - iconSize) / 2, iconSize);
    const textX = 65 + iconSize; writeLine(ctx, content.title, textX, h * 0.43, w - textX - 55, h * 0.19, family, theme.ink, 600);
    writeLine(ctx, content.message || content.status, textX, h * 0.72, w - textX - 55, h * 0.145, family, theme.muted); return;
  }
  const bar = Math.min(92, h * 0.2);
  ctx.fillStyle = '#e7edf1'; ctx.fillRect(0, bar - 2, w, 2);
  if (kind === 'terminal') {
    for (let i = 0; i < 3; i++) {ctx.fillStyle = i === 1 ? theme.accent : '#b6c4cf'; ctx.beginPath(); ctx.arc(38 + i * 23, bar / 2, 6, 0, Math.PI * 2); ctx.fill();}
    writeLine(ctx, content.title || 'Terminal', 133, bar * 0.64, w - 180, 33, family, theme.muted, 500);
  } else {
    ctx.fillStyle = '#e9eef3'; roundRect(ctx, 36, 18, w - 72, bar - 34, 18); ctx.fill();
    writeLine(ctx, content.url || content.title || 'local.example', 62, bar * 0.63, w - 125, 31, family, theme.muted);
  }
  const lines = [...(content.command ? [content.command] : []), ...content.lines, ...(content.message ? [content.message] : [])];
  const fontSize = Math.min(42, h * 0.095), leading = fontSize * 1.5;
  for (let i = 0; i < lines.length && bar + 62 + i * leading < h - 40; i++) writeLine(ctx, lines[i], 45, bar + 62 + i * leading, w - 90, fontSize, family, theme.ink);
  if (content.status) writeLine(ctx, content.status, 45, h - 38, w - 90, Math.min(34, fontSize), family, theme.accent);
  if (kind === 'browser' && content.buttonLabel) {
    const bw = w * 0.4, bh = Math.min(100, h * 0.2), by = h * 0.62;
    ctx.fillStyle = theme.accent; roundRect(ctx, (w - bw) / 2, by, bw, bh, bh / 2); ctx.fill();
    writeLine(ctx, content.buttonLabel, (w - bw) / 2 + 28, by + bh * 0.66, bw - 56, bh * 0.36, family, '#ffffff', 600);
  }
}

export function createPanel(options = {}) {
  const kind = options.kind ?? 'terminal';
  if (!['terminal', 'browser', 'button', 'toast'].includes(kind)) throw new Error(`Unknown panel kind: ${kind}`);
  const family = options.fontFamily ?? 'sans-serif';
  assertProductFonts(family, options.fontSet);
  const theme = themeOf(options), size = dimensions(options, {width: 5, depth: 3, thickness: 0.12, radius: 0.18});
  const group = new THREE.Group(); group.name = `product-${kind}`; const owner = resourceOwner(group);
  const body = addSlab(group, owner, {...size, color: kind === 'button' ? (options.color ?? theme.accent) : (options.surfaceColor ?? theme.edge)});
  const surface = textureSurface(group, owner, {...size, resolution: options.resolution ?? 1024, canvasFactory: options.canvasFactory});
  let content = {title: '', lines: [], command: '', status: '', url: '', message: '', buttonLabel: '', label: '', iconKind: 'launch'}, cache = '', uploads = 0;
  const initial = Object.fromEntries(CONTENT_KEYS.filter((key) => options[key] !== undefined).map((key) => [key, options[key]]));
  function updateContent(patch = {}) {
    owner.assertAlive(); const next = mergeContent(content, patch), key = JSON.stringify(next);
    if (key === cache) return false;
    content = next; cache = key; paintPanel(surface.context, surface.canvas, size, kind, content, {...theme, accent: options.color ?? theme.accent}, family);
    surface.texture.needsUpdate = true; uploads++; return true;
  }
  updateContent(initial);
  return {group, body, kind, ...size, topY: size.thickness, texture: surface.texture,
    get textureUploads() {return uploads;}, updateContent,
    refreshText() {owner.assertAlive(); assertProductFonts(family, options.fontSet); cache = ''; return updateContent();},
    ensureTextureResolution(view) {owner.assertAlive(); if (!surface.ensureResolution(view)) return false; cache = ''; updateContent(); return true;},
    textureDiagnostics: () => surface.diagnostics(), dispose: () => owner.dispose()};
}
export const createButton = (options = {}) => createPanel({width: 1.6, depth: 0.55, thickness: 0.1, radius: 0.18, label: 'Run', ...options, kind: 'button'});
export const createToast = (options = {}) => createPanel({width: 2.5, depth: 0.72, thickness: 0.12, radius: 0.16, title: 'Task complete', ...options, kind: 'toast'});

export function getLocalBounds(group) {
  group.updateWorldMatrix(true, true);
  const inverse = new THREE.Matrix4().copy(group.matrixWorld).invert(), result = new THREE.Box3(), transform = new THREE.Matrix4();
  group.traverse((object) => {
    if (!object.isMesh || !object.geometry) return;
    if (!object.geometry.boundingBox) object.geometry.computeBoundingBox();
    transform.multiplyMatrices(inverse, object.matrixWorld);
    result.union(object.geometry.boundingBox.clone().applyMatrix4(transform));
  });
  return result;
}

function vector(value, count, fallback, name) {
  const result = value ?? fallback;
  if (!Array.isArray(result) || result.length !== count) throw new Error(`${name} must contain ${count} numbers.`);
  return result.map((item) => finite(item, name));
}
export function createActor(options = {}) {
  const theme = themeOf(options), width = positive(options.width ?? 0.62, 'width'), depth = positive(options.depth ?? 0.48, 'depth');
  const bodyHeight = positive(options.bodyHeight ?? 0.48, 'bodyHeight'), legHeight = positive(options.legHeight ?? 0.12, 'legHeight');
  const group = new THREE.Group(); group.name = 'product-actor'; const owner = resourceOwner(group);
  const rig = new THREE.Group(), body = new THREE.Group(); group.add(rig); rig.add(body); body.position.y = legHeight;
  addSlab(body, owner, {width, depth, thickness: bodyHeight, radius: options.radius ?? 0.035, color: options.color ?? theme.actor, roughness: 0.75});
  const eyeGeometry = owner.keep(new THREE.PlaneGeometry(width * 0.07, bodyHeight * 0.17));
  const eyeMaterial = owner.keep(new THREE.MeshBasicMaterial({color: theme.eye}));
  const eyes = [-1, 1].map((side) => {const eye = new THREE.Mesh(eyeGeometry, eyeMaterial); eye.position.set(side * width * 0.23, bodyHeight * 0.6, depth / 2 + 0.001); body.add(eye); return eye;});
  const limbMaterial = owner.keep(new THREE.MeshStandardMaterial({color: options.color ?? theme.actor, roughness: 0.8}));
  const armLength = bodyHeight * 0.6;
  const armGeometry = owner.keep(slabGeometry(width * 0.17, depth * 0.28, armLength, 0.018));
  const legGeometry = owner.keep(slabGeometry(width * 0.19, depth * 0.36, legHeight, 0.018));
  const arms = [-1, 1].map((side) => {
    const pivot = new THREE.Group(); pivot.position.set(side * width * 0.56, bodyHeight * 0.74, 0); body.add(pivot);
    const mesh = new THREE.Mesh(armGeometry, limbMaterial); mesh.position.y = -armLength; mesh.castShadow = true; pivot.add(mesh); return pivot;
  });
  const legs = [-1, 1].map((side) => {
    const pivot = new THREE.Group(); pivot.position.set(side * width * 0.24, legHeight, depth * 0.025); rig.add(pivot);
    const mesh = new THREE.Mesh(legGeometry, limbMaterial); mesh.position.y = -legHeight; mesh.castShadow = true; pivot.add(mesh); return pivot;
  });
  let bounds;
  function applyPose(pose = {}) {
    owner.assertAlive();
    const scale = vector(pose.scale, 3, [1, 1, 1], 'scale'); scale.forEach((v) => positive(v, 'scale'));
    const lean = pose.bodyLean ?? (pose.lean ? [pose.lean.x ?? 0, pose.lean.y ?? 0, pose.lean.z ?? 0] : [0, 0, 0]);
    const rotation = typeof lean === 'number' ? [0, 0, finite(lean, 'bodyLean')] : vector(lean, 3, [0, 0, 0], 'bodyLean');
    const swing = pose.limbSwing ?? 0;
    const swings = typeof swing === 'number' ? [finite(swing, 'limbSwing'), -swing, -swing, swing] : vector(swing, 4, [0, 0, 0, 0], 'limbSwing');
    if (pose.armSwing !== undefined) {const a = finite(pose.armSwing, 'armSwing'); swings[0] = a; swings[1] = -a;}
    const spread = finite(pose.armSpread ?? 0, 'armSpread'), blink = finite(pose.blink ?? 0, 'blink');
    if (blink < 0 || blink > 1) throw new Error('blink must be between 0 and 1.');
    rig.position.y = 0; rig.scale.set(...scale); body.rotation.set(...rotation);
    arms.forEach((arm, i) => arm.rotation.set(swings[i], 0, (i ? -1 : 1) * spread));
    legs.forEach((leg, i) => leg.rotation.set(swings[i + 2], 0, 0)); eyes.forEach((eye) => {eye.scale.y = 1 - blink;});
    bounds = getLocalBounds(group); rig.position.y = -bounds.min.y;
    bounds = getLocalBounds(group); return bounds.clone();
  }
  applyPose();
  return {group, body, arms, legs, eyes, width, depth, bodyHeight, legHeight, applyPose,
    get topY() {return bounds.max.y;}, getBounds: () => bounds.clone(), dispose: () => owner.dispose()};
}

// Optional static contact patch. Its height response/placement is scene-owned.
export function createContactShadow(options = {}) {
  const theme = themeOf(options), width = positive(options.width ?? 0.9, 'width'), depth = positive(options.depth ?? 0.6, 'depth');
  const group = new THREE.Group(); group.name = 'product-contact-shadow'; const owner = resourceOwner(group);
  const {canvas, context: ctx} = createCanvas(128, 128, options.canvasFactory);
  const softness = clamp(finite(options.softness ?? 0.65, 'softness'), 0.05, 1);
  const gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  gradient.addColorStop(0, '#ffffffff'); gradient.addColorStop(1 - softness, '#ffffffbb'); gradient.addColorStop(1, '#ffffff00');
  ctx.fillStyle = gradient; ctx.fillRect(0, 0, 128, 128);
  const texture = owner.keep(new THREE.CanvasTexture(canvas)); texture.colorSpace = THREE.SRGBColorSpace;
  const geometry = owner.keep(new THREE.PlaneGeometry(width, depth)); geometry.rotateX(-Math.PI / 2);
  const opacity = options.opacity ?? 0.24;
  if (!Number.isFinite(opacity) || opacity < 0 || opacity > 1) throw new Error('opacity must be between 0 and 1.');
  const material = owner.keep(new THREE.MeshBasicMaterial({map: texture, color: options.color ?? theme.shadow, opacity, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1, toneMapped: false}));
  const mesh = new THREE.Mesh(geometry, material); group.add(mesh);
  return {group, mesh, material, texture, width, depth, topY: 0, setOpacity(value) {owner.assertAlive(); if (!Number.isFinite(value) || value < 0 || value > 1) throw new Error('opacity must be between 0 and 1.'); material.opacity = value;}, dispose: () => owner.dispose()};
}
