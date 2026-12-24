export function makeWindow({fontLoad = async () => {}, requestedBackend = 'three'} = {}) {
  const nodes = [];
  class Element extends EventTarget {
    style = {}; dataset = {}; parentElement = null;
    getBoundingClientRect() {return {left: 0, top: 0, width: parseFloat(this.style.width) || 640, height: parseFloat(this.style.height) || 360};}
    appendChild(child) {child.parentElement = this; nodes.push(child);}
    remove() {const i = nodes.indexOf(this); if (i >= 0) nodes.splice(i, 1); this.parentElement = null;}
  }
  class Canvas extends Element {
    lost = false; id = 'canvas'; width = 640; height = 360;
    getContext(kind) {
      return this.context ??= kind === '2d' ? {canvas: this, isContextLost: () => this.lost, drawImage() {}, getTransform: () => ({a: 1, b: 0, c: 0, d: 1, e: 0, f: 0}),
        fillStyle: '#000000', strokeStyle: '#000000', filter: 'none', imageSmoothingEnabled: true,
        createLinearGradient() {return {addColorStop() {}};}, createRadialGradient() {return {addColorStop() {}};},
        fillRect() {}, strokeRect() {}, fill() {}, stroke() {}, fillText() {}, strokeText() {}, putImageData() {}, clip() {},
        save() {}, restore() {}, resetTransform() {}, clearRect() {}} : {isContextLost: () => this.lost};
    }
  }
  const win = new EventTarget(), canvas = new Canvas(), stage = new Element(); stage.id = 'stage'; stage.appendChild(canvas);
  const fonts = new Set(); fonts.ready = Promise.resolve(); fonts.load = async (_font, _text) => [...fonts];
  win.FontFace = class {constructor(family, source) {this.family = family; this.source = source; this.status = 'unloaded';} async load() {await fontLoad(this); this.status = 'loaded'; return this;}};
  Object.assign(win, {HTMLCanvasElement: Canvas, innerWidth: 640, innerHeight: 360, devicePixelRatio: 1});
  win.document = {fonts, images: [], getElementById: (id) => id === 'stage' ? stage : nodes.find(node => node.id === id), querySelectorAll: () => nodes.filter(node => node instanceof Canvas), createElement: (tag) => tag === 'canvas' ? new Canvas() : new Element()};
  win.getComputedStyle = (node) => ({width: '640px', height: '360px', display: 'block', visibility: 'visible', opacity: '1', imageRendering: 'auto', transform: 'none', filter: 'none', zoom: '1', ...node.style});
  win.__codeVideoConfig = {width: 640, height: 360, fps: 24, frames: 48, seed: 1, requestedBackend};
  win.requestAnimationFrame = (callback) => queueMicrotask(callback);
  return {win, canvas, stage};
}
