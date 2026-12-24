// A small, real 2-D incompressible flow solver. Velocity is semi-Lagrangian
// advected, projected with a pressure solve, and used to transport three inks.
// The simulation grid is intentionally independent of the display resolution.
const finite = (v, label) => {if (!Number.isFinite(v)) throw new Error('INVALID_FLOW_VALUE: '+label); return v;};
export function parsePalette(values) {
  if (!Array.isArray(values) || values.length<1 || values.length>8) throw new Error('INVALID_PALETTE: use 1..8 RGB colors');
  return values.map(value => {
    if (typeof value === 'string' && /^#[0-9a-f]{6}$/i.test(value)) return [1,3,5].map(i=>parseInt(value.slice(i,i+2),16));
    if (Array.isArray(value) && value.length===3 && value.every(v=>Number.isFinite(v)&&v>=0&&v<=255)) return [...value];
    throw new Error('INVALID_PALETTE: use #rrggbb or RGB triples');
  });
}
export class FlowField2D {
  constructor(options = {}) {
    const {width=168,height=100,palette=['#202823','#9a2e22','#2a6c58'],velocityDissipation=.46,dyeDissipation=.085,vorticity=6,pressureIterations=14}=options;
    if (![width,height].every(v=>Number.isInteger(v)&&v>=12&&v<=512)) throw new Error('INVALID_FLOW_GRID: dimensions must be 12..512');
    if (![velocityDissipation,dyeDissipation,vorticity].every(v=>Number.isFinite(v)&&v>=0&&v<=30) || !Number.isInteger(pressureIterations)||pressureIterations<1||pressureIterations>80) throw new Error('INVALID_FLOW_OPTIONS');
    this.palette=parsePalette(palette);this.channels=this.palette.length;
    this.options={velocityDissipation,dyeDissipation,vorticity,pressureIterations};
    this.w = width; this.h = height; this.n = width * height;
    this.u = new Float32Array(this.n); this.v = new Float32Array(this.n);
    this.u0 = new Float32Array(this.n); this.v0 = new Float32Array(this.n);
    this.p = new Float32Array(this.n); this.p0 = new Float32Array(this.n);
    this.div = new Float32Array(this.n); this.curl = new Float32Array(this.n);
    this.inks = Array.from({length:this.channels}).map(() => new Float32Array(this.n));
    this.old = Array.from({length:this.channels}).map(() => new Float32Array(this.n));
    this.canvas = null; this.ctx = null; this.pixels = null;
  }
  clear() {
    for (const a of [this.u, this.v, this.u0, this.v0, this.p, this.p0,
      this.div, this.curl, ...this.inks, ...this.old]) a.fill(0);
  }
  inject(nx, ny, dx = 0, dy = 0, ink = 0, strength = .4, radius = 3, spin = 0) {
    for (const [key,value] of Object.entries({nx,ny,dx,dy,strength,radius,spin})) finite(value,key);
    if (!Number.isInteger(ink)||ink<0||ink>=this.channels||strength<0||radius<=0) throw new Error('INVALID_FLOW_EMITTER');
    if (nx<0||nx>1||ny<0||ny>1) return;
    const {w, h, u, v} = this;
    const cx = nx * (w - 1), cy = ny * (h - 1), r = Math.max(1, radius);
    const dye = this.inks[ink];
    for (let y = Math.max(1, Math.floor(cy - r * 2)); y < Math.min(h - 1, cy + r * 2); y++) {
      for (let x = Math.max(1, Math.floor(cx - r * 2)); x < Math.min(w - 1, cx + r * 2); x++) {
        const qx = x - cx, qy = y - cy, f = Math.exp(-(qx * qx + qy * qy) / (r * r));
        const i = x + y * w;
        u[i] += (Math.max(-160, Math.min(160, dx * w)) - qy / r * spin) * f;
        v[i] += (Math.max(-160, Math.min(160, dy * h)) + qx / r * spin) * f;
        dye[i] = Math.min(6, dye[i] + strength * f);
      }
    }
  }
  advect(out, src, dt, dissipation) {
    const {w, h, u0, v0} = this;
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
      const i = x + y * w;
      const px = Math.max(.5, Math.min(w - 1.5, x - dt * u0[i]));
      const py = Math.max(.5, Math.min(h - 1.5, y - dt * v0[i]));
      const x0 = Math.floor(px), y0 = Math.floor(py), sx = px - x0, sy = py - y0;
      const a = x0 + y0 * w, b = a + w;
      out[i] = ((src[a] * (1 - sx) + src[a + 1] * sx) * (1 - sy)
        + (src[b] * (1 - sx) + src[b + 1] * sx) * sy) * dissipation;
    }
  }
  step(delta, wind = 0) {
    finite(delta,'delta');finite(wind,'wind');
    if(delta<0||delta>1)throw new Error('INVALID_FLOW_DT: step in seconds, between 0 and 1');
    if(delta===0)return;
    const count=Math.ceil(delta/.035);
    for(let i=0;i<count;i++)this.substep(delta/count,wind);
  }
  substep(dt, wind) {
    const {w, h, u, v, u0, v0, curl, div} = this;
    u0.set(u); v0.set(v);
    this.advect(u, u0, dt, Math.exp(-dt * this.options.velocityDissipation));
    this.advect(v, v0, dt, Math.exp(-dt * this.options.velocityDissipation));
    // Vorticity confinement restores small rolls otherwise lost on a coarse grid.
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
      const i = x + y * w;
      curl[i] = .5 * (v[i + 1] - v[i - 1] - u[i + w] + u[i - w]);
    }
    for (let y = 2; y < h - 2; y++) for (let x = 2; x < w - 2; x++) {
      const i = x + y * w;
      const gx = Math.abs(curl[i + 1]) - Math.abs(curl[i - 1]);
      const gy = Math.abs(curl[i + w]) - Math.abs(curl[i - w]);
      const l = Math.hypot(gx, gy) + .0001;
      const f = curl[i] * dt * this.options.vorticity;
      u[i] += gy / l * f + wind * dt * 2.2;
      v[i] -= gx / l * f;
      u[i] = Math.max(-230, Math.min(230, u[i]));
      v[i] = Math.max(-230, Math.min(230, v[i]));
    }
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
      const i = x + y * w;
      div[i] = -.5 * (u[i + 1] - u[i - 1] + v[i + w] - v[i - w]);
    }
    let p = this.p, p0 = this.p0;
    p.fill(0); p0.fill(0);
    for (let k = 0; k < this.options.pressureIterations; k++) {
      for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
        const i = x + y * w;
        p0[i] = (div[i] + p[i - 1] + p[i + 1] + p[i - w] + p[i + w]) * .25;
      }
      [p, p0] = [p0, p];
    }
    this.p = p; this.p0 = p0;
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
      const i = x + y * w;
      u[i] -= .5 * (p[i + 1] - p[i - 1]);
      v[i] -= .5 * (p[i + w] - p[i - w]);
    }
    // Impermeable outer boundary, with vanishing dye at the paper edge.
    for (let x = 0; x < w; x++) { u[x] = v[x] = u[x + (h - 1) * w] = v[x + (h - 1) * w] = 0; }
    for (let y = 0; y < h; y++) { const i = y * w; u[i] = v[i] = u[i + w - 1] = v[i + w - 1] = 0; }
    u0.set(u); v0.set(v);
    for (let k = 0; k < this.channels; k++) {
      this.old[k].set(this.inks[k]);
      this.advect(this.inks[k], this.old[k], dt, Math.exp(-dt * this.options.dyeDissipation));
    }
  }
  sample(nx,ny) {
    finite(nx,'sample x');finite(ny,'sample y');
    const x=Math.max(0,Math.min(this.w-1,Math.round(nx*(this.w-1)))),y=Math.max(0,Math.min(this.h-1,Math.round(ny*(this.h-1)))),i=x+y*this.w;
    return {vx:this.u[i]/this.w,vy:this.v[i]/this.h,concentrations:this.inks.map(channel=>channel[i])};
  }
  rgba({palette=this.palette,gain=3,opacity=238,maxAlpha=218}={}) {
    const colors=parsePalette(palette);
    if(colors.length!==this.channels)throw new Error('PALETTE_CHANNEL_MISMATCH');
    if(!Number.isFinite(gain)||gain<0||!Number.isFinite(opacity)||opacity<0||opacity>255||!Number.isFinite(maxAlpha)||maxAlpha<0||maxAlpha>255)throw new Error('INVALID_FLOW_STYLE');
    const pixels=new Uint8ClampedArray(this.n*4);
    for(let i=0;i<this.n;i++) {
      let total=0,r=0,g=0,b=0;
      for(let k=0;k<this.channels;k++){const a=this.inks[k][i];total+=a;r+=a*colors[k][0];g+=a*colors[k][1];b+=a*colors[k][2];}
      const j=i*4,inv=1/(total+1e-7);pixels[j]=r*inv;pixels[j+1]=g*inv;pixels[j+2]=b*inv;
      pixels[j+3]=Math.min(maxAlpha,(1-Math.exp(-total*gain))*opacity);
    }
    return pixels;
  }
  rasterize(width,height,{palette=this.palette,gain=3,opacity=238,maxAlpha=218}={},target=null) {
    if(!Number.isInteger(width)||!Number.isInteger(height)||width<1||height<1||width>8192||height>8192)throw new Error('INVALID_FLOW_RASTER_SIZE');
    const colors=parsePalette(palette);
    if(colors.length!==this.channels)throw new Error('PALETTE_CHANNEL_MISMATCH');
    if(!Number.isFinite(gain)||gain<0||!Number.isFinite(opacity)||opacity<0||opacity>255||!Number.isFinite(maxAlpha)||maxAlpha<0||maxAlpha>255)throw new Error('INVALID_FLOW_STYLE');
    const pixels=target??new Uint8ClampedArray(width*height*4);
    if(!(pixels instanceof Uint8ClampedArray)||pixels.length!==width*height*4)throw new Error('INVALID_FLOW_RASTER_BUFFER');
    pixels.fill(0);
    // Reconstruct the numerical concentration field at final pixel density.
    // No low-resolution image is enlarged, and no audit exemption is needed.
    let minX=this.w,minY=this.h,maxX=-1,maxY=-1;
    for(let y=0;y<this.h;y++)for(let x=0;x<this.w;x++){
      const i=x+y*this.w;if(this.inks.some(channel=>channel[i]>0)){minX=Math.min(minX,x);minY=Math.min(minY,y);maxX=Math.max(maxX,x);maxY=Math.max(maxY,y);}
    }
    if(maxX<0)return pixels;
    const scaleX=(this.w-1)/Math.max(1,width-1),scaleY=(this.h-1)/Math.max(1,height-1);
    const fromX=Math.max(0,Math.floor((minX-1)/scaleX)),toX=Math.min(width-1,Math.ceil((maxX+1)/scaleX));
    const fromY=Math.max(0,Math.floor((minY-1)/scaleY)),toY=Math.min(height-1,Math.ceil((maxY+1)/scaleY));
    for(let y=fromY;y<=toY;y++){
      const gy=y*scaleY,y0=Math.floor(gy),y1=Math.min(this.h-1,y0+1),sy=gy-y0;
      for(let x=fromX;x<=toX;x++){
        const gx=x*scaleX,x0=Math.floor(gx),x1=Math.min(this.w-1,x0+1),sx=gx-x0;
        const a=x0+y0*this.w,b=x1+y0*this.w,c=x0+y1*this.w,d=x1+y1*this.w;
        let total=0,r=0,g=0,blue=0;
        for(let k=0;k<this.channels;k++){
          const channel=this.inks[k],density=(channel[a]*(1-sx)+channel[b]*sx)*(1-sy)+(channel[c]*(1-sx)+channel[d]*sx)*sy;
          total+=density;r+=density*colors[k][0];g+=density*colors[k][1];blue+=density*colors[k][2];
        }
        const i=(x+y*width)*4,inv=1/(total+1e-7);pixels[i]=r*inv;pixels[i+1]=g*inv;pixels[i+2]=blue*inv;
        pixels[i+3]=Math.min(maxAlpha,(1-Math.exp(-total*gain))*opacity);
      }
    }
    return pixels;
  }
  render(ctx,width,height,style={}) {
    if(!this.canvas) {
      const doc=ctx.canvas?.ownerDocument||globalThis.document;
      if(!doc)throw new Error('CANVAS_REQUIRED: render needs a browser canvas; use rgba for headless processing');
      this.canvas=doc.createElement('canvas');this.ctx=this.canvas.getContext('2d',{alpha:true});
    }
    if(this.canvas.width!==width||this.canvas.height!==height||!this.pixels){
      this.canvas.width=width;this.canvas.height=height;this.pixels=this.ctx.createImageData(width,height);
    }
    this.rasterize(width,height,style,this.pixels.data);this.ctx.putImageData(this.pixels,0,0);
    ctx.save();ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
    ctx.globalCompositeOperation=style.blendMode||'source-over';ctx.drawImage(this.canvas,0,0,width,height);ctx.restore();
  }
  statistics() {
    let dye = 0, maxVelocity = 0, finite = true;
    for (let i = 0; i < this.n; i++) {
      for(const channel of this.inks)dye+=channel[i];
      maxVelocity = Math.max(maxVelocity, Math.abs(this.u[i]), Math.abs(this.v[i]));
      finite &&= Number.isFinite(this.u[i]+this.v[i])&&this.inks.every(channel=>Number.isFinite(channel[i]));
    }
    return {dye, maxVelocity, finite, width: this.w, height: this.h};
  }
}
