import P5 from 'p5';

// Optional p5.brush 1.1.4 / p5 1.11.3 implementation.
// Uses the installed package's ESM instance, load, seed, set, line and reDraw API.
// Paint once into an isolated WEBGL canvas, then seek a Canvas reveal of that
// immutable bitmap. This avoids replaying stateful brush strokes on every frame.
export async function setup({canvas, width, height, fps, frames, seed, loadOptional}) {
  const loaded = await loadOptional('p5.brush');
  const brush = loaded.brush ?? loaded.default ?? loaded;
  for (const name of ['instance', 'load', 'seed', 'set', 'line', 'reDraw']) {
    if (typeof brush?.[name] !== 'function') throw new Error(`[BRUSH_API_MISMATCH] This optional scene requires p5.brush.${name}(). Verify the installed brush/p5 versions; a native p5 fallback is not rendered.`);
  }
  const context = canvas.getContext('2d');
  if (!context) throw new Error('Canvas 2D is unavailable.');
  const holder = document.createElement('div');
  Object.assign(holder.style, {position: 'absolute', left: '-20000px', top: '0'});
  document.body.append(holder);
  const textureCanvas = document.createElement('canvas'); holder.append(textureCanvas);
  let instance;
  let texture;
  try {
    texture = await new Promise((resolve, reject) => {
      instance = new P5((p) => {
        brush.instance(p);
        p.setup = () => {
          try {
            p.pixelDensity(1);
            p.setAttributes({preserveDrawingBuffer: true});
            p.createCanvas(width, height, p.WEBGL, textureCanvas);
            p.noLoop(); p.randomSeed(seed); p.noiseSeed(seed); brush.seed(seed);
            brush.load();
          } catch (error) {reject(error);}
        };
        p.draw = () => {
          try {
            p.background('#f7f0df');
            brush.set('HB', '#2c534d', 1.1);
            for (let index = 0; index < 32; index++) {
              const y = (index / 31 - 0.5) * height * 0.48;
              const start = -width * 0.34 + p.random(-8, 8);
              const end = width * 0.34 + p.random(-8, 8);
              brush.line(start, y, end, y + Math.sin(index * 0.3) * height * 0.08);
            }
            // HB is a noBlend brush: force its buffered strokes onto this canvas.
            brush.reDraw();
            // p5's synchronous post-draw hooks finish before this snapshot.
            queueMicrotask(() => createImageBitmap(textureCanvas).then(resolve, reject));
          } catch (error) {reject(error);}
        };
      }, holder);
    });
  } finally {
    instance?.remove(); holder.remove();
  }
  return {
    renderFrame(frame) {
      const progress = frames === 1 ? 1 : frame / (frames - 1);
      context.setTransform(1, 0, 0, 1, 0, 0);
      context.fillStyle = '#f7f0df'; context.fillRect(0, 0, width, height);
      context.save(); context.beginPath(); context.rect(0, 0, width * progress, height); context.clip();
      context.drawImage(texture, 0, 0, width, height); context.restore();
      context.fillStyle = '#25403c'; context.font = `${Math.max(10, height * 0.055)}px sans-serif`;
      context.fillText('A seeded brush texture is revealed', width * 0.055, height * 0.14);
      context.font = `${Math.max(8, height * 0.033)}px sans-serif`;
      context.fillText(`p5.brush bitmap + frame-driven reveal · ${(frame / fps).toFixed(2)} s`, width * 0.055, height * 0.91);
    },
    diagnostics() {return {engine: 'p5.brush', textureWidth: texture.width, textureHeight: texture.height};},
    dispose() {texture.close();},
  };
}
