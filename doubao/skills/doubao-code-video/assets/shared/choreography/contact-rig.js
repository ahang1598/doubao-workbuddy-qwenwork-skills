// Contact-hand drawing adapted from the user-provided code2video-1.0.3/kits/hands2d.js.
// ESM, no KIT/FILM runtime. Geometry helpers below use output coordinates and radians.
const finite = (values) => { if (!values.every(Number.isFinite)) throw new RangeError('Expected finite coordinates'); };
/** Transform a local 2D point; mirror is local X reflection, followed by uniform scale and rotation. */
export function transformPoint2(point, {x=0,y=0,angle=0,scale=1,mirror=false}={}) {
  finite([point.x,point.y,x,y,angle,scale]);
  if (scale <= 0) throw new RangeError('Scale must be positive');
  const px=point.x*scale*(mirror?-1:1), py=point.y*scale, c=Math.cos(angle), sn=Math.sin(angle);
  return {x:x+px*c-py*sn,y:y+px*sn+py*c};
}
/** Solve root translation so the actor/tool's local contact lands exactly on target. */
export function contactPose({target,localContact={x:0,y:0},angle=0,scale=1,mirror=false}) {
  finite([target.x,target.y]);
  const offset=transformPoint2(localContact,{angle,scale,mirror});
  return {x:target.x-offset.x,y:target.y-offset.y,angle,scale,mirror};
}
/** Contact target from the same object transform used to draw the object. */
export function contactTarget(localPoint,objectPose) { return transformPoint2(localPoint,objectPose); }
/** Rotate a point about an actual 3D hinge line. Compose child hinges in their parent's frame. */
export function hingePoint(point,a,b,angle) {
  finite([point.x,point.y,point.z,a.x,a.y,a.z,b.x,b.y,b.z,angle]);
  const axis={x:b.x-a.x,y:b.y-a.y,z:b.z-a.z}, len=Math.hypot(axis.x,axis.y,axis.z);
  if (len < 1e-10) throw new RangeError('Hinge needs distinct endpoints');
  const u={x:axis.x/len,y:axis.y/len,z:axis.z/len}, v={x:point.x-a.x,y:point.y-a.y,z:point.z-a.z};
  const c=Math.cos(angle), sn=Math.sin(angle), dot=u.x*v.x+u.y*v.y+u.z*v.z;
  const cross={x:u.y*v.z-u.z*v.y,y:u.z*v.x-u.x*v.z,z:u.x*v.y-u.y*v.x};
  return Object.fromEntries(['x','y','z'].map(k=>[k,a[k]+v[k]*c+cross[k]*sn+u[k]*dot*(1-c)]));
}

  export const HAND_ANCHORS = { open: [0, -10], grip: [0, -30], pinch: [-24, -62], spoon: [-12, -122] };
  const rr = (ctx, x, y, w, h, r) => { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); };
  export function drawContactHand(ctx, x, y, ang, k, pose = 'open', mirror = false, { spoonRice = 0, skin = '#f6cfaa', skinDark = '#b8805a', sleeve = '#7fb2e5', sleeveDark = '#4a80bb' } = {}) {
    if (!Object.hasOwn(HAND_ANCHORS, pose)) throw new RangeError('Unknown contact hand pose: ' + pose);
    if (![x,y,ang,k].every(Number.isFinite) || k <= 0) throw new RangeError('Invalid hand transform');
    const cap = (x1, y1, x2, y2, r) => { ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.strokeStyle = skinDark; ctx.lineWidth = 2 * r + 5; ctx.stroke(); ctx.strokeStyle = skin; ctx.lineWidth = 2 * r; ctx.stroke(); };
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(mirror ? -k : k, k);
    const [ax, ay] = HAND_ANCHORS[pose] || HAND_ANCHORS.open; ctx.translate(-ax, -ay); ctx.lineJoin = 'round';
    ctx.fillStyle = sleeve; ctx.strokeStyle = sleeveDark; ctx.lineWidth = 3; rr(ctx, -34, 44, 68, 80, 14); ctx.fill(); ctx.stroke();
    ctx.fillStyle = skin; ctx.strokeStyle = skinDark; ctx.lineWidth = 3;
    if (pose === 'spoon') { // 勺子从拳头里伸出去
      ctx.lineCap = 'round'; ctx.strokeStyle = '#8e877b'; ctx.lineWidth = 13; ctx.beginPath(); ctx.moveTo(8, 30); ctx.lineTo(-8, -98); ctx.stroke(); ctx.strokeStyle = '#ebe7df'; ctx.lineWidth = 9; ctx.stroke();
      ctx.fillStyle = '#ebe7df'; ctx.strokeStyle = '#8e877b'; ctx.lineWidth = 3; ctx.beginPath(); ctx.ellipse(-12, -122, 25, 17, 0.1, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      if (spoonRice > 0.02) { ctx.fillStyle = '#fffdf6'; ctx.strokeStyle = 'rgba(170,160,135,0.9)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.ellipse(-12, -126, 21 * Math.sqrt(spoonRice), 12 * Math.sqrt(spoonRice), 0.1, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
      ctx.fillStyle = skin; ctx.strokeStyle = skinDark; ctx.lineWidth = 3;
    }
    if (pose === 'open') {
      ctx.beginPath(); ctx.moveTo(-27, 50); ctx.bezierCurveTo(-33, 20, -32, -20, -30, -42); ctx.quadraticCurveTo(-28, -64, -12, -65); ctx.lineTo(12, -65); ctx.quadraticCurveTo(28, -64, 30, -42); ctx.bezierCurveTo(32, -20, 33, 20, 27, 50); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(184,128,90,0.75)'; for (const fx of [-15, 0, 15]) { ctx.beginPath(); ctx.moveTo(fx, -63); ctx.lineTo(fx * 1.05, -30); ctx.stroke(); }
      cap(-24, 16, -48, -16, 10.5);
    } else if (pose === 'grip' || pose === 'spoon') {
      ctx.beginPath(); ctx.moveTo(-27, 50); ctx.bezierCurveTo(-33, 20, -32, -10, -30, -30); ctx.quadraticCurveTo(-26, -52, 0, -54); ctx.quadraticCurveTo(26, -52, 30, -30); ctx.bezierCurveTo(32, -10, 33, 20, 27, 50); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.lineWidth = 2; ctx.strokeStyle = 'rgba(184,128,90,0.75)'; for (const fx of [-15, 0, 15]) { ctx.beginPath(); ctx.moveTo(fx, -52); ctx.lineTo(fx, -32); ctx.stroke(); }
      cap(-26, 14, -36, -34, 10.5);
    } else { // pinch：拇指和食指捏在一起，其余三指握着
      ctx.beginPath(); ctx.moveTo(-26, 50); ctx.bezierCurveTo(-32, 25, -30, 0, -26, -10); ctx.lineTo(24, -12); ctx.bezierCurveTo(30, 0, 32, 25, 26, 50); ctx.closePath(); ctx.fill(); ctx.stroke();
      rr(ctx, -6, -38, 32, 32, 14); ctx.fill(); ctx.stroke();
      cap(-12, -6, -22, -56, 9.5); cap(-28, 22, -27, -50, 10.5);
    }
    ctx.restore();
  }
