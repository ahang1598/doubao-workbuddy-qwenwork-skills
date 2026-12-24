import P5 from 'p5';

// Pure time-based p5 geometry. This is NOT a p5.brush scene.
export async function setup({canvas, width, height, fps, frames, seed}) {
  const p = await new Promise((resolve, reject) => {
    new P5((sketch) => {
      sketch.setup = () => {
        try {
          sketch.pixelDensity(1);
          sketch.createCanvas(width, height, sketch.P2D, canvas);
          sketch.noLoop();
          sketch.randomSeed(seed);
          sketch.noiseSeed(seed);
          resolve(sketch);
        } catch (error) {reject(error);}
      };
      sketch.draw = () => {};
    }, canvas.parentElement);
  });
  // Randomness is sampled once in a fixed order; renderFrame has no RNG drift.
  const particles = Array.from({length: 54}, (_, index) => ({
    angle: index / 54 * Math.PI * 2,
    radius: p.random(44, 112),
    size: p.random(4, 11),
    offset: p.random(0, 10),
  }));
  return {
    renderFrame(frame) {
      const seconds = frame / fps;
      const progress = frames === 1 ? 1 : frame / (frames - 1);
      p.resetMatrix(); p.background('#161c2c');
      p.push(); p.scale(width / 640, height / 360);
      p.noStroke(); p.fill('#f4ecdc'); p.textFont('sans-serif'); p.textSize(24);
      p.text('A field changes, identities remain', 36, 48);
      p.fill('#a0adbf'); p.textSize(13); p.text('p5.js geometry · seeded noise · internal silent smoke', 36, 77);
      p.translate(320, 205);
      for (const particle of particles) {
        const angle = particle.angle + seconds * 0.45;
        const modulation = (p.noise(particle.offset, seconds * 0.45) - 0.5) * 40;
        const radius = particle.radius + modulation;
        p.fill(114 + progress * 70, 178 + progress * 30, 213, 220);
        p.circle(Math.cos(angle) * radius * 1.65, Math.sin(angle) * radius * 0.78, particle.size);
      }
      p.pop();
      p.push(); p.scale(width / 640, height / 360); p.fill('#a0adbf'); p.textSize(13);
      p.text(`frame ${frame} / ${frames - 1} · seed ${seed}`, 36, 330); p.pop();
    },
    diagnostics() {return {engine: 'p5', looping: p.isLooping(), width: p.width, height: p.height};},
    dispose() {p.remove();},
  };
}
