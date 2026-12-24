import {frame, clamp, easeOut, phase, hash, label, measure, grain, vignette, rect, sectionTag} from './core.mjs';

function darkBase(ctx, time, accent = '#e1b257') {
  ctx.fillStyle = '#0b0d0f'; ctx.fillRect(0, 0, 1920, 1080);
  const halo = ctx.createRadialGradient(760, 520, 0, 760, 520, 850);
  halo.addColorStop(0, '#27241b'); halo.addColorStop(0.55, '#141616'); halo.addColorStop(1, '#090c0e');
  ctx.fillStyle = halo; ctx.fillRect(0, 0, 1920, 1080);
  ctx.save(); ctx.strokeStyle = accent;
  for (let i = 0; i < 18; i++) {
    const x = 1080 + hash(i + 11) * 900, y = hash(i + 54) * 1080;
    ctx.globalAlpha = 0.055 + hash(i + 79) * 0.1;
    ctx.lineWidth = i % 4 === 0 ? 3 : 1;
    const dx = (time * 80 * (0.6 + hash(i + 89))) % 250;
    ctx.beginPath(); ctx.moveTo(x + dx, y); ctx.lineTo(x + dx + 70 + hash(i + 47) * 200, y - 95); ctx.stroke();
  }
  ctx.restore(); grain(ctx, '#fff4d0', 1400, 0.035); vignette(ctx, 0.45);
}

/** Local seconds; ideal hold 0.8–1.2s. Keyword is the use case, never a framework name. */
export function drawQuestionCard(ctx, options = {}) {
  frame(ctx, options, ({time, fontFamily}) => {
    const keyword = options.keyword ?? '手绘';
    const suffix = options.suffix ?? '视频？';
    const accent = options.accent ?? '#f5c65c';
    darkBase(ctx, time, accent);
    const enter = easeOut(phase(time, 0, 0.26));
    ctx.save(); ctx.font = `900 410px "${fontFamily}"`; ctx.lineWidth = 1.8;
    ctx.strokeStyle = 'rgba(250,226,167,0.075)';
    ctx.strokeText(keyword + '创作', -55 - time * 12, 768);
    ctx.restore();
    sectionTag(ctx, options.number ?? '01', options.eyebrow ?? '用想象力，打开下一幕', {fontFamily, accent});
    ctx.save(); ctx.globalAlpha = enter; ctx.translate(0, (1 - enter) * 58);
    label(ctx, options.lead ?? '想做', 164, 356, {fontFamily, size: 104, weight: 900, stroke: 2.7, color: '#f6f4ef'});
    const text = keyword + suffix;
    const size = Math.min(276, 1590 / measure(ctx, text, 276, fontFamily) * 276);
    const keywordWidth = measure(ctx, keyword, size, fontFamily);
    label(ctx, keyword, 158, 625, {fontFamily, size, weight: 900, stroke: 5.6, color: accent});
    label(ctx, suffix, 158 + keywordWidth + 6, 625, {fontFamily, size, weight: 900, stroke: 5.6, color: '#fbfaf6'});
    ctx.fillStyle = accent; ctx.fillRect(166, 735, 78 * enter, 6);
    label(ctx, options.caption ?? '把想法，画成一段好故事。', 269, 749, {fontFamily, size: 34, color: '#c8c4ba'});
    ctx.restore();
    label(ctx, '想象  /  制作  /  看见', 166, 980, {fontFamily, size: 23, color: '#8b8d8c', tracking: 3});
    label(ctx, '↓', 1758, 985, {fontFamily, size: 46, color: accent});
  });
}

const CODE = [
  ['const', ' story = {'], ['  idea:', ' "让想象成为画面",'],
  ['  motion:', ' time => easeOut(time),'], ['  palette:', ' ["#75e4d8", "#ff6c90"],'],
  ['  scenes:', ' [draw, transform, reveal]'], ['', '};'], ['', ''],
  ['function', ' createFrame(time) {'], ['  const', ' light = Math.sin(time);'],
  ['  draw', '(story, {time, light});'], ['  return', ' imagination;'], ['', '}'],
];

/** Code-rich opening with a large, readable promise; default duration 2.4s. */
export function drawCodeIntro(ctx, options = {}) {
  frame(ctx, options, ({time, fontFamily}) => {
    ctx.fillStyle = '#0b1013'; ctx.fillRect(0, 0, 1920, 1080);
    for (let col = 0; col < 3; col++) {
      const x = -60 + col * 750;
      ctx.save(); ctx.globalAlpha = col === 1 ? 0.16 : 0.27;
      for (let row = 0; row < 23; row++) {
        const y = -35 + row * 54 - (time * 26) % 54;
        const [head, tail] = CODE[(row + col * 3) % CODE.length];
        label(ctx, String(row + 1).padStart(2, '0'), x + 6, y, {fontFamily, size: 20, color: '#526874'});
        label(ctx, head, x + 58, y, {fontFamily, size: 25, color: '#d797ed'});
        label(ctx, tail, x + 58 + measure(ctx, head, 25, fontFamily, 400), y, {fontFamily, size: 25, color: row % 3 ? '#76d6c3' : '#efd58f'});
      }
      ctx.restore();
    }
    const haze = ctx.createRadialGradient(960, 500, 160, 960, 500, 1070);
    haze.addColorStop(0, 'rgba(6,10,13,.88)'); haze.addColorStop(0.7, 'rgba(6,10,13,.5)'); haze.addColorStop(1, 'rgba(6,10,13,.12)');
    ctx.fillStyle = haze; ctx.fillRect(0, 0, 1920, 1080);
    const enter = easeOut(phase(time, 0.1, 0.7));
    ctx.save(); ctx.translate(0, (1 - enter) * 55); ctx.globalAlpha = enter;
    label(ctx, options.eyebrow ?? '把灵感写进每一帧', 960, 296, {fontFamily, size: 36, color: '#a7babd', align: 'center', tracking: 7});
    label(ctx, options.line1 ?? '几行代码，', 960, 492, {fontFamily, size: 130, weight: 900, stroke: 3.3, color: '#f8f8ef', align: 'center'});
    label(ctx, options.line2 ?? '无限种画面。', 960, 688, {fontFamily, size: 154, weight: 900, stroke: 4.0, color: '#f2c768', align: 'center'});
    ctx.fillStyle = '#f2c768'; rect(ctx, 921, 779, 78, 6, 3); ctx.fill();
    ctx.restore();
    label(ctx, options.footer ?? '故事 · 视觉 · 运动', 960, 945, {fontFamily, size: 25, align: 'center', color: '#82989d', tracking: 4});
    grain(ctx, '#d7ffeb', 2100, 0.05); vignette(ctx, 0.35);
  });
}

/** Editable closing card. Warm typographic finish, with no third-party branding. */
export function drawOutro(ctx, options = {}) {
  frame(ctx, options, ({time, fontFamily}) => {
    ctx.fillStyle = '#100e0d'; ctx.fillRect(0, 0, 1920, 1080);
    for (let i = 0; i < 14; i++) {
      const x = hash(i + 900) * 2100 - 90 + Math.sin(time * 0.3 + i) * 35;
      const y = hash(i + 41) * 1300 - 110;
      const r = 50 + hash(i + 745) * 170;
      const glow = ctx.createRadialGradient(x, y, 0, x, y, r);
      glow.addColorStop(0, 'rgba(219,136,65,0.095)'); glow.addColorStop(0.65, 'rgba(163,101,56,0.035)'); glow.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = glow; ctx.fillRect(x - r, y - r, r * 2, r * 2);
    }
    grain(ctx, '#ffca7d', 3600, 0.055); vignette(ctx, 0.65);
    const enter = easeOut(phase(time, 0.04, 0.65));
    ctx.save(); ctx.globalAlpha = enter; ctx.translate(0, (1 - enter) * 32);
    label(ctx, options.brand ?? 'code-video', 960, 290, {fontFamily, size: 35, align: 'center', color: '#d9c4a5', tracking: 9});
    label(ctx, options.headline ?? '让想法，动起来。', 960, 529, {fontFamily, size: 132, weight: 900, stroke: 2.8, color: '#fff4df', align: 'center'});
    label(ctx, options.question ?? '你想做什么样的视频？', 960, 698, {fontFamily, size: 50, align: 'center', color: '#e6a874', stroke: 0.5});
    ctx.strokeStyle = '#c99460'; ctx.lineWidth = 1.5; ctx.globalAlpha *= 0.7;
    ctx.beginPath(); ctx.moveTo(878, 793); ctx.lineTo(1042, 793); ctx.stroke();
    ctx.restore();
    label(ctx, options.footer ?? '从一个念头，到下一次惊喜。', 960, 953, {fontFamily, size: 24, align: 'center', color: '#b1a69b', tracking: 3});
  });
}
