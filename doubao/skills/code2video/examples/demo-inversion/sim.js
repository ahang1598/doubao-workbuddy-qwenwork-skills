// 二维水杯流体模拟（Boussinesq 近似）：半拉格朗日平流 + 雅可比压力投影 + 涡度增强。
// 浏览器和 Node 共用：载入后挂在 globalThis.EVSIM 上。单位：格子、秒。
(function (G) {
  const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
  const lerp = (a, b, u) => a + (b - a) * u;
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

  // mode：'A' 杯底加热（下热上冷）；'B' 下层冰水、上层热水（下冷上热）
  // P：alpha 温度浮力、gamma 墨水比水略重、K 力的总倍数、iters 压力迭代、conf 涡度增强、drop 滴墨时刻
  function makeSim(mode, seed, P, NX = 128, NY = 192) {
    const N = NX * NY, IX = (i, j) => i + j * NX;
    let u = new Float32Array(N), v = new Float32Array(N), T = new Float32Array(N), D = new Float32Array(N);
    let u2 = new Float32Array(N), v2 = new Float32Array(N), T2 = new Float32Array(N), D2 = new Float32Array(N);
    const p = new Float32Array(N), div = new Float32Array(N), curl = new Float32Array(N), b = new Float32Array(N);
    const r = rng(seed);
    for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
      const y = j / (NY - 1);
      T[IX(i, j)] = mode === 'A' ? 0.5 + (r() - 0.5) * 0.04 : 0.5 + 0.5 * Math.tanh((y - P.iface) / 0.02);
    }
    const sample = (f, x, y) => {
      x = clamp(x, 0.5, NX - 1.5); y = clamp(y, 0.5, NY - 1.5);
      const i = Math.floor(x), j = Math.floor(y), a = x - i, c = y - j;
      return (f[IX(i, j)] * (1 - a) + f[IX(i + 1, j)] * a) * (1 - c) + (f[IX(i, j + 1)] * (1 - a) + f[IX(i + 1, j + 1)] * a) * c;
    };
    function advect(dst, src, dt) {
      for (let j = 1; j < NY - 1; j++) for (let i = 1; i < NX - 1; i++) { const c = IX(i, j); dst[c] = sample(src, i - dt * u[c], j - dt * v[c]); }
    }
    function walls() {
      for (let i = 0; i < NX; i++) { u[IX(i, 0)] = v[IX(i, 0)] = u[IX(i, NY - 1)] = v[IX(i, NY - 1)] = 0; }
      for (let j = 0; j < NY; j++) { u[IX(0, j)] = v[IX(0, j)] = u[IX(NX - 1, j)] = v[IX(NX - 1, j)] = 0; }
    }
    function project() {
      for (let j = 1; j < NY - 1; j++) for (let i = 1; i < NX - 1; i++) { const c = IX(i, j); div[c] = -0.5 * (u[c + 1] - u[c - 1] + v[c + NX] - v[c - NX]); }
      for (let k = 0; k < P.iters; k++) for (let j = 1; j < NY - 1; j++) for (let i = 1; i < NX - 1; i++) {
        const c = IX(i, j); p[c] = (div[c] + p[c - 1] + p[c + 1] + p[c - NX] + p[c + NX]) / 4;
      }
      for (let j = 1; j < NY - 1; j++) for (let i = 1; i < NX - 1; i++) { const c = IX(i, j); u[c] -= 0.5 * (p[c + 1] - p[c - 1]); v[c] -= 0.5 * (p[c + NX] - p[c - NX]); }
      walls();
    }
    let dropped = 0;
    function step(dt, t) {
      // 浮力减去每一行的平均值：只有同一高度上的冷热、轻重差别才推动水流（静水部分由压力平衡掉）
      // 温度只看同一高度上的冷热差（静水部分由压力平衡掉）；墨水比水重，整团往下沉，不减平均
      for (let j = 1; j < NY - 1; j++) {
        let s = 0;
        for (let i = 1; i < NX - 1; i++) s += T[IX(i, j)];
        s /= NX - 2;
        for (let i = 1; i < NX - 1; i++) { const c = IX(i, j); v[c] += dt * P.K * (P.alpha * (T[c] - s) - P.gamma * Math.min(1, D[c])); }
      }
      if (P.conf) {
        for (let j = 1; j < NY - 1; j++) for (let i = 1; i < NX - 1; i++) { const c = IX(i, j); curl[c] = 0.5 * (v[c + 1] - v[c - 1] - u[c + NX] + u[c - NX]); }
        for (let j = 2; j < NY - 2; j++) for (let i = 2; i < NX - 2; i++) {
          const c = IX(i, j);
          let gx = 0.5 * (Math.abs(curl[c + 1]) - Math.abs(curl[c - 1])), gy = 0.5 * (Math.abs(curl[c + NX]) - Math.abs(curl[c - NX]));
          const l = Math.hypot(gx, gy) + 1e-6;
          u[c] += dt * P.conf * (gy / l) * curl[c]; v[c] -= dt * P.conf * (gx / l) * curl[c];
        }
      }
      // 黏性阻尼：让大尺度的流动不至于越转越快
      if (P.damp) for (let k = 0; k < N; k++) { u[k] *= 1 - P.damp * dt; v[k] *= 1 - P.damp * dt; }
      walls(); project();
      u2.set(u); v2.set(v); advect(u2, u, dt); advect(v2, v, dt); [u, u2] = [u2, u]; [v, v2] = [v2, v];
      project();
      T2.set(T); D2.set(D); advect(T2, T, dt); advect(D2, D, dt); [T, T2] = [T2, T]; [D, D2] = [D2, D];
      for (let i = 0; i < NX; i++) {
        if (mode === 'A') { // 杯底三层被加热（带一点起伏，好让热羽流在不同位置冒出来），水面两层散热
          const wob = 0.92 + 0.08 * Math.sin(i * 0.37 + t * 1.3) * Math.sin(i * 0.11 - t * 0.7);
          T[IX(i, 0)] = T[IX(i, 1)] = T[IX(i, 2)] = wob; T[IX(i, NY - 1)] = 0.05; T[IX(i, NY - 2)] = lerp(T[IX(i, NY - 2)], 0.08, 0.4); }
        else { T[IX(i, 0)] = 0; T[IX(i, NY - 1)] = 1; }
      }
      // 墨滴：一小团墨水落进水面，带一点向下的冲力，墨水本身温度和周围一样
      const tt = t - P.drop;
      if (tt >= 0 && tt < 0.25) {
        const cx = NX * 0.5 + (mode === 'A' ? -6 : 5), cy = NY - 12 - tt * 60;
        for (let j = 1; j < NY - 1; j++) for (let i = 1; i < NX - 1; i++) {
          const d2 = (i - cx) ** 2 + (j - cy) ** 2;
          if (d2 < 49) { const c = IX(i, j), w = Math.exp(-d2 / 14); D[c] = Math.min(4, D[c] + 0.25 * w); v[c] = lerp(v[c], -P.splash, 0.6 * w); }
        }
        dropped = 1;
      }
    }
    return { step, NX, NY, get T() { return T; }, get D() { return D; }, get u() { return u; }, get v() { return v; } };
  }
  G.EVSIM = { makeSim, rng };
})(typeof globalThis !== 'undefined' ? globalThis : window);
