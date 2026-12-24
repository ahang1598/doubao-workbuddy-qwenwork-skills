/** Browser / @napi-rs/canvas shared primitives. All state derives from inputs. */
export const DESIGN = Object.freeze({width: 1920, height: 1080});
export const DEFAULT_FONT = 'Promo Noto Sans SC';
export const clamp = (value, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, value));
export const mix = (a, b, t) => a + (b - a) * t;
export const easeOut = (t) => 1 - Math.pow(1 - clamp(t), 3);
export const smooth = (t) => {const n = clamp(t); return n * n * (3 - 2 * n);};
export const phase = (time, start, duration) => clamp((time - start) / duration);
export const hash = (n) => {const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x);};

export function frame(ctx, options, draw) {
  const width = options.width ?? ctx.canvas.width;
  const height = options.height ?? ctx.canvas.height;
  if (!(width > 0 && height > 0)) throw new Error('A positive width and height are required.');
  if (!Number.isFinite(options.time ?? 0)) throw new Error('time must be finite seconds.');
  ctx.save();
  try {
    ctx.setTransform(width / DESIGN.width, 0, 0, height / DESIGN.height, 0, 0);
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = 'source-over';
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.shadowBlur = 0;
    ctx.shadowOffsetX = 0;
    ctx.shadowOffsetY = 0;
    ctx.setLineDash([]);
    draw({time: options.time ?? 0, fontFamily: options.fontFamily ?? DEFAULT_FONT});
  } finally {ctx.restore();}
}

export function rect(ctx, x, y, width, height, radius = 0) {
  const r = Math.min(radius, width / 2, height / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y); ctx.lineTo(x + width - r, y);
  ctx.quadraticCurveTo(x + width, y, x + width, y + r);
  ctx.lineTo(x + width, y + height - r);
  ctx.quadraticCurveTo(x + width, y + height, x + width - r, y + height);
  ctx.lineTo(x + r, y + height);
  ctx.quadraticCurveTo(x, y + height, x, y + height - r);
  ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath();
}

/** Stroke adds consistent optical weight when only the bundled Regular font is present. */
export function label(ctx, value, x, y, options = {}) {
  const {size = 32, color = '#fff', weight = 400, align = 'left',
    fontFamily = DEFAULT_FONT, tracking = 0, stroke = 0, alpha = 1,
    baseline = 'alphabetic'} = options;
  ctx.save();
  ctx.font = `${weight} ${size}px "${fontFamily}"`;
  ctx.textAlign = align;
  ctx.textBaseline = baseline;
  ctx.globalAlpha *= alpha;
  ctx.fillStyle = color;
  ctx.strokeStyle = color;
  ctx.lineWidth = stroke;
  if (!tracking) {
    if (stroke > 0) ctx.strokeText(value, x, y);
    ctx.fillText(value, x, y);
  } else {
    const chars = [...value];
    const widths = chars.map((char) => ctx.measureText(char).width);
    const total = widths.reduce((a, b) => a + b, 0) + tracking * Math.max(0, chars.length - 1);
    let cursor = x - (align === 'center' ? total / 2 : align === 'right' ? total : 0);
    ctx.textAlign = 'left';
    chars.forEach((char, i) => {
      if (stroke > 0) ctx.strokeText(char, cursor, y);
      ctx.fillText(char, cursor, y);
      cursor += widths[i] + tracking;
    });
  }
  ctx.restore();
}

export function measure(ctx, value, size, fontFamily = DEFAULT_FONT, weight = 900) {
  ctx.save(); ctx.font = `${weight} ${size}px "${fontFamily}"`;
  const width = ctx.measureText(value).width; ctx.restore(); return width;
}

export function grain(ctx, color, count = 950, alpha = 0.05, seed = 0) {
  ctx.save(); ctx.fillStyle = color; ctx.globalAlpha *= alpha;
  for (let i = 0; i < count; i++) {
    const n = i + seed * 1009;
    const x = hash(n + 1) * 1920, y = hash(n + 9001) * 1080;
    const s = 0.5 + hash(n + 7002) * 1.8;
    ctx.fillRect(x, y, s * 1.8, s);
  }
  ctx.restore();
}

export function vignette(ctx, alpha = 0.6) {
  const g = ctx.createRadialGradient(960, 480, 120, 960, 480, 1150);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${alpha})`);
  ctx.fillStyle = g; ctx.fillRect(0, 0, 1920, 1080);
}

export function sectionTag(ctx, number, text, {fontFamily, dark = false, accent = '#f4be69'} = {}) {
  const fg = dark ? '#343732' : '#e8e4da';
  ctx.fillStyle = accent; rect(ctx, 112, 74, 52, 32, 16); ctx.fill();
  label(ctx, number, 138, 96, {fontFamily, size: 20, align: 'center', color: dark ? '#fffaf0' : '#181815', weight: 700, stroke: 0.5});
  label(ctx, text, 181, 99, {fontFamily, size: 24, color: fg, tracking: 2});
}

export function polyline(ctx, points, progress = 1) {
  if (points.length < 2 || progress <= 0) return null;
  const distances = points.slice(1).map((p, i) => Math.hypot(p[0] - points[i][0], p[1] - points[i][1]));
  let remaining = distances.reduce((sum, n) => sum + n, 0) * clamp(progress);
  ctx.beginPath(); ctx.moveTo(...points[0]); let last = points[0];
  for (let i = 0; i < distances.length; i++) {
    const d = distances[i];
    if (remaining >= d) {ctx.lineTo(...points[i + 1]); remaining -= d; last = points[i + 1];}
    else {const f = d ? remaining / d : 0; last = [mix(points[i][0], points[i + 1][0], f), mix(points[i][1], points[i + 1][1], f)]; ctx.lineTo(...last); break;}
  }
  ctx.stroke(); return last;
}

export function roughLine(ctx, points, {progress = 1, color = '#242923', width = 7, seed = 1} = {}) {
  ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = width;
  // A stable low-frequency hand wobble along long edges; it never changes with frame order.
  const drawn = [points[0]];
  for (let i = 1; i < points.length; i++) {
    const [ax, ay] = points[i - 1], [bx, by] = points[i];
    const length = Math.hypot(bx - ax, by - ay), steps = Math.max(1, Math.ceil(length / 22));
    for (let j = 1; j <= steps; j++) {
      const u = j / steps;
      const wobble = Math.sin(u * Math.PI) * Math.sin(u * 8 + seed + i) * Math.min(1.7, width * 0.22);
      drawn.push([mix(ax, bx, u) - (by - ay) / (length || 1) * wobble, mix(ay, by, u) + (bx - ax) / (length || 1) * wobble]);
    }
  }
  const end = polyline(ctx, drawn, progress);
  ctx.globalAlpha *= 0.3; ctx.lineWidth = Math.max(1.2, width * 0.35);
  const second = drawn.map(([x, y], i) => [x + (hash(i + seed * 19) - 0.5) * 3, y + (hash(i + seed * 97) - 0.5) * 3]);
  polyline(ctx, second, progress); ctx.restore(); return end;
}

export function cubicPoints(a, b, c, d, steps = 60) {
  return Array.from({length: steps + 1}, (_, i) => {
    const t = i / steps, u = 1 - t;
    return [u * u * u * a[0] + 3 * u * u * t * b[0] + 3 * u * t * t * c[0] + t * t * t * d[0],
      u * u * u * a[1] + 3 * u * u * t * b[1] + 3 * u * t * t * c[1] + t * t * t * d[1]];
  });
}
